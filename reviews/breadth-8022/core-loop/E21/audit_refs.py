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
assert Counter(b['citation'] for b in m.values())=={'observed':7}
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
assert (len(runs),len(seen),sum(codes.values()),empty,raw_checks)==(2,80,126,0,0)
assert codes=={0:107,1064:12,1305:7}
assert [sum(len(b['steps']) for k,b in m.items() if k.startswith(sid+'#')) for sid in ids]==[58,68]
a=runs['work/evidence/R4/show-create-routine.json']
g=runs['work/evidence/G2/g2-batch3.json']
assert a[10]['rows'][0][-1]=='8.0.22'
assert all(a[n]['sql'].startswith('SHOW CREATE PROCEDURE') and a[n]['errno']==1064 for n in range(36,42))
assert all(a[n]['errno']==1305 for n in (13,14,19,22,23,24)) and g[24]['errno']==1305
assert a[14]['sql'].endswith('nosuchdb.p_min') and all(a[n]['sql'].startswith('SHOW CREATE FUNCTION ') for n in (22,23,24))
for dataset,n,kind in [(a,11,'Procedure'),(a,15,'Procedure'),(a,16,'Procedure'),(a,17,'Procedure'),(a,20,'Function'),(a,21,'Function'),(g,10,'Function')]:
    assert dataset[n]['columns']==[kind,'sql_mode','Create '+kind,'character_set_client','collation_connection','Database Collation']
assert a[11]['rows']==a[12]['rows']==a[18]['rows']
assert g[10]['rows'][0][0]=='f_case'
assert '(s CHAR(20)) RETURNS char(50) CHARSET utf8mb4' in a[21]['rows'][0][2]
assert 'IN a INT, OUT b INT, INOUT c INT' in a[15]['rows'][0][2]
assert all(w in a[16]['rows'][0][2] for w in ('MODIFIES SQL DATA','SQL SECURITY INVOKER','COMMENT','BEGIN'))
assert 'IF ' in a[17]['rows'][0][2]
assert a[27]['rows'][0][-3:]==g[14]['rows'][0][-3:]==['latin1','latin1_swedish_ci','utf8mb4_0900_ai_ci']
assert a[31]['rows'][0][1]==g[17]['rows'][0][1]=='ANSI_QUOTES'
assert g[17]['rows'][0][3]=='latin1' and a[31]['rows'][0][3]=='utf8mb4'
assert "WHERE ROUTINE_SCHEMA='d'" in a[59]['sql'] and len(a[59]['columns'])==10
assert [len(a[n]['rows']) for n in (59,60,61)]==[12,10,2]
assert all(len(a[n]['columns'])==11 for n in (60,61))
left={(v[0],v[1]):[v[8],bool(v[9]),*v[4:7]] for v in a[59]['rows']}
right={(v[1],v[2]):[v[6],bool(v[7]),*v[8:11]] for n in (60,61) for v in a[n]['rows'] if v[0]=='d'}
assert len(left)==12 and left==right
assert left['p_ch','PROCEDURE'][:2]==['INVOKER',True]
assert left['f_par','FUNCTION'][:2]==['DEFINER',False]
for dataset,seq in [(a,(46,55)),(g,(61,66))]:
    assert all(len(dataset[n]['rows'])==1 and len(dataset[n]['columns'])==6 and dataset[n]['rows'][0][2] is None for n in seq)
for dataset,seq in [(a,(51,58)),(g,(51,56,71))]:
    assert all(len(dataset[n]['rows'])==1 and len(dataset[n]['columns'])==6 and dataset[n]['rows'][0][2] is not None for n in seq)
print('PASS E21 7 observed, 126 refs, 80 distinct, 2 runs, none bound; six errors reference procedures twice; 12 shared keys, 4 SQL NULL and 5 non-NULL restricted definition cells')
if len(sys.argv)==1:sys.exit()
batch=sys.argv[1]
assert re.fullmatch(r'e21(?:r[0-9]+)?',batch)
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
    if (sid==ids[0] and num=='B2') or (sid==ids[1] and num=='B3'):
        if '```sql' in design:flag(k,'privilege boundary')
    else:
        if '```sql' not in design:flag(k,'SQL')
        if design not in md:flag(k,'design sync')
print('Screening only, review SQL and metadata independently',sum(flags.values()),'flags')
