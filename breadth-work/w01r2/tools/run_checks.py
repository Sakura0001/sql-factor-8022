"""Run W01R2 checks with real commands; write logs/commands.json and lookup smoke. Read-only W00; no DB; no git."""
import json, subprocess, sys, datetime
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]; LOG=W/'logs'; LOG.mkdir(parents=True,exist_ok=True)
def run(cid,args,cwd=ROOT):
    p=subprocess.run([sys.executable,'-B',*args] if args[0].endswith('.py') else args,cwd=cwd,capture_output=True,text=True,timeout=600)
    return {'id':cid,'command':' '.join(args),'cwd':'project root','exit_code':p.returncode,'stdout_tail':p.stdout.strip()[-1200:],'stderr_tail':p.stderr.strip()[-600:]}
cmds=[]
cmds.append(run('build',['breadth-work/w01r2/tools/build_w01.py']))
cmds.append(run('verify',['breadth-work/w01r2/tools/verify_w01.py']))
cmds.append(run('negative',['breadth-work/w01r2/tools/negative_w01.py']))
cmds.append(run('w00_verify',['breadth-8022/verify.py']))
cmds.append(run('w00_ui',['node','breadth-8022/tools/test-ui.js']))
cmds.append(run('frozen',['reviews/phase2-8022/check_frozen.py']))
cmds.append(run('source_census',['reviews/breadth-8022/W01/check_source.py']))
# lookup smoke
smoke=[]; look=['--stats','COUNT DISTINCT','COUNT(DISTINCT)','BLOB DATA TYPE','XA','MERGE','SUBSTRING','--section','15.1.20.8','--help-topic','COUNT DISTINCT','--gaps','MERGE']
for i in range(0,len(look),1):
    q=look[i]
    if q in ('--section','--help-topic','--gaps'):
        # combine with next arg handled below
        continue
for cid,args in [('stats',['--stats']),('count_distinct',['COUNT DISTINCT']),('count_distinct_paren',['COUNT(DISTINCT)']),('blob_data_type',['BLOB DATA TYPE']),('xa',['XA']),('merge',['MERGE']),('substring',['SUBSTRING']),('help28',['--help-topic','28']),('help81',['--help-topic','81']),('help120',['--help-topic','120']),('section_excluded',['--section','15.1.20.10','--full']),('section_excluded_name',['--section','INVISIBLE COLUMNS','--full']),('section_excluded_id',['--id','excluded.15.1.20.10']),('section_direct',['--section','15.1.20.8','--full']),('fn_sum',['--id','fn.SUM']),('help417',['--help-topic','417']),('gaps_merge',['--gaps','MERGE'])]:
    p=subprocess.run([sys.executable,'-B','breadth-work/w01r2/tools/lookup_w01.py']+args,cwd=ROOT,capture_output=True,text=True,timeout=120)
    try: d=json.loads(p.stdout)
    except Exception: d={}
    smoke.append({'id':cid,'args':args,'exit_code':p.returncode,'count':d.get('count'),'ids':[x.get('id') or x.get('help_id') for x in (d.get('items') or [])][:8],'gaps':[g.get('id') for g in (d.get('gap_hits') or d.get('items') or []) if isinstance(g,dict) and str(g.get('id','')).startswith('gap.')][:5],'stderr_tail':p.stderr.strip()[-200:]})
    cmds.append({'id':'lookup_'+cid,'command':'python3 -B breadth-work/w01r2/tools/lookup_w01.py '+' '.join(args),'cwd':'project root','exit_code':p.returncode,'stdout_tail':p.stdout.strip()[-800:],'stderr_tail':p.stderr.strip()[-300:]})
out={'target':'8.0.22','generated_at':datetime.datetime.now().astimezone().isoformat(timespec='seconds'),'all_commands_zero':all(c['exit_code']==0 for c in cmds),'commands':cmds,'lookup_smoke':smoke,'note':'negative_w01 inner expected verify exits=1 are recorded in logs/negative.json; W00 was not modified.'}
(LOG/'commands.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'all_commands_zero':out['all_commands_zero'],'commands':len(cmds),'smoke':[(s['id'],s['exit_code'],s['count']) for s in smoke]},ensure_ascii=False))
