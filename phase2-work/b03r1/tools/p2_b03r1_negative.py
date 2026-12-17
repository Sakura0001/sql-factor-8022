"""B03R1 negatives: connection, warnings add/delete incl zero, seed, wrong step, missing side, one-side result."""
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
 ('b03r1-conn','P2-X13','P2-X13.ordinary-ddl','P2-C00.binary'),
 ('b03r1-warning-delete-1287','P2-X11','P2-X11.pk-odku','P2-C00.binary'),
 ('b03r1-warning-add-zero','P2-X16','P2-X16.round-path','P2-C00.binary'),
 ('b03r1-warning-delete-1751','P2-X13','P2-X13.temp-ddl','P2-C00.binary'),
 ('b03r1-seed-changed','P2-X11','P2-X11.unique-odku','P2-C00.binary'),
 ('b03r1-wrong-step','P2-X05','P2-X05.update-index','P2-C00.binary'),
 ('b03r1-missing-side','P2-X10','P2-X10.projection','P2-C00.binary'),
 ('b03r1-one-side-result','P2-X03','P2-X03.substring-insert','P2-C00.binary'),
]
def main():
    with tempfile.TemporaryDirectory(prefix='p2-b03r1-neg-') as td:
        b=Path(td)/'sprint8022'; shutil.copytree(B,b,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        recp=b/'phase2/records.jsonl'; rec_orig=recp.read_bytes()
        runfiles={g:{s:b/f'phase2/evidence/runs/p2-b03r1-group{g}-{s}.json' for s in 'ab'} for g in [1,2,3]}
        orig={p:p.read_bytes() for g in runfiles for p in runfiles[g].values()}
        def restore():
            recp.write_bytes(rec_orig)
            for p,d in orig.items(): p.write_bytes(d)
        def mutate(g,label,fn,only=None):
            for s in ('ab'):
                if only and s not in only: continue
                p=runfiles[g][s]; d=json.loads(orig[p]); st=next(x for x in d['steps'] if x['label']==label); fn(st); p.write_text(json.dumps(d))
        out={}
        for mode,rid,affected,indep in MODES:
            restore()
            if mode=='b03r1-conn':
                def fn(st): assert st['conn']=='c2'; st['conn']='c1'
                mutate(3,'x13.ord_c2',fn)
            elif mode=='b03r1-warning-delete-1287':
                def fn(st): assert [w[:2] for w in st['warnings']]==[['Warning',1287],['Warning',1287]] and st['warning_count']==2; st['warnings']=st['warnings'][:1]; st['warning_count']=1
                mutate(3,'x11.pk_odku',fn)
            elif mode=='b03r1-warning-add-zero':
                def fn(st): assert st['warnings']==[] and st['warning_count']==0; st['warnings']=[['Warning',1265,'test']]; st['warning_count']=1
                mutate(3,'x16.num_upd',fn)
            elif mode=='b03r1-warning-delete-1751':
                def fn(st): assert [w[:2] for w in st['warnings']]==[['Warning',1751]] and st['warning_count']==1; st['warnings']=[]; st['warning_count']=0
                mutate(3,'x13.tmp_rollback',fn)
            elif mode=='b03r1-seed-changed':
                def fn(st): assert "'old1'" in st['sql']; st['sql']=st['sql'].replace("'old1'","'oldX'")
                mutate(3,'x11.uq.seed',fn)
            elif mode=='b03r1-wrong-step':
                def fn(st): st['seq_bad']=True
                # change seq in record instead (reliable)
                rs=[json.loads(x) for x in rec_orig.decode().splitlines() if x.strip()]
                r=next(x for x in rs if x['id']==rid); f=next(x for x in r['facts'] if x['fact_id']==affected); ev=f['evidence'][0]
                idx=ev['step_labels'].index('x05i.update'); old=ev['seqs'][idx]; ev['seqs'][idx]=old+1; assert ev['seqs'][idx]!=old
                recp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
            elif mode=='b03r1-missing-side':
                rs=[json.loads(x) for x in rec_orig.decode().splitlines() if x.strip()]
                r=next(x for x in rs if x['id']==rid); f=next(x for x in r['facts'] if x['fact_id']==affected); f['evidence']=[e for e in f['evidence'] if e.get('role')!='run-b']
                recp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
            elif mode=='b03r1-one-side-result':
                def fn(st): assert st['rows'][0][2]=='abcdef'; st['rows'][0][2]='abc'
                mutate(1,'x03.read_insert',fn,only='a')
            res={}; d=cli(b,'--phase2',affected,'--proof'); items=d['items']; m=fm(items[0]) if items else {}
            res['affected']={'count':d['count'],'fact_citable':(m.get(affected) or {}).get('citable'),'validation_errors':((m.get(affected) or {}).get('validation_errors') or [])[:4]}
            db=cli(b,'--phase2',affected,'--citation','behavior','--proof'); res['behavior']={'count':db['count'],'contains':any(f['fact_id']==affected for it in db['items'] for f in it['phase2'].get('facts',[]))}
            di=cli(b,'--phase2',indep,'--proof'); mi=fm(di['items'][0]) if di['items'] else {}; res['independent']={'fact_id':indep,'count':di['count'],'fact_citable':(mi.get(indep) or {}).get('citable')}
            vc,_,_=run(b,'tools/p2_reverse_validation.py'); ac,_,_=run(b,'tools/r6_audit.py'); bc,_,_=run(b,'tools/p2_b03r1_checks.py')
            res['validation_exit']=vc; res['audit_exit']=ac; res['checks_exit']=bc
            ok=(res['affected']['fact_citable'] is False and res['behavior']['count']==0 and not res['behavior']['contains'] and res['independent']['fact_citable'] is True and vc!=0 and ac!=0 and bc!=0)
            res['rejected']=bool(ok); out[mode]=res
            print(mode,{'rejected':ok,'affected':res['affected']['fact_citable'],'behavior_count':res['behavior']['count'],'indep':res['independent']['fact_citable'],'val':vc,'audit':ac,'checks':bc,'g2':None},flush=True)
        (B/'output/p2/b03r1-negative.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
        bad=[m for m,r in out.items() if not r['rejected']]
        if bad: raise SystemExit('FAIL: B03R1 injections not rejected: '+', '.join(bad))
        print('PASS: %d/%d B03R1 injections rejected'%(len(out),len(out)))
if __name__=='__main__': main()
