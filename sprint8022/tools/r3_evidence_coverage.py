"""R3 acceptance: exact evidence-line coverage, pagination, filters and reverse lookup."""
import csv,json,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B))
import lookup

def need(x,why):
    if not x: raise SystemExit('FAIL: '+why)

def main():
    details={d['id']:d for d in lookup.rows('branches')}
    expected_all=set(); expected_behavior=set(); total=0
    for eid,d in details.items():
        for b in d['branches']:
            bid=b['branch_id']
            for e in b.get('evidence') or []:
                for seq in e.get('seq') or []:
                    key=(bid,e['run'],seq); expected_all.add(key); total+=1
                    if b.get('citation')=='behavior': expected_behavior.add(key)
    # full set per entry
    got_all=set(); got_total=0
    for eid in details:
        out=lookup._evidence_lines([{'id':eid}],step_limit=1000000)
        seqs=[(s['branch_id'],s['run'],s['seq']) for s in out['steps']]
        need(len(seqs)==len(set(seqs)),'duplicate within entry '+eid)
        need(out['total_steps']==len(seqs),'total mismatch '+eid)
        got_all.update(seqs); got_total+=len(seqs)
    need(got_all==expected_all,'full evidence set differs: missing=%d extra=%d'%(len(expected_all-got_all),len(got_all-expected_all)))
    need(got_total==len(expected_all),'duplicate across entries')
    # behavior filter full set
    got_b=set()
    for eid in details:
        out=lookup._evidence_lines([{'id':eid}],citation='behavior',step_limit=1000000)
        got_b.update((s['branch_id'],s['run'],s['seq']) for s in out['steps'])
    need(got_b==expected_behavior,'behavior evidence set differs')
    # every behavior criterion must be retrievable
    criteria_expected=set()
    for eid,d in details.items():
        for b in d['branches']:
            if b.get('citation')!='behavior': continue
            for x in (b.get('claim_review') or {}).get('criteria_steps') or []:
                criteria_expected.add((b['branch_id'],x['run'],x['seq']))
    need(criteria_expected <= got_b,'behavior criteria not all retrievable')
    # R2 missing.tsv: every previously dropped (branch,run,seq) must now be present
    missing=list(csv.DictReader((B/'output/r3/inputs/missing.tsv').open(),delimiter='\t'))
    still=[r for r in missing if (r['branch'],r['run'],int(r['seq'])) not in got_all]
    need(not still,'previously missing refs still absent: '+str(len(still)))
    # pagination for all branches with step_limit 3
    cached=lookup._branch_map
    lookup._branch_map=lambda: details
    try:
        for eid,d in details.items():
            for b in d['branches']:
                ex={(b['branch_id'],e['run'],q) for e in b.get('evidence') or [] for q in e.get('seq') or []}
                if not ex: continue
                got=[]; off=0
                while off is not None:
                    page=lookup._evidence_lines([{'id':eid}],branch_filter=b['branch_id'],step_limit=3,step_offset=off)
                    got.extend((s['branch_id'],s['run'],s['seq']) for s in page['steps'])
                    off=page['next']
                need(len(got)==len(set(got)) and set(got)==ex,'paginated coverage '+b['branch_id'])
    finally:
        lookup._branch_map=cached
    # targeted cross-run same-seq examples
    for bid,n in [('13-BINARY#B1',12),('13-DECIMAL#B1',16),('13-TINYINT#B3',26)]:
        b=next(x for d in details.values() for x in d['branches'] if x['branch_id']==bid)
        ex={(e['run'],q) for e in b.get('evidence') or [] for q in e.get('seq') or []}
        q=lookup.query(branch=bid,proof=True,citation='behavior',step_limit=3)
        got=[]; off=0
        while off is not None:
            page=lookup.query(branch=bid,proof=True,citation='behavior',step_limit=3,step_offset=off)
            got.extend((s['run'],s['seq']) for s in page['evidence']['steps'])
            off=page['evidence']['next']
        need(len(got)==len(set(got)) and set(got)==ex,f'paged query coverage {bid} expected {len(ex)} got {len(got)}')
        need(len(ex)==n,f'expected ref count changed for {bid}: {len(ex)}')
    # reverse lookup by run + branch + seq
    for bid in ('13-BINARY#B1','13-DECIMAL#B1'):
        b=next(x for d in details.values() for x in d['branches'] if x['branch_id']==bid)
        for e in b.get('evidence') or []:
            for q in e.get('seq') or []:
                r=lookup.query(run=e['run'],branch=bid,seq=str(q),step_limit=10)
                need(r['total_steps']>=1 and any(s['seq']==q for s in r['steps']),'reverse lookup '+bid+' '+e['run']+' #'+str(q))
                break
    # filter/empty-result negative
    q=lookup.query(branch='13-BINARY#B1',citation='observed',proof=True)
    need(q['count']==0 and q['evidence']['total_steps']==0 and q.get('branch_error'),'filter mismatch empty')
    # same-run duplicate reference dedup (in-memory synthetic branch)
    orig_map=lookup._branch_map; orig_load=lookup._load_json
    fake={'id':'FAKE','name':'FAKE','category':'test','branches':[{'branch_id':'FAKE#B1','action':'SELECT 1',
          'status':'verified','citation':'behavior','evidence':[{'run':'fake.json','seq':[1,1,2]},{'run':'fake.json','seq':[1]}]}]}
    fake_run={'run_id':'fake','steps':[{'seq':1,'sql':'SELECT 1','errno':0},{'seq':2,'sql':'SELECT 2','errno':0}]}
    lookup._branch_map=lambda:{'FAKE':fake}; lookup._load_json=lambda p: fake_run if p=='fake.json' else None
    try:
        out=lookup._evidence_lines([{'id':'FAKE'}],step_limit=100)
        need([(s['run'],s['seq']) for s in out['steps']]==[('fake.json',1),('fake.json',2)],'same-run duplicate dedup')
    finally:
        lookup._branch_map=orig_map; lookup._load_json=orig_load
    print(json.dumps({'status':'PASS','unique_refs':len(expected_all),'behavior_refs':len(expected_behavior),
                      'criteria_refs':len(criteria_expected),'r2_missing_checked':len(missing),
                      'branches_paginated':sum(1 for d in details.values() for b in d['branches'] if b.get('evidence'))},ensure_ascii=False))

if __name__=='__main__': main()
