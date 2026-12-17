"""Ensure the log-driven card builder refuses failures, missing commands, stale digests and old package results."""
import json, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
BUILDER = ROOT / 'phase2-work/tools/build_result_cards.py'
LOG = ROOT / 'phase2-work/a02/logs/command-results.json'
orig = json.loads(LOG.read_text())
def run_case(name, mutate):
    log = json.loads(json.dumps(orig))
    mutate(log)
    with tempfile.TemporaryDirectory(prefix='a02-card-neg-') as td:
        lp = Path(td) / 'log.json'; lp.write_text(json.dumps(log, ensure_ascii=False))
        out = Path(td) / 'cards'
        p = subprocess.run([sys.executable, '-B', str(BUILDER), '--log', str(lp), '--out-root', str(out)], cwd=ROOT, capture_output=True, text=True, timeout=180)
        cards = list(out.glob('*/result.json')) if out.exists() else []
        ok = p.returncode != 0 and not cards
        return {'exit': p.returncode, 'cards_written': len(cards), 'last': (p.stderr or p.stdout).strip().splitlines()[-1:] , 'rejected': ok}
cases = {}
cases['missing-command'] = run_case('missing-command', lambda log: log['commands'].pop(0))
def fail_cmd(log):
    args = [c for c in log['commands'] if c['id'] == 'clean.p2_a01_checks']
    # if removed from pop order, find by id robustly
    for c in log['commands']:
        if c['id'] == 'clean.p2_a01_checks': c['exit_code'] = 1
cases['failed-command'] = run_case('failed-command', fail_cmd)
cases['old-package'] = run_case('old-package', lambda log: log.__setitem__('release_sha256', '0'*64))
cases['stale-digest'] = run_case('stale-digest', lambda log: log.__setitem__('candidate_digest', '0'*64))
out = ROOT / 'phase2-work/a02/logs/build-cards-negative.json'
out.write_text(json.dumps(cases, ensure_ascii=False, indent=2) + '\n')
for k, v in cases.items(): print(k, v)
if not all(v['rejected'] for v in cases.values()):
    raise SystemExit('FAIL: builder accepted a bad log')
print('PASS: builder rejected missing command, failed command, old package and stale digest without writing cards')
