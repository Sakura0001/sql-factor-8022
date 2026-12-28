"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e10'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e10/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==5 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==1
assert sum(x.get('core_review',{}).get('batch')=='E10' for x in items.values())==1
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E10' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e10/' not in md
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
        assert b['next_check'] is None and b['initial_state'] is None and b['gap'] in section
        for e in b['history']:
            addr=(e['run'],e['seq'])
            expected.remove(addr)
            x=raw(e['run'])[e['seq']]
            assert x['conn']==e['conn']=='c1' and e['bound']==(addr in criteria)
            ref=e['run']+'#'+str(e['seq'])+'`'
            excerpt=b['scope'].split(ref)[1].split('work/evidence/')[0]
            assert 'errno='+str(x['errno']) in excerpt and e['conn'] in excerpt
            assert ('绑定 errno=' in excerpt)==e['bound']
            assert 'sql' not in e
            if e['bound']:
                assert x['errno_ok'] is True and e['criterion']=={'expect_errno':x['errno']}
                bound+=1
            else:assert 'criterion' not in e
            steps+=1
        assert not expected
assert (steps,bound,obs,raw.cache_info().currsize)==(5,0,4,1)
sid='15.1-ALTER-INSTANCE'
assert '未实测任何动作' not in items[sid]['gaps']
for p in paths[1:]:
    assert not re.search(r'```sql|ALTER INSTANCE (?:DISABLE|ENABLE|ROTATE|RELOAD)|具备 ALTER 权限|未实测任何动作',p.read_text(),re.I)
def entry(n):
    return dest[f'{sid}#B{n}']
assert [x['seq'] for n in range(1,6) for x in entry(n)['history']]==[41,40,47,48,39]
assert '3185' in entry(1)['scope'] and '3185' not in entry(2)['scope']
assert '默认形式' in entry(3)['scope'] and '8.0.21' in entry(3)['gap']
assert '关闭方向' in entry(4)['scope'] and '开启方向' in entry(4)['scope']
assert '1064' in entry(5)['scope'] and '8.0.24+' in entry(5)['gap']
reviewed=[k for k,v in items.items() if v.get('core_review')]
assert len(reviewed)>=108 and sum(len(catalog[k]['branches']) for k in reviewed)>=823
from collections import Counter
counts=Counter()
branches=Counter()
for key,item in items.items():
    if not key.startswith(('15.1-','15.2-')):continue
    m=item['core_review']
    assert item['target']=='8.0.22' and m['status']=='document_checked'
    assert (root/m['topic_path']).is_file() and (root/m['review_path']).is_file()
    payload=records(root/m['branches_path'],'branch_id')
    ids={k for k in payload if k.startswith(key+'#')}
    assert ids=={b['branch_id'] for b in catalog[key]['branches']}
    for b in catalog[key]['branches']:
        d=payload[b['branch_id']]
        assert b['citation']==d['citation'] and d['criteria_steps']==(b.get('claim_review') or {}).get('criteria_steps',[]),b['branch_id']
    counts[item['module']]+=1
    branches[item['module']]+=len(ids)
assert counts==dict(DDL=47,DML=17,DQL=25) and sum(branches.values())==709
print('PASS E10 1 topic, 5 branches, 5 historical steps, 0 bindings,',links,'links')
print('PASS 89 reviewed IDs and 709 branch identities, citations and criteria',dict(counts),dict(branches))
