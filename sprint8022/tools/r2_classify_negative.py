"""Negative tests for R2 claim classification (run on temporary copies)."""
import json,shutil,subprocess,sys,tempfile
from pathlib import Path
B=Path(__file__).resolve().parents[1]

def clone(root):
    dst=Path(tempfile.mkdtemp(prefix='r2-cls-'))/'sprint8022'
    shutil.copytree(root,dst,symlinks=True)
    return dst

def run_classify(root):
    p=subprocess.run([sys.executable,'-B','tools/classify.py'],cwd=root,capture_output=True,text=True,timeout=120)
    if p.returncode: raise SystemExit('classify failed: '+p.stderr[-500:])
    return p

def find_branch(root):
    for f in sorted((root/'work').glob('*.json')):
        d=json.loads(f.read_text())
        for i,b in enumerate(d['branches'],1):
            cr=b.get('claim_review') or {}
            if b.get('citation')!='behavior' or cr.get('verdict')!='behavior': continue
            ts={(x['run'],x['seq']) for x in cr.get('target_steps') or []}
            cs={(x['run'],x['seq']) for x in cr.get('criteria_steps') or []}
            if ts and cs and cs <= ts:
                return f,d,i,b,ts,cs
    raise SystemExit('no target-only behavior branch found')

def remove_criteria(root,refs):
    byrun={}
    for run,seq in refs: byrun.setdefault(run,set()).add(seq)
    for run,seqs in byrun.items():
        f=root/run; d=json.loads(f.read_text())
        for s in d['steps']:
            if s['seq'] in seqs:
                s['expect_errno']=None; s['expect_rows']=None; s['errno_ok']=None; s['rows_ok']=None
        f.write_text(json.dumps(d,ensure_ascii=False))
    return byrun

def control_step(root,b,ts):
    # Find a cited step that is not a target and give it an explicit matching criterion.
    seen=set()
    for e in b.get('evidence') or []:
        d=json.loads((root/e['run']).read_text())
        for s in d['steps']:
            if s['seq'] not in e.get('seq',[]): continue
            if (e['run'],s['seq']) in ts: continue
            if (e['run'],s['seq']) in seen: continue
            return e['run'],s['seq']
    raise SystemExit('no control step found')

def add_control_criterion(root,run,seq):
    f=root/run; d=json.loads(f.read_text())
    for s in d['steps']:
        if s['seq']==seq:
            s['expect_errno']=s.get('errno',0); s['expect_rows']=None; s['errno_ok']=True; s['rows_ok']=True
    f.write_text(json.dumps(d,ensure_ascii=False))

def citation(root,fname,bid):
    d=json.loads((root/'work'/fname).read_text())
    for b in d['branches']:
        if b['branch_id']==bid: return b.get('citation'),b.get('claim_review',{}).get('verdict')
    raise SystemExit('branch missing')

def main():
    base=clone(B)
    f,d,i,b,ts,cs=find_branch(base)
    bid=b['branch_id']; fname=f.name
    print('selected',bid,'target-only criteria',len(cs))
    cases=[]
    # 1. control-only criterion
    root=clone(B); remove_criteria(root,cs); crun,cseq=control_step(root,b,ts); add_control_criterion(root,crun,cseq)
    run_classify(root); cit,ver=citation(root,fname,bid); print('control-only',cit,ver); cases.append(cit!='behavior')
    # 2. remove target criterion
    root=clone(B); remove_criteria(root,cs); run_classify(root); cit,ver=citation(root,fname,bid); print('target removed',cit,ver); cases.append(cit!='behavior')
    # 3. old label remains behavior but target criterion removed
    root=clone(B); remove_criteria(root,cs); wf=root/'work'/fname; data=json.loads(wf.read_text())
    for bb in data['branches']:
        if bb['branch_id']==bid: bb['citation']='behavior'
    wf.write_text(json.dumps(data,ensure_ascii=False)); run_classify(root)
    cit,ver=citation(root,fname,bid); print('old label',cit,ver); cases.append(cit!='behavior')
    if not all(cases): raise SystemExit('classification negative test failed')
    print('PASS: control-only, target-removed and old-label cases do not stay behavior')
    return 0

if __name__=='__main__':
    sys.exit(main())
