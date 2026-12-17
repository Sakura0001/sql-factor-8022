"""B03 negative tests: X03 wrong binding, X05 missing side, X09 wrong version, X11 wrong step, X11 seed changed."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
B=Path(__file__).resolve().parents[1]
def run(cwd,*args,timeout=300):
    p=subprocess.run([sys.executable,'-B',*args],cwd=cwd,capture_output=True,text=True,timeout=timeout); return p.returncode,p.stdout,p.stderr
def cli(cwd,*args):
    c,o,e=run(cwd,'lookup.py',*args)
    if c!=0: raise SystemExit('lookup failed '+' '.join(args)+': '+e[-200:])
    return json.loads(o)
def fm(item): return {f['fact_id']:f for f in (item or {}).get('phase2',{}).get('facts',[])}
MODES=[
 ('b03-wrong-binding','P2-X03','P2-X03.definition-insert','P2-C00.binary'),
 ('b03-missing-side','P2-X05','P2-X05.baseline-query','P2-C00.binary'),
 ('b03-wrong-version','P2-X09','P2-X09.baseline','P2-C00.binary'),
 ('b03-wrong-step','P2-X11','P2-X11.dual-odku','P2-C00.binary'),
 ('b03-seed-changed','P2-X11','P2-X11.pk-odku','P2-C00.binary'),
]
def main():
    with tempfile.TemporaryDirectory(prefix='p2-b03-neg-') as td:
        b=Path(td)/'sprint8022'; shutil.copytree(B,b,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        recp=b/'phase2/records.jsonl'; rec_orig=recp.read_bytes()
        g1a=b/'phase2/evidence/runs/p2-b03-group1-a.json'; g2a=b/'phase2/evidence/runs/p2-b03-group2-a.json'; g3a=b/'phase2/evidence/runs/p2-b03-group3-a.json'; g3b=b/'phase2/evidence/runs/p2-b03-group3-b.json'
        orig={p:p.read_bytes() for p in (g1a,g2a,g3a,g3b)}
        def restore():
            recp.write_bytes(rec_orig)
            for p,d in orig.items(): p.write_bytes(d)
        out={}
        for mode,rid,affected,indep in MODES:
            restore()
            if mode=='b03-wrong-binding':
                rs=[json.loads(x) for x in rec_orig.decode().splitlines() if x.strip()]
                r=next(x for x in rs if x['id']==rid); f=next(x for x in r['facts'] if x['fact_id']==affected); ev=f['evidence'][0]
                idx=ev['step_labels'].index('x03.seed'); old=ev['seqs'][idx]; new=old+1; assert new!=old; ev['seqs'][idx]=new
                recp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
            elif mode=='b03-missing-side':
                rs=[json.loads(x) for x in rec_orig.decode().splitlines() if x.strip()]
                r=next(x for x in rs if x['id']==rid); f=next(x for x in r['facts'] if x['fact_id']==affected); f['evidence']=[e for e in f['evidence'] if e.get('role')!='run-b']
                recp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
            elif mode=='b03-wrong-version':
                d=json.loads(orig[g2a]); d['server']['version']='8.0.45'; g2a.write_text(json.dumps(d))
            elif mode=='b03-wrong-step':
                rs=[json.loads(x) for x in rec_orig.decode().splitlines() if x.strip()]
                r=next(x for x in rs if x['id']==rid); f=next(x for x in r['facts'] if x['fact_id']==affected); ev=f['evidence'][0]
                idx=ev['step_labels'].index('x11.dual_odku'); old=ev['seqs'][idx]; new=old+1; assert new!=old; ev['seqs'][idx]=new
                recp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
            elif mode=='b03-seed-changed':
                for p in (g3a,g3b):
                    d=json.loads(orig[p]); st=next(s for s in d['steps'] if s['label']=='x11.seed'); st['sql']=st['sql'].replace("'old1'","'oldX'"); p.write_text(json.dumps(d))
            res={}; d=cli(b,'--phase2',affected,'--proof'); items=d['items']; m=fm(items[0]) if items else {}
            res['affected']={'count':d['count'],'fact_citable':(m.get(affected) or {}).get('citable'),'validation_errors':((m.get(affected) or {}).get('validation_errors') or [])[:4]}
            db=cli(b,'--phase2',affected,'--citation','behavior','--proof'); res['behavior']={'count':db['count'],'contains':any(f['fact_id']==affected for it in db['items'] for f in it['phase2'].get('facts',[]))}
            di=cli(b,'--phase2',indep,'--proof'); mi=fm(di['items'][0]) if di['items'] else {}; res['independent']={'fact_id':indep,'count':di['count'],'fact_citable':(mi.get(indep) or {}).get('citable')}
            vc,_,_=run(b,'tools/p2_reverse_validation.py'); ac,_,_=run(b,'tools/r6_audit.py'); bc,_,_=run(b,'tools/p2_b03_checks.py')
            res['validation_exit']=vc; res['audit_exit']=ac; res['checks_exit']=bc
            ok=(res['affected']['fact_citable'] is False and res['behavior']['count']==0 and not res['behavior']['contains'] and res['independent']['fact_citable'] is True and vc!=0 and ac!=0 and bc!=0)
            res['rejected']=bool(ok); out[mode]=res
            print(mode,{'rejected':ok,'affected':res['affected']['fact_citable'],'behavior_count':res['behavior']['count'],'indep':res['independent']['fact_citable'],'val':vc,'audit':ac,'checks':bc},flush=True)
        (B/'output/p2/b03-negative.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
        bad=[m for m,r in out.items() if not r['rejected']]
        if bad: raise SystemExit('FAIL: B03 injections not rejected: '+', '.join(bad))
        print('PASS: %d/%d B03 injections rejected'%(len(out),len(out)))
if __name__=='__main__': main()
