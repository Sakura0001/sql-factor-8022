"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e07r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e07r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==12 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==3
assert sum(x.get('core_review',{}).get('batch')=='E07R1' for x in items.values())==3
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E07R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e07r1/' not in md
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
        restricted=b['citation']=='candidate'
        if restricted:
            assert b['next_check'] is None and b['initial_state'] is None and not criteria
            assert b['gap'] in section
        else:
            assert b['next_check'] in section and b['initial_state'] in md,key
        for e in b['history']:
            addr=(e['run'],e['seq'])
            expected.remove(addr)
            x=raw(e['run'])[e['seq']]
            assert x['conn']==e['conn'] and e['bound']==(addr in criteria)
            ref=e['run']+'#'+str(e['seq'])+'`'
            excerpt=b['scope'].split(ref)[1].split('work/evidence/')[0]
            assert 'errno='+str(x['errno']) in excerpt and e['conn'] in excerpt
            if x.get('rows'):assert repr(x['rows']) in excerpt
            assert ('绑定 expect_errno=' in excerpt)==e['bound']
            steps+=1
            assert e['run'] in section and f"{e['conn']}#{e['seq']}" in section
            if not e['bound']:
                assert 'sql' not in e and 'criterion' not in e
                continue
            bound+=1
            expected_fields={a:x[a] for a in ('expect_errno','expect_rows') if x.get(a)!=None}
            assert e['criterion']==expected_fields
            assert b['scope'] in section
            assert 'expect_errno='+str(e['criterion']['expect_errno']) in excerpt
            for field in e['criterion']:
                assert x[field.removeprefix('expect_')+'_ok'] is True
        assert not expected



assert (steps,bound,obs,raw.cache_info().currsize)==(22,3,2,2)
assert len({(e['run'],e['seq']) for b in dest.values() for e in b['history']})==20
assert not any(x in text for x in ('@localhost','/Users/','SET GLOBAL','DROP DATABASE','总行数不变','物理文件不存在'))
reviewed=[k for k,v in items.items() if v.get('core_review')]
assert len(reviewed)>=102 and sum(len(catalog[k]['branches']) for k in reviewed)>=798
assert sum(b['next_check'] is None for b in dest.values())==8
c='15.1-CREATE-LOGFILE-GROUP#B'
assert '已存在同名' in dest[c+'5']['gap']
assert '1048575' in dest['15.1-ALTER-LOGFILE-GROUP#B2']['gap']
assert '依赖' in dest['15.1-DROP-LOGFILE-GROUP#B2']['gap']
assert "ENGINE='NDB'" in dest[c+'6']['scope']
seen=set()
for i,errs in [(2,[3658,3658]),(3,[1064,1064]),(4,[3658]),(6,[1286,1286,1286,1286,3658])]:
    s=dest[c+str(i)]['next_check']
    assert list(map(int,re.findall('预期错误 ([0-9]+)',s)))==errs
    groups=re.findall(r'```sql\n(.*?)\n```',s,re.S)
    assert len(groups)==len(errs)
    for g in groups:
        pre,stmt,diagnostic,post=g.splitlines()
        name=stmt.split()[3]
        assert name not in seen and name.startswith('e07_lg_')
        seen.add(name)
        assert stmt in src[c+str(i)]['next_check']
        assert diagnostic=='SHOW WARNINGS;'
        assert pre==post==f"SELECT COUNT(*) FROM information_schema.FILES WHERE LOGFILE_GROUP_NAME='{name}';"
assert len(seen)==10 and 'e07_lg_cap2' in seen
print('PASS E07R1 3 topics, 12 branches, 22 references, 20 distinct steps, 3 bound errors, 10 diagnostic sequences, 8 candidate-only,',links,'local links')
