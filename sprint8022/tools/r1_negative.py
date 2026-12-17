"""Copy the sprint to a temp directory and prove three corruptions are rejected.

1. mutate rows in a baseline evidence file   -> check must fail (hash baseline)
2. rebind a branch to another existing seq    -> check must fail (work/branches + sealed binding)
3. delete a work entry                        -> check must fail (missing work file)
The original tree is never modified.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]


def run_check(root):
    p = subprocess.run([sys.executable, '-B', 'tools/check.py'], cwd=root, capture_output=True,
                       text=True, timeout=120)
    return p.returncode, (p.stdout + p.stderr).strip().splitlines()[-1:]


def main():
    with tempfile.TemporaryDirectory(prefix='r1-negative-') as tmp:
        root = Path(tmp) / 'sprint8022'
        shutil.copytree(HERE, root, symlinks=True)
        rc, tail = run_check(root)
        print('clean check.py', rc, tail)
        if rc:
            raise SystemExit('clean copy must pass')
        evidence = root / 'work/evidence/A/binary.json'
        original = evidence.read_bytes()
        d = json.loads(original)
        step = next(s for s in d['steps'] if s['seq'] == 12)
        if not step.get('rows'):
            raise SystemExit('expected a rows sample at binary.json#12')
        step['rows'] = []
        evidence.write_text(json.dumps(d, ensure_ascii=False))
        rc, tail = run_check(root)
        print('mutate rows', rc, tail)
        evidence.write_bytes(original)
        if rc == 0:
            raise SystemExit('rows mutation was not rejected')
        work = root / 'work/13-BINARY.json'
        original = work.read_bytes()
        d = json.loads(original)
        run = json.loads((root / d['branches'][0]['evidence'][0]['run']).read_text())
        seqs = d['branches'][0]['evidence'][0]['seq']
        existing = {s['seq'] for s in run['steps']}
        replacement = next(s for s in sorted(existing) if s != seqs[0])
        seqs[0] = replacement
        work.write_text(json.dumps(d, ensure_ascii=False))
        rc, tail = run_check(root)
        print('rebind existing seq', rc, tail)
        work.write_bytes(original)
        if rc == 0:
            raise SystemExit('wrong existing seq binding was not rejected')
        work.unlink()
        rc, tail = run_check(root)
        print('delete work entry', rc, tail)
        if rc == 0:
            raise SystemExit('deleted work entry was not rejected')
    print('NEGATIVE OK: all three corruptions rejected')
    return 0


if __name__ == '__main__':
    sys.exit(main())
