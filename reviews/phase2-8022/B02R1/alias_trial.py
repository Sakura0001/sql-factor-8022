"""Hypothesis test only: apply a data-only correction in a disposable copy."""
import json,sys,subprocess,shutil,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as t:
    clone=Path(t)/'sprint8022'
    shutil.copytree('.',clone)
    p=clone/'phase2/records.jsonl'
    rs=list(map(json.loads,p.read_text().splitlines()))
    changed=[]
    for rec in rs:
        for f in rec['facts']:
            if f['fact_id'] not in rec['aliases']:
                changed.append(f['fact_id'])
                rec['aliases'].append(f['fact_id'])
    p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rs))
    out=json.loads(subprocess.check_output([sys.executable,'-B',str(R/'check_routes.py')],cwd=clone,timeout=270))
    (R/'trial.json').write_text(json.dumps(dict(added=changed,trial=out),ensure_ascii=False,indent=2))
    print(changed,out)
