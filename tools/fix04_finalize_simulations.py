"""fix-04 D01：收尾顺序的四类变异实验（退出码即结论）。

    python3 -B -m tools.fix04_finalize_simulations

  S1 缺旧报告      ：删除/不提供上一轮语义报告 → 本轮重新生成并对账成功（退出 0）
  S2 前次少一条 D14 ：用少一条告警的旧报告做分流 → 本轮重新生成后对账成功（退出 0）
  S3 后置分流删一条 ：在分流产物上删掉一行 → 对账必须非零退出
  S4 过期索引      ：用被改写的索引副本 → 新鲜度检查必须非零退出
"""
from __future__ import annotations

import csv
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(args):
    proc = subprocess.run([sys.executable, "-B", *args], cwd=str(ROOT),
                          capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


def main() -> int:
    results = []
    failures = []
    tmp = Path(tempfile.mkdtemp(prefix="fix04-sim-"))

    # 本轮语义报告（真实生成一次，供 S1/S2/S3 共用）
    report = tmp / "semantic.json"
    rc, out, err = run(["-m", "checks.semantic", "--out", str(report), "--quiet"])
    if rc not in (0, 1):
        failures.append(f"语义审计无法运行：{err[:200]}")
        print(json.dumps({"failures": failures}, ensure_ascii=False, indent=2))
        return 2

    # S1：没有旧报告时，分流仍必须基于本轮报告并对账成功
    triage1 = tmp / "triage1"
    rc1, _, e1 = run(["-m", "tools.warnings_triage", "--report", str(report), "--out", str(triage1)])
    rc1b, o1b, e1b = run(["-m", "tools.fix04_warnings_reconcile", "--report", str(report),
                           "--triage-dir", str(triage1)])
    results.append({"scenario": "S1 缺旧报告", "triage_exit": rc1, "reconcile_exit": rc1b,
                    "ok": rc1 == 0 and rc1b == 0})
    if not (rc1 == 0 and rc1b == 0):
        failures.append(f"S1 应重建并对账成功：triage={rc1} reconcile={rc1b} {e1b[:200]}")

    # S2：上一轮报告少一条 D14 —— 本轮必须重新生成，不得沿用旧分流
    stale = tmp / "semantic-stale.json"
    doc = json.loads(report.read_text(encoding="utf-8"))
    dropped = None
    for i, f in enumerate(doc["findings"]):
        if f.get("severity") == "warning" and f.get("detector") == "D14":
            dropped = doc["findings"].pop(i)
            break
    stale.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    triage_stale = tmp / "triage-stale"
    rc2, _, _ = run(["-m", "tools.warnings_triage", "--report", str(stale), "--out", str(triage_stale)])
    # 用「本轮报告」对账「旧分流」：必须被发现不一致
    rc2b, o2b, _ = run(["-m", "tools.fix04_warnings_reconcile", "--report", str(report),
                         "--triage-dir", str(triage_stale)])
    results.append({"scenario": "S2 前次少一条 D14", "dropped": (dropped or {}).get("kind"),
                    "triage_exit": rc2, "reconcile_against_current_exit": rc2b,
                    "ok": rc2 == 0 and rc2b != 0})
    if not (rc2 == 0 and rc2b != 0):
        failures.append(f"S2：旧分流对当前报告必须被对账拒绝（triage={rc2} reconcile={rc2b}）")

    # S3：后置分流删一条 → 对账必须非零
    triage3 = tmp / "triage3"
    shutil.copytree(triage1, triage3)
    tsv = triage3 / "warnings.tsv"
    with open(tsv, encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh, delimiter="\t"))
    header, body = rows[0], rows[1:]
    with open(tsv, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(header)
        w.writerows(body[:-1])
    rc3, o3, _ = run(["-m", "tools.fix04_warnings_reconcile", "--report", str(report),
                      "--triage-dir", str(triage3)])
    results.append({"scenario": "S3 后置分流删一条", "reconcile_exit": rc3, "ok": rc3 != 0})
    if rc3 == 0:
        failures.append("S3：分流被删一行后对账仍返回成功")

    # S4：过期/被改写的索引 → 新鲜度必须非零
    bad_index = tmp / "kb-bad.sqlite"
    shutil.copyfile(ROOT / "build" / "kb-8022.sqlite", bad_index)
    import sqlite3
    con = sqlite3.connect(bad_index)
    con.execute("UPDATE runs SET is_latest = 0 WHERE run_id = ("
                "SELECT run_id FROM runs WHERE is_latest = 1 LIMIT 1)")
    con.commit()
    con.close()
    rc4, o4, _ = run(["-m", "tools.fix04_index_freshness", "--index", str(bad_index),
                      "--skip-mtime"])
    results.append({"scenario": "S4 过期/被改写索引", "freshness_exit": rc4, "ok": rc4 != 0})
    if rc4 == 0:
        failures.append("S4：被改写的索引仍通过新鲜度检查")

    print(json.dumps({"results": results, "failures": failures, "ok": not failures},
                     ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
