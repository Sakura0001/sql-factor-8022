"""Static review of E07 references, never import or execute candidate files."""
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
if len(sys.argv)==1:
    path=here/'step-map.jsonl'
    candidate={k:dict(citation=v['citation'],criteria_steps=(v.get('claim_review') or {}).get('criteria_steps',[]),scope='',next_check='') for k,v in src.items()}
else:
    path=(root/sys.argv[1]).resolve()
    assert root in path.parents and path.name=='branches.jsonl'
    candidate=rows(path,'branch_id')
assert len(src)==12 and src.keys()==mapping.keys()==candidate.keys()
tally=Counter()
flags={}
for key,b in src.items():
    c=candidate[key]
    assert c['citation']==b['citation']==mapping[key]['citation']
    bound=(b.get('claim_review') or {}).get('criteria_steps',[])
    assert c['criteria_steps']==bound,key
    wanted={(x['run'],x['seq']) for x in bound}
    expected={(e['run'],n) for e in b['evidence'] for n in e['seq']}
    refs=0
    for step in mapping[key]['steps']:
        run,n=addr=step['run'],step['seq']
        x=raw(run)[n]
        expected.remove(addr)
        assert x['conn']==step['conn'] and step['bound']==(addr in wanted),key
        if not step['bound']:
            assert 'criterion' not in step
            tally['reference']+=1
            continue
        wanted.remove(addr)
        crit={f:x[f] for f in ('expect_errno','expect_rows') if x.get(f)!=None}
        assert crit and step['criterion']==crit and all(x[f.removeprefix('expect_')+'_ok'] is True for f in crit)
        tally['rows' if 'expect_rows' in crit else 'error' if crit['expect_errno'] else 'success']+=1
        refs+=int((Path(run).name+'#'+str(n)) in (c.get('next_check') or ''))
    assert not expected and not wanted
    if len(sys.argv)==1:continue
    action=c.get('next_check') or ''
    if c['citation']=='candidate' and re.search(r'(?i)(?:CREATE|ALTER|DROP) LOGFILE GROUP [a-z_0-9]+ .*?;',action):
        flags.setdefault('candidate_action',[]).append(key)
    if c['citation']=='observed' and any(step['bound'] for step in mapping[key]['steps']):
        raise AssertionError(key)
    for name,hit in [('history_in_next',refs),('missing_full_scope_path',any(x['run'] not in c['scope'] for x in bound)),('administrative_action','SET GLOBAL' in action.upper()),('short_sql','...' in action),('local_identity',bool(re.search(r'@localhost|@`|/Users/',str(c),re.I))),('unknown_expectation','按实际' in action)]:
        if hit:flags.setdefault(name,[]).append(key)
assert tally==dict(reference=19,error=3) and raw.cache_info().currsize==2
assert Counter(v['citation'] for v in candidate.values())==dict(behavior=2,observed=2,candidate=8)
assert len({(s['run'],s['seq']) for v in mapping.values() for s in v['steps']})==20
actual={(k.split('#')[1],t['seq']): t['criterion']['expect_errno'] for k,v in mapping.items() for t in v['steps'] if t['bound']}
assert actual=={('B2',4):3658,('B2',14):3658,('B3',11):1064}
assert all(not t['bound'] for t in mapping['15.1-CREATE-LOGFILE-GROUP#B4']['steps'])
print('source',path.relative_to(root),hashlib.sha256(path.read_bytes()).hexdigest())
print('PASS catalog and step map only',len(src),'branches',sum(tally.values()),'references',dict(tally))
for k,v in flags.items(): print('inspect',k,len(v),v if len(v)<10 else 'multiple')

