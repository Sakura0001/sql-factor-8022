"""Join official local references, frozen R6 and function name snapshot. No network."""
import collections,csv,re,json,hashlib
from reading import project
from manual import BASE,OFF,verify,nodes,info
OUT=BASE/'data'
LOCAL=BASE/'local'
R6=BASE.parent/'sprint8022/output'
FN=BASE.parent/'exports/mysql-8.0.22-functions'
def read(p):return [json.loads(s) for s in p.read_text().splitlines()]
def tsv(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def unique(a):return list(dict.fromkeys(a))
def node(u):return u.split('/')[-1].split('.html')[0].split('#')[0]
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def jl(p,rows):p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows))
verify()
OUT.mkdir(exist_ok=True);LOCAL.mkdir(exist_ok=True)
ns=nodes()
toc={k:info(k,x) for k,x in ns.items()}
bysection={v['section']:k for k,v in toc.items() if v['section']}
excluded=read(R6/'excluded.jsonl')
bad={node(x['source']):x for x in excluded}
for k,v in toc.items():
 v['children']=[]
 if k in bad:v['excluded']=bad[k]
for k,v in toc.items():
 if v['parent'] in toc:toc[v['parent']]['children'].append(k)
helps=json.loads((OFF/'help-8.0.22.json').read_text())['rows']
helpmap={x['name'].upper().replace('()',''):x for x in helps}
helpidx={x['id']:x for x in helps}
entries=[]
funcs=read(FN/'builtins.jsonl')
def hname(n,u):
 if n=='MATCH':return 'MATCH AGAINST'
 if n+' FUNCTION' in helpmap:return n+' FUNCTION'
 if n in helpmap:return n
 return u.split('#function_')[1].upper().replace('-','_')
def begin(i,n,kind,cat,aliases,links,helpkey=None):
 links=unique(links)
 h=helpmap.get(helpkey)
 return dict(id=i,name=n,kind=kind,category=cat,aliases=unique([a for a in aliases if a.upper()!=n.upper()]),target='8.0.22',help_id=h['id'] if h else None,help_topic=h['name'] if h else None,manual_nodes=[k for k in links if k in toc and k not in bad],excluded_nodes=[k for k in links if k in bad],related=[])
for f in funcs:
 n,u=f['name'],f['manual_url'];hk=hname(n,u);h=helpmap[hk]
 assert re.search(r'\b'+n+r'\b',h['description'],re.I),(n,hk)
 e=begin('fn.'+n,n,'function',f['category'],[n+'()'],[node(u)],hk)
 e.update(verification='prepare_only',prepare=f,signature_source=hk,official=u)
 entries.append(e)
branches={o['id']:o for o in read(R6/'branches.jsonl')}
evidence={x['branch_id']:x for k in ('behavior','observed','candidate','pending','restricted') for x in tsv(R6/('delivery-citation-'+k+'.tsv'))}
helpnames={'CREATE FUNCTION (STORED)':'CREATE FUNCTION','CREATE FUNCTION (LOADABLE)':'CREATE FUNCTION UDF','DROP FUNCTION (LOADABLE)':'DROP FUNCTION UDF','DROP FUNCTION (STORED)':'DROP FUNCTION','VALUES':'VALUES STATEMENT','IF':'IF STATEMENT','CASE':'CASE STATEMENT','REPEAT':'REPEAT LOOP','LOAD INDEX INTO CACHE':'LOAD INDEX','HELP':'HELP STATEMENT','EXECUTE':'EXECUTE STATEMENT','YEAR':'YEAR DATA TYPE','RESET REPLICA':'RESET SLAVE','START REPLICA':'START SLAVE','STOP REPLICA':'STOP SLAVE','SHOW REPLICAS':'SHOW SLAVE HOSTS','SHOW REPLICA STATUS':'SHOW SLAVE STATUS'}
join={'CREATE TABLE':['AUTO_INCREMENT','FOREIGN KEY','GENERATED COLUMN','CHECK','CREATE TEMPORARY TABLE','CREATE TABLE LIKE','CREATE TABLE SELECT'],'SELECT':['WITH','WITH RECURSIVE','JOIN','UNION','SUBQUERIES','DERIVED TABLE','LATERAL DERIVED TABLE','SET OPERATIONS','PARENTHESIZED QUERY EXPRESSIONS','DUAL'],'SUBQUERIES':['DERIVED TABLE','LATERAL DERIVED TABLE'],'START TRANSACTION':['COMMIT','ROLLBACK','SAVEPOINT','ROLLBACK TO SAVEPOINT','RELEASE SAVEPOINT','SET TRANSACTION'],'PREPARE':['EXECUTE','DEALLOCATE PREPARE']}
aliases={'GENERATED COLUMN':['生成列','虚拟列','VIRTUAL','STORED','GENERATED ALWAYS'],'CREATE TABLE':['建表'],'ALTER TABLE':['修改表'],'FOREIGN KEY':['外键'],'CHECK':['检查约束'],'CREATE TRIGGER':['触发器'],'CREATE INDEX':['索引'],'WITH':['公共表表达式'],'START TRANSACTION':['事务'],'SELECT WINDOW':['窗口子句'],'CREATE TABLE SELECT':['CREATE TABLE AS SELECT','CTAS'],'INSERT ON DUPLICATE KEY UPDATE':['ODKU','ON DUPLICATE KEY UPDATE'],'SUBQUERIES':['子查询'],'SELECT LOCKING READ':['FOR UPDATE','FOR SHARE']}
records=read(R6/'catalog.jsonl')
for x in records:
 i,n,cat=x['id'],x['name'],x['category'];b=branches[i]
 typ=cat=='数据类型';kind='type' if typ else 'statement'
 hk='SET DATA TYPE' if typ and n=='SET' else helpnames.get(n,n)
 if typ and hk not in {a['name'] for a in helps if a['category']=='Data Types'}:hk=None
 urls=unique(x['sources']+[a.get('url','') for a in b['manual']])
 primary=bysection.get(x['section'])
 links=unique([node(s) for s in urls if s])
 if primary and primary not in links:links.append(primary)
 if primary in links and not typ:links=[primary]+[k for k in links if k!=primary]
 if 'gis-class-'+n.lower() in toc:links.insert(0,'gis-class-'+n.lower())
 if primary and not typ:links+=toc[primary]['children']
 if typ:
  links+=['data-type-defaults','storage-requirements','silent-column-changes','sql-mode','column-count-limit','column-indexes','create-table-generated-columns','create-table-foreign-keys']
 e=begin(i,n,kind,cat,x['aliases']+aliases.get(n,[]),links,hk)
 e.update(verification='branch_specific',syntax=b['syntax'],form=x['form'],options=b['optional_items'],axes=x['axes'],variants=x['variants'],limits=x['limits'],check=x['check'],manual=b['manual'],urls=urls)
 for key in ['factors','combinable','exclusive','version_limits','exclusions','omissions']:e[key]=b[key]
 e['branches']=[]
 for branch in b['branches']:
  row=evidence[branch['branch_id']]
  assert row['id']==i and row['citation']==branch['citation']
  e['branches'].append(dict(branch,proof_scope=row['proves'],proof_refs=row['evidence']))
 if not typ:
  e['related']=[a['id'] for a in records if a['category']!='数据类型' and a['id']!=i and (a['name'].startswith(n+' ') or a['name'] in join.get(n,[]) or (n=='SUBQUERIES' and a['name'].endswith(' SUBQUERY')))]
 entries.append(e)
for x in excluded:
 e=begin('excluded.'+x['section'],x['name'],'excluded','版本排除',[],[node(x['source'])])
 e.update(verification='version_excluded',detail=x);entries.append(e)
for name,kind in [('syntax-aliases','syntax_alias'),('loadable','loadable'),('unresolved','unresolved')]:
 for x in tsv(FN/(name+'.tsv')):
  e=begin(kind+'.'+x['name'],x['name'],kind,x['category'],[],[node(x['manual_url'])])
  e.update(verification='unresolved_on_test_build' if kind=='unresolved' else 'prepare_only',detail=x)
  if x.get('same_token_as'):e['related']=['fn.'+x['same_token_as']]
  entries.append(e)
for row in read(FN/'operators.jsonl'):
 u=row['manual_url'];label=row['label']
 e=begin('op.'+u.split('#')[-1]+'.'+label,label,'operator','运算符',label.split(', ')+[label.replace('()','')],[node(u)])
 e.update(verification='manual_only',official=u);entries.append(e)
for fn,key,kind in [('charsets','charset','charset'),('collations','name','collation')]:
 for x in tsv(R6/'r5'/(fn+'.tsv')):
  e=begin(kind+'.'+x[key],x[key],kind,kind,[],['charset-charsets','charset-collation-names'])
  e.update(verification='inventory_only',detail=x);entries.append(e)
for e in entries:
 if e['kind']=='charset':e['related']=[x['id'] for x in entries if x['kind']=='collation' and x['detail']['charset']==e['name']]
assert len({x['id'] for x in entries})==len(entries)
for e in entries:
 if not e['manual_nodes'] and e['kind'] in ['type','statement','function']:raise ValueError(e['id'])
jl(OUT/'catalog.jsonl',entries);jl(OUT/'sections.jsonl',toc.values())
summary=dict(target='8.0.22',manual_scope='8.0 series through 8.0.46',entries=dict(collections.Counter(x['kind'] for x in entries)),help_topics=len(helps),manual_nodes=len(ns),subsections={k:sum(x['section'].startswith(k+'.') for x in toc.values()) for k in ('13','14','15')},branches=len(evidence),citation=dict(collections.Counter(x['citation'] for x in evidence.values())))
dump(OUT/'summary.json',summary)
for file,key,items in [('catalog','catalog',project(entries)),('toc','toc',toc),('help','helpMap',helpidx),('manual','manual',ns)]:
 (LOCAL/(file+'.js')).write_text('const '+key+'='+json.dumps(items,ensure_ascii=False)+';\n')
print(summary)
