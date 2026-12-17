"""fix-05 05-06 验收：告警对账与封存内容门禁的错误注入负例（一次性副本）。

    python3 -B -m checks.fix05_consistency_gates

正常数据必须通过；下列每一种错误注入都必须让对应检查非零退出：
  1. 告警条数不变、只替换一条 reference → tools.fix04_warnings_reconcile 失败
  2. 索引副本里把 .1976.s06 的 errno 从 1406 改成 0 → tools.fix05_sealed_consistency 失败
     （tools.fix04_index_freshness 仍应通过：它只负责运行集合与时间）
  3. 索引副本里把一条 claim_links 改挂到另一个结论 → tools.fix05_sealed_consistency 失败
  4. 索引副本里把一条步骤的 verdict 改写 → tools.fix05_sealed_consistency 失败
被测坏样本在核对前**不会**被自动重建。
"""
from __future__ import annotations

import csv
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(args, cwd=None):
    proc = subprocess.run([sys.executable, "-B", *args], cwd=str(cwd or ROOT),
                          capture_output=True, text=True, timeout=1800)
    return proc.returncode, proc.stdout, proc.stderr


def main() -> int:
    failures = []
    results = []
    tmp = Path(tempfile.mkdtemp(prefix="fix05-gates-"))

    # ---- 1. 告警对账：只换 reference
    report = tmp / "semantic.json"
    rc, out, err = run(["-m", "checks.semantic", "--out", str(report), "--quiet"])
    if rc not in (0, 1):
        failures.append(f"语义审计无法运行：{err[-200:]}")
    triage = tmp / "triage"
    rc_t, _, err_t = run(["-m", "tools.warnings_triage", "--report", str(report), "--out", str(triage)])
    rc_ok, _, _ = run(["-m", "tools.fix04_warnings_reconcile", "--report", str(report),
                       "--triage-dir", str(triage)])
    results.append({"case": "正常分流对账", "rc": rc_ok, "ok": rc_t == 0 and rc_ok == 0})
    if not (rc_t == 0 and rc_ok == 0):
        failures.append(f"正常分流对账应通过：triage={rc_t} reconcile={rc_ok}")

    tsv = triage / "warnings.tsv"
    with open(tsv, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    original = rows[0]["reference"]
    rows[0]["reference"] = "synthetic.changed.reference"
    with open(tsv, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    rc_swap, _, _ = run(["-m", "tools.fix04_warnings_reconcile", "--report", str(report),
                         "--triage-dir", str(triage)])
    results.append({"case": "只替换一条 reference（条数不变）", "rc": rc_swap, "ok": rc_swap != 0})
    if rc_swap == 0:
        failures.append("只替换 reference 后对账仍然通过")

    # ---- 2/3/4. 索引副本注入
    base = ROOT / "build" / "kb-8022.sqlite"

    def fresh_copy(name):
        target = tmp / name
        shutil.copyfile(base, target)
        return target

    def sealed(index_path):
        return run(["-m", "tools.fix05_sealed_consistency", "--index", str(index_path)])[0]

    def freshness(index_path):
        return run(["-m", "tools.fix04_index_freshness", "--index", str(index_path)])[0]

    clean = fresh_copy("clean.sqlite")
    rc_clean = sealed(clean)
    results.append({"case": "未篡改索引副本", "rc": rc_clean, "ok": rc_clean == 0})
    if rc_clean != 0:
        failures.append("未篡改的索引副本应通过封存一致性")

    bad_errno = fresh_copy("errno.sqlite")
    with sqlite3.connect(bad_errno) as con:
        changed = con.execute(
            "UPDATE steps SET errno=0 WHERE case_id='cas.T-type-binary.txn-update-statement-failure-strict.1976' "
            "AND step_id LIKE '%.s06' AND errno=1406 "
            "AND run_id IN (SELECT run_id FROM runs WHERE is_latest=1)").rowcount
        con.commit()
    rc_errno = sealed(bad_errno)
    rc_fresh = freshness(bad_errno)
    results.append({"case": ".1976.s06 errno 1406→0", "changed": changed,
                    "sealed_rc": rc_errno, "freshness_rc": rc_fresh,
                    "ok": changed == 1 and rc_errno != 0 and rc_fresh == 0})
    if changed != 1:
        failures.append(f".1976.s06 注入未命中（changed={changed}）")
    if rc_errno == 0:
        failures.append("改 .1976.s06 的 errno 后封存一致性仍然通过")
    if rc_fresh != 0:
        failures.append("index_freshness 不应负责内容（改 errno 后应仍然通过）")

    bad_claim = fresh_copy("claim.sqlite")
    with sqlite3.connect(bad_claim) as con:
        row = con.execute("SELECT claim_id, run_id, case_id, step_id, use FROM claim_links "
                          "WHERE step_id IS NOT NULL LIMIT 1").fetchone()
        other = con.execute("SELECT claim_id FROM claims WHERE claim_id <> ? LIMIT 1",
                            (row[0],)).fetchone()[0]
        changed = con.execute(
            "UPDATE claim_links SET claim_id=? WHERE claim_id=? AND run_id=? AND case_id=? "
            "AND step_id IS ? AND use IS ?", (other, row[0], row[1], row[2], row[3], row[4])).rowcount
        con.commit()
    rc_claim = sealed(bad_claim)
    results.append({"case": "claim_links 改挂到另一个结论", "changed": changed,
                    "sealed_rc": rc_claim, "ok": changed >= 1 and rc_claim != 0})
    if rc_claim == 0:
        failures.append("错误关联 claim 后封存一致性仍然通过")

    bad_verdict = fresh_copy("verdict.sqlite")
    with sqlite3.connect(bad_verdict) as con:
        changed = con.execute(
            "UPDATE steps SET verdict='match' WHERE verdict='observed' "
            "AND run_id IN (SELECT run_id FROM runs WHERE is_latest=1)").rowcount
        con.commit()
    rc_verdict = sealed(bad_verdict)
    results.append({"case": "把最新运行的 observed 步骤改写成 match", "changed": changed,
                    "sealed_rc": rc_verdict, "ok": changed >= 1 and rc_verdict != 0})
    if rc_verdict == 0:
        failures.append("改写步骤 verdict 后封存一致性仍然通过")

    print(json.dumps({"results": results, "failures": failures, "ok": not failures},
                     ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
