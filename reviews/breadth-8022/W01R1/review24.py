"""Run on isolated copies ONLY. root, subfolder in root/breadth-work, output path."""
from pathlib import Path
import sys, json, subprocess, tempfile, shutil, collections
root=Path(sys.argv[1]).resolve()
w=root/'breadth-work'/sys.argv[2]
sys.path.insert(0,str(w/'tools'))
from lookup_w01 import W01
x=W01()
baseline=json.loads((Path(__file__).parent.parent/'W01/source-baseline.json').read_text())
def rows(file):return [json.loads(t) for t in file.read_text().splitlines()]
def ids(rs):return sorted(e['id'] for e in rs)
cat=rows(root/'breadth-8022/data/catalog.jsonl')
original=json.loads((root/'breadth-8022/official/help-8.0.22.json').read_text())['rows']
assert len(x.eff)==len(cat) and len(x.help)==len(original)
errors=[]
result={'errors':errors,'sections':len(x.sections),'help':len(x.help),'entries':len(x.eff),'excluded':{},'negative':{}}
old=collections.defaultdict(set)
for e in cat:
 for a in [e['id'],e['name'],*e['aliases']]:old[a.upper()].add(e['id'])
queries=0
for e in cat:
 k=e['id']
 assert x.eff[k]['verification']==e['verification']
 for q in [k,e['name'],*x.eff[k]['aliases']]:
  out=x.locate(q)
  assert k in ids(out) and old.get(q.upper(),set())<=set(ids(out)),q
  queries+=1
for kind in {e['kind'] for e in cat}:
 assert ids(x.locate('',kind))==ids([e for e in cat if e['kind']==kind])
result['queries']=queries
result['probes']={q:ids(x.locate(q)) for q in baseline['probes']}
for q,expected in baseline['probes'].items():assert set(expected)<=set(result['probes'][q])
assert len(x.sections)==len(baseline['sections'])
for s in baseline['sections']:
 n=s['node'];idx=s['section']
 assert x.section(n)['section']==idx
 v=x.section(idx,True)
 assert v['node']==n
 assert set(v['help_topic_ids'])=={h['help_id'] for h in x.help if h['manual_node']==n}
 if v['version_excluded']:
  assert v['entries']==[] and not v['related_entries'] and '"branches"' not in json.dumps(v)
  ed=x.cat[v['excluded_entry_ids'][0]]['detail']
  result['excluded'][idx]={'expected_version':ed['introduced'],'shows_version':ed['introduced'] in json.dumps(v),'shows_source':ed['source'] in json.dumps(v)}
ambig={};second={};missing=0
for h in original:
 i=h['id']
 for key in (i,h['name']):
  got=x.help_topic(key)
  assert got['help_id']==i and all(got[k]==h[k] for k in ('name','category','url'))
  assert not got['manual_node'] or got['manual_node'] in x.toc
  assert got['evidence_level']=='documented_help'
  assert not set(ids(got['entries']))&set(ids(got['candidate_entries']))
  assert sorted(old[h['name'].upper()])==got['w00_exact']
  assert ids(got['entries'])==sorted(e['id'] for e in x.eff.values() if e.get('help_id')==i or i in e['w01']['help_secondary'])
 if got.get('w00_exact_or_alias')!=got['w00_exact']:missing+=1
 if got['primary_links'] and got['same_name_candidates']:ambig[i]=ids(got['entries'])
 if got['secondary_links']:second[i]=ids(got['entries'])
result.update(primary_with_candidates=ambig,secondary=second,missing_or_inconsistent_exact_or_alias=missing)
for a in x.release[0]['pairs']:
 assert ids(x.locate(a['old']))==ids(x.locate(a['new']))==[a['w00_entry']]
result['replication_source']=x.release[0]['source']
for key in ['15.1.20.10','15.2.4','14.5']:
 p=subprocess.run([sys.executable,'-B',str(w/'tools/lookup_w01.py'),'--section',key,'--full'],capture_output=True,text=True,timeout=30)
 assert p.returncode==0 and json.loads(p.stdout)['section']==key
if sys.argv[2]=='source':
 for case in ['proposed_links','secondary']:
  with tempfile.TemporaryDirectory() as t:
   dest=Path(t)/'copy'
   shutil.copytree(w,dest)
   f=dest/'data'/('help-map.jsonl' if case=='proposed_links' else 'corrections.jsonl')
   rr=rows(f)
   if case=='proposed_links':
    next(r for r in rr if r['help_id']==81)['proposed_links']=['fn.SUM']
   else:next(r for r in rr if r['id']=='corr.help.417')['add']['links']=['fn.SUM']
   f.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rr))
   p=subprocess.run([sys.executable,'-B',str(w/'tools/verify_w01.py'),'--w01',str(dest),'--out',str(dest/'results.json')],capture_output=True,text=True,timeout=60)
   y=W01(w01=dest)
   result['negative'][case]={'exit':p.returncode,'errors':json.loads((dest/'results.json').read_text())['errors'][:2],'help81':y.help_topic('81').get('error'),'sum_reverse':y.eff['fn.SUM']['w01']['help_secondary'],'control':ids(y.locate('ABS'))}
Path(sys.argv[3]).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
