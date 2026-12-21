"""Read-only W02A DDL review scope. Mentioned versions are prompts for review, never evidence of support."""
from pathlib import Path
import gzip,json,re
root=Path(__file__).resolve().parents[3]
tasks=[t for t in map(json.loads,open(root/'reviews/breadth-8022/tasks.jsonl')) if t['batch']=='W02' and t['category']=='DDL']
catalog={e['id']:e for e in map(json.loads,open(root/'breadth-8022/data/catalog.jsonl')) if e['kind']=='statement' and e['category']=='DDL'}
assert len(tasks)==len(catalog) and set(catalog)=={t['entry_id'] for t in tasks}
for t in tasks:
 e=catalog[t['entry_id']]
 assert e['name']==t['name'] and set(e['aliases'])==set(t['aliases'])
nodes={}
for b in gzip.open(root/'breadth-8022/official/mysql-8.0.info.gz','rt').read().split('\x1f'):
 head,_,body=b.strip().partition('\n\n')
 m=re.search(r'Node:\s*([^,\n]+)',head)
 if not m or not head.startswith('File:'):continue
 sec=re.match(r'^(\d+(?:\.\d+)*)\s',body.strip())
 nodes[m[1].strip()]={'section':sec[1] if sec else '', 'later_mentions':sorted(set(v for v in re.findall(r'\b8\.0\.\d+\b',body) if int(v[4:])>22))}
ddl={n:v for n,v in nodes.items() if v['section']=='15.1' or v['section'].startswith('15.1.')}
refs={n for t in tasks for n in t['source_nodes']}-ddl.keys()
out={'target':'8.0.22','entries':{t['entry_id']:[t['name'],*t['aliases']] for t in tasks},'ddl':ddl,'cross_refs':{n:nodes.get(n) for n in sorted(refs)},'note':'版本号仅作复查线索。来源节点可能仅为导航或比较关系，不能机械视为直接证据。'}
print(json.dumps(out,ensure_ascii=False,indent=2))
