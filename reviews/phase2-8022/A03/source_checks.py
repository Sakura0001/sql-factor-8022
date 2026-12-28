from pathlib import Path
import json,hashlib,subprocess,sys
D=Path(__file__).resolve().parent
F=D.parents[2]
out={'sealed_runs':{},'lookups':{},'claims':{},'q03':[]}
raw=[json.loads(x) for x in Path('phase2/deep/raw-cases.jsonl').read_text().splitlines()]
for d in sorted({(F/x['original_project_path']).parent for x in raw}):
 assert F/'evidence/mysql-8.0.22' in d.resolve().parents
 mf=json.loads((d/'manifest.json').read_text())
 assert mf['run_id']==d.name
 for f in mf['files']:
  p=d/f['path']
  assert p.resolve().parent==d and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
 env=json.loads((d/'environment.json').read_text())
 assert env['version_check']['raw_version']==env['server']['VERSION()']=='8.0.22'
 assert any(type(x)==dict and x.get('mysqld_sha256')=='e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c' for x in env.values())
 out['sealed_runs'][d.name]=len(mf['files'])
def cli(*args):
 return json.loads(subprocess.check_output([sys.executable,'-B','lookup.py',*args],timeout=15))
for q in ['BINARY','VARBINARY','VARCHAR','NULL','NEW.g','NEW.b','V02','CHARACTER_LENGTH','MID','SUBSTRING','SUBSTR']:
 a=cli('--phase2',q,'--proof')
 out['lookups'][q]=[[x['id'],x['phase2']['citable']] for x in a['items']]
 if q in ('BINARY','VARBINARY','VARCHAR'):assert 'P2-T-'+q in [v[0] for v in out['lookups'][q]]
 if q in ('NEW.g','V02'):assert cli('--phase2',q,'--citation','behavior')['count']==0
 if q in ('MID','SUBSTRING','SUBSTR'):assert out['lookups'][q]==[['P2-F-SUBSTRING',True]]
 if q=='SUBSTRING':
  facts={f['fact_id'].split('.')[-1]:f['resolved_steps'] for f in a['items'][0]['phase2']['facts']}
  def setup(s):
   return [x['sql'] for x in raw[s['raw_case_index']]['case']['steps'][:3]]
  q03=facts['omitted-length-vs-null']
  assert len(q03)==2 and setup(q03[0])==setup(q03[1])
  for s,sql,value in zip(q03,['SUBSTRING(b, -1)','SUBSTRING(b, -1, NULL)'],[{'t':'str','v':'00'},{'t':'null'}]):
   assert s['sql']==f'SELECT HEX({sql}) FROM t' and s['actual']['rows']==s['expected']['rows']==[[value]]
   out['q03'].append([setup(s),s['sql'],s['actual']['rows']])
  syn=facts['syntax-equivalence']
  cases={x['case_id'] for x in syn}
  for cid in cases:
   a1,a2=[s for s in syn if s['case_id']==cid]
   assert a1['actual']['rows']==a2['actual']['rows'] and (' FROM ' in a2['sql'].split('))')[0])!=(' FROM ' in a1['sql'].split('))')[0])
  alias=facts['alias-equivalence']
  bases=[s for s in alias if 'SUBSTRING(' in s['sql']]
  for s in alias:
   if s in bases:continue
   sql=s['sql'].replace('MID(','SUBSTRING(').replace('SUBSTR(','SUBSTRING(')
   same=[t for t in bases if t['sql']==sql and setup(s)==setup(t) and t['actual']['rows']==s['actual']['rows']]
   assert len(same)==1
  out['q01']={'syntax_steps':len(syn),'pairs':len(cases),'alias_steps':len(alias)-len(bases),'baselines':len(bases)}
for c in json.loads(Path('phase2/claims/selected-deep-claims.json').read_text())['claims']:
 x=cli('--claim',c['claim_id'],'--citation','behavior')
 if x.get('citable') and c['selected_evidence_count']<c['source_evidence_count']:out['claims'][c['claim_id']]=[c['selected_evidence_count'],c['source_evidence_count']]
 if c['status']=='conflict': assert not x['citable'] and not x['steps']
print(out)
(D/'source_checks.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
