"""Validate individual designs against two isolated runs without promoting R6."""
import hashlib
import json
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent / 'fixtures'
TARGET = '8.0.22'
BINARY = 'e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c'


def digest(case):
    payload = {k: case[k] for k in ('case_id','target','conditions','steps','cleanup')}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def problems(step, response):
    errors = []
    for name in ('errno', 'rows', 'types', 'affected', 'warning_codes'):
        if 'expect_' + name in step and (name not in response or response[name] != step['expect_' + name]):
            errors.append(name)
    if 'expect_hash_join' in step:
        if __package__:
            from .simple_cases import has_hash_join
        else:
            from simple_cases import has_hash_join
        if has_hash_join(response.get('rows') or []) is not step['expect_hash_join']:
            errors.append('hash_join')
    if response.get('sql') != step['sql'] or response.get('conn') != step.get('conn','A'):
        errors.append('statement')
    if response.get('diagnostic_error'):
        errors.append('diagnostics')
    return errors


def confirmed(case, run):
    record = run['cases'].get(case['case_id'], {})
    if (run['version'] != TARGET or run['binary'] != BINARY or not run.get('clean_shutdown')
            or record.get('digest') != digest(case) or not record.get('clean')
            or not record.get('complete')):
        return False
    connections = record.get('connections',{})
    labels = {s.get('conn','A') for s in case['steps']} | {'A'}
    if set(connections) != labels or len(set(connections.values())) != len(labels):
        return False
    for kind, expected in [('steps',case['steps']), ('cleanup',[dict(sql=q, expect_errno=0) for q in case['cleanup']])]:
        actual = record[kind]
        if len(actual) != len(expected) or any(problems(s,r) for s,r in zip(expected, actual)):
            return False
    return True


# A single case may cover several named points under one reproducible initial state.
POINTS = {
    'part-rk':[12], 'part-lh':[13], 'part-lk':[14], 'add-varchar-not-null':[17],
    'reg-expression-index':[25,37], 'reg-temporary-scope':[27],
    'view-join':[29,35], 'reg-idx-view':[34,36,43],
    'drop-fulltext':[48,50], 'default-width':[52,53,54],
    'hash-join':[72], 'quantified-comparisons':[74,90,91], 'limit-subquery':[77,78,81],
    'group-correlated':[84], 'not-like':[89], 'week':[125], 'dayofyear':[127],
    'replace-str':[131], 'floor':[133], 'rand':[135],
}


def annotate(designs):
    for case in designs:
        if case['case_id'] in POINTS:
            case['checklist_ids'] = POINTS[case['case_id']]
    paths = [FIXTURES / ('simple-' + suffix + '.json') for suffix in ('a','b')]
    if not all(p.is_file() for p in paths):
        return designs
    runs = [json.loads(p.read_text(encoding='utf8')) for p in paths]
    if len({r['instance_id'] for r in runs}) != 2:
        raise ValueError('Two distinct server instances are required')
    for case in designs:
        if all(confirmed(case,r) for r in runs):
            case.update(status='verified_on_build', executed=True, verification={
                'evidence':['breadth-8022/tools/fixtures/'+p.name for p in paths],
                'sha256':digest(case), 'runs':[r['instance_id'] for r in runs]})
    return designs
