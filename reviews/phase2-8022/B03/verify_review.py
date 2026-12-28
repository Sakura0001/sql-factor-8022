"""Verify B03 review snapshots without executing SQL or mutating history."""
from pathlib import Path
import json, hashlib, zipfile, collections
R=Path(__file__).resolve().parent
F=R.parents[2]
def read(f):return json.loads((R/f).read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for file in ['digests.txt','b03-pinned.txt']:
 for line in (R/file).read_text().splitlines():
  digest,path=line.split('  ',1)
  assert sha(F/path)==digest,path
for key,digest in read('../../../phase2-work/b03/logs/preserved.json')['files'].items():
 p=R/'progress-before.md' if key=='reviews/phase2-8022/README.md' else F/key
 assert sha(p)==digest,key
z=zipfile.ZipFile(F/read('dispatch.json')['release'])
old=zipfile.ZipFile(F/'phase2-work/releases/mysql-8022-p2-b02r2.zip')
def files(z):return {f for f in z.namelist() if not f.endswith('/')}
assert files(old)<=files(z)
assert all(z.read(n)==(F/'phase2-work/candidate-b03'/n).read_bytes() for n in files(z))
print('zip',len(files(z)),'new',len(files(z)-files(old)),'changed',sum(z.read(k)!=old.read(k) for k in files(old)&files(z)))
d=read('independent.json')
assert d['deep']==dict(cases=199,claims=87,steps=460,diffs=[])
assert len(d['runs'])==22 and sum(d["runs"].values())==894
assert read('evidence.json')==read('../B01R3/evidence.json')
cards=read('cards.json')
assert set(cards['cards'])=={x['id'] for x in map(json.loads,(F/'docs/phase2-8022/tasks.jsonl').read_text().splitlines()) if x['wave']=='B'}
assert len(cards['refs'])==38 and not cards['errors'] and len(cards['runs'])==8 and cards['commands']==123
assert {v[1] for v in cards['unprotected']}=={13,17,45,59}
assert set(d['cards'])==set(read('dispatch.json')['task_ids'])
assert read('routes.json')==dict(facts=212,queries=424,errors=[]) and (R/'routes.rc').read_text().strip()=='0'
assert len(read('replay.json'))==20 and sum(map(len,read('replay.json').values()))==47
assert read('branches.json')['Q12']['branch']['branch']['citation']=='observed'
for case,result in read('mutations.json').items():
 actual=[result[k][0] for k in ['p2_reverse_validation','r6_audit','p2_b03_checks']]
 detected=case=='wrong_value'
 assert actual==[int(detected)]*3 and result['target'][1][0]==int(not detected)
 assert all(v[1][0][1] for v in result['control'])
assert len(read('mutations.json'))==4
g=read('gate-probe.json')
assert g['behavior']==[0,0,[]] and g['gate'][0]==0 and json.loads(g['gate'][1])['status']=='PASS'
assert read('additional.json')['--phase2 P2-X04.after-new-g --proof --citation behavior']['count']==1
for f in ['b03-negative','b02-negative','b02r1-negative']:
 vals=json.loads(z.read('sprint8022/output/p2/'+f+'.json'))
 print(f,len(vals),sum(v.get('rejected') is True for v in vals.values()))
print('B03 evidence snapshots consistent. G2 held for repair.')
o=read('offline.json')
assert len(o)==32 and all(t['rc']==0 for t in o.values()) and len(read('r6-examples.json')['passed'])==7
print('Offline checks: 32/32 including 7/7 examples')
