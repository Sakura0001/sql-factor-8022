"""Verify B02 review snapshots without executing SQL or mutating history."""
from pathlib import Path
import json, hashlib, zipfile, collections
R=Path(__file__).resolve().parent
F=R.parents[2]
def read(f):return json.loads((R/f).read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for file in ['digests.txt','b02-pinned.txt']:
 for line in (R/file).read_text().splitlines():
  digest,path=line.split('  ',1)
  assert sha(F/path)==digest,path
for key,digest in read('../../../phase2-work/b02/logs/preserved.json')['files'].items():
 p=R/'progress-before.md' if key=='reviews/phase2-8022/README.md' else F/key
 assert sha(p)==digest,key
z=zipfile.ZipFile(F/read('dispatch.json')['release'])
old=zipfile.ZipFile(F/'phase2-work/releases/mysql-8022-p2-b01r3.zip')
def files(z):return {f for f in z.namelist() if not f.endswith('/')}
assert files(old)<=files(z)
assert all(z.read(n)==(F/'phase2-work/candidate-b02'/n).read_bytes() for n in files(z))
print('zip',len(files(z)),'new',len(files(z)-files(old)),'changed',sum(z.read(k)!=old.read(k) for k in files(old)))
d=read('independent.json')
assert d['deep']==dict(cases=199,claims=87,steps=460,diffs=[])
assert len(d['runs'])==14 and sum(d['runs'].values())==554
assert read('evidence.json')==read('../B01R3/evidence.json')
r=read('roundtrip.json')
a=read('cards.json')
assert set(a['cards'])==set(read('dispatch.json')['task_ids'])==set(d['cards'])
assert len(a['cards']['C00']['inventory'])==8 and a['stock']==272
assert len(r['claims'])==87 and len(r['facts'])==168
assert all(x['name_hits']==['P2-'+k] for k,x in a['cards'].items())
assert all(r['facts'][fid][1] for x in a['cards'].values() for fid in x['facts'])
assert read('card-rebuild.log')['cards']==len(a['cards'])==14
assert len(read('b02-negative.json'))==4 and all(x['rejected'] for x in read('b02-negative.json').values())
for mode,short,codes in [('seed','RANK.ties-gaps',[1,1,1]),('warning','CAST.numeric-warning',[0,0,1]),('session','HEX.table-columns',[0,0,0]),('expected','COUNT.total',[0,0,0])]:
 v=read('mutations.json')[mode]
 assert [v[t][0] for t in ['p2_reverse_validation','r6_audit','p2_b02_checks']]==codes
 for fid in ['P2-F-'+short,'P2-C00.binary']:assert all(hit[fid][0] for hit in v[fid])
o=read('offline.json')
print(len(o),'commands', [k for k,v in o.items() if v['rc']])
assert len(o)==32 and all(v['rc']==0 for v in o.values())
assert len(read('r6-examples.json')['passed'])==7
print('B02 review consistent; four integrity failures reproduced. Batch held.')
