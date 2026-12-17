"""Run the B03R1 clean-extraction verification suite and write real command logs."""
import hashlib, json, shlex, shutil, subprocess, sys, time
from datetime import datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CAND=ROOT/'phase2-work/candidate-b03r1/sprint8022'
ZIP=ROOT/'phase2-work/releases/mysql-8022-p2-b03r1.zip'
CLEAN=Path('/tmp/p2-b03r1-clean/sprint8022')
LOGDIR=ROOT/'phase2-work/b03r1/logs'
ART=LOGDIR/'clean-artifacts'
PY=sys.executable

def command_list():
    cmds=[('docs.check',[PY,'-B','docs/phase2-8022/check.py'],'root'),
          ('frozen.check',[PY,'-B','reviews/phase2-8022/check_frozen.py'],'root'),
          ('source.inspect',[PY,'-B','phase2-work/b03r1/tools/inspect_b03r1.py'],'root')]
    clean_scripts=[
        ('clean.p2_reverse_validation','tools/p2_reverse_validation.py'),
        ('clean.r6_audit','tools/r6_audit.py'),
        ('clean.p2_a01_checks','tools/p2_a01_checks.py'),
        ('clean.p2_binding_checks','tools/p2_binding_checks.py'),
        ('clean.p2_negative_checks','tools/p2_negative_checks.py'),
        ('clean.p2_q03_swap_negative','tools/p2_q03_swap_negative.py'),
        ('clean.p2_s02_samples','tools/p2_s02_samples.py'),
        ('clean.p2_link_audit','tools/p2_link_audit.py'),
        ('clean.p2_audit_negative','tools/p2_audit_negative.py'),
        ('clean.p2_b01_checks','tools/p2_b01_checks.py'),
        ('clean.p2_b01_negative','tools/p2_b01_negative.py'),
        ('clean.p2_b02_negative','tools/p2_b02_negative.py'),
        ('clean.p2_b03r1_checks','tools/p2_b03r1_checks.py'),
        ('clean.p2_b03r1_negative','tools/p2_b03r1_negative.py'),
        ('clean.p2_b02r1_negative','tools/p2_b02r1_negative.py'),
        ('clean.check','tools/check.py'),
        ('clean.lint_work','tools/lint_work.py'),
        ('clean.r6_run_reverse','tools/r6_run_reverse.py'),
        ('clean.r6_cli_checks','tools/r6_cli_checks.py'),
        ('clean.r6_doc_check','tools/r6_doc_check.py'),
        ('clean.r4_proof_flags','tools/r4_proof_flags.py'),
        ('clean.r4_binary_factor_check','tools/r4_binary_factor_check.py'),
        ('clean.r3_evidence_coverage','tools/r3_evidence_coverage.py'),
        ('clean.r1_cli_checks','tools/r1_cli_checks.py'),
        ('clean.r1_question_checks','tools/r1_question_checks.py'),
        ('clean.r1_negative','tools/r1_negative.py'),
        ('clean.r2_filter_checks','tools/r2_filter_checks.py'),
        ('clean.r2_classify_negative','tools/r2_classify_negative.py'),
        ('clean.r2_scenario_checks','tools/r2_scenario_checks.py'),
        ('clean.r3_scenario_checks','tools/r3_scenario_checks.py'),
        ('clean.r4_scenario_checks','tools/r4_scenario_checks.py'),
        ('clean.r4_scenario_negative','tools/r4_scenario_negative.py'),
        ('clean.r4_replay_negative','tools/r4_replay_negative.py'),
        ('clean.r5_charset_check','tools/r5_charset_check.py'),
        ('clean.r5_factor_check','tools/r5_factor_check.py'),
        ('clean.r5_doc_check','tools/r5_doc_check.py'),
        ('clean.r5_negative','tools/r5_negative.py'),
    ]
    for cid,script in clean_scripts: cmds.append((cid,[PY,'-B',script],'clean'))
    cmds.append(('clean.check_links',[PY,'-B','tools/check_links.py'],'clean'))
    cmds.append(('clean.review_check_links',[PY,'-B',str(ROOT/'reviews/phase2-8022/B01R2/check_links.py')],'clean'))
    cmds.append(('clean.b01r3_selftest',[PY,'-B','tools/b01r3_selftest.py'],'clean'))
    cmds.append(('clean.g2_checks',[PY,'-B',str(ROOT/'phase2-work/b03r1/tools/g2_checks.py')],'clean'))
    cmds.append(('clean.p2_b03r1_g2_negative',[PY,'-B',str(ROOT/'phase2-work/b03r1/tools/p2_b03r1_g2_negative.py')],'clean'))
    cmds.append(('clean.check_routes',[PY,'-B',str(ROOT/'reviews/phase2-8022/B02R1/check_routes.py')],'clean'))
    cmds.append(('clean.b02r2_boundary',[PY,'-B',str(ROOT/'phase2-work/b02r2/tools/b02r2_boundary.py')],'clean'))
    cmds.append(('clean.b02r2_routes_negative',[PY,'-B',str(ROOT/'phase2-work/b02r2/tools/b02r2_routes_negative.py')],'clean'))
    examples=[
        ('clean.example.1',['lookup.py','--branch','13-VARBINARY#B4','--citation','behavior','--proof']),
        ('clean.example.2',['lookup.py','--branch','15.1-ALTER-TABLE#B1','--citation','behavior','--proof']),
        ('clean.example.3',['lookup.py','--branch','15.2-INSERT-ON-DUPLICATE-KEY-UPDATE#B3','--citation','behavior','--proof']),
        ('clean.example.4',['lookup.py','--factor','B01','--citation','behavior']),
        ('clean.example.5',['lookup.py','--run','work/evidence/R4/binary/binary-facts.json','--seq','5']),
        ('clean.example.6',['lookup.py','charset:gbk']),
        ('clean.example.7',['lookup.py','collation:gbk_chinese_ci']),
        ('clean.example.exact',['lookup.py','BINARY','--branches','--proof','--limit','1']),
    ]
    for cid,args in examples: cmds.append((cid,[PY,'-B']+args,'clean'))
    for rid in ['T-BINARY','T-VARBINARY','T-VARCHAR','F-SUBSTRING','F-LENGTH','F-CHAR_LENGTH','X01','X02','P2-V02','NEW.b','NEW.g','P2-CONFLICT-BINARY-GENCOL']:
        cmds.append(('clean.lookup.'+rid,[PY,'-B','lookup.py',rid,'--proof'],'clean'))
    b01_cards=['T-INT','T-DECIMAL','T-DATE','T-DATETIME','T-TIMESTAMP','T-CHAR','T-BLOB','T-TEXT','T-JSON',
               'E-B02','E-B04','E-B05','E-B06','E-B10','E-B11','E-B12','E-B13','E-B14','E-V02','E-V03','E-V04','E-V05','E-V06','E-V10','E-V12','E-V15','X06']
    for rid in b01_cards:
        cmds.append(('clean.lookup.'+rid,[PY,'-B','lookup.py',rid,'--proof'],'clean'))
    for rid in ['F-HEX','F-CONCAT','F-TRIM','F-CAST','F-COALESCE','F-IFNULL','F-ROUND','F-DATE_ADD','F-JSON_EXTRACT','F-COUNT','F-SUM','F-ROW_NUMBER','F-RANK','C00','X03','X04','X05','X07','X08','X09','X10','X11','X12','X13','X14','X15','X16']:
        cmds.append(('clean.lookup.'+rid,[PY,'-B','lookup.py',rid,'--proof'],'clean'))
    cmds.append(('clean.lookup.Q09',[PY,'-B','lookup.py','Q09','--proof'],'clean'))
    cmds.append(('clean.lookup.Q10',[PY,'-B','lookup.py','Q10','--proof'],'clean'))
    return cmds

def run_internal(cwd,args):
    p=subprocess.run(args,cwd=cwd,capture_output=True,text=True,timeout=120)
    return p.returncode,p.stdout.strip(),p.stderr.strip()

def main():
    LOGDIR.mkdir(parents=True,exist_ok=True); ART.mkdir(parents=True,exist_ok=True)
    if not CLEAN.is_dir(): raise SystemExit('clean extraction missing: '+str(CLEAN))
    code,out,err=run_internal(CAND,[PY,'-B','-c',"import sys;sys.path.insert(0,'tools');from p2_common import package_digest;print(package_digest())"])
    cand_digest=out if code==0 else ''
    code,out,err=run_internal(CLEAN,[PY,'-B','-c',"import sys;sys.path.insert(0,'tools');from p2_common import package_digest;print(package_digest())"])
    clean_digest_before=out if code==0 else ''
    zip_sha=hashlib.sha256(ZIP.read_bytes()).hexdigest()
    rows=[]
    for cid,args,kind in command_list():
        cwd=ROOT if kind=='root' else CLEAN
        cmd_str=shlex.join(args); t0=time.time()
        try:
            p=subprocess.run(args,cwd=cwd,capture_output=True,text=True,timeout=1800)
            rc,stdout,stderr=p.returncode,p.stdout,p.stderr
        except subprocess.TimeoutExpired as e:
            rc,stdout,stderr=124,e.stdout or '','timeout'
        last=(stdout+stderr).strip().splitlines()
        row={'id':cid,'command':cmd_str,'cwd_kind':kind,'exit_code':rc,'stdout':stdout,'stderr':stderr,
             'last_line':last[-1] if last else '','elapsed_s':round(time.time()-t0,3)}
        rows.append(row)
        print(f"{cid}\t{rc}\t{row['last_line'][:220]}",flush=True)
    code,out,err=run_internal(CLEAN,[PY,'-B','-c',"import sys;sys.path.insert(0,'tools');from p2_common import package_digest;print(package_digest())"])
    clean_digest=out if code==0 else ''
    artifacts={}
    for rel in ['output/p2/a03-checks.json','output/p2/g1-checks.json','output/p2/binding-checks.json','output/p2/negative-checks.json','output/p2/link-audit.json',
                'output/p2/s02-samples.json','output/p2/reverse-validation.json','output/p2/audit.json','output/p2/b01-checks.json','output/p2/b01-negative.json','output/p2/b01r3-checker.json','output/p2/b01r3-selftest.json','output/p2/b02r2-routes-negative.json','output/p2/b02r2-boundary.json','output/p2/b03r1-checks.json','output/p2/b03r1-negative.json','output/p2/g2-checks.json','output/p2/g2-negative.json','output/r6/audit.json']:
        src=CLEAN/rel
        if src.is_file():
            dst=ART/rel.replace('/','__'); shutil.copy2(src,dst); artifacts[rel]=str(dst.relative_to(ROOT))
    source_audit=ROOT/'phase2-work/b03r1/logs/inspect-b03r1.json'
    if source_audit.is_file(): artifacts['inspect-b03r1.json']=str(source_audit.relative_to(ROOT))
    ok=all(r['exit_code']==0 for r in rows) and cand_digest==clean_digest and bool(cand_digest)
    log={'round':'B03R1','generated_at':datetime.now().astimezone().isoformat(),'release':str(ZIP.relative_to(ROOT)),
         'release_sha256':zip_sha,'candidate':str(CAND.relative_to(ROOT)),'clean_dir':str(CLEAN),
         'candidate_digest':cand_digest,'clean_digest_before':clean_digest_before,'clean_digest':clean_digest,
         'all_commands_exit_zero':all(r['exit_code']==0 for r in rows),'commands':rows,'artifacts':artifacts}
    (LOGDIR/'command-results.json').write_text(json.dumps(log,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':'PASS' if ok else 'FAIL','commands':len(rows),'zip_sha256':zip_sha,
                      'candidate_digest':cand_digest,'clean_digest':clean_digest,
                      'failed':[r['id'] for r in rows if r['exit_code']!=0]},ensure_ascii=False))
    if not ok: raise SystemExit(1)
if __name__=='__main__': main()
