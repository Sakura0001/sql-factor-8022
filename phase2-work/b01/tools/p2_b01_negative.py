"""B01 negative tests: wrong binding, missing fact, missing E finding, conflict upgrade, X06/Q09 wrong steps."""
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
def main():
    with tempfile.TemporaryDirectory(prefix='p2-b01-neg-') as td:
        b=Path(td)/'sprint8022'
        shutil.copytree(B,b,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        recp=b/'phase2/records.jsonl'; orig=recp.read_bytes()
        rows0=[json.loads(x) for x in orig.decode().splitlines() if x.strip()]
        modes=['b01-wrong-binding','b01-missing-fact','b01-missing-e-finding','b01-conflict-upgrade','b01-x06-wrong-step','b01-q09-wrong-step']
        out={}
        for mode in modes:
            rows=json.loads(json.dumps(rows0))
            affected_fact=None
            def get(rid): return next(r for r in rows if r['id']==rid)
            if mode=='b01-wrong-binding':
                r=get('P2-T-INT'); f=next(x for x in r['facts'] if x['fact_id']=='P2-T-INT.out-of-range-strict')
                e=f['evidence'][0]; e['step_ids'][0]=e['step_ids'][-1]
                affected='P2-T-INT'; affected_fact='P2-T-INT.out-of-range-strict'
            elif mode=='b01-missing-fact':
                r=get('P2-T-INT'); r['facts']=r['facts'][:-1]
                affected='P2-T-INT'; affected_fact=None
            elif mode=='b01-missing-e-finding':
                r=get('P2-E-B02'); r['findings']=r['findings'][:-1]
                affected='P2-E-B02'; affected_fact='P2-E-B02.observation'
            elif mode=='b01-conflict-upgrade':
                r=get('P2-DEEP-O-TRIGGER-NEW-G'); r['citation']='behavior'; r['status']='verified'
                for f in r['facts']: f['citation']='behavior'
                affected='P2-DEEP-O-TRIGGER-NEW-G'; affected_fact='P2-DEEP-O-TRIGGER-NEW-G'
            elif mode=='b01-x06-wrong-step':
                r=get('P2-X06'); f=next(x for x in r['facts'] if x['fact_id']=='P2-X06.insert-strict')
                e=f['evidence'][0]; e['seqs'][0]=e['seqs'][-1]
                affected='P2-X06'; affected_fact='P2-X06.insert-strict'
            elif mode=='b01-q09-wrong-step':
                r=get('P2-Q09'); f=next(x for x in r['facts'] if x['fact_id']=='P2-Q09.utf8mb4-emoji')
                e=f['evidence'][0]; e['seqs']=[e['seqs'][0],e['seqs'][-1]+1]
                affected='P2-Q09'; affected_fact='P2-Q09.utf8mb4-emoji'
            recp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows))
            res={}
            for label,extra in [('default',[]),('behavior',['--citation','behavior'])]:
                d=cli(b,'--phase2',affected,'--proof',*extra)
                item=d['items'][0]['phase2'] if d['items'] else None
                facts=[f for f in (item or {}).get('facts') or []]
                res[label]={'count':d['count'],'record_citable':item.get('citable') if item else None,
                            'fact_citables':[f.get('citable') for f in facts],
                            'affected_fact_citable':(next((f.get('citable') for f in facts if f.get('fact_id')==affected_fact),None) if affected_fact else None),
                            'errors':(item.get('validation',{}).get('errors') if item else None)}
            vc,vo,ve=run(b,'tools/p2_reverse_validation.py'); ac,ao,ae=run(b,'tools/r6_audit.py')
            res['validation_exit']=vc; res['audit_exit']=ac
            ok = res['behavior']['count']==0 and res['validation_exit']!=0 and res['audit_exit']!=0
            if res['default']['count']:
                ok = ok and res['default']['record_citable'] is False
                if affected_fact:
                    ok = ok and res['default']['affected_fact_citable'] is False
            if mode=='b01-missing-e-finding':
                bc,bo,be=run(b,'tools/p2_b01_checks.py'); res['b01_checks_exit']=bc
                ok = ok and bc!=0
            if mode=='b01-missing-fact':
                # record fact set/order must be reported
                ok = ok and any('record fact set/order' in (x or '') for x in (res['default']['errors'] or []))
            res['rejected']=bool(ok); out[mode]=res
            print(mode,res,flush=True)
        (B/'output/p2/b01-negative.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
        bad=[m for m,r in out.items() if not r['rejected']]
        if bad: raise SystemExit('FAIL: B01 injections not rejected: '+', '.join(bad))
        print('PASS: 6/6 B01 injections rejected')
if __name__=='__main__': main()
