"""Static consistency of the two full result sets. No database access."""
from pathlib import Path
from collections import Counter
import json
p=Path(__file__).resolve().parents[4]/'sprint8022/work/evidence/R4/charset-collation.json'
steps={s['seq']:s for s in json.loads(p.read_text())['steps']}
a,b=steps[4],steps[20]
assert (a['sql'],b['sql'])==('SHOW CHARACTER SET','SHOW COLLATION')
assert a['errno']==b['errno']==0
assert a['columns']==['Charset','Description','Default collation','Maxlen']
assert b['columns']==['Collation','Charset','Id','Default','Compiled','Sortlen','Pad_attribute']
cs={r[0]:r[2] for r in a['rows']}
co={r[0]:r for r in b['rows']}
assert len(cs)==len(a['rows'])==41
assert len(co)==len(b['rows'])==len({r[2] for r in co.values()})==272
assert set(cs)=={r[1] for r in co.values()}
assert sorted(cs.items())==sorted((r[1],r[0]) for r in co.values() if r[3]=='Yes')
assert Counter(r[6] for r in co.values())=={'PAD SPACE':222,'NO PAD':50}
assert steps[16]['rows']==[[41]] and steps[28]['rows']==[[272]]
assert steps[29]['rows']==[[41]] and steps[30]['rows']==[[50]]
print('PASS R4 charset-collation #4/#20: 41 charsets, 272 unique names/IDs, 41 matching defaults, 222 PAD SPACE and 50 NO PAD. Snapshot only.')
