"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e14r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e14r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==10 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E14R1' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E14R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e14r1/' not in md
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
        assert '../../../tx/'+sid+'.md' in md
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
        if not b['next_check']:
            assert key in ['15.3-XA-COMMIT#B4','15.3-XA-COMMIT#B5','15.3-XA-ROLLBACK#B5']
            assert '```sql' not in section
            continue
        case=b['next_check']
        assert case in section and 'SET SESSION' not in case
        sql=case.split('```sql')[1].split('```')[0]
        assert 'information_schema.TABLES' in sql.split('CREATE TABLE')[0]
        assert 'information_schema.TABLES' in sql.split('DROP TABLE')[-1]
        role=None
        for line in sql.splitlines():
            if line.startswith('-- c1'):role=1
            if line.startswith('-- c2'):role=2
            if line.startswith(('XA ', 'CREATE ', 'DROP ', 'INSERT ')):assert role==1,(key,line)
        assert 'c2' in sql
assert (steps,obs,raw.cache_info().currsize)==(174,4,9)
def case(k):return dest['15.3-XA-'+k]['next_check']
assert 'WHERE a IN (5,6) ORDER BY a;' in case('COMMIT#B1')
assert "[1,6,0,'e14_a3']" in case('COMMIT#B2')
def order(k,*parts):
    s=case(k).split('```sql')[1]
    for part in parts:
        assert part in s,(k,part)
        s=s.split(part,1)[1]
order('COMMIT#B2','XA PREPARE','XA RECOVER;', 'XA ROLLBACK','XA RECOVER;', 'WHERE a=3;')
order('COMMIT#B3',"XA END 'e14_a1';","XA PREPARE 'e14_a1';","XA COMMIT 'e14_a1';",'WHERE a=1;', "XA ROLLBACK 'e14_a1';",'WHERE a=1;')
order('ROLLBACK#B1','XA PREPARE','XA ROLLBACK','XA RECOVER;','WHERE a=1;')
order('ROLLBACK#B2',"XA PREPARE X'00';",'XA RECOVER CONVERT XID;', "XA ROLLBACK X'0078FF';",'XA RECOVER CONVERT XID;', "XA ROLLBACK X'00';",'XA RECOVER CONVERT XID;', 'WHERE a=4;')
order('ROLLBACK#B3','SELECT TABLE_NAME,ENGINE','XA START','XA ROLLBACK','WHERE id=1;','XA PREPARE','XA ROLLBACK','WHERE id=1;','WHERE a=5;')
order('ROLLBACK#B4',"XA PREPARE X'7831';",'XA RECOVER;', 'XA RECOVER CONVERT XID;', "XA ROLLBACK X'7831';", "XA PREPARE X'0078FF';",'XA RECOVER CONVERT XID;', 'XA RECOVER;', "XA ROLLBACK X'0078FF';", 'WHERE a=5;')
assert '[1,3,0,原始字节 00 78 FF]' in case('ROLLBACK#B4')
for p in paths[1:]:
    assert not re.search(r'\bKILL\b|CONNECTION_ID\(|root@',p.read_text()),p
reviewed=[k for k,v in items.items() if v.get('core_review')]
assert len(reviewed)>=116 and sum(len(catalog[k]['branches']) for k in reviewed)>=864
print('PASS E14R1 2 topics, 10 branches, 7 static designs, 174 refs, 0 bound, 9 runs,',links,'links')
