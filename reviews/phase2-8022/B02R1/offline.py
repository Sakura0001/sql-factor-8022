import sys,subprocess,json,pathlib
d=pathlib.Path(__file__).resolve().parent
assert pathlib.Path('phase2/records.jsonl').is_file() and pathlib.Path.cwd().resolve().is_relative_to(pathlib.Path('/tmp').resolve())
checks='r6_audit check lint_work r6_cli_checks r6_run_reverse r6_doc_check r5_charset_check r5_doc_check r5_factor_check r5_negative r4_binary_factor_check r4_proof_flags r4_scenario_checks r4_scenario_negative r4_replay_negative r3_scenario_checks r3_evidence_coverage r1_question_checks r1_cli_checks r1_negative r2_filter_checks r2_classify_negative r2_scenario_checks p2_reverse_validation p2_audit_negative p2_s02_samples p2_a01_checks p2_q03_swap_negative p2_link_audit p2_b01_checks p2_b02r1_checks'.split()
results={}
for t in ['../examples.py']+['tools/'+a+'.py' for a in checks]:
 p=subprocess.run([sys.executable,'-B',t],capture_output=True,text=True,timeout=480)
 results[t]=dict(rc=p.returncode,tail=(p.stdout+p.stderr)[-850:])
 print(t,p.returncode,flush=True)
 (d/'offline.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
sys.exit(any(x['rc'] for x in results.values()))
