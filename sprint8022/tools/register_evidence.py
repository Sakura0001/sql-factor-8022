"""Register new R1 evidence runs separately from the reviewed 419-file baseline.

Reads output/evidence-baseline.tsv (immutable baseline paths), scans
work/evidence for files not in it, checks server version/build, and writes
output/evidence-r1.tsv with sha256, path, run_id, group, label.
"""
import hashlib
import json
from pathlib import Path

B = Path(__file__).resolve().parents[1]
QUALIFIED_BUILD = 'e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c'


def main():
    baseline = {line.split('\t')[1] for line in
                (B / 'output/evidence-baseline.tsv').read_text().splitlines() if line.strip()}
    rows = []
    for f in sorted((B / 'work/evidence').rglob('*.json')):
        rel = str(f.relative_to(B))
        if rel in baseline:
            continue
        data = json.loads(f.read_text())
        srv = data.get('server') or {}
        if srv.get('version') != '8.0.22':
            raise SystemExit('unexpected evidence version ' + rel)
        if srv.get('mysqld_sha256') != QUALIFIED_BUILD:
            raise SystemExit('unexpected evidence build ' + rel)
        parts = rel.split('/')
        group = parts[3] if len(parts) > 4 and parts[2] == 'R1' else 'other'
        rows.append([hashlib.sha256(f.read_bytes()).hexdigest(), rel,
                     data.get('run_id', ''), group, str(data.get('label', '')).replace('\t', ' ')[:200]])
    out = B / 'output/evidence-r1.tsv'
    with out.open('w', encoding='utf-8') as fh:
        fh.write('sha256\tpath\trun_id\tgroup\tlabel\n')
        for row in rows:
            fh.write('\t'.join(row) + '\n')
    print(json.dumps({'new_runs': len(rows), 'registry': str(out.relative_to(B))}, ensure_ascii=False))


if __name__ == '__main__':
    main()
