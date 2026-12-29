"""Run this module's static designs twice on fresh socket-only MySQL 8.0.22 servers."""
import argparse
import gzip
import json
import sys
from pathlib import Path

from cases import designs

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]/'breadth-8022/tools'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True, help='new output directory')
    p.add_argument('--seconds', type=int, default=300, choices=range(1,601), metavar='1..600')
    args = p.parse_args()
    cases = list(designs())
    if not 0 < len(cases) <= 1200 or sum(len(c['steps']) for c in cases) > 16000:
        p.error('case limit exceeded')
    if len({c['case_id'] for c in cases}) != len(cases):
        p.error('duplicate IDs')
    from run_simple import run
    args.out.mkdir(parents=True, exist_ok=False)
    failures = False
    for name in ['a', 'b']:
        result = run(cases, args.seconds)
        payload = json.dumps(result, separators=(',', ':'), ensure_ascii=False).encode()
        (args.out / (name+'.json.gz')).write_bytes(gzip.compress(payload, mtime=0))
        records = result['cases']
        if not result['clean_shutdown'] or not all(c['clean'] for c in records.values()):
            raise RuntimeError('cleanup incomplete')
        diff = sum(not c['complete'] for c in records.values())
        failures |= bool(diff)
        print(name, len(records), 'differences', diff, flush=True)
    return int(failures)


if __name__ == '__main__':
    sys.exit(main())
