"""B02R2 same-card boundary: invalidate COUNT.total via spec+both runs; COUNT.group default stays true, behavior filter empty."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
PKG=Path.cwd()
def cli(cwd,*args):
    p=subprocess.run([sys.executable,'-B','lookup.py',*args],cwd=cwd,capture_output=True,text=True,timeout=120)
    if p.returncode!=0: raise SystemExit('lookup failed: '+p.stderr[-200:])
    return json.loads(p.stdout)
def main():
    with tempfile.TemporaryDirectory(prefix='p2-b02r2-boundary-') as td:
        b=Path(td)/'sprint8022'; shutil.copytree(PKG,b,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        spec=b/'phase2/evidence/specs/p2-b02-functions.json'; d=json.loads(spec.read_text())
        st=next(s for s in d['steps'] if s['label']=='count.total'); st['expect_rows']=[[99,3,2]]; spec.write_text(json.dumps(d))
        for side in 'ab':
            p=b/f'phase2/evidence/runs/p2-b02-functions-{side}.json'; r=json.loads(p.read_text()); s=next(x for x in r['steps'] if x['label']=='count.total'); s['rows']=[[99,3,2]]; p.write_text(json.dumps(r))
        def q(filtered=False):
            d=cli(b,'--phase2','P2-F-COUNT.group','--proof',*(['--citation','behavior'] if filtered else []))
            f=next((f for it in d['items'] for f in it['phase2']['facts'] if f['fact_id']=='P2-F-COUNT.group'),None)
            return {'count':d['count'],'fact_citable':(f or {}).get('citable'),'record_citable':(d['items'][0]['phase2'].get('citable') if d['items'] else None)}
        normal=q(False); behavior=q(True)
        out={'case':'expected-both','target_invalid':'P2-F-COUNT.total','same_card_fact':'P2-F-COUNT.group','default':normal,'behavior':behavior,'boundary_ok':(normal['count']==1 and normal['fact_citable'] is True and behavior['count']==0)}
        (PKG/'output/p2/b02r2-boundary.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(out,ensure_ascii=False))
    if not out['boundary_ok']: raise SystemExit(1)
if __name__=='__main__': main()
