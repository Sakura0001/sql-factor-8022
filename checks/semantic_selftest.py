"""Self-test for the semantic detectors, on SYNTHETIC fixtures only.

    python3 -m checks.semantic_selftest

For every detector it proves two things:

* 能捕获 - the positive fixture (checks/fixtures/synthetic/pos) makes the
  detector report the expected kinds;
* 不误报 - the negative fixture (checks/fixtures/synthetic/neg) has the same
  shape with correct data and produces no violation at all.

The fixtures never touch the real evidence, claims, plans or knowledge.  A
throw-away SQLite index is built for each fixture (same schema as
tools/factor_index.build) so that the lookup.py CLI contract is exercised as
well; the real index is not used or rebuilt.
"""
from __future__ import annotations

import json
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

from checks import semantic as S

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "checks" / "fixtures" / "synthetic"
POS = FIXTURES / "pos"
NEG = FIXTURES / "neg"
BROKEN_LOOKUP = FIXTURES / "broken_lookup.py"

EXPECTED = {
    "D1": {"verification_flag_false", "all_expected_null",
           "behavior_scope_without_substantive_criterion",
           "verified_claim_without_criterion_evidence",
           "verified_claim_behavior_without_substantive_criterion"},
    "D2": {"recorded_mismatch_but_pass", "recomputed_mismatch_but_pass"},
    "D3": {"reject_error_at_other_step", "reject_precondition_failed", "reject_wrong_errno"},
    "D4": {"constraint_claim_without_rejection"},
    "D5": {"trigger_readback_mismatch_not_recorded"},
    "D6": {"evidence_package_mismatch", "evidence_case_package_mismatch",
           "evidence_context_mismatch", "evidence_case_unrelated"},
    "D7": {"evidence_run_missing", "evidence_case_missing", "evidence_step_missing",
           "evidence_step_metadata_mismatch", "evidence_step_execution_mismatch",
           "evidence_use_bucket_mismatch"},
    "D8": {"run_version_mismatch", "run_build_mismatch", "claim_scope_version_mismatch",
           "claim_scope_build_mismatch", "foreign_snapshot_referenced"},
    "D9": {"claim_status_mismatch", "gap_missing_in_knowledge", "theme_case_count_mismatch",
           "index_case_count_mismatch", "readme_case_count_mismatch"},
    "D10": {"cited_run_superseded_with_different_state"},
    "D11": {"run_missing_in_index", "index_latest_run_mismatch"},
    "D12": {"synthetic_marker_in_knowledge"},
    "D13": {"gaps_offset_changes_page"},
    "D14": {"conflict_target_outcome_mismatch", "conflict_target_errno_mismatch",
            "conflict_target_phase_mismatch", "conflict_target_skipped",
            "conflict_other_step_error", "conflict_environment_error"},
    "D15": {"diagnostics_empty_evidence_invalid",
            "zero_diagnostics_claim_without_criterion",
            "zero_warnings_claim_without_criterion"},
    "D16": {"observed_claim_all_steps_skipped",
            "verified_claim_unexplained_contradiction",
            "verified_claim_cites_failed_step",
            "verified_claim_cites_skipped_step",
            "use_contract_without_support_evidence",
            "evidence_uses_count_mismatch"},
}

# 证据分桶（steps/1 + use/1）的定向断言：正例必须由**指定分桶 / 指定结论**触发，
# 反例（分桶引用正确、存在已执行步骤的 observed / conflict 结论）一条也不得报。
BUCKET_TARGETS = [
    ("D7", "evidence_step_missing", "clm.S-pos-evidence-use.recheck-missing-step",
     "recheck_evidence"),
    ("D7", "evidence_step_execution_mismatch",
     "clm.S-pos-evidence-use.skipped-in-observed-bucket", "observed_evidence"),
    ("D7", "evidence_step_metadata_mismatch",
     "clm.S-pos-evidence-use.metadata-mismatch", "evidence"),
    ("D16", "observed_claim_all_steps_skipped",
     "clm.S-pos-evidence-use.observed-all-skipped", "skipped_evidence"),
    ("D16", "verified_claim_unexplained_contradiction",
     "clm.S-pos-evidence-use.verified-contradiction", "contrary_evidence"),
    ("D16", "verified_claim_cites_skipped_step",
     "clm.S-pos-evidence-use.verified-cites-skipped", "skipped_evidence"),
    ("D16", "use_contract_without_support_evidence",
     "clm.S-pos-evidence-use.verified-without-support", None),
    ("D16", "evidence_uses_count_mismatch",
     "clm.S-pos-evidence-use.evidence-uses-mismatch", None),
]
NEG_USE_CLAIMS = ("clm.S-neg-evidence-use.observed-executed",
                  "clm.S-neg-evidence-use.conflict-executed",
                  "clm.S-neg-evidence-use.verified-buckets")


# --------------------------------------------------------------- synthetic index
def build_index(root: Path, out: Path, skip_runs=()):
    """Build a throw-away index for a fixture root (schema from the real builder)."""
    from tools.factor_index.build import SCHEMA

    if out.exists():
        out.unlink()
    con = sqlite3.connect(out)
    con.executescript(SCHEMA)
    cur = con.cursor()
    # steps 表结构由 tools.factor_index.build 的 SCHEMA 决定，可能随索引演进新增列；
    # 这里按实际列名插入，避免自检与索引 schema 脱节。
    step_columns = [row[1] for row in con.execute("PRAGMA table_info(steps)")]

    def jdump(value):
        return json.dumps(value, ensure_ascii=False)

    for path in sorted((root / "plans" / "8022").glob("*.json")):
        plan = json.loads(path.read_text(encoding="utf-8"))
        pkg = plan["package"]
        cur.execute("INSERT OR REPLACE INTO factors VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (f"fac.{pkg}.mode", pkg, f"{pkg} 因子", None, "enum", None, None,
                     "candidate", 0, "[]", ""))
        cur.execute("INSERT OR REPLACE INTO names VALUES (?,?,?,?,?)",
                    (f"{pkg} 因子", "factor", f"fac.{pkg}.mode", pkg, None))
        cur.execute("INSERT OR REPLACE INTO levels VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (f"lvl.{pkg}.default", f"fac.{pkg}.mode", pkg, "default", "\"default\"",
                     None, None, 0, None, ""))
        for case in plan["cases"]:
            cur.execute("INSERT OR REPLACE INTO cases VALUES (?,?,?,?,?,?,?,?)",
                        (case["case_id"], case["scenario_id"], pkg, case.get("expect"),
                         jdump(case.get("factors", {})), jdump(case.get("resolved", {})),
                         jdump(case.get("series")), case.get("notes", "")))
            for fid, lid in (case.get("factors") or {}).items():
                cur.execute("INSERT OR REPLACE INTO case_factors VALUES (?,?,?)",
                            (case["case_id"], fid, lid))
            for binding in case.get("bindings", []):
                cur.execute("INSERT OR REPLACE INTO case_bindings VALUES (?,?,?,?,?,?,?,?,?,?)",
                            (binding["binding_id"], case["case_id"], binding.get("alias"),
                             binding.get("entity_kind"), binding.get("entity_ref"),
                             binding.get("decl"), binding.get("role"),
                             1 if binding.get("primary") else 0, jdump(binding.get("steps", [])),
                             binding.get("note", "")))
                cur.execute("INSERT OR REPLACE INTO names VALUES (?,?,?,?,?)",
                            (binding.get("entity_ref", ""), "entity", binding["binding_id"],
                             pkg, binding.get("role")))

    for pkg_dir in sorted((root / "evidence" / "mysql-8.0.22").glob("*")):
        if not pkg_dir.is_dir():
            continue
        for run_dir in sorted(pkg_dir.glob("*")):
            if not (run_dir / "summary.json").is_file():
                continue
            summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
            if summary["run_id"] in skip_runs:
                continue
            env = json.loads((run_dir / "environment.json").read_text(encoding="utf-8"))
            records = [json.loads(line) for line in
                       (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines()
                       if line.strip()]
            cur.execute("INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (summary["run_id"], summary["package"], env["target"],
                         env["server"]["VERSION()"], env["server"]["@@version_comment"],
                         env["build"]["mysqld_sha256"], env["build"].get("host_platform"),
                         env.get("started_utc"), summary.get("finished_utc"),
                         summary.get("planned_cases"), len(records),
                         1 if summary.get("incomplete") else 0, 0, jdump(summary)))
            for record in records:
                # fix-04 A05：case_results 增加 expect / reason_code / divergence_json 列
                verif = record.get("verification") or {}
                conflict_info = verif.get("conflict") or {}
                cur.execute(
                    "INSERT OR REPLACE INTO case_results (run_id, case_id, package, terminal_state,"
                    " outcome, reason, has_observations, shard, expect, reason_code, divergence_json)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (summary["run_id"], record["case_id"], record["package"],
                     record["terminal_state"], record.get("outcome"),
                     record.get("reason", ""),
                     1 if record.get("has_observations") else 0, record.get("shard"),
                     record.get("expect"),
                     verif.get("reason_code") or conflict_info.get("reason_code"),
                     jdump(conflict_info.get("direction_divergence"))))
                for index, step in enumerate(record.get("steps", []), 1):
                    step_id = step.get("step_id") or f"{record['case_id']}.infra-{index:03d}"
                    values = {
                        "step_id": step_id, "run_id": summary["run_id"],
                        "case_id": record["case_id"], "seq": index,
                        "phase": step.get("phase"), "sql": step.get("sql"),
                        "expected_json": jdump(step.get("expected")),
                        "errno": step.get("errno"), "message": step.get("message"),
                        "sqlstate": step.get("sqlstate"),
                        "sqlstate_available": 1 if step.get("sqlstate_available") else 0,
                        "affected": step.get("affected"), "rows_json": jdump(step.get("rows")),
                        "fields_json": jdump(step.get("fields")),
                        "diagnostics_json": jdump(step.get("diagnostics")),
                        "ms": step.get("ms"), "verdict": step.get("verdict"),
                        "basis": step.get("basis"),
                        "skipped": 1 if step.get("skipped") else 0,
                        "skip_reason": step.get("skip_reason"),
                    }
                    columns = [name for name in step_columns if name in values]
                    cur.execute("INSERT INTO steps ({0}) VALUES ({1})".format(
                        ",".join(columns), ",".join("?" * len(columns))),
                        [values[name] for name in columns])
                    for diag in step.get("diagnostics", []):
                        cur.execute("INSERT INTO diagnostics VALUES (?,?,?,?,?,?)",
                                    (summary["run_id"], step_id, record["case_id"], diag[0],
                                     diag[1], diag[2]))

    for path in sorted((root / "claims" / "8022").glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for claim in doc.get("claims", []):
            cur.execute("INSERT OR REPLACE INTO claims VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (claim["claim_id"], claim["package"], claim["statement"], claim["status"],
                         1 if claim.get("independent_criterion") else 0,
                         claim.get("criterion_note", ""), claim.get("conflict_basis"),
                         jdump(claim.get("conditions", {})), jdump(claim.get("scope")),
                         jdump(claim.get("notes", [])), claim.get("approved_by"), doc.get("run_id")))
            cur.execute("INSERT OR REPLACE INTO names VALUES (?,?,?,?,?)",
                        (claim["claim_id"], "claim", claim["claim_id"], claim["package"],
                         claim["status"]))
            # 步骤级链接按用途分桶写入（与 tools/factor_index/build.py 一致）：
            # 旧发布件没有 use 字段时按分桶的默认用途归类。
            for key, default_use in (("evidence", "support"),
                                     ("observed_evidence", "observe"),
                                     ("preparation_evidence", "prepare"),
                                     ("recheck_evidence", "recheck"),
                                     ("skipped_evidence", "skipped")):
                for ref in claim.get(key) or []:
                    for case_id in ref.get("case_ids", []):
                        cur.execute("INSERT INTO claim_evidence VALUES (?,?,?,?)",
                                    (claim["claim_id"], ref.get("package"), ref.get("run_id"),
                                     case_id))
                    if ref.get("step_id"):
                        use = ref.get("use") or default_use
                        executed = ref.get("executed")
                        if executed is None:
                            executed = use != "skipped"
                        cur.execute("INSERT INTO claim_step_evidence "
                                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                    (claim["claim_id"], ref.get("package"), ref.get("run_id"),
                                     ref.get("case_id"), ref.get("step_id"), ref.get("phase"),
                                     ref.get("sql"), jdump(ref.get("expected")),
                                     jdump(ref.get("actual")), ref.get("verdict"),
                                     ref.get("terminal_state"), jdump(ref.get("selector")),
                                     ref.get("note"), use, 1 if executed else 0,
                                     ref.get("skip_reason")))
            for ref in claim.get("contrary_evidence", []):
                for case_id in ref.get("case_ids") or [ref.get("case_id")]:
                    if case_id:
                        cur.execute("INSERT INTO claim_contrary VALUES (?,?,?,?,?,?,?,?)",
                                    (claim["claim_id"], ref.get("package"), ref.get("run_id"),
                                     case_id, ref.get("step_id"), ref.get("severity"),
                                     ref.get("reason") or ref.get("note"),
                                     ref.get("use") or "contradict"))
            # fix-04 A05：claim_meta 增加被替代关系列；合成夹具按列名插入
            cur.execute(
                "INSERT OR REPLACE INTO claim_meta (claim_id, assertion_scope, evidence_contract,"
                " downgrade_json, evidence_use_contract, evidence_uses_json, historical,"
                " applicable_version, adjudication_json, superseded_by_json, supersedes_json)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (claim["claim_id"], claim.get("assertion_scope"),
                 claim.get("evidence_contract"),
                 jdump(claim.get("downgrade_reasons", [])),
                 claim.get("evidence_use_contract"),
                 jdump(claim.get("evidence_uses") or {}),
                 1 if claim.get("historical") else 0,
                 claim.get("applicable_version"),
                 jdump(claim.get("adjudication")),
                 jdump(claim.get("superseded_by") or []),
                 jdump(claim.get("supersedes") or [])))

    cur.execute("UPDATE runs SET is_latest = 1 WHERE run_id IN "
                "(SELECT run_id FROM runs r WHERE started_utc = "
                "(SELECT MAX(started_utc) FROM runs WHERE package = r.package))")
    con.executescript("""
    CREATE INDEX idx_contrary_claim ON claim_contrary(claim_id,run_id,step_id);
    CREATE INDEX idx_contrary_case ON claim_contrary(run_id,case_id);
    -- use='case' 表示尚未迁移的整例引用（step_id 为 NULL），查询默认不再展开它。
    CREATE TABLE claim_links AS
      SELECT claim_id,run_id,case_id,step_id,use FROM claim_step_evidence
      UNION SELECT claim_id,run_id,case_id,step_id,coalesce(use,'contradict') FROM claim_contrary
      UNION SELECT e.claim_id,e.run_id,e.case_id,NULL,'case' FROM claim_evidence e JOIN claim_meta m USING(claim_id)
        WHERE m.evidence_contract='legacy-case-level/1';
    CREATE INDEX idx_claim_links ON claim_links(claim_id,run_id,case_id,step_id);
    CREATE INDEX idx_claim_links_use ON claim_links(claim_id,use);
    CREATE INDEX idx_claim_reverse ON claim_links(run_id,case_id);
    CREATE INDEX idx_claim_cases ON claim_evidence(run_id, case_id, claim_id);
    CREATE INDEX idx_claim_steps ON claim_step_evidence(claim_id, run_id, step_id);
    CREATE INDEX idx_claim_by_id ON claim_evidence(claim_id);
    """)
    con.executescript('''
    CREATE VIEW v_results AS
      SELECT cr.* FROM case_results cr JOIN runs r ON r.run_id = cr.run_id WHERE r.is_latest = 1;
    CREATE VIEW v_steps AS
      SELECT s.* FROM steps s JOIN runs r ON r.run_id = s.run_id WHERE r.is_latest = 1;
    ''')
    for path in sorted((root / "plans" / "8022").glob("*.json")):
        plan = json.loads(path.read_text(encoding="utf-8"))
        pkg = plan["package"]
        cur.execute("SELECT COUNT(*) FROM cases WHERE package=?", (pkg,))
        ccount = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM claims WHERE package=?", (pkg,))
        clcount = cur.fetchone()[0]
        cur.execute("SELECT run_id FROM runs WHERE package=? ORDER BY started_utc DESC LIMIT 1",
                    (pkg,))
        row = cur.fetchone()
        cur.execute("INSERT OR REPLACE INTO themes VALUES (?,?,?,?,?,?,?,?)",
                    (pkg, plan.get("target"), 1, 1, ccount, clcount,
                     row[0] if row else None, "candidate"))
    cur.execute("INSERT OR REPLACE INTO meta VALUES ('target','8.0.22')")
    cur.execute("INSERT OR REPLACE INTO meta VALUES ('built_from','checks/fixtures/synthetic')")
    con.commit()
    con.close()


# ------------------------------------------------------------------------ checks
def audit_fixture(root: Path, index: Path, include_cli=True, lookup=None,
                  contamination_check=None):
    return S.audit(S.Root(root, index_path=index), include_cli=include_cli,
                   contamination_check=contamination_check, lookup=lookup)


def kinds_by_detector(report):
    out = {}
    for item in report["findings"]:
        if item["severity"] != "violation":
            continue
        out.setdefault(item["detector"], set()).add(item["kind"])
    return out


def check_isolation():
    """Fixtures must be physically isolated and clearly labelled."""
    problems = []
    for path in sorted(FIXTURES.rglob("*")):
        if not path.is_file() or path.suffix not in (".json", ".jsonl"):
            continue
        text = path.read_text(encoding="utf-8")
        if '"synthetic": true' not in text and path.name != "SYNTHETIC.json":
            problems.append(f"{path} 缺少 synthetic 标记")
    for root in (POS, NEG):
        if not (root / "SYNTHETIC.json").is_file():
            problems.append(f"{root} 缺少 SYNTHETIC.json 声明")
    for base in (ROOT / "evidence", ROOT / "claims", ROOT / "plans", ROOT / "knowledge"):
        for path in base.rglob("*"):
            if path.is_file() and "fixtures" in path.parts:
                problems.append(f"{path} 位于实测知识目录内")
    return problems


def load_fixture_case(root: Path, package: str, case_id: str):
    """从合成夹具里取出计划用例与记录（不触碰实测证据）。"""
    plan = json.loads((root / "plans" / "8022" / f"{package}.json").read_text(encoding="utf-8"))
    plan_case = next(c for c in plan["cases"] if c["case_id"] == case_id)
    for run_dir in sorted((root / "evidence" / "mysql-8.0.22" / package).glob("*")):
        for line in (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                if record["case_id"] == case_id:
                    return plan_case, record
    raise LookupError(case_id)


def executor_regression():
    """用合成夹具复现判定器缺陷，并断言执行器与独立重算的结论。"""
    from lab.mysql8022 import run as R
    from lab.mysql8022 import steps as STEPS

    out = []
    pkg = "S-pos-conflict-target"
    expectations = [
        ("1 错误步骤不是目标（无关错误 1064）", f"cas.{pkg}.unrelated-error.0001", "conflict"),
        ("2 目标步骤错误号不符", f"cas.{pkg}.target-errno.0002", "conflict"),
        ("3 同错误号但错阶段", f"cas.{pkg}.target-phase.0003", "mismatch"),
        ("4 目标被跳过", f"cas.{pkg}.target-skipped.0004", "not_run"),
        ("6 预期拒绝但实际成功", f"cas.{pkg}.reject-but-success.0005", "conflict"),
        ("7 环境断连", f"cas.{pkg}.environment.0006", "error"),
    ]
    for name, case_id, want in expectations:
        plan_case, record = load_fixture_case(POS, pkg, case_id)
        state, outcome, reason, verification, _ = R.classify_case(plan_case, record["steps"])
        captured = state == want and state != "as_expected"
        out.append({"detector": "executor", "name": name, "captured": captured,
                    "detail": {"case_id": case_id, "recorded": record["terminal_state"],
                               "recomputed": state, "expected": want, "reason": reason[:160],
                               "problems": (verification.get("conflict") or {}).get("problems")}})
    # 5 正确拒绝且状态不变 → 通过
    plan_case, record = load_fixture_case(NEG, "S-neg-conflict-target",
                                          "cas.S-neg-conflict-target.exact-reject.0001")
    state, outcome, reason, verification, _ = R.classify_case(plan_case, record["steps"])
    out.append({"detector": "executor", "name": "5 正确拒绝且状态不变",
                "captured": state == "as_expected" and (verification.get("conflict") or {}).get("ok") is True,
                "detail": {"recomputed": state, "reason": reason[:160]}})
    # 旧档案（archive 模式）：没有目标声明时不得升级为已验证
    plan_case, record = load_fixture_case(NEG, "S-neg-conflict-target",
                                          "cas.S-neg-conflict-target.legacy-conflict.0002")
    legacy_state = R.classify_case(plan_case, record["steps"], mode="archive")[0]
    legacy_case = dict(plan_case)
    legacy_case.pop("conflict_target", None)
    legacy_case.pop("conflict_legacy", None)
    legacy_case.pop("conflict_pending", None)
    legacy_case["conflict_expect"] = {"outcome": "rejected"}
    legacy_upgrade = R.classify_case(legacy_case, record["steps"], mode="archive")[0]
    out.append({"detector": "executor", "name": "旧档案无目标声明不得升级",
                "captured": legacy_state == "conflict" and legacy_upgrade != "as_expected",
                "detail": {"recorded": record["terminal_state"], "recomputed": legacy_state,
                           "want_outcome_matched": legacy_upgrade}})

    # fix-04 A03：当前计划（strict 模式）没有目标声明且没有显式标记 → 计划缺陷，不得静默 legacy
    strict_state, _, strict_reason, strict_verif, _ = R.classify_case(
        legacy_case, record["steps"], mode="strict")
    strict_info = strict_verif.get("conflict") or {}
    out.append({"detector": "executor", "name": "当前计划缺目标声明不得静默进入 legacy",
                "captured": (strict_state == "error"
                             and strict_info.get("reason_code") == "conflict_target_missing"
                             and strict_verif.get("plan_defect") is True
                             and strict_info.get("legacy") is True),
                "detail": {"recomputed": strict_state, "reason_code": strict_info.get("reason_code"),
                           "plan_defect": strict_verif.get("plan_defect"), "reason": strict_reason[:120]}})

    # fix-04 A03：无独立判据的命题必须显式进入待裁集合
    pending_case = dict(legacy_case)
    pending_case["conflict_pending"] = {"reason": "触发器内读到的生成列值没有独立判据"}
    p_state, _, _, p_verif, _ = R.classify_case(pending_case, record["steps"], mode="strict")
    p_info = p_verif.get("conflict") or {}
    out.append({"detector": "executor", "name": "无独立判据进入待裁集合",
                "captured": (p_state == "conflict" and p_info.get("pending") is True
                             and p_info.get("reason_code") == "conflict_pending_adjudication"),
                "detail": {"recomputed": p_state, "pending": p_info.get("pending"),
                           "reason_code": p_info.get("reason_code")}})

    # fix-04 A03：前置步骤失败 / 状态校验失败 / 原因码区分
    good_case, good_record = load_fixture_case(NEG, "S-neg-conflict-target",
                                               "cas.S-neg-conflict-target.exact-reject.0001")
    pre_case = dict(good_case)
    pre_steps = [dict(s) for s in good_record["steps"]]
    main_idx = [i for i, s in enumerate(pre_steps)
                if s.get("phase") not in ("reset", "session", "cleanup")]
    pre_steps[main_idx[0]] = dict(pre_steps[main_idx[0]], errno=1064,
                                  message="synthetic prerequisite failure",
                                  verdict="mismatch")
    pre_state, _, _, pre_verif, _ = R.classify_case(pre_case, pre_steps, mode="strict")
    out.append({"detector": "executor", "name": "前置步骤失败不得算目标分歧",
                "captured": (pre_state == "not_run"
                             and (pre_verif.get("conflict") or {}).get("reason_code")
                             == "conflict_prerequisite_failed"),
                "detail": {"recomputed": pre_state,
                           "reason_code": (pre_verif.get("conflict") or {}).get("reason_code")}})

    st_case = dict(good_case)
    st_steps = [dict(s) for s in good_record["steps"]]
    target = st_case.get("conflict_target") or {}
    for item in target.get("state_checks", []):
        idx = item.get("step") if isinstance(item.get("step"), int) else None
        if idx is None:
            continue
        for i, s in enumerate(st_steps):
            if s.get("phase") not in ("reset", "session", "cleanup"):
                idx -= 1
                if idx == 0:
                    st_steps[i] = dict(s, rows=[[{"t": "int", "v": 999}]])
                    break
        break
    st_state, _, _, st_verif, _ = R.classify_case(st_case, st_steps, mode="strict")
    out.append({"detector": "executor", "name": "状态校验不成立单独判定",
                "captured": (st_state == "conflict"
                             and (st_verif.get("conflict") or {}).get("reason_code")
                             == "conflict_state_check_failed"),
                "detail": {"recomputed": st_state,
                           "reason_code": (st_verif.get("conflict") or {}).get("reason_code"),
                           "problems": (st_verif.get("conflict") or {}).get("problems")}})

    # 目标步骤与声明一致、但另一主步骤报错：不得记为 as_expected（审计 P0-1 的直接反例）
    other_case = dict(good_case)
    other_steps = [dict(x) for x in good_record["steps"]]
    tgt_ref = (other_case.get("conflict_target") or {}).get("step")
    tgt_index = tgt_ref if isinstance(tgt_ref, int) else None
    main_seen = 0
    for i, step in enumerate(other_steps):
        if step.get("phase") in ("reset", "session", "cleanup"):
            continue
        main_seen += 1
        # 只往目标步骤「之后」的主步骤注入无关错误：目标已执行且与声明一致
        if tgt_index is not None and main_seen <= tgt_index:
            continue
        other_steps[i] = dict(step, errno=1064, message="synthetic unrelated error",
                              verdict="mismatch")
        break
    o_state, _, _, o_verif, _ = R.classify_case(other_case, other_steps, mode="strict")
    out.append({"detector": "executor", "name": "目标一致但无关步骤报错不得通过",
                "captured": (o_state != "as_expected"
                             and (o_verif.get("conflict") or {}).get("reason_code")
                             == "conflict_other_step_error"),
                "detail": {"recomputed": o_state,
                           "reason_code": (o_verif.get("conflict") or {}).get("reason_code")}})

    # 审计合成反例 synthetic_unrelated_1064：前置 1064 + 目标被跳过 + 预期成功，
    # 声明目标后必须记 not_run，不得再算“目标分歧”。
    syn_case = {
        "case_id": "cas.S-pos-conflict-target.synthetic-unrelated-1064.0007",
        "package": "S-pos-conflict-target",
        "expect": "conflict",
        "conflict_expect": {"outcome": "success"},
        "conflict_target": {"step": 2, "phase": "write", "outcome": "success",
                            "predicates": {"rows_count": 1}},
        "steps": [{"sql": "CREATE TABLE t (b BINARY(4))", "phase": "define"},
                  {"sql": "INSERT INTO t VALUES (X'41')", "phase": "write"}],
    }
    syn_steps = [
        {"step_id": syn_case["case_id"] + ".s01", "phase": "define", "sql": "CREATE TABLE t (b BINARY(4))",
         "errno": 1064, "message": "synthetic prepare error", "verdict": "mismatch",
         "expected": {}, "skipped": False},
        {"step_id": syn_case["case_id"] + ".s02", "phase": "write", "sql": "INSERT INTO t VALUES (X'41')",
         "errno": 0, "verdict": "observed", "expected": None, "skipped": True,
         "skip_reason": "prior failed"},
    ]
    syn_state, _, _, syn_verif, _ = R.classify_case(syn_case, syn_steps, mode="strict")
    out.append({"detector": "executor", "name": "审计反例：前置 1064 + 目标跳过不得算目标分歧",
                "captured": (syn_state == "not_run"
                             and (syn_verif.get("conflict") or {}).get("reason_code")
                             in ("conflict_target_skipped", "conflict_prerequisite_failed")),
                "detail": {"recomputed": syn_state,
                           "reason_code": (syn_verif.get("conflict") or {}).get("reason_code")}})

    # 原因码必须互不相同（无目标 / 错阶段 / 目标跳过 / 错错误号 / 非目标报错 / 断连）
    seen_codes = {}
    for name, case_id, want in expectations:
        pc, rec = load_fixture_case(POS, pkg, case_id)
        _, _, _, verif, _ = R.classify_case(pc, rec["steps"], mode="strict")
        code = (verif.get("conflict") or {}).get("reason_code") or verif.get("reason_code")
        seen_codes[name] = code
    out.append({"detector": "executor", "name": "失败原因码可区分",
                "captured": len(set(seen_codes.values())) >= 5,
                "detail": seen_codes})

    # 计划级声明门禁：对当前计划删掉任一必填目标都必须被发现
    defects_ok = True
    defects_detail = {}
    base_case = dict(good_case)
    base_plan = {"cases": [base_case]}
    defects_detail["baseline"] = R.plan_conflict_defects(base_plan)
    for label, mutate in (
        ("删除 conflict_target", lambda c: c.pop("conflict_target", None)),
        ("删除 outcome", lambda c: c["conflict_target"].pop("outcome", None)),
        ("删除 phase", lambda c: c["conflict_target"].pop("phase", None)),
        ("删除 errno 与 error_class", lambda c: (c["conflict_target"].pop("errno", None),
                                                 c["conflict_target"].pop("error_class", None))),
        ("错阶段", lambda c: c["conflict_target"].__setitem__("phase", "write")),
        ("删除 state_checks 的 expected", lambda c: c["conflict_target"]["state_checks"][0].pop("expected", None)
         if c["conflict_target"].get("state_checks") else None),
        ("删除 sql_contains 锚点", lambda c: c["conflict_target"].pop("sql_contains", None)),
        ("错误 sql_contains 锚点", lambda c: c["conflict_target"].__setitem__(
            "sql_contains", "INSERT INTO t(b) VALUES")),
    ):
        c = json.loads(json.dumps(base_case))
        try:
            mutate(c)
        except Exception as exc:  # 声明形状与夹具不同：记为不可测
            defects_detail[label] = f"skip: {exc}"
            continue
        problems = R.plan_conflict_defects({"cases": [c]})
        defects_detail[label] = problems
        if not problems:
            defects_ok = False
    out.append({"detector": "executor", "name": "计划缺必填目标声明会被门禁拒绝",
                "captured": defects_ok and not defects_detail["baseline"],
                "detail": defects_detail})

    # 任务 05：六个诊断回归样例，执行器判据与独立重算必须一致
    samples = json.loads((FIXTURES / "diagnostics_samples.json").read_text(encoding="utf-8"))
    for sample in samples["samples"]:
        mismatches = []
        for criterion in sample["criteria"]:
            expected = criterion["expected"]
            record = dict(sample["record"])
            record["expected"] = expected
            got = STEPS.judge(record, expected)[0]
            ok, problems = S.recompute_predicates(record, expected)
            independent = None if ok is None else ("match" if ok else "mismatch")
            if got != criterion["verdict"] or independent != criterion["verdict"]:
                mismatches.append({"expected": expected, "want": criterion["verdict"],
                                   "judge": got, "semantic": independent,
                                   "problems": problems})
        out.append({"detector": "diagnostics", "name": f"诊断样例：{sample['name']}",
                    "captured": not mismatches, "detail": mismatches or "全部判据一致"})
    return out


def main():
    results = []
    failures = []
    tmp = Path(tempfile.mkdtemp(prefix="semantic-selftest-"))
    try:
        problems = check_isolation()
        results.append({"detector": "isolation", "captured": not problems,
                        "false_positive": False, "detail": problems})
        failures.extend(problems)

        pos_index = tmp / "pos.sqlite"
        neg_index = tmp / "neg.sqlite"
        build_index(POS, pos_index)
        build_index(NEG, neg_index)

        # D11 needs a stale index: rebuild the positive index without the newest run
        stale_index = tmp / "pos-stale.sqlite"
        latest = json.loads((POS / "evidence" / "mysql-8.0.22" / "S-pos-stale" /
                             "run.S-pos-stale.20260101T000000Z.new" / "summary.json")
                            .read_text(encoding="utf-8"))["run_id"]
        build_index(POS, stale_index, skip_runs={latest})

        pos_report = audit_fixture(POS, stale_index)
        neg_report = audit_fixture(NEG, neg_index)

        pos_kinds = kinds_by_detector(pos_report)
        neg_kinds = kinds_by_detector(neg_report)

        for detector, expected in EXPECTED.items():
            if detector in ("D12", "D13"):
                continue  # proved separately below with their own positive samples
            got = pos_kinds.get(detector, set())
            captured = expected <= got
            false_positive = detector in neg_kinds
            results.append({"detector": detector, "category": S.CATEGORIES[detector],
                            "captured": captured, "expected": sorted(expected),
                            "actual": sorted(got), "false_positive": false_positive,
                            "neg_violations": sorted(neg_kinds.get(detector, set()))})
            if not captured:
                failures.append(f"{detector} 未在正例上捕获 {sorted(expected - got)}")
            if false_positive:
                failures.append(f"{detector} 在反例上误报 {sorted(neg_kinds[detector])}")

        # 证据分桶定向断言（fix-03 任务 06）
        bucket_rows = []
        for detector, kind, claim_id, bucket in BUCKET_TARGETS:
            hits = [f for f in pos_report["findings"]
                    if f["detector"] == detector and f["kind"] == kind
                    and f.get("claim_id") == claim_id
                    and (bucket is None or (f.get("detail") or {}).get("bucket") == bucket
                         or any((d.get("bucket") == bucket)
                                for d in ((f.get("detail") or {}).get("skipped_steps")
                                          or (f.get("detail") or {}).get("contradictions") or [])))]
            bucket_rows.append({"detector": detector, "kind": kind, "claim_id": claim_id,
                                "bucket": bucket, "captured": bool(hits)})
            if not hits:
                failures.append(f"{detector}/{kind} 未在 {claim_id}（分桶 {bucket}）上捕获")
        neg_use_hits = [f for f in neg_report["findings"]
                        if f.get("claim_id") in NEG_USE_CLAIMS]
        results.append({"detector": "D7/D16-buckets", "category": "证据分桶定向核对",
                        "captured": all(row["captured"] for row in bucket_rows)
                        and not neg_use_hits,
                        "false_positive": bool(neg_use_hits),
                        "detail": {"targets": bucket_rows,
                                   "neg_findings": [f["message"] for f in neg_use_hits][:5]}})
        if neg_use_hits:
            failures.append("分桶引用正确的反例被误报："
                            + "；".join(f["message"] for f in neg_use_hits[:3]))

        # D1 negative samples: declaration-level {} and behavior-with-observation
        # are legitimate and must not become violations
        legal_declaration = "cas.S-neg-criterion-scope.context-index-plain.0001"
        legal_behavior = "cas.S-neg-criterion-scope.context-generated-virtual-target.0002"
        d1_neg = [f for f in neg_report["findings"] if f["detector"] == "D1"]
        declaration_findings = [f for f in d1_neg if f.get("case_id") == legal_declaration]
        behavior_findings = [f for f in d1_neg if f.get("case_id") == legal_behavior]
        legal_ok = (
            not [f for f in declaration_findings if f["severity"] == "violation"]
            and [f["kind"] for f in declaration_findings] == ["declaration_scope_only_empty_criterion"]
            and not behavior_findings
        )
        results.append({"detector": "D1-legal-samples", "category": S.CATEGORIES["D1"],
                        "captured": legal_ok, "false_positive": False,
                        "detail": {"declaration_case": declaration_findings,
                                   "behavior_case": behavior_findings,
                                   "note": "declaration 范围只有 {} 只得警告；behavior 范围写入 {} "
                                           "但观察步骤带 rows 判据不得报任何问题"}})
        if not legal_ok:
            failures.append("D1 在合法的声明级 / 带观察判据的样例上误报")

        # D12 - a copy without the SYNTHETIC.json declaration must be reported
        leak = tmp / "leak"
        shutil.copytree(POS, leak)
        (leak / "SYNTHETIC.json").unlink()
        leak_report = audit_fixture(leak, stale_index, include_cli=False)
        leak_kinds = kinds_by_detector(leak_report).get("D12", set())
        captured = "synthetic_marker_in_knowledge" in leak_kinds
        results.append({"detector": "D12", "category": S.CATEGORIES["D12"],
                        "captured": captured, "expected": ["synthetic_marker_in_knowledge"],
                        "actual": sorted(leak_kinds), "false_positive": "D12" in neg_kinds})
        if not captured:
            failures.append("D12 未在泄漏样例上捕获 synthetic_marker_in_knowledge")

        # D13 - the old offset-ignoring behaviour must be caught
        broken_report = audit_fixture(NEG, neg_index, lookup=BROKEN_LOOKUP)
        broken_kinds = kinds_by_detector(broken_report).get("D13", set())
        captured = "gaps_offset_changes_page" in broken_kinds
        results.append({"detector": "D13", "category": S.CATEGORIES["D13"],
                        "captured": captured, "expected": ["gaps_offset_changes_page"],
                        "actual": sorted(broken_kinds),
                        "false_positive": "D13" in neg_kinds,
                        "note": "正例使用 checks/fixtures/synthetic/broken_lookup.py（忽略 offset 的旧行为）"})
        if not captured:
            failures.append("D13 未在忽略 offset 的 CLI 上捕获 gaps_offset_changes_page")

        # D14 / D15 的警告类输出：正例必须出现，反例只允许出现已知的警告
        pos_warn_kinds = {f["kind"] for f in pos_report["findings"]
                          if f["detector"] in ("D14", "D15") and f["severity"] != "violation"}
        neg_warn_kinds = {f["kind"] for f in neg_report["findings"]
                          if f["detector"] in ("D14", "D15") and f["severity"] != "violation"}
        expected_pos_warnings = {"empty_diagnostic_codes_subset",
                                 "warnings_empty_with_other_levels"}
        # fix-04 A03 新增：历史档案没有 verification.conflict.reason_code 时发警告，
        # 反例夹具代表历史档案，因此该警告属于预期输出。
        expected_neg_warnings = {"conflict_legacy_marked",
                                 "conflict_reason_code_missing",
                                 "warnings_empty_with_other_levels"}
        warnings_ok = (expected_pos_warnings <= pos_warn_kinds
                       and neg_warn_kinds <= expected_neg_warnings)
        results.append({"detector": "D14/D15-warnings", "category": "warning 级别核对",
                        "captured": warnings_ok, "false_positive": False,
                        "detail": {"pos_warnings": sorted(pos_warn_kinds),
                                   "neg_warnings": sorted(neg_warn_kinds),
                                   "expected_pos": sorted(expected_pos_warnings),
                                   "expected_neg": sorted(expected_neg_warnings)}})
        if not warnings_ok:
            failures.append("D14/D15 的警告级输出与预期不符")

        # 执行器级回归（fix-03 任务 02 的 7 类验收 + 任务 05 的 6 个诊断样例）
        exec_results = executor_regression()
        results.extend(exec_results)
        for item in exec_results:
            if not item["captured"]:
                failures.append(f"执行器回归失败：{item['name']}：{item.get('detail')}")

        neg_violations = neg_report["summary"]["violations"]
        if neg_violations:
            failures.append(f"反例夹具出现 {neg_violations} 条违规："
                            f"{[f['message'] for f in neg_report['findings'] if f['severity'] == 'violation'][:5]}")
        if not pos_report["summary"]["violations"]:
            failures.append("正例夹具没有产生任何违规，检测器可能失效")

        payload = {
            "fixtures": {"pos": str(POS), "neg": str(NEG),
                         "note": "人工合成夹具，与实测快照物理隔离"},
            "pos_violations": pos_report["summary"]["violations"],
            "neg_violations": neg_violations,
            "neg_warnings": neg_report["summary"]["warnings"],
            "results": results,
            "failures": failures,
            "ok": not failures,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if not failures else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
