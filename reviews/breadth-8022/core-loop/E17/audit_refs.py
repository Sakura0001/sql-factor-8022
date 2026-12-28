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
assert m.keys()==src.keys() and len(m)==5
assert Counter(b['citation'] for b in m.values())=={'observed':5}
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
assert (len(runs),len(seen),sum(codes.values()),empty,raw_checks)==(4,101,101,7,0)
assert codes=={0:93,1064:6,1054:1,1049:1}
def run(name):
    return runs['work/evidence/'+name+'.json']
x=run('R5/show-table-status')
y=run('R5/show-table-status-extra')
z=run('G2/g2-batch6')
cols='Name Engine Version Row_format Rows Avg_row_length Data_length Max_data_length Index_length Data_free Auto_increment Create_time Update_time Check_time Collation Checksum Create_options Comment'.split()
for f,n in seen:
    t=runs[f][n]
    if t['sql'].upper().startswith('SHOW TABLE STATUS') and not t['errno']:
        assert t['columns']==cols and all(len(row)==18 for row in t['rows'])
        assert len(set(row[0] for row in t['rows']))==len(t['rows'])
def keys(n):
    return {r[0] for r in x[n]['rows']}
assert len(keys(17))==9 and keys(17)==keys(18)==keys(19)==keys(48)
assert not keys(20) and keys(54)==keys(17)-{'v1'} and 't_temp' not in keys(48)
assert [row[:2] for row in x[52]['rows']]==[['p0',1],['p1',1],['p2',1]]
assert [len(x[n]['rows']) for n in (22,23,24,25,26,27,29,30,31)]==[1,8,1,1,1,2,1,8,0]
assert x[28]['errno']==y[20]['errno']==1064 and y[21]['errno']==0 and len(y[21]['rows'])==1
def stats(run,n):
    (row,)=run[n]['rows']
    return row[4],row[10]
assert y[7]['rows']==[[3,3]] and y[10]['rows']==[[1,1]]
assert [stats(y,n) for n in (6,11,13)]==[(3,4),(3,4),(1,2)]
assert all(stats(x,n)==(3,4) for n in (38,40,42,44,46))
assert [stats(z,n)[0] for n in (73,76,78)]==[100,200,200]
assert x[58]['rows'][0][1]==0 and x[59]['rows'][0][15] is None
print('PASS E17 5 observed, 4 runs, 101 refs and unique steps, 7 empty sets, no criteria. Verified 18 columns, object sets, error codes, cache and checksum observations.')
if len(sys.argv)==1:sys.exit()
batch=sys.argv[1]
assert re.fullmatch(r'e17(?:r[0-9]+)?',batch)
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
    if num=='B5':
        if '```sql' in design:flag(k,'privilege boundary')
    else:
        if '```sql' not in design:flag(k,'SQL')
        if design not in md:flag(k,'design sync')
print('Screening only, review SQL and metadata independently',sum(flags.values()),'flags')
