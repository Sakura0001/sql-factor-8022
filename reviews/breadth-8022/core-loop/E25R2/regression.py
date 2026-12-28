"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e25r2'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e25r2/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==7 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E25R2' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E25R2' and root/meta['topic_path']==base/item['path']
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
    assert '../../../../../breadth-work/e25r2/' not in md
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
            bound+=entry['bound']

            assert not entry['bound'] and '未绑定' in frag
            assert not b['criteria_steps'] and x.get('expect_errno') is None and x.get('expect_rows') is None
            assert '诊断='+json.dumps(None if x['warnings'] is None else [w[:2] for w in x['warnings']],separators=(',',':')) in frag
            if x['rows'] is None:assert '无行集' in frag
            else:assert f"形状={len(x['rows'])}×{len(x['columns'])}" in frag
            steps+=1
        assert not expected
        assert b['gap']==src[key]['gap']
        if key=='15.7-SHOW-ENGINE#B4':
            assert b['initial_state'] is b['next_check'] is None and '```sql' not in section
        else:
            assert b['next_check'] in section and src[key]['next_check'] in b['next_check']
            assert 'SHOW WARNINGS;' in section and 'SELECT VERSION();' in section
            assert '9×6' not in b['next_check'] and '243' not in b['next_check']
assert (steps,bound,obs)==(35,0,6)
assert len({b['gap'] for b in dest.values()})==7
assert dest['15.7-SHOW-ENGINES#B3']['history']==[]
assert dest['15.7-SHOW-ENGINES#B3']['citation']=='candidate'
assert sum(b['next_check'].count('SHOW WARNINGS;') for b in dest.values() if b['next_check'])==61
assert '跳过该负例' in dest['15.7-SHOW-ENGINE#B1']['next_check']
assert '行数可变' in dest['15.7-SHOW-ENGINE#B2']['next_check']
assert 'COUNT(*)' in dest['15.7-SHOW-ENGINES#B3']['next_check']
assert '等长不足以判等' in dest['15.7-SHOW-ENGINES#B1']['next_check']
snapshots=json.loads((root/'reviews/breadth-8022/W02F/reading-examples-1825.json').read_text())
for sid in topics:
    context=items[sid]['statement_context']
    assert context['example']==snapshots[sid]
    assert context['reviewed_example'] in (docs/items[sid]['path']).read_text()
    assert 'reviewed_example' in context['example_scope']
visible=text+'\n'.join((docs/items[s]['path']).read_text()+items[s]['statement_context']['reviewed_example'] for s in topics)

assert not re.search(r'@localhost|DEFINER\s*=|-- root|STOWAGE|未编译支持|MUTEX 恒为|两者都必须写|SET GLOBAL|GRANT |CALL ',visible,re.I)
assert '系统表含 COMMENT' in visible and 'PROCESS' in visible
print('PASS E25R2 2 topics 7 branches 35 refs 0 bound 6 designs',links,'links')
