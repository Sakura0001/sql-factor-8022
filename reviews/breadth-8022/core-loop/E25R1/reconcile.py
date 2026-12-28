"""Reconcile independent reading-layer review flags with actual branch records. No DB."""
from collections import Counter,defaultdict
from pathlib import Path
from functools import lru_cache
import json
root=Path(__file__).resolve().parents[4]
def file(name):
    path=root/name
    assert path.resolve()==path and path.is_relative_to(root) and path.is_file(),name
    return path
@lru_cache(None)
def rows(path,key):
    records=list(map(json.loads,file(path).read_text().splitlines()))
    by_key={r[key]:r for r in records}
    assert len(by_key)==len(records),path
    return by_key
items=rows('docs/sql-8022/index.jsonl','id')
catalog=rows('breadth-8022/data/catalog.jsonl','id')
assert {k for k,v in catalog.items() if v['kind']=='statement'}==items.keys()
stats=defaultdict(Counter)
remaining=[]
seen=set()
batches=defaultdict(set)
for sid,item in items.items():
    data=catalog[sid]
    assert item['target']==data['target']=='8.0.22'
    file('docs/sql-8022/'+item['path'])
    assert data['category']==item['category']
    c=item.get('core_review')
    series=stats[item['category']]
    branches=data['branches']
    refs={(e['run'],n) for b in branches for e in b['evidence'] for n in e['seq']}
    ids={b['branch_id'] for b in branches}
    assert len(ids)==len(branches) and not ids&seen
    seen.update(ids)
    series.update(topics=1,branches=len(ids),reviewed_topics=0,reviewed_branches=0)
    if not c:
        remaining.append(dict(id=sid,name=item['name'],category=item['category'],branch_count=len(ids),
                       citations=Counter(b['citation'] for b in branches),distinct_steps=len(refs)))
        continue
    assert c['status']=='document_checked'
    for k,v in c.items():
        if k.endswith('_path'):file(v)
    records=rows(c['branches_path'],'branch_id')
    for b in branches:
        key=b['branch_id']
        v=records[key]
        assert b['citation']==v['citation'],key
        assert (b.get('claim_review') or {}).get('criteria_steps',[])==v['criteria_steps'],key
    batches[c['branches_path']].update(ids)
    series.update(reviewed_topics=1,reviewed_branches=len(ids))
for path,ids in batches.items():
    assert ids==rows(path,'branch_id').keys(),path
for s in stats.values():
    s.update(remaining_topics=s['topics']-s['reviewed_topics'],remaining_branches=s['branches']-s['reviewed_branches'])
total=sum(stats.values(),Counter())
assert len(remaining)==total['remaining_topics'] and sum(x['branch_count'] for x in remaining)==total['remaining_branches']
print(json.dumps(dict(version='8.0.22',basis='core_review.status + branch_id + citation + criteria_steps + local paths',totals=total,
                      categories=stats,remaining=remaining),ensure_ascii=False,indent=2))
