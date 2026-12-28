"""Compare E01R1 inline candidate labels with reviewer map. Do not print identifying values."""
from pathlib import Path
import json,re
from collections import Counter
here=Path(__file__).resolve().parent
root=here.parents[3]
def load(f):
    assert root in f.resolve().parents
    rows=list(map(json.loads,f.read_text().splitlines()))
    keyed={r['branch_id']:r for r in rows}
    assert len(rows)==len(keyed)
    return keyed
refs=load(here.parent/'E01/step-map.jsonl')
candidate=load(root/'breadth-work/e01r1/branches.jsonl')
assert len(refs)==49 and refs.keys()==candidate.keys()
for field in ('scope','next_check'):
    count=Counter()
    for k,b in candidate.items():
        for step in refs[k]['steps']:
            if not step['bound']:
                continue
            name=Path(step['run']).name
            label=name+'#'+str(step['seq'])
            match=re.search(re.escape(label)+r'(?!\d)([^；]+)',b[field])
            if not match:
                print('label not found',k,label,field)
                continue
            value=match[1]
            for tag,x in step['criterion'].items():
                expected=repr(x).replace('None','NULL')
                if tag+'='+expected in value:
                    count[tag]+=1
                else:
                    print('review value',k,label,field,tag)
    print(field,dict(count))
print('historical lists used as next_check',sum('独立种子/连接（按本主题设计）' in b['next_check'] for b in candidate.values()))
print('branches requiring account review',[k for k,b in candidate.items() if '@localhost' in str(b)])
