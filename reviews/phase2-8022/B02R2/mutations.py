from pathlib import Path
import json,subprocess,sys,shutil,tempfile
R=Path(__file__).resolve().parent
def run(root,*args):
 p=subprocess.run([sys.executable,'-B',*args],cwd=root,timeout=240,capture_output=True,text=True)
 if args[0]=='lookup.py':
  assert p.returncode==0,p.stderr
  d=json.loads(p.stdout)
  return {f['fact_id']:[f['citable'],[x.get('seq') for x in f['resolved_steps']],f.get('validation_errors')] for item in d['items'] for f in item['phase2']['facts'] if f['fact_id']==args[2]}
 return [p.returncode,(p.stdout+p.stderr)[-125:]]
out={}
for mode,fids in [('seed',['RANK.ties-gaps','ROW_NUMBER.invariant','ROW_NUMBER.stable-ties']),('warning',['CAST.numeric-warning']),('session',['HEX.table-columns']),('expected',['COUNT.total','COUNT.group'])]:
 with tempfile.TemporaryDirectory() as td:
  sub=Path(td)/'sprint8022'
  shutil.copytree('.',sub)
  paths=[sub/'phase2/evidence/runs'/('p2-b02-functions-'+x+'.json') for x in 'ab']
  if mode=='expected':paths.append(sub/'phase2/evidence/specs/p2-b02-functions.json')
  for path in paths:
   d=json.loads(path.read_bytes())
   s=d['steps']
   if mode=='seed':
    assert 't_window' in s[69]['sql']
    s[69]['sql']=s[69]['sql'].replace(',10)',',99)')
   if mode=='warning':s[22].update(warning_count=0,warnings=[])
   if mode=='session':s[3]['sql']="SET SESSION sql_mode=''"
   if mode=='expected':
    s[58]['expect_rows']=[[99,3,2]]
    if 'rows' in s[58]:s[58]['rows']=[[99,3,2]]
   path.write_text(json.dumps(d))
  res=out[mode]={}
  for fid in fids+['C00.binary']:
   fid='P2-F-'+fid if not fid.startswith('C00') else 'P2-'+fid
   res[fid]=[run(sub,'lookup.py','--phase2',fid,'--proof',*opts) for opts in [[],['--citation','behavior']]]
  print(mode,str(res)[:260],flush=True)
  for t in ['p2_reverse_validation','r6_audit','p2_b02r2_checks']:
   res[t]=run(sub,'tools/'+t+'.py')
  (R/'mutations.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
  print([v[0] for k,v in res.items() if not k.startswith('P2-')],flush=True)
