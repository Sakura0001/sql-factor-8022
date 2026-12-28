import sys,subprocess,json,pathlib
d=pathlib.Path(__file__).resolve().parent
assert pathlib.Path('phase2/records.jsonl').is_file() and pathlib.Path.cwd().resolve().is_relative_to(pathlib.Path('/tmp').resolve())
checks='r6_audit p2_reverse_validation p2_a01_checks p2_b01_checks p2_b02r2_checks p2_link_audit'.split()
results={}
for t in ['../examples.py']+['tools/'+a+'.py' for a in checks]:
 p=subprocess.run([sys.executable,'-B',t],capture_output=True,text=True,timeout=480)
 results[t]=dict(rc=p.returncode,tail=(p.stdout+p.stderr)[-850:])
 print(t,p.returncode,flush=True)
 (d/'offline.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
sys.exit(any(x['rc'] for x in results.values()))
