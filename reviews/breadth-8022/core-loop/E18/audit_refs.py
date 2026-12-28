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
assert Counter(b['citation'] for b in m.values())=={'observed':8}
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
        empty+=x.get('rows')==[]
        seen.add((f,n))
    assert not criteria
assert (len(runs),len(seen),sum(codes.values()),empty,raw_checks)==(5,88,89,0,0)
assert codes=={0:69,1064:10,1049:4,1142:2,1146:1,1347:1,1356:1,1054:1}
def run(name):
    return runs['work/evidence/'+name+'.json']
db=run('R4/show-create-database')
view=run('R4/show-create-trigger-view')
g=run('G2/g2-batch4')
assert db[8]['rows']==db[9]['rows'] and db[10]['rows']==db[11]['rows']
assert 'IF NOT EXISTS' in db[10]['rows'][0][1] and db[12]['errno']==db[13]['errno']==1049
assert db[26]['rows'][0][0]=='D'
assert [v[5] for v in db[32]['rows']]==['YES','NO','YES']
assert all(v[4] is None for v in db[32]['rows']) and all(v[2]=='' for v in db[33]['rows'])
assert db[36]['errno']==1049 and len(db[39]['rows'])==8
a=run('G2/g2-batch3')
assert a[101]['rows']==a[103]['rows'] and chr(96)+'my-db'+chr(96) in a[101]['rows'][0][1]
assert a[97]['rows'][0][-1]=='READ ONLY=1'
assert view[53]['rows'][0][0]=='v3' and 'TEMPTABLE' in view[53]['rows'][0][1]
assert view[53]['columns']==['View','Create View','character_set_client','collation_connection']
assert view[63]['errno']==0 and run('R4/show-create-table')[63]['errno']==1054
assert [view[i]['errno'] for i in [54,55,56]]==[1146,1049,1347]
assert [v[2:5] for v in view[76]['rows'][:3]]==[['DEFINER','NONE','YES'],['DEFINER','CASCADED','YES'],['INVOKER','NONE','NO']]
assert g[26]['errno']==0 and g[26]['warnings'][0][:2]==['Warning',1356]
assert g[27]['errno']==1356 and g[27]['warnings'][0][:2]==['Error',1356]
assert g[16]['rows'][0][-2:]==['latin1','latin1_swedish_ci']
assert all('concat(' in view[n]['rows'][0][1] for n in [71,73])
assert 'ALGORITHM' not in view[71]['rows'][0][1] and 'ALGORITHM' in view[73]['rows'][0][1]
assert 'leading comment' not in view[75]['rows'][0][1]
assert [k for k in m if any(t['run'].endswith('/show-create-trigger-view.json') and t['seq']==53 for t in m[k]['steps'])]==[ids[1]+'#B1',ids[1]+'#B4']
print('PASS E18 8 observed, 5 runs, 89 refs, 88 unique steps, no criteria. Projections, overlap, case, options, quote, 1356 diagnostics checked.')
if len(sys.argv)==1:sys.exit()
batch=sys.argv[1]
assert re.fullmatch(r'e18(?:r[0-9]+)?',batch)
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
    if re.search(r'CREATE\s+USER|GRANT\s+EXECUTE|DEFINER\s*=\s*[`\x27]|CALL\s+\w+\.|IDENTIFIED\s+BY',scope+design,re.I):
        flag(k,'identity/privilege text')
    if num=='B3' and sid==ids[1]:
        if '```sql' in design:flag(k,'privilege boundary')
    else:
        if '```sql' not in design:flag(k,'SQL')
        if design not in md:flag(k,'design sync')
print('Screening only, review SQL and metadata independently',sum(flags.values()),'flags')
