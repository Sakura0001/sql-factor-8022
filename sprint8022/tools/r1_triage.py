"""Build R1 mismatch triage tables from the independent review and branch reviews."""
import csv
import json
from pathlib import Path

B = Path(__file__).resolve().parents[1]
R = B / 'output/r1'


def read_tsv(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def main():
    disagreements = read_tsv(R / 'inputs/all-disagreements.tsv')
    branches = []
    for line in (B / 'output/branches.jsonl').read_text().splitlines():
        d = json.loads(line)
        for b in d.get('branches') or []:
            branches.append((d['id'], d['name'], d.get('category'), b))
    # branch references for each (run, seq)
    refs = {}
    for eid, name, cat, b in branches:
        for e in b.get('evidence') or []:
            for seq in e.get('seq') or []:
                refs.setdefault((e.get('run'), seq), []).append((eid, name, cat, b))
    triage = []
    referenced = []
    unresolved = 0
    for row in disagreements:
        run, seq = row['run'], int(row['seq'])
        bs = refs.get((run, seq), [])
        dispositions, roles, basis, rechecks = [], [], [], []
        for eid, name, cat, b in bs:
            review = b.get('review') or {}
            m = next((m for m in review.get('mismatches') or []
                      if m.get('run') == run and m.get('seq') == seq), None)
            if m:
                if m.get('disposition') == 'unresolved':
                    unresolved += 1
                dispositions.append(str(m.get('disposition', '')))
                roles.append(str(m.get('role', '')))
                if m.get('basis'):
                    basis.append(str(m.get('basis')))
                rc = m.get('recheck') or {}
                if rc:
                    rechecks.append(str(rc.get('run', '')) + '#' + ','.join(str(x) for x in rc.get('seq', [])))
            else:
                dispositions.append('untriaged_branch_reference')
                basis.append('分支引用了该步骤，但节点未记录 review 处置')
        if not bs:
            disposition = 'unreferenced_raw_record'
            role = '-'
            basis_text = '未被任何分支 evidence 引用；保留在原始档案，不作为可引用证据。'
        else:
            disposition = ' | '.join(sorted(set(dispositions)))
            role = ' | '.join(sorted(set(roles))) or '-'
            basis_text = ' | '.join(sorted(set(basis)))[:1200]
        triage.append([run, seq, row.get('expected_errno', ''), row.get('errno', ''),
                       row.get('expected_rows_prefix', ''), row.get('rows_prefix', ''),
                       ','.join(b.get('branch_id', '') for _, _, _, b in bs),
                       ','.join(f"{eid}:{b.get('status')}:{b.get('citation')}" for eid, _, _, b in bs),
                       ','.join(sorted({b.get('citation', '') for _, _, _, b in bs})),
                       disposition, role, basis_text,
                       ';'.join(sorted(set(rechecks)))[:500]])
        for eid, name, cat, b in bs:
            review = b.get('review') or {}
            m = next((m for m in review.get('mismatches') or []
                      if m.get('run') == run and m.get('seq') == seq), None)
            if m:
                rc = m.get('recheck') or {}
                referenced.append([eid, name, cat, b.get('branch_id'), b.get('form', ''),
                                   b.get('status'), b.get('citation'), run, seq, m.get('role', ''),
                                   m.get('expected', ''), m.get('actual', ''), m.get('disposition', ''),
                                   m.get('basis', ''),
                                   (str(rc.get('run', '')) + '#' + ','.join(str(x) for x in rc.get('seq', []))) if rc else ''])
    with (R / 'disagreement-triage.tsv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow('run seq expected_errno errno expected_rows_prefix rows_prefix referenced_branch_ids '
                   'referenced_branch_status_citation reference_citations disposition role basis recheck'.split())
        w.writerows(triage)
    with (R / 'mismatch-refs-r1.tsv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow('id name category branch_id form status citation run seq role expected actual '
                   'disposition basis recheck'.split())
        w.writerows(referenced)
    # unique failed steps referenced by branches
    steps = {}
    for row in referenced:
        key = (row[7], row[8])
        steps.setdefault(key, []).append(row)
    with (R / 'mismatch-steps.tsv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow('run seq branch_ids statuses roles dispositions basis recheck'.split())
        for (run, seq), rows in sorted(steps.items()):
            w.writerow([run, seq, ','.join(sorted({r[3] for r in rows})), ','.join(sorted({r[5] for r in rows})),
                        ','.join(sorted({r[9] for r in rows})), ','.join(sorted({r[12] for r in rows})),
                        ' | '.join(sorted({r[13] for r in rows}))[:1200],
                        ';'.join(sorted({r[14] for r in rows if r[14]}))[:500]])
    summary = {
        'disagreements': len(disagreements),
        'referenced_failed_steps': len(steps),
        'referenced_branch_rows': len(referenced),
        'referenced_by_verified': len({r[3] for r in referenced if r[5] == 'verified'}),
        'referenced_by_observed': len({r[3] for r in referenced if r[5] == 'observed'}),
        'unreferenced': sum(1 for t in triage if t[9] == 'unreferenced_raw_record'),
        'unresolved_rows': unresolved,
        'dispositions': {},
    }
    for t in triage:
        summary['dispositions'][t[9]] = summary['dispositions'].get(t[9], 0) + 1
    (R / 'triage-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
