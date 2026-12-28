"""Offline G2 semantic mutation confined to a new copy."""
from pathlib import Path
import json,tempfile,shutil,subprocess,sys
R=Path(__file__).resolve().parent
gate=R.parents[2]/'phase2-work/b03/tools/g2_checks.py'
with tempfile.TemporaryDirectory() as td:
 b=Path(td)/'sprint8022';shutil.copytree('.',b)
 file=b/'phase2/evidence/runs/p2-b03-group1-a.json'
 d=json.loads(file.read_bytes())
 assert d['steps'][6]['rows'][0][2]=='abcdef'
 d['steps'][6]['rows'][0][2]='abc'
 file.write_text(json.dumps(d))
 out={'change':'group1 A #7 o=abcdef -> abc'}
 for k,args in [('plain',['lookup.py','--phase2','P2-X03.definition-insert','--proof']),('behavior',['lookup.py','--phase2','P2-X03.definition-insert','--proof','--citation','behavior']),('gate',[str(gate)])]:
  p=subprocess.run([sys.executable,'-B']+args,cwd=b,capture_output=True,text=True,timeout=150)
  if k=='gate':out[k]=[p.returncode,p.stdout[-500:],p.stderr[-500:]]
  else:
   d=json.loads(p.stdout)
   out[k]=[p.returncode,d['count'],[(f['fact_id'],f['citable']) for i in d['items'] for f in i['phase2']['facts']]]
 print(out)
 (R/'gate-probe.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
