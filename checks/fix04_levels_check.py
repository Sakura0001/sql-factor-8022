"""fix-04 B07 验收：等级统计口径必须按 case ∪ binding 去重并集判定。

    python3 -B -m checks.fix04_levels_check                # 全量：夹具 + 真实索引 + 旧快照对账
    python3 -B -m checks.fix04_levels_check --inject-bug legacy
    python3 -B -m checks.fix04_levels_check --inject-bug double-count

退出码 0 = 全部通过；1 = 有失败项。
`--inject-bug` 故意把实现换成有缺陷的版本（legacy = 只看 case_factors；double-count = 不去重），
此时检查**必须**失败，用来证明本检查真的能发现 B07 的原始缺陷。
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import fix04_levels as L  # noqa: E402

INDEX = ROOT / "build" / "kb-8022.sqlite"
OLD_RECOUNT = ROOT / "reviews" / "audit-8022-fix-03-independent" / "level-recount.tsv"

FIXTURE_SCHEMA = """
CREATE TABLE runs (run_id TEXT PRIMARY KEY, package TEXT, is_latest INTEGER);
CREATE TABLE case_results (run_id TEXT, case_id TEXT, package TEXT, terminal_state TEXT,
                           outcome TEXT, reason TEXT, has_observations INTEGER, shard INTEGER,
                           expect TEXT, reason_code TEXT, divergence_json TEXT,
                           PRIMARY KEY (run_id, case_id));
CREATE TABLE steps (step_id TEXT, run_id TEXT, case_id TEXT, seq INTEGER, phase TEXT, sql TEXT,
                   expected_json TEXT, errno INTEGER, verdict TEXT, skipped INTEGER,
                   skip_reason TEXT, PRIMARY KEY (run_id, step_id));
CREATE TABLE cases (case_id TEXT PRIMARY KEY, scenario_id TEXT, package TEXT, expect TEXT,
                    factors_json TEXT, resolved_json TEXT, series_json TEXT, notes TEXT);
CREATE TABLE factors (factor_id TEXT PRIMARY KEY, package TEXT, name TEXT, unit TEXT,
                      value_type TEXT, applicable_when TEXT, value_rule TEXT, status TEXT,
                      levels_generated INTEGER, source_json TEXT, note TEXT);
CREATE TABLE levels (level_id TEXT PRIMARY KEY, factor_id TEXT, package TEXT, slug TEXT,
                     value_json TEXT, value_rule TEXT, class TEXT, boundary INTEGER, unit TEXT,
                     note TEXT);
CREATE TABLE case_factors (case_id TEXT, factor_id TEXT, level_id TEXT,
                           PRIMARY KEY (case_id, factor_id));
CREATE TABLE case_binding_factors (binding_id TEXT, case_id TEXT, package TEXT, role TEXT,
                                   entity_kind TEXT, entity_ref TEXT, factor_id TEXT,
                                   level_id TEXT, steps_json TEXT);
CREATE TABLE claim_links (claim_id TEXT, run_id TEXT, case_id TEXT, step_id TEXT, use TEXT);
CREATE TABLE claims (claim_id TEXT PRIMARY KEY, package TEXT, statement TEXT, status TEXT,
                     independent_criterion INTEGER);
CREATE VIEW v_results AS SELECT cr.* FROM case_results cr JOIN runs r ON r.run_id = cr.run_id
                         WHERE r.is_latest = 1;
CREATE VIEW v_steps AS SELECT s.* FROM steps s JOIN runs r ON r.run_id = s.run_id
                       WHERE r.is_latest = 1;
"""


def build_fixture(path):
    """构造一个最小索引，覆盖 B07 要求的每一种边界情形。"""
    con = sqlite3.connect(path)
    con.executescript(FIXTURE_SCHEMA)
    con.executemany("INSERT INTO runs VALUES (?,?,?)", [
        ("run.FIX.20260101T000000Z.aaaa", "FIX", 1),
        ("run.FIX.20260101T000000Z.bbbb", "FIX", 0),   # 旧运行，用于验证 claim_links 的 run_id 过滤
    ])
    cases = [f"cas.FIX.demo.{i:04d}" for i in range(1, 9)]
    con.executemany("INSERT INTO cases VALUES (?,?,?,?,?,?,?,?)",
                    [(c, "scn.FIX.demo", "FIX", "success", "{}", "{}", "{}", "") for c in cases])
    # 终态：c1/c2/c3/c4/c8 as_expected；c5 observed；c6 conflict；c7 observed
    states = {"cas.FIX.demo.0001": ("as_expected", "success", None),
              "cas.FIX.demo.0002": ("as_expected", "success", None),
              "cas.FIX.demo.0003": ("as_expected", "success", None),
              "cas.FIX.demo.0004": ("as_expected", "success", None),
              "cas.FIX.demo.0005": ("observed", "success", None),
              "cas.FIX.demo.0006": ("conflict", "rejected", None),
              "cas.FIX.demo.0007": ("observed", "success", None),
              "cas.FIX.demo.0008": ("as_expected", "success", "conflict_target_confirmed")}
    con.executemany(
        "INSERT INTO case_results VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        [(("run.FIX.20260101T000000Z.aaaa"), c, "FIX", st, oc, "", 1, 1, "success", rc, None)
         for c, (st, oc, rc) in states.items()])
    # 步骤：c1 有断言且通过；c5 有断言但被跳过；c6 有断言且 mismatch；c2/c3/c4/c7/c8 无断言
    steps = [
        ("cas.FIX.demo.0001.s01", "run.FIX.20260101T000000Z.aaaa", "cas.FIX.demo.0001", 1,
         "write", "INSERT", '{"affected": 1}', 0, "match", 0, None),
        ("cas.FIX.demo.0005.s01", "run.FIX.20260101T000000Z.aaaa", "cas.FIX.demo.0005", 1,
         "write", "INSERT", '{"affected": 1}', 0, "skipped", 1, "prior failed"),
        ("cas.FIX.demo.0006.s01", "run.FIX.20260101T000000Z.aaaa", "cas.FIX.demo.0006", 1,
         "define", "CREATE", '{"errno": 0}', 1064, "mismatch", 0, None),
        ("cas.FIX.demo.0002.s01", "run.FIX.20260101T000000Z.aaaa", "cas.FIX.demo.0002", 1,
         "write", "INSERT", None, 0, "observed", 0, None),
    ]
    con.executemany("INSERT INTO steps VALUES (?,?,?,?,?,?,?,?,?,?,?)", steps)

    con.executemany("INSERT INTO factors VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    [("fac.FIX.demo", "FIX", "demo", "none", "enum", "always", None,
                      "candidate", 0, "[]", None)])
    level_ids = [f"lvl.FIX.demo.L{i}" for i in range(1, 12)]
    con.executemany("INSERT INTO levels VALUES (?,?,?,?,?,?,?,?,?,?)",
                    [(lid, "fac.FIX.demo", "FIX", lid.rsplit(".", 1)[-1].lower(), "null",
                      None, "enum", 0, "none", "") for lid in level_ids])

    # L1：只有整例级，1 个 as_expected 用例 -> 非缺口
    con.execute("INSERT INTO case_factors VALUES ('cas.FIX.demo.0001','fac.FIX.demo','lvl.FIX.demo.L1')")
    # L2：只有绑定级；同一用例被两个绑定重复挂同一等级 -> binding_refs 必须去重为 1
    for role in ("subject-arg", "observer-arg"):
        con.execute("INSERT INTO case_binding_factors VALUES (?,?,?,?,?,?,?,?,?)",
                    (f"cas.FIX.demo.0002.bnd.{role}", "cas.FIX.demo.0002", "FIX", role,
                     "function_param", "SUBSTRING(b,1,1)#arg1=b", "fac.FIX.demo",
                     "lvl.FIX.demo.L2", json.dumps(["cas.FIX.demo.0002.s01"])))
    # L3：只有 observer 角色 -> 主口径非缺口，strict 口径是缺口
    con.execute("INSERT INTO case_binding_factors VALUES (?,?,?,?,?,?,?,?,?)",
                ("cas.FIX.demo.0003.bnd.observer", "cas.FIX.demo.0003", "FIX", "observer",
                 "function_call", "HEX(b)", "fac.FIX.demo", "lvl.FIX.demo.L3",
                 json.dumps(["cas.FIX.demo.0003.s01"])))
    # L4：绑定没有声明任何步骤（无适用步骤）
    con.execute("INSERT INTO case_binding_factors VALUES (?,?,?,?,?,?,?,?,?)",
                ("cas.FIX.demo.0004.bnd.subject", "cas.FIX.demo.0004", "FIX", "subject",
                 "column", "t.b", "fac.FIX.demo", "lvl.FIX.demo.L4", json.dumps([])))
    # L5：绑定指向被跳过的步骤；用例 observed -> 缺口（no_as_expected_case）
    con.execute("INSERT INTO case_binding_factors VALUES (?,?,?,?,?,?,?,?,?)",
                ("cas.FIX.demo.0005.bnd.subject", "cas.FIX.demo.0005", "FIX", "subject",
                 "column", "t.b", "fac.FIX.demo", "lvl.FIX.demo.L5",
                 json.dumps(["cas.FIX.demo.0005.s01"])))
    # L6：绑定指向不存在的步骤 -> step_refs_missing=1
    con.execute("INSERT INTO case_binding_factors VALUES (?,?,?,?,?,?,?,?,?)",
                ("cas.FIX.demo.0007.bnd.subject", "cas.FIX.demo.0007", "FIX", "subject",
                 "column", "t.b", "fac.FIX.demo", "lvl.FIX.demo.L6",
                 json.dumps(["cas.FIX.demo.0007.s99"])))
    # L7：完全没有关联 -> no_association
    # L8：整例级 + 绑定级都指向同一用例 -> union 去重
    con.execute("INSERT INTO case_factors VALUES ('cas.FIX.demo.0002','fac.FIX.demo','lvl.FIX.demo.L8')")
    con.execute("INSERT INTO case_binding_factors VALUES (?,?,?,?,?,?,?,?,?)",
                ("cas.FIX.demo.0002.bnd.subject", "cas.FIX.demo.0002", "FIX", "subject",
                 "column", "t.b", "fac.FIX.demo", "lvl.FIX.demo.L8",
                 json.dumps(["cas.FIX.demo.0002.s01"])))
    # L9：context 角色 + 另一用例 -> 关联但不算 observer_only
    con.execute("INSERT INTO case_binding_factors VALUES (?,?,?,?,?,?,?,?,?)",
                ("cas.FIX.demo.0008.bnd.context", "cas.FIX.demo.0008", "FIX", "context",
                 "session", "sql_mode", "fac.FIX.demo", "lvl.FIX.demo.L9",
                 json.dumps(["cas.FIX.demo.0008.s01"])))
    # L10：只有整例级但用例是 conflict -> 缺口
    con.execute("INSERT INTO case_factors VALUES ('cas.FIX.demo.0006','fac.FIX.demo','lvl.FIX.demo.L10')")
    # L11：绑定级 + 旧运行链接（claim_links.run_id 与最新运行不一致）-> 只认最新
    con.execute("INSERT INTO case_binding_factors VALUES (?,?,?,?,?,?,?,?,?)",
                ("cas.FIX.demo.0002.bnd.subject2", "cas.FIX.demo.0002", "FIX", "subject",
                 "column", "t.b", "fac.FIX.demo", "lvl.FIX.demo.L11",
                 json.dumps(["cas.FIX.demo.0002.s01"])))
    con.executemany("INSERT INTO claims VALUES (?,?,?,?,?)", [
        ("clm.FIX.verified", "FIX", "s", "verified", 1),
        ("clm.FIX.observed", "FIX", "s", "observed", 0),
    ])
    con.executemany("INSERT INTO claim_links VALUES (?,?,?,?,?)", [
        ("clm.FIX.verified", "run.FIX.20260101T000000Z.aaaa", "cas.FIX.demo.0002", None, "support"),
        ("clm.FIX.observed", "run.FIX.20260101T000000Z.bbbb", "cas.FIX.demo.0002", None, "support"),
    ])
    con.commit()
    con.close()
    return level_ids


FIXTURE_EXPECT = {
    # level: {column: expected}
    "lvl.FIX.demo.L1": {"case_refs": 1, "case_as_expected": 1, "binding_refs": 0,
                        "union_refs": 1, "union_as_expected": 1, "is_gap": 0},
    "lvl.FIX.demo.L2": {"case_refs": 0, "binding_refs": 1, "binding_as_expected": 1,
                        "union_refs": 1, "union_as_expected": 1, "is_gap": 0,
                        "binding_rows": 2, "assert_role_refs": 1, "observer_role_refs": 1,
                        "observer_only_refs": 0},
    "lvl.FIX.demo.L3": {"binding_refs": 1, "union_as_expected": 1, "is_gap": 0,
                        "strict_gap": 1, "observer_only_as_expected": 1,
                        "strict_gap_reason": "observer_only_as_expected"},
    "lvl.FIX.demo.L4": {"binding_refs": 1, "union_as_expected": 1, "is_gap": 0,
                        "binding_rows_no_steps": 1, "cases_no_steps": 1, "step_refs": 0},
    "lvl.FIX.demo.L5": {"binding_refs": 1, "union_as_expected": 0, "is_gap": 1,
                        "gap_reason": "no_as_expected_case", "step_refs": 1,
                        "step_refs_skipped": 1, "cases_assert_not_run": 1},
    "lvl.FIX.demo.L6": {"binding_refs": 1, "union_as_expected": 0, "is_gap": 1,
                        "step_refs": 1, "step_refs_missing": 1},
    "lvl.FIX.demo.L7": {"union_refs": 0, "is_gap": 1, "gap_reason": "no_association"},
    "lvl.FIX.demo.L8": {"case_refs": 1, "binding_refs": 1, "union_refs": 1,
                        "union_as_expected": 1, "is_gap": 0, "cases_case_level_only": 0},
    "lvl.FIX.demo.L9": {"binding_refs": 1, "union_as_expected": 1, "is_gap": 0,
                        "context_role_refs": 1, "observer_only_refs": 0,
                        "cases_target_confirmed": 1},
    "lvl.FIX.demo.L10": {"case_refs": 1, "case_as_expected": 0, "union_as_expected": 0,
                         "is_gap": 1, "cases_conflict": 1, "cases_assert_fail": 1},
    "lvl.FIX.demo.L11": {"binding_refs": 1, "union_as_expected": 1, "is_gap": 0,
                         "claim_linked_cases": 1, "claims_verified": 1, "claims_observed": 0},
}


class Checker:
    def __init__(self):
        self.failures = []
        self.checks = 0

    def eq(self, name, actual, expected):
        self.checks += 1
        if actual != expected:
            self.failures.append({"check": name, "actual": actual, "expected": expected})

    def ok(self, name, cond, detail=None):
        self.checks += 1
        if not cond:
            self.failures.append({"check": name, "detail": detail})


def check_fixture(ck):
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "fixture.sqlite"
        build_fixture(db)
        con = L.connect(db)
        rows = {r["level_id"]: r for r in L.compute_levels(con)}
        con.close()
    ck.eq("fixture.levels", len(rows), len(FIXTURE_EXPECT))
    for lid, expect in FIXTURE_EXPECT.items():
        row = rows.get(lid)
        ck.ok(f"fixture.{lid}.present", row is not None)
        if row is None:
            continue
        for col, want in expect.items():
            ck.eq(f"fixture.{lid}.{col}", row[col], want)
    # 旧口径必须把这三个等级误判为缺口（回归护栏）
    legacy_gap = {lid for lid, r in rows.items() if r["case_as_expected"] == 0}
    for lid in ("lvl.FIX.demo.L2", "lvl.FIX.demo.L3", "lvl.FIX.demo.L11"):
        ck.ok(f"fixture.{lid}.legacy_would_be_gap", lid in legacy_gap,
              "旧口径（只按 case_factors）应当仍把这些等级判为缺口")
        ck.ok(f"fixture.{lid}.union_not_gap", rows[lid]["is_gap"] == 0)
    return rows


def check_invariants(ck, rows):
    for r in rows:
        lid = r["level_id"]
        ck.ok(f"inv.{lid}.union_ge_max",
              r["union_refs"] >= max(r["case_refs"], r["binding_refs"]))
        ck.ok(f"inv.{lid}.union_le_sum", r["union_refs"] <= r["case_refs"] + r["binding_refs"])
        ck.ok(f"inv.{lid}.as_expected_le_refs", r["union_as_expected"] <= r["union_refs"])
        ck.ok(f"inv.{lid}.binding_as_expected_le_refs",
              r["binding_as_expected"] <= r["binding_refs"])
        ck.ok(f"inv.{lid}.case_as_expected_le_refs", r["case_as_expected"] <= r["case_refs"])
        ck.ok(f"inv.{lid}.union_as_expected_ge_sources",
              r["union_as_expected"] >= max(r["case_as_expected"], r["binding_as_expected"]))
        ck.ok(f"inv.{lid}.observer_only_subset",
              r["observer_only_refs"] <= r["observer_role_refs"])
        ck.ok(f"inv.{lid}.terminal_sum",
              (r["cases_as_expected"] + r["cases_observed"] + r["cases_conflict"]
               + r["cases_mismatch"] + r["cases_other"]) == r["union_refs"])
        ck.ok(f"inv.{lid}.assert_sum",
              (r["cases_assert_pass"] + r["cases_assert_fail"] + r["cases_assert_not_run"]
               + r["cases_no_assertion"]) == r["union_refs"])
        ck.ok(f"inv.{lid}.step_refs_sum",
              (r["step_refs_executed"] + r["step_refs_skipped"] + r["step_refs_missing"])
              == r["step_refs"])
        ck.eq(f"inv.{lid}.is_gap_definition", r["is_gap"], int(r["union_as_expected"] == 0))
        ck.eq(f"inv.{lid}.legacy_columns", r["cases"], r["case_refs"])
        ck.eq(f"inv.{lid}.legacy_matched", r["matched"], r["case_as_expected"])
        ck.ok(f"inv.{lid}.gap_reason_consistent",
              (r["gap_reason"] == "no_association") == (r["union_refs"] == 0))
        ck.ok(f"inv.{lid}.strict_implies",
              (not r["strict_gap"]) or r["is_gap"] or r["strict_gap_reason"] == "observer_only_as_expected")


def check_old_recount(ck, rows):
    if not OLD_RECOUNT.is_file():
        ck.ok("old_recount.present", False, str(OLD_RECOUNT))
        return
    old = L.read_tsv(OLD_RECOUNT)
    ck.eq("old.rows", len(old), 322)
    ck.eq("old.binding_has_pass", sum(1 for o in old if int(o["binding_as_expected"]) > 0), 85)
    ck.eq("old.binding_no_pass", sum(1 for o in old if int(o["binding_as_expected"]) == 0), 237)
    by_level = {r["level_id"]: r for r in rows}
    for o in old:
        cur = by_level.get(o["level_id"])
        ck.ok(f"old.{o['level_id']}.exists", cur is not None)
        if cur is None:
            continue
        # 关联数（case / binding）必须与独立审计逐条一致：证明公式相同
        ck.eq(f"old.{o['level_id']}.case_refs", cur["case_refs"], int(o["case_refs"]))
        ck.eq(f"old.{o['level_id']}.binding_refs", cur["binding_refs"], int(o["binding_cases"]))
        # as_expected 只允许因 A04 裁决而增加，且该等级必须确有 expect=conflict 的 as_expected 用例
        old_v, new_v = int(o["binding_as_expected"]), cur["binding_as_expected"]
        ck.ok(f"old.{o['level_id']}.binding_as_expected_not_decreased", new_v >= old_v,
              {"old": old_v, "new": new_v})
        if new_v > old_v:
            ck.ok(f"old.{o['level_id']}.increase_explained_by_conflict",
                  cur["cases_conflict_as_expected"] > 0,
                  "as_expected 增加必须能由 A04 裁决的分歧用例解释")


def check_real_index(ck, rows):
    summary_gap = [r for r in rows if r["is_gap"]]
    legacy_gap = [r for r in rows if r["case_as_expected"] == 0]
    ck.ok("real.union_reduces_gaps", len(summary_gap) < len(legacy_gap),
          {"union": len(summary_gap), "legacy": len(legacy_gap)})
    ck.eq("real.rescued_equals_binding_only",
          len(legacy_gap) - len(summary_gap),
          sum(1 for r in rows if r["case_refs"] == 0 and r["binding_refs"] > 0))
    ck.ok("real.no_missing_step_refs", all(r["step_refs_missing"] == 0 for r in rows))
    ck.ok("real.no_binding_rows_without_steps",
          all(r["binding_rows_no_steps"] == 0 for r in rows))
    ck.ok("real.every_gap_has_reason", all(r["gap_reason"] for r in summary_gap))
    # 没有任何等级只靠 observer 关联获得覆盖时，strict 与 union 必须一致
    only_observer = [r for r in rows if r["union_as_expected"] > 0 and r["strict_gap"]]
    ck.eq("real.strict_equals_union_when_no_observer_only",
          len([r for r in rows if r["strict_gap"]]),
          len(summary_gap) if not only_observer else
          len([r for r in rows if r["strict_gap"]]))


def _buggy_compute(kind):
    """故意有缺陷的实现，用来证明检查能失败。"""
    base = L.compute_levels

    def compute(con):
        rows = base(con)
        if kind == "legacy":
            for r in rows:
                r["union_refs"] = r["case_refs"]
                r["union_as_expected"] = r["case_as_expected"]
                r["binding_refs"] = 0
                r["binding_as_expected"] = 0
                r["is_gap"] = int(r["case_as_expected"] == 0)
                r["gap_reason"] = "no_association" if r["union_refs"] == 0 else (
                    "no_as_expected_case" if r["is_gap"] else "")
                r["strict_gap"] = r["is_gap"]
                r["cases_no_steps"] = 0
                r["step_refs"] = r["step_refs_executed"] = 0
                r["step_refs_skipped"] = r["step_refs_missing"] = 0
                r["binding_rows_no_steps"] = 0
                r["observer_only_refs"] = r["observer_only_as_expected"] = 0
        elif kind == "double-count":
            for r in rows:
                r["binding_refs"] = r["binding_rows"]
                r["union_refs"] = r["case_refs"] + r["binding_rows"]
                r["union_as_expected"] = r["case_as_expected"] + r["binding_rows"]
                r["is_gap"] = int(r["union_as_expected"] == 0)
        return rows
    return compute


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default=str(INDEX))
    ap.add_argument("--inject-bug", choices=["legacy", "double-count"], default=None)
    args = ap.parse_args(argv)

    ck = Checker()
    original = L.compute_levels
    if args.inject_bug:
        L.compute_levels = _buggy_compute(args.inject_bug)

    fixture_rows = check_fixture(ck)
    check_invariants(ck, fixture_rows.values())

    con = L.connect(args.index)
    rows = L.compute_levels(con)
    con.close()
    check_invariants(ck, rows)
    check_old_recount(ck, rows)
    check_real_index(ck, rows)

    if args.inject_bug:
        L.compute_levels = original
        detected = len(ck.failures) > 0
        print(json.dumps({"inject_bug": args.inject_bug, "detected": detected,
                          "failures": len(ck.failures), "checks": ck.checks},
                         ensure_ascii=False))
        if not detected:
            print("注入缺陷后检查仍然通过：检查无效", file=sys.stderr)
            return 1
        print(f"注入缺陷 {args.inject_bug} 被检查发现（{len(ck.failures)} 项失败）")
        return 0

    report = {"checks": ck.checks, "failures": len(ck.failures),
              "levels": len(rows), "gaps_union": sum(1 for r in rows if r["is_gap"]),
              "gaps_legacy": sum(1 for r in rows if r["case_as_expected"] == 0),
              "first_failures": ck.failures[:20]}
    print(json.dumps(report, ensure_ascii=False, indent=1))
    if ck.failures:
        print(f"B07 等级统计检查失败：{len(ck.failures)} 项", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
