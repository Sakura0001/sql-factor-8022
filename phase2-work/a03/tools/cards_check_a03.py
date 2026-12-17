"""Check A03 cards: task dependencies, source existence, log/command consistency, preserved A01/A02."""
import hashlib, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
W = ROOT/'phase2-work'; A = W/'a03'
log = json.loads((A/'logs/command-results.json').read_text())
cmds = {c['id']: c for c in log['commands']}
out = {'digest': log['clean_digest'], 'commands': len(log['commands']), 'cards': {}, 'missing_sources': {}, 'log_mismatch': {}}
for line in (ROOT/'docs/phase2-8022/tasks.jsonl').read_text().splitlines():
    t = json.loads(line)
    if t['wave'] != 'A': continue
    p = A/t['id']/'result.json'; d = json.loads(p.read_text())
    assert d['task_id'] == t['id'] and d['target'] == '8.0.22' and d['status'] == 'done' and d['verification'], t['id']
    assert sorted(d['dependencies']) == sorted(t['depends_on']), (t['id'], d['dependencies'], t['depends_on'])
    miss = [s for s in d['sources'] if not (ROOT/s).exists()]
    if miss: out['missing_sources'][t['id']] = miss
    mism = []
    for v in d['verification']:
        c = cmds.get(v['id'])
        if not c or any(c.get(k) != v.get(k) for k in ('command','exit_code','cwd_kind')):
            mism.append(v['id'])
    if mism: out['log_mismatch'][t['id']] = mism
    out['cards'][t['id']] = {'verification': len(d['verification']), 'dependencies': d['dependencies'], 'sources': len(d['sources'])}
assert len(out['cards']) == 13 and not out['missing_sources'] and not out['log_mismatch']
# A01/A02 preservation
a01 = {'phase2-work/handoff/p2-a01.md':'6168980fba2e6dacbe488780314f9de0033f6717ef65f487437dbd56cdc76ea0',
       'phase2-work/releases/mysql-8022-p2-a01.zip':'62a4f9c0e61b3578129213317d6e08458fee82cadd89b36a9ae6d67555fa8f18'}
a02 = json.loads((A/'logs/a02-preserved.json').read_text())
for rel, h in {**a01, **a02}.items():
    assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest() == h, rel
for c in out['cards']:
    assert (ROOT/'phase2-work'/c/'result.json').read_bytes() == (ROOT/'phase2-work/a01-snapshot/cards'/c/'result.json').read_bytes(), c
out['a01_a02_preserved'] = True
(A/'logs/cards-check.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'status':'PASS','cards':len(out['cards']),'missing_sources':out['missing_sources'],'log_mismatch':out['log_mismatch'],'a01_a02_preserved':True}))
