"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e11r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e11r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==10 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E11R1' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E11R1' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e11r1/' not in md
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
        if b['citation'] in ('candidate','restricted'):
            assert b['initial_state'] is b['next_check'] is None
            assert '```sql' not in section and b['gap'] in section
        else:
            design=b['next_check']
            assert design in section and b['initial_state'] in md
            assert design.count('```')==2 and '未执行' in design
            for x in ('SET SESSION lock_wait_timeout = 2;', 'SET SESSION lock_wait_timeout = @e11r1_saved_lwt;', 'SET SESSION autocommit = @e11r1_saved_ac;', 'SHOW CREATE TABLE ', '意外结果立即停组'):
                assert x in design,(key,x)
            sql=design.split('```sql')[1].split('```')[0]
            lines=sql.splitlines()
            for j,line in enumerate(lines):
                if re.match(r'^(CREATE|DROP|REPAIR|OPTIMIZE|INSERT|RENAME|TRUNCATE|LOCK|UNLOCK|ROLLBACK|START) ',line):
                    assert lines[j+1]=='SHOW WARNINGS;',(key,line)
            attempts=re.findall(r'^CREATE TABLE (\S+_new)\(',sql,re.M)
            assert len(attempts)==2 and attempts[0]==attempts[1]
            assert sql.index('information_schema.TABLES')<sql.index('CREATE TABLE ')
            assert sql.rindex('information_schema.TABLES')>sql.rindex('DROP TABLE ')
            assert sql.rindex('SET SESSION lock_wait_timeout')>sql.rindex('DROP TABLE ')
            assert 'SET GLOBAL' not in design
        for e in b['history']:
            addr=(e['run'],e['seq'])
            expected.remove(addr)
            x=raw(e['run'])[e['seq']]
            assert x['conn']==e['conn'] and e['bound']==(addr in criteria)
            ref=e['run']+'#'+str(e['seq'])+'`'
            excerpt=b['scope'].split(ref)[1].split('work/evidence/')[0]
            assert 'errno='+str(x['errno']) in excerpt and e['conn'] in excerpt
            assert ('绑定 errno=' in excerpt)==e['bound'],(key,ref)
            assert 'sql' not in e
            if e['bound']:
                expected_crit={k:x[k] for k in ('expect_errno','expect_rows') if x.get(k)!=None}
                assert x['errno_ok'] and x['errno']==0 and expected_crit==e['criterion']
                if 'expect_rows' in expected_crit:
                    assert x['rows_ok'] and x['rows']==expected_crit['expect_rows']
                    assert repr(x['rows']).replace("', '","','").replace('], [','],[') in excerpt
                bound+=1
            else:assert 'criterion' not in e
            steps+=1
        assert not expected
assert (steps,bound,raw.cache_info().currsize)==(80,3,5)
L='15.3-LOCK-INSTANCE-FOR-BACKUP#B'
U='15.3-UNLOCK-INSTANCE#B'
assert sum(b['next_check'] is not None for b in dest.values())==7
assert '无步骤' not in dest[L+'5']['scope']
b2=dest[L+'2']['next_check']
assert 'd.t、' not in b2 and '四列（e11r1db.e11r1_b2、' in b2 and 'SELECT TABLE_NAME FROM' in b2
assert 'DROP TEMPORARY TABLE' in dest[L+'3']['next_check']
assert '再次申请' in dest[L+'4']['scope']
assert 'WHERE a=5' in dest[L+'4']['next_check']
assert 'e11r1_u2_hold' in dest[U+'2']['next_check'] and 'c1 对同一目标' in dest[U+'2']['next_check']
assert 'UNLOCK TABLES;' in dest[U+'4']['next_check']
for p in paths[1:]:
    assert not re.search(r'\bKILL\b|CONNECTION_ID\(|root@',p.read_text()),p
reviewed=[k for k,v in items.items() if v.get('core_review')]
assert len(reviewed)>=110 and sum(len(catalog[k]['branches']) for k in reviewed)>=833
print('PASS E11R1 2 topics, 10 branches, 7 static SQL designs, 80 references, 3 bound, 5 runs,',links,'links')
