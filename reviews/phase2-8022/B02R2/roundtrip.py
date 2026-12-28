"""Audit all public deep claim and fact routes from a fresh B02R2 extraction."""
import json,sys,subprocess,hashlib,zipfile
from pathlib import Path
D=Path(__file__).resolve().parent
W=D.parents[2]/'phase2-work'
old=zipfile.ZipFile(W/'releases/mysql-8022-p2-b01r3.zip')
def cli(*args):
 return json.loads(subprocess.check_output([sys.executable,'-B','lookup.py',*args],timeout=30))
def facts(lines):
 return {f['fact_id']:(r['id'],f) for r in map(json.loads,lines) for f in r['facts']}
was=facts(old.read('sprint8022/phase2/records.jsonl').splitlines())
now=facts(Path('phase2/records.jsonl').read_bytes().splitlines())
assert was.keys()<=now.keys()
bindings=json.loads(Path('phase2/fact-bindings.json').read_bytes())
assert set(bindings['facts'])==set(now)
claims=json.loads(Path('phase2/claims/selected-deep-claims.json').read_text())['claims']
assert {c['claim_id'] for c in claims}==set(bindings['claims'])
out={'unreachable':{},'facts':{},'claims':{},'observation':[]}
for fid,(rid,f) in now.items():
 if fid in was:assert was[fid]==(rid,f),fid
 assert bindings['facts'][fid]['evidence']==f['evidence']
 assert all(e['role'] for e in f['evidence'])
 x=cli('--phase2',fid,'--proof')
 if f['citation']=='behavior':
  y=cli('--phase2',fid,'--citation','behavior','--proof')
  if not x['count'] or not y['count']:
   out['unreachable'][fid]=dict(route=x['count'],behavior=y['count'],fallback=rid)
   x=cli('--phase2',rid,'--proof')
  else:
   assert y['count']==1 and any(a['fact_id']==fid and a['citable'] for a in y['items'][0]['phase2']['facts'])
 assert x['count']==1 and x['items'][0]['id']==rid,fid
 v=x['items'][0]['phase2']
 assert v['validation']['valid'] and v['target']=='8.0.22'
 rf,=[a for a in v['facts'] if a['fact_id']==fid]
 assert rf['resolved_steps'] and rf['citable']==(f['citation']=='behavior')
 out['facts'][fid]=[rid,rf['citable'],len(rf['resolved_steps'])]
 if not rf['citable']:
  assert not cli('--phase2',fid,'--citation','behavior')['count']
  out['observation'].append(fid)
for c in claims:
 cid=c['claim_id']
 x=cli('--claim',cid)
 y=cli('--claim',cid,'--citation','behavior')
 assert len(x['steps'])==c['selected_evidence_count']
 if c['source_evidence_count']>len(x['steps']):
  refs={fid for fid,(_,f) in now.items() if f['citation']=='behavior' and any(e.get('claim_id')==cid for e in f['evidence'])}
  for v in [x,y]:
   assert not v['citable'] and v['source_only'] and v['claim_citation']=='source_only'
   assert v['source_statement']==c['statement']!=v['statement']
   assert refs and set(v['package_facts'])==refs and all(out['facts'][i][1] for i in refs)
  out['claims'][cid]=['source_only',sorted(refs)]
 elif c['status']=='verified':
  assert x['citable'] and y['citable'] and y['statement']==c['statement'] and x['steps']==y['steps']
  out['claims'][cid]=['verified',len(y['steps'])]
 else:
  assert c['status'] in ('observed','conflict') and not x['citable'] and not y['citable'] and not y['steps']
  out['claims'][cid]=[c['status'],len(x['steps'])]
prior=zipfile.ZipFile(W/'releases/mysql-8022-p2-b01r3.zip')
assert facts(prior.read('sprint8022/phase2/records.jsonl').splitlines()).keys()<now.keys()
for p in Path('phase2/evidence').rglob('*.json'):
 if not p.name.startswith("p2-b02"):assert p.read_bytes()==prior.read('sprint8022/'+str(p))
print('verified fact routes',len(now),'citable',sum(row[1] for row in out['facts'].values()))
from collections import Counter
print('claim routes',Counter(v[0] for v in out['claims'].values()))
(D/'roundtrip.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
