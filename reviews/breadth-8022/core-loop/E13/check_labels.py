"""E13: compare the rendered criterion labels and special outcomes with source records."""
from pathlib import Path
import json,re,sys
from collections import Counter
from functools import lru_cache
here=Path(__file__).resolve().parent
root=here.parents[3]
batch=sys.argv[1]
assert re.fullmatch('e13(r[0-9]+)?',batch)
base=root/'breadth-work'/batch
assert base.resolve()==base
def load(path):
    return {b['branch_id']:b for b in map(json.loads,path.read_text().splitlines())}
@lru_cache(None)
def steps(run):
    f=(root/'sprint8022'/run).resolve()
    assert root/'sprint8022/work/evidence' in f.parents
    return {s['seq']:s for s in json.loads(f.read_text())['steps']}
src=load(here/'step-map.jsonl')
dst=load(base/'branches.jsonl')
assert src.keys()==dst.keys()
empty=Counter()
bound=Counter()
flags=Counter()
for k,m in src.items():
    page=(base/'topics'/(k.split('#')[0]+'.md')).read_text()
    scope=dst[k]['scope']
    if dst[k]['criteria_steps'] and '无 claim_review' in scope:
        flags['missing claim_review statement']+=1
    for t in m['steps']:
        run,n=t['run'],t['seq']
        x=steps(run)[n]
        if x.get('rows')==[]:empty[(run,n)]+=1
        if not t['bound']:continue
        ref=run+'#'+str(n)+chr(96)
        lines=[l for l in page.splitlines() if ref in l and l.startswith('|')]
        assert len(lines)==1,(k,n,len(lines))
        label=lines[0].split('|')[3].strip()
        what='errno=0' if t['criterion']=={'expect_errno':0} else '[[1]]'
        assert what=='errno=0' or t['criterion']=={'expect_rows':[[1]]}
        bound[what]+=1
        norm=re.sub(r'\s','',label)
        if what not in norm or 'null' in norm.lower() or '绑定' not in norm:
            print('inspect',k,n,'expected',what,'label',label[:42])
            flags['bound label']+=1
        excerpt=scope.split(ref)[1].split('work/evidence/')[0]
        if '绑定' not in excerpt:flags['scope binding']+=1
assert bound=={'errno=0':4,'[[1]]':3}
assert (len(empty),sum(empty.values()))==(7,9)
print('Bound',dict(bound),'empty rows: 7 steps, 9 references. Flags',dict(flags))
