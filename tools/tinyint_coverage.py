"""TINYINT 深度样板覆盖清单（由计划与最新封存运行生成）。

    python3 -m tools.tinyint_coverage > reviews/tinyint-coverage-8022.md
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "plans" / "8022" / "T-type-tinyint.json"
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22" / "T-type-tinyint"

DIM_TITLE = {
    "deep-gen": "生成列",
    "deep-trigger": "触发器",
    "deep-auto-increment": "AUTO_INCREMENT",
    "deep-index": "索引与约束",
    "deep-value": "取值与转换",
    "deep-context": "其他上下文",
}


def latest_run():
    from lab.mysql8022.integrity import complete_runs
    runs = complete_runs(EVIDENCE)
    return runs[-1] if runs else None


def main():
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    run = latest_run()
    results = {}
    if run:
        for line in (run / "cases.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                results[rec["case_id"]] = rec
    deep = [c for c in plan["cases"] if c["case_id"].split(".")[-1] >= "1000"]
    out = ["# TINYINT 深度样板覆盖清单", "",
           f"- 计划：`{PLAN.relative_to(ROOT)}`（{len(plan['cases'])} 例，其中深度用例 {len(deep)} 例）",
           f"- 最新封存运行：`{run.name if run else '—'}`", ""]
    by_dim = {}
    for case in deep:
        dim = next((fid.split(".")[-1] for fid in case.get("factors", {})
                    if fid.startswith("fac.T-type-tinyint.deep-")), "未分类")
        by_dim.setdefault(dim, []).append(case)
    for dim in sorted(by_dim, key=lambda d: list(DIM_TITLE).index(d) if d in DIM_TITLE else 99):
        out += [f"## {DIM_TITLE.get(dim, dim)}（{dim}）", "",
                "| 用例 | 场景 | 声明预期 | 实测终态 | 被断言步骤 | 步骤数 | 说明 |",
                "|---|---|---|---|---|---:|---|"]
        for case in by_dim[dim]:
            rec = results.get(case["case_id"], {})
            out.append(f"| `{case['case_id'].split('.')[-1]}` | {case['case_id'].split('.')[-2]} | "
                       f"{case.get('expect')} | {rec.get('terminal_state', '—')} | "
                       f"{','.join('s%02d' % i for i in case.get('asserted_steps', [])) or '—'} | "
                       f"{len(case['steps'])} | {case.get('notes', '')} |")
        out.append("")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
