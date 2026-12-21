"""W02A checks: build/verify/negative/W00 + lookup smoke; real exit codes."""
import json, subprocess, sys, datetime
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]; LOG=W/'logs'; LOG.mkdir(parents=True,exist_ok=True)
def run(cid,args,cwd=ROOT):
    p=subprocess.run([sys.executable,'-B',*args] if args[0].endswith('.py') else args,cwd=cwd,capture_output=True,text=True,timeout=900)
    return {'id':cid,'command':' '.join(args),'cwd':'project root','exit_code':p.returncode,'stdout_tail':p.stdout.strip()[-1200:],'stderr_tail':p.stderr.strip()[-600:]}
cmds=[]
for cid,args in [('build',['breadth-work/w02a/tools/build_w02a.py']),('verify',['breadth-work/w02a/tools/verify_w02a.py']),('negative',['breadth-work/w02a/tools/negative_w02a.py']),('w00_verify',['breadth-8022/verify.py']),('w00_ui',['node','breadth-8022/tools/test-ui.js']),('frozen',['reviews/phase2-8022/check_frozen.py']),('source_census',['reviews/breadth-8022/W01/check_source.py'])]: cmds.append(run(cid,args))
smoke=[]
cases=[('stats',['--stats']),('create_table',['--statement','CREATE TABLE']),('alter_table',['--statement','ALTER TABLE']),('create_function',['--name','CREATE FUNCTION']),('drop_function',['--name','DROP FUNCTION']),('create_schema',['--name','CREATE SCHEMA']),('truncate',['--name','TRUNCATE']),('create_trigger',['--name','CREATE TRIGGER']),('branch',['--branch','15.1-CREATE-TABLE#as-select']),('section',['--section','15.1.20.10']),('node',['--node','create-function']),('clause',['--clause','ALGORITHM']),('option',['--option','AUTOEXTEND_SIZE']),('status',['--status','version_excluded']),('environment',['--environment','ndb']),('unknown',['--name','NOT_A_REAL_DDL']),('gaps',['--gaps']),('syntax_choices',['--syntax-choices'])]
for cid,args in cases:
    p=subprocess.run([sys.executable,'-B','breadth-work/w02a/tools/lookup_w02a.py']+args,cwd=ROOT,capture_output=True,text=True,timeout=180)
    try: d=json.loads(p.stdout)
    except Exception: d={}
    t=d.get('topics') if isinstance(d.get('topics'),list) else []
    smoke.append({'id':cid,'args':args,'exit_code':p.returncode,'count':d.get('count'),'unknown':d.get('unknown'),'topics':[(x.get('id') if isinstance(x,dict) else x) for x in t][:8],'branches':len(d.get('branches',[])) if isinstance(d.get('branches'),list) else None,'branch_count':(t[0].get('branch_count') if t and isinstance(t[0],dict) else None)})
    cmds.append({'id':'lookup_'+cid,'command':'python3 -B breadth-work/w02a/tools/lookup_w02a.py '+' '.join(args),'cwd':'project root','exit_code':p.returncode,'stdout_tail':p.stdout.strip()[-600:],'stderr_tail':p.stderr.strip()[-300:]})
out={'target':'8.0.22','generated_at':datetime.datetime.now().astimezone().isoformat(timespec='seconds'),'all_commands_zero':all(c['exit_code']==0 for c in cmds),'commands':cmds,'lookup_smoke':smoke,'note':'negative inner verify exits=1 are in logs/negative.json; W00/W01R2/R6 read-only; no DB.'}
(LOG/'commands.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'all_commands_zero':out['all_commands_zero'],'commands':len(cmds),'smoke':[(s['id'],s['exit_code'],s['count'],s['unknown'],s['branch_count']) for s in smoke]},ensure_ascii=False))
