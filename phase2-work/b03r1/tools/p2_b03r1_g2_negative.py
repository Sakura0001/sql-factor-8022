"""B03R1 G2 negatives: step7 one-side, wrong association, observed upgrade, wrong return value; G2 itself must fail."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; B=Path.cwd(); GATE=ROOT/'phase2-work/b03r1/tools/g2_checks.py'
def run(cwd,*args,timeout=300):
    p=subprocess.run([sys.executable,'-B',*args],cwd=cwd,capture_output=True,text=True,timeout=timeout); return p.returncode,p.stdout,p.stderr
def main():
    out={}
    with tempfile.TemporaryDirectory(prefix='p2-b03r1-g2neg-') as td:
        b=Path(td)/'sprint8022'; shutil.copytree(B,b,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        recp=b/'phase2/records.jsonl'; rec0=recp.read_bytes(); r1a=b/'phase2/evidence/runs/p2-b03r1-group1-a.json'; r2a=b/'phase2/evidence/runs/p2-b03r1-group2-a.json'; r2b=b/'phase2/evidence/runs/p2-b03r1-group2-b.json'; c2=b/'phase2/evidence/specs/p2-b03r1-g2-criteria.json'
        files=[r1a,r2a,r2b,c2]; save={p:p.read_bytes() for p in [recp]+files}
        def restore():
            for p,d in save.items(): p.write_bytes(d)
        def do(mode):
            restore()
            if mode=='step7-one-side':
                d=json.loads(save[r1a]); assert d['steps'][6]['rows'][0][2]=='abcdef'; d['steps'][6]['rows'][0][2]='abc'; r1a.write_text(json.dumps(d)); target='P2-X03.substring-insert'
            elif mode=='wrong-association':
                # move X07 compare x07.gen.cmp evidence to wrong step in both runs; keep criteria? invalid binding
                d=json.loads(save[r2a]); st=next(x for x in d['steps'] if x['label']=='x07.gen.cmp'); st['label']='x07.gen.seed'; r2a.write_text(json.dumps(d))
                d=json.loads(save[r2b]); st=next(x for x in d['steps'] if x['label']=='x07.gen.cmp'); st['label']='x07.gen.seed'; r2b.write_text(json.dumps(d)); target='P2-X07.compare'
            elif mode=='observed-upgrade':
                rs=[json.loads(x) for x in save[recp].decode().splitlines() if x.strip()]
                r=next(x for x in rs if x['id']=='P2-X04-NEWG'); r['citation']='behavior'; r['status']='verified'; r['citable']=True
                for f in r['facts']: f['citation']='behavior'; f['citable']=True
                recp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs)); target='P2-X04-NEWG.before-g-conflict'
            elif mode=='wrong-value':
                # both runs + criteria expected changed for X07 gen compare; fact remains internally valid, G2 independent expected must fail
                exp=[['41',0,1,1]]
                for p in [r2a,r2b]:
                    d=json.loads(save[p]); st=next(x for x in d['steps'] if x['label']=='x07.gen.cmp'); st['rows']=exp; d['steps'][st['seq']-1]['rows']=exp; p.write_text(json.dumps(d))
                d=json.loads(save[c2]); case=d['cases']['P2-X07.compare']; lab=[l for l in case['steps'] if l=='x07.gen.cmp'][0]; case['steps'][lab]['rows']=exp; c2.write_text(json.dumps(d)); target='P2-X07.compare'
            gc,go,ge=run(b,str(GATE)); target_g2=run(b,'lookup.py','--phase2',target,'--proof'); cid=run(b,'lookup.py','--phase2','P2-C00.binary','--proof')
            rec={'target':target,'g2_exit':gc,'g2_errors':(json.loads(go).get('errors') if go.strip().startswith('{') else []),'g2_status':(json.loads(go).get('status') if go.strip().startswith('{') else None),'target_default':[target_g2[0]],'control':cid[0]}
            # control fact citable check via json
            try: rec['control_citable']=[f['citable'] for i in json.loads(cid[1])['items'] for f in i['phase2']['facts'] if f['fact_id']=='P2-C00.binary']
            except Exception: rec['control_citable']=None
            rec['rejected']=gc!=0 and cid[0]==0 and rec['control_citable']==[True]
            out[mode]=rec
            print(mode,{'g2_exit':gc,'errors':len(rec['g2_errors']),'control':rec['control_citable'],'rejected':rec['rejected']},flush=True)
        for m in ['step7-one-side','wrong-association','observed-upgrade','wrong-value']: do(m)
        (B/'output/p2/g2-negative.json').write_text(json.dumps({'cases':out,'all_rejected':all(v['rejected'] for v in out.values())},ensure_ascii=False,indent=2)+'\n')
        if not all(v['rejected'] for v in out.values()): raise SystemExit(1)
        print('PASS: 4/4 G2 semantic mutations rejected; independent C00.binary valid')
if __name__=='__main__': main()
