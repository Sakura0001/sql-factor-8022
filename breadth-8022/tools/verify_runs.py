"""Validate both recorded runs, including coverage and failure detection. Offline only."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from itertools import product
from combo_matrix import AXES
import simple_cases
from simple_results import FIXTURES, confirmed, problems

ROOT = Path(__file__).resolve().parents[2]


def verify(directory):
    cases = {c['case_id']:c for c in simple_cases.cases()}
    matrix = [c for c in cases.values() if c.get('matrix')]
    if len(matrix)!=140:
        raise ValueError('Expected 140 combinations')
    for key,axes in AXES.items():
        observed = Counter(tuple(c['factors'][name] for name in axes) for c in matrix if c['matrix']==key)
        if observed != Counter(product(*axes.values())):
            raise ValueError(f'Missing or repeated combinations in {key}')
    points = {}
    for cid,c in cases.items():
        for num in c.get('checklist_ids',[]):
            if num in points:
                raise ValueError(f'Duplicate checklist point {num}')
            points[num] = cid
    if set(points) != set(range(1,136)):
        raise ValueError('Incomplete checklist')
    if directory == FIXTURES:
        docs = ROOT / 'docs/sql-8022/simple-cases'
        if not all(c['executed'] for c in cases.values()):
            raise ValueError('Missing two-run verification')
        with (docs/'matrix.tsv').open(encoding='utf8',newline='') as f:
            actual = list(csv.reader(f,delimiter='\t'))[1:]
        if actual != [[c['matrix'],json.dumps(c['factors'],ensure_ascii=False),c['case_id'],
                       str(len(c['steps'])),c['status'],Path(c['path']).name] for c in matrix]:
            raise ValueError('Stale combination matrix')
        if list(map(json.loads,(docs/'index.jsonl').read_text(encoding='utf8').splitlines())) != list(cases.values()):
            raise ValueError('Rebuild the reading edition')
        with (docs/'checklist.tsv').open(encoding='utf8',newline='') as f:
            rows = list(csv.DictReader(f,delimiter='\t'))
        if len(rows)!=135:
            raise ValueError('Expected 135 rows')
        for num,row in enumerate(rows,1):
            c = cases[points[num]]
            start,end = map(int,row['步骤起止（从 1 开始）'].split('..'))
            checks = [str(i) for i in range(start,end+1) if 'expect_rows' in c['steps'][i-1]]
            if (row['用例 ID'] != points[num] or row['编号'] != str(num) or not checks or
                    ','.join(checks) != row['结果行断言步骤'] or not c['executed'] or row['验证范围'] != '两轮实测通过'):
                raise ValueError(f'Stale coverage at {num}')
    a,b = [json.loads((directory/f'simple-{i}.json').read_text(encoding='utf8')) for i in 'ab']
    if a['instance_id']==b['instance_id']:
        raise ValueError('Expected two independent instances')
    for run in (a,b):
        if run['cases'].keys()!=cases.keys():
            raise ValueError('Recorded case IDs differ')
        for cid,case in cases.items():
            if not confirmed(case,run):
                raise ValueError(f'Check failed for {cid} on {run["instance_id"]}')
    fields = Counter()
    for cid,c in cases.items():
        for s,x,y in zip(c['steps'],a['cases'][cid]['steps'],b['cases'][cid]['steps']):
            for k in ('errno','types','affected','warning_codes','rows'):
                if k=='rows' and s.get('observe'):
                    continue
                if x.get(k)!=y.get(k) or (k in x)!=(k in y):
                    raise ValueError(f'Run difference in {cid} {k}')
            for k in ('errno','types','affected','warning_codes','rows','hash_join'):
                if 'expect_'+k not in s:
                    continue
                fields[k]+=1
                damaged = dict(x)
                damaged['rows' if k=='hash_join' else k] = [] if s['expect_'+k] is None else None
                if k not in problems(s,damaged):
                    raise ValueError(f'Undetected {cid} {k} mismatch')
    print('PASS 135 checklist points,',len(cases),'cases, two independent runs,',
          sum(len(c['cleanup']) for c in cases.values()),'cleanup steps per run, checked fields',dict(fields))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dir',type=Path,default=FIXTURES,help='verify a fresh pair without replacing the packaged results')
    verify(parser.parse_args().dir.resolve())
