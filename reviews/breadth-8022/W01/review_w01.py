"""Run after source review, given clean copy root containing breadth-work/w01 and its dependencies."""
import sys, json, tempfile, shutil, collections, subprocess
from pathlib import Path
root=Path(sys.argv[1]).resolve()
w=root/'breadth-work/w01'
base=Path(__file__).parent
sys.path.insert(0,str(w/'tools'))
from lookup_w01 import W01
x=W01()
b=json.loads((base/'source-baseline.json').read_text())
original={r['id']:r for r in json.loads((root/'breadth-8022/official/help-8.0.22.json').read_text())['rows']}
assert len(x.help)==len(original) and {h['help_id'] for h in x.help}==set(original)
assert len(x.sections)==len(b['sections']) and {(r['node'],r['section']) for r in x.sections}=={(r['node'],r['section']) for r in b['sections']}
assert all(x.section(r['node'])['section']==r['section'] and x.section(r['section'])['node']==r['node'] for r in b['sections'])
for i,h in original.items():
 for key in (i,h['name']):
  got=x.help_topic(key)
  assert got['help_id']==i and all(got[k]==h[k] for k in ('name','category','url'))
routes=0
for key,e in x.eff.items():
 assert e['verification']==x.cat[key]['verification']
 for q in [key,e['name']]+e['aliases']:
  assert key in {v['id'] for v in x.locate(q)},(key,q)
  routes+=1
for kind in {v['kind'] for v in x.cat.values()}:
 assert {v['id'] for v in x.locate('',kind)}=={k for k,v in x.cat.items() if v['kind']==kind}
def sample(*args):
 p=subprocess.run([sys.executable,'-B',str(w/'tools/lookup_w01.py'),*args],capture_output=True,text=True,timeout=15)
 assert p.returncode==0
 return json.loads(p.stdout)
probes={q:[v['id'] for v in sample(q)['items']] for q in b['probes']}
for q,ids in b['probes'].items():assert set(ids)<=set(probes[q])
report=dict(routes=routes,sections=len(x.sections),topics=len(original),probes=probes,
 missing_nodes=[(r['help_id'],r['name'],r['manual_node']) for r in x.help if r['manual_node'] and r['manual_node'] not in x.toc],
 ambiguous_primary=[(r['help_id'],r['name'],r['w00_primary'],r['proposed_links']) for r in x.help if r['status']=='primary' and set(r['w00_primary'])!=set(r['proposed_links'])],
 excluded={},examples={},negative={})
for i in (28,54,81,120,181,417,494,512,539,544,617,624):
 r=sample('--help-topic',str(i))
 report['examples'][i]=dict(name=r['name'],node=r['manual_node'],section=r['manual_section'],returned=[e['id'] for e in r['entries']])
for e in x.cat.values():
 if e['kind']!='excluded':continue
 k=e['id'].split('.',1)[1]
 r=sample('--section',k,'--full')
 report['excluded'][k]={v['id']:sum(b['citation']=='behavior' for b in v.get('branches',[])) for v in r['entries']}
for i,mod in [('real_id_swap',{'proposed_links':['fn.SUM']}),('unknown_node',{'manual_node':'MISSING_8022'}),('evidence_promotion',{'evidence_level':'behavior'})]:
 with tempfile.TemporaryDirectory() as td:
  dest=Path(td)/'w01'
  shutil.copytree(w,dest)
  p=dest/'data/help-map.jsonl'
  rows=[json.loads(s) for s in p.read_text().splitlines()]
  row=next(r for r in rows if r['help_id']==81)
  assert all(row[k]!=v for k,v in mod.items())
  row.update(mod)
  p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
  p=subprocess.run([sys.executable,'-B',str(w/'tools/verify_w01.py'),'--w01',str(dest),'--out',str(dest/'result.json')],timeout=60,capture_output=True,text=True)
  result=json.loads((dest/'result.json').read_text())
  y=W01(w01=dest)
  assert [v['id'] for v in y.locate('ABS')]==['fn.ABS']
  report['negative'][i]=dict(mod=mod,exit=p.returncode,errors=result['errors'][:3],visible={k:y.help_topic('81')[k] for k in mod},control='fn.ABS')
print(json.dumps(report,ensure_ascii=False,indent=2))
