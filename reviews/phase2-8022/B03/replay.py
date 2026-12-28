import json,sys,subprocess
from pathlib import Path
R=Path(__file__).resolve().parent
def lookup(args):
 assert all(isinstance(t,str) and (not t.startswith('-') or t in ('--phase2','--proof','--branch','--run','--seq','--factor','--citation','--search','--claim')) and '..' not in t and not t.startswith('/') for t in args)
 return json.loads(subprocess.check_output([sys.executable,'-B','lookup.py',*args],timeout=45))
def snap(d):
 if 'items' not in d:return d
 return {k:d.get(k) for k in ('mysql','count')}|{'hits':[dict(id=i['id'],branches=i.get('branches',[]),facts=[dict(id=f['fact_id'],citable=f['citable'],statement=f['statement'],steps=[[s.get('run_id'),s.get('seq'),s.get('conn'),s.get('errno')] for s in f.get('resolved_steps',[])]) for f in i.get('phase2',{}).get('facts',[])]) for i in d['items']]}
g=json.load(open('output/p2/g2-checks.json'))
res={}
for q,items in g['questions'].items():
 out=[]
 for v in items['queries']:
  a=v['args'];d=lookup(a);hit=[i['id'] for i in d.get('items',[])]
  if 'ids' in v:assert hit==v['ids']
  if 'count' in v:assert d.get('count')==v['count']
  if 'steps' in v:assert [[s['seq'],s['errno']] for s in d['steps']]==v['steps']
  if 'factor_id' in v:assert d['factor_id']==v['factor_id']
  out.append([a,snap(d)])
 res[q]=out
print(len(res),sum(map(len,res.values())))
(R/'replay.json').write_text(json.dumps(res,ensure_ascii=False,indent=1))
more={}
for args in [['--phase2','P2-X03.definition-insert','--proof','--citation','behavior'],['--phase2','P2-X04.after-new-g','--proof','--citation','behavior'],['--phase2','Q09','--proof'],['--phase2','Q10','--proof'],['--phase2','Q11'],['--phase2','生成列'],['--phase2','SUBSTRING'],['--phase2','ROW_NUMBER'],['--phase2','触发器'],['--phase2','NEW.g'],['--claim','clm.O-trigger-read-new-gen.new-g-allowed','--citation','behavior'],['--phase2','X13','--proof']]:
 d=lookup(args);more[' '.join(args)]=snap(d);print(args[1],d.get('count'),[r['id'] for r in d.get('items',[])],d.get('citable'))
(R/'additional.json').write_text(json.dumps(more,ensure_ascii=False,indent=1))
