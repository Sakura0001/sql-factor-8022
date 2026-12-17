"""B02R1 negative tests: shared seed/session/warning/expected/collation mutations, both sides and one side."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
B=Path(__file__).resolve().parents[1]
def run(cwd,*args,timeout=300):
    p=subprocess.run([sys.executable,'-B',*args],cwd=cwd,capture_output=True,text=True,timeout=timeout)
    return p.returncode,p.stdout,p.stderr
def cli(cwd,*args):
    c,o,e=run(cwd,'lookup.py',*args)
    if c!=0: raise SystemExit('lookup failed '+' '.join(args)+': '+e[-300:])
    return json.loads(o)
def fm(item): return {f['fact_id']:f for f in (item or {}).get('phase2',{}).get('facts',[])}
MODES=[
 ('b02r1-seed-both','P2-F-RANK.ties-gaps','P2-C00.binary','seed','both'),
 ('b02r1-seed-one','P2-F-RANK.ties-gaps','P2-C00.binary','seed','one'),
 ('b02r1-warning-both','P2-F-CAST.numeric-warning','P2-C00.binary','warning','both'),
 ('b02r1-warning-one','P2-F-CAST.numeric-warning','P2-C00.binary','warning','one'),
 ('b02r1-session-both','P2-F-HEX.table-columns','P2-C00.binary','session','both'),
 ('b02r1-session-one','P2-F-HEX.table-columns','P2-C00.binary','session','one'),
 ('b02r1-expected-both','P2-F-COUNT.total','P2-C00.binary','expected','both'),
 ('b02r1-expected-one','P2-F-COUNT.total','P2-C00.binary','expected','one'),
 ('b02r1-seed-removed','P2-F-COUNT.total','P2-C00.binary','seedremoved','both'),
 ('b02r1-collation-both','P2-C00.general-ci','P2-F-HEX.table-columns','collation','both'),
 ('b02r1-collation-one','P2-C00.general-ci','P2-F-HEX.table-columns','collation','one'),
]
def main():
    with tempfile.TemporaryDirectory(prefix='p2-b02r1-neg-') as td:
        b=Path(td)/'sprint8022'; shutil.copytree(B,b,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        fa=b/'phase2/evidence/runs/p2-b02-functions-a.json'; fb=b/'phase2/evidence/runs/p2-b02-functions-b.json'
        ca=b/'phase2/evidence/runs/p2-b02-c00-a.json'; cb=b/'phase2/evidence/runs/p2-b02-c00-b.json'
        spec=b/'phase2/evidence/specs/p2-b02-functions.json'
        orig={p:p.read_bytes() for p in (fa,fb,ca,cb,spec)}
        def restore():
            for p,d in orig.items(): p.write_bytes(d)
        out={}
        for mode,affected,indep,kind,side in MODES:
            restore()
            if kind=='seed':
                for p in ([fa,fb] if side=='both' else [fa]):
                    d=json.loads(orig[p]); st=next(s for s in d['steps'] if s['label']=='window.seed'); st['sql']=st['sql'].replace(',10)',',99)'); p.write_text(json.dumps(d))
            elif kind=='warning':
                for p in ([fa,fb] if side=='both' else [fa]):
                    d=json.loads(orig[p]); st=next(s for s in d['steps'] if s['label']=='cast.warn'); st['warnings']=[]; st['warning_count']=0; p.write_text(json.dumps(d))
            elif kind=='session':
                for p in ([fa,fb] if side=='both' else [fa]):
                    d=json.loads(orig[p]); st=next(s for s in d['steps'] if s['label']=='setup.sqlmode'); st['sql']="SET SESSION sql_mode=''"; p.write_text(json.dumps(d))
            elif kind=='expected':
                sd=json.loads(orig[spec]); sst=next(s for s in sd['steps'] if s['label']=='count.total'); sst['expect_rows']=[[99,3,2]]; spec.write_text(json.dumps(sd))
                for p in ([fa,fb] if side=='both' else [fa]):
                    d=json.loads(orig[p]); st=next(s for s in d['steps'] if s['label']=='count.total'); st['rows']=[[99,3,2]]; p.write_text(json.dumps(d))
            elif kind=='seedremoved':
                for p in (fa,fb):
                    d=json.loads(orig[p]); st=next(s for s in d['steps'] if s['label']=='count.seed'); st['sql']=st['sql'].replace(",(5,NULL)",""); p.write_text(json.dumps(d))
            elif kind=='collation':
                for p in ([ca,cb] if side=='both' else [ca]):
                    d=json.loads(orig[p])
                    st=next(s for s in d['steps'] if s['label']=='gen.ddl'); st['sql']=st['sql'].replace('COLLATE utf8mb4_general_ci','COLLATE utf8mb4_bin')
                    st=next(s for s in d['steps'] if s['label']=='gen.collation'); st['rows']=[['utf8mb4_bin']]
                    p.write_text(json.dumps(d))
            res={}
            d=cli(b,'--phase2',affected,'--proof'); items=d['items']; m=fm(items[0]) if items else {}
            res['affected']={'count':d['count'],'fact_citable':(m.get(affected) or {}).get('citable'),'validation_errors':((m.get(affected) or {}).get('validation_errors') or [])[:4]}
            db=cli(b,'--phase2',affected,'--citation','behavior','--proof'); res['behavior']={'count':db['count'],'contains':any(f['fact_id']==affected for it in db['items'] for f in it['phase2'].get('facts',[]))}
            di=cli(b,'--phase2',indep,'--proof'); mi=fm(di['items'][0]) if di['items'] else {}; res['independent']={'fact_id':indep,'count':di['count'],'fact_citable':(mi.get(indep) or {}).get('citable')}
            vc,_,_=run(b,'tools/p2_reverse_validation.py'); ac,_,_=run(b,'tools/r6_audit.py'); bc,_,_=run(b,'tools/p2_b02r2_checks.py')
            res['validation_exit']=vc; res['audit_exit']=ac; res['checks_exit']=bc
            ok=(res['affected']['fact_citable'] is False and res['behavior']['count']==0 and not res['behavior']['contains'] and res['independent']['fact_citable'] is True and vc!=0 and ac!=0 and bc!=0)
            res['rejected']=bool(ok); out[mode]=res
            print(mode,{'rejected':ok,'affected':res['affected']['fact_citable'],'behavior_count':res['behavior']['count'],'indep':res['independent']['fact_citable'],'val':vc,'audit':ac,'checks':bc},flush=True)
        (B/'output/p2/b02r1-negative.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
        bad=[m for m,r in out.items() if not r['rejected']]
        if bad: raise SystemExit('FAIL: B02R1 injections not rejected: '+', '.join(bad))
        print('PASS: %d/%d B02R1 injections rejected'%(len(out),len(out)))
if __name__=='__main__': main()
