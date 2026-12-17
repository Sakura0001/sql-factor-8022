"""Generate the SYNTHETIC fixtures used by checks.semantic_selftest.

    python3 -m checks.fixtures.synthetic.generate

Everything written by this script is ARTIFICIAL.  It never touches
evidence/, claims/, plans/ or knowledge/ of the real knowledge base; the only
output directory is checks/fixtures/synthetic/{pos,neg}.  Each generated file
carries `"synthetic": true` and every fixture root carries SYNTHETIC.json, so a
leak into the sealed knowledge is detectable (see detector D12).

pos/ - one package per detector, each containing the smallest sample that the
       detector must report;
neg/ - the same shape with correct data, where no detector may fire.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
POS = HERE / "pos"
NEG = HERE / "neg"
TARGET = "8.0.22"
SHA = "e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c"
RUN_STAMP = "20260101T000000Z"


# --------------------------------------------------------------------- helpers
def dump(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def step(sql, expected=None, phase="sql", errno=0, rows=None, verdict=None, checks=None,
         step_id=None, diagnostics=None, skipped=False, skip_reason=None, error_kind="none",
         fields=None, affected=None, basis=None, message=None, extra=None):
    record = {
        "sql": sql,
        "expected": expected,
        "error_kind": error_kind,
        "errno": errno,
        "message": message,
        "sqlstate": None,
        "sqlstate_available": False,
        "affected": affected,
        "rows": rows,
        "fields": fields,
        "truncated": False,
        "diagnostics": diagnostics or [],
        "diagnostics_count": len(diagnostics or []),
        "diagnostics_truncated": False,
        "diagnostics_max_retained": 64,
        "diagnostics_detail_limit": 1000,
        "diagnostics_error": None,
        "diagnostics_source_unclear": False,
        "ms": 1.0,
        "verdict": verdict,
        "checks": checks or [],
        "phase": phase,
        "synthetic": True,
    }
    if step_id:
        record["step_id"] = step_id
    if basis:
        record["basis"] = basis
    if extra:
        record.update(extra)
    if skipped:
        record["skipped"] = True
        record["skip_reason"] = skip_reason
    return record


def verification(independent, scope, asserted=None, reject=None, skipped=None, conflict=None):
    return {
        "independent_criterion": independent,
        "assertion_scope": scope,
        "asserted_steps": asserted or [],
        "skipped_steps": skipped or [],
        "infra_errors": [],
        "reject": reject,
        "conflict": conflict,
    }


def case(case_id, package, scenario, expect, steps, terminal_state, outcome, reason="",
         verif=None, bindings=None, factors=None):
    return {
        "case_id": case_id,
        "scenario_id": f"scn.{package}.{scenario}",
        "package": package,
        "expect": expect,
        "factors": factors or {"fac.synthetic.mode": "lvl.synthetic.mode.default"},
        "resolved": {},
        "series": None,
        "bindings": bindings if bindings is not None else [
            {"binding_id": f"{case_id}.bnd.b.subject", "alias": "b", "entity_kind": "column",
             "entity_ref": "t.b", "decl": "见步骤 s01", "role": "subject", "primary": True,
             "steps": [f"{case_id}.s01"], "note": "合成夹具：被测列"},
        ],
        "session": {},
        "terminal_state": terminal_state,
        "outcome": outcome,
        "reason": reason,
        "has_observations": True,
        "verification": verif or verification(True, "behavior", [1]),
        "shard": 1,
        "started_utc": "2026-01-01T00:00:00Z",
        "steps": steps,
        "synthetic": True,
    }


def plan_case(record, extra_steps=None, reject_step=None, assertion_scope=None, notes="",
              conflict_expect=None, conflict_target=None, conflict_basis=None,
              conflict_legacy=None, conflict_pending=None):
    steps = []
    for index, s in enumerate([x for x in record["steps"] if x.get("phase") not in
                               ("reset", "session", "cleanup")], 1):
        steps.append({"sql": s["sql"], "expected": s.get("expected"),
                      "phase": s.get("phase", "sql"), "requires": [] if index == 1 else [index - 1],
                      "basis": s.get("basis", "")})
    case_doc = {
        "case_id": record["case_id"],
        "scenario_id": record["scenario_id"],
        "package": record["package"],
        "expect": record["expect"],
        "factors": record["factors"],
        "bindings": record["bindings"],
        "session": {},
        "steps": steps,
        "notes": notes,
        "no_criterion_reason": None,
        "resolved": {},
        "series": None,
        "conflict_expect": conflict_expect,
        "conflict_basis": conflict_basis,
        "reset_sql": None,
        "cleanup_sql": None,
        "asserted_steps": list(range(1, len(steps) + 1)),
        "assertion_scope": assertion_scope,
        "seq": 1,
        "synthetic": True,
    }
    if reject_step is not None:
        case_doc["reject_step"] = reject_step
    if conflict_target is not None:
        case_doc["conflict_target"] = conflict_target
    if conflict_legacy is not None:
        case_doc["conflict_legacy"] = conflict_legacy
    if conflict_pending is not None:
        case_doc["conflict_pending"] = conflict_pending
    return case_doc


def write_package(root: Path, package, runs, plan_cases, extra_runs=()):
    """runs: list of (run_id, started_utc, records)."""
    dump(root / "plans" / "8022" / f"{package}.json", {
        "schema": "plans/8022/1", "package": package, "target": TARGET,
        "generated_utc": "2026-01-01T00:00:00Z",
        "generator": {"plugin": "checks/fixtures/synthetic/generate.py", "synthetic": True},
        "denominator": {"planned_cases": len(plan_cases)},
        "cases": plan_cases, "synthetic": True,
    })
    for run_id, started, records in list(runs) + list(extra_runs):
        directory = root / "evidence" / "mysql-8.0.22" / package / run_id
        states = {}
        for record in records:
            states[record["terminal_state"]] = states.get(record["terminal_state"], 0) + 1
        dump(directory / "environment.json", {
            "target": TARGET,
            "version_check": {"target": TARGET, "verdict": "target"},
            "server": {"VERSION()": TARGET, "@@version_comment": "MySQL Community Server - GPL"},
            "build": {"mysqld_sha256": SHA, "host_platform": "synthetic-fixture"},
            "started_utc": started, "synthetic": True,
        })
        dump(directory / "summary.json", {
            "run_id": run_id, "package": package, "target": TARGET,
            "planned_cases": len(plan_cases), "selected_cases": len(records),
            "executed_this_invocation": len(records), "already_recorded": 0,
            "terminal_states": states, "incomplete": False, "incomplete_reason": None,
            "finished_utc": started, "synthetic": True,
        })
        directory.mkdir(parents=True, exist_ok=True)
        with (directory / "cases.jsonl").open("w", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def claim(claim_id, package, statement, status, evidence, conditions=None, run_id=None,
          scope=None, criterion_note="合成夹具判据", independent=True):
    return {
        "claim_id": claim_id, "package": package, "statement": statement,
        "conditions": conditions or {"type": package.replace("S-pos-", "").replace("S-neg-", "")},
        "status": status, "independent_criterion": independent,
        "criterion_note": criterion_note, "conflict_basis": None,
        "evidence": evidence, "contrary_evidence": [],
        "scope": scope if scope is not None else {
            "target": TARGET, "version": TARGET,
            "version_comment": "MySQL Community Server - GPL", "mysqld_sha256": SHA,
            "host_platform": "synthetic-fixture"},
        "notes": [], "approved_by": "synthetic fixture", "synthetic": True,
    }


def evidence_ref(package, run_id, case_ids, states=None):
    return {"package": package, "run_id": run_id, "case_ids": list(case_ids),
            "case_count": len(case_ids),
            "terminal_states": states if states is not None else ["as_expected"]}


def step_ref(package, run_id, record, step_id, use, note="合成夹具：步骤级证据引用",
             severity=None, reason=None):
    """按 tools/claim_publish/publish.py 的 steps/1 + use/1 形状生成一条步骤级引用。

    字段与封存记录严格一致（phase / sql / expected / actual / verdict / terminal_state /
    executed / skipped / skip_reason），因此反例夹具不会因为“元数据与记录不一致”而误报。
    被跳过的步骤按发布器口径统一记 use="skipped"，declared_use 保留原声明用途。
    """
    step = next(s for s in record["steps"] if s.get("step_id") == step_id)
    skipped = bool(step.get("skipped")) or step.get("verdict") == "skipped"
    ref = {
        "package": package, "run_id": run_id,
        "case_id": record["case_id"], "case_ids": [record["case_id"]],
        "step_id": step_id, "phase": step.get("phase"), "sql": step.get("sql"),
        "expected": step.get("expected"),
        "actual": {"errno": step.get("errno"), "message": step.get("message"),
                   "affected": step.get("affected"), "rows": step.get("rows"),
                   "rows_truncated": False,
                   "diagnostics": [list(d) for d in (step.get("diagnostics") or [])]},
        "verdict": step.get("verdict"),
        "terminal_state": record.get("terminal_state"),
        "use": "skipped" if skipped else use,
        "declared_use": use,
        "executed": not skipped,
        "skipped": skipped,
        "skip_reason": step.get("skip_reason") if skipped else None,
        "selector": {"select": {"case_id": record["case_id"]},
                     "step": {"step": step_id.rsplit(".", 1)[-1], "use": use}},
        "note": note,
        "synthetic": True,
    }
    if severity:
        ref["severity"] = severity
    if reason:
        ref["reason"] = reason
    return ref


def bucket_claim(claim_id, package, statement, status, run_id, conditions=None,
                 evidence=(), observed_evidence=(), preparation_evidence=(),
                 recheck_evidence=(), skipped_evidence=(), contrary_evidence=(),
                 conflict_basis=None, independent=True, use_contract=True,
                 evidence_uses=None):
    """use/1 发布件：证据按用途分桶，evidence_uses 计数与分桶条数一致。"""
    item = claim(claim_id, package, statement, status, list(evidence), conditions=conditions,
                 independent=independent)
    item["declared_status"] = status
    item["assertion_scope"] = "behavior"
    item["evidence_contract"] = "steps/1"
    item["evidence_use_contract"] = "use/1" if use_contract else None
    item["observed_evidence"] = list(observed_evidence)
    item["preparation_evidence"] = list(preparation_evidence)
    item["recheck_evidence"] = list(recheck_evidence)
    item["skipped_evidence"] = list(skipped_evidence)
    item["contrary_evidence"] = list(contrary_evidence)
    item["conflict_basis"] = conflict_basis
    item["downgrade_reasons"] = []
    if evidence_uses is None:
        evidence_uses = {"support": len(item["evidence"]),
                         "observe": len(item["observed_evidence"]),
                         "prepare": len(item["preparation_evidence"]),
                         "recheck": len(item["recheck_evidence"]),
                         "contradict": sum(1 for r in item["contrary_evidence"]
                                           if r.get("use") == "contradict"),
                         "skipped": len(item["skipped_evidence"])}
    item["evidence_uses"] = evidence_uses
    item["_run_id"] = run_id
    return item


def write_claims(root: Path, package, run_id, claims):
    dump(root / "claims" / "8022" / f"{package}.json", {
        "schema": "claims/8022/1", "package": package, "target": TARGET, "run_id": run_id,
        "claims": claims, "published_utc": "2026-01-01T00:00:00Z", "synthetic": True})


def knowledge_tree(root: Path, packages, claims_by_package, runs_by_package, records_by_package,
                   planned_by_package, broken=False):
    """Render the minimum knowledge/8022 tree the D9 detector reads."""
    themes, all_claims, gaps = [], [], []
    for package in packages:
        states = {}
        for record in records_by_package.get(package, []):
            states[record["terminal_state"]] = states.get(record["terminal_state"], 0) + 1
        themes.append({"package": package, "title": f"{package} 合成主题", "factors": 1,
                       "cases": planned_by_package[package], "terminal_states": states,
                       "runs": sorted(runs_by_package.get(package, []))})
        for item in claims_by_package.get(package, []):
            all_claims.append({"claim_id": item["claim_id"], "package": package,
                               "status": item["status"], "statement": item["statement"],
                               "conditions": item["conditions"], "run_id": item["_run_id"]})
        for record in records_by_package.get(package, []):
            if record["terminal_state"] != "as_expected":
                gaps.append({"package": package, "case_id": record["case_id"],
                             "terminal_state": record["terminal_state"]})
    bundle = {"target": TARGET,
              "build": {"version": TARGET, "version_comment": "MySQL Community Server - GPL",
                        "build_sha256": SHA, "host_platform": "synthetic-fixture"},
              "themes": themes, "claims": all_claims, "gaps": gaps, "synthetic": True}
    if broken:
        for item in bundle["claims"]:
            if item["status"] == "verified":
                item["status"] = "observed"          # D9 claim_status_mismatch
                break
        bundle["gaps"] = bundle["gaps"][:0]          # D9 gap_missing_in_knowledge
        bundle["themes"][0]["cases"] += 5            # D9 theme_case_count_mismatch
    dump(root / "knowledge" / "8022" / "knowledge.json", bundle)

    rows = ["| 结论 ID | 主题 | 状态 | 结论 | 证据用例数 | run_id |", "|---|---|---|---|---|---|"]
    for item in all_claims:
        rows.append(f"| {item['claim_id']} | {item['package']} | {item['status']} | "
                    f"{item['statement']} | 1 | `{item['run_id']}` |")
    (root / "knowledge" / "8022" / "claims.md").write_text(
        "# 结论总表（合成夹具）\n\n" + "\n".join(rows) + "\n", encoding="utf-8")

    gap_rows = ["| 主题 | 用例 | 终态 |", "|---|---|---|"]
    for item in gaps:
        gap_rows.append(f"| {item['package']} | {item['case_id']} | {item['terminal_state']} |")
    claim_gap_rows = ["| 主题 | 结论 | 状态 |", "|---|---|---|"]
    for item in all_claims:
        if item["status"] != "verified":
            claim_gap_rows.append(f"| {item['package']} | {item['claim_id']} | {item['status']} |")
    (root / "knowledge" / "8022" / "gaps.md").write_text(
        "# 缺口清单（合成夹具）\n\n## 用例\n\n" + "\n".join(gap_rows) +
        "\n\n## 结论\n\n" + "\n".join(claim_gap_rows) + "\n", encoding="utf-8")

    state_totals = {}
    for theme in themes:
        for key, value in theme["terminal_states"].items():
            state_totals[key] = state_totals.get(key, 0) + value
    total_cases = sum(theme["cases"] for theme in themes)
    index_lines = ["# 合成夹具总目录", "",
                   f"- 主题 {len(themes)} 个，用例 {total_cases} 个，"
                   f"终态 {json.dumps(state_totals, ensure_ascii=False)}", ""]
    if broken:
        index_lines[2] = (f"- 主题 {len(themes) + 3} 个，用例 {total_cases + 11} 个，"
                          f"终态 {json.dumps(state_totals, ensure_ascii=False)}")
    (root / "knowledge" / "8022" / "INDEX.md").write_text("\n".join(index_lines) + "\n",
                                                           encoding="utf-8")

    for package in packages:
        lines = [f"# {package} · 合成主题", "", "## 1. 问题与范围", "", "## 2. 因子与取值", ""]
        for title, status in (("## 3. 已验证结论（verified）", "verified"),
                              ("## 4. 观察（observed，无独立判据）", "observed"),
                              ("## 5. 分歧（conflict，需人工复核）", "conflict")):
            lines += [title, "", "| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 用例示例 |",
                      "|---|---|---|---|---|---|"]
            for item in claims_by_package.get(package, []):
                if item["status"] == status:
                    sample = next((r["case_ids"][0] for r in (item.get("evidence") or [])
                                   if r.get("case_ids")), "-")
                    lines.append(f"| {item['claim_id']} | {item['statement']} | "
                                 f"{json.dumps(item['conditions'], ensure_ascii=False)} | "
                                 f"`{item['_run_id']}` | 1 | `{sample}` |")
            lines.append("")
        lines += ["## 6. 缺口与未覆盖", "", "## 7. 复现与取证", ""]
        (root / "knowledge" / "8022" / f"{package}.md").write_text("\n".join(lines), encoding="utf-8")

    readme = ["# 合成夹具知识库", "",
              f"当前覆盖：{len(themes)} 个主题、{total_cases} 个用例、"
              f"{sum(len(v) for v in runs_by_package.values())} 次封存运行、"
              f"{len(all_claims)} 条结论", ""]
    if broken:
        readme[2] = (f"当前覆盖：{len(themes) + 3} 个主题、{total_cases + 11} 个用例、"
                     f"{sum(len(v) for v in runs_by_package.values()) + 9} 次封存运行、"
                     f"{len(all_claims) + 4} 条结论")
    (root / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")


def declare(root: Path, note):
    dump(root / "SYNTHETIC.json", {
        "synthetic": True,
        "note": note,
        "warning": "人工合成夹具，仅用于证明 checks.semantic 的检测器会报错；"
                   "不得混入 evidence/、claims/、plans/ 或 knowledge/。",
    })


# ------------------------------------------------------------------- pos samples
def build_pos():
    if POS.exists():
        shutil.rmtree(POS)
    packages, claims_by_package, runs_by_package = [], {}, {}
    records_by_package, planned_by_package = {}, {}

    # D1 - as_expected without a criterion that can exclude a wrong result
    pkg = "S-pos-nocriterion"
    cid_a = f"cas.{pkg}.declaration.0001"
    rec_a = case(cid_a, pkg, "declaration", "success",
                 [step("DROP TABLE IF EXISTS t", {}, "reset", verdict="match"),
                  step("CREATE TABLE t (b INT)", None, "define", verdict="observed",
                       step_id=f"{cid_a}.s01"),
                  step("DROP TABLE IF EXISTS t", {}, "cleanup", verdict="match")],
                 "as_expected", "success", "",
                 verif=verification(False, "none", []))
    cid_b = f"cas.{pkg}.declaration.0002"
    rec_b = case(cid_b, pkg, "declaration", "success",
                 [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                       step_id=f"{cid_b}.s01"),
                  step("SELECT b FROM t", None, "read", verdict="observed",
                       rows=[[{"t": "int", "v": 1}]], step_id=f"{cid_b}.s02")],
                 "as_expected", "success", "",
                 verif=verification(False, "none", []))
    cid_c = f"cas.{pkg}.generated.0003"
    rec_c = case(cid_c, pkg, "generated", "success",
                 [step("CREATE TABLE t (b VARBINARY(4), g BINARY(4) AS (b) VIRTUAL)",
                       {}, "define", verdict="match", step_id=f"{cid_c}.s01"),
                  step("INSERT INTO t(b) VALUES (X'41')", {}, "write", verdict="match",
                       step_id=f"{cid_c}.s02"),
                  step("SELECT HEX(g) FROM t", {}, "read", verdict="match",
                       rows=[[{"t": "str", "v": "41000000"}]], step_id=f"{cid_c}.s03")],
                 "as_expected", "success", "",
                 verif=verification(True, "behavior", [1, 2, 3]))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    write_package(POS, pkg, [(run_id, "2026-01-01T00:00:00Z", [rec_a, rec_b, rec_c])],
                 [plan_case(r) for r in (rec_a, rec_b, rec_c)])
    clm_null = claim(f"clm.{pkg}.declaration-accepted", pkg,
                     "INT 列的声明在 8.0.22 上被接受。", "verified",
                     [evidence_ref(pkg, run_id, [cid_a])])
    clm_null["_run_id"] = run_id
    clm_behavior = claim(f"clm.{pkg}.generated-value", pkg,
                         "VIRTUAL 生成列 g 在写入 X'41' 后回读为 41000000。", "verified",
                         [evidence_ref(pkg, run_id, [cid_c])])
    clm_behavior["_run_id"] = run_id
    write_claims(POS, pkg, run_id, [clm_null, clm_behavior])
    packages.append(pkg); claims_by_package[pkg] = [clm_null, clm_behavior]
    runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = [rec_a, rec_b, rec_c]; planned_by_package[pkg] = 3

    # D2 - result disagrees with the expectation but the case still passes
    pkg = "S-pos-wrongresult"
    cid = f"cas.{pkg}.generated.0001"
    rec_a = case(cid, pkg, "generated", "success",
                 [step("CREATE TABLE t (b VARBINARY(4), g BINARY(4) AS (b) VIRTUAL)",
                       {}, "define", verdict="match", step_id=f"{cid}.s01"),
                  step("INSERT INTO t(b) VALUES (X'41')", {}, "write", verdict="match",
                       step_id=f"{cid}.s02"),
                  step("SELECT HEX(g) FROM t",
                       {"rows": [[{"t": "str", "v": "41000000"}]]}, "read",
                       rows=[[{"t": "str", "v": "41000000"}]], verdict="mismatch",
                       checks=[{"check": "rows", "ok": False}], step_id=f"{cid}.s03"),
                  step("SELECT HEX(b) FROM t",
                       {"rows": [[{"t": "str", "v": "41"}]]}, "read",
                       rows=[[{"t": "str", "v": "42"}]], verdict="match",
                       step_id=f"{cid}.s04")],
                 "as_expected", "success", "", verif=verification(True, "behavior", [1, 2, 3, 4]))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    write_package(POS, pkg, [(run_id, "2026-01-01T00:00:00Z", [rec_a])], [plan_case(rec_a)])
    packages.append(pkg); claims_by_package[pkg] = []; runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = [rec_a]; planned_by_package[pkg] = 1

    # D3 - rejection is not the declared one
    pkg = "S-pos-rejectstage"
    cid = f"cas.{pkg}.reject.0001"
    rec_a = case(cid, pkg, "reject", "reject",
                 [step("CREATE TABLE t (b INT)", {}, "define", errno=1064, message="syntax",
                       error_kind="database", verdict="mismatch", step_id=f"{cid}.s01"),
                  step("INSERT INTO t VALUES (1),(1)", {"error_class": "duplicate_key"},
                       "write", verdict="mismatch", step_id=f"{cid}.s02")],
                 "as_expected", "rejected", "目标步骤按预期被拒绝",
                 verif=verification(True, "behavior", [2],
                                    reject={"target_step": 2, "expected_errno": "duplicate_key",
                                            "actual_errno": None, "ok": True}))
    cid_b = f"cas.{pkg}.reject.0002"
    rec_b = case(cid_b, pkg, "reject", "reject",
                 [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                       step_id=f"{cid_b}.s01"),
                  step("INSERT INTO t VALUES (1)", {}, "write", errno=1062,
                       error_kind="database", verdict="match", step_id=f"{cid_b}.s02"),
                  step("SELECT COUNT(*) FROM t", {"error_class": "duplicate_key"}, "read",
                       errno=1062, error_kind="database", verdict="match", step_id=f"{cid_b}.s03")],
                 "as_expected", "rejected", "目标步骤按预期被拒绝",
                 verif=verification(True, "behavior", [3],
                                    reject={"target_step": 3, "expected_errno": "duplicate_key",
                                            "actual_errno": 1062, "ok": True}))
    cid_c = f"cas.{pkg}.reject.0003"
    rec_c = case(cid_c, pkg, "reject", "reject",
                 [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                       step_id=f"{cid_c}.s01"),
                  step("INSERT INTO t VALUES (1)", {"error_class": "duplicate_key"}, "write",
                       errno=1048, error_kind="database", verdict="match", step_id=f"{cid_c}.s02")],
                 "as_expected", "rejected", "目标步骤按预期被拒绝",
                 verif=verification(True, "behavior", [2],
                                    reject={"target_step": 2, "expected_errno": "duplicate_key",
                                            "actual_errno": 1048, "ok": True}))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    write_package(POS, pkg, [(run_id, "2026-01-01T00:00:00Z", [rec_a, rec_b, rec_c])],
                 [plan_case(rec_a, reject_step=2), plan_case(rec_b, reject_step=3),
                  plan_case(rec_c, reject_step=2)])
    packages.append(pkg); claims_by_package[pkg] = []; runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = [rec_a, rec_b, rec_c]; planned_by_package[pkg] = 3

    # D4 - constraint claimed effective without any verified rejection
    pkg = "S-pos-constraint"
    cid = f"cas.{pkg}.unique.0001"
    rec_a = case(cid, pkg, "unique", "success",
                 [step("CREATE TABLE t (b INT, UNIQUE KEY u(b))", {}, "define", verdict="match",
                       step_id=f"{cid}.s01")],
                 "as_expected", "success", "", verif=verification(True, "declaration", [1]))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    write_package(POS, pkg, [(run_id, "2026-01-01T00:00:00Z", [rec_a])], [plan_case(rec_a)])
    clm = claim(f"clm.{pkg}.unique-enforced", pkg,
                "UNIQUE 唯一索引在 8.0.22 上生效：插入重复值被拒绝（1062），约束起作用。",
                "verified", [evidence_ref(pkg, run_id, [cid])],
                conditions={"type": "INT", "context": "context-index-unique"})
    clm["_run_id"] = run_id
    write_claims(POS, pkg, run_id, [clm])
    packages.append(pkg); claims_by_package[pkg] = [clm]; runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = [rec_a]; planned_by_package[pkg] = 1

    # D5 - trigger read-back disagrees with the expectation
    pkg = "S-pos-trigger"
    cid = f"cas.{pkg}.trigger.0001"
    rec_a = case(cid, pkg, "trigger", "success",
                 [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                       step_id=f"{cid}.s01"),
                  step("CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b",
                       {}, "define", verdict="match", step_id=f"{cid}.s02"),
                  step("INSERT INTO t(b) VALUES (-128)", {}, "write", verdict="match",
                       step_id=f"{cid}.s03"),
                  step("SELECT @seen", {"rows": [[{"t": "int", "v": -128}]]}, "read",
                       rows=[[{"t": "int", "v": 127}]], verdict="match", step_id=f"{cid}.s04")],
                 "as_expected", "success", "", verif=verification(True, "behavior", [1, 2, 3, 4]))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    write_package(POS, pkg, [(run_id, "2026-01-01T00:00:00Z", [rec_a])], [plan_case(rec_a)])
    packages.append(pkg); claims_by_package[pkg] = []; runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = [rec_a]; planned_by_package[pkg] = 1

    # D6 - claim cites unrelated cases
    pkg = "S-pos-unrelated"
    cid = f"cas.{pkg}.context-foreign-key.0001"
    rec_a = case(cid, pkg, "context-foreign-key", "success",
                 [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                       step_id=f"{cid}.s01")],
                 "as_expected", "success", "", verif=verification(True, "declaration", [1]))
    cid_ctx = f"cas.{pkg}.context-trigger-new-old.0002"
    rec_ctx = case(cid_ctx, pkg, "context-trigger-new-old", "success",
                   [step("CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b",
                         {}, "define", verdict="match", step_id=f"{cid_ctx}.s01")],
                   "as_expected", "success", "", verif=verification(True, "declaration", [1]))
    cid_val = f"cas.{pkg}.value.0003"
    rec_val = case(cid_val, pkg, "value", "success",
                   [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                         step_id=f"{cid_val}.s01"),
                    step("SELECT b FROM t", {"rows": [[{"t": "int", "v": 1}]]}, "read",
                         rows=[[{"t": "int", "v": 1}]], verdict="match", step_id=f"{cid_val}.s02")],
                   "as_expected", "success", "", verif=verification(True, "behavior", [1, 2]))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    other_pkg = "S-pos-unrelated-other"
    other_cid = f"cas.{other_pkg}.context-trigger-new-old.0001"
    rec_other = case(other_cid, other_pkg, "context-trigger-new-old", "success",
                     [step("CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b",
                           {}, "define", verdict="match", step_id=f"{other_cid}.s01")],
                     "as_expected", "success", "", verif=verification(True, "declaration", [1]))
    other_run = f"run.{other_pkg}.{RUN_STAMP}.syn1"
    write_package(POS, pkg, [(run_id, "2026-01-01T00:00:00Z", [rec_a, rec_ctx, rec_val])],
                  [plan_case(rec_a), plan_case(rec_ctx), plan_case(rec_val)])
    write_package(POS, other_pkg, [(other_run, "2026-01-01T00:00:00Z", [rec_other])],
                  [plan_case(rec_other)])
    clm = claim(f"clm.{pkg}.foreign-key", pkg,
                "INT 列在 context-foreign-key 外键上下文中被接受。", "verified",
                [evidence_ref(pkg, run_id, [cid, cid_ctx]),
                 evidence_ref(other_pkg, other_run, [other_cid])],
                conditions={"type": "INT", "context": "context-foreign-key"})
    clm["_run_id"] = run_id
    wrong_subject = claim(f"clm.{pkg}.wrong-subject", pkg,
                          "GEOMETRY 列在 ST_GeomType 下返回类型名，排序规则为 utf8mb4_0900_ai_ci。",
                          "verified", [evidence_ref(pkg, run_id, [cid_val])],
                          conditions={"type": "GEOMETRY", "function": "ST_GeomType",
                                      "collation": "utf8mb4_0900_ai_ci"})
    wrong_subject["_run_id"] = run_id
    write_claims(POS, pkg, run_id, [clm, wrong_subject])
    packages.append(pkg); claims_by_package[pkg] = [clm, wrong_subject]
    runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = [rec_a, rec_ctx, rec_val]; planned_by_package[pkg] = 3
    packages.append(other_pkg); claims_by_package[other_pkg] = []
    runs_by_package[other_pkg] = [other_run]
    records_by_package[other_pkg] = [rec_other]; planned_by_package[other_pkg] = 1

    # D7 - broken evidence references
    pkg = "S-pos-brokenref"
    cid = f"cas.{pkg}.value.0001"
    rec_a = case(cid, pkg, "value", "success",
                 [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                       step_id=f"{cid}.s01"),
                  step("SELECT b FROM t", {"rows": [[{"t": "int", "v": 1}]]}, "read",
                       rows=[[{"t": "int", "v": 1}]], verdict="match", step_id=f"{cid}.s02")],
                 "as_expected", "success", "", verif=verification(True, "behavior", [1, 2]))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    write_package(POS, pkg, [(run_id, "2026-01-01T00:00:00Z", [rec_a])], [plan_case(rec_a)])
    ref = evidence_ref(pkg, run_id, [cid, f"cas.{pkg}.value.9999"])
    ref["step_ids"] = [f"{cid}.s09"]
    clm = claim(f"clm.{pkg}.value", pkg, "INT 列写入 1 后回读为 1。", "verified", [ref],
                conditions={"type": "INT", "value": "1"})
    clm["_run_id"] = run_id
    missing_run_claim = claim(f"clm.{pkg}.missing-run", pkg, "INT 列写入 2 后回读为 2。",
                              "verified",
                              [evidence_ref(pkg, f"run.{pkg}.{RUN_STAMP}.gone", [cid])],
                              conditions={"type": "INT", "value": "2"})
    missing_run_claim["_run_id"] = run_id
    write_claims(POS, pkg, run_id, [clm, missing_run_claim])
    packages.append(pkg); claims_by_package[pkg] = [clm, missing_run_claim]
    runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = [rec_a]; planned_by_package[pkg] = 1

    # D8 - another version leaked in
    pkg = "S-pos-version"
    cid = f"cas.{pkg}.value.0001"
    rec_a = case(cid, pkg, "value", "success",
                 [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                       step_id=f"{cid}.s01")],
                 "as_expected", "success", "", verif=verification(True, "declaration", [1]))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    write_package(POS, pkg, [(run_id, "2026-01-01T00:00:00Z", [rec_a])], [plan_case(rec_a)])
    foreign_run = f"run.{pkg}.{RUN_STAMP}.old845"
    foreign_record = dict(rec_a, case_id=f"cas.{pkg}.value.0002")
    write_package(POS, pkg, [], [plan_case(rec_a)],
                  extra_runs=[(foreign_run, "2026-01-01T00:00:01Z", [foreign_record])])
    directory = POS / "evidence" / "mysql-8.0.22" / pkg / foreign_run
    env = json.loads((directory / "environment.json").read_text(encoding="utf-8"))
    env["server"]["VERSION()"] = "8.0.45"
    env["build"]["mysqld_sha256"] = "0" * 64
    dump(directory / "environment.json", env)
    clm = claim(f"clm.{pkg}.value", pkg, "INT 列的声明在 8.0.22 上被接受。", "verified",
                [evidence_ref(pkg, run_id, [cid])],
                scope={"target": "8.0.45", "version": "8.0.45",
                       "version_comment": "MySQL Community Server - GPL",
                       "mysqld_sha256": "0" * 64, "host_platform": "synthetic-fixture"})
    clm["_run_id"] = run_id
    foreign_claim = claim(f"clm.{pkg}.foreign-evidence", pkg,
                          "INT 列在历史快照上被接受。", "verified",
                          [{"package": pkg, "run_id": f"run.{pkg}.{RUN_STAMP}.old845",
                            "case_ids": [f"cas.{pkg}.value.0002"], "case_count": 1,
                            "terminal_states": ["as_expected"],
                            "source": "evidence/mysql-8.0.45"}],
                          conditions={"type": "INT", "source": "mysql-8.0.45"})
    foreign_claim["_run_id"] = run_id
    write_claims(POS, pkg, run_id, [clm, foreign_claim])
    packages.append(pkg); claims_by_package[pkg] = [clm, foreign_claim]
    runs_by_package[pkg] = [run_id, foreign_run]
    records_by_package[pkg] = [rec_a]; planned_by_package[pkg] = 1

    # D10 - claim cites a superseded run whose state changed
    pkg = "S-pos-stale"
    cid = f"cas.{pkg}.value.0001"
    old_record = case(cid, pkg, "value", "success",
                      [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                            step_id=f"{cid}.s01"),
                       step("SELECT b FROM t", {"rows": [[{"t": "int", "v": 1}]]}, "read",
                            rows=[[{"t": "int", "v": 1}]], verdict="match", step_id=f"{cid}.s02")],
                      "as_expected", "success", "", verif=verification(True, "behavior", [1, 2]))
    new_record = case(cid, pkg, "value", "success",
                      [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                            step_id=f"{cid}.s01"),
                       step("SELECT b FROM t", None, "read", verdict="observed",
                            rows=[[{"t": "int", "v": 1}]], step_id=f"{cid}.s02")],
                      "observed", "success", "主步骤没有独立判据，仅记录实际表现",
                      verif=verification(False, "none", []))
    old_run = f"run.{pkg}.{RUN_STAMP}.old"
    new_run = f"run.{pkg}.{RUN_STAMP}.new"
    write_package(POS, pkg, [(old_run, "2026-01-01T00:00:00Z", [old_record]),
                             (new_run, "2026-01-01T00:05:00Z", [new_record])],
                  [plan_case(old_record)])
    clm = claim(f"clm.{pkg}.value", pkg, "INT 列写入 1 后回读为 1。", "verified",
                [evidence_ref(pkg, old_run, [cid])], conditions={"type": "INT", "value": "1"})
    clm["_run_id"] = old_run
    write_claims(POS, pkg, old_run, [clm])
    packages.append(pkg); claims_by_package[pkg] = [clm]
    runs_by_package[pkg] = [old_run, new_run]
    records_by_package[pkg] = [new_record]; planned_by_package[pkg] = 1

    # a package that was planned but never executed (gaps must report it)
    pkg = "S-pos-planned-only"
    plan_records = [case(f"cas.{pkg}.value.{i:04d}", pkg, "value", "success",
                         [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                               step_id=f"cas.{pkg}.value.{i:04d}.s01")],
                         "as_expected", "success", "")
                    for i in (1, 2)]
    write_package(POS, pkg, [], [plan_case(r) for r in plan_records])
    packages.append(pkg); claims_by_package[pkg] = []; runs_by_package[pkg] = []
    records_by_package[pkg] = []; planned_by_package[pkg] = 2

    # D14 - 分歧用例必须定位到目标步骤（fix-03 任务 02 的 7 类合成验收）
    pkg = "S-pos-conflict-target"
    target_decl = {
        "step": 2,
        "phase": "define",
        "outcome": "rejected",
        "errno": 1362,
        # fix-04 A03：目标步骤必须带 SQL 锚点，防止「目标步骤选错」无法发现
        "sql_contains": "CREATE TRIGGER tr AFTER INSERT ON t",
        "state_checks": [{"step": 3, "phase": "observe",
                          "expected": {"rows": [[{"t": "int", "v": 0}]]}}],
    }
    define_sql = "CREATE TABLE t (b BINARY(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC"
    trigger_sql = "CREATE TRIGGER tr AFTER INSERT ON t FOR EACH ROW SET NEW.b = X'41424344'"
    observe_sql = ("SELECT COUNT(*) FROM information_schema.TRIGGERS "
                   "WHERE TRIGGER_SCHEMA = DATABASE() AND TRIGGER_NAME = 'tr'")
    observe_expected = {"rows": [[{"t": "int", "v": 0}]]}
    observe_rows = [[{"t": "int", "v": 0}]]

    def conflict_steps(cid, target_errno=0, target_phase="define", target_skipped=False,
                       state_ok=True, extra=None):
        steps = [step(define_sql, {}, "define", verdict="match", step_id=f"{cid}.s01")]
        target = step(trigger_sql, None, target_phase, errno=target_errno,
                      error_kind="database" if target_errno else "none",
                      message="Updating of NEW row is not allowed in after trigger"
                              if target_errno else None,
                      verdict="observed", step_id=f"{cid}.s02")
        if target_skipped:
            target = step(trigger_sql, None, target_phase, errno=None, verdict="skipped",
                          skipped=True, skip_reason="依赖步骤 [2] 未成功，跳过本步骤",
                          step_id=f"{cid}.s02")
        steps.append(target)
        state_step = step(observe_sql, observe_expected if state_ok else None, "observe",
                          rows=observe_rows if state_ok else None,
                          verdict="match" if state_ok else "observed", step_id=f"{cid}.s03")
        if target_skipped:
            state_step = step(observe_sql, observe_expected, "observe", errno=None,
                              verdict="skipped", skipped=True,
                              skip_reason="依赖步骤 [2] 未成功，跳过本步骤", step_id=f"{cid}.s03")
        steps.append(state_step)
        if extra:
            steps.append(extra)
        return steps

    # 1. 错误步骤不是目标：目标步骤没有报错，别处的 1064 让整例看起来“被拒绝”
    cid1 = f"cas.{pkg}.unrelated-error.0001"
    rec1 = case(cid1, pkg, "unrelated-error", "conflict",
                conflict_steps(cid1, extra=step(
                    "INSERT INTO t(b) VALUES (X'4142", None, "write", errno=1064,
                    error_kind="database", message="You have an error in your SQL syntax",
                    verdict="observed", step_id=f"{cid1}.s04")),
                "as_expected", "rejected",
                "整例出现过错误，按 conflict_expect 记为通过（判定器缺陷样例）",
                verif=verification(True, "declaration", [1]))
    # 2. 目标步骤错误号不符
    cid2 = f"cas.{pkg}.target-errno.0002"
    rec2 = case(cid2, pkg, "target-errno", "conflict",
                conflict_steps(cid2, target_errno=1076), "as_expected", "rejected",
                "目标步骤报错，整例 outcome 与 conflict_expect 一致（判定器缺陷样例）",
                verif=verification(True, "declaration", [1]))
    # 3. 同错误号但错阶段
    cid3 = f"cas.{pkg}.target-phase.0003"
    rec3 = case(cid3, pkg, "target-phase", "conflict",
                conflict_steps(cid3, target_errno=1362, target_phase="write"),
                "as_expected", "rejected",
                "错误号相符但报错步骤的阶段与声明不符（判定器缺陷样例）",
                verif=verification(True, "declaration", [1]))
    # 4. 目标被跳过
    cid4 = f"cas.{pkg}.target-skipped.0004"
    rec4 = case(cid4, pkg, "target-skipped", "conflict",
                conflict_steps(cid4, target_skipped=True), "as_expected", "success",
                "目标步骤被跳过却被记为通过（判定器缺陷样例）",
                verif=verification(True, "declaration", [1]))
    # 6. 预期拒绝但实际成功
    cid5 = f"cas.{pkg}.reject-but-success.0005"
    rec5 = case(cid5, pkg, "reject-but-success", "conflict",
                conflict_steps(cid5), "as_expected", "success",
                "目标步骤成功却按 rejected 记为通过（判定器缺陷样例）",
                verif=verification(True, "declaration", [1]))
    # 7. 环境断连：必须与分歧分开，记为环境错误
    cid6 = f"cas.{pkg}.environment.0006"
    rec6 = case(cid6, pkg, "environment", "conflict",
                [step(define_sql, {}, "define", verdict="match", step_id=f"{cid6}.s01"),
                 step(trigger_sql, None, "define", errno=2013, error_kind="environment",
                      message="Lost connection to MySQL server during query",
                      verdict="observed", step_id=f"{cid6}.s02"),
                 step(observe_sql, observe_expected, "observe", errno=None, verdict="skipped",
                      skipped=True, skip_reason="连接已断开，跳过本步骤", step_id=f"{cid6}.s03")],
                "conflict", "rejected", "连接断开被误记为分歧（判定器缺陷样例）",
                verif=verification(True, "declaration", [1]))

    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    records = [rec1, rec2, rec3, rec4, rec5, rec6]
    write_package(POS, pkg, [(run_id, "2026-01-01T00:00:00Z", records)],
                  [plan_case(r, conflict_expect={"outcome": "rejected"},
                             conflict_target=target_decl,
                             conflict_basis="手册称 AFTER 触发器中对 NEW 赋值无效")
                   for r in records])
    packages.append(pkg); claims_by_package[pkg] = []; runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = records; planned_by_package[pkg] = len(records)

    # D15 - 零警告与零诊断必须分开（fix-03 任务 05）
    pkg = "S-pos-diagnostics"
    cid_a = f"cas.{pkg}.zero-diagnostics-claim.0001"
    rec_a = case(cid_a, pkg, "zero-diagnostics-claim", "success",
                 [step("DROP TABLE IF EXISTS t", {"warnings": []}, "define",
                       diagnostics=[["Note", 1051, "Unknown table 'kb_run.t'"]],
                       verdict="match", step_id=f"{cid_a}.s01")],
                 "as_expected", "success", "", verif=verification(True, "declaration", [1]))
    cid_b = f"cas.{pkg}.invalid-evidence.0002"
    rec_b = case(cid_b, pkg, "invalid-evidence", "success",
                 [step("SELECT 1", {"diagnostics_empty": True}, "read",
                       verdict="match", step_id=f"{cid_b}.s01",
                       extra={"diagnostics_count": None,
                              "diagnostics_error": "SHOW COUNT(*) WARNINGS 未返回计数"})],
                 "as_expected", "success", "", verif=verification(True, "declaration", [1]))
    cid_c = f"cas.{pkg}.zero-warnings-claim.0003"
    rec_c = case(cid_c, pkg, "zero-warnings-claim", "success",
                 [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                       step_id=f"{cid_c}.s01")],
                 "as_expected", "success", "", verif=verification(True, "declaration", [1]))
    cid_d = f"cas.{pkg}.empty-subset.0004"
    rec_d = case(cid_d, pkg, "empty-subset", "success",
                 [step("DROP TABLE IF EXISTS t", {"diagnostic_codes": []}, "define",
                       diagnostics=[["Note", 1051, "Unknown table 'kb_run.t'"]],
                       verdict="match", step_id=f"{cid_d}.s01")],
                 "as_expected", "success", "", verif=verification(True, "declaration", [1]))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    records = [rec_a, rec_b, rec_c, rec_d]
    write_package(POS, pkg, [(run_id, "2026-01-01T00:00:00Z", records)],
                  [plan_case(r) for r in records])
    clm_diag = claim(f"clm.{pkg}.zero-diagnostics", pkg,
                     "DROP TABLE IF EXISTS 对不存在的表不产生任何诊断。", "verified",
                     [evidence_ref(pkg, run_id, [cid_a])],
                     conditions={"statement": "DROP TABLE IF EXISTS"})
    clm_diag["_run_id"] = run_id
    clm_warn = claim(f"clm.{pkg}.zero-warnings", pkg,
                     "CREATE TABLE 语句没有警告。", "verified",
                     [evidence_ref(pkg, run_id, [cid_c])],
                     conditions={"statement": "CREATE TABLE"})
    clm_warn["_run_id"] = run_id
    write_claims(POS, pkg, run_id, [clm_diag, clm_warn])
    packages.append(pkg); claims_by_package[pkg] = [clm_diag, clm_warn]
    runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = records; planned_by_package[pkg] = len(records)

    # D16 / D7 - 证据用途分桶（fix-03 任务 06：steps/1 + use/1 契约）
    pkg = "S-pos-evidence-use"
    cid_skipped = f"cas.{pkg}.skipped-target.0001"
    rec_skipped = case(cid_skipped, pkg, "skipped-target", "success",
                       [step("CREATE TABLE t (b BINARY(4))", {}, "define", verdict="match",
                             step_id=f"{cid_skipped}.s01"),
                        step("INSERT INTO t(b) VALUES (X'41')", None, "write", errno=None,
                             verdict="skipped", skipped=True,
                             skip_reason="依赖步骤 [2] 未成功，跳过本步骤",
                             step_id=f"{cid_skipped}.s02"),
                        step("SELECT HEX(b) FROM t", None, "read", errno=None, verdict="skipped",
                             skipped=True, skip_reason="依赖步骤 [2] 未成功，跳过本步骤",
                             step_id=f"{cid_skipped}.s03")],
                       "not_run", "success", "目标动作被跳过，没有任何执行结果",
                       verif=verification(False, "none", []))
    cid_contradict = f"cas.{pkg}.contradict.0002"
    rec_contradict = case(cid_contradict, pkg, "contradict", "success",
                          [step("CREATE TABLE t (b BINARY(4))", {}, "define", verdict="match",
                                step_id=f"{cid_contradict}.s01"),
                           step("INSERT INTO t(b) VALUES (X'41')", {}, "write", verdict="match",
                                step_id=f"{cid_contradict}.s02"),
                           step("SELECT HEX(b) FROM t", {"rows": [[{"t": "str", "v": "41"}]]},
                                "read", rows=[[{"t": "str", "v": "41000000"}]],
                                verdict="mismatch", step_id=f"{cid_contradict}.s03")],
                          "mismatch", "success", "回读与预期不符",
                          verif=verification(True, "behavior", [1, 2, 3]))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    records = [rec_skipped, rec_contradict]
    write_package(POS, pkg, [(run_id, "2026-01-01T00:00:00Z", records)],
                  [plan_case(r) for r in records])

    # (1) observed 结论被引用的步骤全部未执行
    clm_all_skipped = bucket_claim(
        f"clm.{pkg}.observed-all-skipped", pkg,
        "写入 X'41' 后 HEX(b) 回读为 41。", "observed", run_id,
        conditions={"type": "BINARY(4)"},
        skipped_evidence=[step_ref(pkg, run_id, rec_skipped, f"{cid_skipped}.s02", "observe"),
                          step_ref(pkg, run_id, rec_skipped, f"{cid_skipped}.s03", "observe")])
    # (2) verified 结论引用了未解释的反证步骤（发布器已降级，检测器必须独立发现）
    clm_contradict = bucket_claim(
        f"clm.{pkg}.verified-contradiction", pkg,
        "BINARY(4) 列写入 X'41' 后 HEX(b) 回读为 41。", "verified", run_id,
        conditions={"type": "BINARY(4)"},
        evidence=[step_ref(pkg, run_id, rec_contradict, f"{cid_contradict}.s01", "support")],
        contrary_evidence=[step_ref(
            pkg, run_id, rec_contradict, f"{cid_contradict}.s03", "contradict",
            severity="contradiction",
            reason="声明为反证步骤（use=contradict）：实测与手册/结论方向相反")])
    # (3) 新分桶引用了不存在的 step_id
    missing_step = step_ref(pkg, run_id, rec_skipped, f"{cid_skipped}.s01", "recheck")
    missing_step["step_id"] = f"{cid_skipped}.s09"
    missing_step["selector"]["step"]["step"] = "s09"
    clm_missing_step = bucket_claim(
        f"clm.{pkg}.recheck-missing-step", pkg,
        "BINARY(4) 列建表后回查 HEX(b)。", "observed", run_id,
        conditions={"type": "BINARY(4)"},
        recheck_evidence=[missing_step])
    # (4) 未执行的步骤被放进“已执行”的分桶（分桶与执行状态矛盾）
    clm_execution = bucket_claim(
        f"clm.{pkg}.skipped-in-observed-bucket", pkg,
        "BINARY(4) 列写入 X'41' 成功。", "observed", run_id,
        conditions={"type": "BINARY(4)"},
        observed_evidence=[step_ref(pkg, run_id, rec_skipped, f"{cid_skipped}.s02", "observe")])
    # (5) 引用写明的元数据与封存记录不一致
    wrong_phase = step_ref(pkg, run_id, rec_contradict, f"{cid_contradict}.s01", "support")
    wrong_phase["phase"] = "write"
    clm_metadata = bucket_claim(
        f"clm.{pkg}.metadata-mismatch", pkg,
        "BINARY(4) 列声明被接受。", "observed", run_id,
        conditions={"type": "BINARY(4)"},
        evidence=[wrong_phase])
    # (6) use/1 发布件声称 verified，却没有任何 use=support 的步骤级证据
    clm_no_support = bucket_claim(
        f"clm.{pkg}.verified-without-support", pkg,
        "BINARY(4) 列声明被接受。", "verified", run_id,
        conditions={"type": "BINARY(4)"},
        observed_evidence=[step_ref(pkg, run_id, rec_contradict, f"{cid_contradict}.s01",
                                    "observe")])
    # (7) evidence_uses 计数与分桶条数不一致
    clm_bad_counts = bucket_claim(
        f"clm.{pkg}.evidence-uses-mismatch", pkg,
        "BINARY(4) 列声明被接受。", "observed", run_id,
        conditions={"type": "BINARY(4)"},
        evidence=[step_ref(pkg, run_id, rec_contradict, f"{cid_contradict}.s01", "support")],
        evidence_uses={"support": 5, "observe": 0, "prepare": 0, "recheck": 0,
                       "contradict": 0, "skipped": 0})
    # (8) verified 结论引用了未执行（skipped）的步骤
    clm_verified_skipped = bucket_claim(
        f"clm.{pkg}.verified-cites-skipped", pkg,
        "BINARY(4) 列写入 X'41' 后 HEX(b) 回读为 41。", "verified", run_id,
        conditions={"type": "BINARY(4)"},
        evidence=[step_ref(pkg, run_id, rec_contradict, f"{cid_contradict}.s01", "support")],
        skipped_evidence=[step_ref(pkg, run_id, rec_skipped, f"{cid_skipped}.s02", "support")])
    pos_use_claims = [clm_all_skipped, clm_contradict, clm_missing_step, clm_execution,
                      clm_metadata, clm_no_support, clm_bad_counts, clm_verified_skipped]
    write_claims(POS, pkg, run_id, pos_use_claims)
    packages.append(pkg); claims_by_package[pkg] = pos_use_claims
    runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = records; planned_by_package[pkg] = len(records)

    knowledge_tree(POS, packages, claims_by_package, runs_by_package, records_by_package,
                   planned_by_package, broken=True)
    declare(POS, "正例：每个包对应一类必须被 checks.semantic 报出的问题")


# ------------------------------------------------------------------- neg samples
def build_neg():
    if NEG.exists():
        shutil.rmtree(NEG)
    packages, claims_by_package, runs_by_package = [], {}, {}
    records_by_package, planned_by_package = {}, {}

    pkg = "S-neg-declaration"
    cid = f"cas.{pkg}.declaration.0001"
    rec = case(cid, pkg, "declaration", "success",
               [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                     step_id=f"{cid}.s01"),
                step("SELECT DATA_TYPE FROM information_schema.COLUMNS WHERE TABLE_NAME='t'",
                     {"rows": [[{"t": "str", "v": "int"}]]}, "read",
                     rows=[[{"t": "str", "v": "int"}]], verdict="match", step_id=f"{cid}.s02")],
               "as_expected", "success", "", verif=verification(True, "behavior", [1, 2]))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    write_package(NEG, pkg, [(run_id, "2026-01-01T00:00:00Z", [rec])], [plan_case(rec)])
    clm = claim(f"clm.{pkg}.declaration", pkg, "INT 列声明后 DATA_TYPE 为 int。", "verified",
                [evidence_ref(pkg, run_id, [cid])], conditions={"type": "INT"})
    clm["_run_id"] = run_id
    write_claims(NEG, pkg, run_id, [clm])
    packages.append(pkg); claims_by_package[pkg] = [clm]; runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = [rec]; planned_by_package[pkg] = 1

    pkg = "S-neg-reject"
    cid = f"cas.{pkg}.context-index-unique.0001"
    rec = case(cid, pkg, "context-index-unique", "reject",
               [step("CREATE TABLE t (b INT, UNIQUE KEY u(b))", {}, "define", verdict="match",
                     step_id=f"{cid}.s01"),
                step("INSERT INTO t VALUES (1),(1)", {"error_class": "duplicate_key"}, "write",
                     errno=1062, error_kind="database", verdict="match", step_id=f"{cid}.s02")],
               "as_expected", "rejected", "目标步骤按预期被拒绝（errno=1062）",
               verif=verification(True, "behavior", [2],
                                  reject={"target_step": 2, "expected_errno": "duplicate_key",
                                          "actual_errno": 1062, "ok": True}))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    write_package(NEG, pkg, [(run_id, "2026-01-01T00:00:00Z", [rec])],
                  [plan_case(rec, reject_step=2)])
    clm = claim(f"clm.{pkg}.unique-enforced", pkg,
                "UNIQUE 唯一索引生效：插入重复值被拒绝（1062）。", "verified",
                [evidence_ref(pkg, run_id, [cid])],
                conditions={"type": "INT", "context": "context-index-unique"})
    clm["_run_id"] = run_id
    write_claims(NEG, pkg, run_id, [clm])
    packages.append(pkg); claims_by_package[pkg] = [clm]; runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = [rec]; planned_by_package[pkg] = 1

    pkg = "S-neg-trigger"
    cid = f"cas.{pkg}.trigger.0001"
    rec = case(cid, pkg, "trigger", "success",
               [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                     step_id=f"{cid}.s01"),
                step("CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b",
                     {}, "define", verdict="match", step_id=f"{cid}.s02"),
                step("INSERT INTO t(b) VALUES (-128)", {}, "write", verdict="match",
                     step_id=f"{cid}.s03"),
                step("SELECT @seen", {"rows": [[{"t": "int", "v": -128}]]}, "read",
                     rows=[[{"t": "int", "v": -128}]], verdict="match", step_id=f"{cid}.s04")],
               "as_expected", "success", "", verif=verification(True, "behavior", [1, 2, 3, 4]))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    write_package(NEG, pkg, [(run_id, "2026-01-01T00:00:00Z", [rec])], [plan_case(rec)])
    packages.append(pkg); claims_by_package[pkg] = []; runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = [rec]; planned_by_package[pkg] = 1

    pkg = "S-neg-mismatch"
    cid = f"cas.{pkg}.value.0001"
    rec = case(cid, pkg, "value", "success",
               [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                     step_id=f"{cid}.s01"),
                step("SELECT b FROM t", {"rows": [[{"t": "int", "v": 1}]]}, "read",
                     rows=[[{"t": "int", "v": 2}]], verdict="mismatch", step_id=f"{cid}.s02")],
               "mismatch", "success", "回读与预期不符",
               verif=verification(True, "behavior", [1, 2]))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    write_package(NEG, pkg, [(run_id, "2026-01-01T00:00:00Z", [rec])], [plan_case(rec)])
    packages.append(pkg); claims_by_package[pkg] = []; runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = [rec]; planned_by_package[pkg] = 1

    # D1 negative samples: a declaration-level case with only {} and a behavior
    # case whose write step is {} but whose observation step asserts rows are
    # both legitimate and must not be reported as violations.
    pkg = "S-neg-criterion-scope"
    cid_decl = f"cas.{pkg}.context-index-plain.0001"
    rec_decl = case(cid_decl, pkg, "context-index-plain", "success",
                    [step("CREATE TABLE t (b INT, KEY i(b))", {}, "define", verdict="match",
                          step_id=f"{cid_decl}.s01")],
                    "as_expected", "success", "",
                    verif=verification(True, "declaration", [1]))
    cid_beh = f"cas.{pkg}.context-generated-virtual-target.0002"
    rec_beh = case(cid_beh, pkg, "context-generated-virtual-target", "success",
                   [step("CREATE TABLE t (b VARBINARY(4), g BINARY(4) AS (b) VIRTUAL)",
                         {}, "define", verdict="match", step_id=f"{cid_beh}.s01"),
                    step("INSERT INTO t(b) VALUES (X'41')", {}, "write", verdict="match",
                         step_id=f"{cid_beh}.s02"),
                    step("SELECT COLUMN_NAME FROM information_schema.COLUMNS "
                         "WHERE TABLE_NAME='t' AND COLUMN_NAME='g'",
                         {"rows": [[{"t": "str", "v": "g"}]]}, "read",
                         rows=[[{"t": "str", "v": "g"}]], verdict="match", step_id=f"{cid_beh}.s03")],
                   "as_expected", "success", "",
                   verif=verification(True, "behavior", [1, 2, 3]))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    write_package(NEG, pkg, [(run_id, "2026-01-01T00:00:00Z", [rec_decl, rec_beh])],
                  [plan_case(rec_decl), plan_case(rec_beh)])
    clm_scope = claim(f"clm.{pkg}.declaration-and-observation", pkg,
                      "INT 列可声明普通索引；VIRTUAL 生成列 g 在 information_schema 中可见。",
                      "verified", [evidence_ref(pkg, run_id, [cid_decl, cid_beh])],
                      conditions={"type": "INT", "declared": "KEY i(b)"})
    clm_scope["_run_id"] = run_id
    write_claims(NEG, pkg, run_id, [clm_scope])
    packages.append(pkg); claims_by_package[pkg] = [clm_scope]; runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = [rec_decl, rec_beh]; planned_by_package[pkg] = 2

    pkg = "S-neg-planned-only"
    plan_records = [case(f"cas.{pkg}.value.{i:04d}", pkg, "value", "success",
                         [step("CREATE TABLE t (b INT)", {}, "define", verdict="match",
                               step_id=f"cas.{pkg}.value.{i:04d}.s01")],
                         "as_expected", "success", "")
                    for i in (1, 2)]
    write_package(NEG, pkg, [], [plan_case(r) for r in plan_records])
    packages.append(pkg); claims_by_package[pkg] = []; runs_by_package[pkg] = []
    records_by_package[pkg] = []; planned_by_package[pkg] = 2

    # D14 反例：目标步骤精确匹配的通过样例，以及旧档案的分歧样例
    pkg = "S-neg-conflict-target"
    target_decl = {
        "step": 2,
        "phase": "define",
        "outcome": "rejected",
        "errno": 1362,
        # fix-04 A03：目标步骤必须带 SQL 锚点，防止「目标步骤选错」无法发现
        "sql_contains": "CREATE TRIGGER tr AFTER INSERT ON t",
        "state_checks": [{"step": 3, "phase": "observe",
                          "expected": {"rows": [[{"t": "int", "v": 0}]]}}],
    }
    define_sql = "CREATE TABLE t (b BINARY(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC"
    trigger_sql = "CREATE TRIGGER tr AFTER INSERT ON t FOR EACH ROW SET NEW.b = X'41424344'"
    observe_sql = ("SELECT COUNT(*) FROM information_schema.TRIGGERS "
                   "WHERE TRIGGER_SCHEMA = DATABASE() AND TRIGGER_NAME = 'tr'")
    # 5. 正确拒绝且状态不变
    cid = f"cas.{pkg}.exact-reject.0001"
    rec = case(cid, pkg, "exact-reject", "conflict",
               [step(define_sql, {}, "define", verdict="match", step_id=f"{cid}.s01"),
                step(trigger_sql, None, "define", errno=1362, error_kind="database",
                     message="Updating of NEW row is not allowed in after trigger",
                     verdict="observed", step_id=f"{cid}.s02"),
                step(observe_sql, {"rows": [[{"t": "int", "v": 0}]]}, "observe",
                     rows=[[{"t": "int", "v": 0}]], verdict="match", step_id=f"{cid}.s03")],
               "as_expected", "rejected",
               "目标步骤按声明被拒绝（errno=1362），触发器数量保持 0",
               verif=verification(True, "declaration", [1],
                                  conflict={"target_declared": True, "legacy": False,
                                            "declared": target_decl,
                                            "target_step": f"{cid}.s02",
                                            "declared_phase": "define",
                                            "declared_outcome": "rejected",
                                            "actual_phase": "define", "actual_errno": 1362,
                                            "ok": True, "problems": []}))
    # 旧档案：没有 conflict_target 声明的分歧用例保持 conflict，不得升级
    cid_legacy = f"cas.{pkg}.legacy-conflict.0002"
    rec_legacy = case(cid_legacy, pkg, "legacy-conflict", "conflict",
                      [step(define_sql, {}, "define", verdict="match",
                            step_id=f"{cid_legacy}.s01"),
                       step(trigger_sql, None, "define", errno=1362, error_kind="database",
                            message="Updating of NEW row is not allowed in after trigger",
                            verdict="observed", step_id=f"{cid_legacy}.s02"),
                       step(observe_sql, None, "observe", errno=None, verdict="skipped",
                            skipped=True, skip_reason="依赖步骤 [2] 未成功，跳过本步骤",
                            step_id=f"{cid_legacy}.s03")],
                      "conflict", "rejected", "手册与实测不一致，按分歧登记",
                      verif=verification(True, "declaration", [1],
                                         conflict={"target_declared": False, "legacy": True,
                                                   "declared": None, "target_step": None,
                                                   "ok": False,
                                                   "problems": ["缺少 conflict_target 目标步骤声明，"
                                                                "无法确认被测动作"]}))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    records = [rec, rec_legacy]
    write_package(NEG, pkg, [(run_id, "2026-01-01T00:00:00Z", records)],
                  [plan_case(rec, conflict_expect={"outcome": "rejected"},
                             conflict_target=target_decl,
                             conflict_basis="手册称 AFTER 触发器中对 NEW 赋值无效"),
                   plan_case(rec_legacy, conflict_expect={"outcome": "success"},
                             conflict_basis="手册称 AFTER 触发器中对 NEW 赋值无效",
                             conflict_legacy={"reason": "历史档案：fix-03 之前的分歧记录，"
                                                        "未声明目标步骤，按 legacy 保留"})])
    packages.append(pkg); claims_by_package[pkg] = []; runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = records; planned_by_package[pkg] = len(records)

    # D15 反例：零诊断判据完整有效；warnings=[] 只断言无 Warning 级诊断
    pkg = "S-neg-diagnostics"
    cid_empty = f"cas.{pkg}.diagnostics-empty.0001"
    rec_empty = case(cid_empty, pkg, "diagnostics-empty", "success",
                     [step("CREATE TABLE t (b INT)", {"diagnostics_empty": True}, "define",
                           verdict="match", step_id=f"{cid_empty}.s01")],
                     "as_expected", "success", "",
                     verif=verification(True, "declaration", [1]))
    cid_note = f"cas.{pkg}.warnings-empty-with-note.0002"
    rec_note = case(cid_note, pkg, "warnings-empty-with-note", "success",
                    [step("DROP TABLE IF EXISTS t", {"warnings": []}, "define",
                          diagnostics=[["Note", 1051, "Unknown table 'kb_run.t'"]],
                          verdict="match", step_id=f"{cid_note}.s01")],
                    "as_expected", "success", "",
                    verif=verification(True, "declaration", [1]))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    records = [rec_empty, rec_note]
    write_package(NEG, pkg, [(run_id, "2026-01-01T00:00:00Z", records)],
                  [plan_case(r) for r in records])
    clm_empty = claim(f"clm.{pkg}.zero-diagnostics", pkg,
                      "CREATE TABLE 语句不产生任何诊断。", "verified",
                      [evidence_ref(pkg, run_id, [cid_empty])],
                      conditions={"statement": "CREATE TABLE"})
    clm_empty["_run_id"] = run_id
    clm_note = claim(f"clm.{pkg}.zero-warnings", pkg,
                     "DROP TABLE IF EXISTS 对不存在的表没有警告。", "verified",
                     [evidence_ref(pkg, run_id, [cid_note])],
                     conditions={"statement": "DROP TABLE IF EXISTS"})
    clm_note["_run_id"] = run_id
    write_claims(NEG, pkg, run_id, [clm_empty, clm_note])
    packages.append(pkg); claims_by_package[pkg] = [clm_empty, clm_note]
    runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = records; planned_by_package[pkg] = len(records)

    # D16 / D7 反例：分桶引用正确、存在已执行步骤的 observed / conflict 结论不得误报
    pkg = "S-neg-evidence-use"
    cid_ok = f"cas.{pkg}.observed.0001"
    rec_ok = case(cid_ok, pkg, "observed", "success",
                  [step("CREATE TABLE t (b BINARY(4))", {}, "define", verdict="match",
                        step_id=f"{cid_ok}.s01"),
                   step("INSERT INTO t(b) VALUES (X'41')", {}, "write", verdict="match",
                        step_id=f"{cid_ok}.s02"),
                   step("SELECT HEX(b) FROM t", {"rows": [[{"t": "str", "v": "41"}]]}, "read",
                        rows=[[{"t": "str", "v": "41"}]], verdict="match",
                        step_id=f"{cid_ok}.s03")],
                  "as_expected", "success", "",
                  verif=verification(True, "behavior", [1, 2, 3]))
    cid_skip = f"cas.{pkg}.skipped.0002"
    rec_skip = case(cid_skip, pkg, "skipped", "success",
                    [step("CREATE TABLE t (b BINARY(4))", {}, "define", verdict="match",
                          step_id=f"{cid_skip}.s01"),
                     step("SELECT HEX(b) FROM t", None, "read", errno=None, verdict="skipped",
                          skipped=True, skip_reason="依赖步骤 [2] 未成功，跳过本步骤",
                          step_id=f"{cid_skip}.s02")],
                    "not_run", "success", "目标动作被跳过",
                    verif=verification(False, "none", []))
    cid_conflict = f"cas.{pkg}.conflict.0003"
    rec_conflict = case(cid_conflict, pkg, "conflict", "conflict",
                        [step("CREATE TABLE t (b BINARY(4))", {}, "define", verdict="match",
                              step_id=f"{cid_conflict}.s01"),
                         step("INSERT INTO t(b) VALUES (X'4142')", None, "write", errno=1406,
                              error_kind="database", message="Data too long for column 'b'",
                              verdict="observed", step_id=f"{cid_conflict}.s02")],
                        "conflict", "rejected", "手册与实测不一致，按分歧登记",
                        verif=verification(True, "behavior", [1],
                                           conflict={"target_declared": False, "legacy": True,
                                                     "declared": None, "target_step": None,
                                                     "ok": False,
                                                     "problems": ["缺少 conflict_target 目标步骤声明"]}))
    run_id = f"run.{pkg}.{RUN_STAMP}.syn1"
    records = [rec_ok, rec_skip, rec_conflict]
    write_package(NEG, pkg, [(run_id, "2026-01-01T00:00:00Z", records)],
                  [plan_case(rec_ok), plan_case(rec_skip),
                   plan_case(rec_conflict, conflict_expect={"outcome": "rejected"},
                             conflict_basis="手册称 BINARY(4) 写入 2 字节应被接受",
                             conflict_legacy={"reason": "历史档案形态的分歧记录："
                                                        "本夹具只验证证据分桶，"
                                                        "不声明目标步骤"})])
    # observed 结论：支持、观察、准备分桶都指向已执行步骤，另有被跳过的步骤单独成桶
    clm_observed = bucket_claim(
        f"clm.{pkg}.observed-executed", pkg,
        "BINARY(4) 列写入 X'41' 后 HEX(b) 回读为 41。", "observed", run_id,
        conditions={"type": "BINARY(4)"},
        evidence=[step_ref(pkg, run_id, rec_ok, f"{cid_ok}.s01", "support")],
        preparation_evidence=[step_ref(pkg, run_id, rec_ok, f"{cid_ok}.s02", "prepare")],
        observed_evidence=[step_ref(pkg, run_id, rec_ok, f"{cid_ok}.s03", "observe")],
        skipped_evidence=[step_ref(pkg, run_id, rec_skip, f"{cid_skip}.s02", "observe")])
    # conflict 结论：可以引用已执行的反证步骤（这正是分歧的含义）
    clm_conflict = bucket_claim(
        f"clm.{pkg}.conflict-executed", pkg,
        "BINARY(4) 列写入 X'4142' 时实测报 1406，与手册描述不一致。", "conflict", run_id,
        conditions={"type": "BINARY(4)"},
        evidence=[step_ref(pkg, run_id, rec_conflict, f"{cid_conflict}.s01", "support")],
        contrary_evidence=[step_ref(
            pkg, run_id, rec_conflict, f"{cid_conflict}.s02", "contradict",
            severity="contradiction",
            reason="声明为反证步骤（use=contradict）：实测与手册/结论方向相反")],
        conflict_basis="手册称 BINARY(4) 写入 2 字节应被接受")
    # verified 结论：use=support 的步骤级证据齐备，不引用任何未执行或反证步骤
    clm_verified = bucket_claim(
        f"clm.{pkg}.verified-buckets", pkg,
        "BINARY(4) 列写入 X'41' 后 HEX(b) 回读为 41。", "verified", run_id,
        conditions={"type": "BINARY(4)"},
        evidence=[step_ref(pkg, run_id, rec_ok, f"{cid_ok}.s01", "support"),
                  step_ref(pkg, run_id, rec_ok, f"{cid_ok}.s03", "support")],
        preparation_evidence=[step_ref(pkg, run_id, rec_ok, f"{cid_ok}.s02", "prepare")],
        recheck_evidence=[step_ref(pkg, run_id, rec_ok, f"{cid_ok}.s03", "recheck")])
    neg_use_claims = [clm_observed, clm_conflict, clm_verified]
    write_claims(NEG, pkg, run_id, neg_use_claims)
    packages.append(pkg); claims_by_package[pkg] = neg_use_claims
    runs_by_package[pkg] = [run_id]
    records_by_package[pkg] = records; planned_by_package[pkg] = len(records)

    knowledge_tree(NEG, packages, claims_by_package, runs_by_package, records_by_package,
                   planned_by_package, broken=False)
    declare(NEG, "反例：结构相同但数据正确，任何检测器都不应报错")


def write_diagnostics_samples():
    """fix-03 任务 05 的六个诊断回归样例（执行器判据与独立重算共用）。"""
    def rec(diagnostics=(), count=None, **extra):
        record = {
            "sql": "SELECT 1",
            "expected": None,
            "error_kind": "none",
            "errno": 0,
            "message": None,
            "rows": None,
            "fields": None,
            "affected": None,
            "truncated": False,
            "diagnostics": [list(d) for d in diagnostics],
            "diagnostics_count": len(diagnostics) if count is None else count,
            "diagnostics_truncated": False,
            "diagnostics_max_retained": 64,
            "diagnostics_detail_limit": 1000,
            "diagnostics_error": None,
            "diagnostics_source_unclear": False,
            "synthetic": True,
        }
        record.update(extra)
        return record

    note = ["Note", 1051, "Unknown table 'kb_run.t'"]
    warning = ["Warning", 1264, "Out of range value for column 'b'"]
    error = ["Error", 1062, "Duplicate entry '1' for key 't.u'"]
    truncated_detail = [["Warning", 1264, f"Out of range value #{i}"] for i in range(100)]
    samples = [
        {"name": "无诊断", "record": rec(),
         "criteria": [{"expected": {"diagnostics_empty": True}, "verdict": "match"},
                      {"expected": {"warnings": []}, "verdict": "match"},
                      {"expected": {"diagnostic_codes": []}, "verdict": "match"}]},
        {"name": "仅 Note 1051", "record": rec([note]),
         "criteria": [{"expected": {"diagnostics_empty": True}, "verdict": "mismatch"},
                      {"expected": {"warnings": []}, "verdict": "match"},
                      {"expected": {"diagnostic_codes": []}, "verdict": "match"},
                      {"expected": {"diagnostic_codes": [1051]}, "verdict": "match"}]},
        {"name": "有 Warning", "record": rec([warning]),
         "criteria": [{"expected": {"diagnostics_empty": True}, "verdict": "mismatch"},
                      {"expected": {"warnings": [1264]}, "verdict": "match"},
                      {"expected": {"warnings": []}, "verdict": "mismatch"}]},
        {"name": "有 Error", "record": rec([error]),
         "criteria": [{"expected": {"diagnostics_empty": True}, "verdict": "mismatch"},
                      {"expected": {"warnings": []}, "verdict": "match"},
                      {"expected": {"diagnostic_codes": [1062]}, "verdict": "match"}]},
        {"name": "采集失败", "record": rec(count=None,
                                       diagnostics_error="SHOW COUNT(*) WARNINGS 未返回计数"),
         "criteria": [{"expected": {"diagnostics_empty": True}, "verdict": "mismatch"},
                      {"expected": {"warnings": []}, "verdict": "mismatch"},
                      {"expected": {"diagnostic_codes": []}, "verdict": "mismatch"}]},
        {"name": "明细受限", "record": rec(truncated_detail, count=120,
                                       diagnostics_truncated=True),
         "criteria": [{"expected": {"diagnostics_empty": True}, "verdict": "mismatch"},
                      {"expected": {"warnings": []}, "verdict": "mismatch"},
                      {"expected": {"diagnostic_codes": []}, "verdict": "mismatch"}]},
    ]
    dump(HERE / "diagnostics_samples.json", {
        "synthetic": True,
        "note": "人工合成的诊断判据回归样例：用于断言 lab.mysql8022.steps.judge 与 "
                "checks.semantic 的独立重算在零警告 / 零诊断上结论一致。",
        "samples": samples,
    })


def main():
    build_pos()
    build_neg()
    write_diagnostics_samples()
    print(json.dumps({"pos": str(POS), "neg": str(NEG),
                      "diagnostics_samples": str(HERE / "diagnostics_samples.json")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
