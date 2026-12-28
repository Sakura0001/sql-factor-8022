"""Review static reference identity, results and scope markers only."""
import json,re,sys,hashlib
from collections import Counter,defaultdict
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[3]
def rows(path,key):
    a=list(map(json.loads,path.read_text().splitlines()))
    d={v[key]:v for v in a}
    assert len(d)==len(a)
    return d
catalog=rows(root/'breadth-8022/data/catalog.jsonl','id')
ids=json.loads((here/'dispatch.json').read_text())['topic_ids']
src={b['branch_id']:b for sid in ids for b in catalog[sid]['branches']}
mapping=rows(here/'step-map.jsonl','branch_id')
f=(root/sys.argv[1]).resolve()
assert root in f.parents and f.name=='branches.jsonl'
dest=rows(f,'branch_id')
assert src.keys()==dest.keys()==mapping.keys() and len(src)==16
runs={}
flags=defaultdict(list)
seen=set()
count=0
for key,b in src.items():
    out=dest[key]
    assert out['citation']==b['citation']==mapping[key]['citation']
    assert out['criteria_steps']==[] and not (b.get('claim_review') or {}).get('criteria_steps')
    exp={(a['run'],n) for a in b['evidence'] for n in a['seq']}
    assert bool(exp)==(b['citation']=='observed')
    action=out.get('next_check') or ''
    scope=out['scope']
    for e in mapping[key]['steps']:
        run=e['run']
        n=e['seq']
        path=(root/'sprint8022'/run).resolve()
        assert root/'sprint8022/work/evidence' in path.parents
        if run not in runs:runs[run]={x['seq']:x for x in json.loads(path.read_text())['steps']}
        x=runs[run][n]
        assert e==dict(run=run,seq=n,conn=x['conn'],bound=False)
        exp.remove((run,n))
        seen.add((run,n))
        count+=1
        segment=re.search(re.escape(run+'#'+str(n))+r'(?![0-9])((?:(?!work/evidence/).)*)',scope,re.S)
        if not segment or x['conn'] not in segment[1] or not re.search(r'errno\s*=\s*'+str(x['errno'])+r'\b',segment[1]):
            flags['scope_format_or_value'].append([key,Path(run).name,n])
    assert not exp
    for reason,pattern in [('mixed_encryption',r'Y/N 均|N 与目录 Y 均|Y 与 N 均'),('history_in_action',r'#\d+'),('placeholder',r'200 无关|SELECT COUNT\(\*\)`'),('restricted_scope',r'CREATE UNDO TABLESPACE|ENGINE\s*=\s*NDB|ENCRYPTION\s*=')]:
        if re.search(pattern,action,re.I):flags[reason].append(key)
assert (len(runs),count,len(seen))==(4,90,84)
assert Counter(i['citation'] for i in dest.values())==dict(observed=13,candidate=3)
alt=runs['work/evidence/C2/alter-table-instance-gates.json']
assert alt[45]['sql']=="ALTER TABLESPACE ts2 ENCRYPTION='N'" and alt[45]['errno']==3185
assert alt[43]['errno']==3185 and 'AUTOEXTEND_SIZE=4M' in alt[43]['sql']
cre=runs['work/evidence/B/create-tablespace.json']
assert [cre[i]['errno'] for i in (13,14,15,18,20,22,38,40,42)]==[1054,0,3185,0,1054,3980,3120,0,3510]
drop=runs['work/evidence/S2/drop-tablespace.json']
assert all(drop[n]['errno']==3642 and ('work/evidence/S2/drop-tablespace.json',n) not in seen for n in [8,9])
assert [drop[n]['errno'] for n in (7,19,33,34,35)]==[3120,3120,3119,1529,1529]
print(f.relative_to(root),hashlib.sha256(f.read_bytes()).hexdigest())
print('PASS identities only: 16 branches, 90 references, 84 distinct steps, 4 runs, 0 bindings')
for k,v in flags.items():print('inspect',k,len(v),v[:6])
