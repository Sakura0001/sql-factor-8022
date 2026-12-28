"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e03r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e03r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==15 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E03R1' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E03R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e03r1/' not in md
    for old in catalog[sid]['branches']:
        key=old['branch_id']
        b=dest[key]
        section=md.split('### '+key.split('#')[1]+' · ')[1].split('\n### ')[0]
        assert b['citation']==old['citation']
        obs+=b['citation']=='observed'
        expected={(e['run'],n) for e in old['evidence'] for n in e['seq']}
        criteria={(e['run'],e['seq']) for e in (old.get('claim_review') or {}).get('criteria_steps',[])}
        assert len(b['history'])==len(expected)
        restricted=key in {'15.2-IMPORT-TABLE#B'+str(i) for i in (1,3,4,5)}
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
            assert e['criterion']==expected_fields
            assert b['scope'] in section
            assert json.dumps(e['criterion'],ensure_ascii=False) in b['scope']
            for field in e['criterion']:
                assert x[field.removeprefix('expect_')+'_ok'] is True
        assert not expected



assert (steps,bound,obs,raw.cache_info().currsize)==(115,51,4,6)
assert not any(x in text for x in ('@localhost','/Users/','SET GLOBAL','DROP DATABASE','@pid'))
dml=[i for i in items if i.startswith('15.2-')]
assert len(dml)==42 and all(items[i].get('core_review') for i in dml)
assert sum(len(catalog[i]['branches']) for i in dml)==363
assert sum(bool(v.get('core_review')) for v in items.values())>=91
assert '非临时 MyISAM' in topic('15.2-IMPORT-TABLE')
assert '3608' in dest['15.2-IMPORT-TABLE#B5']['scope']
assert not dest['15.2-IMPORT-TABLE#B4']['history']
assert '1064' in dest['15.2-IMPORT-TABLE#B2']['scope']
from xml.etree import ElementTree as ET
examples=re.findall(r'^\| P(\d+) \| `[^`]+` \| `([^`]+)`',topic('15.2-LOAD-XML'),re.M)
assert len(examples)==10
for n,xml in examples:
    assert '<!DOCTYPE' not in xml.upper() and '<!ENTITY' not in xml.upper()
    try:node=ET.fromstring(xml)
    except ET.ParseError:
        assert n=='8'
        continue
    assert n!='8'
    if n=='4':assert node.findtext('person/fname').encode().hex()=='c3a9'
    if n=='7':assert node.findtext('v')=='7' and node.findtext('s').encode().hex()=='3c783e2679'
def block(n):return dest['15.2-LOAD-XML#B'+str(n)]['next_check'].split('```sql')[1]
assert [block(n).count('LOAD XML ') for n in range(1,10)]==[6,3,2,3,3,2,5,1,1]
assert block(4).count('SELECT person_id,fname,lname FROM person ORDER BY')==3
groups=block(5).split('TRUNCATE TABLE person2;')
assert len(groups)==3 and all(g.count('INSERT INTO person2')==g.count('LOAD XML ')==g.count('SELECT COUNT(*)')==1 for g in groups)
assert 'HEX(s),LENGTH(s),v' in block(6)
assert block(7).count('IGNORE 1 LINES')==2 and 'INTO TABLE xl2' in block(7)
assert 'SET id=@person_id*10' in block(8)
assert "BY 'person'" in block(9)
print('PASS 2 topics, 15 branches, 115 references, 6 runs, 51 bound, 10 XML samples, 42/42 DML topics, 363 branches,',links,'local links')
