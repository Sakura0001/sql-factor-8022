import sys,json,shutil,subprocess,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent
out={}
with tempfile.TemporaryDirectory() as td:
 s=Path(td)/'sprint8022'
 shutil.copytree('.',s)
 p=s/'phase2/records.jsonl'
 src=p.read_text()
 for kind in ['missing','wrong_type','wrong_claim','conditions','duplicate']:
  rr=list(map(json.loads,src.splitlines()))
  comps=next(x for x in rr if x['id']=='P2-T-BLOB')['r6_comparison']['fact_comparison']
  cell=next(x for x in comps if x['fact_id']=='P2-T-BLOB.content-length')
  if kind in ['missing','wrong_type']:
   a=cell['r6_branch_ids']
   a[a.index('13-BLOB#B7')]='13-BLOB#99' if kind=='missing' else '13-TEXT#B7'
  if kind=='wrong_claim':cell['claim_id']='clm.T-type-blob.context-generated-columns'
  if kind=='conditions':cell['deep_conditions']['type']='TEXT'
  if kind=='duplicate':comps.append(cell)
  p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rr))
  out[kind]={}
  for t in ['tools/p2_b01_checks.py']+([str(D/'check_links.py'),'tools/p2_reverse_validation.py','tools/r6_audit.py'] if kind in ['missing','wrong_type'] else []):
   proc=subprocess.run([sys.executable,'-B',t],cwd=s,capture_output=True,text=True,timeout=140)
   out[kind][Path(t).name]=[proc.returncode,(proc.stdout+proc.stderr)[-460:]]
   print(kind,t,proc.returncode,flush=True)
   (D/'branch-probes.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
   assert proc.returncode==1
