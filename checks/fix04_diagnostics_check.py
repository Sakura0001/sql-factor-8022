"""fix-04 A06/A07 验收：诊断观测贯通与否定判据（退出码即结论）。

    python3 -B -m checks.fix04_diagnostics_check

检查：
  1. 派生索引的每个步骤都有 diagnostics_state；最新运行中不存在 unknown（缺计数/采集失败）；
  2. 被跳过的步骤一律 not_executed，且不得带「零诊断」含义；
  3. 判定函数 diagnostics_state 的四种输入（空/非空/未知/未执行）行为正确；
  4. 查询端反例：T-binary-varwidth 的「跳过 write + diagnostics=empty」必须为 0；
     同一批跳过步骤用 executed=0 必须能查到（显式检索跳过仍然可用）；
  5. 正式计划里存在使用 diagnostics_empty 的正例，且同一会话有 Note/Warning/Error 对照；
  6. 未执行步骤不得凭缺字段命中 warnings=none / notes=none / errors=none / rows=empty / errno=none。
"""
from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "build" / "kb-8022.sqlite"
sys.path.insert(0, str(ROOT))

from tools.factor_index.build import diagnostics_state  # noqa: E402
import lookup as L  # noqa: E402


def run_cli(args):
    proc = subprocess.run([sys.executable, "lookup.py"] + args, cwd=ROOT,
                          capture_output=True, text=True)
    return proc.returncode, (json.loads(proc.stdout) if proc.stdout.strip() else {})


def main() -> int:
    failures = []
    conn = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row

    null_state = conn.execute("SELECT count(*) FROM steps WHERE diagnostics_state IS NULL").fetchone()[0]
    if null_state:
        failures.append(f"存在 {null_state} 个步骤没有 diagnostics_state")
    latest_unknown = conn.execute(
        "SELECT count(*) FROM steps s JOIN runs r ON r.run_id=s.run_id AND r.is_latest=1 "
        "WHERE s.diagnostics_state='unknown'").fetchone()[0]
    if latest_unknown:
        failures.append(f"最新运行中有 {latest_unknown} 个步骤诊断状态为 unknown")
    bad_skipped = conn.execute(
        "SELECT count(*) FROM steps WHERE skipped=1 AND diagnostics_state<>'not_executed'").fetchone()[0]
    if bad_skipped:
        failures.append(f"{bad_skipped} 个被跳过步骤的诊断状态不是 not_executed")
    empty_but_count = conn.execute(
        "SELECT count(*) FROM steps WHERE diagnostics_state='empty' AND "
        "(diagnostics_count IS NULL OR diagnostics_count<>0)").fetchone()[0]
    if empty_but_count:
        failures.append(f"{empty_but_count} 个步骤被记为 empty 但总数不是 0")
    nonempty_but_zero = conn.execute(
        "SELECT count(*) FROM steps WHERE diagnostics_state='nonempty' AND "
        "(diagnostics_count IS NULL OR diagnostics_count=0)").fetchone()[0]
    if nonempty_but_zero:
        failures.append(f"{nonempty_but_zero} 个步骤被记为 nonempty 但总数为 0 或缺失")

    # 判定函数单测
    cases = [
        ({"diagnostics_count": 0}, False, "empty"),
        ({"diagnostics_count": 3}, False, "nonempty"),
        ({}, False, "unknown"),
        ({"diagnostics_count": 2, "diagnostics_error": "采集失败"}, False, "unknown"),
        ({"diagnostics_count": 0, "diagnostics_source_unclear": True}, False, "unknown"),
        ({"diagnostics_count": 0}, True, "not_executed"),
    ]
    for step, skipped, want in cases:
        got = diagnostics_state(step, skipped)
        if got != want:
            failures.append(f"diagnostics_state({step}, skipped={skipped}) = {got}，应为 {want}")

    # 查询端反例
    rc, out = run_cli(["atoms", "--package", "T-binary-varwidth",
                       "--step-cond", "phase=write", "--step-cond", "executed=0",
                       "--step-cond", "diagnostics=empty", "--json"])
    if out.get("count") != 0:
        failures.append(f"跳过 write + diagnostics=empty 应为 0，实际 {out.get('count')}")
    rc, out = run_cli(["atoms", "--package", "T-binary-varwidth",
                       "--step-cond", "phase=write", "--step-cond", "executed=0", "--json"])
    if not out.get("count"):
        failures.append("跳过 write + executed=0 应仍可查到（显式检索跳过）")

    # 正式计划里的 diagnostics_empty 正例与对照
    plan = json.loads((ROOT / "plans/8022/T-binary-varwidth.json").read_text(encoding="utf-8"))
    diag_cases = [c for c in plan["cases"] if c["case_id"].startswith("cas.T-binary-varwidth.diag-")]
    if len(diag_cases) < 2:
        failures.append("正式计划缺少 diagnostics_empty 正例/对照用例")
    has_empty = any(any((s.get("expected") or {}).get("diagnostics_empty") for s in c["steps"])
                    for c in diag_cases)
    if not has_empty:
        failures.append("正式计划没有使用 diagnostics_empty 判据")
    joined = json.dumps(diag_cases, ensure_ascii=False)
    for token in ("diagnostic_codes", "warning_subset", "errno"):
        if token not in joined:
            failures.append(f"对照用例缺少 {token} 判据")

    # 未执行步骤不得凭缺字段命中否定判据
    skipped_step = {"executed": 0, "diagnostics": [], "diagnostics_count": None,
                    "diagnostics_state": "not_executed", "diagnostics_truncated": False,
                    "errno": None, "rows": None, "sql": "INSERT INTO t VALUES (1)",
                    "phase": "write", "verdict": "skipped", "skip_reason": "依赖步骤 [1] 未成功"}
    for key, value in (("warnings", "none"), ("notes", "none"), ("errors", "none"),
                       ("rows", "empty"), ("errno", "none"), ("diagnostics", "empty")):
        if L.step_pred_ok(skipped_step, key, value):
            failures.append(f"未执行步骤不应命中否定判据 {key}={value}")
    if not L.step_pred_ok(skipped_step, "executed", "0"):
        failures.append("未执行步骤应能命中 executed=0")
    if not L.step_pred_ok(skipped_step, "skip-reason~", "依赖步骤"):
        failures.append("未执行步骤应能按 skip-reason~ 检索")

    # 采集失败 / 截断 / 旧档缺计数各有独立行为
    err_step = dict(skipped_step, executed=1, diagnostics_count=2, diagnostics_error="SHOW WARNINGS 失败",
                    diagnostics_state="unknown")
    if L.step_pred_ok(err_step, "diagnostics", "empty") or L.step_pred_ok(err_step, "warnings", "none"):
        failures.append("采集失败的步骤不得命中零诊断/零警告")
    trunc_step = dict(skipped_step, executed=1, diagnostics_count=5, diagnostics_truncated=True,
                      diagnostics_state="nonempty", diagnostics=[])
    if L.step_pred_ok(trunc_step, "warnings", "none"):
        failures.append("明细被截断的步骤不得命中零警告")
    old_step = dict(skipped_step, executed=1, diagnostics_count=None, diagnostics_state="unknown")
    if L.step_pred_ok(old_step, "diagnostics", "empty"):
        failures.append("旧档缺计数的步骤不得命中零诊断")

    conn.close()
    print(json.dumps({"checked": ["index_state", "skipped_state", "unit", "query_counterexample",
                                  "plan_positive_case", "negative_predicates"],
                      "failures": failures, "ok": not failures}, ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
