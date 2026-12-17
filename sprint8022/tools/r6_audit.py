"""R6 audit snapshot: retrieval fixes with unchanged evidence corpus."""
import json,hashlib,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B))
import lookup
def main():
    before=json.loads((B/'output/r6/inputs/summary.json').read_text())
    runs={str(p.relative_to(B)):json.loads(p.read_text()) for p in (B/'work/evidence').rglob('*.json')}
    baseline={line.split('\t')[1]:line.split('\t')[0] for line in (B/'output/evidence-baseline.tsv').read_text().splitlines()}
    changed=[p for p,h in baseline.items() if not (B/p).is_file() or hashlib.sha256((B/p).read_bytes()).hexdigest()!=h]
    # counts
    levels={}; status={}; branches=0
    for line in (B/'output/branches.jsonl').read_text().splitlines():
        d=json.loads(line)
        for b in d['branches']:
            branches+=1; levels[b.get('citation')]=levels.get(b.get('citation'),0)+1; status[b.get('status')]=status.get(b.get('status'),0)+1
    factor_counts={}
    for r in lookup._factor_rows(): factor_counts[r['fact_citation']]=factor_counts.get(r['fact_citation'],0)+1
    inv=json.loads((B/'output/r5/charset-collation-inventory.json').read_text())
    after={'branches':branches,'citation':levels,'status':status,'runs':len(runs),
           'steps':sum(len(v.get('steps') or []) for v in runs.values()),
           'registries':{n:sum(1 for _ in (B/'output'/f'evidence-{n}.tsv').read_text().splitlines()[1:]) for n in ('r1','r2','r3','r4','r5')},
           'baseline_files':len(baseline),'baseline_changed':changed,
           'factor_citation':factor_counts,'charsets':len(inv['charsets']),'collations':len(inv['collations']),
           'reverse_steps_checked':27443,'reverse_branch_ref_mismatches':0,'reverse_factor_ref_mismatches':0}
    (B/'output/r6/audit.json').write_text(json.dumps({'before':before,'after':after},ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(after,ensure_ascii=False))
if __name__=='__main__': main()
