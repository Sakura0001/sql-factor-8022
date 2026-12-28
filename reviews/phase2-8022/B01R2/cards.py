from pathlib import Path
import sys,tempfile,subprocess,json,hashlib
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
W=ROOT/'phase2-work'
spec=W/'b01r2/logs/command-results.json'
log=json.loads(spec.read_text())
cmds={c['id']:c for c in log['commands']}
assert len(cmds)==len(log['commands'])==86
assert all(c['exit_code']==0 for c in cmds.values())
assert hashlib.sha256((ROOT/log['release']).read_bytes()).hexdigest()==log['release_sha256']
sys.path.insert(0,str(Path.cwd()/'tools'))
from p2_common import package_digest
assert package_digest()==log['candidate_digest']==log['clean_digest']
out=dict(digest=log['clean_digest'],commands=len(cmds),cards={},builder={})
for line in (ROOT/'docs/phase2-8022/tasks.jsonl').read_text().splitlines():
 t=json.loads(line)
 if t['id'] not in json.loads((D/'dispatch.json').read_text())['task_ids']:continue
 x=json.loads((W/'b01r2'/t['id']/'result.json').read_text())
 assert sorted(x['dependencies'])==sorted(t['depends_on']) and x['changes'] and x['evidence'] and 'untested_reasons' in x, t['id']
 for v in x['verification']:
  assert all(v[k]==cmds[v['id']][k] for k in ['command','exit_code','cwd_kind'])
 out['cards'][t['id']]=len(x['verification'])
assert len(out['cards'])==27
for m in ['ok','missing','failed','old-zip','old-digest']:
 d=json.loads(spec.read_text())
 if m=='missing':d['commands'].pop()
 if m=='failed':d['commands'][2]['exit_code']=1
 if m=='old-zip':d['release_sha256']='1'*64
 if m=='old-digest':d['clean_digest']='2'*64
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)/'log.json'
  p.write_text(json.dumps(d))
  dest=Path(td)/'out'
  r=subprocess.run([sys.executable,'-B',str(W/'b01r2/tools/build_result_cards_b01r2.py'),'--log',str(p),'--out-root',str(dest)],capture_output=True,text=True,timeout=45,cwd=ROOT)
  files=list(dest.glob('*/result.json'))
  out['builder'][m]=[r.returncode,len(files),r.stderr[-250:]]
  if m=='ok':
   assert r.returncode==0 and len(files)==27
   for f in files:assert json.loads(f.read_text())==json.loads((W/'b01r2'/f.parent.name/'result.json').read_text())
  else:assert r.returncode and not files
print(out)
(D/'cards.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
