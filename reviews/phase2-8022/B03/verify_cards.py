import json,sys,zipfile,hashlib,collections,subprocess
from pathlib import Path
R=Path(__file__).resolve().parent
F=R.parents[2];W=F/'phase2-work';B=W/'b03'
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(name,data):(R/name).write_text(json.dumps(data,ensure_ascii=False,indent=2))
tasks={t['id']:t for t in map(json.loads,open(F/'docs/phase2-8022/tasks.jsonl')) if t['wave']=='B'}
manifest=read(B/'reuse-manifest.json')
log=read(B/'logs/command-results.json')
assert sha(W/'releases/mysql-8022-p2-b03.zip')==log['release_sha256']
assert log['candidate_digest']==log['clean_digest_before']==log['clean_digest']
cmds={x['id']:x for x in log['commands']}
assert len(cmds)==len(log['commands']) and not any(x['exit_code'] for x in cmds.values())
assert sha(F/manifest['g1']['path'])==manifest['g1']['sha256']
rs={v['id']:v for v in map(json.loads,open('phase2/records.jsonl'))}
old=zipfile.ZipFile(W/'releases/mysql-8022-p2-b02r2.zip')
orig={r['id']:r for r in map(json.loads,old.read('sprint8022/phase2/records.jsonl').splitlines())}
assert all(rs[r]==dict(v,schema='p2-b03-record/1') for r,v in orig.items())
for n in old.namelist():
 if n.startswith('sprint8022/phase2/evidence/') and not n.endswith('/'):assert old.read(n)==Path(n.split('/',1)[1]).read_bytes()
out={};errors=[];refs={};used=collections.defaultdict(set);warnings=[];miss=[];used_ids=set()
for c in manifest['cards']+[{'path':'phase2-work/b03/G2/result.json','sha256':sha(B/'G2/result.json')}]:
 p=F/c['path'];assert sha(p)==c['sha256']
 d=read(p);k=d['task_id']
 assert k in tasks and k not in out and d['target']=='8.0.22' and d['status']=='done'
 out[k]={'path':c['path'],'sha256':c['sha256'],'commands':len(d['verification'])}
 if any(v['exit_code']!=0 for v in d['verification']):errors.append([k,'rc'])
 if not all((F/s).exists() for s in d['sources']):errors.append([k,'source'])
 if k=='G2':assert set(d['dependencies'])==set(tasks[k]['depends_on']);continue
 r=rs['P2-'+k]
 result=json.loads(subprocess.check_output([sys.executable,'-B','lookup.py','--phase2',k,'--proof'],timeout=40))
 out[k]['hits']=[i['id'] for i in result['items']]
 if out[k]['hits']!=[r['id']]:errors.append([k,'hits'])
 if r['id'] in orig:continue
 ev=d['evidence']
 if set(d['dependencies'])!=set(tasks[k]['depends_on']):errors.append([k,'deps'])
 assert all((Path('work')/(v+'.json')).is_file() for v in r['r6_entry_ids'])
 assert all(all(f[t]==v for t,v in g.items()) for f,g in zip(r['facts'],ev['facts'])) and len(r['facts'])==len(ev['facts'])
 out[k]['template']={i:r[i] for i in ('syntax','objects','inputs','factor_ids','links')}
 for f in r['facts']:
  fid=f['fact_id'];a,b=f['evidence'];assert a['run_id']!=b['run_id'] and a['seqs']==b['seqs'] and a['step_labels']==b['step_labels']
  assert fid not in refs;refs[fid]=[a['spec'],a['seqs'],a['run_id'],b['run_id'],f['statement']]
  for e in [a,b]:
   raw=read(e['path']);spec=read(e['spec']);o=read(e['criteria_path']);case=o['cases'][fid]
   assert o['target']==raw['server']['version']=='8.0.22' and o['build']==raw['server']['mysqld_sha256']==r['build']
   assert o['spec']==e['spec'] and e['criteria_case']==fid and raw['run_id']==e['run_id']
   used_ids.add(raw['run_id'])
   assert case['conditions']==f['conditions'] and list(case['steps'])==e['step_labels']
   for n,l in zip(e['seqs'],e['step_labels']):
    s=raw['steps'][n-1];decl=spec['steps'][n-1];exp=case['steps'][l]
    assert s['seq']==n and s['label']==decl['label']==l and s['conn']==decl.get('conn','c1')
    assert exp['sql']==s['sql']==decl['sql'] and exp['errno']==s['errno']==decl['expect_errno']
    assert exp.get('rows')==s['rows']==decl.get('expect_rows')
    if 'warning_count' in exp:assert exp['warning_count']==s['warning_count'] and exp['warnings']==[v[:2] for v in s['warnings']]
    elif s.get('warning_count') and e==a:warnings.append([fid,n,[v[:2] for v in s['warnings']]])
    used[e['spec']].add(n)
assert set(tasks)==set(out)
for p,ns in used.items():
 if 'b03' in p:miss.extend([[p,x['label']] for i,x in enumerate(read(p)['steps'],1) if i not in ns])
save('cards.json',dict(cards=out,errors=errors,refs=refs,unbound=miss,unprotected=warnings,runs=sorted(used_ids),commands=len(cmds)))
print(len(out),len(refs),len(used_ids),errors,miss,warnings)
