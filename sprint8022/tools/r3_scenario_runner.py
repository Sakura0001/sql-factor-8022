"""Run S1-S10 structured scenarios on fresh isolated MySQL 8.0.22 instances."""
import json,subprocess,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
SRC=B/'output/r3/scenarios.json'
SPEC=B/'work/specs/R3/scenarios'
OUT=B/'work/evidence/R3/scenarios'

def main():
    SPEC.mkdir(parents=True,exist_ok=True); OUT.mkdir(parents=True,exist_ok=True)
    data=json.loads(SRC.read_text()); failed=[]
    for sc in data['scenarios']:
        if sc.get('mode')!='run':
            continue
        sid=sc['id']
        spec={'label':f'R3 scenario {sid}: {sc.get("user_question","")[:120]}',
              'connect':{'autocommit':True},'steps':sc['steps']}
        sp=SPEC/(sid+'.spec.json'); sp.write_text(json.dumps(spec,ensure_ascii=False,indent=1))
        outp=OUT/(sid+'.json')
        p=subprocess.run([sys.executable,'-B','tools/probe.py',str(sp),'--out',str(outp),'--quiet'],
                         cwd=B,capture_output=True,text=True,timeout=300)
        ev=json.loads(outp.read_text()) if outp.is_file() else {}
        bad=[x for x in ev.get('steps',[]) if x.get('sql') and (x.get('errno_ok') is False or x.get('rows_ok') is False)]
        if p.returncode!=0 or ev.get('aborted') or bad:
            failed.append((sid,p.returncode,(p.stdout+p.stderr)[-500:]))
            print('FAIL',sid,p.returncode,'bad_steps',len(bad),'aborted',ev.get('aborted'))
            continue
        seq={s['label']:s['seq'] for s in ev['steps']}
        sc['run']=str(outp.relative_to(B)); sc['run_id']=ev['run_id']; sc['step_map']=seq
        print('OK',sid,ev['run_id'],'steps',len(ev['steps']))
    SRC.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if failed:
        raise SystemExit('scenario failures: '+str([x[0] for x in failed]))
    print(json.dumps({'scenarios_run':sum(1 for s in data['scenarios'] if s.get('mode')=='run')},ensure_ascii=False))

if __name__=='__main__': main()
