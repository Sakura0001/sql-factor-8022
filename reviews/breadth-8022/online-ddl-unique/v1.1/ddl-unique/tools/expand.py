"""Expand bounded factorial tests into ordered connection-level steps."""
import json
from itertools import product

def expand(jobs):
    rows=[]
    for key,lane,level,kind,ref,phase,content,us in jobs:
        if not key.startswith('X-'):continue
        if lane=='D':
            _,_,_,ratio,hotspot,batch=key.split('-')
            rows.append([key,'S-R01-INPLACE',phase,'RC',f'比例 {ratio}% 热点 {hotspot} 每事务 {batch} 条。见 PLAN.md 容量公式。','按 100 次写入为一周期核逐笔账、独立正常通道和资源恢复。'])
            continue
        op,iso=content.split()
        writers='BC' if lane=='C' else 'B'
        isolation={'RC':'READ COMMITTED','RR':'REPEATABLE READ'}[iso]
        steps=[(who,'SET SESSION TRANSACTION ISOLATION LEVEL '+isolation) for who in writers]
        s=lambda q:steps.append(('B',q))
        ins="INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'dup')"
        s('START TRANSACTION')
        if lane=='A':
            s(ins)
            if op=='undo':
                s('ROLLBACK')
                expected='仅 id=1、2，b=100 属于 1。'
            else:
                q,expected={
                    'remove':('DELETE FROM t WHERE id=3','仅 id=1、2，b=100 属于 1。'),
                    'transfer':('DELETE FROM t WHERE id=1','仅 id=2、3，b=100 属于 3。'),
                    'fix':('UPDATE t SET b=300 WHERE id=3','保留 1、2、3，b 分别为 100、200、300。')
                }[op]
                s(q)
                s('COMMIT')
            expected+='提前拦截时单列，未进入回放不得判其通过。'
        elif lane=='B':
            if op=='reject':
                s("INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'reject')")
                steps.append(('#','核旧键拒绝，确认原事务可继续。'))
                s("INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')")
                expected='1、2 不变，另有 9，3 不存在。'
            if op=='reuse':
                s('DELETE FROM t WHERE id=1')
                s("INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'owner')")
                expected='仅 2、3，a=10 属于 3。'
            if op=='swap':
                for q in ('UPDATE t SET a=99 WHERE id=1','UPDATE t SET a=10 WHERE id=2','UPDATE t SET a=20 WHERE id=1'):s(q)
                expected='仅 1、2，对应 a=20、10，无 99。全程合法。'
            if op=='save':
                s('SAVEPOINT s1')
                s('UPDATE t SET a=99 WHERE id=1')
                s("INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'owner')")
                s('ROLLBACK TO SAVEPOINT s1')
                s('UPDATE t SET v=222 WHERE id=2')
                expected='1、2 的 a 不变，v 分别为 11、222，无 3。'
            s('COMMIT')
        else:
            steps += [('C','START TRANSACTION')]+[(w,'SELECT id FROM t WHERE b=300') for w in writers]
            order='BC' if op[-1]=='1' else 'CB'
            winner=order[0] if op.startswith('t') else order[1]
            for w in order:
                i=3 if w=='B' else 4
                p='p,' if ref=='P14' else ''
                pv='1,' if p else ''
                steps.append((w,f"INSERT INTO t({p}id,a,b,v,s) VALUES({pv}{i},{i*10},300,{i*11},'writer{w}')"))
            steps.insert(-1,('#','第二写异步发出，确认已进入服务端。先推进第一写会话，再等第二写返回。'))
            for w in order:
                steps.append((w,'COMMIT' if w==winner else 'ROLLBACK'))
            expected='两侧写入获准时原 1、2 保留，b=300 仅归 id='+('3' if winner=='B' else '4')+'。提前拒绝按实际状态另记。'
        rows.append([key,'S-'+ref+'-INPLACE',phase,iso,json.dumps(steps,ensure_ascii=False),expected])
    return rows
