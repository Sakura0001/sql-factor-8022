"""Write the R1 audit before/after snapshot without modifying the review directory."""
import collections
import json
from pathlib import Path

B = Path(__file__).resolve().parents[1]
R = B / 'output/r1'


def norm(s):
    return ' '.join((s or '').strip().rstrip(';').split())


def main():
    before = json.loads((R / 'inputs/audit.json').read_text())
    runs = {}
    for f in sorted((B / 'work/evidence').rglob('*.json')):
        rel = str(f.relative_to(B))
        runs[rel] = json.loads(f.read_text())
    all_steps = [s for r in runs.values() for s in r.get('steps') or []]
    used = set()
    used_cited = set()
    status = collections.Counter()
    citation = collections.Counter()
    counters = collections.Counter()
    for line in (B / 'output/branches.jsonl').read_text().splitlines():
        d = json.loads(line)
        for b in d.get('branches') or []:
            status[b.get('status')] += 1
            citation[b.get('citation')] += 1
            refs = []
            for e in b.get('evidence') or []:
                used.add(e['run'])
                used_cited.add(e['run'])
                data = runs.get(e['run']) or {}
                byseq = {s['seq']: s for s in data.get('steps') or []}
                for seq in e.get('seq') or []:
                    if seq in byseq:
                        refs.append(byseq[seq])
            if b.get('status') != 'verified':
                continue
            hit = [s for s in refs if norm(s.get('sql')) == norm(b.get('action'))]
            opts = dict(
                no_explicit_expected=not any(s.get('expect_errno') is not None or s.get('expect_rows') is not None for s in refs),
                action_not_literal=not hit,
                failed_expectation=any(s.get('errno_ok') is False or s.get('rows_ok') is False for s in refs),
                all_error=all(s.get('errno') for s in refs) if refs else False,
                connection_error=any(s.get('errno') in (2006, 2013) for s in refs),
            )
            for k, v in opts.items():
                if v:
                    counters['verified_' + k] += 1
    cards = [json.loads(l) for l in (B / 'output/catalog.jsonl').read_text().splitlines()]
    work = {p.stem: json.loads(p.read_text()) for p in (B / 'work').glob('*.json')}
    no_smoke = sum(1 for c in cards if not c['sample_seq'] and
                   any(b.get('status') in ('verified', 'observed') for b in work[c['id']]['branches']))
    jobs = [json.loads(l) for l in (B / 'output/jobs.jsonl').read_text().splitlines()]
    after = {
        'topics': len(work),
        'branches': sum(len(d['branches']) for d in work.values()),
        'files': len(runs),
        'run_ids': len({r.get('run_id') for r in runs.values()}),
        'steps': len(all_steps),
        'expect_errno': sum(s.get('expect_errno') is not None for s in all_steps),
        'expect_rows': sum(s.get('expect_rows') is not None for s in all_steps),
        'mismatches': sum(s.get('errno_ok') is False or s.get('rows_ok') is False for s in all_steps),
        'verified_or_observed_files': len(used),
        'status': dict(status),
        'citation': dict(citation),
        'used': len(used_cited),
        'no_smoke_but_evidence': no_smoke,
        'job_state': dict(collections.Counter(j['state'] for j in jobs)),
        'verified_no_explicit_expected': counters['verified_no_explicit_expected'],
        'verified_action_not_literal': counters['verified_action_not_literal'],
        'verified_failed_expectation': counters['verified_failed_expectation'],
        'verified_all_error': counters['verified_all_error'],
        'verified_connection_error': counters['verified_connection_error'],
    }
    (R / 'audit-before-after.json').write_text(json.dumps({'before': before, 'after': after}, ensure_ascii=False,
                                                          indent=2) + '\n')
    print(json.dumps(after, ensure_ascii=False))


if __name__ == '__main__':
    main()
