"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/d03br1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/('15.2-'+name+'.md')).read_text()
src=records(root/'breadth-work/d03br1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==79 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==12
assert sum(x.get('core_review',{}).get('batch')=='D03bR1' for x in items.values())==12
paths=[docs/'README.md',docs/'dml-subqueries.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='D03bR1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/d03br1/' not in md
    for old in catalog[sid]['branches']:
        key=old['branch_id']
        b=dest[key]
        section=md.split('### '+key.split('#')[1]+' · ')[1].split('\n### ')[0]
        assert b['citation']==old['citation']
        obs+=b['citation']=='observed'
        expected={(e['run'],n) for e in old['evidence'] for n in e['seq']}
        criteria={(e['run'],e['seq']) for e in (old.get('claim_review') or {}).get('criteria_steps',[])}
        assert len(b['history'])==len(expected)
        assert b['next_check'].split('独立库按本主题')[0].split('先保存会话 cte_max_recursion_depth')[0].strip() in section,key
        for e in b['history']:
            addr=(e['run'],e['seq'])
            expected.remove(addr)
            x=raw(e['run'])[e['seq']]
            assert all(x.get(f)==e[f] for f in ('sql','conn','errno','rows'))
            assert (e['errno']==3636 or e['sql'] in section) and e['run'] in section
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
        if 'WITH-RECURSIVE' in key:
            assert '1000 毫秒' in b['initial_state'] and '1000 毫秒' in b['next_check']
            assert 'FROM cte)' not in b['next_check']
assert (steps,bound,obs)==(748,168,35)
assert sum(len(x['criteria_steps']) for x in dest.values())==169
assert sum(len(e.get('criterion',{}))==2 for b in dest.values() for e in b['history'])==67
assert len(dest['15.2-CORRELATED-SUBQUERY#B4']['criteria_steps'])==4
assert dest['15.2-CORRELATED-SUBQUERY#B4']['citation']=='observed'
assert dest['15.2-WITH#B5']['scope'].endswith('{"expect_errno": 0}')
checks={'IN-SUBQUERY':['IN 只留 1，NOT IN 留 2、4','F,U,U,U','2、3、4'],
'EXISTS-SUBQUERY':['(1,0,0,1)','各一次'],'QUANTIFIED-SUBQUERY':['F,U,U','(1,NULL,0,0)'],
'ROW-SUBQUERY':['F,T,T,U','(NULL,NULL,1)'],'SUBQUERIES':['(1,20),(3,30)','3815、3102、1064'],
'SCALAR-SUBQUERY':['varchar、5、YES','(0,NULL,1,0)'],
'CORRELATED-SUBQUERY':['(1,2),(2,2)',"(2,2,'b')",'仅开关判据','@saved_os'],
'DERIVED-TABLE':['目标未列在 USING','(1,30),(2,30),(3,30)'],
'LATERAL-DERIVED-TABLE':['(3,NULL)','RIGHT JOIN 核 1054','LEFT JOIN 核 1054'],
'UNION':['三行','1172','1222','类型和宽度综合各块'],
'WITH':['1146','(1,11),(3,30)'],'WITH-RECURSIVE':['深度 2','WHERE c.n<3','1、2、3','3、6、12']}
for name,parts in checks.items():
    for part in parts: assert part in topic(name),(name,part)
print('PASS 12 topics, 79 branches, 748 links to',raw.cache_info().currsize,'runs, 168 distinct bindings, 169 references, 67 dual criteria, 35 observed,',links,'local links')
