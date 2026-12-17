"""fix-04 D01：派生索引新鲜度与完整性（退出码即结论）。

    python3 -B -m tools.fix04_index_freshness [--index PATH]

检查：
  1. 每个含 summary.json 的封存运行目录在索引 runs 表里都有行；
  2. 每个包的 is_latest 恰好一行，且等于按 started_utc 最新的完整运行；
  3. 索引文件修改时间不早于最新的证据文件（防止用过期索引继续收尾）；
  4. runs.incomplete 与 summary.json 一致。
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
INDEX = ROOT / "build" / "kb-8022.sqlite"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, default=INDEX)
    parser.add_argument("--skip-mtime", action="store_true",
                        help="只检查内容一致性（用于负例构造）")
    args = parser.parse_args(argv)
    problems = []
    if not args.index.is_file():
        print(json.dumps({"ok": False, "problems": [f"缺少索引 {args.index}"]},
                         ensure_ascii=False, indent=2))
        return 2
    con = sqlite3.connect(f"file:{args.index}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    runs = {r["run_id"]: dict(r) for r in con.execute("SELECT * FROM runs")}
    latest_by_pkg = {}
    newest_evidence_mtime = 0.0
    for pkg_dir in sorted(EVIDENCE.glob("*")):
        if not pkg_dir.is_dir():
            continue
        candidates = []
        for run_dir in sorted(pkg_dir.glob("*")):
            summary_path = run_dir / "summary.json"
            if not summary_path.is_file():
                continue
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            env_path = run_dir / "environment.json"
            env = json.loads(env_path.read_text(encoding="utf-8")) if env_path.is_file() else {}
            run_id = summary.get("run_id", run_dir.name)
            if run_id not in runs:
                problems.append(f"运行 {run_id} 在证据中存在，但索引里没有")
                continue
            if bool(runs[run_id]["incomplete"]) != bool(summary.get("incomplete")):
                problems.append(f"运行 {run_id} 的 incomplete 与 summary.json 不一致")
            for f in run_dir.iterdir():
                newest_evidence_mtime = max(newest_evidence_mtime, f.stat().st_mtime)
            if not summary.get("incomplete"):
                candidates.append((env.get("started_utc") or "", run_id))
        if candidates:
            latest_by_pkg[pkg_dir.name] = max(candidates)[1]

    for pkg, run_id in latest_by_pkg.items():
        flagged = [r["run_id"] for r in runs.values()
                   if r["package"] == pkg and r["is_latest"] == 1]
        if flagged != [run_id]:
            problems.append(f"{pkg}: is_latest={flagged}，应为 [{run_id}]")

    if not args.skip_mtime and args.index.stat().st_mtime < newest_evidence_mtime:
        problems.append("索引文件早于最新证据文件（过期索引）")
    con.close()
    print(json.dumps({"index": str(args.index), "runs": len(runs),
                      "latest_packages": len(latest_by_pkg),
                      "problems": problems, "ok": not problems},
                     ensure_ascii=False, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
