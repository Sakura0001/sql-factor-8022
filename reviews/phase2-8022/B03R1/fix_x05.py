"""Build a corrected NEW copy of B03R1, never edit inputs or recorded observations."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

from gates import SHA, ZIP, invoke

FID = 'P2-X05.update-noindex'
OLD = '无索引更新：b 1→5 后'
NEW = '无索引更新：b 2→5 后'


def verify(base, fixed):
    rules = base / 'phase2'
    text = NEW if fixed else OLD
    records = [json.loads(x) for x in (rules / 'records.jsonl').read_text().splitlines()]
    fact, = [f for r in records if r['id'] == 'P2-X05' for f in r['facts'] if f['fact_id'] == FID]
    binding = json.loads((rules / 'fact-bindings.json').read_text())['facts'][FID]
    assert fact['statement'] == binding['statement'] and fact['statement'].startswith(text)
    assert fact['conditions']['change'] == binding['conditions']['change'] == 'id=2 b 2→5'
    for side in 'ab':
        steps = json.loads((rules / f'evidence/runs/p2-b03r1-group1-{side}.json').read_text())['steps']
        assert steps[35]['sql'] == 'INSERT INTO t_x05_ni(id,b) VALUES (1,1),(2,2),(3,3)'
        assert steps[37]['rows'] == [['2','2','2']]
        assert steps[41]['sql'] == 'UPDATE t_x05_ni SET b=5 WHERE id=2'
        assert steps[43]['rows'] == [[None,None,'2','2','2']]
        assert steps[45]['rows'] == [[1,1,2,2],[2,5,10,10],[3,3,6,6]]
    rc,out,err = invoke(base, 'lookup.py', '--phase2', FID, '--citation', 'behavior', '--proof')
    assert rc == 0, err
    item, = json.loads(out)['items']
    got, = [f for f in item['phase2']['facts'] if f['fact_id'] == FID]
    assert got['citable'] and got['statement'] == fact['statement']
    assert len(got['resolved_steps']) == 20


def extract(dest):
    assert hashlib.sha256(ZIP.read_bytes()).hexdigest() == SHA
    dest.mkdir(exist_ok=False)
    with zipfile.ZipFile(ZIP) as archive:
        archive.extractall(dest)
    return dest / 'sprint8022'


def narrow_x16(base):
    old = '所有步骤零警告。'
    new = '本路径 x16.* 步骤零警告，公共 setup.sqlmode 有一条 Warning 3135。'
    for side in 'ab':
        data = base / f'phase2/evidence/runs/p2-b03r1-group3-{side}.json'
        steps = json.loads(data.read_text())['steps']
        step, = [t for t in steps if t['label'] == 'setup.sqlmode']
        assert step['warning_count'] == 1
        assert step['warnings'][0][:2] == ['Warning',3135]
        assert all(t['label'].startswith('x16.') and not t['warning_count'] and not t['warnings']
                   for t in steps[84:96])
    for rel in ('phase2/records.jsonl', 'phase2/fact-bindings.json'):
        path = base / rel
        raw = path.read_bytes()
        assert raw.count(old.encode()) == 2
        path.write_bytes(raw.replace(old.encode(), new.encode()))
    rc,out,err = invoke(base, 'lookup.py', '--phase2', 'P2-X16', '--citation', 'behavior', '--proof')
    assert rc == 0, err
    item, = json.loads(out)['items']
    facts = item['phase2']['facts']
    assert len(facts) == 2 and all(f['citable'] and f['statement'].endswith(new) for f in facts)


def narrow_baseline(base):
    old = '；行 (1,1,2,2),(2,2,4,4),(3,3,6,6)。'
    new = '。更新前未逐行读回全表。'
    for rel in ('phase2/records.jsonl', 'phase2/fact-bindings.json'):
        path = base / rel
        raw = path.read_bytes()
        assert raw.count(old.encode()) == 2
        path.write_bytes(raw.replace(old.encode(), new.encode()))
    rc,out,err = invoke(base, 'lookup.py', '--phase2', 'P2-X05', '--citation', 'behavior', '--proof')
    assert rc == 0, err
    item, = json.loads(out)['items']
    baseline = [f for f in item['phase2']['facts'] if '.baseline-' in f['fact_id']]
    assert len(baseline) == 2 and all(f['citable'] and f['statement'].endswith(new) for f in baseline)


def repair(base):
    verify(base, False)
    for rel in ('phase2/records.jsonl', 'phase2/fact-bindings.json'):
        path = base / rel
        raw = path.read_bytes()
        assert raw.count(OLD.encode()) == 1
        path.write_bytes(raw.replace(OLD.encode(), NEW.encode()))
    verify(base, True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dest', type=Path, help='new directory, must not exist (default temporary)')
    parser.add_argument('--narrow-x16', action='store_true', help='clarify warning scope for X16')
    parser.add_argument('--narrow-baseline', action='store_true', help='limit X05 baseline to the observed ID sets')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        base = extract(args.dest or Path(tmp) / 'work')
        repair(base)
        if args.narrow_baseline:
            narrow_baseline(base)
            print('PASS X05 pre-update scope')
        if args.narrow_x16:
            narrow_x16(base)
            print('PASS X16 warning scope')
        print('PASS X05 (both runs, both texts, lookup before and after);',
              base if args.dest else 'temporary copy discarded')
