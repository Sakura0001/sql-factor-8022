"""Read-only validation of the independent review. Run with python3 -B (no -O)."""
from pathlib import Path
import json,sys,subprocess,zipfile
R=Path(__file__).resolve().parent
F=R.parents[2]
if not __debug__:raise RuntimeError('enable assertions')
read=lambda p:json.loads((R/p).read_text())
assert json.loads(subprocess.check_output([sys.executable,'-B',str(R/'check_patch.py')]))==read('patch.json')
for n in ['independent','roundtrip','trace','evidence']:
 assert (R/(n+'.json')).read_bytes()==(R.parent/'B01R2'/(n+'.json')).read_bytes(),n
assert read('check_links.log')==read('../B01R2/links.json')
assert read('check_links.log')['errors']==[]
cases=read('b01r3-selftest.json')['cases']
assert len(cases)==5 and all(v['exit']==1 and v['last_line'].startswith('FAIL: package check_links normal validation') for v in cases.values())
probe=read('independent-probe.json')
assert probe['clean']['ok'] and not probe['clean']['exit'] and probe['clean']['errors']==[]
for k in ['13-BLOB#7','13-TEXT#B7','13-BLOB#342']:
 assert probe[k]['ok'] and probe[k]['exit']==1 and probe[k]['errors']==[['P2-T-BLOB.content-length',k,'unknown or cross-type branch']]
for k in ['missing','rc2','unrelated','wrong_fact','malformed','wrong_lookup','unmodified_report']:
 assert not probe[k]['ok'] and probe[k]['reason']
assert read('p2_reverse_validation.log')['package_digest']==read('patch.json')['package_digest']
z=zipfile.ZipFile(F/read('dispatch.json')['release'])
for filename in ['audit.json','b01-checks.json','b01r3-selftest.json','reverse-validation.json','r6-audit.json','b01-negative.json','b01r3-checker.json']:
 key='output/r6/audit.json' if filename=='r6-audit.json' else 'output/p2/'+filename
 assert (R/filename).read_bytes()==z.read('sprint8022/'+key),filename
assert (R/'negative.rc').read_text()=='0'
neg=read('b01-negative.json')
assert len(neg)==15 and all(v['rejected'] and v['independent_ok'] and v['validation_exit']==v['checks_exit']==v['audit_exit']==1 for v in neg.values())
assert set(neg)==set(read('../B01R2/b01-negative.json'))
for mode,v in neg.items():
 if mode.startswith('b01r2-'):
  k='13-BLOB#7' if 'nonexistent' in mode else '13-TEXT#B7'
  assert v['check_links_exit']==1 and v['check_links_errors']==probe[k]['errors'] and v['check_links_ok']
  assert v['independent_default_citable']['P2-T-TEXT.content-length'] is True and not v['behavior']['count']
print('B01R3 verified. Cards',len(read('patch.json')['cards']),'negatives',len(neg),'selftests',len(cases),'independent probes',len(probe))
assert json.loads(subprocess.check_output([sys.executable,'-B',str(R/'correct_manifest.py')]))==read('reuse-manifest.corrected.json')
