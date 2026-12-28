from pathlib import Path
import json,tempfile,shutil,subprocess,sys
R=Path(__file__).resolve().parent
def cli(cwd,*args):
 p=subprocess.run([sys.executable,'-B',*args],cwd=cwd,capture_output=True,text=True,timeout=240)
 if args[0]!='lookup.py':return [p.returncode,(p.stdout+p.stderr)[-155:]]
 assert p.returncode==0
 d=json.loads(p.stdout)
 return [d['count'],[(f['fact_id'],f['citable'],f.get('validation_errors',[])[:2]) for i in d['items'] for f in i['phase2']['facts'] if f['fact_id']==args[2]]]
out={}
for case,group,seq,field,val,fid in [
 ('conn',3,38,'conn','c1','X13.ordinary-ddl'),
 ('warning',3,59,'warnings',[],'X14.binary-explicit'),
 ('zero_warning',3,73,'warning_count',1,'X16.round-path'),
 ('wrong_value',1,7,'rows',[[1,'abcdef','abc','abc','abc','abc']],'X03.definition-insert')]:
 with tempfile.TemporaryDirectory() as t:
  b=Path(t)/'sprint8022';shutil.copytree('.',b)
  rec=out[case]={}
  for side in 'ab':
   path=b/f'phase2/evidence/runs/p2-b03-group{group}-{side}.json'
   d=json.loads(path.read_bytes());s=d['steps'][seq-1];assert s[field]!=val
   rec.update(seq=seq,field=field,before=s[field],after=val);s[field]=val
   if case=='warning':s['warning_count']=0
   if case=='zero_warning':s['warnings']=[['Warning',1265,'test']]
   path.write_text(json.dumps(d))
  for key,query in [('target','P2-'+fid),('control','P2-C00.binary')]:
   rec[key]=[cli(b,'lookup.py','--phase2',query,'--proof',*opt) for opt in [[],['--citation','behavior']]]
  for test in ['p2_reverse_validation','r6_audit','p2_b03_checks']:
   rec[test]=cli(b,'tools/'+test+'.py')
  print(case,rec['target'][1],*[rec[k][0] for k in ['p2_reverse_validation','r6_audit','p2_b03_checks']],flush=True)
  (R/'mutations.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
