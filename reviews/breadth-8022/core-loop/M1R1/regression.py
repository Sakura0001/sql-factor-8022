"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/m1r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/('15.3-'+name+'.md')).read_text()
src=records(root/'breadth-work/m1r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==49 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==9
assert sum(x.get('core_review',{}).get('batch')=='M1R1' for x in items.values())==9
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='M1R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/m1r1/' not in md
    for old in catalog[sid]['branches']:
        key=old['branch_id']
        b=dest[key]
        section=md.split('### '+key.split('#')[1]+' · ')[1].split('\n### ')[0]
        assert b['citation']==old['citation']
        obs+=b['citation']=='observed'
        expected={(e['run'],n) for e in old['evidence'] for n in e['seq']}
        criteria={(e['run'],e['seq']) for e in (old.get('claim_review') or {}).get('criteria_steps',[])}
        assert len(b['history'])==len(expected)
        restricted=b['citation']=='restricted'
        if restricted:
            assert b['next_check'] is None and b['initial_state'] is None and not criteria
            assert '仅保留引用' in section
        else:
            assert b['next_check'] in section and b['initial_state'] in md,key
        for e in b['history']:
            addr=(e['run'],e['seq'])
            expected.remove(addr)
            x=raw(e['run'])[e['seq']]
            assert x['conn']==e['conn'] and e['bound']==(addr in criteria)
            steps+=1
            if not restricted:
                assert e['run'] in section and f"{e['conn']}#{e['seq']}" in section
            if not e['bound']:
                assert 'sql' not in e and 'criterion' not in e
                continue
            bound+=1
            assert e['sql']==x['sql'] and e['sql'] in section
            assert e['criterion']=={a:x[a] for a in ['expect_rows','expect_errno'] if x.get(a)!=None}
            assert json.dumps(e['criterion'],ensure_ascii=False) in b['scope']
            for field in e['criterion']:
                assert x[field.removeprefix('expect_')+'_ok'] is True
        assert not expected
assert (steps,bound,obs,raw.cache_info().currsize)==(750,9,4,20)
assert sum(b['citation']=='restricted' for b in dest.values())==2
assert sum(b['citation']=='candidate' and not b['history'] for b in dest.values())==1
assert sum(len(b['criteria_steps']) for b in dest.values())==9
assert sum(bool(b.get('core_review')) for b in items.values())>=69
checks={'START-TRANSACTION':['SELECT @x','75','1146','WITH CONSISTENT SNAPSHOT'],
'COMMIT':['COMMIT AND NO CHAIN RELEASE','1064'],
'ROLLBACK':['1196','101','ROLLBACK AND NO CHAIN RELEASE'],
'SAVEPOINT':['#61','outer_sp','sp3'],
'ROLLBACK-TO-SAVEPOINT':['id=3','1205','#52','inner_sp'],
'RELEASE-SAVEPOINT':['#14','#18','#28','b3','无历史步骤'],
'SET-TRANSACTION':['4、4、5','5、6','1205','1568','1792'],
'LOCK-TABLES':['t AS x','1100','CREATE TRIGGER log_insert','1062'],
'UNLOCK-TABLES':['#66–70','计数 0','#59–65','计数 1']}
for name,parts in checks.items():
    for part in parts: assert part in topic(name),(name,part)
print('PASS 9 topics, 49 branches, 750 links to 20 runs, 9 bound, 4 observed,',links,'local links')
