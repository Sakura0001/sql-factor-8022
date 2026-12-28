"""Offline query for models. Reads local files only."""
import json,sys,re,argparse,functools
from tools.reading import project, rules
from tools.manual import BASE,OFF,nodes
def read(name):return [json.loads(s) for s in (BASE/'data'/(name+'.jsonl')).read_text().splitlines()]
def norm(x):return ' '.join(x.upper().strip().rstrip(';').split())
@functools.lru_cache(None)
def index():
 entries=project(read('catalog'))
 toc={r['node']:r for r in read('sections')}
 helps={x['id']:x for x in json.loads((OFF/'help-8.0.22.json').read_text())['rows']}
 return {r['id']:r for r in entries},toc,helps
def summary(e):return {k:e[k] for k in ['id','name','kind','category','verification','module'] if k in e}
def locate(q,kind=None,category=None,search=False,module=None):
 a=index()[0];name=norm(q)
 def match(e):
  if kind and kind!=e['kind'] or category and norm(category)!=norm(e['category']):return False
  if module and norm(module) not in (norm(e.get('module','')),norm(rules()['module_labels'].get(e.get('module'),''))):return False
  if not name:return True
  keys=[e['name'],e['id'],*e['aliases'],*e.get('case_terms',[])]
  if module or kind or category:keys.extend(e.get('linked_case_terms',[]))
  if search:
   return any(name in norm(k) for k in keys+[e['category'],e.get('syntax',''),e.get('limits','')])
  return name in {norm(k) for k in keys}
 found=[e for e in a.values() if match(e)]
 if name and (module or kind or category):
  found.sort(key=lambda e:name not in {norm(k) for k in [e['name'],e['id'],*e['aliases'],*e.get('case_terms',[])]})
 return found
def section(k):
 _,toc,_=index()
 if k not in toc:k=next((v['node'] for v in toc.values() if v['section']==k and k),None)
 if not k:return None
 return {**toc[k],'original':nodes()[k]}
def lookup(q='',kind=None,category=None,search=False,full=False,listing=False,module=None):
 a,toc,helps=index()
 es=locate(q,kind,category,search,module)
 if not q.strip() and not listing:raise ValueError('请指定查询名或 --list')
 items=[]
 for e in es:
  if listing or (search and not full):items.append(summary(e));continue
  v=dict(e)
  matches=[c for c in e.get('simple_cases',[]) if norm(q) in (norm(c['case_id']),norm(c['title']))]
  if matches:v['simple_cases']=matches
  v['server_help']=helps.get(e['help_id'])
  v['see_also']=[summary(a[i]) for i in e['related']]
  v['chapters']=[toc[k] for k in e['manual_nodes']]
  v['excluded_chapters']=[toc[k] for k in e['excluded_nodes']]
  if not full and 'branches' in e:
   v['branches']=[{k:b[k] for k in ('branch_id','form','citation','unknown')} for b in e['branches']]
  items.append(v)
 out=dict(target='MySQL 8.0.22',count=len(items),items=items,rule='8.0 系列手册含后续版本。8.0.22 HELP 是文档。prepare_only 仅预编译。R6 仅按 behavior 分支的 proof_scope 和前提引用，其他用法待验。无结果不代表不支持。')
 if full and not listing:
  related={k:a[k] for e in es for k in e['related'] if a[k]['kind']=='statement' and a[k] not in es}
  out['related_entries']=related
  keys=[]
  for e in es+list(related.values()):
   for k in e['manual_nodes']:
    if k not in keys:keys.append(k)
  out['official_8_0_series']={k:nodes()[k] for k in keys}
 return out
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('name',nargs='*')
 p.add_argument('--kind',choices=sorted(set(e['kind'] for e in index()[0].values())))
 p.add_argument('--category')
 p.add_argument('--module',help='按阅读版模块过滤语句，DDL / DML 写 / DQL 读，兼容 --category')
 p.add_argument('--full',action='store_true',help='含完整分支、关联语句及原文章节')
 p.add_argument('--list',action='store_true',help='列出全部名称，无默认分页')
 p.add_argument('--search',action='store_true',help='对名称、语法、限制做子串检索')
 p.add_argument('--section',help='按编号或节点原样读取手册，如 15.1.20.8')
 p.add_argument('--find',help='手册全文所在章节')
 p.add_argument('--help-topic',help='8.0.22 HELP 标题或编号')
 p.add_argument('--stats',action='store_true')
 args=p.parse_args()
 if args.stats:out=json.loads((BASE/'data/summary.json').read_text())
 elif args.section:out=section(args.section) or dict(error='unknown section')
 elif args.find:
  q=norm(args.find)
  matched=[index()[1][k] for k,v in nodes().items() if q and q in norm(v)]
  out=dict(count=len(matched),items=matched,scope='8.0 series')
 elif args.help_topic:
  out=next((v for k,v in index()[2].items() if norm(args.help_topic) in (str(k),norm(v['name']))),dict(error='unknown help topic'))
 else:
  if not args.list and not norm(' '.join(args.name)):p.error('需要名称或 --list')
  out=lookup(' '.join(args.name),args.kind,args.category,args.search,args.full,args.list,args.module)
 print(json.dumps(out,ensure_ascii=False,indent=2))
 if 'error' in out:sys.exit(2)
if __name__=='__main__':main()
