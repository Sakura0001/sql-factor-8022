"""Static review of E09 references, never import or execute candidate files."""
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
batch=sys.argv[1]
assert re.fullmatch('e09(?:r[1-9][0-9]*)?',batch)
base=root/'breadth-work'/batch
assert not base.is_symlink()
data=rows(base/'branches.jsonl','branch_id')
assert src.keys()==data.keys()==mapping.keys() and len(src)==8
counts=Counter()
distinct=set()
bound=[]
for key,row in data.items():
    b=src[key]
    m=mapping[key]
    assert b['citation']==row['citation']==m['citation']
    assert row['criteria_steps']==(b.get('claim_review') or {}).get('criteria_steps',[])
    wanted={(s['run'],s['seq']) for s in row['criteria_steps']}
    expected=[(s['run'],n) for s in b['evidence'] for n in s['seq']]
    assert expected==[(s['run'],s['seq']) for s in m['steps']]
    sid,branch=key.split('#')
    page=(base/'topics'/f'{sid}.md').read_text()
    block=re.split(r'^### '+branch+r'\b',page,flags=re.M)
    counts[b['citation']]+=1
    for s in m['steps']:
        r,n=s['run'],s['seq']
        t=raw(r)[n]
        assert t['conn']==s['conn']=='c1'
        assert s['bound']==((r,n) in wanted)
        distinct.add((r,n))
        counts['refs']+=1
        if s['bound']:
            assert s['criterion']=={'expect_errno':t['errno']} and t['errno_ok'] is True
            bound.append((branch,n,t['errno']))
        else:assert 'criterion' not in s
        ref=r+'#'+str(n)
        scope=re.split(re.escape(ref)+r'(?!\d)',row['scope'])
        if len(scope)!=2 or not re.search(r'errno\s*=\s*'+str(t['errno'])+r'(?!\d)',scope[1].split('work/evidence/')[0]):
            print('inspect scope errno',key,n)
        part=scope[-1].split('work/evidence/')[0]
        if len(block)==2:
            lines=[l for l in block[1].split('\n### ')[0].splitlines() if ref in l]
            if not lines:print('inspect topic ref',key,n)
            elif s['bound'] and any('无判据' in l for l in lines):print('incorrect label: bound as unbound',key,n)
        if not s['bound'] and '仅绑定错误码' in part:print('incorrect label: unbound as bound',key,n)
        if n in (41,82) and r.startswith('work/evidence/C'):
            assert t['errno']==0 and any(w[:2]==['Note',1305] for w in t['warnings'])
            if not re.search(r'Note\s*1305',part,re.I):print('missing attached Note 1305',key,n)
assert counts==dict(refs=33,behavior=2,observed=3,candidate=3) and len(distinct)==30 and raw.cache_info().currsize==4
assert sorted(bound)==[('B1',6,1126),('B2',10,1064)]
b=raw('work/evidence/B/create-function-loadable.json')
assert b[6]['sql'].split('SONAME')[-1]==b[7]['sql'].split('SONAME')[-1]
assert len(b[16]['sql'].split('SONAME')[-1].strip())==2
assert b[17]['rows']==[[0]] and len(b[18]['rows'])==5
assert all('WHERE' not in b[n]['sql'].upper() for n in [17,18])
assert not b[20]['rows'] and b[21]['rows']==[[0]]
b2=raw('work/evidence/B2/routines-events.json')
assert [len(re.search(r'FUNCTION (\S+)',b2[n]['sql'])[1].strip(chr(96))) for n in (42,43)]==[64,65]
assert [b2[n]['errno'] for n in range(41,48)]==[0,1126,1059,1124,1124,0,1126]
c=raw('work/evidence/C/drop-event-routines.json')
assert c[42]['rows'][0][:2]==['Note',1305] and c[43]['rows']==[[0]] and c[44]['rows']==[[5]]
assert all('WHERE' not in c[n]['sql'].upper() for n in (43,44))
for i,path in enumerate(sorted([*base.rglob('*'),root/'breadth-work/handoff'/(batch+'.md')])):
    assert not path.is_symlink()
    if path.is_dir():continue
    assert path.is_file()
    for n,l in enumerate(path.read_text().splitlines(),1):
        if re.search(r'```sql|/Users/|/tmp/|[\w-]+\.(so|dll|dylib)\b|@\w+\b',l,re.I):print('inspect sensitive or executable text',i,n)
print('PASS source mapping only: 8 branches, 33 references, 30 steps, 4 runs, 2 bound errors, 3 observed and 3 candidates')
print('B #6/#7 same library reference, #16 empty reference, #17 count=0, #18 five rows; B2 #42/43 lengths 64/65; C #41 and C2 #82 both Note 1305, C #42 independent confirmation')
