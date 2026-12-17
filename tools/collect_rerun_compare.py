"""汇总「每个包最近两次封存运行」的逐例比对结果。

    python3 -m tools.collect_rerun_compare

输出 reviews/rerun-compare-8022/summary.json，供渲染器如实描述复跑一致性。
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
OUT = ROOT / "reviews" / "rerun-compare-8022"


def main():
    packages = sorted(d.name for d in EVIDENCE.iterdir() if d.is_dir())
    rows = []
    for pkg in packages:
        proc = subprocess.run([sys.executable, "-m", "tools.compare_runs", "--package", pkg],
                              cwd=str(ROOT), capture_output=True, text=True)
        try:
            data = json.loads(proc.stdout)
        except Exception:
            data = {"package": pkg, "comparable": False, "reason": (proc.stdout + proc.stderr)[:200]}
        rows.append(data)
    identical = [r for r in rows if r.get("identical")]
    differing = [r for r in rows if r.get("comparable") and not r.get("identical")]
    summary = {
        "packages": len(rows),
        "comparable": sum(1 for r in rows if r.get("comparable")),
        "identical": len(identical),
        "differing": [{"package": r["package"], "run_a": r.get("run_a"), "run_b": r.get("run_b"),
                       "case_differences": r.get("case_differences", [])[:20]}
                      for r in differing],
        "not_comparable": [r["package"] for r in rows if not r.get("comparable")],
        "note": "比较对象是每个包最近两次封存运行；忽略耗时与时间戳，比较终态、SQL、错误、结果与诊断。",
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if rows and len(rows) == len(identical) else 1


if __name__ == "__main__":
    raise SystemExit(main())
