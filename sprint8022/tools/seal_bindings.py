"""Seal the branch -> evidence (run, seq) bindings of the R1 delivery.

The manifest is intentionally explicit: any later change to a branch's
evidence pointer must be followed by a reviewed re-seal.  It is not a
replacement for the 419-file source hash baseline.
"""
import json
from pathlib import Path

B = Path(__file__).resolve().parents[1]


def signature(b):
    refs = []
    for e in b.get('evidence') or []:
        for seq in e.get('seq') or []:
            refs.append(f"{e.get('run')}#{seq}")
    return ','.join(refs)


def main():
    rows = []
    for line in (B / 'output/branches.jsonl').read_text().splitlines():
        d = json.loads(line)
        for b in d.get('branches') or []:
            rows.append([b.get('branch_id', ''), signature(b)])
    out = B / 'output/evidence-bindings.tsv'
    with out.open('w', encoding='utf-8') as fh:
        fh.write('branch_id\trefs\n')
        for row in rows:
            fh.write('\t'.join(row) + '\n')
    print(json.dumps({'bindings': len(rows), 'manifest': str(out.relative_to(B))}, ensure_ascii=False))


if __name__ == '__main__':
    main()
