"""Read-only CLI checks on temporary project. Mutation tests edit disposable copies only."""
import sys,json,collections,shutil,subprocess,tempfile
from pathlib import Path
root=Path(sys.argv[1]).resolve()
w=root/'breadth-work'/'w02ar1'
scope=json.loads((Path(__file__).parent.parent/'W02A/scope.json').read_text())
def rows(p):return [json.loads(l) for l in p.read_text().splitlines()]
def cli(*a):
 p=subprocess.run([sys.executable,'-B',str(w/'tools/lookup_w02a.py'),*a],cwd=root,capture_output=True,text=True,timeout=10)
 return p.returncode,json.loads(p.stdout) if p.stdout.strip() else {}
sys.path.insert(0,str(w/'tools'))
from lookup_w02a import W02A
pkg=W02A(str(w.parent/'package/data'))
x=W02A()
assert pkg.branches==x.branches and pkg.topics==x.topics and pkg.nodes==x.nodes
r={'routes':0,'failures':[],'node_routes':0,'branch_routes':0,'bad_section_prefix':{},'not_linked_back':{},'missing_nodes':[]}
for t,aliases in scope['entries'].items():
 for key in [t,*aliases]:
  out=x.query(key,True);r['routes']+=1
  if not any(e['id']==t and e['branches']==x.branches_by[t] for e in out.get('topics',[])):r['failures'].append(key)
  assert pkg.query(key,True)==out
for n,v in {**scope['ddl'],**scope['cross_refs']}.items():
 res=x.by_node(n,True);sec=v['section'];s=x.by_section(sec,True)
 assert res==pkg.by_node(n,True) and s==pkg.by_section(sec,True)
 assert res['node']['section']==sec and n in [a['node'] for a in s['nodes']]
 r['node_routes']+=1
 wrong=[a['section'] for a in s['nodes'] if a['section']!=sec and not a['section'].startswith(sec+'.')]
 if wrong:r['bad_section_prefix'][sec]=wrong
 for b in res['branches']:
  if b['entry_id'] not in res['node']['topics']:r['not_linked_back'].setdefault(n,[]).append(b['id'])
for b in x.branches:
 out=x.query(b['id'],True)
 assert out==pkg.query(b['id'],True)
 assert out['branches']==[b]
 r['branch_routes']+=1
 if b['source_node'] not in x.node_by:r['missing_nodes'].append(b['id'])
r['nonempty']={k:sum(b[k] is not None and b[k]!=[] and b[k]!='' for b in x.branches) for k in ('values','default','order','conflicts','repeatable','dependencies')}
r['options']={}
for name in ['CONNECTION','PASSWORD','START TRANSACTION','COLUMN_FORMAT','SUBPARTITION','ON UPDATE','ON DELETE','SET DEFAULT','NO ACTION','MATCH','WITH PARSER','DISABLE ON SLAVE','AUTOEXTEND_SIZE','SECONDARY_ENGINE_ATTRIBUTE','ORDER BY','ALGORITHM','LINEAR','MAXVALUE','STORAGE','SRID','PRECEDES','FOLLOWS','WITHOUT VALIDATION']:
 ec,g=cli('--option',name)
 assert ec==0
 r['options'][name]=[b['id'] for b in g['branches']]
r['filters']={}
for p in [('--status','version_excluded'),('--version','8.0.29'),('--environment','ndb'),('--section','15.1.20.10','--full'),('--node','create-function'),('--node','invisible-columns'),('--section','15.1.2'),('--statement','CREATE TABLE'),('--name','NOT_A_REAL_DDL'),('--name','CREA')]:
 ec,g=cli(*p)
 bs=[b for t in g.get('topics',[]) for b in t.get('branches',[])]
 r['filters'][' '.join(p)]={'exit':ec,'topics':len(g.get('topics',[])),'unknown':g.get('unknown'),'nested_status':dict(collections.Counter(b['status'] for b in bs)),'top_level':len(g.get('branches',[])),'nodes':len(g.get('nodes',[])),'not_ndb':sum('ndb' not in b['environment'] for b in bs)}
r['negatives']={}
for case,field,value in [('template','template','SELECT 1'),('conflicts','conflicts',['15.1-INVALID#bogus']),('dependencies','dependencies',['15.1-DROP-VIEW']),('source','source_node','create-view')]:
 with tempfile.TemporaryDirectory() as temp:
  d=Path(temp)/'test'
  shutil.copytree(w,d)
  f=d/'data/branches.jsonl';bs=rows(f);b=next(b for b in bs if b['id']=='15.1-CREATE-TABLE#as-select');b[field]=value
  if case=='source':
   b['source_section']=x.node_by[value]['section']
  f.write_text(''.join(json.dumps(i)+'\n' for i in bs))
  p=subprocess.run([sys.executable,'-B',str(w/'tools/verify_w02a.py'),'--w02ar1',str(d),'--out',str(d/'result.json')],capture_output=True,text=True,timeout=40)
  r['negatives'][case]={'exit':p.returncode,'errors':json.loads((d/'result.json').read_text())['errors'][:2]}

cs=rows(w/'data/source-choices.jsonl')
mapped={bid for c in cs for bid in c['branch_ids']}
missing=set(x.branch_by)-mapped
r['mapping']={'records':len(cs),'topic_count':len({x.branch_by[i]['entry_id'] for i in mapped}),'linked':len(mapped),'no_choice_topics':[t['id'] for t in x.topics if not mapped.intersection(t['branch_ids'])],'no_choice_branches':sorted(missing)}
def collect(o):
 if isinstance(o,dict):
  if 'template' in o and 'entry_id' in o:yield o
  for v in o.values():yield from collect(v)
 if isinstance(o,list):
  for v in o:yield from collect(v)
r['recursive']={}
for opts in [('--section','15.1.20.10','--full'),('--node','invisible-columns','--full'),('--status','version_excluded','--full'),('--id','15.1-CREATE-TABLE','--status','version_excluded'),('--statement','CREATE TABLE','--status','version_excluded','--expand'),('--statement','CREATE TABLE','--expand'),('--version','8.0.29','--full'),('--environment','ndb','--full'),('--statement','ALTER TABLE','--option','ALGORITHM'),('--branch','15.1-CREATE-TABLE#base','--status','version_excluded')]:
 ec,obj=cli(*opts);by={v['id']:v for v in collect(obj)}
 r['recursive'][' '.join(opts)]={'exit':ec,'unique':len(by),'statuses':dict(collections.Counter(b['status'] for b in by.values())),'other_environment':sum('ndb' not in b['environment'] for b in by.values()),'other_version':sum(b.get('introduced')!='8.0.29' for b in by.values()),'entries':sorted({b['entry_id'] for b in by.values()})}
for case in ['delete_choice','mislink','template_other','wrong_dep_other']:
 with tempfile.TemporaryDirectory() as temp:
  d=Path(temp)/'test';shutil.copytree(w,d)
  def writefile(name,ls):(d/'data'/name).write_text(''.join(json.dumps(i)+'\n' for i in ls))
  if case in ['delete_choice','mislink']:
   ls=rows(d/'data/source-choices.jsonl')
   if case=='delete_choice':ls=[c for c in ls if c['key']!='create-table.forms']
   else:next(c for c in ls if c['key']=='create-table.forms')['branch_ids']=['15.1-DROP-VIEW#drop-one']
   assert '15.1-DROP-VIEW#drop-one' in x.branch_by
   for name in ['source-choices.jsonl','syntax-choices.jsonl']:writefile(name,ls)
  else:
   ls=rows(d/'data/branches.jsonl')
   b=next(b for b in ls if b['id']=='15.1-CREATE-TABLE#like')
   if case=='template_other':b['template']='SELECT 1'
   else:b['dependencies']=['15.1-DROP-VIEW']
   writefile('branches.jsonl',ls)
  p=subprocess.run([sys.executable,'-B',str(w/'tools/verify_w02a.py'),'--w02ar1',str(d),'--out',str(d/'result.json')],capture_output=True,text=True,timeout=40)
  r['negatives'][case]={'exit':p.returncode,'errors':json.loads((d/'result.json').read_text())['errors'][:2]}
print(json.dumps(r,ensure_ascii=False,indent=2))
