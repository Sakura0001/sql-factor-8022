"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e18r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e18r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==8 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E18R1' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E18R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e18r1/' not in md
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
            assert json.dumps([w[:2] for w in x['warnings']],separators=(',',':')) in frag
            if key.endswith('VIEW#B3') or ('show-create-database.json' in run and n in (37,38,39)):
                assert x['sql'] not in frag and '行摘要=' not in frag
            if x['rows'] and any(c in ('Create Database','Create View') for c in x['columns']):
                assert x['rows'][0][1] not in frag
            steps+=1
        assert not expected
        if key.endswith('VIEW#B3'):
            assert not b['next_check'] and '\x60\x60\x60sql' not in section
            continue
        case=b['next_check']
        assert case in section
        sql=case.split('\x60\x60\x60sql')[1].split('\x60\x60\x60')[0]
        lines=[line for line in sql.splitlines() if line and not line.startswith('--')]
        assert len(lines)%2==0 and all(l.endswith(';') and (l=='SHOW WARNINGS;')==(j%2==1) for j,l in enumerate(lines)),key
        assert 'USE e18db;' in lines and 'SELECT DATABASE();' in lines
        assert not any(l.startswith(('CREATE DATABASE','ALTER DATABASE','DROP DATABASE','SET GLOBAL')) for l in lines)
        if 'VIEW' in sid:
            assert "TABLE_SCHEMA IN ('e18db','e18db2')" in lines[-2]
            assert "INSERT INTO e18db.t " in sql
        if key.endswith(('DATABASE#B1','DATABASE#B4')):
            after=sql.split('SHOW CREATE DATABASE IF NOT EXISTS e18_nosuch;')[1]
            assert "SCHEMA_NAME='e18_nosuch'" in after and 'SHOW CREATE DATABASE e18db;' in after
        if key.endswith('DATABASE#B2'):
            proj=[l.split(' FROM ')[0] for l in lines if l.startswith('SELECT CATALOG_NAME')]
            assert [len(l.split(',')) for l in proj]==[6,3]
        if key.endswith(('DATABASE#B3','VIEW#B1')):
            assert [l.split(' = ')[1] for l in lines if l.startswith('SET SESSION sql_quote_show_create')]==['0;','1;','@saved_quote;']
        if key.endswith('VIEW#B1'):
            for stage in sql.split('DROP TABLE e18db.t2;'):
                assert 'SHOW CREATE VIEW e18db.v_dep;' in stage and 'SELECT id FROM e18db.v_dep ORDER BY id;' in stage
            assert 'SHOW CREATE VIEW V;' in sql and 'SHOW CREATE VIEW v;' in sql
            assert '["Warning",1356]' in b['scope'] and '["Error",1356]' in b['scope']
        if key.endswith('VIEW#B2'):
            assert sql.count('SELECT col1 FROM e18db.v_ansi;')==2 and 'SET SESSION sql_mode = @saved_sql_mode;' in sql
        if key.endswith('VIEW#B4'):
            assert sql.count('SELECT TABLE_NAME, SECURITY_TYPE, CHECK_OPTION, IS_UPDATABLE, CHARACTER_SET_CLIENT, COLLATION_CONNECTION')==2
            assert 'SELECT TABLE_NAME, SQL_SECURITY' in sql
assert (steps,obs,bound,raw.cache_info().currsize)==(89,8,0,5)
combined=text+''.join((docs/items[s]['path']).read_text()+json.dumps(items[s],ensure_ascii=False) for s in topics)
assert not re.search(r'@localhost|DEFINER\s*=\s*[\x60\x27]|CALL\s+\w+\.|\bu2[12]\b|输出可回放',combined,re.I)
print('PASS E18R1 2 topics 8 observed 89 references 7 designs',links,'links')
