"""Run in a new extraction of B02. No SQL, no submission edits."""
import csv,hashlib,json,subprocess,sys,zipfile
from pathlib import Path
R=Path(__file__).resolve().parent
F=R.parents[2]
W=F/'phase2-work/b02r2'
def load(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def proof(c):
 data=json.loads(subprocess.check_output([sys.executable,'-B','lookup.py','--phase2',c,'--proof'],timeout=30))
 return [r['phase2'] for r in data['items']]
out={}
old={'B02R1':load(W/'reuse-manifest.json')['reused']['b02r1_cards']}
for g in old.values():
 for rec in g.values():assert sha(F/rec['path'])==rec['sha256']
out['old_cards']=sum(len(i) for i in old.values())
z=zipfile.ZipFile(F/load(R/'dispatch.json')['release'])
base=F/'phase2-work/candidate-b02r2'
assert len(z.namelist())==len(set(z.namelist()))
files={n for n in z.namelist() if not n.endswith('/')}
assert files=={str(p.relative_to(base)) for p in base.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='.DS_Store'}
for n in files:assert z.read(n)==(base/n).read_bytes()
out['files']=len(files)
records={r['id']:r for r in map(json.loads,open('phase2/records.jsonl'))}
coll={r['name']:r for r in csv.DictReader(open('output/r5/collations.tsv'),delimiter='\t')}
out['stock']=len(coll)
out['cards']={}
for k in load(R/'dispatch.json')['task_ids']:
 card=load(W/k/'result.json'); ev=card['evidence']
 record=records['P2-'+k]
 assert all(ref in records for ref in record['links']['types'])
 assert ev['record_id']==record['id'] and all(ev[x]==record[x] for x in ['manual','syntax','objects','inputs'])
 assert ev['manual']['url'].startswith('https://dev.mysql.com/doc/refman/8.0/en/')
 assert card['untested_reasons']==record['gaps']
 hits=proof(k)
 assert [v['id'] for v in hits]==[record['id']]
 v=hits[0]
 assert v['validation']['valid']
 data=out['cards'][k]={'name_hits':[h['id'] for h in proof(record['name'])],'facts':{}}
 assert len(ev['facts'])==len(record['facts'])
 for f,orig in zip(ev['facts'],record['facts']):
  assert all(x==orig[n] for n,x in f.items())
  a,b=f['evidence']
  assert a['run_id']!=b['run_id'] and a['seqs']==b['seqs']
  seq=a['seqs']
  data['facts'][f['fact_id']]=seq
  if k=='C00':
   steps=load(a['path'])['steps']
   ss=[steps[i-1] for i in seq[4:]]
   name=ss[2]['rows'][0][0]
   e=coll[name]
   stock=load(e['source'])['steps'][int(e['source_seq'])-1]['rows']
   row,=[x for x in stock if x[0]==name]
   assert row[2]==f['conditions']['collation_id'] and row[6]==f['conditions']['pad_attribute']
   if name!='binary':assert 'sortlen='+str(row[5]) in f['statement']
   bins=name=='binary'
   assert ('VARBINARY(20)' if bins else 'COLLATE '+name) in ss[0]['sql']
   seed={i+1:x for i,x in enumerate(['41','4120','412020','61','42'] if bins else ['41','61','4120','412020','42'])}
   groups=[list(map(int,ids.split(','))) for n,ids in ss[5]['rows']]
   assert sorted(sum(groups,[]))==sorted(seed)
   for i,flags in enumerate(ss[3]['rows'],1):
    test_ids=[1,2,4,5] if bins else [1,2,3,4,5]
    assert flags==[i]+[int(j in next(g for g in groups if i in g)) for j in test_ids]
   data.setdefault('inventory',{})[name]={'id':row[2],'sortlen':row[5],'pad':row[6],'groups':groups,'sorted_hex':ss[4]['rows'],'input_errno':ss[6]['errno'],'unique_errno':[s['errno'] for s in ss[-3:]]}
out['questions']={q:[v['id'] for v in proof(q)] for q in ['Q09','Q10','Q13','Q14','Q15','Q19']}
(R/'cards.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print(out['files'],out['stock'],out['old_cards'],len(out['cards']),out['questions'])
