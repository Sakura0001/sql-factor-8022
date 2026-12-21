"""Offline reading-edition regression checks, never executes SQL."""
import json, re, collections
from pathlib import Path
root = Path(__file__).resolve().parents[3]
doc = root/'docs/sql-8022'
def read(path):
    return list(map(json.loads,path.read_text().splitlines()))
rows = read(doc/'index.jsonl')
task = {r['entry_id']:r for r in read(root/'reviews/breadth-8022/tasks.jsonl') if r['batch']=='W02'}
catalog = {r['id']:r for r in read(root/'breadth-8022/data/catalog.jsonl') if r['kind']=='statement'}
sections = {r['node']:r['section'] for r in read(root/'breadth-8022/data/sections.jsonl')}
assert len(rows)==len(task)==221 and {r['id'] for r in rows}==set(task)==set(catalog)
assert {r['id'] for r in rows if r['module']=='DQL'}=={r['id'] for r in read(root/'breadth-work/w02c/index.jsonl') if r['kind']=='topic'}
counts=collections.Counter(r['module'] for r in rows)
assert [counts[k] for k in ('DDL','DML','DQL')]==[47,17,25]
examples=json.loads((root/'reviews/breadth-8022/W02F/reading-examples-1825.json').read_text())
links=0
for r in rows:
    key=r['id']
    p=doc/r['path']
    t=p.read_text()
    assert r['target']=='8.0.22' and key in t and r['category']==task[key]['category']
    assert r['status'] in ('document_checked','document_draft') and r['risk'] in ('高','中','低')
    assert bool(r['checked_scope'])==(r['status']=='document_checked')
    assert all(sections[k]==v for k,v in r['checked_sections'].items())
    assert all(x in t for x in r['branch_notes'].values())
    if key in examples:
        assert r['statement_context']['example']==examples[key]
    if '## 选项与条件' in t:
        options=t.split('## 选项与条件',1)[1].split('\n## ',1)[0]
        assert not re.search(r'(?<![未待无])实测',options),key
    if r['module'] not in ('DDL','DML','DQL'):
        continue
    assert '## 风险与权限前提' in t and r['permission_precheck'] in t and r['risk']+'风险' in t
    assert '### 缺口清单' in t and r['gaps'] and len(set(r['gaps']))==len(r['gaps'])
    assert all('- '+x in t for x in r['gaps']),key
    for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)',t):
        if '://' not in link:
            assert (p.parent/link).exists(),(key,link)
            links+=1
def page(name):
    return (doc/next(r['path'] for r in rows if r['id']==name)).read_text()
ct=page('15.1-CREATE-TABLE')
assert '8192' in ct and '1017' in ct and '分区上限 1024' not in ct and '上限 1024 个分区' not in ct and '列注释 1024' in ct
for key in ['15.2-UPDATE','15.2-UPDATE-MULTI-TABLE']:
    assert '[PARTITION (p)] [[AS] a]' in page(key)
assert '窗口内无 ORDER BY 则覆盖整个分区' in page('15.2-SELECT-WINDOW')
assert '外键的 CTAS 无证据文件' not in page('15.1-FOREIGN-KEY')
assert 'NOT IN 恒为空集' not in page('15.2-IN-SUBQUERY')
assert all(term in page(key) for key,term in [('15.1-CREATE-INDEX','83 步只断言重名错误 1061'),('15.2-INSERT-ON-DUPLICATE-KEY-UPDATE','18 步只断言成功码'),('15.2-SELECT-WINDOW','6 步只断言未定义窗口错误 3579')])
print('ID',len(rows),'core local links',links,'snapshot examples',len(examples),'status',dict(collections.Counter(r['status'] for r in rows)))
