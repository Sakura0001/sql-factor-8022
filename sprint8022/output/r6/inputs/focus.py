from pathlib import Path
import sys,csv,json,collections
D=Path(__file__).resolve().parent
sys.path.insert(0,str(Path.cwd()))
import lookup
cat=lookup.rows('branches')
B={b['branch_id']:b for r in cat for b in r['branches']}
ev={str(f):json.loads(f.read_text()) for f in Path('work/evidence').rglob('*.json')}
steps={(run,s['seq']):s for run,d in ev.items() for s in d['steps']}
res={'r5_runs':0,'r5_steps':0,'raw_issues':[],'bad_criteria':[],'no_behavior':{},'binary':{},'scenarios':{},'lookup':{}}
registry={r['path'] for r in csv.DictReader(open('output/evidence-r5.tsv'),delimiter='\t')}
for path,e in ev.items():
 if path not in registry:continue
 res['r5_runs']+=1
 if e.get('server_died') or e.get('aborted'):res['raw_issues'].append(path)
 for s in e['steps']:
    res['r5_steps']+=1
    if (s.get('expect_errno') is not None and s['errno']!=s['expect_errno']) or (s.get('expect_rows') is not None and s.get('rows')!=s['expect_rows']):res['raw_issues'].append([path,s['seq']])
for r in cat:
 if not any(b['citation']=='behavior' for b in r['branches']):res['no_behavior'].setdefault(r['category'],[]).append(r['id'])
for bid,b in B.items():
 if b['citation']!='behavior': continue
 for x in b['claim_review']['criteria_steps']:
    s=steps[x['run'],x['seq']]
    if not any(s.get(k)!=None for k in ['expect_errno','expect_rows']) or (s.get('expect_errno') is not None and s['errno']!=s['expect_errno']) or (s.get('expect_rows') is not None and s.get('rows')!=s['expect_rows']):res['bad_criteria'].append([bid,x])
res['criteria_coverage']={}
res['factor_criteria_missing_from_branch_lookup']=[]
res['fact_criteria_mismatch']=[]
for r in csv.DictReader(open('output/r4/binary-varbinary-factors.tsv'),delimiter='\t'):
 if r['fact_citation']!='behavior': continue
 refs={(v.split('#')[0],int(v.split('#')[1])) for v in r['criteria_refs'].split(';')}
 c={(e['run'],e['seq']) for i in r['branch_ids'].split(';') for e in B[i]['claim_review']['criteria_steps']}
 for key in refs:
    x=steps[key]
    if (x.get('expect_rows') is not None and x.get('rows')!=x['expect_rows']) or (x.get('expect_errno') is not None and x.get('errno')!=x['expect_errno']) or (x.get('expect_rows') is None and x.get('expect_errno') is None):res['fact_criteria_mismatch'].append([r['factor_id'],key])
 res['binary'][r['factor_id']]=dict(fact=r['fact'],refs=sorted(refs),linked_to_branch_criteria=len(c&refs))
 if not refs & c:res['factor_criteria_missing_from_branch_lookup'].append(r['factor_id'])
for sc in json.loads(Path('output/r3/scenarios.json').read_text())['scenarios'][:10]:
 replay=ev['work/evidence/R4/replay/'+sc['id']+'.json']['steps']
 assert len(sc['steps'])==len(replay)
 res['scenarios'][sc['id']]=[x['label'] for x,s in zip(sc['steps'],replay) if s['sql']!=x['sql'] or s['errno']!=x.get('expect_errno',0) or ('expect_rows' in x and s['rows']!=x['expect_rows'])]
res['ambiguous']=[]
res['automatic']=collections.Counter()
for bid,b in B.items():
 if b['citation']!='behavior':continue
 cr=b['claim_review']
 if cr.get('source')=='rule':res['automatic'][bid.split('-')[0]]+=1
 grouped={}
 for key in cr['criteria_steps']:
    s=steps[key['run'],key['seq']]
    grouped.setdefault(s['sql'],set()).add(s.get('errno'))
 for sql,codes in grouped.items():
    if len(codes)>1:res['ambiguous'].append(dict(branch=bid,statement=sql,errno=list(codes),facts=cr['target_facts']))
for eid in ['BINARY','VARBINARY','CREATE TABLE','ALTER TABLE','INSERT','INSERT ON DUPLICATE KEY UPDATE','SHOW CHARACTER SET','SHOW COLLATION','SET CHARACTER SET','SET NAMES','CHARACTER SET','字符集','13/15.1-ALTER-TABLE#B1','15.1-ALTER-TABLE#B1']:
 q=lookup.query(eid,proof=True,step_limit=10000,citation='behavior')
 lines=q['evidence']['steps']
 res['lookup'][eid]=dict(count=q['count'],total=len(lines),criteria=sum(x['is_criterion'] for x in lines),sources=sorted({x['run'] for x in lines}),first20_chars=len(json.dumps(lookup.query(eid,proof=True,citation='behavior'),ensure_ascii=False)))
for t in ['SHOW CHARACTER SET','SHOW COLLATION','SET NAMES','SET CHARACTER SET','utf8mb4','gb18030','尾随零','生成列']:
 print(t,lookup.query(t)['count'],lookup.query(t,search=True)['count'])
for eid in ['13-BINARY','13-VARBINARY']:
 res['lookup'][eid]=lookup.query(eid,branches=True,proof=True,citation='behavior')['items'][0]['detail']['omissions']
res['lookup']['VARBINARY#B4']=B['13-VARBINARY#B4']['claim_review']['target_facts']
res['registry_not_unique']=len(ev)-len({x['run_id'] for x in ev.values()})
res['new_mismatches']=[(k,s['seq']) for k in registry for s in ev[k]['steps'] if s.get('errno_ok')==False or s.get('rows_ok')==False]
(D/'focus.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
print({k:res[k] for k in ['r5_runs','r5_steps','raw_issues','bad_criteria','fact_criteria_mismatch','factor_criteria_missing_from_branch_lookup','scenarios','automatic','registry_not_unique','new_mismatches']})
print(len(res['ambiguous']),str(res['ambiguous'][:2])[:500])
