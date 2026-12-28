"""Validate saved independent results, including the *outcome* of each mutation."""
from pathlib import Path
from collections import Counter
import json,hashlib
D=Path(__file__).resolve().parent
F=D.parents[2]
def read(p):return json.loads((D/p).read_text())
def check(value,reason):
 if not value:raise ValueError(reason)
for line in (D/'digests.txt').read_text().splitlines():
 h,path=line.split('  ',1)
 check(hashlib.sha256((F/path).read_bytes()).hexdigest()==h,path)
neg=read('negative.json')
check(len(neg)==7,'negative count')
for k,v in neg.items():
 check([v['count'],v['validation_exit'],v['audit_exit']]==[0,1,1],k)
inj=read('bindings.json')
check(inj['original']['citable'] is False,'partial claim')
for k in ('q03-swap','seq-and-label','version','damaged-claim'):
 v=inj[k]
 check(v['p2_reverse_validation'][0]==v['r6_audit'][0]==1,k)
 check('validation reported mismatches' in v['r6_audit'][1],k)
 if k=='damaged-claim':check(v['citable'] is False and v['error'],k)
 else:check(v['default']['record_citable'] is False and v['default']['fact_citable'] is False and v['behavior']['count']==0,k)
rt=read('roundtrip.json')
check(Counter(x[0] for x in rt['claims'].values())==dict(source_only=6,verified=20,conflict=2),'scope')
check(len(rt['facts'])==48 and sum(v[1] for v in rt['facts'].values())==45,'fact routes')
src=read('source_checks.json')
check(not src['claims'] and len(src['sealed_runs'])==5 and src['q01']==dict(syntax_steps=8,pairs=4,alias_steps=8,baselines=4),'Q01')
r=read('independent.json')
check(r['deep']=={'cases':71,'claims':28,'steps':172,'diffs':[]},'deep')
check(len(r['runs'])==8 and sum(r['runs'].values())==132,'runs')
q=r['queries']
check(q['NEW.b'][0][1] and q['NEW.g'][0][1] is False and q['V02'][0][1] is False,'Q06')
check({x[0] for x in q['SET']}=={'13-SET','15.7-SET'} and not q['ZZ_P2_NO_SUCH_FUNCTION'],'Q07/Q08')
g=json.loads((F/'phase2-work/a03/G1/result.json').read_text())['evidence']['q01_q08']
check(g['Q01']['syntax_pairs']==4 and g['Q04']['binary_last_units']==['00']*4+[None],'corrections')
cr=read('cards.json')
check(len(cr['cards'])==13 and cr['commands']==53,'cards')
check(len(read('r6-examples.json')['passed'])==7,'examples')
off=read('offline.json')
check(len(off)==30 and all(x['rc']==0 for x in off.values()),'offline not finished or failed')
report=json.loads(off['tools/p2_reverse_validation.py']['tail'])
check(report['package_digest']==cr['digest'] and report['p2_claims_checked']==28 and report['checked_steps']==27443 and report['p2_records_checked']==12 and report['p2_evidence_steps']==132,'audit')
print('G1 evidence and regression checks OK. A03 cards',len(cr['cards']),'offline scripts',len(off)-1,'R6 examples',len(read('r6-examples.json')['passed']),'negative probes',len(neg)+len(inj)-1)
