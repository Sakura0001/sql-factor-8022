"""R5 negative/unknown checks for charset, collation and factor retrieval."""
import sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B))
import lookup
def need(x,why):
    if not x: raise SystemExit('FAIL: '+why)
def main():
    for q in ('zzz_no_such_charset','zzz_no_such_collation'):
        r=lookup.query(q,search=True)
        need(r['count']==0 and r['items']==[] and not any(i.get('kind') in ('charset','collation') for i in r['items']),f'unknown {q}')
    f=lookup.query(factor='ZZZ_NO_SUCH_FACTOR')
    need(f.get('error')=='factor not found' and 'criteria_steps' not in f,'unknown factor')
    # observed fact must not have criteria steps or auto-upgrade
    import csv
    rows={r['factor_id']:r for r in csv.DictReader(open(B/'output/r4/binary-varbinary-factors.tsv'),delimiter='\t')}
    obs=next(fid for fid,r in rows.items() if r['fact_citation']=='observed')
    q=lookup.query(factor=obs)
    need(q['fact_citation']=='observed' and not q['criteria_steps'],'observed not upgraded '+obs)
    print('PASS: unknown charset/collation/factor return explicit misses; observed facts stay observed')
if __name__=='__main__': main()
