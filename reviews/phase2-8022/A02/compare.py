from pathlib import Path
import json
R=Path(__file__).resolve().parent
F=R.parents[2]
def read(path):return json.loads(Path(path).read_text())
def steps(q):
 return read('phase2/evidence/runs/p2-'+q+'-'+suffix+'.json')['steps']
for suffix in 'ab':
 for c in ('f-length','f-char-length'):
  vals=['',None,'A','中','😀',b'A\0']
  expected=[None if v is None else len(v.encode() if c=='f-length' and isinstance(v,str) else v) for v in vals]
  assert steps(c)[3]['rows']==[expected]
  assert steps(c)[6]['rows']==([['41000000',4,'4100',2,'4100',2,4,2,None]] if c=='f-length' else [['41000000',4,4,'4100',2,2,'4100',2,2,None]])
  assert steps(c)[7]['rows']==([[3,1,3,2,2,2,2]] if c=='f-length' else [[1,3,2,2,2,2]])
 x01=steps('x01')[5]['rows']
 for i,v in enumerate([b'A\0',b'A\0B',b'A ',b'',None],1):
  cols=[v.ljust(5,b'\0') if v is not None else None,v,v]
  data=[];tails=[]
  for val in cols:
   data+=([None]*3 if val is None else [val.hex().upper(),len(val),len(val)])
   tails.append(None if val is None else val[-1:].hex().upper())
  assert x01[i-1]==[i]+data+[int(v is None)]*3+tails+[int(v is None)]*3
 x02=steps('x02')
 for offset,fixed,unique in [(4,True,True),(13,False,True),(22,True,False),(31,False,False)]:
  rows=[]
  for i,v in enumerate([b'a',b'a\0',b'a ',b'a'],1):
   if fixed:v=v.ljust(3,b'\0')
   h=v.hex().upper()
   duplicate=unique and h in [x[1] for x in rows]
   if not duplicate:rows.append([i,h,len(v)])
   assert x02[offset]['errno']==(1062 if duplicate else 0) and x02[offset+1]['rows']==rows
   offset+=2
print('LENGTH / CHAR_LENGTH scalar, table, cross; X01 5 inputs; X02 16 writes and row sets x 2 OK')
claims=read(F/'claims/8022/F-str-substring.json')['claims']
for c in claims:
 if c['claim_id'].endswith(('alias-equivalence','unit-model','syntax-equivalence','null-length-returns-null')):
  ev=c['evidence']
  print(c['claim_id'],len(ev),len({x['case_id'] for x in ev}),sum(x['verdict']!='match' for x in ev))
  for s in ev:
   if s['step_id'].endswith(('0017.s03','0021.s03','2112.s03')): print(s['step_id'],s['sql'],s['actual']['rows'])
for path in ['work/evidence','output/catalog.jsonl','output/branches.jsonl']:
 p=Path(path)
 orig=F/'sprint8022'/path
 if p.is_file():assert p.read_bytes()==orig.read_bytes()
 else:
  files={f.relative_to(p):f.read_bytes() for f in p.rglob('*.json')}
  assert files=={f.relative_to(orig):f.read_bytes() for f in orig.rglob('*.json')}
  print('R6 evidence files unchanged',len(files))
