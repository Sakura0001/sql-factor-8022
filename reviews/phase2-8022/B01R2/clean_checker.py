"""Run in temporary unpacked sprint8022. Exercise the B01R2 checker invocation and a known-good control."""
import json,tempfile,sys,subprocess,shutil
from pathlib import Path
D=Path(__file__).resolve().parent
W=D.parents[2]/'phase2-work'
B=Path.cwd().resolve()
assert B.is_relative_to(Path('/tmp').resolve())
def run(p):
 a=subprocess.run([sys.executable,'-B',str(p)],cwd=s,capture_output=True,timeout=45,text=True)
 z=json.loads(a.stdout) if a.stdout else {}
 return dict(exists=p.is_file(),exit=a.returncode,stderr=a.stderr.strip(),errors=z.get('errors'),accepted_by_lc_ne_0=a.returncode!=0)
log=json.loads((W/'b01r2/logs/clean-artifacts/output__p2__b01-negative.json').read_text())
bundle=json.loads((B/'output/p2/b01-negative.json').read_text())
results={}
with tempfile.TemporaryDirectory() as td:
 s=Path(td)/'sprint8022'
 shutil.copytree(B,s)
 p=s/'phase2/records.jsonl'
 raw=p.read_text()
 for mode,bad in [('clean',None),('b01r2-nonexistent-comparison-branch','13-BLOB#7'),('b01r2-cross-type-comparison-branch','13-TEXT#B7')]:
  rows=list(map(json.loads,raw.splitlines()))
  if bad:
   comp=next(x for x in rows if x['id']=='P2-T-BLOB')['r6_comparison']['fact_comparison']
   cell=next(x for x in comp if x['fact_id']=='P2-T-BLOB.content-length')
   cell['r6_branch_ids']=['13-BLOB#B1','13-BLOB#B4',bad]
   p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows))
  broken=run(B.parents[2]/'reviews/phase2-8022/B01R1/check_links.py')
  control=run(D.parent/'B01R1/check_links.py')
  results[mode]=dict(package_command=broken,independent=control,clean_log=log.get(mode,{}).get('check_links_exit'),zip_log=bundle.get(mode,{}).get('check_links_exit'))
  assert broken['exit']==2 and not broken['exists']
  assert control['exit']==int(bool(bad))
  if bad:
   assert bad in str(control['errors']) and log[mode]['rejected'] and log[mode]['check_links_exit']==2
(D/'clean-checker.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
print('Reproduced external checker path error for clean and both fault cases. Independent exits 0/1/1.')
