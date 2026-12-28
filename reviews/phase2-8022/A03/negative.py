from pathlib import Path
import subprocess,json,sys,tempfile,shutil
out={}
D=Path(__file__).resolve().parent
def run(*args):
 p=subprocess.run([sys.executable,'-B',*args],cwd=b,capture_output=True,timeout=180,text=True)
 return p.returncode,p.stdout
with tempfile.TemporaryDirectory() as t:
 b=Path(t)/'sprint8022'
 shutil.copytree('.',b)
 path=b/'phase2/records.jsonl'
 orig=path.read_bytes()
 run_b=b/'phase2/evidence/runs/p2-f-length-b.json'
 orig_b=run_b.read_bytes()
 for mode in ['empty-evidence','wrong-record-version','wrong-existing-step','same-run-twice','stale-raw-sql','observed-upgrade','conflict-upgrade']:
  rs=[json.loads(x) for x in orig.splitlines()]
  r=next(x for x in rs if x['id']=='P2-F-LENGTH')
  f=r['facts'][0]
  rawp=b/'phase2/deep/raw-cases.jsonl'
  orig_raw=rawp.read_bytes()
  if mode=='empty-evidence':f['evidence']=[]
  if mode=='wrong-record-version':r['target']='8.0.45'
  if mode=='wrong-existing-step':
   for ref in f['evidence']:ref['seqs']=[7]
  if mode=='same-run-twice':run_b.write_bytes(run_b.with_name('p2-f-length-a.json').read_bytes())
  if mode=='stale-raw-sql':
   r=rs[0]
   rawp.write_bytes(orig_raw.replace(b'SELECT HEX(SUBSTRING(b, -1, 1)) FROM t',b'SELECT 999 FROM t'))
   assert rawp.read_bytes()!=orig_raw
  if mode in ['observed-upgrade','conflict-upgrade']:
   r=next(x for x in rs if x['id']==('P2-V02' if mode=='observed-upgrade' else 'P2-DEEP-O-TRIGGER-NEW-G'))
   r['citation']=r['facts'][0]['citation']='behavior'
  path.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
  code,raw=run('lookup.py','--phase2',r['id'],'--citation','behavior','--proof')
  data=json.loads(raw)
  hit=data['items'][0]['phase2'] if data['items'] else {}
  validation=run('tools/p2_reverse_validation.py')[0]
  audit=run('tools/r6_audit.py')[0]
  out[mode]=dict(count=data['count'],fact_citable=hit.get('facts',[{}])[0].get('citable'),validation_exit=validation,audit_exit=audit)
  print(mode,out[mode],flush=True)
  path.write_bytes(orig);run_b.write_bytes(orig_b);rawp.write_bytes(orig_raw)
 (D/'negative.json').write_text(json.dumps(out,indent=2))
