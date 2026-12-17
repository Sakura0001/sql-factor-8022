"""Negative tests for R3 scenario validation: wrong column, missing setup, wrong row count."""
import copy,json,subprocess,sys,tempfile
from pathlib import Path
B=Path(__file__).resolve().parents[1]

def run_spec(spec):
    with tempfile.TemporaryDirectory(prefix='r3scen-') as td:
        sp=Path(td)/'spec.json'; out=Path(td)/'out.json'
        sp.write_text(json.dumps(spec,ensure_ascii=False))
        p=subprocess.run([sys.executable,'-B','tools/probe.py',str(sp),'--out',str(out),'--quiet'],
                         cwd=B,capture_output=True,text=True,timeout=180)
        try:
            ev=json.loads(out.read_text())
        except Exception:
            ev={}
        bad=[x for x in ev.get('steps',[]) if x.get('sql') and (x.get('errno_ok') is False or x.get('rows_ok') is False)]
        return p.returncode,(p.stdout+p.stderr).strip().splitlines()[-1:],len(bad),ev.get('aborted')

def main():
    src=json.loads((B/'output/r3/scenarios.json').read_text())
    sc={s['id']:s for s in src['scenarios']}
    cases=[]
    # wrong column: use a non-existent column, keep the old expected rows
    s=copy.deepcopy(sc['S1'])
    for x in s['steps']:
        if x['label']=='assert.b4_compare': x['sql']=x['sql'].replace('HEX(a)','HEX(no_such_col)',1)
    cases.append(('wrong_column',s))
    # missing setup: drop CREATE TABLE t from S2
    s=copy.deepcopy(sc['S2'])
    s['steps']=[x for x in s['steps'] if x['label']!='setup.t']
    cases.append(('missing_setup',s))
    # wrong expected row count: remove one expected row from S2 assertion
    s=copy.deepcopy(sc['S2'])
    for x in s['steps']:
        if x['label']=='assert.t_rows': x['expect_rows']=x['expect_rows'][:-1]
    cases.append(('wrong_row_count',s))
    all_rejected=True
    for name,s in cases:
        spec={'label':'R3 negative '+name,'connect':{'autocommit':True},'steps':s['steps']}
        rc,last,bad,aborted=run_spec(spec)
        print(name,'probe_exit',rc,'mismatched_steps',bad,'aborted',aborted,last)
        valid = bad>0
        if not valid:
            print('NOT A VALID REJECTION (environment/abort rather than expectation mismatch):',name,last)
        all_rejected = all_rejected and valid
    if not all_rejected: raise SystemExit('scenario negative test was not rejected')
    print('PASS: wrong column, missing setup and wrong row count are rejected')
    return 0
if __name__=='__main__': sys.exit(main())
