"""From extracted sprint8022. Read only candidate and sealed evidence. Write results alongside this script."""
import json,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parent
F=R.parents[2]
def read(p):return json.loads(Path(p).read_text())
def lines(p):return map(json.loads,Path(p).read_text().splitlines())
def query(k):
 x=json.loads(subprocess.check_output([sys.executable,'-B','lookup.py','--phase2',k,'--proof'],timeout=40))
 assert x['count']==1
 return x['items'][0]['phase2']
raw=list(lines('phase2/deep/raw-cases.jsonl'))
claims={c['claim_id']:c for c in read('phase2/claims/selected-deep-claims.json')['claims']}
branches={b['branch_id']:b for r in lines('output/branches.jsonl') for b in r['branches']}
out={'dangling':[],'controls':{},'timeline':{},'comparisons':{},'empty':{}}
for r in lines('phase2/records.jsonl'):
 k=r['id'][3:]
 if k not in read(R/'dispatch.json')['task_ids']:continue
 card=read(F/'phase2-work/b01r1'/k/'result.json')['evidence']
 if k.startswith('E-'):
  fs=r['findings']
  assert card['findings']==fs and r['old_level']=='observed' and not r['citable']
  for f in fs:
   assert all(f[j] for j in ['scope','r6_condition','deep_condition'])
  ids=[i for i in fs if i['verdict']=='citable']
  assert set(r['citable_claim_ids'])=={c for i in ids for c in i['claim_ids']}
  assert set(r['citable_fact_ids'])=={c for i in ids for c in i['fact_ids']}
  assert (r['verdict']=='citable')==bool(ids)
  if k in ['E-B06','E-V06','E-B02','E-V03']:
   assert not ids and all(i['verdict']=='observed' for i in fs)
   assert query(k)['findings']==fs
  out['controls'][k]=[r['verdict'],len(fs),len(ids)]
 if k.startswith('T-'):
  cmp=r['r6_comparison']['fact_comparison']
  assert cmp==card['r6_comparison']['fact_comparison']
  facts={f['fact_id']:f for f in r['facts']}
  assert set(facts)=={x['fact_id'] for x in cmp}
  for item in cmp:
   assert item['deep_conditions']==facts[item['fact_id']]['conditions']
   for rid in item['r6_branch_ids']:
    if rid not in r['r6_branch_ids'] or rid not in branches:
     out['dangling'].append([item['fact_id'],rid,rid in branches])
   assert item['claim_id'] in [e['claim_id'] for e in facts[item['fact_id']]['evidence']]
  out['controls'][k]=[len(cmp),len(r['r6_branch_ids'])]
for t,n,k,empty in [('binary',13,'E-B06','E-B02'),('varbinary',11,'E-V06','E-V03')]:
 p='work/evidence/A/'+t+'.json'
 run=read(p)
 seq=run['steps'][n-1:n+4]
 pre,err,mode,warn,post=seq
 assert pre['sql'].startswith('SELECT COUNT(') and err['errno']==1406 and not err['rows']
 assert mode['sql']=="SET SESSION sql_mode=''" and warn['sql']==err['sql'] and warn['warnings'][0][:2]==['Warning',1265]
 assert len(post['rows'])==pre['rows'][0][0]+1
 out['timeline'][k]={'source':p,'id':run['run_id'],'steps':[{j:s.get(j) for j in ['seq','sql','errno','rows','warnings']} for s in seq],'retrieved':[f['r6_condition'] for f in query(k)['findings']],'direct_read_after_1406':False}
 c=claims['clm.T-type-'+t+'.deep-len-m0-empty-and-overlong']
 out['empty'][empty]={'retrieved':query(empty)['findings'][-1]['deep_condition'],'steps':[[s['step_id'],s['sql'],s['actual']['errno'],s['actual']['rows']] for s in c['steps'][-4:]]}
for k,suffixes in [('T-TIMESTAMP',['declaration','range']),('T-JSON',['generated','invalid-json']),('T-CHAR',['trailing-overflow','comparison'])]:
 r=query(k)
 for cmp in r['r6_comparison']['fact_comparison']:
  if cmp['fact_id'].split('.')[-1] not in suffixes:continue
  c=claims[cmp['claim_id']]
  entry={'retrieved':cmp['note'],'deep':[],'r6':[]}
  out['comparisons'][cmp['fact_id']]=entry
  for s in c['steps']:
   raw_case=raw[s['raw_case_ref']['index']]
   env=read((F/raw_case['original_project_path']).parent/'environment.json')
   if s['sql'].startswith(('CREATE','INSERT')):
    entry['deep'].append([s['run_id'],s['step_id'],env['server']['@@time_zone'],s['sql'],s['actual']['errno']])
  for bid in cmp['r6_branch_ids']:
   for e in branches[bid]['evidence']:
    run=read(e['run'])
    for seq in e['seq']:
     s=run['steps'][seq-1]
     if s['errno'] in (3140,3141) or (k=='T-TIMESTAMP' and '2038' in s['sql']) or (k=='T-CHAR' and 'abcde' in s['sql']):
      entry['r6'].append([bid,run['run_id'],seq,run['server']['environment']['c1'][2],s['sql'],s['errno']])
(R/'trace.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
print('recorded',len(out['controls']),len(out['comparisons']))
