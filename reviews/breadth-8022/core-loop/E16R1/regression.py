"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e16r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e16r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==12 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E16R1' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E16R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e16r1/' not in md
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
            if entry['bound']:
                bound+=1
                assert run.endswith('/R6/show-tables.json')
                assert (key,n,x['conn'],x['errno']) in [('15.7-SHOW-TABLES#B6',41,'c2',1046),('15.7-SHOW-TABLES#B7',38,'c1',1064)]
                assert entry['criterion']=={'expect_errno':x['errno']}
            steps+=1
        assert not expected
        if key.endswith('COLUMNS#B5'):
            assert not b['next_check'] and '\x60\x60\x60sql' not in section
            continue
        case=b['next_check']
        assert case in section
        sql=case.split('\x60\x60\x60sql')[1].split('\x60\x60\x60')[0]
        lines=[line for line in sql.splitlines() if line and not line.startswith('--')]
        assert lines[0]=='USE e16db;' and 'SELECT DATABASE();' in lines
        assert all(l.endswith(';') and (l=='SHOW WARNINGS;')==(j%2==1) for j,l in enumerate(lines)),key
        assert lines[-1]=='SHOW WARNINGS;' and 'information_schema.TABLES' in lines[-2]
        if 'COLUMNS' in sid:
            assert 'COLUMN_DEFAULT, EXTRA' in sql
        if key.endswith('TABLES#B6'):
            c1=sql.split('-- c1（')[1].split('-- c0（')[0]
            assert c1.count('SELECT DATABASE();')==2 and '\nUSE ' not in c1
        if key.endswith('TABLES#B3'):
            assert '1=1 2（t1,v1）' in case
        if key.endswith('COLUMNS#B3'):
            for t in ('IS NULL 命中 id,b,c（3）',"='YES' 命中 b,c（2）","='' 命中 a,b,c（3）",'b VARCHAR(20), c INT'):
                assert t in case
        if key.endswith(('COLUMNS#B2','COLUMNS#B4')):
            assert 'SELECT TABLE_NAME, ENGINE' in sql
assert (steps,obs,bound,raw.cache_info().currsize)==(176,8,2,9)
assert 'select,insert,update,references' not in text and '@localhost' not in text
assert raw('work/evidence/R4/show-columns.json')[40]['rows']==[['q','int','YES','',None,'NULL']]
assert [len(raw('work/evidence/R6/show-tables.json')[n]['rows']) for n in range(19,26)]==[5,5,3,2,1,0,6]
print('PASS E16R1 2 topics 12 branches 176 refs 2 bound errors 11 designs',links,'links')
