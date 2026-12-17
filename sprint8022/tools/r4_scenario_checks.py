"""R4 checks: scenario source SQL must equal actual run SQL, results must match, S1 summary fixed."""
import csv,json,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B))
import lookup

def need(x,why):
    if not x: raise SystemExit('FAIL: '+why)

def validate_against_evidence(sc,ev):
    need(ev.get('run_id')==sc.get('run_id'),'run id '+sc['id'])
    steps={s['seq']:s for s in ev.get('steps',[])}
    for x in sc.get('steps',[]):
        seq=sc.get('step_map',{}).get(x['label'])
        need(seq in steps,'step map '+sc['id']+' '+x['label'])
        s=steps[seq]
        need(s.get('sql')==x['sql'],'source SQL differs from evidence '+sc['id']+' '+x['label'])
        need(s.get('errno')==x.get('expect_errno',0),'errno '+sc['id']+' '+x['label'])
        if 'expect_rows' in x:
            need(s.get('rows')==x['expect_rows'],'rows '+sc['id']+' '+x['label'])
        need(s.get('errno_ok') is not False and s.get('rows_ok') is not False,'probe mismatch flag '+sc['id']+' '+x['label'])

def validate_s1_summary(summary):
    need('HEX 61/6100/6120' in summary,'S1 summary must show three HEX values')
    need('OCTET_LENGTH 1/2/2' in summary,'S1 summary must show lengths')
    need('重复写入 HEX 61 报 1062' in summary,'S1 summary must show duplicate 61/1062')
    need('a、a\\0、a 可共存' not in summary,'S1 summary must not lose the trailing space')

def main():
    src=json.loads((B/'output/r3/scenarios.json').read_text())
    scs={s['id']:s for s in src['scenarios']}
    by={}
    for line in (B/'output/branches.jsonl').read_text().splitlines():
        d=json.loads(line)
        for b in d['branches']: by[b['branch_id']]=b
    for i in range(1,11):
        sid=f'S{i}'; sc=scs[sid]
        f=B/sc['run']; need(f.is_file(),'run file '+sid)
        validate_against_evidence(sc,json.loads(f.read_text()))
        need(sc.get('result_summary') and not sc['result_summary'].startswith('work/'),'summary '+sid)
        for bid in sc.get('branch_ids') or []:
            need(by.get(bid) and by[bid].get('citation')=='behavior','scenario branch '+sid+' '+bid)
        for eid in sc.get('entry_ids') or []:
            need(lookup.query(eid)['count']==1,'entry '+eid)
        assertions=[x for x in sc['steps'] if 'expect_rows' in x]
        need(assertions,'no row assertion '+sid)
    validate_s1_summary(scs['S1']['result_summary'])
    s1=scs['S1']
    vu=[x for x in s1['steps'] if 'FROM vu ORDER BY a' in x['sql']]
    need(vu and vu[0].get('expect_rows')==[['61',1],['6100',2],['6120',2]],'S1 vu readback')
    dup=[x for x in s1['steps'] if 'INSERT INTO vu' in x['sql'] and x.get('expect_errno')==1062]
    need(dup,'S1 duplicate 1062')
    # S11/S12 and TSV/MD sync are rechecked by the R3 scenario checker; this script adds SQL/summary checks.
    rows=list(csv.DictReader((B/'output/r3/retrieval-scenarios.tsv').open(),delimiter='\t'))
    need(len(rows)==12,'TSV rows')
    s1row=next(r for r in rows if r['id']=='S1')
    need('HEX 61/6100/6120' in s1row['verified_result'] and '1062' in s1row['verified_result'],'TSV S1 summary')
    need('HEX 61/6100/6120' in (B/'output/r3/retrieval-scenarios.md').read_text(),'MD S1 summary')
    print(json.dumps({'status':'PASS','scenarios':12,'sql_evidence_equal':10,'s1_summary':'fixed'},ensure_ascii=False))
if __name__=='__main__': main()
