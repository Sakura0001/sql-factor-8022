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
assert m.keys()==src.keys() and len(m)==13
assert Counter(b['citation'] for b in m.values())=={'observed':10,'pending':2,'behavior':1}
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
        if s['bound']:
            assert k==ids[1]+'#B6' and f=='work/evidence/R6/show-triggers.json' and n==32
            assert x['conn']=='c1' and x['errno']==x['expect_errno']==1064 and x['errno_ok']
            assert s['criterion']=={'expect_errno':1064}
            criteria.remove((f,n))
        else:assert 'criterion' not in s
        codes[x['errno']]+=1
        empty+=x.get('rows')==[]
        seen.add((f,n))
    assert not criteria
assert (len(runs),len(seen),sum(codes.values()),empty,raw_checks)==(8,130,132,8,6)
assert codes=={0:112,1064:10,1049:2,1360:5,1227:1,1054:1,1046:1}
assert sum(t['bound'] for b in m.values() for t in b['steps'])==1
def run(name):
    return runs['work/evidence/'+name+'.json']
a=run('R4/show-databases-supp')
assert all(not re.search(r'FOLLOWS|PRECEDES',a[n]['rows'][0][2],re.I) for n in [21,22])
assert {r[1]:r[3] for r in a[24]['rows']}=={'trg1':2,'trg3':3,'trg4':1,'trg_x':1}
assert a[20]['errno']==a[28]['errno']==1360
x=run('R6/show-triggers')
assert len(x[12]['columns'])==11 and len(a[21]['columns'])==7
assert [len(x[n]['rows']) for n in range(16,23)]==[2,0,2,1,0,3,2]
assert {v[0] for v in x[27]['rows']}=={'trg_ai','trg_au'}
assert x[35]['conn']=='c2' and x[35]['errno']==1046
assert [x[n]['expect_errno'] for n in (29,31,32,33,34,35)]==[1054,1064,1064,1064,1049,1046]
g=run('G2/g2-batch3')
assert len({g[n]['rows'][0][-1] for n in (33,36,39)})==1
assert g[34]['rows'][0][0]!=g[37]['rows'][0][0]
y=run('R6/show-triggers3')
assert len({y[n]['rows'][0][-1] for n in (10,13,17,21)})==1
assert y[16]['rows'][0][5]=='2026-12-15 20:04:40.480000' and y[17]['rows'][0][-1]=='2026-12-16 09:04:40.480000'
print('PASS E19 13 branches 8 runs 132 refs 130 steps 8 empty results 6 raw expectations 1 bound error (#32 c1 1064); action order, filtering, timezone verified against raw steps')
if len(sys.argv)==1:sys.exit()
batch=sys.argv[1]
assert re.fullmatch(r'e19(?:r[0-9]+)?',batch)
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
    if (sid==ids[0] and num=='B4') or (sid==ids[1] and num in ('B7','B8')):
        if '```sql' in design:flag(k,'privilege boundary')
    else:
        if '```sql' not in design:flag(k,'SQL')
        if design not in md:flag(k,'design sync')
print('Screening only, review SQL and metadata independently',sum(flags.values()),'flags')
