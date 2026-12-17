"""B02 negative tests: wrong binding, missing side, wrong version, wrong collation."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
B=Path(__file__).resolve().parents[1]
def run(cwd,*args,timeout=300):
    p=subprocess.run([sys.executable,'-B',*args],cwd=cwd,capture_output=True,text=True,timeout=timeout)
    return p.returncode,p.stdout,p.stderr
def cli(cwd,*args):
    c,o,e=run(cwd,'lookup.py',*args)
    if c!=0: raise SystemExit('lookup failed '+' '.join(args)+': '+e[-200:])
    return json.loads(o)
def fm(item):
    return {f['fact_id']:f for f in (item or {}).get('phase2',{}).get('facts',[])}
def main():
    with tempfile.TemporaryDirectory(prefix='p2-b02-neg-') as td:
        b=Path(td)/'sprint8022'; shutil.copytree(B,b,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        recp=b/'phase2/records.jsonl'; rec_orig=recp.read_bytes()
        fa=b/'phase2/evidence/runs/p2-b02-functions-a.json'; fa_orig=fa.read_bytes()
        ca=b/'phase2/evidence/runs/p2-b02-c00-a.json'; ca_orig=ca.read_bytes()
        def restore(): recp.write_bytes(rec_orig); fa.write_bytes(fa_orig); ca.write_bytes(ca_orig)
        modes=[
         ('b02-wrong-binding','P2-F-HEX','P2-F-HEX.literal-types','P2-F-HEX.table-columns'),
         ('b02-missing-evidence','P2-F-CAST','P2-F-CAST.numeric-warning','P2-F-CAST.char-binary'),
         ('b02-wrong-version','P2-F-ROUND','P2-F-ROUND.exact-approx','P2-C00.general-ci'),
         ('b02-wrong-collation','P2-C00','P2-C00.general-ci','P2-F-HEX.table-columns'),
        ]
        out={}
        for mode,rid,affected,indep in modes:
            restore()
            injection={}
            if mode=='b02-wrong-binding':
                rs=[json.loads(x) for x in rec_orig.decode().splitlines() if x.strip()]
                r=next(x for x in rs if x['id']==rid); f=next(x for x in r['facts'] if x['fact_id']==affected)
                ev=f['evidence'][0]; labels=ev['step_labels']; seqs=ev['seqs']
                idx=labels.index('hex.basic')
                old_seq=seqs[idx]; new_seq=old_seq+1
                assert new_seq!=old_seq, 'wrong-binding injection is a no-op'
                seqs[idx]=new_seq
                injection={'label':'hex.basic','old_seq':old_seq,'new_seq':new_seq,'changed':old_seq!=new_seq}
                recp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
            elif mode=='b02-missing-evidence':
                rs=[json.loads(x) for x in rec_orig.decode().splitlines() if x.strip()]
                r=next(x for x in rs if x['id']==rid); f=next(x for x in r['facts'] if x['fact_id']==affected)
                f['evidence']=[e for e in f['evidence'] if e.get('role')!='run-b']
                recp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
            elif mode=='b02-wrong-version':
                d=json.loads(fa_orig); d['server']['version']='8.0.45'; fa.write_text(json.dumps(d))
            elif mode=='b02-wrong-collation':
                d=json.loads(ca_orig)
                st=next(s for s in d['steps'] if s['label']=='gen.collation'); st['rows']=[['utf8mb4_bin']]
                ca.write_text(json.dumps(d))
            res={}
            # affected fact
            d=cli(b,'--phase2',affected,'--proof'); items=d['items']; fmv=fm(items[0]) if items else {}
            res['affected']={'count':d['count'],'fact_citable':(fmv.get(affected) or {}).get('citable') if items else None,'validation_errors':(fmv.get(affected) or {}).get('validation_errors')}
            db=cli(b,'--phase2',affected,'--citation','behavior','--proof'); res['behavior']={'count':db['count'],'contains':any(f['fact_id']==affected for it in db['items'] for f in it['phase2'].get('facts',[]))}
            di=cli(b,'--phase2',indep,'--proof'); mi=fm(di['items'][0]) if di['items'] else {}; res['independent']={'fact_id':indep,'count':di['count'],'fact_citable':(mi.get(indep) or {}).get('citable')}
            vc,_,_=run(b,'tools/p2_reverse_validation.py'); ac,_,_=run(b,'tools/r6_audit.py'); bc,_,_=run(b,'tools/p2_b02r2_checks.py')
            res['validation_exit']=vc; res['audit_exit']=ac; res['checks_exit']=bc
            if injection: res['injection']=injection
            ok=(res['affected']['fact_citable'] is False and res['behavior']['count']==0 and not res['behavior']['contains']
                and res['independent']['fact_citable'] is True and vc!=0 and ac!=0 and bc!=0)
            res['rejected']=bool(ok); out[mode]=res
            print(mode,{'rejected':ok,'affected':res['affected']['fact_citable'],'behavior_count':res['behavior']['count'],'indep':res['independent']['fact_citable'],'val':vc,'audit':ac,'checks':bc},flush=True)
        (B/'output/p2/b02-negative.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
        bad=[m for m,r in out.items() if not r['rejected']]
        if bad: raise SystemExit('FAIL: B02 injections not rejected: '+', '.join(bad))
        print('PASS: %d/%d B02 injections rejected'%(len(out),len(out)))
if __name__=='__main__': main()
