"""R5 audit before/after snapshot."""
import json,hashlib,collections
from pathlib import Path
B=Path(__file__).resolve().parents[1]
def main():
    before=json.loads((B/'output/r5/inputs/summary.json').read_text())
    runs={str(p.relative_to(B)):json.loads(p.read_text()) for p in (B/'work/evidence').rglob('*.json')}
    levels=collections.Counter(); status=collections.Counter(); branches=0; entries=0
    refs=set(); brefs=set(); crit=set(); auto=0
    for line in (B/'output/branches.jsonl').read_text().splitlines():
        d=json.loads(line); entries+=1
        for b in d['branches']:
            branches+=1; levels[b.get('citation')]+=1; status[b.get('status')]+=1
            if b.get('citation')=='behavior' and (b.get('claim_review') or {}).get('source')=='rule': auto+=1
            for e in b.get('evidence') or []:
                for q in e.get('seq') or []:
                    k=(b['branch_id'],e['run'],q); refs.add(k)
                    if b.get('citation')=='behavior': brefs.add(k)
            if b.get('citation')=='behavior':
                for x in (b.get('claim_review') or {}).get('criteria_steps') or []:
                    crit.add((b['branch_id'],x['run'],x['seq']))
    baseline={line.split('\t')[1]:line.split('\t')[0] for line in (B/'output/evidence-baseline.tsv').read_text().splitlines()}
    changed=[p for p,h in baseline.items() if not (B/p).is_file() or hashlib.sha256((B/p).read_bytes()).hexdigest()!=h]
    regs={}
    for n in ('r1','r2','r3','r4','r5'):
        f=B/'output'/('evidence-'+n+'.tsv')
        if f.is_file(): regs[n]=sum(1 for _ in f.read_text().splitlines()[1:])
    inv=json.loads((B/'output/r5/charset-collation-inventory.json').read_text())
    after=dict(entries=entries,branches=branches,citation=dict(levels),status=dict(status),
               runs=len(runs),steps=sum(len(r.get('steps') or []) for r in runs.values()),
               registries=regs,baseline_files=len(baseline),baseline_changed=changed,
               unique_refs=len(refs),behavior_refs=len(brefs),criteria_refs=len(crit),
               rule_source_behavior=auto,charsets=len(inv['charsets']),collations=len(inv['collations']))
    (B/'output/r5/audit-before-after.json').write_text(json.dumps({'before':before,'after':after},ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(after,ensure_ascii=False))
if __name__=='__main__': main()
