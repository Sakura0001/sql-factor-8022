"""Write R3 audit before/after snapshot and evidence coverage metrics."""
import json,hashlib,collections,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B))
import lookup
R=B/'output/r3'
def main():
    before=json.loads((R/'inputs/summary.json').read_text())
    runs={str(p.relative_to(B)):json.loads(p.read_text()) for p in (B/'work/evidence').rglob('*.json')}
    levels=collections.Counter(); status=collections.Counter(); branches=0
    for line in (B/'output/branches.jsonl').read_text().splitlines():
        d=json.loads(line)
        for b in d['branches']:
            branches+=1; levels[b.get('citation')]+=1; status[b.get('status')]+=1
    baseline={line.split('\t')[1]:line.split('\t')[0] for line in (B/'output/evidence-baseline.tsv').read_text().splitlines()}
    changed=[p for p,h in baseline.items() if not (B/p).is_file() or hashlib.sha256((B/p).read_bytes()).hexdigest()!=h]
    # coverage metrics
    details={d['id']:d for d in lookup.rows('branches')}
    allrefs=set(); brefs=set(); crit=set()
    for eid,d in details.items():
        for b in d['branches']:
            for e in b.get('evidence') or []:
                for q in e.get('seq') or []:
                    k=(b['branch_id'],e['run'],q); allrefs.add(k)
                    if b.get('citation')=='behavior': brefs.add(k)
            if b.get('citation')=='behavior':
                for x in (b.get('claim_review') or {}).get('criteria_steps') or []: crit.add((b['branch_id'],x['run'],x['seq']))
    after=dict(entries=258,branches=branches,citation=dict(levels),status=dict(status),
               runs=len(runs),steps=sum(len(r.get('steps') or []) for r in runs.values()),
               baseline_files=len(baseline),baseline_changed=changed,
               r1_runs=sum(1 for _ in (B/'output/evidence-r1.tsv').read_text().splitlines()[1:]),
               r2_runs=sum(1 for _ in (B/'output/evidence-r2.tsv').read_text().splitlines()[1:]),
               r3_runs=sum(1 for _ in (B/'output/evidence-r3.tsv').read_text().splitlines()[1:]),
               unique_refs=len(allrefs),behavior_refs=len(brefs),criteria_refs=len(crit))
    (R/'audit-before-after.json').write_text(json.dumps({'before':before,'after':after},ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(after,ensure_ascii=False))
if __name__=='__main__': main()
