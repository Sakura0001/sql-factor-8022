"""Read-only independent checks from sprint8022/."""
from pathlib import Path
import sys,json,csv,collections
D=Path(__file__).resolve().parent
sys.path.insert(0,str(Path.cwd()))
import lookup
C=collections.Counter
inv=json.loads((D/'inventory.json').read_text())
iv=json.loads(Path('output/r5/charset-collation-inventory.json').read_text())
sets={c['name']:c for c in iv['charsets']}
cols={c['name']:c for c in iv['collations']}
assert sorted(inv['character_sets'])==sorted([[n,c['default_collation'],c['maxlen']] for n,c in sets.items()])
assert sorted(inv['collations'])==sorted([[n,c['charset'],c['id'],c['pad_attribute']] for n,c in cols.items()])
res={'by_name':C(),'by_id':C(),'first_page_misses':[],'bad_refs':[]}
for kind,records in [('charset',sets),('collation',cols)]:
 for n,c in records.items():
  ident=kind+':'+n
  sel=lookup._charset_hits(n,True)
  if ident not in [i['id'] for i in sel[:12]]:res['first_page_misses'].append(ident)
  assert next(i for i in sel if i['id']==ident)[kind]==c
  res['by_name'][kind]+=1
  res['by_id'][kind]+=int(bool(lookup._charset_hits(ident,False)))
  if kind=='charset':
   assert sorted(c['collations'])==sorted(k for k,v in cols.items() if v['charset']==n)
   data=json.load(open(c['r5_run']))
   steps={s['seq']:s for s in data['steps']}
   st={k:steps[v] for k,v in c['r5_steps'].items()}
   assert n==st['connection']['sql'].split()[-1] and 'CHARACTER SET '+n+')' in st['create']['sql']
   assert c['connection_errno']==st['connection']['errno'] and c['connection_usable']==(st['connection']['errno']==0)
   assert st['read']['rows']==[[c['ascii_hex'],c['char_length'],c['octet_length'],c['read_collation']]] and st['meta']['rows']==[[c['metadata_column_type'],c['metadata_charset'],c['metadata_collation']]]
res['factor_citation']=C()
for f in lookup.query(factor='all',proof=True)['factors']:
 assert lookup.query(factor=f['factor_id'],proof=True)==f
 assert (f['fact_citation']=='behavior')==bool(f['criteria_steps'])
 for role in ('criteria','observation'):
  assert f[role+'_refs']==[s['run']+'#'+str(s['seq']) for s in f[role+'_steps']]
  for s in f[role+'_steps']:
   orig=json.load(open(s['run']))['steps'][s['seq']-1]
   for key in ('sql','seq','errno','rows','expect_rows','expect_errno'):
    if orig.get(key)!=s.get(key):res['bad_refs'].append([f['factor_id'],key])
 res['factor_citation'][f['fact_citation']]+=1
res['factor_behavior_requested']=C(f['fact_citation'] for f in lookup.query(factor='all',citation='behavior')['factors'])
res['card_fields_missing']={};res['run_reverse']={}
expected=collections.defaultdict(set);runmaps=collections.defaultdict(set);steps=set()
for card in lookup.rows('branches'):
 d=json.load(open('work/'+card['id']+'.json'))
 miss=[k for k in ('manual','syntax','branches','factors') if not d.get(k)]
 if miss:res['card_fields_missing'][card['id']]=miss
 for b in card['branches']:
  for e in b['evidence']:
   runmaps[e['run']].add(b['branch_id'])
   for seq in e['seq']: expected[e['run'],seq].add(b['branch_id'])
for f in Path('work/evidence').rglob('*.json'):
 for s in json.load(open(f))['steps']:steps.add((str(f),s['seq']))
res['run_reverse']['all_steps']=len(steps)
res['run_reverse']['overinclusive_if_single_seq']=sum(runmaps[r]!=expected[r,s] for r,s in steps)
res['run_reverse']['unreferenced_with_other_hits']=sum(bool(runmaps[r]) and not expected[r,s] for r,s in steps)
res['examples']=[]
for r,s in [('work/evidence/R2/dml-rest/r2-insert-odku.json',6),('work/evidence/R4/binary/binary-facts.json',5),('work/evidence/A/binary.json',10),('work/evidence/A/varbinary.json',4)]:
 q=lookup.query(run=r,seq=str(s))
 if 'steps' not in q:continue
 res['examples'].append(dict(run=r,seq=s,sql=q['steps'][0]['sql'],actual=[x['branch_id'] for x in q['referenced_by']],expected=sorted(expected[r,s])))
(D/'verify.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
print(json.dumps(res,ensure_ascii=False)[:1800])
