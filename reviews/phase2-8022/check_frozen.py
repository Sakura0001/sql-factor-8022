"""Check every file pinned before the first Phase 2 dispatch, without updating it."""
import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[1]
pinned = json.loads((here / 'frozen.json').read_text(encoding='utf-8'))
if not pinned:
    raise SystemExit('No baseline files')
errors = 0
for name, expected in pinned.items():
    path = root / name
    try:
        digest = hashlib.sha256()
        with path.open('rb') as reader:
            for block in iter(lambda: reader.read(1024 * 1024), b''):
                digest.update(block)
    except OSError as exc:
        errors += 1
        print(f'UNREADABLE {name} {exc}')
        continue
    if digest.hexdigest() != expected:
        print(f'CHANGED {name}')
        errors += 1
print(f'Baseline {len(pinned) - errors}/{len(pinned)} unchanged')
raise SystemExit(int(errors > 0))
