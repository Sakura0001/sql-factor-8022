"""fix-04 B07：等级关联统计的正确口径（case 级 + binding 级去重并集）。

    python3 -B -m tools.fix04_levels [--index build/kb-8022.sqlite]
                                      [--out-dir reviews/fix-04/B]
                                      [--old-recount reviews/audit-8022-fix-03-independent/level-recount.tsv]
                                      [--plans]

背景（fix-03 独立验收第 23 项 / B07）：
`tools/fix03_gaps.py` 旧实现只按 `case_factors`（整例级）统计「该等级有没有 as_expected 用例」，
完全忽略 `case_binding_factors`（绑定级）。独立审计用 `level-recount.tsv` 证明：
旧快照 322 个「无 as_expected 用例」等级里，有 85 个其实存在 as_expected 的绑定，
真正缺口的并集口径是 237。

本模块的口径（全部按 **distinct case_id** 去重）：

关联来源
    case_refs            case_factors 中引用该等级的用例数
    binding_refs         case_binding_factors 中引用该等级的用例数（同一用例多绑定只算 1）
    union_refs           两者的去重并集

角色分类（决定「谁被关联」）
    assert_roles         subject / input / subject-arg        —— 被测实体或输入
    observer_roles       observer / observer-arg              —— 只作对照观察
    context_roles        context                              —— 表 / 会话 / 触发器等上下文
    observer_only_*      该用例与该等级的**全部**关联都只来自 observer 角色

对应步骤执行（只统计绑定显式声明的步骤；`["all"]` 不在 case_binding_factors 中，见 plan_only）
    binding_rows / binding_rows_no_steps / step_refs
    step_refs_executed / step_refs_skipped / step_refs_missing / cases_no_steps

目标判据成功（用例自身的独立判据，不等于「等级被覆盖」）
    cases_assert_pass / cases_assert_fail / cases_assert_not_run / cases_no_assertion
    cases_target_confirmed   reason_code ∈ {conflict_target_confirmed, reject_confirmed}

结论状态（只认 claim_links.run_id 与该用例最新运行一致的链接）
    claim_linked_cases   至少被一条结论引用的用例数
    claims_verified / claims_observed / claims_conflict / claims_other
                        结论**链接实例**（用例 × 结论）按结论状态计数，不是去重后的结论数

缺口判定
    is_gap         union_as_expected == 0                （主口径，与独立审计一致）
    strict_gap     union_as_expected - observer_only_as_expected == 0
                   （更严的次口径：只有观察者关联的通过不算覆盖，单独出表，不改主口径）
    gap_reason     no_association / no_as_expected_case

本模块**不**修改索引、不改计划、不写 SQLite；只读。
"""
from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INDEX = ROOT / "build" / "kb-8022.sqlite"
DEFAULT_OUT = ROOT / "reviews" / "fix-04" / "B"

ASSERT_ROLES = {"subject", "input", "subject-arg"}
OBSERVER_ROLES = {"observer", "observer-arg"}
CONTEXT_ROLES = {"context"}

COLUMNS = [
    "package", "factor_id", "level_id",
    # 旧口径（保留列名，语义不变：仅 case_factors）
    "cases", "matched",
    # 新口径：分列 case / binding / 并集
    "case_refs", "case_as_expected",
    "binding_refs", "binding_as_expected",
    "union_refs", "union_as_expected",
    # 角色
    "assert_role_refs", "assert_role_as_expected",
    "observer_role_refs", "observer_role_as_expected",
    "context_role_refs", "context_role_as_expected",
    "observer_only_refs", "observer_only_as_expected",
    # 步骤执行
    "binding_rows", "binding_rows_no_steps",
    "step_refs", "step_refs_executed", "step_refs_skipped", "step_refs_missing",
    "cases_no_steps", "cases_case_level_only",
    # 终态
    "cases_as_expected", "cases_observed", "cases_conflict", "cases_mismatch", "cases_other",
    # 目标判据
    "cases_assert_pass", "cases_assert_fail", "cases_assert_not_run", "cases_no_assertion",
    "cases_target_confirmed", "cases_conflict_expect", "cases_conflict_as_expected",
    # 结论
    "claim_linked_cases", "claims_verified", "claims_observed", "claims_conflict", "claims_other",
    # 缺口
    "is_gap", "gap_reason", "strict_gap", "strict_gap_reason",
]


def connect(index_path):
    con = sqlite3.connect(f"file:{index_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def _load(con):
    levels = [dict(r) for r in con.execute(
        "SELECT level_id, factor_id, package FROM levels ORDER BY package, level_id")]

    results = {}
    for r in con.execute(
            "SELECT case_id, run_id, terminal_state, expect, reason_code FROM v_results"):
        results[r["case_id"]] = dict(r)

    case_level = defaultdict(set)          # level_id -> {case_id}
    for r in con.execute("SELECT case_id, level_id FROM case_factors"):
        case_level[r["level_id"]].add(r["case_id"])

    bind_rows = defaultdict(list)          # level_id -> [(case_id, binding_id, role, steps)]
    for r in con.execute(
            "SELECT case_id, binding_id, role, level_id, steps_json FROM case_binding_factors"):
        try:
            steps = json.loads(r["steps_json"] or "[]")
        except json.JSONDecodeError:
            steps = []
        bind_rows[r["level_id"]].append(
            (r["case_id"], r["binding_id"], r["role"], [s for s in steps if isinstance(s, str)]))

    # 步骤：按 (run_id, step_id) 索引；同时一次性汇总每个用例的步骤级断言结果
    steps = {}
    tally = defaultdict(lambda: [0, 0, 0, 0])   # case_id -> [total, pass, fail, not_run]
    for r in con.execute(
            "SELECT run_id, case_id, step_id, skipped, verdict, expected_json FROM v_steps"):
        expected = r["expected_json"]
        has_expected = bool(expected) and expected not in ("null", "{}")
        skipped = int(r["skipped"] or 0) or r["verdict"] == "skipped"
        steps[(r["run_id"], r["step_id"])] = {
            "skipped": int(r["skipped"] or 0),
            "verdict": r["verdict"],
            "has_expected": has_expected,
        }
        if not has_expected:
            continue
        if results.get(r["case_id"], {}).get("run_id") != r["run_id"]:
            continue
        t = tally[r["case_id"]]
        t[0] += 1
        if skipped:
            t[3] += 1
        elif r["verdict"] == "match":
            t[1] += 1
        else:
            t[2] += 1

    # 用例级断言汇总：只看最新运行
    case_assert = {}
    for case_id in results:
        total, pass_, fail, not_run = tally.get(case_id, [0, 0, 0, 0])
        if total == 0:
            case_assert[case_id] = "none"
        elif fail:
            case_assert[case_id] = "fail"
        elif not_run:
            case_assert[case_id] = "not_run"
        else:
            case_assert[case_id] = "pass"

    # 结论链接：只认与最新运行一致的 run_id
    claim_status = {}
    for r in con.execute("SELECT claim_id, status FROM claims"):
        claim_status[r["claim_id"]] = r["status"]
    case_claims = defaultdict(set)
    for r in con.execute(
            "SELECT l.case_id, l.claim_id FROM claim_links l JOIN v_results v "
            "ON v.case_id = l.case_id AND v.run_id = l.run_id"):
        case_claims[r["case_id"]].add(r["claim_id"])

    return levels, results, case_level, bind_rows, steps, case_assert, claim_status, case_claims


def _role_class(role):
    if role in ASSERT_ROLES:
        return "assert"
    if role in OBSERVER_ROLES:
        return "observer"
    if role in CONTEXT_ROLES:
        return "context"
    return "other"


def compute_levels(con):
    (levels, results, case_level, bind_rows, steps,
     case_assert, claim_status, case_claims) = _load(con)

    out = []
    for lv in levels:
        lid = lv["level_id"]
        cset = set(case_level.get(lid, ()))
        b_rows = bind_rows.get(lid, [])
        bset = {row[0] for row in b_rows}
        union = cset | bset

        def n_as_expected(cases):
            return sum(1 for c in cases
                       if results.get(c, {}).get("terminal_state") == "as_expected")

        row = {k: 0 for k in COLUMNS}
        row.update(package=lv["package"], factor_id=lv["factor_id"], level_id=lid)
        row["cases"] = len(cset)
        row["matched"] = n_as_expected(cset)
        row["case_refs"] = len(cset)
        row["case_as_expected"] = row["matched"]
        row["binding_refs"] = len(bset)
        row["binding_as_expected"] = n_as_expected(bset)
        row["union_refs"] = len(union)
        row["union_as_expected"] = n_as_expected(union)

        # 角色
        role_cases = {"assert": set(), "observer": set(), "context": set(), "other": set()}
        for case_id, _bid, role, _steps in b_rows:
            role_cases[_role_class(role)].add(case_id)
        for cls, cases in role_cases.items():
            row[f"{cls}_role_refs"] = len(cases)
            row[f"{cls}_role_as_expected"] = n_as_expected(cases)
        observer_only = role_cases["observer"] - role_cases["assert"] - role_cases["context"]
        row["observer_only_refs"] = len(observer_only)
        row["observer_only_as_expected"] = n_as_expected(observer_only)

        # 步骤执行
        row["binding_rows"] = len(b_rows)
        step_refs = set()
        cases_with_steps = set()
        for case_id, _bid, _role, st in b_rows:
            if not st:
                row["binding_rows_no_steps"] += 1
                continue
            cases_with_steps.add(case_id)
            for sid in st:
                step_refs.add((case_id, sid))
        row["step_refs"] = len(step_refs)
        for case_id, sid in step_refs:
            st = steps.get((results.get(case_id, {}).get("run_id"), sid))
            if st is None:
                row["step_refs_missing"] += 1
            elif st["skipped"] or st["verdict"] == "skipped":
                row["step_refs_skipped"] += 1
            else:
                row["step_refs_executed"] += 1
        row["cases_no_steps"] = len(bset - cases_with_steps)
        row["cases_case_level_only"] = len(cset - bset)

        # 终态
        for case_id in union:
            state = results.get(case_id, {}).get("terminal_state")
            key = {"as_expected": "cases_as_expected", "observed": "cases_observed",
                   "conflict": "cases_conflict", "mismatch": "cases_mismatch"}.get(state,
                                                                                  "cases_other")
            row[key] += 1

        # 目标判据
        for case_id in union:
            verdict = case_assert.get(case_id, "none")
            if verdict == "pass":
                row["cases_assert_pass"] += 1
            elif verdict == "fail":
                row["cases_assert_fail"] += 1
            elif verdict == "not_run":
                row["cases_assert_not_run"] += 1
            else:
                row["cases_no_assertion"] += 1
            res = results.get(case_id, {})
            if res.get("reason_code") in ("conflict_target_confirmed", "reject_confirmed"):
                row["cases_target_confirmed"] += 1
            if res.get("expect") == "conflict":
                row["cases_conflict_expect"] += 1
                if res.get("terminal_state") == "as_expected":
                    row["cases_conflict_as_expected"] += 1

        # 结论
        linked = 0
        for case_id in union:
            cids = case_claims.get(case_id, ())
            if cids:
                linked += 1
            for cid in cids:
                status = claim_status.get(cid, "other")
                key = {"verified": "claims_verified", "observed": "claims_observed",
                       "conflict": "claims_conflict"}.get(status, "claims_other")
                row[key] += 1
        row["claim_linked_cases"] = linked

        # 缺口
        row["is_gap"] = int(row["union_as_expected"] == 0)
        if row["union_refs"] == 0:
            row["gap_reason"] = "no_association"
        elif row["is_gap"]:
            row["gap_reason"] = "no_as_expected_case"
        else:
            row["gap_reason"] = ""
        strict_cover = row["union_as_expected"] - row["observer_only_as_expected"]
        row["strict_gap"] = int(strict_cover <= 0)
        if not row["strict_gap"]:
            row["strict_gap_reason"] = ""
        elif row["union_refs"] == 0:
            row["strict_gap_reason"] = "no_association"
        elif row["union_as_expected"] == 0:
            row["strict_gap_reason"] = "no_as_expected_case"
        else:
            row["strict_gap_reason"] = "observer_only_as_expected"

        out.append(row)
    return out


def plan_level_ids(plans_dir):
    """从冻结计划里取所有被引用的 level_id（用于发现「计划里有、索引里没有」的等级）。"""
    ids = set()
    for path in sorted(Path(plans_dir).glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for case in doc.get("cases", []):
            for fid, lid in (case.get("factors") or {}).items():
                if isinstance(lid, str) and lid.startswith("lvl."):
                    ids.add(lid)
            for binding in case.get("bindings", []):
                for fid, lid in (binding.get("factors") or {}).items():
                    if isinstance(lid, str) and lid.startswith("lvl."):
                        ids.add(lid)
    return ids


def write_tsv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, delimiter="\t",
                                extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_tsv(path):
    with Path(path).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def verify_old_recount(rows, old_path, out_dir):
    """用独立审计的 level-recount.tsv 校验口径：旧快照 322 / 85 / 237，并逐等级比对。"""
    old = read_tsv(old_path)
    by_level = {r["level_id"]: r for r in rows}
    diffs, missing = [], []
    for o in old:
        cur = by_level.get(o["level_id"])
        if cur is None:
            missing.append(o["level_id"])
            continue
        for old_key, new_key in (("case_refs", "case_refs"),
                                 ("binding_cases", "binding_refs"),
                                 ("binding_as_expected", "binding_as_expected")):
            if int(o[old_key]) != int(cur[new_key]):
                note = "当前索引已前进，需按 D02 差分解释"
                if new_key == "binding_as_expected" and int(cur[new_key]) > int(o[old_key]):
                    note = ("A04 分歧用例裁决为 conflict_target_confirmed 后终态转 as_expected；"
                            f"该等级现有 {cur['cases_conflict_as_expected']} 个 expect=conflict "
                            "的 as_expected 用例")
                diffs.append({
                    "level_id": o["level_id"], "package": o["package"], "field": new_key,
                    "old_snapshot": o[old_key], "current_index": cur[new_key],
                    "conflict_as_expected_cases": cur["cases_conflict_as_expected"],
                    "note": note })
    summary = {
        "old_file": str(old_path),
        "old_rows": len(old),
        "old_binding_has_pass": sum(1 for o in old if int(o["binding_as_expected"]) > 0),
        "old_binding_no_pass": sum(1 for o in old if int(o["binding_as_expected"]) == 0),
        "levels_missing_in_current_index": missing,
        "field_diffs": len(diffs),
    }
    # 旧快照的并集口径：旧逻辑判为缺口的 322 个等级里，case 级没有 as_expected（旧逻辑 matched=0），
    # 因此并集缺口 = 绑定级也没有 as_expected 的等级。
    summary["old_union_gap_expected"] = summary["old_binding_no_pass"]
    if out_dir is not None:
        write_tsv(Path(out_dir) / "B07-old-recount-diff.tsv",
                  ["package", "level_id", "field", "old_snapshot", "current_index",
                   "conflict_as_expected_cases", "note"],
                  diffs)
    return summary, diffs


def main(argv=None):
    ap = argparse.ArgumentParser(description="fix-04 B07 等级关联统计")
    ap.add_argument("--index", default=str(DEFAULT_INDEX))
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT))
    ap.add_argument("--old-recount", default=None)
    ap.add_argument("--plans", action="store_true",
                    help="额外扫描 plans/8022，找出计划里有而索引里没有的等级")
    args = ap.parse_args(argv)

    con = connect(args.index)
    rows = compute_levels(con)
    out_dir = Path(args.out_dir)
    gaps = [r for r in rows if r["is_gap"]]
    strict = [r for r in rows if r["strict_gap"]]
    legacy = [r for r in rows if r["case_as_expected"] == 0]
    write_tsv(out_dir / "B07-levels-all.tsv", COLUMNS, rows)
    write_tsv(out_dir / "B07-level-gaps.tsv", COLUMNS, gaps)
    write_tsv(out_dir / "B07-level-gaps-strict.tsv", COLUMNS, strict)
    write_tsv(out_dir / "B07-level-gaps-legacy-case-only.tsv", COLUMNS, legacy)
    write_tsv(out_dir / "B07-observer-only-levels.tsv", COLUMNS,
              [r for r in rows if r["observer_only_as_expected"] > 0])

    summary = {
        "index": str(args.index),
        "levels_total": len(rows),
        "gap_levels_legacy_case_only": len(legacy),
        "gap_levels_union": len(gaps),
        "levels_rescued_by_binding": len(legacy) - len(gaps),
        "gap_levels_strict": len(strict),
        "gap_reason_counts": _count(gaps, "gap_reason"),
        "strict_gap_reason_counts": _count(strict, "strict_gap_reason"),
        "levels_only_in_bindings": sum(1 for r in rows if r["case_refs"] == 0 and r["binding_refs"] > 0),
        "levels_with_no_association": sum(1 for r in rows if r["union_refs"] == 0),
        "binding_rows_without_steps": sum(r["binding_rows_no_steps"] for r in rows),
        "step_refs_missing": sum(r["step_refs_missing"] for r in rows),
        "observer_only_as_expected_levels": sum(1 for r in rows if r["observer_only_as_expected"] > 0),
        "levels_covered_only_by_observer": sum(
            1 for r in rows if r["union_as_expected"] > 0 and r["strict_gap"]),
    }

    if args.plans:
        plan_ids = plan_level_ids(ROOT / "plans" / "8022")
        index_ids = {r["level_id"] for r in rows}
        indexed_used = {r["level_id"] for r in rows if r["union_refs"] > 0}
        only_plan = sorted(plan_ids - indexed_used)
        write_tsv(out_dir / "B07-plan-only-levels.tsv", ["level_id", "in_levels_table"], [
            {"level_id": lid, "in_levels_table": int(lid in index_ids)} for lid in only_plan])
        summary["plan_level_ids"] = len(plan_ids)
        summary["plan_levels_without_index_rows"] = len(only_plan)
        summary["levels_in_index_not_in_plans"] = len(index_ids - plan_ids)

    if args.old_recount:
        old_summary, _diffs = verify_old_recount(rows, args.old_recount, out_dir)
        summary["old_recount"] = old_summary

    (out_dir / "B07-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


def _count(rows, key):
    out = {}
    for r in rows:
        out[r[key]] = out.get(r[key], 0) + 1
    return out


if __name__ == "__main__":
    raise SystemExit(main())
