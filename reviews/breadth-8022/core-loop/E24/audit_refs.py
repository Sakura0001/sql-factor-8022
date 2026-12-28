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
assert Counter(b['citation'] for b in m.values())=={'observed':11,'pending':1,'behavior':1}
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
            assert k==ids[1]+'#B7' and f=='work/evidence/R6/show-variables.json' and n==22
            assert x['conn']=='c1' and x['errno']==x['expect_errno']==1064 and x['errno_ok']
            assert s['criterion']=={'expect_errno':1064}
            criteria.remove((f,n))
        else:assert 'criterion' not in s
        codes[x['errno']]+=1
        empty+=x.get('rows')==[]
        seen.add((f,n))
    assert not criteria
assert (len(runs),len(seen),sum(codes.values()),empty,raw_checks)==(5,134,134,8,5)
assert codes=={0:124,1064:6,1054:2,1109:1,1193:1}
assert sum(t['bound'] for b in m.values() for t in b['steps'])==1
s=runs['work/evidence/R5/show-status.json']
a=runs['work/evidence/R6/show-variables.json']
v=runs['work/evidence/R6/show-variables2.json']
g=runs['work/evidence/G2/g2-batch6.json']
h=runs['work/evidence/G2/g2-batch7.json']
def names(d,n):
    keys=[x[0].casefold() for x in d[n]['rows']]
    assert len(keys)==len(set(keys))
    return set(keys)
def counts(d,seq):return [len(d[n]['rows']) for n in seq]
assert counts(s,range(5,9))==[401,401,396,401] and counts(g,[79,80])==[401,396]
assert names(s,5)==names(s,6)==names(s,8) and names(s,7)<names(s,6)
assert [s[i]['rows'] for i in [42,43]]==[[[226]],[[231]]] and s[46]['errno']==1109
assert counts(s,[10,11,12,13,14,15,47,48,49])==[4,1,5,1,3,0,1,1,0]
assert [s[n]['errno'] for n in (16,17,18,19)]==[1054,1064,1064,1064]
assert counts(s,[30,35,36,37,38])==[174,5,6,0,0]
assert s[32]['sql'].strip()=='FLUSH STATUS'
c={i:int(dict(s[i]['rows'])['Com_select']) for i in (20,21,30,31,33,34)}
assert 0<c[33]<c[30] and c[34]>c[31]
assert a[4]['rows']==[[553]] and a[5]['rows']==[[575]] and counts(a,[3])==[575]
assert counts(v,[37,38,39])==[575,575,553] and [len(v[i]['columns']) for i in (37,38,39)]==[1,2,2]
assert names(v,37)==names(v,38) and names(v,39)<names(v,38)
assert counts(a,range(6,17))==[1,1,1,1,74,1*74,1,1,0,1,0]
assert counts(v,range(27,33))==[1,0,1,1,2,1]
assert counts(a,[17,18,19,20])==[1,1,2,1]
assert [a[i]['expect_errno'] for i in (21,22,23,24,44)]==[1054,1064,1064,1064,1193]
assert all(a[i]['errno']==a[i]['expect_errno'] and a[i]['errno_ok'] for i in (21,22,23,24,44))
assert v[4]['rows']==v[7]['rows']==v[8]['rows'] and v[6]['rows']==v[14]['rows']==v[20]['rows'] and v[18]['rows']==v[19]['rows']
assert len({v[n]['rows'][0][1] for n in (4,6,18)})==3
assert v[19]['rows'][0][1]==v[21]['rows'][0][1] and v[20]['rows'][0][1]==v[22]['rows'][0][1]
assert len(a[37]['rows'][0][1])==a[38]['rows'][0][-1]==len(v[34]['rows'][0][1])==v[35]['rows'][0][-1]==v[36]['rows'][0][-1]==363
assert a[41]['rows']==[] and a[42]['rows']==[[0]] and len(a[43]['rows'])==1
for d,n,code in [(a,36,3090),(v,33,3090),(a,40,1287),(h,39,1287)]:
    assert d[n]['warnings'][0][:2]==['Warning',code] and d[n]['errno']==0
print('PASS E24 134 refs/steps, 5 runs, 13 branches, 5 raw errno checks, 1 binding, 8 empty sets; session-only names 5 and 22, session/global equivalence and lengths checked')
if len(sys.argv)==1:sys.exit()
batch=sys.argv[1]
assert re.fullmatch(r'e24(?:r[0-9]+)?',batch)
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
    if (sid==ids[0] and num=='B5') or (sid==ids[1] and num=='B8'):
        if '```sql' in design:flag(k,'privilege boundary')
    else:
        if '```sql' not in design:flag(k,'SQL')
        if design not in md:flag(k,'design sync')
print('Screening only, review SQL and metadata independently',sum(flags.values()),'flags')
