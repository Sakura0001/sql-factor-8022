"""Check submitted artifacts and prior pins. Run from any directory. No package scripts executed."""
from pathlib import Path
import hashlib,json,zipfile,sys
R=Path(__file__).resolve().parent
F=R.parents[2]
W=F/'phase2-work'
D=W/'b01r3'
read=lambda p:json.loads(p.read_text())
digest=lambda b:hashlib.sha256(b).hexdigest()
sha=lambda path:digest(path.read_bytes())
def require(ok,why):
 if not ok:raise ValueError(why)
def checkfile(rel,h):
 p=(F/rel).resolve()
 require(F in p.parents and sha(p)==h,rel)
for p in [R/'digests.txt',R.parent/'B01R2/digests.txt',R.parent/'B01R2/b01r2-pinned.txt',R/'b01r3-pinned.txt']:
 for line in p.read_text().splitlines():
  h,rel=line.split('  ',1)
  checkfile(rel,h)
pins=read(D/'logs/preserved.json')['files']
for rel,h in pins.items():
 if rel=='reviews/phase2-8022/README.md':
  require(sha(R/'progress-before.md')==h,'pre-dispatch status')
 else:checkfile(rel,h)
a,b=[zipfile.ZipFile(W/('releases/mysql-8022-p2-b01r%d.zip'%n)) for n in [2,3]]
def names(z):return {i.filename for i in z.infolist() if not i.is_dir()}
old,new=names(a),names(b)
require(not old-new,'lost file')
changed={p for p in new if p not in old or a.read(p)!=b.read(p)}
require(changed=={'sprint8022/'+p for p in ('tools/p2_b01_negative.py','tools/b01r3_selftest.py','tools/check_links.py','output/p2/audit.json','output/p2/b01-checks.json','output/p2/b01-negative.json','output/p2/b01r3-checker.json','output/p2/b01r3-selftest.json','output/p2/reverse-validation.json','output/r6/audit.json')},changed)
require(b.read('sprint8022/tools/check_links.py')==(R.parent/'B01R2/check_links.py').read_bytes(),'checker drift')
for p in new:require(b.read(p)==(W/'candidate-b01r3'/p).read_bytes(),p)
reuse=read(D/'reuse-manifest.json')
scope=read(R.parent/'A03/b-scope.json')['batches']['B01']
require(scope==read(R/'dispatch.json')['task_ids'] and set(scope)==set(reuse['cards']),'scope')
for p,v in reuse['evidence'].items():require(v['b01r2']==v['b01r3']==digest(b.read('sprint8022/'+p)),p)
log=read(D/'logs/command-results.json')
checkfile(log['release'],log['release_sha256'])
require(log['candidate_digest']==log['clean_digest_before']==log['clean_digest']==json.loads(b.read('sprint8022/output/p2/reverse-validation.json'))['package_digest'],'package digest')
cmd={x['id']:x for x in log['commands']}
require(len(cmd)==len(log['commands']) and all(x['exit_code']==0 for x in cmd.values()),'command logs')
results={}
for k,v in reuse['cards'].items():
 require(v['path']=='phase2-work/b01r2/'+k+'/result.json',k)
 checkfile(v['path'],v['sha256'])
 card=read(F/v['path'])
 obj=json.loads(cmd['clean.lookup.'+k]['stdout'])
 require(card['task_id']==k and card['target']==obj['mysql']=='8.0.22' and card['status']=='done' and obj['count']==1 and obj['items'][0]['id']=='P2-'+k,k)
 results[k]=[v['sha256'],obj['items'][0]['id']]
outs={k:v for k,v in log['artifacts'].items() if k.startswith('output/')}
for k,v in outs.items():require(b.read('sprint8022/'+k)==(F/v).read_bytes(),k)
print(json.dumps(dict(cards=results,old=len(old),new=len(new),same=len(new-changed),changed=sorted(changed),prior_pins=len(pins),commands=len(cmd),same_outputs=len(outs),package_digest=log['clean_digest']),indent=2))
