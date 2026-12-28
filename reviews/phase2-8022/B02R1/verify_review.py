"""Verify B02R1 review snapshots without executing SQL or mutating history."""
from pathlib import Path
import json, hashlib, zipfile, collections
R=Path(__file__).resolve().parent
F=R.parents[2]
def read(f):return json.loads((R/f).read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for file in ['digests.txt','b02r1-pinned.txt']:
 for line in (R/file).read_text().splitlines():
  digest,path=line.split('  ',1)
  assert sha(F/path)==digest,path
for key,digest in read('../../../phase2-work/b02r1/logs/preserved.json')['files'].items():
 p=R/'progress-before.md' if key=='reviews/phase2-8022/README.md' else F/key
 assert sha(p)==digest,key
z=zipfile.ZipFile(F/read('dispatch.json')['release'])
old=zipfile.ZipFile(F/'phase2-work/releases/mysql-8022-p2-b02.zip')
def files(z):return {f for f in z.namelist() if not f.endswith('/')}
assert files(old)-files(z)=={'sprint8022/output/p2/b02-negative.json','sprint8022/output/p2/b02-checks.json'}
assert all(z.read(n)==(F/'phase2-work/candidate-b02r1'/n).read_bytes() for n in files(z))
print('zip',len(files(z)),'new',len(files(z)-files(old)),'changed',sum(z.read(k)!=old.read(k) for k in files(old)&files(z)))
d=read('independent.json')
assert d['deep']==dict(cases=199,claims=87,steps=460,diffs=[])
assert len(d['runs'])==16 and sum(d['runs'].values())==586
assert read('evidence.json')==read('../B01R3/evidence.json')
r=read('roundtrip.json')
a=read('cards.json')
assert set(a['cards'])==set(read('dispatch.json')['task_ids'])==set(d['cards'])
assert len(a['cards']['C00']['inventory'])==8 and a['stock']==272
assert len(r['claims'])==87 and len(r['facts'])==174
assert all(x['name_hits']==['P2-'+k] for k,x in a['cards'].items())
assert all(r['facts'][fid][1] for x in a['cards'].values() for fid in x['facts'])
assert read('card-rebuild.log')['cards']==len(a['cards'])==14
assert len(read('criteria.json')['refs'])==53 and len(read('criteria.json')['runs'])==6
assert len(read('roundtrip.json')['unreachable'])==6
assert all(not v['route'] and not v['behavior'] for v in r['unreachable'].values())
assert set(read('trial.json')['added'])==set(r['unreachable'])
assert read('trial.json')['trial']=={'facts':174,'queries':348,'errors':[]}
for mode,short,token in [('seed','RANK.ties-gaps','window.seed'),('warning','CAST.numeric-warning','cast.warn'),('session','HEX.table-columns','setup.sqlmode'),('expected','COUNT.total','count.total')]:
 v=read('mutations.json')[mode]
 assert [v[t][0] for t in ['p2_reverse_validation','r6_audit','p2_b02r1_checks']]==[1,1,1]
 f='P2-F-'+short
 plain,filtered=v[f]
 assert not plain[f][0] and not filtered and token in str(plain[f][2])
 assert all(x['P2-C00.binary'][0] for x in v['P2-C00.binary'])
assert v['P2-F-COUNT.group'][0]['P2-F-COUNT.group'][0] and not v['P2-F-COUNT.group'][1]
assert read('binding.json')['b02-wrong-binding']['rejected']
submitted=json.loads(z.read('sprint8022/output/p2/b02r1-negative.json'))
assert len(submitted)==11 and all(v['rejected'] and v['validation_exit']==v['audit_exit']==v['checks_exit']==1 for v in submitted.values())
print('verified 53 cases, 4 prior failures fixed, 6 broken ID routes and disposable correction')
assert {k for k,v in read('legacy.json').items() if not v['rejected']}=={'b02-wrong-binding'}
o=read('offline.json')
print(len(o),'commands', [k for k,v in o.items() if v['rc']])
assert len(o)==32 and all(v['rc']==0 for v in o.values())
assert len(read('r6-examples.json')['passed'])==7
print('B02R1 review consistent. Batch held for offline correction.')
assert (R/'routes.rc').read_text().strip()=='1'
assert read('routes.json')['queries']==2*len(r['facts'])
assert sorted(read('routes.json')['errors'])==sorted([[v['fallback'],k,m,0] for k,v in r['unreachable'].items() for m in ('default','behavior')])
