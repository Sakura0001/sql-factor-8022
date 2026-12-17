"""Validate R4 fact-level BINARY/VARBINARY factor table."""
import csv,json
from pathlib import Path
B=Path(__file__).resolve().parents[1]
def refs(text):
    out=[]
    for part in (text or '').replace(';',',').split(','):
        part=part.strip()
        if not part or part=='无': continue
        if '#' not in part: raise SystemExit('bad ref '+part)
        run,seqs=part.rsplit('#',1)
        for seq in seqs.split(','):
            if seq: out.append((run,int(seq)))
    return out
def main():
    rows=list(csv.DictReader((B/'output/r4/binary-varbinary-factors.tsv').open(),delimiter='\t'))
    by={}
    for line in (B/'output/branches.jsonl').read_text().splitlines():
        d=json.loads(line)
        for b in d['branches']: by[b['branch_id']]=b
    cache={}
    for r in rows:
        bids=[x for x in (r.get('branch_ids') or '').split(';') if x and x not in ('无','-')]
        for bid in bids:
            b=by.get(bid)
            if not b: raise SystemExit('missing branch '+bid)
            if r.get('branch_citation') not in (b.get('citation'),'无'):
                raise SystemExit('branch citation mismatch '+r['factor_id']+' '+bid)
        if r.get('fact_citation') not in ('behavior','observed','candidate'):
            raise SystemExit('bad fact_citation '+r['factor_id'])
        crit=refs(r.get('criteria_refs'))
        obs=refs(r.get('observation_refs'))
        if r['fact_citation']=='behavior' and not crit:
            raise SystemExit('behavior fact without criteria '+r['factor_id'])
        for run,seq in crit:
            if run not in cache: cache[run]=json.loads((B/run).read_text())
            s=next((x for x in cache[run]['steps'] if x.get('seq')==seq),None)
            if not s: raise SystemExit('missing criterion step '+run+'#'+str(seq))
            if not ((s.get('expect_errno') is not None or s.get('expect_rows') is not None)
                    and s.get('errno_ok') is not False and s.get('rows_ok') is not False):
                raise SystemExit('criterion not explicit/matched '+run+'#'+str(seq))
        for run,seq in obs:
            if run not in cache: cache[run]=json.loads((B/run).read_text())
            if not any(x.get('seq')==seq for x in cache[run]['steps']):
                raise SystemExit('missing observation step '+run+'#'+str(seq))
        if not r.get('measured'): raise SystemExit('measured missing '+r['factor_id'])
    # the five original candidates and the eight original behavior rows must be covered
    ids={r['factor_id'] for r in rows}
    for x in ('B07','B15','B16a','B16b','V11','V16a','V16b'):
        if x not in ids: raise SystemExit('missing candidate fact '+x)
        row=next(r for r in rows if r['factor_id']==x)
        if row['fact_citation']!='behavior' or not row['criteria_refs']:
            raise SystemExit('candidate fact not supported '+x)
    diffs=list(csv.DictReader((B/'output/r4/binary-factor-differences.tsv').open(),delimiter='\t'))
    if len(diffs)<8: raise SystemExit('differences rows')
    for x in ('B01','B03','B08','B09','V01','V07','V08','V09'):
        if not any(d['factor_id']==x for d in diffs): raise SystemExit('difference missing '+x)
    if (B/'output/r3/binary-varbinary-factors.tsv').read_text()!=(B/'output/r4/binary-varbinary-factors.tsv').read_text():
        raise SystemExit('R3/R4 factor tables differ')
    print(json.dumps({'rows':len(rows),'behavior_facts':sum(1 for r in rows if r['fact_citation']=='behavior'),
                      'observed_facts':sum(1 for r in rows if r['fact_citation']=='observed'),
                      'difference_rows':len(diffs),'status':'PASS'},ensure_ascii=False))
if __name__=='__main__': main()
