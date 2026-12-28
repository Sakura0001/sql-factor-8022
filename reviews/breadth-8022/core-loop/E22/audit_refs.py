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
assert (len(runs),len(seen),sum(codes.values()),raw_checks)==(4,129,141,0)
assert codes=={0:132,1064:7,1054:2}
a=runs['work/evidence/R5/routines-code-status.json']
x=runs['work/evidence/R5/routines-status-extra.json']
g=runs['work/evidence/G2/g2-batch4.json']
h=runs['work/evidence/G2/g2-batch5.json']
def count(d,seq):return [len(d[i]['rows']) for i in seq]
assert a[24]['columns']==a[40]['columns']==['Db','Name','Type','Definer','Modified','Created','Security_type','Comment','character_set_client','collation_connection','Database Collation']
assert count(a,[24,25,26,27,28,29,30,31,32,34,35,40,41,42,43,46,47,49,52])==[28,9,1,2,9,0,5,1,28,23,0,28,23,28,0,1,8,9,0]
assert [sum(v[0]=='sys' for v in a[i]['rows']) for i in (24,25,34,40,41,49)]==[22,4,22,26,21,4]
assert a[26]['rows'][0][1]=='f_x' and {v[1] for v in a[27]['rows']}=={'f_x','fAx'}
assert [a[i]['errno'] for i in (33,36,37,38,39,44)]==[1054,1064,1064,1054,1064,1064]
assert a[43]['sql'].startswith('SHOW PROCEDURE STATUS') and 'FUNCTION' in a[43]['sql']
u,v=a[31]['rows'][0],a[46]['rows'][0]
assert not u[7] and v[7] and u[4]==u[5]==v[4]==v[5] and u[4].endswith('01:02:06')
left={tuple(t[:3]):[*t[4:8],bool(t[8])] for t in a[47]['rows']}
right={tuple(t[:3]):[t[6],*t[8:11],bool(t[7])] for i in (24,40,46) for t in a[i]['rows'] if t[0] in ('d','d2')}
assert len(a[47]['columns'])==9 and len(left)==8 and left==right
assert count(x,[7,11,13,24,25,26,27,29,31,33,34,35])==[1,1,1,5,1,1,1,1,0,2,6,1]
assert x[29]['rows'][0][:3]==['d2','p2','PROCEDURE'] and len(x[34]['columns'])==11
assert all(x[i]['errno']==1064 for i in [36,37,38]) and x[38]['sql'].startswith('SHOW FUNCTION STATUS LIMIT')
assert [x[i]['warnings'][0][:2] for i in (14,15,32)]==[['Note',1449],['Warning',4005],['Warning',4005]]
assert count(g,[74,75,76,77,80])==[3,1,1,1,1] and count(h,[80,81,82])==[16,1,1]
for d,i in [(x,7),(x,11),(x,13),(g,80)]:
    v=d[i]['rows'][0]
    assert v[4]>v[5] and v[7]
print('PASS E22 9 observed, 141 refs, 129 distinct, 4 runs, none bound; 8 matched keys after same-second comment change, 4 later timestamps, extra 34 is 6x11')
if len(sys.argv)==1:sys.exit()
batch=sys.argv[1]
assert re.fullmatch(r'e22(?:r[0-9]+)?',batch)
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
    if (sid==ids[0] and num=='B5') or (sid==ids[1] and num in ('B3','B4')):
        if '```sql' in design:flag(k,'privilege boundary')
    else:
        if '```sql' not in design:flag(k,'SQL')
        if design not in md:flag(k,'design sync')
print('Screening only, review SQL and metadata independently',sum(flags.values()),'flags')
