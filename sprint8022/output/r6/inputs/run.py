from pathlib import Path
import os,tempfile,subprocess,sys,zipfile
d=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as td:
 with zipfile.ZipFile('../mysql-8022-sprint8022-r5.zip') as z:
    assert z.testzip() is None
    z.extractall(td)
 r=next(Path(td).rglob('tools/check.py')).parent.parent
 for t in ['check','lint_work','r5_charset_check','r5_doc_check','r5_factor_check','r5_negative','r4_binary_factor_check','r4_proof_flags','r4_scenario_checks','r4_scenario_negative','r4_replay_negative','r3_scenario_checks','r3_evidence_coverage','r1_question_checks','r1_cli_checks','r1_negative','r2_filter_checks','r2_classify_negative','r2_scenario_checks']:
    p=subprocess.run([sys.executable,'-B','tools/'+t+'.py'],env=dict(os.environ,TMPDIR=td),cwd=r,timeout=180,capture_output=True,text=True)
    print(t,p.returncode,(p.stdout+p.stderr)[-400:],flush=True)
