"""B01R3 negative tests: 15 faults plus package-internal check_links validation.

The independent checker is delivered at tools/check_links.py and is executed
relative to this package. The normal package must exit 0 with empty errors;
the two comparison-branch faults must exit 1 with exact diagnostics. Missing,
crashing, invalid-JSON or unrelated checker output causes this script to fail.
"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
B=Path(__file__).resolve().parents[1]
CHECKER='tools/check_links.py'
EXPECTED_COUNTS={'types':9,'comparisons':46,'refs':60,'reviews':17,'findings':26,'observed':21,'citable':5,'unique_refs':36}
EXPECTED_LOOKUP={'13-BLOB#7':0,'13-BLOB#B7':1}
EXPECTED_CORE_COUNTS={k:v for k,v in EXPECTED_COUNTS.items() if k!='unique_refs'}
def run(cwd,*args,timeout=300):
    p=subprocess.run([sys.executable,'-B',*args],cwd=cwd,capture_output=True,text=True,timeout=timeout)
    return p.returncode,p.stdout,p.stderr
def cli(cwd,*args):
    c,o,e=run(cwd,'lookup.py',*args)
    if c!=0: raise SystemExit('lookup failed '+' '.join(args)+': '+e[-200:])
    return json.loads(o)
def facts_map(item):
    return {f['fact_id']:f for f in (item or {}).get('phase2',{}).get('facts',[])}
def run_checker(pkg, expected_exit, expected_errors=None, expected_lookup=None):
    path=Path(pkg)/CHECKER
    res={'command':'python3 -B '+CHECKER,'path':CHECKER,'exists':path.is_file(),'exit':None,'errors':None,'counts':None,'lookup':None,'stderr':'','ok':False,'reason':''}
    if not res['exists']:
        res['reason']='checker missing'; return res
    try:
        p=subprocess.run([sys.executable,'-B',CHECKER],cwd=pkg,capture_output=True,text=True,timeout=60)
    except Exception as e:
        res['reason']='checker execution error: '+repr(e); return res
    res['exit']=p.returncode; res['stdout']=p.stdout; res['stderr']=p.stderr.strip()
    try:
        data=json.loads(p.stdout)
    except Exception as e:
        res['reason']='invalid JSON: '+str(e); return res
    if not isinstance(data,dict) or not isinstance(data.get('errors'),list) or not isinstance(data.get('lookup'),dict) or not isinstance(data.get('counts'),dict):
        res['reason']='invalid checker JSON shape'; return res
    res['errors']=data['errors']; res['counts']=data['counts']; res['lookup']=data['lookup']
    if p.returncode!=expected_exit:
        res['reason']='exit mismatch: got '+str(p.returncode)+' want '+str(expected_exit); return res
    if expected_exit==0:
        if res['counts']!=EXPECTED_COUNTS:
            res['reason']='counts mismatch: '+json.dumps(res['counts'],ensure_ascii=False); return res
    else:
        core={k:res['counts'].get(k) for k in EXPECTED_CORE_COUNTS}
        if core!=EXPECTED_CORE_COUNTS or not isinstance(res['counts'].get('unique_refs'),int):
            res['reason']='core counts mismatch: '+json.dumps(res['counts'],ensure_ascii=False); return res
    if expected_lookup is not None and res['lookup']!=expected_lookup:
        res['reason']='lookup mismatch: '+json.dumps(res['lookup'],ensure_ascii=False); return res
    if expected_errors is None:
        if expected_exit==0 and res['errors']!=[]:
            res['reason']='errors not empty on normal package: '+json.dumps(res['errors'],ensure_ascii=False); return res
    else:
        if res['errors']!=expected_errors:
            res['reason']='errors mismatch: got '+json.dumps(res['errors'],ensure_ascii=False)+' want '+json.dumps(expected_errors,ensure_ascii=False); return res
    res['ok']=True; res['reason']=''; return res

def main():
    # Normal package checker must pass before any fault injection.
    normal=run_checker(B,0,expected_errors=[],expected_lookup=EXPECTED_LOOKUP)
    if not normal['ok']:
        print('FAIL: package check_links normal validation: '+normal.get('reason',''),flush=True)
        raise SystemExit(1)
    with tempfile.TemporaryDirectory(prefix='p2-b01r3-neg-') as td:
        b=Path(td)/'sprint8022'
        shutil.copytree(B,b,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        recp=b/'phase2/records.jsonl'; rec_orig=recp.read_bytes()
        rawp=b/'phase2/deep/raw-cases.jsonl'; raw_orig=rawp.read_bytes()
        r5p=b/'work/evidence/R5/charset/charset-boundaries.json'; r5_orig=r5p.read_bytes()
        xa=b/'phase2/evidence/runs/x06-overlong-a.json'; xa_orig=xa.read_bytes()
        xb=b/'phase2/evidence/runs/x06-overlong-b.json'; xb_orig=xb.read_bytes()
        def restore():
            recp.write_bytes(rec_orig); rawp.write_bytes(raw_orig); r5p.write_bytes(r5_orig); xa.write_bytes(xa_orig); xb.write_bytes(xb_orig)
        def rows(): return [json.loads(x) for x in rec_orig.decode().splitlines() if x.strip()]
        def rec(rs,rid): return next(r for r in rs if r['id']==rid)
        modes=[
         ('b01-wrong-binding','P2-T-INT','P2-T-INT.out-of-range-strict',['P2-T-INT.declaration','P2-T-INT.invalid-text','P2-T-INT.generated']),
         ('b01-missing-fact','P2-T-INT','P2-T-INT.generated',[]),
         ('b01-missing-e-finding','P2-E-B02','P2-E-B02.observation',[]),
         ('b01-conflict-upgrade','P2-DEEP-O-TRIGGER-NEW-G','P2-DEEP-O-TRIGGER-NEW-G',[]),
         ('b01-x06-wrong-step','P2-X06','P2-X06.insert-strict',['P2-X06.update-strict','P2-X06.ignore-strict','P2-X06.insert-empty','P2-X06.update-empty','P2-X06.ignore-empty']),
         ('b01-q09-wrong-step','P2-Q09','P2-Q09.utf8mb4-emoji',['P2-Q09.gbk-cn','P2-Q09.gbk-emoji-rejected','P2-Q09.utf8mb4-cn']),
         ('b01r1-e-b06-empty-citable','P2-E-B06','P2-E-B06.observation',['P2-T-BINARY.unique-padding']),
         ('b01r1-e-b02-write-citable','P2-E-B02','P2-E-B02.observation',['P2-T-BINARY.unique-padding']),
         ('b01r1-x06-single-warning-lost','P2-X06','P2-X06.ignore-strict',['P2-X06.insert-strict','P2-X06.update-strict','P2-X06.insert-empty','P2-X06.update-empty','P2-X06.ignore-empty']),
         ('b01r1-x06-both-warnings-wrong','P2-X06','P2-X06.ignore-strict',['P2-X06.insert-strict','P2-X06.update-strict','P2-X06.insert-empty','P2-X06.update-empty','P2-X06.ignore-empty']),
         ('b01r1-q09-ddl-width','P2-Q09','P2-Q09.utf8mb4-emoji',['P2-Q09.gbk-cn','P2-Q09.gbk-emoji-rejected','P2-Q09.utf8mb4-cn']),
         ('b01r1-q09-set-names','P2-Q09','P2-Q09.utf8mb4-emoji',['P2-Q09.utf8mb4-cn']),
         ('b01r1-q09-deep-ddl','P2-Q09','P2-Q09.utf8mb4-cn',['P2-Q09.utf8mb4-emoji','P2-Q09.gbk-cn','P2-Q09.gbk-emoji-rejected']),
         ('b01r2-nonexistent-comparison-branch','P2-T-BLOB','P2-T-BLOB.content-length',['P2-T-TEXT.content-length']),
         ('b01r2-cross-type-comparison-branch','P2-T-BLOB','P2-T-BLOB.content-length',['P2-T-TEXT.content-length']),
        ]
        out={}; checker_runs={}
        for mode,rid,affected,indep in modes:
            restore()
            rs=rows(); bad_branch=None
            if mode=='b01-wrong-binding':
                r=rec(rs,'P2-T-INT'); f=next(x for x in r['facts'] if x['fact_id']=='P2-T-INT.out-of-range-strict'); e=f['evidence'][0]; e['step_ids'][0]=e['step_ids'][-1]
            elif mode=='b01-missing-fact':
                r=rec(rs,'P2-T-INT'); r['facts']=r['facts'][:-1]
            elif mode=='b01-missing-e-finding':
                r=rec(rs,'P2-E-B02'); r['findings']=r['findings'][:-1]
            elif mode=='b01-conflict-upgrade':
                r=rec(rs,'P2-DEEP-O-TRIGGER-NEW-G'); r['citation']='behavior'; r['status']='verified'
                for f in r['facts']: f['citation']='behavior'
            elif mode=='b01-x06-wrong-step':
                r=rec(rs,'P2-X06'); f=next(x for x in r['facts'] if x['fact_id']=='P2-X06.insert-strict'); e=f['evidence'][0]; e['seqs'][0]=e['seqs'][-1]
            elif mode=='b01-q09-wrong-step':
                r=rec(rs,'P2-Q09'); f=next(x for x in r['facts'] if x['fact_id']=='P2-Q09.utf8mb4-emoji'); e=f['evidence'][0]; e['seqs']=[e['seqs'][0],e['seqs'][-1]+1]
            elif mode=='b01r1-e-b06-empty-citable':
                r=rec(rs,'P2-E-B06')
                for it in r['findings']:
                    it['verdict']='citable'; it['match_type']='same_condition_deep'; it['claim_ids']=['clm.T-type-binary.deep-len-m4-overlong-loose']; it['fact_ids']=[]
                r['verdict']='citable'; r['citable_claim_ids']=['clm.T-type-binary.deep-len-m4-overlong-loose']
                recp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
            elif mode=='b01r1-e-b02-write-citable':
                r=rec(rs,'P2-E-B02')
                for it in r['findings']:
                    if 'overlong' in it['item'] or 'empty' in it['item']:
                        it['verdict']='citable'; it['match_type']='same_condition_deep'; it['claim_ids']=['clm.T-type-binary.deep-len-m0-empty-and-overlong']; it['fact_ids']=[]
                r['verdict']='citable'; r['citable_claim_ids']=['clm.T-type-binary.deep-len-m0-empty-and-overlong']
                recp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
            elif mode=='b01r1-x06-single-warning-lost':
                d=json.loads(xb_orig); d['steps'][18]['warnings']=[]; d['steps'][18]['warning_count']=0; xb.write_text(json.dumps(d))
            elif mode=='b01r1-x06-both-warnings-wrong':
                for p,orig in ((xa,xa_orig),(xb,xb_orig)):
                    d=json.loads(orig); d['steps'][18]['warnings']=[['Warning',9999,'synthetic wrong warning']]; d['steps'][18]['warning_count']=1; p.write_text(json.dumps(d))
            elif mode=='b01r1-q09-ddl-width':
                d=json.loads(r5_orig); d['steps'][3]['sql']=d['steps'][3]['sql'].replace('VARCHAR(20)','VARCHAR(2)'); r5p.write_text(json.dumps(d))
            elif mode=='b01r1-q09-set-names':
                d=json.loads(r5_orig); d['steps'][2]['sql']='SET NAMES latin1'; r5p.write_text(json.dumps(d))
            elif mode=='b01r1-q09-deep-ddl':
                lines=[json.loads(x) for x in raw_orig.decode().splitlines() if x.strip()]
                for x in lines:
                    if x.get('case_id')=='cas.T-type-varchar.special-length-functions.0018':
                        for s in x['case']['steps']:
                            if s.get('step_id','').endswith('.s01'): s['sql']=s['sql'].replace('VARCHAR(4)','VARCHAR(2)')
                rawp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in lines))
            elif mode in ('b01r2-nonexistent-comparison-branch','b01r2-cross-type-comparison-branch'):
                r=rec(rs,'P2-T-BLOB'); c=next(x for x in r['r6_comparison']['fact_comparison'] if x['fact_id']=='P2-T-BLOB.content-length')
                bad_branch='13-BLOB#7' if mode.endswith('nonexistent-comparison-branch') else '13-TEXT#B7'
                c['r6_branch_ids']=['13-BLOB#B1','13-BLOB#B4',bad_branch]
                recp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
            if mode in ('b01-wrong-binding','b01-missing-fact','b01-missing-e-finding','b01-conflict-upgrade','b01-x06-wrong-step','b01-q09-wrong-step'):
                recp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
            res={}
            for label,extra in [('default',[]),('behavior',['--citation','behavior'])]:
                d=cli(b,'--phase2',affected,'--proof',*extra); items=d['items']; fm=facts_map(items[0]) if items else {}
                res[label]={'count':d['count'],'record_citable':(items[0]['phase2'].get('citable') if items else None),'affected_fact_citable':(fm.get(affected) or {}).get('citable') if items else None,'facts_citable':{k:v.get('citable') for k,v in fm.items()}}
                if label=='behavior': res[label]['contains_affected']=any(f['fact_id']==affected for it in items for f in it['phase2'].get('facts',[]))
            indep_ok=True; indep_seen={}
            for fid in indep:
                d=cli(b,'--phase2',fid,'--proof'); fm=facts_map(d['items'][0]) if d['items'] else {}; val=(fm.get(fid) or {}).get('citable'); indep_seen[fid]=val
                if val is not True: indep_ok=False
            vc,_,_=run(b,'tools/p2_reverse_validation.py'); ac,_,_=run(b,'tools/r6_audit.py'); bc,_,_=run(b,'tools/p2_b01_checks.py')
            res['independent_default_citable']=indep_seen; res['independent_ok']=indep_ok
            res['validation_exit']=vc; res['audit_exit']=ac; res['checks_exit']=bc
            ok = res['behavior']['count']==0 and not res['behavior']['contains_affected']
            ok = ok and res['validation_exit']!=0 and res['audit_exit']!=0 and res['checks_exit']!=0
            if res['default']['count']:
                ok = ok and res['default']['record_citable'] is False
                if res['default']['affected_fact_citable'] is not None: ok = ok and res['default']['affected_fact_citable'] is False
                else: ok = ok and mode == 'b01-missing-fact'
            else: ok = False
            ok = ok and indep_ok
            if bad_branch is not None:
                expected_errors=[['P2-T-BLOB.content-length',bad_branch,'unknown or cross-type branch']]
                chk=run_checker(b,1,expected_errors=expected_errors,expected_lookup=EXPECTED_LOOKUP)
                checker_runs[mode]=chk
                res['checker']={k:chk.get(k) for k in ('command','path','exists','exit','errors','counts','lookup','stderr','ok','reason')}
                res['check_links_exit']=chk.get('exit')
                res['check_links_errors']=chk.get('errors')
                res['check_links_lookup']=chk.get('lookup')
                res['check_links_ok']=chk.get('ok')
                ok = ok and chk['ok']
            res['rejected']=bool(ok); out[mode]=res
            print(mode,{'rejected':ok,'affected':res['default']['affected_fact_citable'],'behavior_count':res['behavior']['count'],'behavior_contains':res['behavior']['contains_affected'],'independent_ok':indep_ok,'val':vc,'audit':ac,'checks':bc,'checker':res.get('checker',{}).get('exit') if res.get('checker') else None},flush=True)
        (B/'output/p2/b01-negative.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
        checker_artifact={'normal':{k:normal.get(k) for k in ('command','path','exists','exit','errors','counts','lookup','stderr','ok','reason')},'comparison':{m:{k:r.get(k) for k in ('command','path','exists','exit','errors','counts','lookup','stderr','ok','reason')} for m,r in checker_runs.items()}}
        (B/'output/p2/b01r3-checker.json').write_text(json.dumps(checker_artifact,ensure_ascii=False,indent=2)+'\n')
        bad=[m for m,r in out.items() if not r['rejected']]
        if bad: raise SystemExit('FAIL: B01R3 injections not rejected: '+', '.join(bad))
        print('PASS: %d/%d B01R3 injections rejected; normal checker exit 0/errors []; two comparison checkers exit 1 with exact errors'%(len(out),len(out)))
if __name__=='__main__': main()
