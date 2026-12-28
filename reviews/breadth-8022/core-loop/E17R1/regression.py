"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e17r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e17r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==5 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==1
assert sum(x.get('core_review',{}).get('batch')=='E17R1' for x in items.values())==1
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E17R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e17r1/' not in md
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
            if key.endswith('#B5') or 'env-baseline' in run or ('/R5/show-table-status.json' in run and n in (50,51)):
                assert x['sql'] not in frag and ' 行=[' not in frag
            steps+=1
        assert not expected
        if key.endswith('#B5'):
            assert not b['next_check'] and '\x60\x60\x60sql' not in section
            continue
        case=b['next_check']
        assert case in section
        sql=case.split('\x60\x60\x60sql')[1].split('\x60\x60\x60')[0]
        lines=[line for line in sql.splitlines() if line and not line.startswith('--')]
        assert len(lines)%2==0 and all(l.endswith(';') and (l=='SHOW WARNINGS;')==(j%2==1) for j,l in enumerate(lines)),key
        assert 'USE e17db;' in lines and 'SELECT DATABASE();' in lines
        assert "TABLE_SCHEMA IN ('e17db','e17db2')" in lines[-2]
        assert max(j for j,l in enumerate(lines) if 'SELECT TABLE_NAME, ENGINE' in l)>max(j for j,l in enumerate(lines) if l.startswith('CREATE TABLE '))
        if key.endswith('#B1'):
            projection=next(l for l in lines if 'ENGINE, VERSION' in l)
            assert len(projection.split(' FROM ')[0].split(','))==18
            assert lines.count('SELECT COUNT(*) FROM e17db.tt;')==2 and '1146' in case
        if key.endswith('#B2'):
            names=re.findall(r'CREATE TABLE e17db\.(\w+)\(',sql)
            assert [x for x in names if re.fullmatch(r't..*',x)]==['t_innodb','t_myisam','t_1','tx1','t_comp']
            assert [x for x in names if re.fullmatch(r't.1',x)]==['t_1','tx1']
            assert 't_% 命中 '+','.join(names)+'（5）' in case
            assert 't\\_1 命中 t_1（1）' in case
        if key.endswith(('#B3','#B4')):
            assert '@@auto_increment_increment, @@auto_increment_offset' in sql and 'SELECT id FROM' in sql
            assert 'MAX=4' not in case and 'MAX=1' in case
        if key.endswith('#B3'):
            assert [l.split(' = ')[1] for l in lines if l.startswith('SET SESSION')]==['86400;','0;','@saved_expiry;']
            for j,l in enumerate(lines):
                if l.startswith('SET SESSION'):assert lines[j+2]=='SELECT @@information_schema_stats_expiry;'
        if key.endswith('#B4'):
            assert '插 x 后 COUNT=1、MAX=1' in case and 'MAX=SQL NULL' in case
assert (steps,obs,bound,raw.cache_info().currsize)==(101,5,0,4)
assert 'FROM mysql' not in text and 'FROM | IN' in md
assert len([x for x in (base/'README.md').read_text().splitlines() if x.startswith('| ')])==19
print('PASS E17R1 1 topic 5 observed 101 references 4 designs',links,'links')
