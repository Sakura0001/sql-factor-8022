"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e09r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e09r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==8 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E09R1' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E09R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e09r1/' not in md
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
            if e['seq'] in (41,82) and '/C' in e['run']:
                assert 'Note 1305' in excerpt and x['errno']==0 and x['warnings'][0][:2]==['Note',1305]
            steps+=1
        assert not expected
assert (steps,bound,obs,raw.cache_info().currsize)==(33,2,3,4)
assert len({(e['run'],e['seq']) for b in dest.values() for e in b['history']})==30
reviewed=[k for k,v in items.items() if v.get('core_review')]
assert len(reviewed)>=107 and sum(len(catalog[k]['branches']) for k in reviewed)>=818
c='15.1-CREATE-FUNCTION-LOADABLE#B'
d='15.1-DROP-FUNCTION-LOADABLE#B'
assert '绑定 errno=1126' in dest[c+'1']['scope'] and '返回 5 行' in dest[c+'1']['scope']
assert '绑定 errno=1064' in dest[c+'2']['scope'] and '8.0.29' in dest[c+'2']['scope']
assert '无绑定' in dest[c+'3']['scope'] and '相同库文件引用' in dest[c+'3']['scope']
assert all(x in dest[c+'5']['scope'] for x in ['64 字符','65 字符','存储函数','1059','1124'])
assert dest[d+'1']['scope'].count('Note 1305')==3 and '非限定名' in dest[d+'1']['gap']
assert not re.search(r'```sql|/Users/|/tmp/|[\w-]+\.(so|dll|dylib)\b|@\w+\b',text,re.I)
for p in paths[1:]:
    assert not re.search(r"(?i)SONAME\s+'|[\w-]+\.(so|dll|dylib)\b|具备 (CREATE|DROP) 权限|OR REPLACE",p.read_text())
print('PASS E09R1 2 topics, 8 branches, 33 references, 30 steps, 2 bound errors, 2 attached Notes, 1 independent diagnostic,',links,'links')
