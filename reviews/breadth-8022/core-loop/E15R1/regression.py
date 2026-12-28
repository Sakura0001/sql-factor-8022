"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e15r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e15r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==15 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==3
assert sum(x.get('core_review',{}).get('batch')=='E15R1' for x in items.values())==3
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E15R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e15r1/' not in md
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
        assert '../../../admin/'+sid+'.md' in md
        for entry in b['history']:
            run,n=entry['run'],entry['seq']
            expected.remove((run,n))
            x=raw(run)[n]
            assert x['conn']==entry['conn']
            assert entry['bound']==((run,n) in criteria)
            frag=b['scope'].split(run+'#'+str(n)+'`',1)[1].split('work/evidence/')[0]
            assert x['conn'] in frag and ('errno='+str(x['errno'])) in frag,(key,run,n)
            assert not entry['bound'] and not criteria
            steps+=1
        assert not expected
        if key.endswith('#B5'):
            assert not b['next_check'] and '```sql' not in section
            continue
        case=b['next_check']
        assert case in section
        sql=case.split('```sql')[1].split('```')[0]
        lines=[line for line in sql.splitlines() if line and not line.startswith('--')]
        for i,line in enumerate(lines):
            if line.startswith(('SET ','SHOW ')) and line!='SHOW WARNINGS;' or 'WHERE CHARSET_NAME' in line:
                assert lines[i+1:i+2]==['SHOW WARNINGS;'],(key,line)
assert (steps,obs,raw.cache_info().currsize)==(105,14,6)
def case(k):return dest['15.7-'+k]['next_check']
assert 'binary/utf8mb4?' not in text and 'Charser' not in text
assert 'utf16' in dest['15.7-SET-CHARACTER-SET#B5']['gap']
assert '不适用' in case('SET-CHARACTER-SET#B2') and case('SET-CHARACTER-SET#B2').count('\nSET CHARACTER SET DEFAULT;')==2
assert 'SET NAMES utf8mb4;' in case('SET-CHARACTER-SET#B4')
assert '1115' in case('SET-CHARACTER-SET#B3')
assert 'SELECT CHARACTER_SET_NAME, DESCRIPTION, DEFAULT_COLLATE_NAME, MAXLEN FROM information_schema.CHARACTER_SETS;' in case('SHOW-CHARACTER-SET#B4')
assert 'SELECT COLLATION_NAME, CHARACTER_SET_NAME, ID, IS_DEFAULT, IS_COMPILED, SORTLEN, PAD_ATTRIBUTE FROM information_schema.COLLATIONS;' in case('SHOW-COLLATION#B4')
assert 'NO_BACKSLASH_ESCAPES' in case('SHOW-COLLATION#B1')
for i in [2,4]:
    s=case('SHOW-COLLATION#B'+str(i))
    assert "WHERE CHARACTER_SET_NAME='utf8mb4' AND PAD_ATTRIBUTE='NO PAD';" in s and "WHERE Charset='utf8mb4' AND Pad_attribute='NO PAD';" in s
assert "WHERE Collation LIKE 'utf8mb4_0900_ai_ci '" in case('SHOW-COLLATION#B2')
assert not re.search(r'CREATE USER|GRANT EXECUTE|DEFINER\s*=|无特殊权限账号|无权限过滤',text)
inv=json.loads((base/'inventory.json').read_text())
import hashlib
assert hashlib.sha256((root/inv['source']).read_bytes()).hexdigest()==inv['sha256']
for key,seq,count in [('charsets',4,41),('collations',20,272)]:
    x=raw('work/evidence/R4/charset-collation.json')[seq]
    assert inv['seq'][key]==seq and len(inv[key])==len(x['rows'])==count
    for row in x['rows']:
        assert list(inv[key][row[0]])==x['columns'] and list(inv[key][row[0]].values())==row
        if key=='collations':assert inv['by_id'][str(row[2])]==row[0]
assert inv['by_id']['255']=='utf8mb4_0900_ai_ci' and len(inv['by_id'])==272
reviewed=[k for k,v in items.items() if v.get('core_review')]
assert len(reviewed)>=119 and sum(len(catalog[k]['branches']) for k in reviewed)>=879
print('PASS E15R1 3 topics, 15 branches, 12 static designs, 105 refs, 6 runs, 41 charsets, 272 collations,',links,'links')
