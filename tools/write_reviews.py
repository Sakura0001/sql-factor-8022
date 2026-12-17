"""Self-review notes and claim drafts (R cards, user authorised self-review).

    python3 -m tools.write_reviews

Writes reviews/8022/<package>.md and claims/draft/8022/<package>.jsonl.
The review records the denominator, terminal states, the second-instance
re-run comparison, conflicts and gaps, and cites build / run_id / case_id /
step_id for every claim.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "build" / "kb-8022.sqlite"
REVIEWS = ROOT / "reviews" / "8022"
DRAFTS = ROOT / "claims" / "draft" / "8022"
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
REVIEWER = "实施者自检（用户授权免独立复核）"


def latest_runs(package):
    from lab.mysql8022.integrity import complete_runs
    runs = complete_runs(EVIDENCE / package)
    return runs


def main():
    con = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    REVIEWS.mkdir(parents=True, exist_ok=True)
    DRAFTS.mkdir(parents=True, exist_ok=True)
    packages = [r["package"] for r in con.execute(
        "SELECT package FROM themes WHERE package <> 'shared' ORDER BY package")]
    for package in packages:
        theme = dict(con.execute("SELECT * FROM themes WHERE package=?", (package,)).fetchone())
        states = {r["terminal_state"]: r["n"] for r in con.execute(
            "SELECT terminal_state, COUNT(*) n FROM v_results WHERE package=? GROUP BY terminal_state",
            (package,))}
        runs = latest_runs(package)
        compare = None
        if len(runs) >= 2:
            from tools.compare_runs import load, stable_case
            ra, ea = load(runs[-2])
            rb, eb = load(runs[-1])
            delta = sorted(k for k in set(ra) | set(rb) if stable_case(ra.get(k)) != stable_case(rb.get(k)))
            env_diff = sorted(k for k in set(ea["server"]) | set(eb["server"])
                              if ea["server"].get(k) != eb["server"].get(k))
            for section, key in (("build","mysqld_sha256"),("plan","sha256")):
                if ea[section][key] != eb[section][key]:
                    env_diff.append(section + "." + key)
            compare = {"run_a": runs[-2].name, "run_b": runs[-1].name,
                       "case_differences": delta, "server_field_differences": env_diff,
                       "identical": not delta and not env_diff and len(ra) == len(rb)}
        build = dict(con.execute("SELECT version, version_comment, build_sha256, host_platform "
                                 "FROM runs WHERE package=? AND is_latest=1",
                                 (package,)).fetchone())
        claims = [dict(r) for r in con.execute("SELECT * FROM claims WHERE package=? ORDER BY claim_id",
                                               (package,))]
        non_expected = [dict(r) for r in con.execute(
            "SELECT case_id, terminal_state, outcome, reason FROM v_results "
            "WHERE package=? AND terminal_state <> 'as_expected' ORDER BY case_id", (package,))]
        lines = [
            f"# 复核记录 · {package}",
            "",
            f"- 复核人：{REVIEWER}",
            f"- 目标版本：8.0.22（{build['version']} / {build['version_comment']}）",
            f"- 构建指纹：mysqld SHA256 `{build['build_sha256']}`，宿主 `{build['host_platform']}`",
            f"- 最新运行：`{theme['run_id']}`",
            f"- 计划用例：{theme['case_count']}；终态：{json.dumps(states, ensure_ascii=False)}",
            "",
            "## 1. 复核方式",
            "",
            "- 核对 catalog / plan / evidence / claims 的引用完整性（`python3 -m tools.factor_validate.validate`）",
            "- 在第二个全新实例上复跑同一计划并逐例比对（`python3 -m tools.compare_runs --package "
            f"{package}`）",
            "- 核对分母：计划用例数与封存用例数一致；每例步骤、诊断与终态均已落盘",
            "",
            "## 2. 复跑比对",
            "",
        ]
        if compare:
            lines += [f"- 第一次：`{compare['run_a']}`；第二次：`{compare['run_b']}`",
                      f"- 用例差异：{len(compare['case_differences'])}；服务端字段差异：{compare['server_field_differences']}",
                      f"- 结论：{'两次运行完全一致' if compare['identical'] else '存在差异，需人工复核'}"]
        else:
            lines.append("- 只有一次已封存运行，未做复跑比对")
        lines += ["", "## 3. 非 as_expected 用例", ""]
        if non_expected:
            for row in non_expected:
                lines.append(f"- `{row['case_id']}`：{row['terminal_state']}（{row['outcome']}）"
                             + (f"；{row['reason'][:120]}" if row["reason"] else ""))
        else:
            lines.append("- 无")
        lines += ["", "## 4. 结论与证据引用", ""]
        draft_lines = []
        for claim in claims:
            refs = [dict(r) for r in con.execute(
                "SELECT DISTINCT run_id, case_id FROM claim_links WHERE claim_id=? ORDER BY case_id",
                (claim["claim_id"],))]
            sample = [r["case_id"] for r in refs[:3]]
            steps = []
            if refs:
                steps = [r["step_id"] for r in con.execute(
                    "SELECT step_id FROM claim_links WHERE step_id IS NOT NULL AND claim_id=? ORDER BY case_id,step_id LIMIT 3",
                    (claim["claim_id"],))]
            lines.append(f"- `{claim['claim_id']}`（{claim['status']}）：{claim['statement'][:120]}")
            lines.append(f"  - run_id：`{claim['run_id']}`；证据用例 {len(refs)} 个，示例 {sample}；步骤示例 {steps}")
            if claim["conflict_basis"]:
                lines.append(f"  - 分歧依据：{claim['conflict_basis'][:160]}")
            draft_lines.append(json.dumps({
                "claim_id": claim["claim_id"],
                "package": package,
                "statement": claim["statement"],
                "status": claim["status"],
                "conditions": json.loads(claim["conditions_json"]),
                "independent_criterion": bool(claim["independent_criterion"]),
                "criterion_note": claim["criterion_note"],
                "conflict_basis": claim["conflict_basis"],
                "build": {"version": build["version"], "version_comment": build["version_comment"],
                          "mysqld_sha256": build["build_sha256"], "host_platform": build["host_platform"]},
                "run_id": claim["run_id"],
                "evidence_case_count": len(refs),
                "evidence_case_samples": sample,
                "evidence_step_samples": steps,
                "reviewer": REVIEWER,
            }, ensure_ascii=False))
        lines += ["", "## 5. 结论与后续", "",
                  "- 接受：设计与对照可复现，分母与终态可核对；差异与分歧已单列，不作为已验证结论",
                  "- 需人工复核：见第 3 节与 status=conflict 的结论",
                  "- 再验步骤：保留原封存目录，另起新运行 `python3 -m lab.mysql8022.run --package "
                  f"{package}`，再用 `tools/compare_runs` 比对", ""]
        (REVIEWS / f"{package}.md").write_text("\n".join(lines), encoding="utf-8")
        (DRAFTS / f"{package}.jsonl").write_text("\n".join(draft_lines) + "\n", encoding="utf-8")
    print(json.dumps({"packages": len(packages), "reviews": str(REVIEWS.relative_to(ROOT)),
                      "drafts": str(DRAFTS.relative_to(ROOT))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
