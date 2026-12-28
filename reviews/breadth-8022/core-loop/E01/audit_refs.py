"""Offline E01 provenance check. Never invoke any delivered code or SQL."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json, sys, re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]

def records(path, key):
    assert ROOT in path.resolve().parents
    source = list(map(json.loads, path.read_text().splitlines()))
    result = {x[key]: x for x in source}
    assert len(result) == len(source)
    return result

@lru_cache(None)
def history(run):
    path = (ROOT / 'sprint8022' / run).resolve()
    assert ROOT / 'sprint8022/work/evidence' in path.parents
    data = json.loads(path.read_text())['steps']
    result = {s['seq']: s for s in data}
    assert len(result) == len(data)
    return result

def main(path):
    catalog = records(ROOT / 'breadth-8022/data/catalog.jsonl', 'id')
    ids = json.loads((HERE / 'dispatch.json').read_text())['topic_ids']
    src = {b['branch_id']: b for i in ids for b in catalog[i]['branches']}
    refs = records(HERE / 'step-map.jsonl', 'branch_id')
    rows = records(ROOT / path, 'branch_id')
    assert len(ids) == 7 and len(src) == 49 and src.keys() == refs.keys() == rows.keys()
    issues, tally = [], Counter()
    for key,b in src.items():
        row = rows[key]
        assert row['citation'] == b['citation'] == refs[key]['citation'], key
        bound = (b.get('claim_review') or {}).get('criteria_steps', [])
        assert row['criteria_steps'] == bound, key
        want = {(s['run'],s['seq']) for s in bound}
        evidence = {(e['run'],n) for e in b['evidence'] for n in e['seq']}
        for s in refs[key]['steps']:
            run,n = s['run'],s['seq']
            evidence.remove((run,n))
            raw = history(run)[n]
            assert raw['conn'] == s['conn'] and s['bound'] == ((run,n) in want)
            if not s['bound']:
                assert 'criterion' not in s
                tally['reference_only'] += 1
                continue
            want.remove((run,n))
            criterion = {f:raw['expect_'+f] for f in ('errno','rows') if raw.get('expect_'+f) is not None}
            assert criterion and s['criterion'] == criterion, (key,run,n)
            assert all(raw[f+'_ok'] is True for f in criterion)
            mode = 'rows' if 'rows' in criterion else 'error' if criterion['errno'] else 'success'
            tally[mode] += 1
            marker = re.escape(Path(run).name+'#'+str(n))+r'\s*[，,]\s*预期\s*成功'
            if mode != 'success' and re.search(marker,row.get('next_check') or ''):
                issues.append(dict(branch_id=key,run=run,seq=n,problem=mode,expected_errno=criterion.get('errno'),row_count=len(criterion['rows']) if 'rows' in criterion else None))
        assert not evidence and not want,key
    assert tally == dict(rows=51,error=28,success=24,reference_only=311) and history.cache_info().currsize == 18
    print(json.dumps(dict(file=path,topics=len(ids),branches=len(src),runs=18,tally=tally,
                          misleading_success=Counter(i['problem'] for i in issues),
                          affected_branches=len({i['branch_id'] for i in issues})),ensure_ascii=False))
    for i in issues:
        print(json.dumps(i,ensure_ascii=False))
    if any(i['problem']=='error' for i in issues):
        sys.exit(2)

if __name__=='__main__':
    main(sys.argv[1])
