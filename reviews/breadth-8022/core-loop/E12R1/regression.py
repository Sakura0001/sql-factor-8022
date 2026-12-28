"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e12r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e12r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==10 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E12R1' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E12R1' and root/meta['topic_path']==base/item['path']
    assert meta['gaps']==item['gaps']
    page=docs/items[key]['path']
    paths.append(page)
    for k,v in meta.items():
        if k.endswith('_path'):
            assert (root/v).is_file() and v in page.read_text()
links=0
for p in paths:
    for ref in re.findall(r'\]\(([^)\n]+)\)',p.read_text()):
        if ref.startswith(('https:', 'http:','#')):continue
        target=(p.parent/ref.split('#')[0]).resolve()
        assert root in target.parents and target.exists(),(p,ref)
        links+=1
text='\n'.join(p.read_text() for p in base.rglob('*') if p.is_file())
for k,r in dest.items():
    assert r['citation']==src[k]['citation']
from functools import lru_cache
@lru_cache(None)
def raw(run):
    path=(root/'sprint8022'/run).resolve()
    assert (root/'sprint8022/work/evidence') in path.parents
    return {s['seq']:s for s in json.loads(path.read_text())['steps']}
catalog=records(root/'breadth-8022/data/catalog.jsonl','id')
steps=bound=obs=0
for sid in topics:
    md=(base/topics[sid]['path']).read_text()
    assert '../../../../../breadth-work/e12r1/' not in md
    for old in catalog[sid]['branches']:
        key=old['branch_id']
        b=dest[key]
        section=md.split('### '+key.split('#')[1]+' · ')[1].split('\n### ')[0]
        assert b['citation']==old['citation']
        obs+=b['citation']=='observed'
        expected={(e['run'],n) for e in old['evidence'] for n in e['seq']}
        criteria={(e['run'],e['seq']) for e in (old.get('claim_review') or {}).get('criteria_steps',[])}
        assert len(b['history'])==len(expected)
        assert b['scope'] in section
        assert '../../../tx/'+sid+'.md' in md
        assert not criteria and b['citation'] in ('pending','observed')
        assert b['scope'].endswith(src[key]['scope'].split('历史步骤 ',1)[1])
        assert '[xid]' not in md and 'xid 必填' not in b['scope']
        for entry in b['history']:
            run,n=entry['run'],entry['seq']
            expected.remove((run,n))
            x=raw(run)[n]
            assert not entry['bound'] and 'criterion' not in entry
            assert x['conn']==entry['conn']
            frag=b['scope'].split(run+'#'+str(n)+'`',1)[1].split('work/evidence/')[0]
            result='无' if x['rows'] is None else json.dumps(x['rows'],ensure_ascii=False)
            assert x['sql'] in frag and ('rows='+result) in frag and ('errno='+str(x['errno'])) in frag
            assert all('warn='+str(t[1]) in frag for t in x.get('warnings') or [])
            steps+=1
        assert not expected
        s=b['next_check']
        assert s in section and b['initial_state'] in md
        assert '未执行' in s and '已决不再次决议' in s and '8.0.29' in s
        sql=s.split('```sql')[1].split('```')[0]
        lines=sql.splitlines()
        for j,line in enumerate(lines):
            if re.match('^(XA |INSERT |CREATE |DROP |START TRANSACTION|ROLLBACK;)',line):
                assert lines[j+1]=='SHOW WARNINGS;',(key,line)
            if line.startswith('INSERT '):
                assert 'CREATE TABLE '+line.split()[2]+'(' in '\n'.join(lines[:j])
            if sid.endswith('END') and key.endswith(('#B1','#B5')):
                if line.startswith('XA '):assert lines[j-1]=='-- c1'
                if line.startswith('SELECT COUNT(*) FROM e12db.'):assert lines[j-1]=='-- c2 独立观察'
        assert 'DROP TABLE IF EXISTS' not in sql and 'SET GLOBAL' not in sql
assert (steps,obs,raw.cache_info().currsize)==(192,5,7)
def case(sub,n):return dest[f'15.3-XA-{sub}#B{n}']['next_check']
assert 'XA {START|BEGIN} xid' in topic('15.3-XA-START') and 'XA END xid' in topic('15.3-XA-END')
assert 'XA BEGIN' in case('START',1) and case('START',1).count('XA PREPARE ')==2
for qual in ('e12_bx','e12_by'):
    for op in ('START','END','PREPARE','ROLLBACK'):
        assert f"XA {op} 'e12_gx','{qual}',7;" in case('START',2)
assert 'INSERT INTO' not in case('START',3)
assert '1400' in case('START',4) and '1399' in case('START',4)
s=case('START',5)
for size in [64,65]:
    for ch in 'ab':assert "'"+ch*size+"'" in s
assert "'e12_f2','e12_b2',-1" in s and "'e12_f2','e12_b2',4294967295" in s
assert case('END',1).count('-- c2 独立观察')==5 and 'c1 读回' not in case('END',1)
assert 'SUSPEND FOR MIGRATE;' in case('END',2) and '原 XA 保持' not in case('END',3)
assert 'XA RECOVER CONVERT XID;' in case('END',4) and case('END',5).count('-- c2 独立观察')==4
reviewed=[k for k,v in items.items() if v.get('core_review')]
assert len(reviewed)>=112 and sum(len(catalog[k]['branches']) for k in reviewed)>=843
print('PASS E12R1 2 topics, 10 static designs, 192 references, 0 bound, 7 runs, 9 c2 reads,',links,'links')
