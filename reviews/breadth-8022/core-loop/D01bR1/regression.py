"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/d01br1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/('15.1-'+name+'.md')).read_text()
src=records(root/'breadth-work/d01br1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==59 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==7
assert sum(x.get('core_review',{}).get('batch')=='D01bR1' for x in items.values())==7
paths=[docs/'README.md',docs/'ddl-scenarios.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='D01bR1' and root/meta['topic_path']==base/item['path']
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
for phrase in ['id=2（未引用）','未引用 id=2','分区父表 1506','TABLE_ROWS=0',"WHERE tag='update' AND n=2",'m_child VALUES (1,99)','1731/1736']:
    assert phrase not in text,phrase
f=topic('FOREIGN-KEY')
assert 'DELETE FROM p1 WHERE id=3' in f and 'INSERT INTO m_child VALUES (99)' in f
assert 'id=3（未引用）' in f and 'child9 中仍有子键 30' in f
assert len(re.findall(r'SELECT pid FROM c2 ORDER BY pid;\nROLLBACK;\nSELECT id FROM p1',f))==2
assert 'PARTITION (p2b)' in topic('ALTER-TABLE-PARTITION') and 'PARTITION (p3)` 为 0' in topic('ALTER-TABLE-PARTITION')
assert 'FROM vt GROUP BY a WITH CHECK OPTION' in topic('CREATE-VIEW')
assert '下层自带检查 + 上层 LOCAL' in topic('ALTER-VIEW')
assert 'd01b_d1solo' in topic('DROP-VIEW')
assert "SELECT COUNT(*) FROM log_t WHERE tag LIKE 'update %' AND n=2" in topic('CREATE-TRIGGER')
assert 'USE d01b_r3;' in topic('DROP-TRIGGER')
print('PASS 7 reviewed topics, 59 unchanged branch identities and criteria,',links,'local links')
