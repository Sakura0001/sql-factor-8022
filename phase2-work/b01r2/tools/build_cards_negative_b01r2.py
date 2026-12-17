"""Verify the B01R2 card builder rejects bad logs and reproduces all 27 cards from the real log."""
import json, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
BUILDER=ROOT/'phase2-work/b01r2/tools/build_result_cards_b01r2.py'
LOG=ROOT/'phase2-work/b01r2/logs/command-results.json'
CARDS=['T-INT','T-DECIMAL','T-DATE','T-DATETIME','T-TIMESTAMP','T-CHAR','T-BLOB','T-TEXT','T-JSON',
       'E-B02','E-B04','E-B05','E-B06','E-B10','E-B11','E-B12','E-B13','E-B14','E-V02','E-V03','E-V04','E-V05','E-V06','E-V10','E-V12','E-V15','X06']
orig=json.loads(LOG.read_text())
out={}
for mode in ['ok','missing','failed','old-zip','old-digest']:
    d=json.loads(json.dumps(orig))
    if mode=='missing': d['commands'].pop()
    if mode=='failed': d['commands'][2]['exit_code']=1
    if mode=='old-zip': d['release_sha256']='1'*64
    if mode=='old-digest': d['clean_digest']='2'*64
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'log.json'; p.write_text(json.dumps(d,ensure_ascii=False)); dest=Path(td)/'out'
        r=subprocess.run([sys.executable,'-B',str(BUILDER),'--log',str(p),'--out-root',str(dest)],cwd=ROOT,capture_output=True,text=True,timeout=180)
        files=list(dest.glob('*/result.json'))
        if mode=='ok':
            same=len(files)==27 and all(json.loads(f.read_text())==json.loads((ROOT/'phase2-work/b01r2'/f.parent.name/'result.json').read_text()) for f in files)
            out[mode]={'exit':r.returncode,'cards':len(files),'same_as_actual':same}
            assert r.returncode==0 and same, (r.returncode,r.stdout,r.stderr)
        else:
            out[mode]={'exit':r.returncode,'cards_written':len(files),'last':((r.stderr or r.stdout).strip().splitlines()[-1:] if (r.stderr or r.stdout).strip() else [])}
            assert r.returncode!=0 and not files, (mode,r.returncode,len(files),r.stdout,r.stderr)
(ROOT/'phase2-work/b01r2/logs/build-cards-negative.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(out,ensure_ascii=False)); print('PASS: ok reproduces 27 cards; missing/failed/old-zip/old-digest rejected with 0 cards')
