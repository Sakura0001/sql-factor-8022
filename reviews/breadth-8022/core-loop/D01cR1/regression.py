"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/d01cr1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/('15.1-'+name+'.md')).read_text()
src=records(root/'breadth-work/d01cr1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==78 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==10
assert sum(x.get('core_review',{}).get('batch')=='D01cR1' for x in items.values())==10
paths=[docs/'README.md',docs/'ddl-scenarios.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='D01cR1' and root/meta['topic_path']==base/item['path']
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
obs=[r for r in dest.values() if r['citation']=='observed']
assert len(obs)==len({r['next_check'] for r in obs})==16
for r in obs:
    assert '重放判据 无' not in r['next_check']
for op,b,ddl in [('CREATE','8','CREATE DATABASE d_db'),('DROP','3','DROP DATABASE d6')]:
    check=dest['15.1-'+op+'-DATABASE#B'+b]['next_check']
    assert topic(op+'-DATABASE').count(check.rstrip('。'))==2
    assert check.split('START TRANSACTION; ')[1].split(' ROLLBACK;')[0]=='INSERT INTO keep_db.s VALUES (2); '+ddl+';'
    assert '回滚后应只有 1' in check and '预期为 1、2' in check
assert '先执行 CREATE DATABASE d6; CREATE TABLE d6.t6(a INT)' in topic('DROP-DATABASE')
assert 'c2' in topic('ALTER-DATABASE') and 'latin1' in topic('ALTER-DATABASE')
assert 'TRUNCATE TABLE tr;' in topic('ATOMIC-DDL')
assert topic('CREATE-TABLE-LIKE').count('SELECT CONSTRAINT_NAME,CHECK_CLAUSE FROM')==1
assert 'seq INT PRIMARY KEY' in topic('CREATE-TABLE-SELECT')
assert '历史 #46 未写 7' in topic('CREATE-TEMPORARY-TABLE')
assert 'DROP TABLE c, p;' in topic('DROP-TABLE')
assert 'ck_auto TO ck_auto2' in topic('RENAME-TABLE')
assert '#35：仍预期 1701' in topic('TRUNCATE-TABLE')
print('PASS 10 reviewed topics, 78 unchanged branch identities and criteria, 16 observations,',links,'local links')
