"""R4 acceptance: is_criterion/is_target flags and compact branch claims under --proof."""
import json,sys,collections
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B))
import lookup

def explicit_ok(s):
    return ((s.get('expect_errno') is not None or s.get('expect_rows') is not None)
            and s.get('errno_ok') is not False and s.get('rows_ok') is not False)

def main():
    details={d['id']:d for d in lookup.rows('branches')}
    roles=lookup._role_map()
    crit_expected=set(); target_expected=set(); crit_total=0
    for eid,d in details.items():
        for b in d['branches']:
            bid=b['branch_id']; claim=b.get('claim_review') or {}
            cited={(e['run'],q) for e in b.get('evidence') or [] for q in e.get('seq') or []}
            if b.get('citation')=='behavior':
                for x in claim.get('criteria_steps') or []:
                    k=(bid,x['run'],x['seq'])
                    if (x['run'],x['seq']) in cited: crit_expected.add(k)
            tgt={(x['run'],x['seq']) for x in claim.get('target_steps') or []}
            if tgt:
                for run,q in tgt:
                    if (run,q) in cited: target_expected.add((bid,run,q))
            else:
                for run,q in cited:
                    role=roles.get((bid,run,q))
                    if not role:
                        rd=lookup._load_json(run) or {}
                        st=next((s for s in rd.get('steps',[]) if s.get('seq')==q),{})
                        role='target' if lookup._norm(st.get('sql'))==lookup._norm(b.get('action')) else 'cited'
                    if role=='target': target_expected.add((bid,run,q))
    got_crit=set(); got_target=set(); got_lines=0
    for eid in details:
        out=lookup._evidence_lines([{'id':eid}],step_limit=1000000)
        for line in out['steps']:
            got_lines+=1
            key=(line['branch_id'],line['run'],line['seq'])
            if line.get('is_criterion'): got_crit.add(key)
            if line.get('is_target'): got_target.add(key)
            if line.get('is_criterion'):
                if line.get('citation')!='behavior': raise SystemExit('criterion on non-behavior '+str(key))
                # confirm the raw step has explicit matched criterion
                run=lookup._load_json(line['run']); st=next(x for x in run['steps'] if x['seq']==line['seq'])
                if not explicit_ok(st): raise SystemExit('criterion not explicit/matched '+str(key))
            if line.get('step',{}).get('errno_ok') is False or line.get('step',{}).get('rows_ok') is False:
                if line.get('is_criterion'): raise SystemExit('failed step marked criterion '+str(key))
    if got_crit!=crit_expected:
        raise SystemExit('criterion flag set differs missing=%d extra=%d'%(len(crit_expected-got_crit),len(got_crit-crit_expected)))
    if got_target!=target_expected:
        raise SystemExit('target flag set differs missing=%d extra=%d'%(len(target_expected-got_target),len(got_target-target_expected)))
    # candidate/observed/pending branches must not contribute criteria
    for eid,d in details.items():
        for b in d['branches']:
            if b.get('citation')!='behavior':
                if any((line['branch_id']==b['branch_id'] and line.get('is_criterion')) for line in
                       lookup._evidence_lines([{'id':eid}],branch_filter=b['branch_id'],step_limit=1000000)['steps']):
                    raise SystemExit('non-behavior has criterion flag '+b['branch_id'])
    # branch summary compact claim entry and representative no-branches queries
    probes={}
    for eid in ('13-BINARY','15.1-CREATE-TABLE','15.2-INSERT','15.2-UPDATE'):
        q=lookup.query(eid,proof=True,citation='behavior',step_limit=100000,step_offset=0)
        ok='claim_review' in json.dumps(q)
        c=sum(1 for l in q['evidence']['steps'] if l.get('is_criterion'))
        t=sum(1 for l in q['evidence']['steps'] if l.get('is_target'))
        branches=q['evidence'].get('branches') or []
        if not ok or not branches or any(not b.get('claim_review') for b in branches): raise SystemExit('claim summary missing '+eid)
        probes[eid]={'total':q['evidence']['total_steps'],'criteria':c,'targets':t}
    # pagination/filter flags should preserve totals
    got=[]; off=0
    while off is not None:
        q=lookup.query(branch='13-BINARY#B1',proof=True,citation='behavior',step_limit=3,step_offset=off)
        got.extend((l['run'],l['seq'],l['is_criterion'],l['is_target']) for l in q['evidence']['steps'])
        off=q['evidence']['next']
    if len(got)!=len(set(got)) or not got: raise SystemExit('paged flags')
    # empty result still explicit
    q=lookup.query('13-BINARY',proof=True,citation='pending',step_limit=100)
    if q['count']!=0 or q['evidence']['total_steps']!=0 or q['evidence']['steps']: raise SystemExit('empty proof')
    print(json.dumps({'status':'PASS','unique_refs':got_lines,'criteria_flagged':len(got_crit),'target_flagged':len(got_target),'probes':probes},ensure_ascii=False))

if __name__=='__main__': main()
