"""Check the proposal only. Run with python3 -B docs/phase2-8022/check.py."""
import csv, hashlib, json, collections
from pathlib import Path
from graphlib import TopologicalSorter
D = Path(__file__).resolve().parent
R = D.parents[1]
def table(p):
    with p.open() as f:
        return list(csv.DictReader(f, delimiter='\t'))
base = json.loads((D/'baseline.json').read_text())
tasks = [json.loads(line) for line in (D/'tasks.jsonl').read_text().splitlines()]
by = {r['id']:r for r in tasks}
assert len(by) == len(tasks) == len({r['output'] for r in tasks}) == 154
assert [r['id'] for r in table(D/'tasks.tsv')] == list(by)
assert collections.Counter(t['wave'] for t in tasks) == base['waves']
for p,sha in base['sha256'].items():
    assert hashlib.sha256((R/p).read_bytes()).hexdigest() == sha, p
waves = ['A','B','C','后备']
for t in tasks:
    assert t['target']=='8.0.22' and t['state']=='草案' and t['how'] and t['acceptance']
    for p in t['inputs']:
        assert (R/p.split('#')[0]).is_file(), p
    for key in t['depends_on']:
        assert key in by and waves.index(by[key]['wave']) <= waves.index(t['wave']), key
order = list(TopologicalSorter({k:t['depends_on'] for k,t in by.items()}).static_order())
required = {'G3'}
for k in reversed(order):
    if k in required:
        required.update(by[k]['depends_on'])
assert required == {k for k,t in by.items() if t['wave']!='后备'}
def match(expected,actual):
    assert collections.Counter(expected)==collections.Counter(actual)
out = R/'sprint8022/output'
branches = [json.loads(line) for line in (out/'branches.jsonl').read_text().splitlines()]
match([b['branch_id'] for d in branches for b in d['branches'] if b['citation']=='pending'],[i for t in tasks for i in t.get('branch_ids',[])])
match([r['name'] for r in table(out/'r5/collations.tsv')],[x for t in tasks for x in t.get('names',[])])
match(['E-'+r['factor_id'] for r in table(out/'r4/binary-varbinary-factors.tsv') if r['fact_citation']=='observed'],[k for k in by if k.startswith('E-')])
match([r['name'] for r in table(out/'r5/coverage-by-entry.tsv') if r['category']=='数据类型'],[r['type'] for r in table(D/'types.tsv')])
match(['D-'+r['id'] for r in table(out/'r5/ddl-gaps.tsv')],[k for k in by if k.startswith('D-')])
questions = table(D/'questions.tsv')
assert len(set(q['id'] for q in questions))==len(questions)==24 and all(q['gate'] in by and q['acceptance'] for q in questions)
print('Plan OK:',len(required),'core,',len(tasks)-len(required),'reserve,',len(questions),'questions. No SQL executed.')
