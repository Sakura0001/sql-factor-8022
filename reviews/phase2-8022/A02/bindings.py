"""Independent CLI probes. Run inside a temporary extraction. Only mutate a disposable clone."""
from pathlib import Path
import subprocess, tempfile, shutil, sys, json
D=Path(__file__).resolve().parent
assert Path.cwd().resolve().is_relative_to(Path('/tmp').resolve())
out={}
def run(*args):
 p=subprocess.run([sys.executable,'-B',*args],cwd=b,capture_output=True,text=True,timeout=180)
 return p.returncode,p.stdout,p.stderr
def cli(*args):
 code,s,e=run('lookup.py',*args)
 assert code==0,e
 return json.loads(s)
def lines(p):
 return [json.loads(x) for x in p.read_text().splitlines()]
def write(p,rs):
 p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
def test(name):
 for k in ['p2_reverse_validation','r6_audit']:
  rc,s,e=run('tools/'+k+'.py')
  out[name][k]=[rc,(s+e)[-280:]]
 print(name,out[name],flush=True)
 (D/'bindings.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
with tempfile.TemporaryDirectory() as t:
 b=Path(t)/'sprint8022'
 shutil.copytree('.',b)
 p=b/'phase2/records.jsonl'
 orig=p.read_bytes()
 cid='clm.F-str-substring.syntax-equivalence'
 def claim():
  data=cli('--claim',cid,'--citation','behavior')
  return {k:data.get(k) for k in ['citable','source_evidence_count','selected_evidence_count','statement','selection_note','error']}
 out['original']=claim()
 for mode in ['q03-swap','seq-and-label','version','damaged-claim']:
  rs=lines(p)
  r=next(x for x in rs if x['id']=='P2-F-LENGTH')
  f=r['facts'][0]
  if mode=='q03-swap':
   r=next(x for x in rs if x['id']=='P2-F-SUBSTRING')
   f=next(x for x in r['facts'] if x['fact_id'].endswith('omitted-length-vs-null'))
   f['evidence'][0]['step_ids']=['cas.F-str-substring.grid-binary-5.0021.s03']
  elif mode=='seq-and-label':
   for ref in f['evidence']:ref.update(seqs=[7],step_labels=['read'])
  elif mode=='version':
   r['target']='8.0.45'
  elif mode=='damaged-claim':
   cp=b/'phase2/claims/selected-deep-claims.json'
   d=json.loads(cp.read_text())
   c=next(a for a in d['claims'] if a['claim_id']==cid)
   c['scope']['target']='8.0.45'
   cp.write_text(json.dumps(d,ensure_ascii=False))
   out[mode]=claim()
   test(mode)
   break
  write(p,rs)
  out[mode]={}
  for arg in [[],['--citation','behavior']]:
   data=cli('--phase2',r['id'],'--proof',*arg)
   res={'count':data['count']}
   if data['items']:
    view=data['items'][0]['phase2']
    fact=next(x for x in view['facts'] if x['fact_id']==f['fact_id'])
    res.update(target=view['target'],record_citable=view['citable'],fact_citable=fact['citable'],sql=[a['sql'] for a in fact['resolved_steps']])
   out[mode]['behavior' if arg else 'default']=res
  test(mode)
  p.write_bytes(orig)
