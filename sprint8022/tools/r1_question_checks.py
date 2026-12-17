"""Executable checks for output/r1/retrieval-questions.tsv (10 real-use questions)."""
import sys
from pathlib import Path

B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B))
import lookup  # noqa: E402


def need(ok, why):
    if not ok:
        raise SystemExit('FAIL: ' + why)


def ev(q, **kw):
    return lookup.query(q, proof=True, step_limit=2000, **kw)


def main():
    # Q1
    r = ev('INT')
    need(any('2147483648' in (s['step'].get('sql') or '') and s['step'].get('errno') == 1264
             for s in r['evidence']['steps']), 'Q1 INT out of range')
    # Q2
    r = ev('CHAR')
    need(any(s['step'].get('rows') and ['(ab)', 2, 2, '6162', 0] in s['step']['rows']
             for s in r['evidence']['steps']), 'Q2 CHAR trailing space')
    # Q3
    r = ev('ALTER TABLE', branches=True)
    b17 = [b for b in r['items'][0]['detail']['branches'] if b.get('branch_id') == '15.1-ALTER-TABLE#B17']
    need(b17 and 'RENAME TO' in b17[0].get('form', ''), 'Q3 branch B17')
    need(any('RENAME TO' in (s['step'].get('sql') or '') for s in r['evidence']['steps']), 'Q3 RENAME evidence')
    # Q4
    r = ev('INSERT ON DUPLICATE KEY UPDATE')
    affected = {s['step'].get('affected') for s in r['evidence']['steps']
                if 'ON DUPLICATE KEY UPDATE' in (s['step'].get('sql') or '')}
    need({0, 1, 2} <= affected, 'Q4 ODKU affected rows')
    # Q5
    r = ev('SELECT LOCKING READ')
    need(any(s['step'].get('errno') == 3572 and 'NOWAIT' in (s['step'].get('sql') or '')
             for s in r['evidence']['steps']), 'Q5 NOWAIT 3572')
    # Q6
    r = ev('WITH RECURSIVE')
    need(any(s['step'].get('errno') == 3636 for s in r['evidence']['steps']), 'Q6 recursion depth 3636')
    need(any(s['step'].get('errno') == 1235 and 'ORDER BY' in (s['step'].get('sql') or '')
             for s in r['evidence']['steps']), 'Q6 recursive ORDER BY 1235')
    # Q7
    rn = ev('SET NAMES')
    need(any(s['step'].get('rows') == [['utf8mb4', 'utf8mb4', 'utf8mb4', 'utf8mb4_0900_ai_ci']]
             for s in rn['evidence']['steps']), 'Q7 SET NAMES all three')
    need(any(s['step'].get('rows') == [['utf8mb4', 'latin1', 'utf8mb4', 'latin1_swedish_ci']]
             for s in rn['evidence']['steps']), 'Q7 SET NAMES vs SET CHARACTER SET')
    rc = ev('SET CHARACTER SET')
    need(any(s['step'].get('rows') == [['utf8mb4', 'latin1', 'utf8mb4', 'latin1_swedish_ci']]
             for s in rc['evidence']['steps']), 'Q7 SET CHARACTER SET connection')
    # Q8
    r = ev('BINARY')
    old = [s for s in r['evidence']['steps'] if s['run'] == 'work/evidence/A/binary.json' and s['seq'] == 12]
    need(old and [x for x in old[0]['step']['rows'] if x[0] == '61000000'][0][-1] == 0, 'Q8 two-zero false')
    new = [s for s in r['evidence']['steps'] if s['run'] == 'work/evidence/R1/A/binary-varbinary-formal.json' and s['seq'] == 9]
    need(new and new[0]['step']['rows'] == [['61000000', 0, 1]], 'Q8 exact assertion')
    # Q9
    r = lookup.query('EXCEPT', proof=True)
    need(r['count'] == 0 and r['excluded'] and r['excluded'][0]['introduced'] == '8.0.31', 'Q9 version exclusion')
    need(r['sample_steps'] and r['sample_steps'][0]['errno'] == 1064, 'Q9 sample 1064')
    # Q10
    r = ev('ALTER LOGFILE GROUP', branches=True)
    bs = r['items'][0]['detail']['branches']
    need(all(b.get('citation') == 'candidate' for b in bs), 'Q10 candidate')
    need(r['evidence']['total_steps'] == 0, 'Q10 no evidence')
    need(any(b.get('unknown') for b in bs), 'Q10 reason')
    print('PASS 10/10 retrieval questions')


if __name__ == '__main__':
    main()
