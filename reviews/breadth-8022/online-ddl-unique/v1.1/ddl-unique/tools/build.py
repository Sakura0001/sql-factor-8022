"""Offline, deterministic plan builder. Does not connect to any server."""
import itertools, json, csv, sys
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lanes import a,b,c,d,extra
from expand import expand
import correctness as checks
OUT=ROOT/'pack'
SOURCES=json.loads((ROOT/'source/ddl.json').read_text())
DDL={i['id']:i for i in SOURCES}
with (ROOT/'source/scenarios.tsv').open() as f:
    SC={r[0]:r for r in list(csv.reader(f,delimiter='\t'))[1:]}
assert len(SC)==48 and len(DDL)==89
data={}
def table(name,head,rows):
    data[name]=[head]+rows

def owner(k):
    return dict(K='A',R='B',M='B',P='C',C='D')[k[0]]

def injection(r):
    key=r['id']
    # Keys not overridden below keep the original unique a.
    inp=(3,10,300,33,'charlie')
    why='仅撞旧 ua，原行保持。另跑合法所有者移交，核标记与原键。'
    pre=[]
    checks=['SHOW CREATE TABLE t','SHOW INDEX FROM t','SELECT * FROM t ORDER BY id']
    if key in ('K01','K02','K07','K09','K10','K11','K13','K15','K17','K18','K20','K21','M14'):
        inp=(3,30,100,33,'charlie')
        why='仅撞新 b 或 b+1。核新键生效时机、id=1 和 3 的归属及发布状态。'
    if key in ('K03','K04'):
        inp=(3,30,100,11,'charlie')
        why='完整 (b,v) 重复。另换 v=12，必须不被误判为重复。'
    if key=='K05':
        inp=(3,30,300,11,'charlie')
        why='新 v 重复。另以两行 NULL 做可空对照。'
    if key=='K06':
        inp=(3,30,300,33,'alpZZ')
        why='前三字符 alp 冲突，改为 alXZZ 核对边界。'
    if key=='K08':
        inp=(3,30,300,-11,'charlie')
        why='v 不同但 ABS(v)=11 冲突。'
    if key=='K12':
        inp=(3,30,100,22,'charlie')
        why='两新唯一键分别撞旧 id=1、2，核两个所有者和索引发布原子性。'
    if key=='K16':
        why='原 (a,id) 不重复而新 a 重复，按新键冲突契约核对。'
    if key=='K19':
        inp=(1,30,100,33,'charlie')
        why='旧主键拒绝同 id。另用 id=3、b=100 验证完整复合主键不冲突。'
    if key in ('K22','K23'):
        inp=(3,30,300,33,'ALPHA')
        why='旧二进制区分大小写，目标排序规则下碰撞。核字符字节、目标权重和唯一约束。'
    if key=='K24':
        pre=['UPDATE t SET a=16777216 WHERE id=1']
        inp=(3,16777217,300,33,'charlie')
        why='先验证两整数在目标 FLOAT 下相等，再核转换冲突；若不相等重新选值。'
    if key=='K25':
        pre=["UPDATE t SET s='abcdefgh' WHERE id=1"]
        inp=(3,30,300,33,'abcdefgh2')
        why='严格模式可能先被收窄拒绝。只在允许的非严格会话对照截断后的冲突，记录警告。'
    if key in ('M04','M05'):
        why='旧键撤销前后各注入，按实际生效顺序判重，撤销后不能继续误拒。'
    if key in ('R13','M07'):
        why='切换前撞旧 a，切换后改用 a_new；未知列错误单列，不能当成冲突。'
    if key in ('M13','M14'):
        checks=['SHOW CREATE TABLE t_new','SHOW INDEX FROM t_new','SELECT * FROM t_new ORDER BY id']
        why+=' 改名成功查 t_new，失败查 t。'
    if key=='R27':
        return pre,"INSERT INTO t(id,a,b,v,s,pt) VALUES(3,10,300,33,'charlie',POINT(3,10))",why,checks
    if key[0]=='P':
        if key=='P14':
            inp=(3,30,100,33,'charlie')
            why='(b,p) 相同而 (id,p) 不同。另设 p=2，应允许同 b。'
        else:
            why='(a,p) 撞旧键，核分区归属与总表。'
        if key in ('P12','P13'):
            checks+=['SELECT * FROM swap_t ORDER BY id']
            why='交换前后分别判定键所有者，两个表的行合并后不重不漏。'
        if key=='P15': return [],'', '非法分区键定义对照，核失败不残留。',checks
        return pre,"INSERT INTO t(p,id,a,b,v,s) VALUES(1,"+','.join(map(repr,inp))+')',why,checks
    if key[0]=='C':
        why={'C01':'瞬时对照，比较变更前后旧键拒绝。',
             'C02':'共享锁阻写，写排队到新键发布后再执行。',
             'C03':'算法与锁组合拒绝，核原定义原行不变。',
             'C04':'排他锁阻塞及释放后重试。',
             'C05':'查询建表后对照 dst 与源表两行。',
             'C06':'源内常量造成目标键冲突，核 dst 无半成品。'}[key]
        if key in ('C02','C04'):inp=(3,30,100,33,'charlie')
        else:
            return [],'',why,checks+(['SHOW TABLES'] if key=='C06' else ['SELECT id,a,b FROM dst ORDER BY id'] if key=='C05' else [])
    return pre,'INSERT INTO t(id,a,b,v,s) VALUES('+','.join(map(repr,inp))+')',why,checks

jobs=[]
def job(key,lane,level,kind,ref,phase,desc,us=''):
    if not us:
        if kind=='筛选':
            us='U02'
        elif kind=='交叉':
            op=desc.split()[0]
            us={'undo':'U08','remove':'U06','transfer':'U11 U16','fix':'U07',
                'reject':'U03','reuse':'U27','swap':'U26 U27','save':'U09'}.get(op,'U15 U38')
            if ref=='P14':us+=' U34'
            if phase=='PUBLISH':us+=' U17'
        else:
            us={'K':'U05 U13','P':'U34','R':'U03','M':'U17','C':'U02'}[ref[0]]
            us={'K03':'U28','K04':'U28','K05':'U29','K06':'U31','K07':'U35',
                'K08':'U32','K09':'U32','K10':'U32','K11':'U32','K12':'U19','K13':'U35',
                'K14':'U03','K19':'U04','K21':'U18','K22':'U30','K23':'U30','K24':'U33','K25':'U33',
                'M02':'U35','M03':'U35','M04':'U35','M05':'U35','M14':'U17 U18','C06':'U14'}.get(ref,us)
    assert set(us.split())<=SC.keys()
    jobs.append([key,lane,level,kind,ref,phase,desc,us])
def matrix():
    paths=[]
    for r in SOURCES:
        k=r['id']
        lane=owner(k)
        for mode,short in [('sql','BASE'),('lockonly','NONE'),('online','INPLACE')]:
            if not r[mode]:continue
            errno,change=r[mode+'_ref']
            name=f'S-{k}-{short}'
            paths.append([name,lane,r['name'],'; '.join(r['init']).replace('\n',' '),r[mode],errno,{None:'-',True:'变化',False:'未变'}[change]])
            job(name,lane,'P0' if k in ('K01','R01','P14','C03') else 'P1','筛选',k,'CONTROL',r['name']+' / '+short)
    assert len(paths)==253
    table('paths',['任务','组','操作','独立初态','DDL','8.0.22参考错误码','参考表ID'],paths)
    probes=[]
    for r in SOURCES:
        k=r['id']
        lane=owner(k)
        pre,op,why,checks=injection(r)
        ref='INPLACE' if r.get('online_ref',[1])[0]==0 else 'BASE'
        probes.append(['J-'+k,lane,r['name'],'S-'+k+'-'+ref,'; '.join(pre),op,why,'; '.join(checks)])
        job('J-'+k,lane,'P0' if k in ('K01','K12','K18','K21','R01','R04','R06','R28','P14','M14') else 'P1','注入',k,
            'CONTROL' if not op else 'PUBLISH' if k.startswith('M') or k in ('P12','P13','C02','C04') else 'SCAN',why)
    table('inject',['任务','组','操作','优先路径','DDL前补充','B注入','区分点','终态检查'],probes)
    for lane,keys,ops,phases,levels in [
        ('A','K01 K02 K13 K21','undo remove transfer fix','SCAN APPLY PUBLISH','RC RR'),
        ('B','R01 R04 R06 R08 R28','reject reuse swap save','SCAN APPLY PUBLISH','RC RR'),
        ('C','K01 P14','t1 t2 r1 r2','SCAN APPLY PUBLISH','RC RR')]:
        for k,o,p,i in itertools.product(*[x.split() for x in (keys,ops,phases,levels)]):
            job('-'.join(['X',lane,k,o,p,i]),lane,'P1','交叉',k,p,o+' '+i)
    for ratio,dist,tx in itertools.product([0,10,50,100],['one','many'],[1,5]):
        if ratio==0 and dist=='many':continue
        job(f'X-D-R01-{ratio}-{dist}-{tx}','D','P2','容量','R01','SCAN',f'{ratio}% {dist} batch={tx}','U46 U47')
    assert len([j for j in jobs if j[0].startswith('X-')])==278

def scripts():
    index=[]
    scripted={}
    for lane,lib in zip('ABCD',[a,b,c,d]):
        lines=['# '+lane+' 组专项步骤','','先读 PLAN.md 的调度和停止条件。步骤中的 A、B、C 为数据库连接。# 行为调度指令，优先于默认时序。每例重新建独立初态。','']
        for case in lib.cases()+extra.cases(lane,DDL):
            cid,k=case['id'],case['ddl']
            assert cid.startswith(lane) and k in DDL and case['steps'] and case['checks'] and case['expect']
            assert case['u'] and set(case['u'])<=SC.keys()
            us=' '.join(case['u'])
            job(cid,lane,case['priority'],'专项',k,case['phase'],case['title'],us)
            scripted[cid]=checks.make(jobs[-1],case['expect'])
            index.append([cid,lane,k,us,case['phase'],case['title']])
            lines+=['## '+cid+' '+case['title'],'',f"{case['priority']} · {k} · {us} · {case['phase']}",'','**初态**','','```sql']
            lines+=[q.rstrip(';')+';' for q in (case['init'] or DDL[k]['init'])]
            lines+=['```','','**会话 A 待发 DDL**','','```sql',(case['alter'] or DDL[k]['sql']).rstrip(';')+';','```','','**时序**','']
            for n,(role,s) in enumerate(case['steps'],1):
                assert role in ['#','B','C']
                lines+=[f'{n}. '+(s if role=='#' else f'会话 {role} · ``{s}``')]
            lines+=['','**独立会话读回**','','```sql']+[s.rstrip(';')+';' for s in case['checks']]+['```','',case['expect'],'',checks.brief(scripted[cid]),'']
        data[lane+'.md']='\n'.join(lines).rstrip()+'\n'
    table('scripts',['任务','组','路径','场景','阶段','专项'],index)
    trace=[]
    for u,row in SC.items():
        ids=[i[0] for i in index if u in i[3].split()]
        assert ids,u
        trace.append(row+[' '.join(ids)])
    table('trace',list('编号 优先级 动作 判据 专项任务'.split()),trace)

    return scripted

def as_records(name):
    return [dict(zip(data[name][0],row)) for row in data[name][1:]]

def validation(scripted):
    linked={r['任务']:r['预期'] for r in as_records('cross')}
    linked.update({r['任务']:r['区分点'] for r in as_records('inject')})
    linked.update({r['任务']:r['终态与判据'] for r in as_records('history')})
    for r in as_records('paths'):
        linked[r['任务']]='从本例 seed 独立推导，未变列与原行逐一相符。成功按以下定义核转换，拒绝则逐列保留旧值。'+r['DDL']
    rows=[]
    for j in sorted(jobs,key=lambda r:(r[2],r[1],r[0])):
        k=j[0]
        rows.append(scripted[k] if k in scripted else checks.make(j,linked[k]))
    table('validation',list(rows[0]),[list(row.values()) for row in rows])
    return {r['任务']:r for r in rows}

def build():
    jobs.clear()
    matrix()
    scripted=scripts()
    table('cross',['任务','路径','阶段','隔离','顺序步骤','预期'],expand(jobs))
    from history_pack import build_extra
    assert len(jobs)==700
    build_extra(job,table,{j[0] for j in jobs})
    from shortlist import render
    proof=validation(scripted)
    data['first.md']=render(as_records('history'),proof)
    assert len({r[0] for r in jobs})==len(jobs)
    table('jobs',['任务','组','级别','类别','DDL','阶段','内容','场景'],sorted(jobs,key=lambda x:(x[1],x[2],x[0])))
    return data

if __name__=='__main__':
    import io
    assert sys.argv[1:] in ([],['--write'])
    for name,content in build().items():
        if isinstance(content,str): s=content
        else:
            f=io.StringIO()
            csv.writer(f,delimiter='\t',lineterminator='\n').writerows(content)
            s=f.getvalue()
            name+='.tsv'
        if '--write' in sys.argv:(OUT/name).write_text(s,encoding='utf8')
        assert (OUT/name).read_text(encoding='utf8')==s,name
    print(len(jobs),'tasks',Counter(r[1] for r in jobs),Counter(r[2] for r in jobs))
