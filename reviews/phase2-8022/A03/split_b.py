"""Partition the existing 55 B cards without adding, dropping or reordering dependencies."""
import json,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
F=D.parents[2]
plan=F/'docs/phase2-8022/tasks.jsonl'
ts=[json.loads(x) for x in plan.read_text().splitlines()]
a={t['id'] for t in ts if t['wave']=='A'}
b={t['id']:t for t in ts if t['wave']=='B'}
assert set(b['G2']['depends_on'])==(set(b)-{'G2'})|{'G1'}
groups={
 'B01':[k for k in b if k.startswith(('T-','E-'))]+['X06'],
 'B02':[k for k in b if k.startswith('F-')]+['C00'],
 'B03':[k for k in b if k.startswith('X') and k!='X06']+['G2']}
seen=set(a)
for name,ids in groups.items():
 for i in ids:
  assert i not in seen and set(b[i]['depends_on'])<=seen and b[i]['target']=='8.0.22'
  seen.add(i)
assert seen-a==set(b) and len(b)==55
res={'plan_sha256':hashlib.sha256(plan.read_bytes()).hexdigest(),'batches':groups,'counts':{k:len(v) for k,v in groups.items()}}
(D/'b-scope.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n')
print(res)
