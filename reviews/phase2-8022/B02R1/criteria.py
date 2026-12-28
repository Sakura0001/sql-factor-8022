"""Offline checks of B02R1 cases, including repeated metadata and SQL."""
from pathlib import Path
import sys,hashlib,zipfile,json
R=Path(__file__).resolve().parent
W=R.parents[2]/'phase2-work'
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=zipfile.ZipFile(W/'releases/mysql-8022-p2-b02.zip')
records={r['id']:r for r in map(json.loads,Path('phase2/records.jsonl').read_text().splitlines())}
w=W/'b02r1'
log=read(w/'logs/command-results.json')
assert sha(W/'releases/mysql-8022-p2-b02r1.zip')==log['release_sha256']
assert len({x['id'] for x in log['commands']})==len(log['commands']) and not any(x['exit_code'] for x in log['commands'])
assert log['clean_digest']==log['candidate_digest']==read(w/'reuse-manifest.json')['b02r1']['candidate_digest']
for n in old.namelist():
 if n.startswith('sprint8022/phase2/evidence/') and not n.endswith('/'):
  assert old.read(n)==Path(n.split('/',1)[1]).read_bytes()
coverage={}; refs={}; ids=set()
for card in read(R/'dispatch.json')['task_ids']:
 rec=records['P2-'+card]
 assert len(rec['facts'])>=3 and rec['target']=='8.0.22'
 for fact in rec['facts']:
  fid=fact['fact_id']
  assert fid not in refs
  a,b=fact['evidence']
  assert a['role']=='run-a' and b['role']=='run-b' and a['seqs']==b['seqs']
  assert a['spec']==b['spec'] and a['criteria_path']==b['criteria_path']
  for e in (a,b):
   assert e['criteria_case']==fid and e['seqs'][:4]==[1,2,3,4]
   actual=read(e['path']); spec=read(e['spec']); oracle=read(e['criteria_path'])
   ids.add(actual['run_id'])
   assert oracle['target']==actual['server']['version']=='8.0.22'
   assert oracle['spec']==e['spec'] and oracle['build']==actual['server']['mysqld_sha256']
   want=oracle['cases'][fid]
   assert want['conditions']==fact['conditions'] and list(want['steps'])==e['step_labels']
   for n,l in zip(e['seqs'],e['step_labels']):
    step=actual['steps'][n-1]; exp=want['steps'][l]; decl=spec['steps'][n-1]
    assert step['seq']==n and step['label']==decl['label']==l
    assert exp['sql']==step['sql']==decl['sql'] and exp['errno']==step['errno']==decl['expect_errno']
    assert exp.get('rows')==step['rows']==decl.get('expect_rows')
    if step['errno']==0 and step['warning_count']:
     assert exp['warning_count']==step['warning_count'] and exp['warnings']==[w[:2] for w in step['warnings']]
    coverage.setdefault(e['spec'],set()).add(n)
  refs[fid]=[a['spec'],a['seqs'],a['run_id'],b['run_id']]
for path,seqs in coverage.items():
 assert seqs==set(range(1,len(read(path)['steps'])+1)),path
extra='phase2/evidence/specs/p2-b02r1-extra.json'
original=W/'candidate-b02r1/sprint8022'/extra
assert sha(original)==sha(extra)
results=dict(commands=len(log['commands']),coverage={k:len(v) for k,v in coverage.items()},refs=refs,runs=sorted(ids),extra_spec_sha256=sha(extra),extra_mtime=original.stat().st_mtime)
print(len(refs),results['coverage'],len(ids))
(R/'criteria.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
