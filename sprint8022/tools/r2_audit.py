"""Write R2 audit before/after snapshot (read-only over records)."""
import json,hashlib,collections
from pathlib import Path
B=Path(__file__).resolve().parents[1]
R=B/'output/r2'
def main():
    before=json.loads((R/'inputs/summary.json').read_text())
    runs={str(p.relative_to(B)):json.loads(p.read_text()) for p in (B/'work/evidence').rglob('*.json')}
    levels=collections.Counter(); status=collections.Counter()
    for line in (B/'output/branches.jsonl').read_text().splitlines():
        d=json.loads(line)
        for b in d['branches']:
            levels[b.get('citation')]+=1; status[b.get('status')]+=1
    baseline={line.split('\t')[1]:line.split('\t')[0] for line in (B/'output/evidence-baseline.tsv').read_text().splitlines()}
    changed=[p for p,h in baseline.items() if not (B/p).is_file() or hashlib.sha256((B/p).read_bytes()).hexdigest()!=h]
    claim=json.loads((R/'claim-review-summary.json').read_text())
    after=dict(entries=258,branches=sum(levels.values()),citation=dict(levels),status=dict(status),
               runs=len(runs),steps=sum(len(r.get('steps') or []) for r in runs.values()),
               versions=dict(collections.Counter(r.get('server',{}).get('version') for r in runs.values())),
               builds=dict(collections.Counter(r.get('server',{}).get('mysqld_sha256') for r in runs.values())),
               baseline_changed=changed,baseline_files=len(baseline),
               r1_new_runs=sum(1 for p in runs if p.startswith('work/evidence/R1/')),
               r2_new_runs=sum(1 for p in runs if p.startswith('work/evidence/R2/')),
               review=claim)
    (R/'audit-before-after.json').write_text(json.dumps({'before':before,'after':after},ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'runs':after['runs'],'steps':after['steps'],'citation':after['citation'],'baseline_changed':changed},ensure_ascii=False))
if __name__=='__main__': main()
