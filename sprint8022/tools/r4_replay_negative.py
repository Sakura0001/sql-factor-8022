"""Negative tests for R4 replay guard/validator, using temporary copies only."""
import copy,json,sys,tempfile
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'tools'))
import r4_replay as replay

def must_fail(fn,msg):
    try:
        fn()
    except Exception:
        return
    raise SystemExit('FAIL: not rejected: '+msg)

def main():
    src=json.loads((B/'output/r4/inputs/r3-scenarios-snapshot.json').read_text())
    sc=next(s for s in src['scenarios'] if s['id']=='S1')
    ev=json.loads((B/'work/evidence/R4/replay/S1.json').read_text())
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'existing.json'; p.write_text('{}')
        must_fail(lambda: replay.ensure_new_output(p),'overwrite guard')
    good=copy.deepcopy(ev)
    replay.validate_run(sc,good)
    missing=copy.deepcopy(ev); missing['steps']=missing['steps'][:-1]
    must_fail(lambda: replay.validate_run(sc,missing),'incomplete run')
    bad=copy.deepcopy(ev); bad['steps'][0]['sql']='SELECT 1'
    must_fail(lambda: replay.validate_run(sc,bad),'SQL mismatch')
    bad=copy.deepcopy(ev); bad['steps'][0]['errno_ok']=False
    must_fail(lambda: replay.validate_run(sc,bad),'probe mismatch flag')
    # expected rows change in the source snapshot but not the run
    badsc=copy.deepcopy(sc); badsc['steps'][0]['expect_errno']=999
    must_fail(lambda: replay.validate_run(badsc,ev),'expected errno mismatch')
    print('PASS: overwrite refusal, incomplete run, SQL mismatch, flag mismatch and expectation mismatch are rejected')
if __name__=='__main__': main()
