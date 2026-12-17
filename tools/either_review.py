"""审计 either 用例逐条复核表（169 条）。

    python3 -m tools.either_review

读取审计基线 reviews/audit-8022-20261213/either.tsv（不得修改），
对每一条在**该包最新封存运行**中重新定位该用例，输出：
旧状态 / 问题 / 判据来源 / 实际观测 / 新状态 / 新证据编号（run_id + case_id）。
输出到 reviews/either-review-8022/（either.tsv、summary.json、README.md）。
本工具只做汇总，不重新执行数据库；新状态来自真实重跑后的封存证据。
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "reviews" / "audit-8022-20261213" / "either.tsv"
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
PLANS = ROOT / "plans" / "8022"
OUT = ROOT / "reviews" / "either-review-8022"

MAIN_PHASES = ("define", "write", "read", "observe", "sql")


def latest_run(package):
    base = EVIDENCE / package
    if not base.is_dir():
        return None
    from lab.mysql8022.integrity import complete_runs
    runs = complete_runs(base)
    return runs[-1] if runs else None


def load_cases(run_dir):
    out = {}
    for line in (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            rec = json.loads(line)
            out[rec["case_id"]] = rec
    return out


def summarize_observation(rec):
    parts = []
    for step in rec.get("steps", []):
        if step.get("phase") not in MAIN_PHASES:
            continue
        if step.get("skipped"):
            parts.append(f"{step.get('step_id', '?')[-3:]}:skipped")
            continue
        if step.get("errno"):
            parts.append(f"{step.get('step_id', '?')[-3:]}:errno={step['errno']}")
        elif step.get("rows") is not None:
            parts.append(f"{step.get('step_id', '?')[-3:]}:rows={json.dumps(step['rows'], ensure_ascii=False)[:60]}")
        else:
            parts.append(f"{step.get('step_id', '?')[-3:]}:ok")
    return " | ".join(parts)


def criterion_source(rec, plan_case):
    asserted = []
    for step in rec.get("steps", []):
        if step.get("phase") not in MAIN_PHASES:
            continue
        if step.get("expected") is not None:
            exp = step["expected"]
            kind = ("error_class:" + exp["error_class"] if isinstance(exp, dict) and "error_class" in exp
                    else "errno" if isinstance(exp, dict) and "errno" in exp
                    else "rows" if isinstance(exp, dict) and "rows" in exp
                    else "rows_count" if isinstance(exp, dict) and "rows_count" in exp
                    else "diagnostic_codes" if isinstance(exp, dict) and "diagnostic_codes" in exp
                    else "warning_subset" if isinstance(exp, dict) and "warning_subset" in exp
                    else "no_error")
            label = (step.get("step_id") or "").rsplit(".", 1)[-1] or "?"
            asserted.append(f"{label}={kind}")
    if not asserted:
        return "无独立判据（主步骤 expected 均为空）"
    return "; ".join(asserted)


def main():
    rows = list(csv.DictReader(AUDIT.open(encoding="utf-8"), delimiter="\t"))
    plans = {}
    out_rows = []
    missing = []
    for row in rows:
        package = row["package"]
        case_id = row["case_id"]
        run_dir = latest_run(package)
        if run_dir is None:
            missing.append((package, case_id, "该包没有封存运行"))
            continue
        cases = load_cases(run_dir)
        rec = cases.get(case_id)
        if rec is None:
            missing.append((package, case_id, "最新运行中没有该用例"))
            continue
        if package not in plans:
            plan_path = PLANS / f"{package}.json"
            plans[package] = {c["case_id"]: c for c in json.loads(plan_path.read_text(encoding="utf-8"))["cases"]} \
                if plan_path.is_file() else {}
        plan_case = plans[package].get(case_id, {})
        main_steps = [s for s in rec.get("steps", []) if s.get("phase") in MAIN_PHASES]
        with_expected = [s for s in main_steps if s.get("expected") is not None]
        problem = ("所有主步骤均无独立预期（旧实现仍记为 as_expected）"
                   if int(row["main_steps_with_expected"] or 0) == 0
                   else "部分步骤有预期，需确认是否命中被测主体")
        out_rows.append({
            "package": package,
            "case_id": case_id,
            "old_run_id": row["run_id"],
            "old_status": row["status"],
            "old_outcome": row["outcome"],
            "old_main_steps": row["main_steps"],
            "old_main_steps_with_expected": row["main_steps_with_expected"],
            "problem": problem,
            "criterion_source": criterion_source(rec, plan_case),
            "new_run_id": run_dir.name,
            "new_expect": rec.get("expect"),
            "new_terminal_state": rec.get("terminal_state"),
            "new_outcome": rec.get("outcome"),
            "new_reason": (rec.get("reason") or "")[:160],
            "new_main_steps": len(main_steps),
            "new_main_steps_with_expected": len(with_expected),
            "actual_observation": summarize_observation(rec)[:400],
        })
    OUT.mkdir(parents=True, exist_ok=True)
    fields = list(out_rows[0].keys())
    with (OUT / "either.tsv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, delimiter="\t")
        writer.writeheader()
        writer.writerows(out_rows)
    transitions = Counter((r["old_status"], r["new_terminal_state"]) for r in out_rows)
    summary = {
        "audit_rows": len(rows),
        "reviewed": len(out_rows),
        "missing": [{"package": p, "case_id": c, "reason": r} for p, c, r in missing],
        "transitions": {f"{a}->{b}": n for (a, b), n in sorted(transitions.items())},
        "new_states": dict(Counter(r["new_terminal_state"] for r in out_rows)),
        "note": "新状态来自最新封存运行（真实重跑），不是对旧证据的重新分类",
    }
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")
    readme = [
        "# either 用例复核（169 条）",
        "",
        "审计基线：`reviews/audit-8022-20261213/either.tsv`（未修改）。",
        "逐条结果见 `either.tsv`，字段：旧状态 / 问题 / 判据来源 / 实际观测 / 新状态 / 新证据编号。",
        "",
        f"- 审计条目：{len(rows)}",
        f"- 已复核：{len(out_rows)}",
        f"- 缺失：{len(missing)}",
        "",
        "## 状态变化",
        "",
    ]
    for (old, new), n in sorted(transitions.items()):
        readme.append(f"- `{old}` → `{new}`：{n} 条")
    readme += ["", "## 说明", "",
               "- 旧实现把 `expect=either` 直接判为 as_expected；现执行器要求存在独立判据且命中被测主体，",
               "  否则记为 observed。",
               "- 新状态取自各包**最新封存运行**，不是对旧证据的派生重新分类。",
               "- 判据来源列给出该用例当前存在的独立断言（步骤序号 + 断言类型）；无断言的记为「无独立判据」。"]
    (OUT / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
