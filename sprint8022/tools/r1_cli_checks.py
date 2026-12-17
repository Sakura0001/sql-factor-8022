"""Executable acceptance checks for R1 model retrieval (task C/D)."""
import csv
import json
import subprocess
import sys
from pathlib import Path

B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B))
import lookup  # noqa: E402


def need(ok, why):
    if not ok:
        raise SystemExit('FAIL: ' + why)


def cli(*args):
    p = subprocess.run([sys.executable, '-B', 'lookup.py', *args], cwd=B, capture_output=True, text=True, timeout=60)
    need(p.returncode == 0, 'cli exit ' + ' '.join(args) + ' ' + p.stderr[-300:])
    return json.loads(p.stdout)


def main():
    jobs = [json.loads(l) for l in (B / 'output/jobs.jsonl').read_text().splitlines()]
    executed = [j['lookup'] for j in jobs if any(v for k, v in (j.get('citations') or {}).items() if k != 'candidate')]
    need(len(executed) == 252, '252 executed entries, got %d' % len(executed))
    # every entry with execution evidence has evidence steps via --proof
    for eid in executed:
        q = lookup.query(eid, proof=True, step_limit=1)
        need(q['count'] == 1 and q['items'][0]['id'] == eid, 'entry not found ' + eid)
        need('sample_note' in q and 'sample_steps' in q, 'sample_steps not preserved ' + eid)
        need(q['evidence']['total_steps'] > 0, 'no deep evidence for ' + eid)
    # all 159 no-sample entries must return evidence
    gap = list(csv.DictReader((B / 'output/r1/inputs/proof-gap.tsv').open(), delimiter='\t'))
    need(len(gap) == 159, 'proof-gap count')
    for row in gap:
        q = lookup.query(row['id'], branches=True, proof=True, step_limit=1)
        need(q['sample_steps'] == [], 'unexpected sample_steps for gap ' + row['id'])
        need(q['evidence']['total_steps'] > 0, 'gap entry has no evidence ' + row['id'])
        need(q['items'][0]['detail']['branches'], 'gap entry has no branches ' + row['id'])
    # ALTER TABLE PARTITION: 9 branches, real evidence despite 0 old sample steps
    q = cli('15.1-ALTER-TABLE-PARTITION', '--branches', '--proof', '--step-limit', '50')
    need(len(q['items'][0]['detail']['branches']) >= 9, 'ALTER TABLE PARTITION branches (>=9)')
    need(q['sample_steps'] == [] and q['evidence']['total_steps'] > 0, 'ALTER TABLE PARTITION evidence')
    need(all(b.get('branch_id') for b in q['items'][0]['detail']['branches']), 'stable branch ids')
    # SET collision: data type vs management statement
    q = cli('SET')
    need(q['count'] == 2, 'SET count')
    need(cli('SET', '--category', '数据类型')['items'][0]['name'] == 'SET' and
         cli('SET', '--category', '数据类型')['items'][0]['category'] == '数据类型', 'SET type')
    need(cli('SET', '--category', '管理')['items'][0]['category'] == '管理', 'SET statement')
    # BINARY correction, NULL and exact comparison
    q = lookup.query('13-BINARY', proof=True, step_limit=500)
    old = [s for s in q['evidence']['steps'] if s['run'] == 'work/evidence/A/binary.json' and s['seq'] == 12]
    need(old, 'BINARY #12 missing')
    rows = old[0]['step']['rows']
    need(len(rows) == 5 and rows[0][0] is None and rows[0][3] == 1, 'BINARY NULL row')
    need([r for r in rows if r[0] == '61000000'][0][-1] == 0, 'BINARY two-zero comparison')
    new = [s for s in q['evidence']['steps'] if s['run'] == 'work/evidence/R1/A/binary-varbinary-formal.json' and s['seq'] == 9]
    need(new and new[0]['step']['rows'] == [['61000000', 0, 1]], 'BINARY R1 assertion')
    need(new[0]['step']['expect_rows'] == [['61000000', 0, 1]], 'BINARY R1 expected rows')
    # branch query and pagination
    bq = cli('--branch', '13-BINARY#B1', '--proof', '--step-limit', '500')
    need(bq['branch']['branch']['citation'] == 'behavior', 'BINARY branch citation')
    need(bq['evidence']['total_steps'] > 1, 'branch evidence')
    p1 = lookup.query('13-BINARY', proof=True, step_limit=5, step_offset=0)
    p2 = lookup.query('13-BINARY', proof=True, step_limit=5, step_offset=5)
    need(p1['evidence']['next'] == 5 and p2['evidence']['offset'] == 5, 'step pagination')
    need(p1['evidence']['steps'] != p2['evidence']['steps'], 'step pages differ')
    # direct run by run_id and by path, with seq filter
    formal = json.loads((B / 'work/evidence/R1/A/binary-varbinary-formal.json').read_text())
    rq = cli('--run', formal['run_id'], '--seq', '9')
    need(rq['total_steps'] == 1 and rq['steps'][0]['seq'] == 9, 'run_id seq query')
    need(rq['steps'][0]['rows'] == [['61000000', 0, 1]], 'run_id raw rows')
    rq2 = cli('--run', 'work/evidence/A/binary.json', '--seq', '12', '--step-limit', '5')
    need(rq2['total_steps'] == 1 and rq2['steps'][0]['rows'][0][0] is None, 'run path raw NULL')
    # error code retrieval
    q = lookup.query('15.2-SELECT', proof=True, step_limit=500)
    need(any(s['step'].get('errno') == 1221 for s in q['evidence']['steps']), 'error 1221 evidence')
    # pure candidate entries
    pure = [j['lookup'] for j in jobs if not any(v for k, v in (j.get('citations') or {}).items() if k != 'candidate')]
    need(len(pure) == 6, '6 pure candidate entries')
    for eid in pure:
        q = lookup.query(eid, branches=True, proof=True)
        need(q['evidence']['total_steps'] == 0, 'pure candidate has evidence ' + eid)
        need(all(b.get('citation') == 'candidate' for b in q['items'][0]['detail']['branches']), 'candidate citation ' + eid)
        need(any(b.get('unknown') for b in q['items'][0]['detail']['branches']), 'candidate reason ' + eid)
    need(lookup.query('DOES NOT EXIST')['count'] == 0, 'negative query')
    print(json.dumps({'executed_entries': len(executed), 'proof_gap_entries': len(gap),
                      'pure_candidate_entries': len(pure), 'cli_checks': 6, 'status': 'PASS'},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
