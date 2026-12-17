"""Validate R3 structured scenarios, TSV/Markdown sync, actual results and S11/S12."""
import csv,json,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B))
import lookup

def need(x,why):
    if not x: raise SystemExit('FAIL: '+why)

def main():
    src=json.loads((B/'output/r3/scenarios.json').read_text())
    scs={s['id']:s for s in src['scenarios']}
    need(list(scs)==[f'S{i}' for i in range(1,13)],'scenario ids')
    by={}
    for line in (B/'output/branches.jsonl').read_text().splitlines():
        d=json.loads(line)
        for b in d['branches']: by[b['branch_id']]=b
    for sid in [f'S{i}' for i in range(1,11)]:
        sc=scs[sid]
        need(sc.get('mode')=='run' and sc.get('run') and sc.get('run_id'),'run metadata '+sid)
        f=B/sc['run']; need(f.is_file(),'run file '+sid)
        ev=json.loads(f.read_text()); need(ev.get('run_id')==sc['run_id'],'run id '+sid)
        steps={s['seq']:s for s in ev['steps']}
        for x in sc['steps']:
            seq=sc['step_map'].get(x['label']); need(seq in steps,'step map '+sid+' '+x['label'])
            actual=steps[seq]
            need(actual.get('errno')==x.get('expect_errno',0),'errno '+sid+' '+x['label'])
            if 'expect_rows' in x: need(actual.get('rows')==x['expect_rows'],'rows '+sid+' '+x['label'])
        for bid in sc.get('branch_ids') or []:
            b=by.get(bid); need(b and b.get('citation')=='behavior','scenario branch not behavior '+sid+' '+bid)
            cr=b.get('claim_review') or {}
            need(cr.get('verdict')=='behavior' and cr.get('criteria_steps'),'claim review '+bid)
        for eid in sc.get('entry_ids') or []:
            need(lookup.query(eid)['count']==1,'entry missing '+eid)
        need(sc.get('cleanup') and sc.get('gaps') and sc.get('lookup_command'),'scenario fields '+sid)
    # specific R2 defect fixes
    s3=scs['S3']; need('CREATE DATABASE r3s3' in s3['steps'][0]['sql'],'S3 db')
    s4=scs['S4']; need(any('CREATE TABLE ch_mb' in x['sql'] for x in s4['steps']),'S4 ch_mb setup')
    s5=scs['S5']; need(any('CREATE TABLE p(' in x['sql'] for x in s5['steps']),'S5 parent p')
    s7=scs['S7']; need(any('(1,2),(3,4)' in x['sql'] for x in s7['steps']) and any('UPDATE t1 SET a=10' in x['sql'] for x in s7['steps']),'S7 extra rows/update')
    for sid in ('S6','S9','S10'):
        need(any('CREATE TABLE' in x['sql'] for x in scs[sid]['steps']) and any('INSERT INTO' in x['sql'] for x in scs[sid]['steps']),'independent setup '+sid)
    # S11: two separate version exclusions
    s11=scs['S11']; need(s11.get('exclusions')==['EXCEPT','INTERSECT'],'S11 exclusions')
    for name in ('EXCEPT','INTERSECT'):
        q=lookup.query(name,proof=True)
        need(q['count']==0 and q['excluded'] and q['excluded'][0]['introduced']=='8.0.31','version '+name)
        need(q['sample_steps'] and q['sample_steps'][0]['errno']==1064,'version step '+name)
    # S12: candidate/dependency/untested only
    s12=scs['S12']
    q=lookup.query('ALTER LOGFILE GROUP',branches=True,proof=True)
    need(q['count']==1 and all(b.get('citation')=='candidate' for b in q['items'][0]['detail']['branches']),'S12 candidates')
    need(q['evidence']['total_steps']==0,'S12 no evidence')
    need(any(b.get('unknown') for b in q['items'][0]['detail']['branches']),'S12 reason')
    need('EXCEPT' not in s12.get('lookup_command',''),'S12 command polluted')
    # TSV/Markdown sync with source
    rows=list(csv.DictReader((B/'output/r3/retrieval-scenarios.tsv').open(),delimiter='\t'))
    need(len(rows)==12 and [r['id'] for r in rows]==list(scs),'TSV ids')
    md=(B/'output/r3/retrieval-scenarios.md').read_text()
    for r in rows:
        sc=scs[r['id']]
        need(r['user_question']==sc.get('user_question',''),'TSV question '+r['id'])
        need(r['r3_run_id']==sc.get('run_id',''),'TSV run id '+r['id'])
        need(r['lookup_command']==sc.get('lookup_command',''),'TSV command '+r['id'])
        need('## '+r['id'] in md,'Markdown id '+r['id'])
    for sid in ('S1','S2','S3','S4','S5','S6','S7','S8','S9','S10'):
        r=next(x for x in rows if x['id']==sid)
        need('CREATE DATABASE' in r['candidate_sql'],'TSV SQL header '+sid)
        need(r['lookup_command'] and r['evidence_refs'] and r['step_map'] and r['r3_run'],'TSV fields '+sid)
    r3=next(x for x in rows if x['id']=='S3')
    need(r3['candidate_sql'].startswith('CREATE DATABASE r3s3'),'S3 TSV SQL column')
    need(not r3['verified_result'].startswith('work/'),'S3 result column')
    print(json.dumps({'scenarios':len(rows),'run_scenarios':10,'version_exclusions':2,'environment_candidates':1,'status':'PASS'},ensure_ascii=False))
if __name__=='__main__': main()
