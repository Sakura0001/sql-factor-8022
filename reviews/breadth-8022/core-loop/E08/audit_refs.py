"""Static review of E08 references, never import or execute candidate files."""
from pathlib import Path
from collections import Counter
from functools import lru_cache
import hashlib,json,re,sys

here=Path(__file__).resolve().parent
root=here.parents[3]
def rows(path,key):
    a=list(map(json.loads,path.read_text().splitlines()))
    d={v[key]:v for v in a}
    assert len(d)==len(a)
    return d

@lru_cache(None)
def raw(run):
    p=(root/'sprint8022'/run).resolve()
    assert root/'sprint8022/work/evidence' in p.parents
    return {v['seq']:v for v in json.loads(p.read_text())['steps']}

catalog=rows(root/'breadth-8022/data/catalog.jsonl','id')
keys=json.loads((here/'dispatch.json').read_text())['topic_ids']
src={b['branch_id']:b for sid in keys for b in catalog[sid]['branches']}
mapping=rows(here/'step-map.jsonl','branch_id')
assert len(src)==12 and src.keys()==mapping.keys()
assert Counter(v['citation'] for v in mapping.values())==dict(observed=5,candidate=7)
runs={'work/evidence/B/create-server.json':range(4,37),
      'work/evidence/B2/admin-objects.json':range(3,17)}
expected_errors={16:1476,17:1476,23:1064,24:1064,25:1064,26:1064,28:1064,35:1477}
addresses=set()
for key,b in src.items():
    row=mapping[key]
    assert row['citation']==b['citation']
    assert not (b.get('claim_review') or {}).get('criteria_steps')
    assert bool(row['steps'])==(row['citation']=='observed')
    assert [(s['run'],s['seq']) for s in row['steps']]==[(e['run'],n) for e in b['evidence'] for n in e['seq']]
    for s in row['steps']:
        run,n=s['run'],s['seq']
        assert n in runs[run] and (run,n) not in addresses
        addresses.add((run,n))
        t=raw(run)[n]
        assert s['conn']==t['conn']=='c1' and s['bound'] is False and 'criterion' not in s
        assert t['errno']==(expected_errors.get(n,0) if '/B/' in run else 0)
assert addresses=={(run,n) for run,seqs in runs.items() for n in seqs}
print('PASS SERVER references: 12 branches, 5 observed, 7 candidate, 47 distinct steps, 0 bindings, 8 error returns')
if len(sys.argv)==1:sys.exit(0)
batch=sys.argv[1]
assert re.fullmatch('e08(?:r[1-9][0-9]*)?',batch)
folder=root/'breadth-work'/batch
assert not folder.is_symlink()
received=rows(folder/'branches.jsonl','branch_id')
assert received.keys()==mapping.keys()
for k,b in received.items():
    assert b['citation']==mapping[k]['citation'] and b['criteria_steps']==[]
    if any(x['run'] not in b['scope'] for x in mapping[k]['steps']):print('check scope path',k)
    if 'SHOW WARNINGS' not in b['next_check'].upper():print('check immediate diagnostics',k)
# Output only paths by ordinal and line numbers. Never log matched snippets.
checks={
    'literal-account':r"\b(?:USER|PASSWORD|SOCKET)\s*(?:=\s*)?['\"][^'\"\n]+['\"]",
    'address':r"(?:\d+\.){3}\d+|localhost|://[^ /]+@",
    'file-path':r"/(?:Users|home|tmp|var|etc|private)/",
    'raw-output':r"SELECT\s+(?:\*|[^;\n]*\bPassword\b[^;\n]*)\s+FROM\s+.*?servers",
    'restricted':r"(?:SET\s+(?:@@)?GLOBAL|GRANT\s+\w+\s+ON|INSTALL\s+PLUGIN|(?:UPDATE|DELETE FROM|INSERT INTO)\s+mysql\.servers)\b",
}
for i,p in enumerate(sorted([*folder.rglob('*'),root/'breadth-work/handoff'/(batch+'.md')])):
    assert not p.is_symlink()
    if p.is_dir():continue
    assert p.is_file() and p.stat().st_size<2000000
    lines=p.read_text().splitlines()
    for label,expr in checks.items():
        hits=[j for j,line in enumerate(lines,1) if re.search(expr,line,re.I)]
        if hits:print('inspect',i,label,hits[:30])
print('PASS candidate IDs and grades. Pattern scan requires separate semantic review.')
