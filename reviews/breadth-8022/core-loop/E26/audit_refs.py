"""E26 offline audit. Nothing from the candidate is executed or printed."""
import json,re,sys
from collections import Counter
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[3]
def read(path):
    assert root in path.parents and path.resolve()==path
    return path.read_text()
def rows(path,key):
    values=list(map(json.loads,read(path).splitlines()))
    items={v[key]:v for v in values}
    assert len(items)==len(values)
    return items
sid='15.7-SHOW-PLUGINS'
key=lambda n:f'{sid}#B{n}'
src=rows(root/'breadth-8022/data/catalog.jsonl','id')[sid]
mapping=rows(here/'step-map.jsonl','branch_id')
assert set(mapping)=={key(i) for i in range(1,6)}
raw={}
refs=Counter()
for b in src['branches']:
    k=b['branch_id']
    old=[(v['run'],n) for v in b['evidence'] for n in v['seq']]
    assert old==[(v['run'],v['seq']) for v in mapping[k]['steps']]
    assert b['citation']==mapping[k]['citation']==('candidate' if k==key(4) else 'observed')
    assert not (b.get('claim_review') or {}).get('criteria_steps')
    for t in mapping[k]['steps']:
        f,n=t['run'],t['seq']
        refs[f,n]+=1
        if f not in raw:
            path=root/'sprint8022'/f
            assert root/'sprint8022/work/evidence' in path.parents
            steps=json.loads(read(path))['steps']
            raw[f]={x['seq']:x for x in steps}
            assert len(raw[f])==len(steps)
        x=raw[f][n]
        assert x['conn']==t['conn']=='c1' and not t['bound']
        assert x.get('expect_errno') is None and x.get('expect_rows') is None
        assert [w[:2] for w in x['warnings'] or []]==([['Error',x['errno']]] if x['errno'] else [])
r='work/evidence/R5/show-plugins-privileges.json'
assert (len(raw),len(refs),sum(refs.values()))==(3,33,37)
assert {k:v for k,v in refs.items() if v>1}=={(r,n):2 for n in [9,14,15,21]}
assert Counter(raw[f][n]['errno'] for f,n in refs)=={0:24,1064:3,1125:1,1126:1,1127:1,1305:1,1619:2}
s=raw[r]
g=raw['work/evidence/G2/g2-batch5.json']
env=raw['work/evidence/R5/env-baseline.json']
def keyed(x):
    assert x['columns']==['Name','Status','Type','Library','License']
    result={v[0].casefold():v[1:] for v in x['rows']}
    assert len(result)==len(x['rows'])
    return result
a=keyed(s[3])
assert len(a)==44 and Counter(v[0] for v in a.values())=={'ACTIVE':42,'DISABLED':2}
assert env[9]['sql'].upper().strip()=='SHOW PLUGINS' and g[42]['sql'].upper().startswith('CALL ')
assert keyed(env[9])==a==keyed(g[42])
assert [s[n]['errno'] for n in (4,5,6,16,17,18,22,23,24)]==[1064]*3+[1125,1126,1127,1305,1619,1619]
assert s[8]['rows']==[[44]] and s[9]['sql'].upper().startswith('SHOW COLUMNS')
assert all(s[n]['rows'] is None for n in (12,19,25,27,35,36))
assert all(g[n]['rows'] is None for n in (39,40,41))
for n,diff in [(3,0),(13,1),(20,0),(26,1),(28,2),(37,0)]:
    b=keyed(s[n])
    assert len(b.keys()-a.keys())==diff and not a.keys()-b.keys()
    assert all(v==b[k] for k,v in a.items())
    assert sum(v[2] is None for v in b.values())==44
for n,expected in {9:(11,6),10:(4,6),11:(0,2),14:(1,6),15:(1,2),21:(0,2)}.items():
    assert (len(s[n]['rows']),len(s[n]['columns']))==expected
for n,base in [(10,3),(14,13)]:
    b=keyed(s[base])
    assert s[n]['columns']==['PLUGIN_NAME','PLUGIN_STATUS','PLUGIN_TYPE','PLUGIN_LIBRARY','PLUGIN_LICENSE','LOAD_OPTION']
    assert all(b[v[0].casefold()]==v[1:5] for v in s[n]['rows'])
x,y=s[14]['rows'][0],s[15]['rows'][0]
assert x[0]!=y[0] and x[0].casefold()==y[0].casefold() and x[3]==y[1]
print('PASS E26 history: 5 branches, 37 refs, 33 distinct, 4 repeated, 24 successes, 9 errors, no criteria')
print('PASS snapshots: 0 missing baseline keys, 0 changed common 4-tuples, additions 1/0/1/2/0; #14 vs #15 names differ by case')
if len(sys.argv)==1:sys.exit()
batch=sys.argv[1]
assert re.fullmatch('e26(r[0-9]+)?',batch)
d=root/'breadth-work'/batch
items=rows(d/'branches.jsonl','branch_id')
assert items.keys()==mapping.keys()
page=read(d/'topics'/(sid+'.md'))
assert len({v['gap'] for v in items.values()})==5
for k,b in items.items():
    assert b['citation']==mapping[k]['citation'] and b['criteria_steps']==[]
    for t in mapping[k]['steps']:
        f,n=t['run'],t['seq']
        for body in (b['scope'],page):
            assert re.search(re.escape(f+'#'+str(n))+r'(?!\d)',body), (k,n)
    design=b['next_check']
    code=re.findall(r'```sql\s*\n(.*?)```',design,re.S|re.I)
    if k in [key(2),key(4),key(5)]:
        assert not code
        continue
    assert design in page and code
    z=[' '.join(q.strip().upper().split()) for block in code for q in block.splitlines() if q.strip() and not q.strip().startswith('--')]
    assert len(z)%2==0 and all(x=='SHOW WARNINGS;' for x in z[1::2])
    tests=z[::2]
    assert all(re.fullmatch(r'(?:SHOW PLUGINS|SELECT)\b[^;]*;',q) for q in tests)
    assert 'SELECT VERSION();' in tests and 'SHOW PLUGINS;' in tests
    picks=[i for i,x in enumerate(tests) if 'INFORMATION_SCHEMA.PLUGINS' in x and 'ORDER BY' in x and all(c in x for c in s[14]['columns'][:5])]
    shows=[i for i,x in enumerate(tests) if x.startswith('SHOW PLUGINS')]
    assert len(picks)>=2 and tests[picks[0]]==tests[picks[-1]] and picks[0]<min(shows)<=max(shows)<picks[-1]
    print(k,len(tests),'diagnostic pairs')
print('Candidate screen only. Manually verify scope, redaction and design.')
