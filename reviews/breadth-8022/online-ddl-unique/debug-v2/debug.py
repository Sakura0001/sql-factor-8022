"""One G/E schedule on a dedicated local debug socket. Default prints a script."""
import argparse
import contextlib
import json
import os
import re
import secrets
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import suite as s


def script(p,point):
    token='du_'+secrets.token_hex(6)
    print('-- 分会话按次序执行，遇非预期错误先让 O 放行，再回滚未提交事务。')
    print(f'-- O\nCREATE DATABASE {token} CHARACTER SET utf8mb4;')
    print(f'-- D / O / W1 / W2 各执行下列初始化\nUSE {token};\nSET autocommit=1,lock_wait_timeout=5,innodb_lock_wait_timeout=3;')
    print(f'SET SESSION TRANSACTION ISOLATION LEVEL {s.c.ISOS[p.iso]};\nSELECT VERSION(),CONNECTION_ID(),@@debug_sync;')
    print('-- O\n'+p.create+';\n'+s.ins(*s.c.BASE)+';')
    print(f"-- D 异步\nSET DEBUG_SYNC='{point} SIGNAL {token}_hit WAIT_FOR {token}_go TIMEOUT 60';\n{p.ddl};\nSHOW WARNINGS;")
    print(f"-- O 任何超时警告均跳过写入，直接放行\nSET DEBUG_SYNC='now WAIT_FOR {token}_hit TIMEOUT 8';\nSHOW WARNINGS;")
    for conn,stmt,err in p.actions:
        print('-- '+conn+(' 预期 1062' if err else '')+'\n'+stmt+';\nSHOW WARNINGS;')
    print(f"-- O 放行\nSET DEBUG_SYNC='now SIGNAL {token}_go';")
    print('-- 等 D 终态，新会话核验。前三条始终执行，余下仅在成功后执行，探针预期 1062 后仍需回滚。')
    print(f'USE {token};')
    print(';\n'.join(p.checks())+';')
    print('-- '+p.card()['expect'])
    print('-- 全部连接结束、任务终止且已留证后，仅清理本轮\n-- DROP DATABASE '+token+';')


def norm(rows):
    return [(i,a,k,t,json.loads(j),n) for i,a,k,t,j,n in rows]


def classify(p,errno,policy):
    if errno in (1845,1846,1847):return 'UNSUPPORTED'
    if p.outcome=='persistent':return 'REJECTED' if errno in (1062,1859) else 'MISMATCH'
    if not errno:return 'PUBLISHED'
    if p.outcome=='transient' and errno in (1062,1859) and policy=='observe':return 'TEMP_DUP'
    return 'MISMATCH'


def run(p,connect,log,point=None,policy='observe',serial=False):
    import pymysql
    point=point or p.point
    tag='du_'+secrets.token_hex(6)
    if not re.fullmatch('[a-zA-Z0-9_]{1,64}',point):raise ValueError(point)
    start=time.monotonic()
    def event(**data):
        log(dict(case=p.id,db=tag,at=round(time.monotonic()-start,6),**data))
    def sql(db,q):
        before=time.monotonic()
        with db.cursor() as cur:
            code,msg,rows,warnings,n=0,'',(),(),0
            try:
                n=cur.execute(q)
                rows=cur.fetchall()
            except pymysql.MySQLError as ex:
                code,msg=ex.args[:2]
                if not db.open or 2000<=code<3000:
                    event(conn=db.thread_id(),sql=q,errno=code,error=msg)
                    raise
            if code or cur.warning_count:
                cur.execute('SHOW WARNINGS')
                warnings=cur.fetchall()
            event(conn=db.thread_id(),sql=q,errno=code,error=msg,rows=rows,affected=n,
                  warnings=warnings,ms=round((time.monotonic()-before)*1000,2))
            return code,rows,warnings
    def ok(db,q):
        code,rows,warn=sql(db,q)
        if code:raise RuntimeError((q,code))
        return rows
    def snapshot(db):
        create=ok(db,'SHOW CREATE TABLE t')[0][1]
        indexes=ok(db,'SHOW INDEX FROM t')
        data=norm(ok(db,f'SELECT {s.c.COLS} FROM t ORDER BY id'))
        return create,indexes,data
    result=dict(id=p.id,point=point,status='INCOMPLETE',hit=False,paths=[],errors=[],ddl_errno=None)
    errors=result['errors']
    with contextlib.ExitStack() as stack:
        def session(role,use=True):
            db=connect(40 if role=='D' else 10)
            stack.callback(lambda: db.open and db.close())
            event(role=role,conn=db.thread_id())
            ok(db,'SET SESSION lock_wait_timeout=4, innodb_lock_wait_timeout=3, autocommit=1')
            ok(db,'SET SESSION TRANSACTION ISOLATION LEVEL '+s.c.ISOS[p.iso])
            if use:ok(db,'USE '+tag)
            return db
        o=session('O',False)
        ok(o,'SELECT VERSION(),@@sql_mode,@@server_uuid')
        if not serial:
            row=ok(o,"SHOW VARIABLES LIKE 'debug_sync'")
            if not row or not row[0][1].upper().startswith('ON'):raise RuntimeError('DEBUG_SYNC 未启用')
        ok(o,'CREATE DATABASE '+tag+' CHARACTER SET utf8mb4')
        event(created=tag)
        ready=True
        def clean():
            if ready and o.open:
                ok(o,'DROP DATABASE '+tag)
                event(cleaned=True)
            else:event(cleaned=False,manual_review=tag)
        stack.callback(clean)
        ok(o,'USE '+tag)
        ok(o,p.create)
        ok(o,s.ins(*s.c.BASE))
        original,_,_=snapshot(o)
        d=session('D')
        writers={name:session(name) for name in ['W1','W2']}
        def write():
            for who,q,expected in p.actions:
                if time.monotonic()-start>14 or (not serial and future.done()):return 'WINDOW_LOST'
                code,_,warn=sql(writers[who],q)
                if code!=expected:
                    return 'EARLY_1062' if code==1062 else 'BLOCKED' if code==1205 else 'DML_MISMATCH'
                if 'INSERT IGNORE' in q and not any(w[1]==1062 for w in warn):
                    errors.append('missing IGNORE warning')
            return ''
        ready=False
        branch=''
        if serial:
            branch=write()
            if branch:raise RuntimeError(branch)
            ret=sql(d,p.ddl)
        else:
            ok(d,f"SET DEBUG_SYNC='{point} SIGNAL {tag}_hit WAIT_FOR {tag}_go TIMEOUT 20'")
            with ThreadPoolExecutor(max_workers=1) as pool:
                future=pool.submit(sql,d,p.ddl)
                try:
                    code,_,warn=sql(o,f"SET DEBUG_SYNC='now WAIT_FOR {tag}_hit TIMEOUT 2'")
                    if code or warn or future.done():branch='NOT_HIT'
                    else:
                        branch=write()
                        if not branch and (future.done() or time.monotonic()-start>=17):branch='WINDOW_LOST'
                finally:
                    if not future.done():
                        ok(o,f"SET DEBUG_SYNC='now SIGNAL {tag}_go'")
                    for db in writers.values():
                        if db.open:ok(db,'ROLLBACK')
                ret=future.result(timeout=42)
            # Consume only leftover session-specific signals if either side missed.
            if branch:
                for suffix in ('go','hit'):
                    sql(o,f"SET DEBUG_SYNC='now WAIT_FOR {tag}_{suffix} TIMEOUT 0'")
            if any('debug sync' in str(w).lower() and 'timeout' in str(w).lower() for w in ret[2]):
                branch='WINDOW_LOST'
            result['hit']=not branch
        ready=True
        code=ret[0]
        result['ddl_errno']=code
        result['status']=branch or classify(p,code,policy)
        if branch=='NOT_HIT' and code in (1845,1846,1847):result['status']='UNSUPPORTED'
        for db in writers.values():db.close()
        v=session('V')

        create,indexes,data=snapshot(v)
        if code and create!=original:errors.append('definition changed on rejection')
        if not branch and data!=p.final:errors.append('row ledger mismatch')
        if branch=='NOT_HIT' and data!=s.c.BASE:errors.append('seed mismatch')
        if not branch:
            if not code and p.key=='N':ok(v,"SET SESSION optimizer_switch='use_invisible_indexes=on'")
            targets=({'ua':'A',**({p.old:p.key} if p.old else {})} if code else p.indexes)
            if not code and p.path=='I' and not any(z[2]=='ix' for z in indexes):errors.append('missing ix')
            for idx,kind in targets.items():
                parts=sorted([z for z in indexes if z[2]==idx],key=lambda z:z[3])
                columns=dict(PK=['id'],A=['a'],U=['k'],V=['g'],VC=['tenant','g'],C=['tenant','k'],
                             M=[None],MC=['tenant',None],MR=[None,'tenant'],VJ=['g'],F=[None],Q=['note'])
                if [z[4] for z in parts]!=columns[kind] or any(z[1] for z in parts):
                    errors.append('index definition '+idx)
                    continue
                if idx=='uk' and p.key=='N' and parts[0][13]!='NO':errors.append('visibility')
                if kind=='C' and parts[-1][5]!='D':errors.append('descending')
                if kind in ('V','VC','VJ'):
                    got=ok(v,'SELECT id,g FROM t ORDER BY id')
                    if list(got)!=[(r[0],s.sample(r,kind)[0][1]) for r in p.final]:errors.append('computed value')
                keys={x for r in p.final+s.c.BASE for x in s.sample(r,kind)}
                used=True
                for item in sorted(keys):
                    expect=[r for r in p.final if item in s.sample(r,kind)]
                    for i,q in enumerate(s.pair(idx,kind,item)):
                        plan=ok(v,'EXPLAIN '+q)
                        actual=norm(ok(v,q))
                        if actual!=expect:errors.append('owners '+idx+str(item))
                        if not plan or (plan[0][5]==idx)!=bool(i):used=False
                        if i and kind=='MC' and plan and str(plan[0][6])=='4':used=False
                if used:result['paths'].append(idx)
                ok(v,s.B)
                try:
                    rc,_,_=sql(v,s.ins(s.probe(p.final[0],kind)))
                    if rc!=1062:errors.append('duplicate probe '+idx)
                finally:ok(v,'ROLLBACK')
            if norm(ok(v,f'SELECT {s.c.COLS} FROM t ORDER BY id'))!=p.final:errors.append('after probe')
        if errors:result['status']='MISMATCH'
        result['mode']='serial' if serial else 'debug'
        event(summary=result)
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('case')
    ap.add_argument('--point',help='actual writable debug point in this build')
    ap.add_argument('--socket',type=Path)
    ap.add_argument('--user')
    ap.add_argument('--run',type=Path,help='new JSONL event log, enables execution')
    ap.add_argument('--policy',choices=['observe','final'],default='observe')
    ap.add_argument('--serial',action='store_true',help='apply all DML before DDL as a control')
    a=ap.parse_args()
    p=s.get(a.case)
    if a.point and not re.fullmatch('[a-zA-Z0-9_]{1,64}',a.point):ap.error('invalid point')
    if not a.run:script(p,a.point or p.point)
    else:
        if not a.socket or not a.socket.is_socket() or not a.user:ap.error('need --socket and --user')
        import pymysql,threading
        def connect(timeout):
            return pymysql.connect(unix_socket=str(a.socket),user=a.user,password=os.getenv('DDL_TEST_PASSWORD',''),
                                   charset='utf8mb4',autocommit=True,connect_timeout=4,read_timeout=timeout,write_timeout=4)
        with a.run.open('x',encoding='utf-8') as f:
            lock=threading.Lock()
            def log(event):
                with lock:print(json.dumps(event,ensure_ascii=False,default=str),file=f,flush=True)
            result=run(p,connect,log,a.point,a.policy,a.serial)
        print(json.dumps(result,ensure_ascii=False))
        sys.exit(0 if result['status'] in ('PUBLISHED','REJECTED') else 1 if result['status'] in ('MISMATCH','DML_MISMATCH') else 2)
