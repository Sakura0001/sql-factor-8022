"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e05r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e05r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==11 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E05R1' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E05R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e05r1/' not in md
    for old in catalog[sid]['branches']:
        key=old['branch_id']
        b=dest[key]
        section=md.split('### '+key.split('#')[1]+' · ')[1].split('\n### ')[0]
        assert b['citation']==old['citation']
        obs+=b['citation']=='observed'
        expected={(e['run'],n) for e in old['evidence'] for n in e['seq']}
        criteria={(e['run'],e['seq']) for e in (old.get('claim_review') or {}).get('criteria_steps',[])}
        assert len(b['history'])==len(expected)
        assert b['next_check'] in section and b['initial_state'] in md,key
        assert b['scope'] in section
        for e in b['history']:
            addr=(e['run'],e['seq'])
            expected.remove(addr)
            x=raw(e['run'])[e['seq']]
            assert x['conn']==e['conn'] and e['bound']==(addr in criteria)
            steps+=1
            assert e['run'] in section and f"{e['conn']}#{e['seq']}" in section
            if not e['bound']:
                assert 'sql' not in e and 'criterion' not in e
                continue
            bound+=1
            expected_fields={a:x[a] for a in ('expect_errno','expect_rows') if x.get(a)!=None}
            assert e['criterion']==expected_fields
            assert b['scope'] in section
            assert json.dumps(e['criterion'],ensure_ascii=False) in b['scope']
            for field in e['criterion']:
                assert x[field.removeprefix('expect_')+'_ok'] is True
        assert not expected



assert (steps,bound,obs,raw.cache_info().currsize)==(111,10,8,6)
assert sum(len(e.get('criterion',{}))==2 for r in dest.values() for e in r['history'])==3
assert not any(x in text for x in ('@localhost','/Users/','SET GLOBAL','DROP DATABASE'))
reviewed=[k for k,v in items.items() if v.get('core_review')]
assert len(reviewed)>=96 and sum(len(catalog[k]['branches']) for k in reviewed)>=770
def actions(verb,n):
    return [None]+[dest[f'15.1-{verb}-SPATIAL-REFERENCE-SYSTEM#B{i}']['next_check'] for i in range(1,n+1)]
c,d=actions('CREATE',7),actions('DROP',4)
def defs(s):
    return re.findall(r"GEOGCS\[[^'`]+",s)
w=defs(c[1])[0]
assert len(w)==len(w.encode())==173
assert w.endswith('AXIS["Lat",NORTH],AXIS["Lon",EAST]]')
for v in (*c[1:],*d[1:]):
    for num in re.findall(r"SPATIAL REFERENCE SYSTEM (?:IF (?:NOT )?EXISTS )?'?(-?\d+)",v):
        assert 200001<=int(num)<=200099
    for z in defs(v):
        assert z.count('AXIS[')==2 and z.count('[')==z.count(']')
assert '3712' in c[2] and '1062' in c[2] and '1064' in c[2]
a,b,n,rev,spare=defs(c[3])
assert w==a==n and b==spare and rev==w.replace('AXIS["Lat",NORTH],AXIS["Lon",EAST]','AXIS["Lon",EAST],AXIS["Lat",NORTH]')
assert c[3].index('CREATE SPATIAL REFERENCE SYSTEM 200004')<c[3].index('CREATE OR REPLACE SPATIAL REFERENCE SYSTEM 200004')
assert c[3].count("200001 NAME 'e05 replaced org'")==2 and '核 SQL 名已改为' in c[3]
assert '200010–200026' in c[5] and '单因素结果待核' in c[5]
assert [z.replace('\n','') for z in defs(c[5]) if '\n' in z]==[w]
assert c[6].count("ST_GeomFromText('POINT(1 1)'")==2 and 'WHERE id=2' in c[6]
assert [len(z) for z in re.findall("ORGANIZATION '(o+)'",c[7])]==[256,257]
assert '3923/3924' in c[7] and [len(w+' '*m) for m in (3923,3924)]==[4096,4097]
for i,j in [(1,1),(2,2),(4,3)]:
    assert f'DROP SPATIAL REFERENCE SYSTEM IF EXISTS 20000{j}' in d[i]
    assert 'SELECT id,ST_SRID(pt),ST_AsText(pt)' in d[i] and '每次失败' in d[i]
assert all(x in d[3] for x in ('3548','3519','1064','SHOW WARNINGS'))
print('PASS E05R1 2 topics 11 branches 111 references 6 runs 10 bound 3 dual WKT, LF, length and SRID checks,',links,'local links')
