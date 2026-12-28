import json,zipfile,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent
F=R.parents[2]
def load(z):return {v['id']:v for v in map(json.loads,z.read('sprint8022/phase2/records.jsonl').splitlines())}
old,new=[zipfile.ZipFile(F/'phase2-work/releases'/('mysql-8022-p2-b02r%d.zip'%i)) for i in (1,2)]
a,b=load(old),load(new)
assert a.keys()==b.keys()
added=[];changes={}
for k,x in a.items():
 y=b[k]; before=x.get('aliases',[]);after=y.get('aliases',[])
 assert set(before)<=set(after)
 assert {f['fact_id'] for f in y['facts']}<=set(after)
 assert len(set(after))==len(after),k
 added.extend(sorted(set(after)-set(before)))
 assert len(x['facts'])==len(y['facts'])
 for f,g in zip(x['facts'],y['facts']):
  assert f['fact_id']==g['fact_id'] and f['evidence']==g['evidence'] and f['citation']==g['citation']
  if f!=g:changes[g['fact_id']]={n:g[n] for n in g if f.get(n)!=g[n]}
assert set(added)==set(json.loads((R/'../B02R1/roundtrip.json').read_text())['unreachable'])
for n in old.namelist():
 if n.startswith('sprint8022/phase2/evidence/') and old.read(n)!=new.read(n):
  assert n.endswith('-criteria.json')
  x,y=[json.loads(z.read(n)) for z in (old,new)]
  for d in (x,y):
   d.pop("note",None)
   for case in d['cases'].values():case.pop('conditions',None)
  assert x==y,n
print(json.dumps({'added':added,'changes':changes},ensure_ascii=False,indent=2))
