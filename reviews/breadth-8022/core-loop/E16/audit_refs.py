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
assert m.keys()==src.keys() and len(m)==12
assert Counter(b['citation'] for b in m.values())=={'observed':8,'pending':2,'behavior':2}
seen=set()
runs={}
codes=Counter()
empty=raw_checks=0
bound={}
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
            assert f=='work/evidence/R6/show-tables.json' and x['errno_ok'] is True and x['errno']==x['expect_errno']
            assert s['criterion']=={'expect_errno':x['errno']}
            bound[k]=(n,x['conn'],x['errno'])
            criteria.remove((f,n))
        else:assert 'criterion' not in s
        codes[x['errno']]+=1
        empty+=x.get('rows')==[]
        seen.add((f,n))
    assert not criteria
assert (len(runs),len(seen),sum(codes.values()),empty,raw_checks)==(9,174,176,15,14)
assert codes=={0:149,1064:12,1054:4,1049:3,1046:2,1146:2,1370:2,1305:1,1142:1}
assert bound=={ids[0]+'#B6':(41,'c2',1046),ids[0]+'#B7':(38,'c1',1064)}
def run(name):
    return runs['work/evidence/'+name+'.json']
x=run('R6/show-tables')
assert [len(x[n]['rows']) for n in range(19,26)]==[5,5,3,2,1,0,6]
assert x[29]['errno']==1064 and 'LIMIT 3' in x[29]['sql']
assert x[34]['rows']==x[35]['rows']==[]
y=run('R6/show-tables3')
assert [len(y[n]['rows']) for n in range(12,16)]==[0,1,0,1] and y[16]['errno']==1054
assert y[18]['columns']==['Tables_in_d']
z=run('R4/show-columns')
assert [(len(z[n]['rows']),len(z[n]['columns'])) for n in range(9,14)]==[(8,6),(8,6),(8,9),(10,6),(10,9)]
assert z[14]['errno']==1064 and z[36]['errno']==1146
for n,fields in [(12,{'DB_TRX_ID','DB_ROLL_PTR'}),(38,{'DB_TRX_ID','DB_ROLL_PTR','DB_ROW_ID'})]:
    assert {r[0] for r in z[n]['rows'] if r[0].startswith('DB_')}==fields
print('PASS E16 12 branches, 9 runs, 174 steps, 176 refs, 15 empty refs. Raw errno expectations 14 refs; branch bindings only',bound)
if len(sys.argv)==1:sys.exit()
batch=sys.argv[1]
assert re.fullmatch(r'e16(?:r[0-9]+)?',batch)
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
    if re.search(r'CREATE\s+USER|GRANT\s+EXECUTE|DEFINER\s*=|IDENTIFIED\s+BY',scope+design+md,re.I):
        flag(k,'identity/privilege text')
    if num=='B5' and sid!=ids[0]:
        if '```sql' in design:flag(k,'privilege boundary')
    else:
        if '```sql' not in design:flag(k,'SQL')
        if design not in md:flag(k,'design sync')
print('Screening only, review SQL and metadata independently',sum(flags.values()),'flags')
