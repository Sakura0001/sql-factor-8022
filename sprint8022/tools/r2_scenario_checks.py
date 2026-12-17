"""Executable checks for output/r2/retrieval-scenarios.tsv."""
import csv,json,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B))
import lookup

def need(x,why):
    if not x: raise SystemExit('FAIL: '+why)
def main():
    rows=list(csv.DictReader(open(B/'output/r2/retrieval-scenarios.tsv'),delimiter='\t'))
    need(len(rows)>=10,'at least 10 scenarios')
    by={}
    for line in (B/'output/branches.jsonl').read_text().splitlines():
        d=json.loads(line)
        for b in d['branches']: by[b['branch_id']]=b
    checked=0
    for r in rows:
        for eid in r['entry_ids'].split(';'):
            if eid.startswith('EXCEPT') or eid.startswith('INTERSECT'): continue
            need(lookup.query(eid)['count']==1,'entry missing '+eid)
        bids=[b for b in r['branch_ids'].split(';') if b!='-']
        if r['id']=='S11':
            q=lookup.query('EXCEPT',proof=True)
            need(q['excluded'] and q['excluded'][0]['introduced']=='8.0.31' and q['sample_steps'][0]['errno']==1064,'EXCEPT exclusion')
            continue
        if r['id']=='S12':
            q=lookup.query('ALTER LOGFILE GROUP',branches=True)
            need(q['count']==1 and all(b.get('citation')=='candidate' for b in q['items'][0]['detail']['branches']),'NDB candidate')
            continue
        need(bids,'no branches for '+r['id'])
        for bid in bids:
            b=by.get(bid)
            need(b is not None,'branch missing '+bid)
            need(b.get('citation')=='behavior','scenario branch not behavior '+bid)
            cr=b.get('claim_review') or {}
            need(cr.get('verdict')=='behavior' and cr.get('target_facts') and cr.get('target_steps') and cr.get('criteria_steps'),'claim review missing '+bid)
            cited={(e['run'],seq) for e in b.get('evidence') or [] for seq in e.get('seq') or []}
            for x in cr.get('criteria_steps') or []:
                key=(x['run'],x['seq'])
                need(key in cited,'criterion not cited '+bid+str(key))
                run=json.loads((B/x['run']).read_text())
                s=next((z for z in run['steps'] if z['seq']==x['seq']),None)
                need(s is not None,'criterion missing '+bid)
                need((s.get('expect_errno') is not None or s.get('expect_rows') is not None) and s.get('errno_ok') is not False and s.get('rows_ok') is not False,'criterion invalid '+bid+str(key))
        refs=[x for x in r['evidence_refs'].split(',') if x]
        for ref in refs:
            run,seq=ref.rsplit('#',1)
            f=B/run
            need(f.is_file(),'scenario evidence missing '+run)
            d=json.loads(f.read_text())
            s=next((z for z in d['steps'] if z['seq']==int(seq)),None)
            need(s is not None,'scenario evidence seq missing '+ref)
            need((s.get('expect_errno') is not None or s.get('expect_rows') is not None) and s.get('errno_ok') is not False and s.get('rows_ok') is not False,'scenario evidence not explicit '+ref)
        for k in ('candidate_sql','applicable_conditions','verified_result','gaps','variation_directions'):
            need(r.get(k),'scenario missing '+k+' '+r['id'])
        checked+=1
    print(json.dumps({'scenarios':len(rows),'checked_executable':checked,'status':'PASS'},ensure_ascii=False))
if __name__=='__main__': main()
