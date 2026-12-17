"""Negative tests for R4 scenario/source-summary checks (no DB needed)."""
import copy,json,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'tools'))
import r4_scenario_checks as chk

def must_fail(fn,msg):
    try:
        fn()
    except SystemExit:
        return
    raise SystemExit('FAIL: not rejected: '+msg)

def main():
    src=json.loads((B/'output/r3/scenarios.json').read_text())
    scs={s['id']:s for s in src['scenarios']}
    ev2=json.loads((B/scs['S2']['run']).read_text())
    bad=copy.deepcopy(scs['S2'])
    for x in bad['steps']:
        if x['label']=='assert.t_rows': x['sql']=x['sql'].replace('ORDER BY a','ORDER BY a DESC',1)
    must_fail(lambda: chk.validate_against_evidence(bad,ev2),'SQL changed but expected unchanged')
    old='唯一索引三成员 HEX 61/6100/6120、OCTET_LENGTH 1/2/2 均可共存；重复写入 HEX 61 报 1062。'
    bad_summary=scs['S1']['result_summary'].replace(old,'唯一索引下 a、a\\0、a 可共存。')
    must_fail(lambda: chk.validate_s1_summary(bad_summary),'summary lost trailing space')
    # sanity: original passes
    chk.validate_against_evidence(scs['S2'],ev2)
    chk.validate_s1_summary(scs['S1']['result_summary'])
    print('PASS: SQL-changed/old-expectation and summary-space-loss negatives are rejected')
if __name__=='__main__': main()
