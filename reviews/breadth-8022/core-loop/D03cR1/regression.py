"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/d03cr1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/('15.2-'+name+'.md')).read_text()
src=records(root/'breadth-work/d03cr1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==41 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==6
assert sum(x.get('core_review',{}).get('batch')=='D03cR1' for x in items.values())==6
paths=[docs/'README.md',docs/'dml-subqueries.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='D03cR1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/d03cr1/' not in md
    for old in catalog[sid]['branches']:
        key=old['branch_id']
        b=dest[key]
        section=md.split('### '+key.split('#')[1]+' · ')[1].split('\n### ')[0]
        assert b['citation']==old['citation']
        obs+=b['citation']=='observed'
        expected={(e['run'],n) for e in old['evidence'] for n in e['seq']}
        criteria={(e['run'],e['seq']) for e in (old.get('claim_review') or {}).get('criteria_steps',[])}
        assert len(b['history'])==len(expected)
        assert b['next_check'].split('每例在独立库')[0].strip() in section,key
        for e in b['history']:
            addr=(e['run'],e['seq'])
            expected.remove(addr)
            x=raw(e['run'])[e['seq']]
            if e.get('reference_only'):
                assert not e['bound'] and addr not in criteria
                assert 'rows' not in e and 'sql' not in e and e['run'] in section
                assert x['errno']==e['errno'] and x['conn']==e['conn']
                steps+=1
                continue
            assert all(x.get(f)==e[f] for f in ('sql','conn','errno','rows'))
            assert e['sql'] in section and e['run'] in section
            assert e['bound']==(addr in criteria)
            steps+=1
            if not e['bound']:
                assert 'criterion' not in e
                continue
            bound+=1
            assert e['criterion']=={a:x[a] for a in ['expect_rows','expect_errno'] if x.get(a)!=None}

            assert json.dumps(e['criterion'],ensure_ascii=False) in b['scope']
            for field in e['criterion']:
                assert x[field.removeprefix('expect_')+'_ok'] is True
        assert not expected
        assert b['initial_state'] in md
        assert '独立环境按以下真实 SQL' not in b['next_check']

assert (steps,bound,obs)==(408,78,26)
assert sum(len(x['criteria_steps']) for x in dest.values())==78
assert dest['15.2-TABLE#B4']['citation']=='observed'
assert len(dest['15.2-TABLE#B4']['criteria_steps'])==1
assert '同事务' not in dest['15.2-TABLE#B5']['next_check']
assert all(x not in text for x in ['/tmp/','/private/','独立环境按以下真实 SQL','@m 保持 -99'])
checks={'DUAL':['INSERT INTO t(id,v) SELECT 1,1','HAVING COUNT(*)=1','1096'],
'PARENTHESIZED-QUERY-EXPRESSIONS':['1、2、2、3、4','3953','1235','仅为 #21 观察'],
'SELECT-INTO':['TABLE u ORDER BY id LIMIT 1 INTO @i,@v,@s','1329','-99','3954','1172','1222'],
'SET-OPERATIONS':['五行','三次','1234','1250','3028','1242'],
'TABLE':['tone(n INT)','tmulti(n INT)','c2 开事务','c1 的 3572','1205','1242','1241'],
'VALUES':['2、1、3','3、2、1','保留 (1,10)','3942','3943','1136']}
for name,parts in checks.items():
    for part in parts: assert part in topic(name),(name,part)
print('PASS 6 topics, 41 branches, 408 links to',raw.cache_info().currsize,'runs, 78 bound, 26 observed,',links,'local links')
