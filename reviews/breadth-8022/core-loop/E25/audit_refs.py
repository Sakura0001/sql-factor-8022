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
assert m.keys()==src.keys() and len(m)==7
assert Counter(b['citation'] for b in m.values())=={'observed':6,'candidate':1}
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
        assert x['conn']=='c1'
        err=x['errno']
        assert [w[:2] for w in x.get('warnings') or []]==([['Error',err]] if err else [])
        codes[err]+=1
        empty+=x.get('rows')==[]
        seen.add((f,n))
    assert not criteria
assert (len(runs),len(seen),sum(codes.values()),empty,raw_checks)==(3,35,35,6,0)
assert codes=={0:23,1064:7,1286:2,1227:3}
assert not m[ids[1]+'#B3']['steps']
s=runs['work/evidence/R4/show-engine.json']
a=runs['work/evidence/G1/admin.json']
g=runs['work/evidence/G2/g2-batch4.json']
assert s[8]['rows'][0][0]=='8.0.22'
for n in [9,11,12,13,14,18,22,24,26]:
    assert s[n]['columns']==['Type','Name','Status']
    if n in [9,13]:
        row,=s[n]['rows']
        assert row[1]=='' and row[2] and row[0]==s[9]['rows'][0][0]
    elif n==12:assert len(s[n]['rows'])==len({x[1] for x in s[n]['rows']})==243
    else:assert s[n]['rows']==[]
assert [s[i]['errno'] for i in (15,16,17,19,20,27,28,29)]==[1286]+[1064]*4+[1227]*3
assert g[44]['errno']==1286 and g[43]['sql'].startswith('CALL')
assert len(g[43]['rows'])==1 and len(g[43]['columns'])==3
assert len(s[30]['rows'])==2 and len(s[30]['columns'])==1
assert [a[i]['errno'] for i in (17,18,19)]==[1064]*3
h=['Engine','Support','Comment','Transactions','XA','Savepoints']
for step in (s[31],a[15],a[16]):
    assert step['columns']==h and len(step['rows'])==9
assert a[20]['columns']==[c.upper() for c in h if c!='Comment']
def by_key(n):
    rows=a[n]['rows']
    d={row[0].casefold():row[1:] for row in rows}
    assert len(d)==len(rows)==9
    return d
u,v,w=map(by_key,(15,16,20))
assert u==v and {k:r[:1]+r[2:] for k,r in u.items()}==w
assert Counter(r[0] for r in w.values())=={'YES':7,'DEFAULT':1,'NO':1}
assert w['innodb'][0]=='DEFAULT' and w['federated']==['NO',None,None,None]
print('PASS E25 35 refs 3 runs, no bindings or raw checks, 6 empty sets, 12 errors matched diagnostics, 3-column and inventory projections checked')
if len(sys.argv)==1:sys.exit()
batch=sys.argv[1]
assert re.fullmatch(r'e25(?:r[0-9]+)?',batch)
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
    if b['citation']=='observed' and 'candidate（零引用）' in b['gap']:flag(k,'citation contradiction')
    if 'STOWAGE' in str(b)+md:flag(k,'STOWAGE')
    design=b['next_check'] or ''
    if re.search(r'sys_config_|CREATE\s+USER|GRANT\s+EXECUTE|DEFINER\s*=\s*[`\x27]|CALL\s+\w+\.|IDENTIFIED\s+BY',scope+design,re.I):
        flag(k,'identity/privilege text')
    if sid==ids[0] and num=='B4':
        if '```sql' in design:flag(k,'privilege boundary')
    else:
        if '```sql' not in design:flag(k,'SQL')
        if design not in md:flag(k,'design sync')
print('Screening only, review SQL and metadata independently',sum(flags.values()),'flags')
