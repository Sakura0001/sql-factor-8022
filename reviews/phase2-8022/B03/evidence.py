"""Run from a fresh B01 extraction. Record source links, independent oracles and conditional discrepancies."""
import json,sys,subprocess,csv
from pathlib import Path
R=Path(__file__).resolve().parent
def read(p):return json.loads(Path(p).read_text())
def rows(p):return map(json.loads,Path(p).read_text().splitlines())
def query(q):
 a=json.loads(subprocess.check_output([sys.executable,'-B','lookup.py','--phase2',q,'--proof'],timeout=45))
 assert a['count']==1,q
 item=a['items'][0]['phase2']
 assert item['validation']['valid']
 return item
records={r['id']:r for r in rows('phase2/records.jsonl')}
factors={r['factor_id']:r for r in csv.DictReader(open('output/r4/binary-varbinary-factors.tsv'),delimiter='\t')}
claims={c['claim_id']:c for c in read('phase2/claims/selected-deep-claims.json')['claims']}
branches={b['branch_id']:b for r in rows('output/branches.jsonl') for b in r['branches']}
details={}
for k in read(R/'../B01R3/dispatch.json')['task_ids']:
 r=query(k)
 assert r['id']=='P2-'+k
 d=details[k]={}
 if k.startswith('T-'):
  assert len(r['facts'])>=3 and any(x['fact_id'].endswith('.generated') for x in r['facts'])
  assert set(r['r6_branch_ids'])=={s for s in branches if s.startswith('13-'+k[2:]+'#')}
  for b in r['r6_comparison']['branches']:
   assert all(b[j]==branches[b['branch_id']][j] for j in ['form','citation','status'])
  assert all(isinstance(g,str) for g in r['gaps'])
  assert len(r['r6_comparison']['fact_comparison'])==len(r['facts'])
  d['branches']=r['r6_branch_ids']
  for f in r['facts']:
   assert f['citable']
   for e in f['evidence']:
    c=claims[e['claim_id']]
    assert c['status']=='verified' and c['package']=='T-type-'+k[2:].lower()
    assert c['source_evidence_count']==len(c['steps']) and all(s['verdict']=='match' for s in c['steps'])
    assert set(e['step_ids'])=={s['step_id'] for s in c['steps']},f['fact_id']
    d[f['fact_id']]=[e['claim_id'],c['statement']==f['statement'],len(e['step_ids'])]
 if k.startswith('E-'):
  assert not r['citable'] and r['old_level']==factors[k[2:]]['fact_citation']=='observed'
  refs=set(factors[k[2:]]['observation_refs'].split(';'))
  assert refs==set(r['observation_refs'])=={s for f in r['findings'] for s in f['observation_refs']},k
  d['observations']={}
  for ref in sorted(refs):
   p,i=ref.split('#')
   run=read(p)
   s=run['steps'][int(i)-1]
   assert s['seq']==int(i) and run['server']['version']=='8.0.22'
   d['observations'][ref]=[run['run_id'],s['sql'],s['errno'],s.get('warnings'),s['rows']]
  d['findings']=[]
  for f in r['findings']:
   sources=[]
   for cid in f['claim_ids']:
    c=claims[cid]
    if f['verdict']=='citable':assert c['status']=='verified'
    sources.append([cid,c['conditions'],[s['sql'] for s in c['steps'] if 'INSERT' in s['sql']]])
   d['findings'].append([f['item'],f['verdict'],f['match_type'],sources,f['fact_ids']])
 if k=='X06':
  assert query('Q10')['id']==r['id']
  for tag in 'ab':
   data=read('phase2/evidence/runs/x06-overlong-'+tag+'.json')
   st=data['steps']
   assert st[-1]['sql']=='DROP DATABASE x06' and st[-1]['errno']==0
   for off,mode in [(4,'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION'),(21,'')]:
    assert st[off]['rows']==[[mode]]
    for i,op in enumerate(['INSERT','UPDATE','INSERT IGNORE']):
     action=off+5+5*i
     ddl,seed,before,s,after=st[action-4:action+1]
     assert 'VARBINARY(4)' in ddl['sql'] and s['sql'].startswith(op+' ') and "X'4142434445'" in s['sql']
     update=i==1
     prev=[[1,'4142',2,0]] if update else [[1,'41',1,0]]
     rejected=bool(mode and i!=2)
     dst=prev if rejected else ([[1,'41424344',4,0]] if update else prev+[[2,'41424344',4,0]])
     assert before['rows']==prev and after['rows']==dst and s['errno']==(1406 if rejected else 0)
     assert [w[:2] for w in s['warnings']]==([['Error',1406]] if rejected else [['Warning',1265]])
     fact,=[f for f in r['facts'] if any(a['run_id']==data['run_id'] and a['seqs']==[off,off+1,action-3,action-2,action-1,action,action+1] for a in f['evidence'])]
     assert fact['conditions']['sql_mode']==mode
     d.setdefault(data['run_id'],[]).append([fact['fact_id'],action,s['sql'],prev,s['errno'],s['warnings'],dst])
q=query('Q09')
assert q['id']=='P2-Q09' and len(q['facts'])==4 and q['gaps']
r5=read('work/evidence/R5/charset/charset-boundaries.json')
s=r5['steps']
assert s[2]['sql']=='SET NAMES utf8mb4'
for i,ch,codec,cs in [(6,'😀','utf8','utf8mb4'),(13,'中','gbk','gbk')]:
 assert 'VARCHAR(20) CHARACTER SET '+cs in s[i-3]['sql'] and ch in s[i-2]['sql']
 b=ch.encode(codec)
 assert s[i-1]['rows']==s[i-1]['expect_rows'] and s[i-1]['rows'][0][:3]==[b.hex().upper(),len(ch),len(b)]
assert '😀' in s[13]['sql'] and s[13]['errno']==s[13]['expect_errno']==1366
try:'😀'.encode('gbk')
except UnicodeEncodeError:pass
else:raise AssertionError
v=claims['clm.T-type-varchar.length-functions']
assert '中'.encode().hex().upper() in str(v['steps'][-1]['actual']['rows'])
details['Q09']={'run':r5['run_id'],'steps':[[s[i-1]['sql'],s[i-1]['rows'],s[i-1]['errno']] for i in [3,4,5,6,11,12,13,14]],'deep':v['claim_id'],'gaps':q['gaps']}
(R/'evidence.json').write_text(json.dumps(details,ensure_ascii=False,indent=2))
print('checked',len(details),'including Q09')
