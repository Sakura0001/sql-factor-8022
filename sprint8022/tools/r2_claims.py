"""Populate R2 claim_review for reviewed conflict branches and readback proofs.

Runs before tools/classify.py.  Only proposes claim_review; classify validates it.
"""
import json, csv, re
from pathlib import Path
B=Path(__file__).resolve().parents[1]
CACHE={}
READ=re.compile(r'^\s*(SELECT|SHOW|DESCRIBE|DESC|EXPLAIN)\b',re.I)
WRITE=re.compile(r'^\s*(INSERT|UPDATE|DELETE|REPLACE|ALTER|CREATE|DROP|TRUNCATE|LOAD|CALL|DO|SET)\b',re.I)
ROLES=None

def roles():
    global ROLES
    if ROLES is None:
        ROLES={}
        f=B/'output/r1/branch-step-roles.tsv'
        if f.is_file():
            for r in csv.DictReader(f.open(),delimiter='\t'):
                ROLES[(r['branch_id'],r['run'],int(r['seq']))]=r['role']
    return ROLES

def norm(s): return ' '.join((s or '').strip().rstrip(';').split())
def load_run(p):
    if p not in CACHE:
        CACHE[p]=json.loads((B/p).read_text()) if (B/p).is_file() else None
    return CACHE[p]
def cited(b):
    out=[]
    for e in b.get('evidence') or []:
        run=load_run(e.get('run',''))
        if not run: continue
        by={s.get('seq'):s for s in run.get('steps') or []}
        for q in e.get('seq') or []:
            if q in by: out.append((e['run'],q,by[q]))
    return out
def explicit(s):
    return ((s.get('expect_errno') is not None or s.get('expect_rows') is not None)
            and s.get('errno_ok') is not False and s.get('rows_ok') is not False)
def explicit_rows(s):
    return (s.get('expect_rows') is not None and s.get('rows_ok') is not False)
def targets(b,refs):
    rev=b.get('claim_review') or {}
    if rev.get('target_steps'):
        want={(x.get('run'),x.get('seq')) for x in rev['target_steps']}
        got=[x for x in refs if (x[0],x[1]) in want]
        if got: return got
    bid=b.get('branch_id')
    got=[x for x in refs if roles().get((bid,x[0],x[1]))=='target']
    if got: return got
    a=norm(b.get('action'))
    return [x for x in refs if norm(x[2].get('sql'))==a]
def refs_dict(xs): return [{'run':r,'seq':q} for r,q,_ in xs]
def valid(criteria,refs):
    if not criteria: return False
    have={(r,q):s for r,q,s in refs}
    return all((r,q) in have and explicit(have[(r,q)]) for r,q,_ in criteria)

def main():
    changed=0; report=[]
    for f in sorted((B/'work').glob('*.json')):
        d=json.loads(f.read_text()); dirty=False
        for b in d.get('branches') or []:
            refs=cited(b); tg=targets(b,refs); rev=b.get('review') or {}
            ms=rev.get('mismatches') or []
            proposed=None
            # 1. old conflict branches: bind criteria to the reviewed recheck steps
            if ms:
                crit=[]
                for m in ms:
                    if m.get('disposition') in (None,'','unresolved'): continue
                    rc=m.get('recheck') or {}
                    run=rc.get('run'); seqs=rc.get('seq') or []
                    for q in seqs:
                        run_obj=load_run(run)
                        if run_obj and any(x.get('seq')==q for x in run_obj.get('steps') or []):
                            s=next(x for x in run_obj['steps'] if x.get('seq')==q)
                            if explicit(s): crit.append((run,q,s))
                tgt=[]
                for m in ms:
                    if m.get('role')=='target':
                        run=m.get('run'); q=m.get('seq')
                        run_obj=load_run(run)
                        if run_obj and any(x.get('seq')==q for x in run_obj.get('steps') or []):
                            s=next(x for x in run_obj['steps'] if x.get('seq')==q)
                            tgt.append((run,q,s))
                if not tgt: tgt=tg
                if tgt and crit and valid(crit,refs):
                    proposed={'verdict':'behavior','target_steps':refs_dict(tgt),
                              'criteria_steps':refs_dict(crit),
                              'basis':'R1 35-branch conflict review recheck criteria (R2 re-bound to target/recheck steps)',
                              'reviewed':'r2-old-conflict','source':'review'}
                elif tgt:
                    proposed={'verdict':'observed','target_steps':refs_dict(tgt),'criteria_steps':[],
                              'basis':'R1 conflict review did not yield an explicit matching criterion for the target; R2 marks observation only',
                              'reviewed':'r2-old-conflict','source':'review'}
            # 2. pending branches whose target is followed by an explicit readback SELECT in the same run
            if proposed is None and b.get('citation')=='pending' and WRITE.match(b.get('action') or ''):
                rb=[]
                for r,q,s in refs:
                    if not explicit_rows(s) or not READ.match(s.get('sql') or ''): continue
                    if any(r==tr and q>tq for tr,tq,_ in tg): rb.append((r,q,s))
                if tg and rb and valid(rb,refs):
                    proposed={'verdict':'behavior','target_steps':refs_dict(tg),'criteria_steps':refs_dict(rb),
                              'basis':'explicit expected rows on a readback SELECT after the target action in the same run',
                              'reviewed':'r2-readback-rule','source':'rule'}
            if proposed:
                if b.get('claim_review')!=proposed:
                    b['claim_review']=proposed; dirty=True
                    report.append([d['id'],b.get('branch_id'),proposed['verdict'],proposed.get('reviewed','')])
        if dirty:
            f.write_text(json.dumps(d,ensure_ascii=False,indent=1)+'\n',encoding='utf-8');changed+=1
    (B/'output/r2').mkdir(exist_ok=True)
    with (B/'output/r2/claim-review-proposals.tsv').open('w',newline='',encoding='utf-8') as fp:
        w=csv.writer(fp,delimiter='\t',lineterminator='\n');w.writerow(['id','branch_id','verdict','source']);w.writerows(report)
    print(json.dumps({'changed_files':changed,'proposals':len(report)},ensure_ascii=False))

if __name__=='__main__':
    main()
