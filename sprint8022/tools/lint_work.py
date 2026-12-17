"""Validate work/<id>.json files without touching the knowledge base. Read-only.

Reports schema problems, card problems that would break tools/build.py, and evidence
problems (a branch marked verified/observed must point at a real probe run and real steps).
"""
from pathlib import Path
import json, re, sys, collections
sys.path.insert(0, str(Path(__file__).resolve().parent))
from merge import valid_card, row_id, read_rows, FILES, B

REQUIRED = ['id', 'name', 'category', 'target', 'manual', 'syntax', 'optional_items', 'branches', 'factors',
            'combinable', 'exclusive', 'version_limits', 'exclusions', 'verification', 'omissions', 'next',
            'notes_for_integrator', 'card']
runs = {}


def steps_of(path):
    if path not in runs:
        f = B / path
        runs[path] = json.loads(f.read_text()) if f.is_file() else None
    return runs[path]


def tokens(sql):
    return set(re.findall(r'[A-Za-z_][A-Za-z0-9_]*', (sql or '').upper()))


def main():
    ids = {}
    for name in FILES:
        _, rows = read_rows(name)
        for r in rows:
            ids[row_id(r['section'], r['name'])] = (name, r)
    problems, warns, stat = [], [], collections.Counter()
    files = sorted((B / 'work').glob('*.json'))
    for f in files:
        try:
            w = json.loads(f.read_text(encoding='utf-8'))
        except Exception as e:
            problems.append((f.name, 'invalid json ' + str(e)))
            continue
        if w.get('id') != f.stem:
            problems.append((f.name, 'id does not match file name'))
            continue
        if f.stem not in ids:
            problems.append((f.name, 'unknown entry id'))
            continue
        stat['files'] += 1
        for k in REQUIRED:
            if k not in w:
                problems.append((f.name, 'missing key ' + k))
        if w.get('target') != '8.0.22':
            problems.append((f.name, 'target must be 8.0.22'))
        src, row = ids[f.stem]
        if w.get('name') != row['name'] or w.get('category') and src == 'types' and w.get('category') != '数据类型':
            problems.append((f.name, 'name/category does not match the card'))
        err = valid_card(w.get('card') or {}, src == 'types')
        if err:
            problems.append((f.name, err))
        br = w.get('branches')
        if not isinstance(br, list) or len(br) < 3:
            problems.append((f.name, 'needs at least 3 branches'))
            br = br if isinstance(br, list) else []
        for i, b in enumerate(br, 1):
            for k in ['form', 'subject', 'action', 'observe', 'status']:
                if not b.get(k):
                    problems.append((f.name, f'branch {i} missing {k}'))
            if len(b.get('variations') or []) < 1:
                problems.append((f.name, f'branch {i} has no variations'))
            st = b.get('status')
            if st not in ('verified', 'observed', 'candidate'):
                problems.append((f.name, f'branch {i} bad status {st}'))
            if st in ('verified', 'observed'):
                ev = b.get('evidence') or []
                if not ev:
                    problems.append((f.name, f'branch {i} {st} without evidence'))
                act = tokens(b.get('action'))
                for e in ev:
                    data = steps_of(e.get('run', ''))
                    if data is None:
                        problems.append((f.name, f'branch {i} evidence run missing {e.get("run")}'))
                        continue
                    seqs = {s['seq']: s for s in data['steps']}
                    for s in e.get('seq', []):
                        if s not in seqs:
                            problems.append((f.name, f'branch {i} evidence seq {s} not in run'))
                    if st == 'verified' and not e.get('proves'):
                        problems.append((f.name, f'branch {i} verified evidence without proves'))
                    got = set()
                    for s in e.get('seq', []):
                        if s in seqs:
                            got |= tokens(seqs[s].get('sql'))
                    if act and not (act & got):
                        warns.append((f.name, f'branch {i} evidence SQL shares no token with action'))
        fac = w.get('factors')
        if not isinstance(fac, list) or len(fac) < 3:
            problems.append((f.name, 'needs at least 3 factor dimensions'))
        for e in w.get('exclusions') or []:
            if not (e.get('feature') and e.get('introduced')):
                problems.append((f.name, 'exclusion needs feature and introduced'))
        v = w.get('verification') or {}
        if not v.get('status'):
            problems.append((f.name, 'verification.status missing'))
        for r in v.get('runs', []):
            if steps_of(r) is None:
                problems.append((f.name, 'verification run missing ' + str(r)))
        stat['branches'] += len(br)
        stat['verified'] += sum(1 for b in br if b.get('status') == 'verified')
        stat['observed'] += sum(1 for b in br if b.get('status') == 'observed')
        stat['candidate'] += sum(1 for b in br if b.get('status') == 'candidate')
    print(json.dumps(dict(stat), ensure_ascii=False))
    for name, why in problems:
        print('PROBLEM', name, why)
    for name, why in warns:
        print('WARN', name, why)
    print('files', len(files), 'problems', len(problems), 'warnings', len(warns))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
