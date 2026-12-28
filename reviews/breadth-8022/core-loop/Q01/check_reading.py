"""Independent offline check of the installed reading interfaces. No candidate imports."""
from pathlib import Path
import json, subprocess, sys
root=Path(__file__).resolve().parents[4]
exe=root/'breadth-8022/lookup.py'
def read(p):
    return list(map(json.loads,(root/p).read_text().splitlines()))
def call(*args):
    return json.loads(subprocess.check_output([sys.executable,'-B',str(exe),*args],cwd=root,timeout=20))['items']
web=json.loads((root/'breadth-8022/local/catalog.js').read_text().split('=',1)[1].strip()[:-1])
raw=read('breadth-8022/data/catalog.jsonl')
assert len(raw)==len(web)==1043
assert [x['id'] for x in web]==[x['id'] for x in raw]==[x['id'] for x in call('--list')]
for old,new in zip(raw,web):
    for k in ('verification','branches','target','prepare','category','manual','manual_nodes','help_id'):
        assert old.get(k)==new.get(k),(old['id'],k)
docs=read('docs/sql-8022/index.jsonl')
assert {e['id']:e['module'] for e in web if 'module' in e}=={x['id']:x['module'] for x in docs}
cases=read('reviews/breadth-8022/gaps-20261225/queries.jsonl')
assert len(cases)==20
for x in cases:
    if x['test']=='module':
        actual=call('--list','--module',x['query'])
        assert {r['id'] for r in actual}=={r['id'] for r in docs if r['module']==x['query']}
        assert len(actual)==x['reading_module_count']
        assert len(call('--list','--category',x['query']))==x['w00_category_count']
    elif x['test']=='exact_alias':
        assert sorted(r['id'] for r in call('--',x['query']))==sorted(x['expected_ids'])
    else:
        row,=call('--kind','statement',x['id'])
        data=str(row)
        assert x['w00_text'] not in data and x['reading_text'] in data,x['id']
        assert x['reading_text'] in (root/'docs/sql-8022'/next(r['path'] for r in docs if r['id']==x['id'])).read_text()
print('PASS 20 CLI samples, web IDs, 221 module mappings, unchanged evidence and references')
