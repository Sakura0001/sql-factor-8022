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
assert m.keys()==src.keys() and len(m)==9
assert Counter(b['citation'] for b in m.values())=={'observed':9}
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
assert (len(runs),len(seen),sum(codes.values()),raw_checks)==(8,136,138,0)
assert codes=={0:115,1064:12,1205:3,1054:2,1238:2,1109:2,3896:1,1229:1}
a=runs['work/evidence/R4/show-databases.json']
o=runs['work/evidence/R5/show-master-status-open-tables.json']
x=runs['work/evidence/R5/show-open-tables-extra.json']
g=runs['work/evidence/G2/g2-batch5.json']
def size(q,n):return len(q[n]['rows']),len(q[n]['columns'])
assert [size(a,n) for n in (27,28,48,49)]==[(7,1)]*3+[(1,1)]
assert a[49]['rows']==[[7]] and a[49]['columns']==['COUNT(*)']
assert sorted(a[27]['rows'])==sorted(a[28]['rows'])==sorted(a[48]['rows'])
assert [len(a[i]['rows']) for i in range(29,41)]==[2,1,1,1,0,1,0,1,2,1,1,0]
assert a[32]['rows']==[['my-db']] and a[34]['rows']==a[39]['rows']==[['d']]
assert all(a[i]['columns']==['Database ('+a[i]['sql'].split("'")[1]+')'] for i in range(29,36))
assert [a[i]['errno'] for i in range(41,48)]==[1064,1054]+[1064]*5
assert Counter((t['run'],t['seq']) for b in m.values() for t in b['steps'])-Counter(seen)==Counter({('work/evidence/R4/show-databases-supp.json',i):1 for i in [17,18]})
assert size(o,12)==(44,4) and size(o,15)==(13,4) and size(x,30)==(49,4)
assert o[12]['columns']==['Database','Table','In_use','Name_locked']
assert [v for v in x[30]['rows'] if v[0]=='d']==[['d','t',2,0]]
assert [size(o,n) for n in (21,22,50)]==[(0,4)]*3
assert o[16]['errno']==o[20]['errno']==1064 and o[19]['errno']==1054
assert all("WHERE Database=" in o[n]['sql'] for n in [16,20])
assert all(n not in [t['seq'] for b in m.values() for t in b['steps'] if 'show-master-status' in t['run']] for n in [25,26,29,30,31,32])
assert o[29]['errno']==1192 and o[31]['errno']==1064
def snapshot(q,n,v):assert q[n]['rows']==[['d','t',v,0]] and q[n]['conn']=='c1'
for n,v in [(13,0),(14,0),(28,1),(34,0),(36,1),(39,0),(44,0),(46,0),(48,0)]:snapshot(o,n,v)
for n,v in [(14,1),(16,2),(18,2),(20,2),(24,3),(26,2)]:snapshot(x,n,v)
assert x[17]['errno']==x[19]['errno']==1064 and x[23]['conn']=='c3' and x[23]['errno']==1205
assert o[43]['errno']==o[45]['errno']==1205 and o[43]['conn']==o[45]['conn']=='c1' and o[47]['conn']=='c2'
assert o[51]['errno']==o[52]['errno']==1109 and size(o,53)==(1,3)
assert "LIKE '%OPEN%'" in x[27]['sql'] and size(x,27)==(0,1)
assert size(x,28)==(1,4) and x[28]['rows'][0][3]==3 and size(x,29)==(3,6)
assert [sum(v[i] is None for v in x[29]['rows']) for i in range(2,6)]==[1,1,3,3]
assert [size(g,n) for n in (28,29,34,38)]==[(1,1),(1,1),(1,4),(0,4)]
print('PASS E23 9 observed, 138 refs, 136 distinct, 8 runs, none bound; #49 scalar 7, G2 #34 1x4 #38 0x4; extra #29 NULL counts 1/1/3/3, timeout snapshots checked')
if len(sys.argv)==1:sys.exit()
batch=sys.argv[1]
assert re.fullmatch(r'e23(?:r[0-9]+)?',batch)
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
    if (sid==ids[1] and num=='B5') or (sid==ids[0] and num in ('B2','B3')):
        if '```sql' in design:flag(k,'privilege boundary')
    else:
        if '```sql' not in design:flag(k,'SQL')
        if design not in md:flag(k,'design sync')
print('Screening only, review SQL and metadata independently',sum(flags.values()),'flags')
