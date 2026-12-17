"""R5 validation: all 41 BINARY/VARBINARY facts retrievable by factor id."""
import csv,json,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B))
import lookup
def need(x,why):
    if not x: raise SystemExit('FAIL: '+why)
def main():
    table=list(csv.DictReader((B/'output/r4/binary-varbinary-factors.tsv').open(),delimiter='\t'))
    need(len(table)==41,'factor rows')
    by_branch={}
    for line in (B/'output/branches.jsonl').read_text().splitlines():
        d=json.loads(line)
        for b in d['branches']: by_branch[b['branch_id']]=b
    allq=lookup.query(factor='all')
    need(allq['factor_count']==41,'factor all count')
    behavior=0; observed=0
    for row in table:
        fid=row['factor_id']; q=lookup.query(factor=fid)
        need(q.get('factor_id')==fid,f'lookup factor {fid}')
        for k in ('conditions','candidate_sql','observed_result','fact_citation','criteria_refs'):
            need(k in q and q[k] not in (None,''),f'field {k} {fid}')
        if row['fact_citation']=='behavior':
            behavior+=1
            need(q['criteria_steps'],f'behavior criteria steps {fid}')
            for s in q['criteria_steps']:
                need(s.get('expect_errno') is not None or s.get('expect_rows') is not None,f'explicit {fid}')
                need(s.get('errno_ok') is not False and s.get('rows_ok') is not False,f'match flags {fid}')
                if s.get('expect_errno') is not None: need(s.get('errno')==s.get('expect_errno'),f'errno {fid}')
                if s.get('expect_rows') is not None: need(s.get('rows')==s.get('expect_rows'),f'rows {fid}')
        else:
            observed+=1
            need(not q['criteria_refs'],f'observed has criteria {fid}')
        need('observation_steps' not in q,f'default factor should be short {fid}')
        qp=lookup.query(factor=fid,proof=True)
        need('observation_steps' in qp,f'proof factor expands {fid}')
    need(behavior==22 and observed==19,f'fact counts {behavior}/{observed}')
    # independent fact criteria are not in the associated branch criteria for the five reported rows
    indep=[]
    for row in table:
        if row['factor_id'] not in ('B01','B09b','V01c','V08a','V08b'): continue
        q=lookup.query(factor=row['factor_id'])
        refs={(s['run'],s['seq']) for s in q['criteria_steps']}
        branch_crit=set()
        for bid in (row['branch_ids'] or '').split(';'):
            b=by_branch.get(bid)
            if b:
                for x in (b.get('claim_review') or {}).get('criteria_steps') or []:
                    branch_crit.add((x['run'],x['seq']))
        need(refs and not (refs & branch_crit),f'independent criteria {row["factor_id"]}')
        indep.append(row['factor_id'])
    # V08b must point at v4, not vu
    v8=lookup.query(factor='V08b')
    need(len(v8['criteria_steps'])==1 and 'FROM v4' in v8['criteria_steps'][0]['sql'] and 'FROM vu' not in v8['criteria_steps'][0]['sql'],'V08b v4 object')
    # check cluster counts from table
    b01=lookup.query(factor='B01'); need(b01['factor_id']=='B01' and b01['criteria_steps'],'B01')
    msg={'status':'PASS','rows':len(table),'behavior_facts':behavior,'observed_facts':observed,
         'independent_fact_criteria':indep,'v08b_object':'v4','short_default':'criteria steps only; --proof adds observation steps'}
    (B/'output/r5/factor-check.txt').write_text(json.dumps(msg,ensure_ascii=False)+'\n')
    print(json.dumps(msg,ensure_ascii=False))
if __name__=='__main__': main()
