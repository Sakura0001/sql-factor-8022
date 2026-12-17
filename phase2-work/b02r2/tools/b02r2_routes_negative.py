"""B02R2 route negative: remove fact-ID aliases in temporary package copies; check_routes must fail for those IDs."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CHECK=ROOT/'reviews/phase2-8022/B02R1/check_routes.py'
PKG=Path.cwd()
NEW=['P2-F-HEX.internal-zero','P2-F-CONCAT.plain-text-probe','P2-F-COALESCE.raw-values','P2-F-IFNULL.direct','P2-F-ROUND.raw-values','P2-F-DATE_ADD.materialized-types']
def main():
    modes=[('missing-one',[NEW[0]]),('missing-six',NEW)]
    out={}
    for mode,fids in modes:
        with tempfile.TemporaryDirectory(prefix='p2-b02r2-route-') as td:
            pkg=Path(td)/'sprint8022'; shutil.copytree(PKG,pkg,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
            p=pkg/'phase2/records.jsonl'; rs=[json.loads(x) for x in p.read_text().splitlines() if x.strip()]
            for r in rs:
                r['aliases']=[a for a in (r.get('aliases') or []) if a not in fids]
            p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
            q=subprocess.run([sys.executable,'-B',str(CHECK)],cwd=pkg,capture_output=True,text=True,timeout=300)
            try: data=json.loads(q.stdout)
            except Exception: data={'errors':None,'raw':q.stdout[-200:]}
            errs=data.get('errors') or []
            hit_ids=sorted({e[1] for e in errs if isinstance(e,list) and len(e)>1})
            ok=(q.returncode!=0 and all(fid in hit_ids for fid in fids))
            out[mode]={'command':'python3 -B '+str(CHECK),'cwd_kind':'temporary package copy','removed':fids,'exit':q.returncode,'facts':data.get('facts'),'queries':data.get('queries'),'error_count':len(errs),'hit_ids':hit_ids,'stderr':q.stderr.strip()[-200:],'rejected':ok}
    (PKG/'output/p2/b02r2-routes-negative.json').write_text(json.dumps({'cases':out,'all_rejected':all(v['rejected'] for v in out.values())},ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'cases':{k:{'exit':v['exit'],'hit_ids':v['hit_ids'],'rejected':v['rejected']} for k,v in out.items()}},ensure_ascii=False))
    if not all(v['rejected'] for v in out.values()): raise SystemExit(1)
if __name__=='__main__': main()
