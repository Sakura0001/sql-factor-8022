"""Safe R4 replay of the sealed R3 S1-S10 snapshot.

Output is written only to work/evidence/R4/replay (new directory). Existing outputs
are refused rather than overwritten. Every source step is checked against the
recorded result (SQL, errno, expected rows, explicit-match flags and completeness).
"""
import hashlib,json,subprocess,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
SNAP=B/'output/r4/inputs/r3-scenarios-snapshot.json'
OUT=B/'work/evidence/R4/replay'
SPEC=B/'work/specs/R4/replay'
QUALIFIED_BUILD='e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c'

def ensure_new_output(path):
    if path.exists():
        raise FileExistsError('refusing to overwrite '+str(path))
    return path

def validate_run(sc, ev):
    if ev.get('aborted') or ev.get('server_died'):
        raise ValueError('run aborted or server died '+sc['id'])
    srv=ev.get('server') or {}
    if srv.get('version')!='8.0.22' or srv.get('mysqld_sha256')!=QUALIFIED_BUILD:
        raise ValueError('wrong server/build '+sc['id'])
    steps=ev.get('steps') or []
    if len(steps)!=len(sc['steps']):
        raise ValueError('step count %d != %d for %s'%(len(steps),len(sc['steps']),sc['id']))
    for i,(x,s) in enumerate(zip(sc['steps'],steps),1):
        if s.get('seq')!=i or s.get('sql')!=x['sql']:
            raise ValueError('SQL/sequence mismatch %s #%d'%(sc['id'],i))
        if s.get('errno')!=x.get('expect_errno',0):
            raise ValueError('errno mismatch %s #%d'%(sc['id'],i))
        if 'expect_rows' in x and s.get('rows')!=x['expect_rows']:
            raise ValueError('rows mismatch %s #%d'%(sc['id'],i))
        if s.get('errno_ok') is False or s.get('rows_ok') is False:
            raise ValueError('probe mismatch flag %s #%d'%(sc['id'],i))
    return True

def main():
    snapshot=SNAP.read_bytes()
    src=json.loads(snapshot)
    scs=[s for s in src['scenarios'] if s.get('mode')=='run']
    if [s['id'] for s in scs]!=[f'S{i}' for i in range(1,11)]:
        raise SystemExit('snapshot is not S1-S10 run scenarios')
    OUT.mkdir(parents=True,exist_ok=True); SPEC.mkdir(parents=True,exist_ok=True)
    results={'snapshot':str(SNAP.relative_to(B)),'snapshot_sha256':hashlib.sha256(snapshot).hexdigest(),
             'scenarios':{},'all_ok':False}
    for sc in scs:
        out=ensure_new_output(OUT/(sc['id']+'.json'))
        spec={'label':'R4 replay '+sc['id'],'connect':{'autocommit':False},'steps':sc['steps']}
        sp=SPEC/(sc['id']+'.spec.json'); sp.write_text(json.dumps(spec,ensure_ascii=False,indent=1))
        p=subprocess.run([sys.executable,'-B','tools/probe.py',str(sp),'--out',str(out),'--quiet'],
                         cwd=B,capture_output=True,text=True,timeout=300)
        if not out.is_file():
            raise SystemExit('output not written '+str(out)+' '+(p.stdout+p.stderr)[-300:])
        ev=json.loads(out.read_text())
        validate_run(sc,ev)
        results['scenarios'][sc['id']]={'run':str(out.relative_to(B)),'run_id':ev.get('run_id'),'steps':len(ev['steps'])}
        print('OK',sc['id'],ev.get('run_id'),len(ev['steps']))
    results['all_ok']=True
    (B/'output/r4/replay-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'scenarios':len(scs),'all_ok':True},ensure_ascii=False))
if __name__=='__main__': main()
