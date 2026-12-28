"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e01r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e01r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==49 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==7
assert sum(x.get('core_review',{}).get('batch')=='E01R1' for x in items.values())==7
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E01R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e01r1/' not in md
    for old in catalog[sid]['branches']:
        key=old['branch_id']
        b=dest[key]
        section=md.split('### '+key.split('#')[1]+' · ')[1].split('\n### ')[0]
        assert b['citation']==old['citation']
        obs+=b['citation']=='observed'
        expected={(e['run'],n) for e in old['evidence'] for n in e['seq']}
        criteria={(e['run'],e['seq']) for e in (old.get('claim_review') or {}).get('criteria_steps',[])}
        assert len(b['history'])==len(expected)
        restricted=key in ('15.1-DROP-PROCEDURE#B3','15.1-DROP-FUNCTION-STORED#B3')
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
            expected_fields={a:x['expect_'+a] for a in ('errno','rows') if x.get('expect_'+a)!=None}
            if key=='15.1-CREATE-PROCEDURE#B1' and e['seq'] in (4,5):
                expected_fields['rows']=[['〔含定义者信息，原字段省略〕' if isinstance(v,str) and '@' in v else v for v in row] for row in expected_fields['rows']]
            assert e['criterion']==expected_fields
            assert b['scope'] in section
            assert json.dumps(e['criterion'],ensure_ascii=False) in b['scope']
            for field in e['criterion']:
                assert x[field.removeprefix('expect_')+'_ok'] is True
        assert not expected

assert (steps,bound,obs,raw.cache_info().currsize)==(414,103,20,18)
assert text.count('〔含定义者信息，原字段省略〕')==6
assert not any(x in text for x in ('@localhost','DEFINER=`','/Users/','DROP DATABASE','CALL 1'))
assert len({b['next_check'] for b in dest.values() if b['next_check']})==47
assert all('work/evidence/' not in (b['next_check'] or '') for b in dest.values())
assert sum(bool(v.get('core_review')) for v in items.values())>=86
checks={'15.1-CREATE-PROCEDURE#B2':['@io=7','(5,12)','1318','1414'],
'15.1-ALTER-PROCEDURE#B6':['multi','MODIFIES SQL DATA','p(9)'],
'15.1-DROP-PROCEDURE#B2':['ROLLBACK','11','10'],
'15.1-CREATE-FUNCTION-STORED#B4':['1320','1415','1422','1314'],
'15.1-ALTER-FUNCTION#B5':['1064','SELECT f1()'],
'15.1-DROP-FUNCTION-STORED#B2':['v3','1356'],
'15.2-CALL#B6':['CALL pins(3); SELECT ROW_COUNT()'],
'15.2-CALL#B9':['INSERT INTO trig','(1,11)']}
for k,tokens in checks.items():
    assert all(x in dest[k]['next_check'] for x in tokens)
print('PASS 7 topics, 49 branches, 414 references, 18 runs, 103 bound, 20 observed,', links,'local links')
