"""Check all public routes and the official local edition without calling a database."""
import json,collections,re
from lookup import index,raw_index,locate,lookup,section,BASE,OFF,nodes
from tools.manual import verify
verify()
a,t,h=index()
raw=raw_index()
assert len(h)==688 and len(t)==len(nodes())==2426
assert all(k==v['node'] and (k=='Top' or v['parent'] in t) and nodes()[k] for k,v in t.items())
for v in t.values():
 if v['section'].split('.')[0] in ('13','14','15'):assert section(v['section'])['node']==v['node']
by=collections.Counter(x['kind'] for x in a.values())
assert all(by[k]==v for k,v in dict(function=386,type=37,statement=221,charset=41,collation=272,operator=47).items())
assert all(i['name'] and i['id'] and all(k in a for k in i['related']) for i in a.values())
bs={}
count=0
for i,r in a.items():
 for name in [i,r['name']]+r['aliases']:
  assert name.strip() and i in {x['id'] for x in locate(name,r['kind'])},(i,name)
  count+=1
 assert all(k in t for k in r['manual_nodes']+r['excluded_nodes'])
 if r['kind']=='function':
  assert r['prepare']['prepare_errno']==0 and r['prepare']['executed'] is False and r['verification']=='prepare_only'
  assert r['manual_nodes'] and re.search(r'\b'+r['name']+r'\b',h[r['help_id']]['description'],re.I)
 if r['kind'] in ('type','statement'):
  assert r['syntax'] and r['branches'] and r['manual_nodes'] and r['limits'] and r['axes'],i
  for b in r['branches']:
   assert b['branch_id'] not in bs
   bs[b['branch_id']]=b['citation']
   if b['citation']=='behavior': assert b['proof_refs'] and b['proof_scope']
assert len(bs)==1646 and list(bs.values()).count('behavior')==669
for name,expect in [('INSERT',{'function','statement'}),('DATE',{'function','type'}),('SET',{'type','statement'}),('EXCEPT',{'excluded'}),('JSON_TABLE',{'function'}),('ZZ_NO_SUCH_8022',set())]:
 assert {r['kind'] for r in locate(name)}==expect
for name,term in [('CREATE TABLE','create-table-generated-columns'),('ALTER TABLE','alter-table-partition-operations'),('VARBINARY','binary-varbinary'),('SELECT','select-into'),('POINT','gis-class-point'),('SUBSTRING','string-functions')]:
 z=lookup(name,full=True)['official_8_0_series']
 assert term in z and 'invisible-columns' not in z and 'create-table-gipks' not in z
assert 'SUBSTRING(str FROM pos FOR len)' in ' '.join(lookup('SUBSTRING')['items'][0]['server_help']['description'].split())
assert (OFF/'refman-8.0-en.pdf').read_bytes().rstrip().endswith(b'%%EOF')
for filename,obj in [('catalog',list(raw.values())),('toc',t),('help',{str(k):v for k,v in h.items()}),('manual',nodes())]:
 js=(BASE/'local'/(filename+'.js')).read_text()
 assert json.loads(js.split('=',1)[1].strip()[:-1])==obj
print(json.dumps(dict(routes=count,entries=len(a),kinds=by,branches=len(bs),help_topics=len(h),nodes=len(t),status='PASS'),ensure_ascii=False))
