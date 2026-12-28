"""Static reference checks. The optional argument is a candidate directory name."""
from collections import Counter
from pathlib import Path
import re,json,sys
here=Path(__file__).resolve().parent
root=here.parents[3]
def rows(path,key):
    assert path.resolve()==path
    values=list(map(json.loads,path.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result

ids=json.loads((here/'dispatch.json').read_text())['topic_ids']
catalog=rows(root/'breadth-8022/data/catalog.jsonl','id')
src={b['branch_id']:b for sid in ids for b in catalog[sid]['branches']}
m=rows(here/'step-map.jsonl','branch_id')
assert m.keys()==src.keys() and len(m)==15
assert Counter(b['citation'] for b in m.values())=={'observed':14,'candidate':1}
seen=set()
runs={}
codes=Counter()
empty=0
for k,b in src.items():
    assert b['citation']==m[k]['citation'] and not (b.get('claim_review') or {}).get('criteria_steps')
    assert [(e['run'],s) for e in b['evidence'] for s in e['seq']]==[(s['run'],s['seq']) for s in m[k]['steps']]
    for s in m[k]['steps']:
        f,n=s['run'],s['seq']
        if f not in runs:
            p=(root/'sprint8022'/f).resolve()
            assert root/'sprint8022/work/evidence' in p.parents
            steps=json.loads(p.read_text())['steps']
            runs[f]={v['seq']:v for v in steps}
            assert len(steps)==len(runs[f])
        x=runs[f][n]
        assert x['conn']==s['conn'] and not s['bound']
        assert all(x.get(v) is None for v in ('expect_errno','expect_rows'))
        codes[x['errno']]+=1
        empty+=x.get('rows')==[]
        seen.add((f,n))
assert (len(runs),len(seen),sum(codes.values()),empty)==(6,95,105,11)
assert codes=={0:89,1064:11,1054:4,1115:1}
def run(name):
    return runs['work/evidence/'+name+'.json']
x=run('G1/set_show')
assert x[23]['rows']==x[27]['rows']==x[29]['rows']==[['utf8mb4','latin1','utf8mb4','latin1_swedish_ci']]
assert x[25]['rows']==[['latin1','latin1','latin1','latin1_swedish_ci']]
assert x[30]['errno']==1115 and x[32]['rows'] is None
x=run('R4/charset-collation')
assert [len(x[n]['rows']) for n in [4,5,6,8,9,10,11,20,21,23,26,33]]==[41,2,1,0,15,4,0,272,75,41,50,41]
assert x[25]['rows']==[['utf8mb4_0900_ai_ci','utf8mb4',255,'Yes','Yes',0,'NO PAD']]
y=run('R4/charset-collation-is')
assert y[6]['rows']==[[49]] and len(y[7]['rows'])==49
assert y[14]['rows']==[] and y[15]['rows']==y[16]['rows']==x[25]['rows']
assert set(map(tuple,y[9]['rows']))==set(map(tuple,x[21]['rows']))
print('PASS E15 15 branches, 6 runs, 95 steps, 105 refs, 0 criteria. By reference:',dict(codes),'empty sets',empty)
if len(sys.argv)==1:sys.exit()
batch=sys.argv[1]
assert re.fullmatch(r'e15(?:r[0-9]+)?',batch)
base=root/'breadth-work'/batch
dst=rows(base/'branches.jsonl','branch_id')
assert dst.keys()==src.keys()
flags=Counter()
def flag(k,kind):
    if flags[k,kind]==0:print('inspect',k,kind)
    flags[k,kind]+=1
for k,b in dst.items():
    assert b['citation']==src[k]['citation'] and b['criteria_steps']==[]
    sid,num=k.split('#')
    page=base/'topics'/(sid+'.md')
    assert page==page.resolve()
    md=page.read_text()
    scope=b['scope']
    for t in m[k]['steps']:
        f,n=t['run'],t['seq']
        x=runs[f][n]
        for label,txt in [('scope',scope),('page',md)]:
            hit=re.search(re.escape(f+'#'+str(n))+r'(?!\d)',txt)
            if not hit:flag(k,label+' reference');continue
            fragment=txt[hit.end():].split('work/evidence/')[0].splitlines()[0]
            if x['conn'] not in fragment or not re.search(r'(?<!\d)'+str(x['errno'])+r'(?!\d)',fragment):
                flag(k,label+' conn/errno')
    design=b['next_check'] or ''
    if re.search(r'CREATE\s+USER|GRANT\s+EXECUTE|DEFINER\s*=|IDENTIFIED\s+BY',scope+design+md,re.I):
        flag(k,'identity/privilege text')
    if num=='B5' and sid!=ids[0]:
        if '```sql' in design:flag(k,'privilege boundary')
    elif num!='B5':
        if '```sql' not in design:flag(k,'SQL')
        if design not in md:flag(k,'design sync')
print('Screening only, review SQL and metadata independently',sum(flags.values()),'flags')
