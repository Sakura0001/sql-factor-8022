"""Verify evidence of the B01R2 review including the false pass in the detached harness."""
from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent
def read(n):return json.loads((D/n).read_text())
def require(ok,label):
 if not ok:raise ValueError(label)
for part in ('digests.txt','b01r2-pinned.txt'):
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
trace=read('trace.json')
links=read('links.json')
require(set(trace['controls'])==scope-{'X06'},'controls')
require(trace['dangling']==[],'branch')
require(links['lookup']=={'13-BLOB#7':0,'13-BLOB#B7':1} and links['errors']==[],'links')
findings=[f for card in ev.values() for f in card.get('findings',[])]
for v in ['observed','citable']:
 require(sum(f[1]==v for f in findings)==links['counts'][v],v)
require(len(findings)==26,'E findings')
for k,t in trace['timeline'].items():
 require('未单独读回行集' in t['retrieved'][0] and t['steps'][1]['errno']==1406 and t['steps'][2]['sql']=="SET SESSION sql_mode=''" and t['steps'][3]['sql'].startswith('INSERT'),k)
mut=read('mutations.json')
require(set(mut)=={'both','gbk','warning','charset'},'cases')
for k,v in mut.items():
 require(not v['behavior'] and dict(v['default'])[v['fact']]==False and any(z[1] for z in v['default']),k)
 require(v['reverse'][0]==v['audit'][0]==v['suite'][0]==1,k)
rt=read('roundtrip.json')
require(len(rt['claims'])==audit['deep']['claims'] and len(rt['facts'])==121,'routes')
off=read('offline.json')
require(len(off)==31 and all(x['rc']==0 for x in off.values()),'offline not finished or failed')
report=json.loads(off['tools/p2_reverse_validation.py']['tail'])
require(report['package_digest']==cards['digest'] and report['p2_claims_checked']==len(rt['claims']) and report['checked_steps']==27443 and report['p2_evidence_steps']==sum(audit['runs'].values()),'audit')
require(len(read('r6-examples.json')['passed'])==7,'examples')
neg=read('b01-negative.json')
require(len(neg)==15 and all(v['rejected'] and v['independent_ok'] and v['validation_exit']==v['audit_exit']==v['checks_exit']==1 for v in neg.values()),'negatives')
bp=read('branch-probes.json')
require(set(bp)=={'missing','wrong_type','wrong_claim','conditions','duplicate'} and all(x[0]==1 for v in bp.values() for x in v.values()),'branch cases')
cl=read('clean-checker.json')
require(len(cl)==3,'clean and controls')
for k,v in cl.items():
 require(v['package_command']['exit']==2 and not v['package_command']['exists'] and v['independent']['exit']==int(k!='clean'),k)
 if k!='clean':require(v['clean_log']==2 and v['zip_log']==1 and v['independent']['errors'],k)
print('B01R2 records intact. Repair detached checker. Cards:',len(scope),'offline scripts:',len(off)-1,'independent negatives:',len(bp)+len(mut))
