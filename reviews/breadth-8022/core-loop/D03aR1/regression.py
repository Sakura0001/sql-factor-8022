"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/d03ar1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/('15.2-'+name+'.md')).read_text()
src=records(root/'breadth-work/d03ar1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==55 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==7
assert sum(x.get('core_review',{}).get('batch')=='D03aR1' for x in items.values())==7
paths=[docs/'README.md',docs/'dml-subqueries.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='D03aR1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/d03ar1/' not in md
    for old in catalog[sid]['branches']:
        key=old['branch_id']
        b=dest[key]
        section=md.split('### '+key.split('#')[1]+' · ')[1].split('\n### ')[0]
        assert b['citation']==old['citation']
        obs+=b['citation']=='observed'
        expected={(e['run'],n) for e in old['evidence'] for n in e['seq']}
        criteria={(e['run'],e['seq']) for e in (old.get('claim_review') or {}).get('criteria_steps',[])}
        assert len(b['history'])==len(expected)
        assert b['next_check'].split('独立库按本主题')[0].split('固定 InnoDB')[0].strip() in section,key
        for e in b['history']:
            addr=(e['run'],e['seq'])
            expected.remove(addr)
            x=raw(e['run'])[e['seq']]
            assert all(x.get(f)==e[f] for f in ('sql','conn','errno','rows'))
            assert e['sql'] in section and e['run'] in section
            assert e['bound']==(addr in criteria)
            steps+=1
            if not e['bound']:
                assert 'criterion' not in e
                continue
            bound+=1
            assert e['criterion']=={a:x[a] for a in ['expect_rows','expect_errno'] if x.get(a)!=None}
            assert e['sql'] in b['scope']
            for field,value in e['criterion'].items():
                assert (field+'='+str(value).replace('None','NULL')) in b['scope']
        assert not expected
assert (steps,bound,obs)==(505,91,27)
for bad in ['1000000000 之前','CROSS 带 ON 1064','INNER JOIN ON 1=1']:
    assert bad not in text
checks={'SELECT':['(1,2)','SELECT id, * FROM t','1146'],'JOIN':['(4,3)','CROSS JOIN 带 ON 成功','(NULL,2,NULL,NULL)'],
'SELECT-WHERE':['TFU、FFF、UFU','s=0','utf8mb4_bin'],'SELECT-WINDOW':['10,30,5','10,30,35','30,30,35','30,20,35','10,30,5,5,7'],
'SELECT-GROUP-BY':['(NULL,42,4,1)','(NULL,7,1,0)'],'SELECT-ORDER-BY-LIMIT':['2,5,1','4,3,6','EXECUTE s USING @n','18446744073709551616'],
'SELECT-LOCKING-READ':['c3 超时后显式 ROLLBACK','(2,20),(3,30)','改 SKIP LOCKED 空集','(2,NULL)']}
for name,parts in checks.items():
    for part in parts:assert part in topic(name),(name,part)
print('PASS 7 topics, 55 branches, 505 step links to',raw.cache_info().currsize,'runs, 91 bound, 27 observed,',links,'local links')
