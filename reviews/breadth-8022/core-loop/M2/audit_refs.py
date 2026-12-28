"""Read-only review of M2 evidence and any supplied branch table under the project."""
from pathlib import Path
from functools import lru_cache
from collections import Counter
import sys,json
root=Path(__file__).resolve().parents[4]
here=Path(__file__).resolve().parent
def load(f,key):
    assert root in f.resolve().parents
    rows=list(map(json.loads,f.read_text().splitlines()))
    records={s[key]:s for s in rows}
    assert len(records)==len(rows)
    return records
@lru_cache(None)
def steps(run):
    path=(root/'sprint8022'/run).resolve()
    assert root/'sprint8022/work/evidence' in path.parents
    raw=json.loads(path.read_text())['steps']
    table={s['seq']:s for s in raw}
    assert len(raw)==len(table)
    return table
maps=load(here/'step-map.jsonl','branch_id')
cat=load(root/'breadth-8022/data/catalog.jsonl','id')
ids=load(here.parent/'queue.jsonl','batch')['M2']['topic_ids']
original={b['branch_id']:b for sid in ids for b in cat[sid]['branches']}
assert len(ids)==10 and maps.keys()==original.keys() and len(maps)==65
assert Counter(x['citation'] for x in maps.values())==dict(behavior=2,observed=49,pending=8,candidate=4,restricted=2)
hits=0
bindings={}
for k,m in maps.items():
    b=original[k]
    assert b['citation']==m['citation'],k
    cited={(e['run'],n) for e in b['evidence'] for n in e['seq']}
    criteria={(e['run'],e['seq']) for e in (b.get('claim_review') or {}).get('criteria_steps',[])}
    assert criteria<=cited
    for s in m['steps']:
        addr=(s['run'],s['seq'])
        cited.remove(addr)
        hits+=1
        x=steps(s['run'])[s['seq']]
        assert x['conn']==s['conn'] and s['bound']==(addr in criteria),k
        if s['bound']:
            assert s['run']=='work/evidence/F1/ps-basic.json' and x['sql']==s['sql']
            assert x['rows_ok'] is True and x['rows']==x['expect_rows'] and x.get('expect_errno') is None
            assert s['criterion']==dict(expect_rows=x['expect_rows'])
            bindings[k.split('#')[1],s['seq']]=x['rows']
        else:
            assert 'criterion' not in s and 'sql' not in s
    assert not cited
assert hits==625 and steps.cache_info().currsize==15
assert bindings=={('B1',7):[[2]],('B1',9):[[3]],('B6',57):[[1],[2]]}
print('PASS 10 topics, 65 branches, 625 references, 15 runs, 3 row bindings')
for arg in sys.argv[1:]:
    table=load(root/arg,'branch_id')
    assert table.keys()==original.keys()
    for k,v in table.items():
        src=original[k]
        assert v['citation']==src['citation'] and v['criteria_steps']==(src.get('claim_review') or {}).get('criteria_steps',[]),k
    print('PASS citation and criteria only',arg)
