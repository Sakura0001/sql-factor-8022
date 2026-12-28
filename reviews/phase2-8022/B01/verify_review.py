"""Verify review receipts and the recorded failures. Never used to approve a repaired release."""
import hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parent
def read(name):return json.loads((D/name).read_text())
def require(ok,label):
 if not ok:raise ValueError(label)
for part in ('digests.txt','b01-pinned.txt'):
 for line in (D/part).read_text().splitlines():
  h,p=line.split('  ',1)
  require(hashlib.sha256((D.parents[2]/p).read_bytes()).hexdigest()==h,p)
scope=set(read('dispatch.json')['task_ids'])
cards=read('cards.json')
ev=read('evidence.json')
require(set(cards['cards'])==scope==set(ev)-{'Q09'},'cards')
require(all((v[0]!=0 and not v[1]) if k!='ok' else (v[0]==0 and v[1]==len(scope)) for k,v in cards['builder'].items()),'builder')
audit=read('independent.json')
require(not audit['deep']['diffs'] and all(not any(x) for x in audit['cards'].values()),'source')
require(len(ev['X06'])==2 and all(len(s)==6 for s in ev['X06'].values()),'X06')
for k in ['E-B06','E-V06']:
 v=ev[k]
 require(any(s[1]=="SET SESSION sql_mode=''" for s in v['observations'].values()),k)
 require(any(f[2]=='same_condition_deep' and f[1]=='citable' and f[3][0][1]['sql_mode']=="'NO_ENGINE_SUBSTITUTION'" for f in v['findings']),k)
for k in ['E-B02','E-V03']:
 v=ev[k]
 require(any("('a')" in s[1] for s in v['observations'].values()),k)
 require(any(f[1]=='citable' and 'overlong' in f[0] and any("('A')" in sql for sql in f[3][0][2]) for f in v['findings']),k)
for k,v in read('mutations.json').items():
 require([v['fact'],True] in v['behavior'] and v['reverse'][0]==v['audit'][0]==0 and v['suite'][0]==int(k=='warning'),k)
require(all(v['rejected'] for v in read('b01-negative.json').values()),'negatives')
rt=read('roundtrip.json')
require(len(rt['claims'])==audit['deep']['claims'] and len(rt['facts'])==121,'routes')
off=read('offline.json')
require(len(off)==31 and all(x['rc']==0 for x in off.values()),'offline not finished or failed')
report=json.loads(off['tools/p2_reverse_validation.py']['tail'])
require(report['package_digest']==cards['digest'] and report['p2_claims_checked']==len(rt['claims']) and report['checked_steps']==27443 and report['p2_evidence_steps']==sum(audit['runs'].values()),'audit')
require(len(read('r6-examples.json')['passed'])==7,'examples')
print('B01 review records intact. Decision: repair required. Cards:',len(scope),'offline checks:',len(off)-1)
