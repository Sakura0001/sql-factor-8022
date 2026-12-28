"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/d02ar1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/('15.2-'+name+'.md')).read_text()
src=records(root/'breadth-work/d02ar1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==70 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==6
assert sum(x.get('core_review',{}).get('batch')=='D02aR1' for x in items.values())==6
paths=[docs/'README.md',docs/'dml-subqueries.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='D02aR1' and root/meta['topic_path']==base/item['path']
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
for bad in ['@@CLIENT_FOUND_ROWS','B3/B6 仅成功码','警告/0 写入等','BI(10)/BD','B7/B12 行集','B8 绑定 2 行','日期转换']:
    assert bad not in text,bad
assert '1364' in dest['15.2-INSERT-SET#B3']['next_check']
assert 'd02a_set2b' in topic('INSERT-SET')
assert '(1,99),(2,200)' in topic('INSERT-SELECT') and 'seq INT PRIMARY KEY' in topic('INSERT-SELECT')
assert 'B6 绑定成功、单行 (1,10)' in topic('INSERT-SELECT')
assert 'B8 绑定 3 步（INSERT...WITH 成功、读回 (5,50)' in topic('INSERT-SELECT')
odku=topic('INSERT-ON-DUPLICATE-KEY-UPDATE').split('### O1')[1]
assert odku.count('INSERT INTO u VALUES (1,50) ON DUPLICATE KEY UPDATE v=VALUES(v);')==2
assert '(1,3),(2,3),(3,3)' in odku and odku.count('CREATE TRIGGER tr_')==4
assert 'BI(new 20)/BD(old 10)' in topic('REPLACE') and topic('REPLACE').count('CREATE TRIGGER r_')==4
assert 'REPLACE INTO par VALUES (1)' in topic('REPLACE') and 'REPLACE INTO dv SET id=1' in topic('REPLACE')
assert 'd1(i INT, f FLOAT, dec1 DECIMAL(10,2), y YEAR)' in topic('INSERT')
assert topic('INSERT-IGNORE').count('未绑定警告或影响行数')>=2
n=0
for p in (base/'topics').glob('*.md'):
    ex=p.read_text().split('## 对照 SQL 与独立预期')[1]
    for block in re.findall(r'```sql\n(.*?)\n```',ex,re.S):
        seq=[v.strip() for v in re.sub(r'--[^\n]*','',block).split(';') if v.strip()]
        for i,s in enumerate(seq):
            if s.startswith(('INSERT ', 'REPLACE ', 'WITH ')):
                assert seq[i+1]=='SHOW WARNINGS',(p,s)
                n+=1
assert n==66
print('PASS 6 topics, 70 branches, citation + criteria unchanged,',n,'immediate diagnostics,',links,'local links')
