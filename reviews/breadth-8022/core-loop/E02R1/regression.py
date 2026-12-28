"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e02r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e02r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==29 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==3
assert sum(x.get('core_review',{}).get('batch')=='E02R1' for x in items.values())==3
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E02R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e02r1/' not in md
    for old in catalog[sid]['branches']:
        key=old['branch_id']
        b=dest[key]
        section=md.split('### '+key.split('#')[1]+' · ')[1].split('\n### ')[0]
        assert b['citation']==old['citation']
        obs+=b['citation']=='observed'
        expected={(e['run'],n) for e in old['evidence'] for n in e['seq']}
        criteria={(e['run'],e['seq']) for e in (old.get('claim_review') or {}).get('criteria_steps',[])}
        assert len(b['history'])==len(expected)
        restricted=key=='15.2-HANDLER#B10'
        if restricted:
            assert b['next_check'] is None and b['initial_state'] is None and len(criteria)==2
            assert b['gap'] in section
        else:
            assert b['next_check'] in section and b['initial_state'] in md,key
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


assert (steps,bound,obs,raw.cache_info().currsize)==(275,48,1,11)
assert len({b['next_check'] for b in dest.values() if b['next_check']})==28
assert not any(x in text for x in ('@localhost','/Users/','DROP DATABASE','WITH READ LOCK','id PK','RL1-do'))
assert all('work/evidence/' not in (b['next_check'] or '') for b in dest.values())
assert sum(bool(v.get('core_review')) for v in items.values())>=89
checks={'DO#B5':['DO 1+1; SELECT ROW_COUNT()', 'SET rc=ROW_COUNT()'],
        'DO#B7':['FOR EACH ROW BEGIN DO 1+1; SET @trg_hit=NEW.id;', '(1,1,-1)','(1,1,1)'],
        'DO#B8':['GET_LOCK(@lk,0)','IS_FREE_LOCK(@lk)'],
        'HANDLER#B1':['HANDLER t CLOSE;', '1109'],
        'HANDLER#B6':['MEMORY','1031','1347'],
        'HANDLER#B7':['ADD COLUMN c INT','(1,10,100,NULL)','TRUNCATE','1109'],
        'HANDLER#B8':['ROLLBACK','COMMIT','(5,50,500)','(4,30,400)'],
        'HANDLER#B11':['1146','1176'],
        'HANDLER#B12':['LAST','NEXT','空集'],
        'INSERT-DELAYED#B3':['1146','INSERT INTO nosuch'],
        'INSERT-DELAYED#B4':['INSERT INTO tmp','REPLACE INTO mi','(1,999)'],
        'INSERT-DELAYED#B7':['v=v+1','(1,11)','(1,99)']}
for k,words in checks.items():
    assert all(w in dest['15.2-'+k]['next_check'] for w in words),k
for n in range(1,9):
    t=dest[f'15.2-INSERT-DELAYED#B{n}']['next_check']
    assert 'DELAYED' in t and re.search('INSERT (?:LOW_PRIORITY |HIGH_PRIORITY )?INTO',t)
print('PASS 3 topics, 29 branches, 275 references, 11 runs, 48 bound, 1 observed,',links,'local links')
