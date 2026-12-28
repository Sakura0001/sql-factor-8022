"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e04r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e04r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==21 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==3
assert sum(x.get('core_review',{}).get('batch')=='E04R1' for x in items.values())==3
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E04R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e04r1/' not in md
    for old in catalog[sid]['branches']:
        key=old['branch_id']
        b=dest[key]
        section=md.split('### '+key.split('#')[1]+' · ')[1].split('\n### ')[0]
        assert b['citation']==old['citation']
        obs+=b['citation']=='observed'
        expected={(e['run'],n) for e in old['evidence'] for n in e['seq']}
        criteria={(e['run'],e['seq']) for e in (old.get('claim_review') or {}).get('criteria_steps',[])}
        assert len(b['history'])==len(expected)
        restricted=key=='15.1-DROP-EVENT#B3'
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
            steps+=1
            assert e['run'] in section and f"{e['conn']}#{e['seq']}" in section
            if not e['bound']:
                assert 'sql' not in e and 'criterion' not in e
                continue
            bound+=1
            expected_fields={a:x[a] for a in ('expect_errno','expect_rows') if x.get(a)!=None}
            if e['run']=='work/evidence/R2/readback/event.json' and e['seq']==7:
                expected_fields['expect_rows']=[[row[0],'〔定义者字段已省略〕',row[2]] for row in expected_fields['expect_rows']]
            assert e['criterion']==expected_fields
            assert b['scope'] in section
            assert json.dumps(e['criterion'],ensure_ascii=False) in b['scope']
            for field in e['criterion']:
                assert x[field.removeprefix('expect_')+'_ok'] is True
        assert not expected



assert (steps,bound,obs,raw.cache_info().currsize)==(165,39,15,9)
assert sum(len(e.get('criterion',{}))==2 for r in dest.values() for e in r['history'])==8
assert not any(x in text for x in ('@localhost','/Users/','SET GLOBAL','DROP DATABASE','@`','SET @@'))
assert '〔定义者字段已省略〕' in text
reviewed=[k for k,v in items.items() if v.get('core_review')]
assert len(reviewed)>=94 and sum(len(catalog[k]['branches']) for k in reviewed)>=759
def actions(verb,n):
    return [None]+[dest[f'15.1-{verb}-EVENT#B{i}']['next_check'] for i in range(1,n+1)]
c,a,d=actions('CREATE',8),actions('ALTER',7),actions('DROP',6)
assert 'ENDS 为 NULL' in c[2] and '12 HOUR' in c[2]
assert c[4].count('CREATE EVENT e_min ON SCHEDULE AT CURRENT_TIMESTAMP + INTERVAL 1 HOUR')==2
assert c[4].count('1235')==3 and 'SELECT NOW() FROM log_t' in c[4] and 'AT f_now()' in c[4]
assert [len(x) for x in re.findall(r'CREATE EVENT (a+) ON',c[4])]==[64,65]
assert 'ENABLED' in c[5] and '=2' in c[5] and '=0' in c[5]
assert '20:00:00/+08:00' in c[6] and '12:00:00/+00:00' in c[6]
assert [len(x) for x in re.findall("COMMENT '([cd]+)'",c[7])]==[64,65]
assert '1543' in c[8] and '1543' not in a[7]
assert 'CREATE EVENT e1' in a[2] and '1537' not in a[3] and '1551' in a[3]
assert 'CREATE EVENT d2.e2' in a[4] and '1064' in a[4]
assert 'RENAME TO d2.ev2' in a[7] and 'ALTER EVENT d2.ev2 DO SELECT 9' in a[7] and 'CREATE EVENT d2.ev3' in a[7]
assert 'Note 1305' in d[2] and d[3] is None and 'CREATE EVENT d2.e2' in d[4]
assert 'DROP EVENT IF EXISTS q;' in d[6] and 'SELECT a FROM t' in d[6] and 'CREATE EVENT e04db.qe' in d[6]
print('PASS E04R1 3 topics 21 branches 165 references 9 runs 39 bound 8 dual,',links,'local links')
