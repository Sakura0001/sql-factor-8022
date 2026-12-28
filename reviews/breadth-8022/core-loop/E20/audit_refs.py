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
assert m.keys()==src.keys() and len(m)==8
assert Counter(b['citation'] for b in m.values())=={'observed':6,'candidate':2}
seen=set()
runs={}
codes=Counter()
empty=raw_checks=0
for k,b in src.items():
    assert b['citation']==m[k]['citation'] 
    criteria={(t['run'],t['seq']) for t in (b.get('claim_review') or {}).get('criteria_steps',[])}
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
        assert x['conn']==s['conn'] and s['bound']==((f,n) in criteria)
        assert x.get('expect_rows') is None
        if x.get('expect_errno') is not None:raw_checks+=1
        assert not s['bound'] and 'criterion' not in s
        codes[x['errno']]+=1
        empty+=x['rows']==[]
        seen.add((f,n))
    assert not criteria
assert (len(runs),len(seen),sum(codes.values()),empty,raw_checks)==(4,57,60,1,0)
assert codes=={0:46,1064:8,1539:5,1044:1}
def run(name):
    return runs['work/evidence/'+name+'.json']
a=run('R4/show-create-event')
assert a[5]['rows'][0][-1]=='8.0.22'
assert all(len(a[n]['columns'])==7 for n in (6,7,12,17,20,24))
assert a[6]['rows']==a[7]['rows']
assert ' DISABLE ' in a[6]['rows'][0][3] and ' ENABLE ' in a[12]['rows'][0][3]
assert 'BEGIN' in a[17]['rows'][0][3]
assert a[20]['rows'][0][-3:]==['latin1','latin1_swedish_ci','utf8mb4_0900_ai_ci']
assert a[24]['rows'][0][1]=='ANSI_QUOTES'
assert [a[n]['errno'] for n in (8,9,10,29,30,31,32,33,41)]==[1539]*3+[1064]*5+[1044]
assert len(a[35]['columns'])==15 and len(a[36]['columns'])==8
left={x[1]:[x[10]]+x[-3:] for x in a[35]['rows']}
right={x[0]:[x[2]]+x[-3:] for x in a[36]['rows']}
assert left==right and set(left)=={'e_min','e_blk','e_cs','e_sm','e_def'}
assert {k:v[0] for k,v in left.items()}=={k:('ENABLED' if k=='e_min' else 'DISABLED') for k in left}
assert all(v[3]=='NOT PRESERVE' for v in a[36]['rows'])
other=run('R4/show-create-routine')
assert [k for k,x in other.items() if 'e_min' in x['sql'].lower()]==[62] and other[62]['errno']==1539
g=run('G2/g2-batch3')
assert g[28]['rows'][0][0]=='e_pres' and ' PRESERVE ' in g[28]['rows'][0][3] and g[30]['errno']==1539
x=run('G1/admin')
assert [len(x[i]['rows']) for i in range(41,49)]==[2,2,2,2,1,1,2,0]
assert {v[1] for v in x[41]['rows']}=={'e1','e2'} and x[48]['errno']==0
assert all(x[i]['errno']==1064 for i in (49,50,51))
print('PASS E20 8 branches 4 runs 60 refs 57 steps 1 empty result 0 bound; 7/15/8 columns, common fields, status, names, filters and errors')
if len(sys.argv)==1:sys.exit()
batch=sys.argv[1]
assert re.fullmatch(r'e20(?:r[0-9]+)?',batch)
base=root/'breadth-work'/batch
dst=rows(base/'branches.jsonl','branch_id')
assert dst.keys()==src.keys()
flags=Counter()
def flag(k,kind):
    if flags[k,kind]==0:print('inspect',k,kind)
    flags[k,kind]+=1
for k,b in dst.items():
    assert b['citation']==src[k]['citation'] and b['criteria_steps']==(src[k].get('claim_review') or {}).get('criteria_steps',[])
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
    if re.search(r'sys_config_|CREATE\s+USER|GRANT\s+EXECUTE|DEFINER\s*=\s*[`\x27]|CALL\s+\w+\.|IDENTIFIED\s+BY',scope+design,re.I):
        flag(k,'identity/privilege text')
    if sid==ids[0] and num=='B3':
        if '```sql' in design:flag(k,'privilege boundary')
    else:
        if '```sql' not in design:flag(k,'SQL')
        if design not in md:flag(k,'design sync')
print('Screening only, review SQL and metadata independently',sum(flags.values()),'flags')
