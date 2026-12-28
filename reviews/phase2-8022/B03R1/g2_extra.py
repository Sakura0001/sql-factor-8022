"""Independent lookup checks and semantic mutations, only in a fresh B03R1 extraction."""
import json
from pathlib import Path
import tempfile

from fix_x05 import extract, repair, narrow_baseline, narrow_x16
from gates import invoke

TRIGGER = 'work/evidence/B/create-trigger.json'
ODKU = 'work/evidence/E/insert-odku.json'
R2 = 'work/evidence/R2/dml-rest/r2-insert-odku.json'
ALTER = 'work/evidence/C/alter-table-columns.json'
VERSION = 'work/evidence/E2/version-misc-extra.json'


def query(base, *args):
    rc, out, err = invoke(base,'lookup.py',*args)
    if rc:
        raise RuntimeError((args,rc,err[:300]))
    data = json.loads(out)
    if data.get('error') or data['mysql'] != '8.0.22':
        raise RuntimeError((args,data.get('error')))
    return data


def card(base, key):
    data = query(base,'--phase2',key,'--citation','behavior','--proof')
    item, = data['items']
    obj = item['phase2']
    assert obj['citation']=='behavior' and obj['citable'] is True
    assert all(f['citable'] and not f.get('validation_errors') for f in obj['facts'])
    return obj, {f['fact_id'].split('.',1)[1]:f for f in obj['facts']}


def pair(fact, group, seq):
    matched = [s for s in fact['resolved_steps'] if s['seq']==seq]
    assert len(matched)==2 and len({s['run_id'] for s in matched})==2
    assert {s['run'] for s in matched} == {f'phase2/evidence/runs/p2-b03r1-group{group}-{side}.json' for side in 'ab'}
    assert all(s['conn']=='c1' and s['errno']==0 for s in matched)
    return matched


def x05(base):
    obj,facts = card(base,'P2-X05')
    expected = ['EXPLAIN 仅观察；未测更多表达式。','EXPLAIN 仅观察；命中行集合不由计划证明。',
                '未测其他更新/删除。','未测其他更新/删除。']
    assert obj['gaps']==expected==[f['gaps'] for f in obj['facts']], 'card-gaps'
    for i, (suffix, table, name) in enumerate([('noindex','t_x05_ni','无索引'),('index','t_x05_i','有索引')]):
        before = facts['baseline-'+suffix]
        after = facts['update-'+suffix]
        assert before['statement']==f'同种子{name}表：更新前 gv=4、gs=4、b*2=4 的 id 集均为 {{2}}。更新前未逐行读回全表。', 'baseline'
        assert after['statement']==f'{name}更新：b 2→5 后旧谓词 gv=4、gs=4 均空；新谓词 gv=10、gs=10、b*2=10 均 {{2}}；行 (1,1,2,2),(2,5,10,10),(3,3,6,6)。', 'delta'
        assert after['conditions']['change']=='id=2 b 2→5'
        for fact in [before,after]:
            assert all(s['sql']==f'INSERT INTO {table}(id,b) VALUES (1,1),(2,2),(3,3)' for s in pair(fact,1,36+i))
            assert all(s['rows']==[['2','2','2']] for s in pair(fact,1,38+i))
        assert all(s['sql']==f'UPDATE {table} SET b=5 WHERE id=2' for s in pair(after,1,42+i))
        assert all(s['rows']==[[None,None,'2','2','2']] for s in pair(after,1,44+i))
        assert all(s['rows']==[[1,1,2,2],[2,5,10,10],[3,3,6,6]] for s in pair(after,1,46+i))


def x16(base):
    obj,facts = card(base,'P2-X16')
    expected = {86:[['2020-02-29','2020-02-01 00:30:00']],88:[[1,'2020-02-29','2020-02-01 00:30:00']],
                90:[[1,'2021-02-28','2020-02-01 00:30:00']],92:[['3','2','2.68']],94:[[1,'3.00',2]],96:[[1,'2.68',2]]}
    for key,start in [('date-path',85),('round-path',91)]:
        f=facts[key]
        assert f['statement'].endswith('本路径 x16.* 步骤零警告，公共 setup.sqlmode 有一条 Warning 3135。'), 'warning-scope'
        for setup in pair(f,3,5):
            assert setup['label']=='setup.sqlmode' and setup['warning_count']==1
            assert [w[:2] for w in setup['warnings']]==[['Warning',3135]]
        for n in range(start,start+6):
            for s in pair(f,3,n):
                assert s['label'].startswith('x16.') and s['warnings']==[] and s['warning_count']==0
                assert s['rows']==expected.get(n)


def run(base,path,seqs,branch,refs,level='behavior'):
    data=query(base,'--run',path,'--seq',','.join(map(str,seqs)))
    assert data['path']==path and data['run']['server']['version']=='8.0.22'
    assert any(b['branch_id']==branch and b['citation']==level for b in data['referenced_by']), 'citation'
    assert all(branch in data['referenced_by_by_seq'][str(n)] for n in refs)
    assert [s['seq'] for s in data['steps']]==list(seqs) and data['next'] is None
    return {s['seq']:s for s in data['steps']}


def q12(base):
    branch='15.1-CREATE-TRIGGER#B2'
    s=run(base,TRIGGER,[30,31,33,34,35,37],branch,[30,31,33,34,35,37],'observed')
    assert not query(base,'--branch',branch,'--citation','behavior','--proof')['items']
    assert all(t['errno']==0 for t in s.values())
    for n,clause in [(30,'FOLLOWS trg_min2'),(34,'PRECEDES trg_min ')]:
        assert 'BEFORE INSERT ON t FOR EACH ROW '+clause in s[n]['sql']
    assert s[31]['sql']=='INSERT INTO t VALUES (11,1)' and s[35]['sql']=='INSERT INTO t VALUES (12,1)'
    assert s[33]['rows']==[[5,'second'],[6,'third']] and s[37]['rows']==[[8,'zeroth'],[9,'second'],[10,'third']], 'log-order'


def q17(base):
    branch='15.2-INSERT-ON-DUPLICATE-KEY-UPDATE#B3'
    for path,ddl,n in [(ODKU,5,49),(R2,3,5)]:
        s=run(base,path,[ddl,ddl+1,n,n+1],branch,[n,n+1])
        assert all(t['errno']==0 for t in s.values())
        assert s[ddl]['sql']=='CREATE TABLE u2(id INT PRIMARY KEY, v INT, UNIQUE KEY uk(v)) ENGINE=InnoDB'
        assert s[ddl+1]['sql']=='INSERT INTO u2 VALUES (1,10),(2,20)', 'seed'
        assert s[n]['sql']=='INSERT INTO u2 VALUES (1,20) ON DUPLICATE KEY UPDATE v=v+1'
        assert s[n+1]['sql']=='SELECT id, v FROM u2 ORDER BY id'
        assert s[n+1]['rows']==[[1,11],[2,20]], 'dual-key'
        if path==R2:
            assert s[n]['expect_errno']==0 and s[n+1]['expect_rows']==[[1,11],[2,20]]


def q18(base):
    s=run(base,ALTER,range(3,13),'15.1-ALTER-TABLE#B1',range(5,13))
    assert s[3]['sql']=="CREATE TABLE t(id INT PRIMARY KEY, a INT UNSIGNED DEFAULT 1 COMMENT 'my column', b VARCHAR(10), c INT) ENGINE=InnoDB"
    assert s[5]['sql']==s[9]['sql']=='ALTER TABLE t ADD COLUMN d INT'
    assert all(t['errno']==(1060 if n==9 else 0) for n,t in s.items())
    assert s[11]['columns']==['z','id','a','y','b','c','d','m1','m2','e'], 'columns'
    assert s[11]['rows']==[[None,1,10,None,'hello',100,None,None,'x',7],[None,2,20,None,'world',200,None,None,'x',7]]
    assert s[12]['sql']=='SHOW CREATE TABLE t' and s[12]['rows'][0][1].count(chr(96)+'d'+chr(96)+' int DEFAULT NULL')==1


def q20(base):
    s=run(base,VERSION,[8,9,10,11],'15.2-INSERT-SELECT#B10',[9,10,11])
    assert s[8]['sql']=='CREATE TABLE dst(id INT PRIMARY KEY, v INT) ENGINE=InnoDB' and s[8]['errno']==0
    for n,op in [(9,'EXCEPT'),(10,'INTERSECT')]:
        assert s[n]['sql']==f'INSERT INTO dst SELECT id,v FROM src {op} SELECT id,v FROM src', 'insert-select'
        assert s[n]['errno']==1064, 'unsupported'
        d=query(base,op)
        assert d['count']==0 and not d['items']
        assert [(x['name'],x['introduced']) for x in d['excluded']]==[(op,'8.0.31')], 'exclusion'
    assert s[11]['sql']=='SELECT * FROM dst' and s[11]['errno']==0 and s[11]['rows']==[], 'dst'


def verify(base):
    for check in [x05,x16,q12,q17,q18,q20]:
        check(base)
        print(check.__name__,'PASS',flush=True)


def mutate(base):
    """Mutate persisted inputs, launch real lookups, reject only the expected invariant failure."""
    count=0

    def reject(check,reason,replacements):
        nonlocal count
        saved = {base/rel:(base/rel).read_bytes() for rel in replacements}
        try:
            for rel,raw in replacements.items():
                assert saved[base/rel]!=raw, rel
                (base/rel).write_bytes(raw)
            try:
                check(base)
            except AssertionError as error:
                if str(error)!=reason:
                    raise
            else:
                raise AssertionError('mutation escaped '+reason)
            _,control=card(base,'P2-C00')
            assert control['binary']['citable']
            count+=1
            print('REJECT',check.__name__,reason,'control OK',flush=True)
        finally:
            for path,raw in saved.items():
                path.write_bytes(raw)

    def lines(rel,key,value,change):
        all_rows=[json.loads(x) for x in (base/rel).read_text().splitlines()]
        item,=[r for r in all_rows if r[key]==value]
        change(item)
        return {rel:''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in all_rows).encode()}

    def step(rel,n,key,value):
        data=json.loads((base/rel).read_text())
        obj,=[s for s in data['steps'] if s['seq']==n]
        assert obj[key]!=value
        obj[key]=value
        return {rel:json.dumps(data).encode()}

    def both(old,new):
        files={}
        for rel in ('phase2/records.jsonl','phase2/fact-bindings.json'):
            text=(base/rel).read_text()
            assert old in text
            files[rel]=text.replace(old,new).encode()
        return files

    reject(x05,'delta',both('无索引更新：b 2→5','无索引更新：b 1→5'))
    reject(x05,'card-gaps',lines('phase2/records.jsonl','id','P2-X05',lambda r:r.update(gaps=[])))
    reject(x05,'baseline',both('更新前未逐行读回全表。','更新前已逐行读回全表。'))
    reject(x16,'warning-scope',both('本路径 x16.* 步骤零警告，公共 setup.sqlmode 有一条 Warning 3135。','所有步骤零警告。'))
    reject(q12,'citation',lines('output/branches.jsonl','id','15.1-CREATE-TRIGGER',
                               lambda r:r['branches'][1].update(citation='behavior')))
    reject(q12,'log-order',step(TRIGGER,37,'rows',[[8,'second'],[9,'zeroth'],[10,'third']]))
    reject(q17,'seed',step(ODKU,6,'sql','INSERT INTO u2 VALUES (1,10),(2,30)'))
    reject(q17,'dual-key',step(ODKU,50,'rows',[[1,10],[2,21]]))
    reject(q18,'columns',step(ALTER,11,'columns',['z','id','a','y','b','c','other','m1','m2','e']))
    reject(q20,'insert-select',step(VERSION,9,'sql','SELECT id,v FROM src EXCEPT SELECT id,v FROM src'))
    reject(q20,'unsupported',step(VERSION,10,'errno',0))
    reject(q20,'dst',step(VERSION,11,'rows',[[1,10]]))
    reject(q20,'exclusion',lines('output/excluded.jsonl','name','INTERSECT',lambda r:r.update(introduced='8.0.22')))
    print(count,'mutations rejected')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        base=extract(Path(tmp)/'work')
        repair(base)
        narrow_baseline(base)
        narrow_x16(base)
        verify(base)
        mutate(base)
        verify(base)
