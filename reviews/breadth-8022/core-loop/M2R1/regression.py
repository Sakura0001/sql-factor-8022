"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/m2r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/m2r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==65 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==10
assert sum(x.get('core_review',{}).get('batch')=='M2R1' for x in items.values())==10
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='M2R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/m2r1/' not in md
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
assert (steps,bound,obs,raw.cache_info().currsize)==(625,3,49,15)
assert sum(b['citation']=='restricted' for b in dest.values())==2
assert sum(b['citation']=='candidate' and not b['history'] for b in dest.values())==4
assert sum(len(b['criteria_steps']) for b in dest.values())==3
assert sum(bool(b.get('core_review')) for b in items.values())>=79
checks={'15.5-PREPARE#B4':['WHERE a ? 1','WHERE ? = ?','1064'],
'15.5-PREPARE#B5':['prepared-supp #31–32','1295'],
'15.5-EXECUTE#B4':['无行集','SELECT @out','-99','1329','1172'],
'15.5-EXECUTE#B7':['Com_stmt_reprepare','1146','(2,20,7)'],
'15.5-DEALLOCATE-PREPARE#B5':['EXECUTE sp1 得 42','1243'],
'15.7-SET#B5':['9、8','1229'],
'15.7-SET-NAMES#B4':['utf8mb4、latin1、utf8mb4、latin1_swedish_ci','E9','C3A9'],
'15.7-SHOW-WARNINGS#B6':['1146','总数 4'],
'15.7-SHOW-ERRORS#B4':['SELECT @@error_count,@@warning_count','(1,1)'],
'15.7-SHOW-CREATE-TABLE#B4':['INT PRIMARY KEY','下一值 3'],
'15.7-SHOW-INDEX#B4':['ALTER TABLE d.t ALTER INDEX k1 INVISIBLE','两行'],
'15.8-EXPLAIN#B4':['FORMAT=JSON','1235']}
for key,parts in checks.items():
    for part in parts: assert part in dest[key]['next_check'],(key,part)
assert all(x not in text for x in ('INT PK','CALL p(?)','DROP DATABASE','/tmp/','按 8.0.22 实际'))
print('PASS 10 topics, 65 branches, 625 references, 15 runs, 3 bound, 49 observed,',links,'local links')
