"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/d02br1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/('15.2-'+name+'.md')).read_text()
src=records(root/'breadth-work/d02br1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==63 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==5
assert sum(x.get('core_review',{}).get('batch')=='D02bR1' for x in items.values())==5
paths=[docs/'README.md',docs/'dml-subqueries.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='D02bR1' and root/meta['topic_path']==base/item['path']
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
for bad in ['绑定 2 行+3105','绑定 #35–44','INFILE ... INTO TABLE q_prio','B3/B4/B6/B7 错误/行绑定','1,10,30','不要声称首轮','1093/1054']:
    assert bad not in text,bad
for key,fragment in [('UPDATE#B11','(1,10),(2,20)'),('DELETE#B9','v 无索引'),('DELETE#B13','(1,1),(2,2),(3,0)'),('LOAD-DATA#B3','1,999,10'),('LOAD-DATA#B5','(1,777)')]:
    nxt=dest['15.2-'+key]['next_check']
    assert fragment in nxt and nxt in topic(key.split('#')[0])
assert 'id ASC;' in topic('UPDATE') and topic('UPDATE').count('UPDATE t SET a=10,b=100')==2
assert topic('UPDATE-MULTI-TABLE').count('UPDATE om1 JOIN om2 ON om1.id=om2.id SET om1.v=om2.v WHERE om1.id=1;')==2
assert 'DELETE u1 FROM u1 JOIN' in topic('DELETE-MULTI-TABLE')
assert '6,1,5,4,3,2' in topic('DELETE') and 'DELETE FROM t ORDER BY id ASC LIMIT 1;' in topic('DELETE')
assert "(3,300,'x')" in topic('LOAD-DATA') and '5C 4E' in topic('LOAD-DATA')
n=0
for p in (base/'topics').glob('*.md'):
    ex=p.read_text().split('## 对照 SQL 与独立预期')[1]
    for block in re.findall(r'```sql\n(.*?)\n```',ex,re.S):
        seq=[v.strip() for v in re.sub(r'--[^\n]*','',block).split(';') if v.strip()]
        for i,s in enumerate(seq):
            if s.startswith(('INSERT ','UPDATE ','DELETE ','LOAD DATA ','WITH ')):
                assert seq[i+1]=='SHOW WARNINGS',(p,s)
                n+=1
assert n==73,n
print('PASS 5 topics, 63 branches, citation + criteria unchanged,',n,'immediate diagnostics,',links,'local links')
