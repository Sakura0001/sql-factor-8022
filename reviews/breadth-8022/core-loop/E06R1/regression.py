"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e06r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e06r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==16 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==3
assert sum(x.get('core_review',{}).get('batch')=='E06R1' for x in items.values())==3
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E06R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e06r1/' not in md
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
        restricted=key.split('#')[1] in {'15.1-CREATE-TABLESPACE':{'B3'},'15.1-ALTER-TABLESPACE':{'B2','B3','B4','B5'},'15.1-DROP-TABLESPACE':{'B3'}}[sid]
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
            assert not criteria and not e['bound']
            ref=e['run']+'#'+str(e['seq'])+'`'
            excerpt=b['scope'].split(ref)[1].split('work/evidence/')[0]
            assert 'errno='+str(x['errno']) in excerpt and e['conn'] in excerpt
            if x.get('rows'):
                vals=x['rows']
                if e['run']=='work/evidence/B/create-tablespace.json' and e['seq']==7:
                    vals=[[a,'〔数据文件名〕',c,d] for a,_,c,d in vals]
                assert repr(vals) in excerpt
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



assert (steps,bound,obs,raw.cache_info().currsize)==(90,0,13,4)
assert len({(e['run'],e['seq']) for b in dest.values() for e in b['history']})==84
assert not any(x in text for x in ('@localhost','/Users/','SET GLOBAL','DROP DATABASE','Y/N 均','N 与目录 Y 均'))
reviewed=[k for k,v in items.items() if v.get('core_review')]
assert len(reviewed)>=99 and sum(len(catalog[k]['branches']) for k in reviewed)>=786
def actions(verb,n):
    return [None]+[dest[f'15.1-{verb}-TABLESPACE#B{i}']['next_check'] for i in range(1,n+1)]
c,a,d=actions('CREATE',6),actions('ALTER',6),actions('DROP',4)
for v in filter(None,(*c,*a,*d)):
    assert not re.search(r'ENCRYPTION\s*=|ENGINE\s*=\s*NDB|(?:CREATE|ALTER|DROP) UNDO TABLESPACE|\\`',v)
assert 'FILE_BLOCK_SIZE=8192' in c[1] and '1054' in c[1]
assert '3980' in c[2] and c[2].index('SELECT NAME')<c[2].index('SELECT AUTOEXTEND_SIZE')
assert [len(x) for x in re.findall('CREATE TABLESPACE (a+) ',c[4])]==[64,65]
assert 'CREATE TABLESPACE `e06_quoted`' in c[6]
for v,n in [(c[5],1),(d[1],2),(d[2],1)]:
    assert v.count('CREATE TABLESPACE ')==n and v.count('CREATE TABLE ')==n
    assert v.count('ON s.SPACE=t.SPACE')==2*n and v.count('DROP TABLESPACE ')==3*n
    assert v.count('ORDER BY c1')==2*n and v.count('SHOW WARNINGS;')==2*n
assert a[1].count('ON s.SPACE=t.SPACE')==2 and 'e06db/e06_t3' in a[1]
assert a[3] is None and '3185' in a[6] and '未设必然错误' in a[6]
assert 'e06db2/e06_t3' in d[2] and d[4].count('DROP TABLESPACE e06_ts4;')==2
for sid in topics:
    page=(docs/items[sid]['path']).read_text()
    assert all(x not in page+str(items[sid]) for x in ('未实测任何分支','ALTER TABLESPACE 未测','8.0.22 不存在','8.0.22 不支持；','前提　表 t 存在','具备 DROP 权限'))
    if 'ALTER' in sid:assert '目录中的 Y 未测' in page and '3185' in page
print('PASS E06R1 3 topics, 16 branches, 90 references, 84 distinct steps, 4 runs, no bindings, 6 boundaries,',links,'local links')
