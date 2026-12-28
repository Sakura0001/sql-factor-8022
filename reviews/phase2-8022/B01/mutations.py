from pathlib import Path
import json,subprocess,sys,shutil,tempfile
R=Path(__file__).resolve().parent
def probe(root,*args):
 p=subprocess.run([sys.executable,'-B',*args],cwd=root,timeout=150,capture_output=True,text=True)
 if args[0]=='lookup.py':
  assert p.returncode==0,p.stderr
  d=json.loads(p.stdout)
  return [[f['fact_id'],f['citable']] for item in d['items'] for f in item['phase2']['facts']]
 return [p.returncode,(p.stdout+p.stderr)[-190:]]
out={}
for mode,rel,rid in [('warning','phase2/evidence/runs/x06-overlong-b.json','P2-X06.insert-ignore-strict'),('charset','work/evidence/R5/charset/charset-boundaries.json','P2-Q09.utf8mb4-emoji')]:
 with tempfile.TemporaryDirectory() as td:
  sub=Path(td)/'sprint8022'
  shutil.copytree('.',sub)
  f=sub/rel
  d=json.loads(f.read_bytes())
  if mode=='warning':
   d['steps'][18]['warnings']=[]
   d['steps'][18]['warning_count']=0
   rid=next(f['fact_id'] for r in map(json.loads,open('phase2/records.jsonl')) if r['id']=='P2-X06' for f in r['facts'] if 19 in f['evidence'][0]['seqs'])
  else:
   d['steps'][3]['sql']=d['steps'][3]['sql'].replace('VARCHAR(20)','VARCHAR(2)')
  f.write_text(json.dumps(d))
  res={'file':rel,'fact':rid}
  out[mode]=res
  for name,args in [('behavior',['lookup.py','--phase2',rid,'--proof','--citation','behavior']),('reverse',['tools/p2_reverse_validation.py']),('audit',['tools/r6_audit.py']),('suite',['tools/p2_b01_checks.py'])]:
   res[name]=probe(sub,*args)
   (R/'mutations.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
   print(mode,name,res[name],flush=True)
