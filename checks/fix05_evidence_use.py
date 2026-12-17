"""fix-05 05-04 专项检查：声明用途（declared_use）与实际可用用途（effective_use）必须分开。

    python3 -B checks/fix05_evidence_use.py                 # 正式检查（只读，不写任何知识文件）
    python3 -B checks/fix05_evidence_use.py --selftest      # 一次性临时目录中的变异负例
    python3 -B checks/fix05_evidence_use.py --root R --index I

正式检查（默认）覆盖三层，任何一层失败都返回非零：

  A. 发布件（claims/8022）：每条步骤级引用必须同时带 declared_use / effective_use / bucket；
     effective_use 必须能由封存实测独立推出；支持分桶里不得出现非 support 的实际用途；
     反证不得挂进支持分桶；未执行的步骤不得带已执行用途；判据不成立的步骤必须是 contradict；
     引用必须指向结论文件声明的那一次运行；声称有目标级判据（conflict_target）的引用必须能被
     独立重算复现。
  B. 索引（build/kb-8022.sqlite）：claim_links 必须带 declared_use / effective_use / bucket；
     use 列是实际可用用途，按 use='support' 取到的每一条都必须已执行、有独立判据、verdict=match、
     所在用例终态不是分歧或异常、归档在支持分桶且声明用途也是 support。
  C. 查询（lookup.py）：--use 按 effective_use 过滤；`--use support` 不得返回 observed 步骤；
     输出必须同时暴露 declared_use / effective_use / bucket。

--selftest 在一次性临时目录里造一个合成知识库（plans + 封存运行 + 定义 + 发布件 + 索引），
先证明正常数据全部通过，再逐个注入错误并证明对应检查真的失败：

  1. observed 步骤被标成 effective_use=support
  2. 反证记录被挂进支持分桶
  3. 被跳过的步骤被标成 effective_use=support
  4. 引用指向另一次运行（跨运行引用）
  5. 声称有目标级判据但独立重算不成立
  6. 缺 declared_use / effective_use / bucket（未迁移的发布件）
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

TARGET = "8.0.22"
MYSQLD_SHA256 = "e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c"
EXECUTED_USES = ("support", "observe", "contradict", "prepare", "recheck", "pending")
CONTRADICTING_STATES = {"mismatch", "conflict"}
BLOCKED_STATES = {"error", "not_run"}
EFFECTIVE_VALUES = ("support", "observe", "contradict", "prepare", "recheck", "skipped", "pending")
BUCKETS = ("evidence", "contrary_evidence", "observed_evidence",
           "preparation_evidence", "recheck_evidence", "skipped_evidence")


# ---------------------------------------------------------------- 独立推导（不调用发布器）
def derive_effective_use(*, declared_use, executed, verdict, has_criterion, case_state,
                         support_passed, constraint_contradiction=False):
    """与 tools/claim_publish/publish.py::effective_use_of 同一套规则，独立实现。"""
    if not executed:
        return "skipped"
    if declared_use == "skipped":
        return "contradict"
    if declared_use == "contradict":
        return "contradict"
    if declared_use in ("observe", "prepare", "recheck"):
        if verdict == "mismatch":
            return "contradict"
        if case_state in BLOCKED_STATES:
            return "pending"
        return declared_use
    if support_passed:
        return "support"
    if verdict == "mismatch":
        return "contradict"
    if constraint_contradiction:
        return "contradict"
    if case_state in CONTRADICTING_STATES:
        return "pending"
    if case_state in BLOCKED_STATES:
        return "pending"
    return "observe"


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def iter_claims(root):
    for path in sorted((Path(root) / "claims" / "8022").glob("*.json")):
        doc = load_json(path)
        for claim in doc.get("claims", []):
            yield path, doc, claim


class Evidence:
    """按需读取封存运行（只读）。"""

    def __init__(self, root):
        self.root = Path(root)
        self.cache = {}

    def record(self, run_id, case_id):
        key = (run_id, case_id)
        if key in self.cache:
            return self.cache[key]
        package = (run_id or "").split(".")[1] if run_id and "." in run_id else None
        path = self.root / "evidence" / "mysql-8.0.22" / package / run_id / "cases.jsonl"
        found = None
        if package and path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                if rec.get("case_id") == case_id:
                    found = rec
                    break
        self.cache[key] = found
        return found

    def plan_case(self, case_id):
        package = case_id.split(".")[1]
        path = self.root / "plans" / "8022" / f"{package}.json"
        if not path.is_file():
            return {}
        for case in load_json(path).get("cases", []):
            if case["case_id"] == case_id:
                return case
        return {}


def find_step(record, step_id):
    for step in (record or {}).get("steps", []) or []:
        if step.get("step_id") == step_id:
            return step
    return None


def step_skipped(step):
    return bool(step.get("skipped")) or step.get("verdict") == "skipped"


def check_published(root, evidence=None):
    """A. 发布件检查；返回问题列表（空 = 通过）。"""
    evidence = evidence or Evidence(root)
    problems = []
    for path, doc, claim in iter_claims(root):
        claim_id = claim.get("claim_id")
        doc_run = doc.get("run_id")
        use_contract = claim.get("evidence_use_contract") == "use/1"
        for bucket in BUCKETS:
            for ref in claim.get(bucket) or []:
                if not isinstance(ref, dict) or not ref.get("step_id"):
                    continue
                step_id = ref["step_id"]
                case_id = ref.get("case_id") or (ref.get("case_ids") or [None])[0]
                tag = f"{claim_id} {case_id} {step_id}"
                declared = ref.get("declared_use")
                effective = ref.get("effective_use")
                if not use_contract:
                    problems.append(f"{tag}：发布件不是 use/1 契约，无法区分声明用途与实际用途")
                    continue
                for field in ("declared_use", "effective_use", "bucket"):
                    if ref.get(field) in (None, ""):
                        problems.append(f"{tag}：缺少 {field}（未迁移的发布件必须重新发布）")
                if ref.get("bucket") and ref["bucket"] != bucket:
                    problems.append(f"{tag}：bucket 字段 {ref['bucket']} 与实际分桶 {bucket} 不一致")
                if doc_run and ref.get("run_id") and ref["run_id"] != doc_run:
                    problems.append(f"{tag}：跨运行引用 {ref['run_id']}（结论文件为 {doc_run}）")
                if effective is not None and effective not in EFFECTIVE_VALUES:
                    problems.append(f"{tag}：未知的 effective_use={effective!r}")

                record = evidence.record(ref.get("run_id"), case_id)
                step = find_step(record, step_id)
                if record is None or step is None:
                    problems.append(f"{tag}：封存记录里找不到这一步（断链由 D7 报告）")
                    continue
                skipped = step_skipped(step)
                has_criterion = step.get("expected") is not None
                verdict = step.get("verdict")
                state = record.get("terminal_state")

                # 独立推导：支持分桶 = 发布器判定支持检查全部通过
                derived = derive_effective_use(
                    declared_use=declared or ref.get("use"),
                    executed=not skipped,
                    verdict=verdict,
                    has_criterion=has_criterion,
                    case_state=state,
                    support_passed=(bucket == "evidence"),
                )
                if effective is not None and effective != derived:
                    problems.append(
                        f"{tag}：effective_use={effective} 与独立推导 {derived} 不一致"
                        f"（declared={declared} verdict={verdict} expected="
                        f"{'有' if has_criterion else 'null'} 终态={state} 分桶={bucket}）")

                if effective == "support" or bucket == "evidence":
                    why = []
                    if skipped:
                        why.append("步骤未执行")
                    if not has_criterion:
                        why.append("步骤没有独立判据")
                    if verdict != "match":
                        why.append(f"verdict={verdict}")
                    if state in CONTRADICTING_STATES or state in BLOCKED_STATES:
                        why.append(f"用例终态={state}")
                    if bucket != "evidence":
                        why.append(f"归档桶={bucket}")
                    if declared != "support":
                        why.append(f"声明用途={declared}")
                    if ref.get("severity") == "contradiction":
                        why.append("记录被标为 contradiction")
                    if why and (effective == "support" or bucket == "evidence"):
                        problems.append(f"{tag}：不能作为支持证据（{'; '.join(why)}）")
                if bucket == "evidence" and (declared == "contradict" or effective == "contradict"
                                             or ref.get("severity") == "contradiction"):
                    problems.append(f"{tag}：反证被挂进支持分桶")
                if skipped and effective in EXECUTED_USES:
                    problems.append(f"{tag}：未执行的步骤被标成已执行用途 {effective}")
                if not skipped and effective == "skipped":
                    problems.append(f"{tag}：已执行的步骤被标成 skipped")
                if verdict == "mismatch" and effective != "contradict":
                    problems.append(f"{tag}：判据不成立（verdict=mismatch）却不是 contradict")

                target = ref.get("target_criterion")
                if target:
                    plan_case = evidence.plan_case(case_id)
                    declared_target = plan_case.get("conflict_target")
                    if not isinstance(declared_target, dict):
                        problems.append(f"{tag}：引用声称有目标级判据，但计划没有 conflict_target")
                    else:
                        from checks import semantic as S
                        state_recomputed, probs, _info = S.recompute_conflict_target(
                            declared_target, record)
                        if state_recomputed != "as_expected":
                            problems.append(
                                f"{tag}：目标级判据独立重算为 {state_recomputed}"
                                f"（{'; '.join(f'{k}: {m}' for k, m in probs[:3])}）")
                        elif target.get("sealed_ok") is False:
                            problems.append(f"{tag}：封存验证记录 target_criterion.sealed_ok=false")
    return problems


def check_semantic_detector(root, index=None):
    """用官方 D16 检测器（checks.semantic）复核一遍，返回它的违规。"""
    from checks import semantic as S
    ctx = S.Context(S.Root(Path(root), index_path=index))
    out = []
    for doc, claim in ctx.claims:
        for item in S.detect_effective_use(ctx, doc, claim):
            if item.get("severity") == "violation":
                out.append(f"D16/{item['kind']} {item.get('claim_id')}: {item['message']}")
    return out


def check_index(index_path):
    """B. 索引检查；返回问题列表（空 = 通过）。"""
    problems = []
    index_path = Path(index_path)
    if not index_path.is_file():
        return [f"索引不存在：{index_path}"]
    con = sqlite3.connect(f"file:{index_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    cols = {row["name"] for row in con.execute("PRAGMA table_info(claim_links)")}
    missing = {"declared_use", "effective_use", "bucket", "effective_use_source",
               "target_criterion_json"} - cols
    if missing:
        return [f"claim_links 缺少列 {sorted(missing)}：索引未按新发布件重建"]
    rows = con.execute(
        "SELECT l.claim_id, l.run_id, l.case_id, l.step_id, l.use, l.declared_use, "
        "       l.effective_use, l.bucket, l.effective_use_source, l.target_criterion_json, "
        "       s.expected_json, s.verdict, s.skipped, cr.terminal_state "
        "  FROM claim_links l "
        "  LEFT JOIN steps s ON s.run_id = l.run_id AND s.case_id = l.case_id "
        "                    AND s.step_id = l.step_id "
        "  LEFT JOIN case_results cr ON cr.run_id = l.run_id AND cr.case_id = l.case_id "
        " WHERE l.step_id IS NOT NULL").fetchall()
    for row in rows:
        tag = f"{row['claim_id']} {row['case_id']} {row['step_id']}"
        if not row["declared_use"] or not row["effective_use"]:
            problems.append(f"{tag}：索引缺少 declared_use / effective_use")
            continue
        if row["effective_use_source"] != "published":
            problems.append(f"{tag}：effective_use 是从旧发布件推导的"
                            f"（source={row['effective_use_source']}），发布件必须重新发布")
        if row["target_criterion_json"]:
            try:
                target = json.loads(row["target_criterion_json"])
            except ValueError:
                target = {}
            if target.get("sealed_ok") is False:
                problems.append(f"{tag}：目标级判据的封存验证记录为 sealed_ok=false")
        # 发布器只在一处改写 use：被跳过的步骤统一记为 skipped（declared_use 保留原声明）。
        if row["use"] != row["declared_use"] and row["use"] != "skipped":
            problems.append(f"{tag}：claim_links.use={row['use']} 与 declared_use="
                            f"{row['declared_use']} 不一致（只有被跳过的步骤允许改写为 skipped）")
        if row["step_id"] and row["verdict"] is None:
            problems.append(f"{tag}：索引里找不到对应步骤")
            continue
        effective = row["effective_use"]
        if effective == "support":
            why = []
            if row["skipped"]:
                why.append("步骤未执行")
            if row["expected_json"] in (None, "null"):
                why.append("步骤没有独立判据")
            if row["verdict"] != "match":
                why.append(f"verdict={row['verdict']}")
            if row["terminal_state"] in CONTRADICTING_STATES or row["terminal_state"] in BLOCKED_STATES:
                why.append(f"用例终态={row['terminal_state']}")
            if row["bucket"] != "evidence":
                why.append(f"归档桶={row['bucket']}")
            if row["declared_use"] != "support":
                why.append(f"声明用途={row['declared_use']}")
            if why:
                problems.append(f"{tag}：索引把不能支持结论的步骤标成 effective_use=support"
                                f"（{'; '.join(why)}）")
        if row["skipped"] and effective in EXECUTED_USES:
            problems.append(f"{tag}：未执行步骤被标成已执行用途 {effective}")
        if not row["skipped"] and effective == "skipped":
            problems.append(f"{tag}：已执行步骤被标成 skipped")
        if row["verdict"] == "mismatch" and effective != "contradict":
            problems.append(f"{tag}：verdict=mismatch 却不是 contradict")
        if row["bucket"] == "evidence" and effective != "support":
            problems.append(f"{tag}：支持分桶里的记录实际用途是 {effective}")
    con.close()
    return problems


def check_lookup(root, index_path, claim_ids):
    """C. 查询检查：--use 必须按 effective_use 过滤，且输出同时暴露两个字段。"""
    problems = []
    env = dict(os.environ)
    env["KB8022_INDEX"] = str(index_path)
    env["KB8022_PLANS"] = str(Path(root) / "plans" / "8022")
    for claim_id in claim_ids:
        for use in ("support", "observe", "contradict", "pending", "skipped"):
            proc = subprocess.run(
                [sys.executable, "-B", str(ROOT / "lookup.py"), "evidence",
                 "--claim-id", claim_id, "--use", use, "--json", "--limit", "200"],
                capture_output=True, text=True, env=env, cwd=str(ROOT), timeout=120)
            if proc.returncode != 0:
                problems.append(f"{claim_id} --use {use}: lookup 退出码 {proc.returncode}"
                                f"：{proc.stderr.strip()[:200]}")
                continue
            try:
                data = json.loads(proc.stdout)
            except ValueError:
                problems.append(f"{claim_id} --use {use}: lookup 输出不是 JSON")
                continue
            for item in data.get("items", []):
                if item.get("use") != use or item.get("effective_use") != use:
                    problems.append(f"{claim_id} --use {use}: 返回了 effective_use="
                                    f"{item.get('effective_use')} 的步骤 {item.get('step_id')}")
                for field in ("declared_use", "effective_use", "bucket"):
                    if item.get(field) in (None, ""):
                        problems.append(f"{claim_id} --use {use}: 输出缺少 {field}")
                if use == "support":
                    if item.get("verdict") != "match" or item.get("expected_json") in (None, "null"):
                        problems.append(f"{claim_id} --use support: 返回了无判据/非 match 的步骤"
                                        f" {item.get('step_id')}（verdict={item.get('verdict')}）")
    return problems


# ------------------------------------------------------------------ 合成夹具
def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _step(case_id, index, phase, sql, *, expected=None, verdict="match", errno=0,
          rows=None, skipped=False, skip_reason=None, affected=None):
    step = {
        "step_id": f"{case_id}.s{index:02d}",
        "phase": phase,
        "sql": sql,
        "expected": expected,
        "errno": errno,
        "message": None,
        "affected": affected,
        "rows": rows,
        "fields": None,
        "diagnostics": [],
        "diagnostics_count": 0,
        "diagnostics_truncated": False,
        "verdict": "skipped" if skipped else verdict,
        "skipped": skipped,
        "skip_reason": skip_reason,
    }
    return step


def build_fixture(root: Path):
    """造一个最小合成知识库：1 个包、2 次封存运行（run1 旧、run2 最新）、1 份定义。"""
    package = "P-fix05"
    plan_cases = []
    records = []

    def add_case(case_id, scenario, expect, terminal, steps, *, conflict=None):
        plan_cases.append({
            "case_id": case_id, "scenario_id": scenario, "package": package,
            "expect": expect, "factors": {}, "resolved": {}, "bindings": [],
            "steps": [{"step_id": s["step_id"], "phase": s["phase"], "sql": s["sql"],
                       "expected": s["expected"]} for s in steps],
            **({"conflict_target": conflict} if conflict else {}),
        })
        record = {
            "case_id": case_id, "scenario_id": scenario, "package": package,
            "expect": expect, "terminal_state": terminal, "outcome": "success",
            "reason": "合成夹具", "factors": {}, "resolved": {}, "bindings": [],
            "steps": steps, "has_observations": False, "shard": 0,
            "verification": {"independent_criterion": True, "assertion_scope": "behavior",
                             "asserted_steps": [], "skipped_steps": [], "infra_errors": [],
                             "reject": None, "conflict": None},
        }
        records.append(record)
        return record

    cid = f"cas.{package}.support.0001"
    add_case(cid, f"scn.{package}.support", "success", "as_expected", [
        _step(cid, 1, "define", "CREATE TABLE t (b VARBINARY(4))", expected={"errno": 0}),
        _step(cid, 2, "write", "INSERT INTO t VALUES (X'4142')", expected={"affected": 1},
              affected=1),
        _step(cid, 3, "read", "SELECT HEX(b) FROM t",
              expected={"rows": [[{"t": "str", "v": "4142"}]]},
              rows=[[{"t": "str", "v": "4142"}]]),
    ])

    cid = f"cas.{package}.observed.0002"
    add_case(cid, f"scn.{package}.observed", "no_criterion", "observed", [
        _step(cid, 1, "define", "CREATE TABLE t (b VARBINARY(4))", expected=None,
              verdict="observed"),
        _step(cid, 2, "read", "SELECT HEX(b) FROM t", expected=None, verdict="observed",
              rows=[[{"t": "str", "v": "4142"}]]),
    ])

    cid = f"cas.{package}.skipped.0003"
    add_case(cid, f"scn.{package}.skipped", "reject", "as_expected", [
        _step(cid, 1, "define", "CREATE TABLE t (b VARBINARY(99999))",
              expected={"errno": 1074}, errno=1074),
        _step(cid, 2, "write", "INSERT INTO t VALUES (X'41')", expected=None, skipped=True,
              skip_reason="前置步骤失败"),
    ])

    cid = f"cas.{package}.mismatch.0004"
    add_case(cid, f"scn.{package}.mismatch", "success", "mismatch", [
        _step(cid, 1, "read", "SELECT HEX(b) FROM t",
              expected={"rows": [[{"t": "str", "v": "4142"}]]}, verdict="mismatch",
              rows=[[{"t": "str", "v": "4143"}]]),
    ])

    cid = f"cas.{package}.conflict.0005"
    conflict_target = {
        "step": f"{cid}.s01", "phase": "define", "outcome": "success",
        "sql_contains": "CREATE TRIGGER tr BEFORE INSERT ON t",
        "state_checks": [{"step": f"{cid}.s02", "phase": "write",
                          "expected": {"affected": 1}}],
    }
    record = add_case(cid, f"scn.{package}.conflict", "conflict", "as_expected", [
        _step(cid, 1, "define", "CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @x = 1",
              expected=None, verdict="observed"),
        _step(cid, 2, "write", "INSERT INTO t VALUES (X'41')", expected=None,
              verdict="observed", affected=1),
    ], conflict=conflict_target)
    record["verification"]["conflict"] = {
        "target_declared": True, "legacy": False, "declared": conflict_target,
        "target_step": f"{cid}.s01", "declared_phase": "define",
        "declared_outcome": "success", "actual_phase": "define", "actual_errno": 0,
        "ok": True, "problems": [], "reason_code": "conflict_target_confirmed",
        "mode": "strict", "pending": False,
        "direction_divergence": {"manual_side": "rejected", "adjudicated_side": "success"},
    }

    plan = {"package": package, "target": TARGET, "cases": plan_cases}
    plans_dir = root / "plans" / "8022"
    plans_dir.mkdir(parents=True, exist_ok=True)
    plan_path = plans_dir / f"{package}.json"
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    plan_digest = _sha256_file(plan_path)

    (root / "catalog" / "8022").mkdir(parents=True, exist_ok=True)
    (root / "catalog" / "8022" / f"{package}.json").write_text(json.dumps(
        {"package": package, "target": TARGET, "status": "candidate", "factors": []},
        ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    run_ids = [f"run.{package}.20260101T000000Z.old", f"run.{package}.20260102T000000Z.new"]
    for run_id, started in zip(run_ids, ("2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z")):
        run_dir = root / "evidence" / "mysql-8.0.22" / package / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "plan.json").write_text(plan_path.read_text(encoding="utf-8"), encoding="utf-8")
        (run_dir / "cases.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
        terminal = {}
        for rec in records:
            terminal[rec["terminal_state"]] = terminal.get(rec["terminal_state"], 0) + 1
        (run_dir / "environment.json").write_text(json.dumps({
            "target": TARGET, "started_utc": started,
            "server": {"VERSION()": TARGET, "@@version_comment": "MySQL Community Server - GPL",
                       "@@version_compile_os": "macos10.15",
                       "@@version_compile_machine": "x86_64", "@@sql_mode": "STRICT_TRANS_TABLES"},
            "build": {"mysqld_sha256": MYSQLD_SHA256,
                      "host_platform": "macOS-26.3.1-arm64-arm-64bit",
                      "translation_note": "合成夹具"},
            "version_check": {"verdict": "target", "source_ok": True},
            "plan": {"sha256": plan_digest, "planned_cases": len(plan_cases),
                     "selected_cases": len(plan_cases)},
        }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        (run_dir / "summary.json").write_text(json.dumps({
            "run_id": run_id, "package": package, "target": TARGET,
            "planned_cases": len(plan_cases), "selected_cases": len(records),
            "terminal_states": terminal, "incomplete": False,
            "finished_utc": started,
        }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        entries = []
        for name in ("environment.json", "plan.json", "cases.jsonl", "summary.json"):
            path = run_dir / name
            entries.append({"path": name, "bytes": path.stat().st_size,
                            "sha256": _sha256_file(path)})
        lines = "\n".join(f"{e['sha256']}  {e['bytes']:>10}  {e['path']}" for e in entries)
        (run_dir / "manifest.json").write_text(json.dumps({
            "package": package, "run_id": run_id, "files": entries,
            "manifest_sha256": hashlib.sha256(lines.encode()).hexdigest(),
        }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    definitions = {
        "package": package,
        "claims": [
            {
                "claim_id": f"clm.{package}.verified",
                "statement": "VARBINARY(4) 写入 X'4142' 后回读 HEX 为 4142。",
                "conditions": {"type": "VARBINARY(4)"},
                "criterion_note": "合成夹具：s03 的 rows 判据",
                "assertion_scope": "behavior",
                "status": "verified",
                "evidence": [
                    {"select": {"scenario_id": f"scn.{package}.support"},
                     "steps": [{"step": "s01", "expect_phase": "define"},
                               {"step": "s02", "expect_phase": "write"},
                               {"step": "s03", "expect_phase": "read",
                                "criterion_keys": ["rows"]}],
                     "note": "支持步骤"},
                    {"select": {"scenario_id": f"scn.{package}.support"},
                     "steps": [{"step": "s01", "expect_phase": "define", "use": "prepare"}],
                     "note": "准备步骤"},
                ],
            },
            {
                "claim_id": f"clm.{package}.observed",
                "statement": "无判据步骤只作观察。",
                "conditions": {"type": "VARBINARY(4)"},
                "criterion_note": "合成夹具：无独立判据",
                "assertion_scope": "behavior",
                "independent_criterion": False,
                "status": "observed",
                "evidence": [
                    {"select": {"scenario_id": f"scn.{package}.observed"},
                     "steps": [{"step": "s01", "expect_phase": "define"},
                               {"step": "s02", "expect_phase": "read"}],
                     "note": "声明为支持但实际只能观察"},
                ],
            },
            {
                "claim_id": f"clm.{package}.skipped",
                "statement": "被跳过的步骤没有执行结果。",
                "conditions": {"type": "VARBINARY"},
                "criterion_note": "合成夹具",
                "assertion_scope": "declaration",
                "independent_criterion": False,
                "status": "observed",
                "evidence": [
                    {"select": {"scenario_id": f"scn.{package}.skipped"},
                     "steps": [{"step": "s02", "expect_phase": "write"}],
                     "note": "声明支持但步骤被跳过"},
                ],
            },
            {
                "claim_id": f"clm.{package}.conflict",
                "statement": "分歧用例的判据不成立步骤记为反证。",
                "conditions": {"type": "VARBINARY"},
                "criterion_note": "合成夹具",
                "assertion_scope": "behavior",
                "independent_criterion": False,
                "status": "conflict",
                "conflict_basis": "合成夹具",
                "evidence": [
                    {"select": {"scenario_id": f"scn.{package}.mismatch"},
                     "steps": [{"step": "s01", "expect_phase": "read"}],
                     "note": "判据不成立"},
                    {"select": {"scenario_id": f"scn.{package}.conflict"},
                     "steps": [{"step": "s01", "expect_phase": "define"},
                               {"step": "s02", "expect_phase": "write"}],
                     "note": "目标级判据"},
                ],
            },
        ],
    }
    defs_dir = root / "claims" / "definitions"
    defs_dir.mkdir(parents=True, exist_ok=True)
    (defs_dir / f"{package}.json").write_text(
        json.dumps(definitions, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return package, run_ids, definitions, records


def publish_fixture(root: Path, package, run_id, definitions, records):
    """用真实发布器生成发布件（不写仓库，只写夹具目录）。"""
    from tools.claim_publish import publish as P
    scope = {"target": TARGET, "version": TARGET,
             "version_comment": "MySQL Community Server - GPL",
             "compile_os": "macos10.15", "compile_machine": "x86_64",
             "mysqld_sha256": MYSQLD_SHA256,
             "host_platform": "macOS-26.3.1-arm64-arm-64bit",
             "translation_note": "合成夹具", "sql_mode": "STRICT_TRANS_TABLES"}
    claims = [P.publish_claim(item, package, run_id, records, scope)
              for item in definitions["claims"]]
    doc = {"schema": "claims/8022/1", "package": package, "target": TARGET,
           "run_id": run_id, "claims": claims}
    out = root / "claims" / "8022"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{package}.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return doc


def build_fixture_index(root: Path, out: Path):
    """用真实索引构建器（tools.factor_index.build）给夹具建索引。"""
    from tools.factor_index import build as B
    B.CATALOG = root / "catalog" / "8022"
    B.PLANS = root / "plans" / "8022"
    B.EVIDENCE = root / "evidence" / "mysql-8.0.22"
    B.CLAIMS = root / "claims" / "8022"
    return B.build(out)


def mutate(doc, kind):
    """返回被注入错误的发布件副本。"""
    doc = copy.deepcopy(doc)
    claims = {c["claim_id"]: c for c in doc["claims"]}
    pkg = doc["package"]
    if kind == "observed_declared_support":
        claim = claims[f"clm.{pkg}.observed"]
        ref = claim["contrary_evidence"][0]
        ref["effective_use"] = "support"
        claim["evidence"].append(ref)
        claim["contrary_evidence"] = [r for r in claim["contrary_evidence"] if r is not ref]
    elif kind == "contradiction_as_support":
        claim = claims[f"clm.{pkg}.conflict"]
        ref = claim["contrary_evidence"][0]
        ref["effective_use"] = "support"
        ref["bucket"] = "evidence"
        claim["evidence"].append(ref)
        claim["contrary_evidence"] = []
    elif kind == "skipped_as_support":
        claim = claims[f"clm.{pkg}.skipped"]
        ref = claim["skipped_evidence"][0]
        ref["effective_use"] = "support"
        ref["use"] = "support"
        claim["evidence"].append(ref)
        claim["skipped_evidence"] = []
    elif kind == "cross_run":
        claim = claims[f"clm.{pkg}.verified"]
        claim["evidence"][0]["run_id"] = doc["run_id"].replace(".new", ".old")
    elif kind == "target_not_reproducible":
        claim = claims[f"clm.{pkg}.conflict"]
        for ref in claim["contrary_evidence"]:
            if ref.get("target_criterion"):
                ref["target_criterion"]["sealed_ok"] = False
                break
    elif kind == "missing_fields":
        claim = claims[f"clm.{pkg}.observed"]
        ref = claim["contrary_evidence"][0]
        ref.pop("effective_use", None)
        ref.pop("declared_use", None)
        ref.pop("bucket", None)
    else:
        raise ValueError(kind)
    return doc


def write_doc(root, package, doc):
    (root / "claims" / "8022" / f"{package}.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def selftest():
    """正常数据必须通过；六类错误注入必须真的失败。"""
    results = []
    failures = []
    with tempfile.TemporaryDirectory(prefix="fix05-0504-") as tmp:
        root = Path(tmp) / "kb"
        root.mkdir()
        package, run_ids, definitions, records = build_fixture(root)
        latest = run_ids[-1]
        doc = publish_fixture(root, package, latest, definitions, records)

        # 0) 发布器必须自己把「声明支持但无判据」的步骤降为 observe / skipped
        by_id = {c["claim_id"]: c for c in doc["claims"]}
        observed_eff = {r["step_id"].rsplit(".", 1)[-1]: r["effective_use"]
                        for r in by_id[f"clm.{package}.observed"]["contrary_evidence"]}
        skipped_eff = [r["effective_use"]
                       for r in by_id[f"clm.{package}.skipped"]["skipped_evidence"]]
        mismatch_eff = [r["effective_use"]
                        for r in by_id[f"clm.{package}.conflict"]["contrary_evidence"]
                        if r["step_id"].endswith(".0004.s01")]
        expect_publish = (observed_eff == {"s01": "observe", "s02": "observe"}
                          and skipped_eff == ["skipped"]
                          and mismatch_eff == ["contradict"])
        results.append({"check": "publisher-derives-effective-use", "ok": expect_publish,
                        "observed": observed_eff, "skipped": skipped_eff,
                        "mismatch": mismatch_eff})
        if not expect_publish:
            failures.append("发布器没有按封存实测推导 effective_use")

        index = Path(tmp) / "kb.sqlite"
        build_fixture_index(root, index)

        baseline = {
            "published": check_published(root),
            "semantic": check_semantic_detector(root, index),
            "index": check_index(index),
            "lookup": check_lookup(root, index, [f"clm.{package}.verified",
                                                 f"clm.{package}.observed"]),
        }
        ok = not any(baseline.values())
        results.append({"check": "baseline-passes", "ok": ok,
                        "detail": {k: v[:5] for k, v in baseline.items()}})
        if not ok:
            failures.append("正常数据未通过：" + json.dumps(
                {k: v[:3] for k, v in baseline.items()}, ensure_ascii=False))

        # 每类错误必须被指定的检查层捕获。missing_fields 只要求发布件与索引两层：
        # D16 对未迁移（没有 effective_use）的旧发布件按原有规则判定，迁移强制在
        # checks/fix05_evidence_use.py 与索引的 effective_use_source 上。
        expected_layers = {
            "observed_declared_support": ("published", "semantic", "index"),
            "contradiction_as_support": ("published", "semantic", "index"),
            "skipped_as_support": ("published", "semantic", "index"),
            "cross_run": ("published", "semantic", "index"),
            "target_not_reproducible": ("published", "semantic", "index"),
            "missing_fields": ("published", "index"),
        }
        for kind, layers in expected_layers.items():
            bad_doc = mutate(doc, kind)
            write_doc(root, package, bad_doc)
            bad_index = Path(tmp) / f"kb-{kind}.sqlite"
            build_fixture_index(root, bad_index)
            found = {
                "published": check_published(root),
                "semantic": check_semantic_detector(root, bad_index),
                "index": check_index(bad_index),
            }
            missed = [layer for layer in layers if not found[layer]]
            results.append({"check": f"mutation-{kind}", "ok": not missed,
                            "required_layers": list(layers), "missed": missed,
                            "published": found["published"][:2],
                            "semantic": found["semantic"][:2],
                            "index": found["index"][:2]})
            if missed:
                failures.append(f"变异 {kind} 未被 {missed} 捕获")
            write_doc(root, package, doc)
    return results, failures


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--index", type=Path, default=None)
    parser.add_argument("--selftest", action="store_true", help="只跑一次性副本中的变异负例")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if args.selftest:
        results, failures = selftest()
        payload = {"mode": "selftest", "results": results, "failures": failures}
        print(json.dumps(payload, ensure_ascii=False, indent=1))
        return 1 if failures else 0

    root = Path(args.root)
    index = Path(args.index) if args.index else root / "build" / "kb-8022.sqlite"
    report = {
        "published": check_published(root),
        "semantic": check_semantic_detector(root, index if index.is_file() else None),
        "index": check_index(index),
    }
    claim_ids = sorted({claim["claim_id"] for _p, _d, claim in iter_claims(root)
                        if claim.get("evidence_use_contract") == "use/1"})
    if index.is_file():
        try:
            report["lookup"] = check_lookup(root, index, claim_ids[:20])
        except Exception as error:                      # noqa: BLE001 - 报告而不是崩溃
            report["lookup"] = [f"lookup 检查异常：{error}"]
    else:
        report["lookup"] = [f"索引不存在：{index}"]
    ok = not any(report.values())
    payload = {"mode": "check", "root": str(root), "index": str(index),
               "ok": ok, "counts": {k: len(v) for k, v in report.items()},
               "problems": {k: v[:20] for k, v in report.items() if v}}
    print(json.dumps(payload, ensure_ascii=False, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
