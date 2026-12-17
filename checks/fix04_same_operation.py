"""fix-04 B04：同一次 SQL 操作检索（先失败回归测试，后修复验证）。

    python3 -B checks/fix04_same_operation.py                 # 全部检查，退出码即结论
    python3 -B checks/fix04_same_operation.py --only real     # 只跑真实索引部分
    python3 -B checks/fix04_same_operation.py --only synthetic
    python3 -B checks/fix04_same_operation.py --legacy-operation
        # 负测：打开 lookup.py 的 KB8022_LEGACY_OPERATION=1（把同一次操作严格模式降级为
        #       修复前的整例共现），同一批断言必须失败 → 本脚本必须以非零退出。
    python3 -B checks/fix04_same_operation.py --no-write      # 不写 reviews/fix-04/B 产物

只读：只调用 `lookup.py` 查询；合成夹具写在临时目录（KB8022_INDEX），不触碰
build/kb-8022.sqlite、evidence/、plans/ 与任何封存产物。

B04 合同（fix-04 交接书）：
- 保留整例共现查询（--step-mode same/any/anchor + --step-scope noninfra/case）；
- 新增「同一目标写入」严格模式（--step-mode operation）：输入绑定、动作（锚点 SQL）、
  errno、受影响行数、诊断必须落在**同一次操作**上，且该操作必须属于满足全部实体级条件的
  那一个绑定声明的步骤；
- 前后读回（pre:/post:）用独立范围选取，并标注与目标操作的依赖关系；
- 声明为 ["all"] 的绑定无法证明「输入属于这一次操作」，严格模式不得据此命中。
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REAL_INDEX = ROOT / "build" / "kb-8022.sqlite"
OUT = ROOT / "reviews" / "fix-04" / "B"

BIN_PKG = "T-type-binary"
UPDATE = "--case-cond fac.T-type-binary.atom-operation=lvl.T-type-binary.atom-operation.update"
STRICT = "--case-cond fac.shared.session-sql-mode=lvl.shared.session-sql-mode.strict"
OVERLONG = ("--binding-cond input:fac.T-type-binary.atom-length-relation="
            "lvl.T-type-binary.atom-length-relation.overlong")
C1976 = "cas.T-type-binary.txn-update-statement-failure-strict.1976"
C1030 = "cas.T-type-binary.update-overlong-strict.1030"


# --------------------------------------------------------------------- 运行器
class Runner:
    def __init__(self, index=None, legacy_operation=False):
        self.env = dict(os.environ)
        self.env.pop("KB8022_INDEX", None)
        if index is not None:
            self.env["KB8022_INDEX"] = str(index)
        if legacy_operation:
            self.env["KB8022_LEGACY_OPERATION"] = "1"
        self.commands = []

    def cli(self, args, expect_rc=0):
        # 题目里的条件写成 "--case-cond X=Y" 这样的整串，这里统一拆成 argv。
        # 以 "-" 开头且含空格的元素是「选项 + 值」整串，只在第一个空白处拆成两个 argv；
        # 值里的引号是正则/字面量的一部分，必须原样保留（不能用 shell 规则改写）。
        argv = []
        for arg in args:
            if arg.startswith("-") and " " in arg:
                argv += arg.split(None, 1)
            else:
                argv.append(arg)
        proc = subprocess.run([sys.executable, "-B", "lookup.py", *argv, "--json"],
                              cwd=str(ROOT), capture_output=True, text=True, env=self.env)
        self.commands.append({"args": argv, "exit_code": proc.returncode})
        payload = None
        if proc.stdout.strip():
            try:
                payload = json.loads(proc.stdout)
            except ValueError:
                payload = None
        if expect_rc is not None and proc.returncode != expect_rc:
            return proc.returncode, payload, proc.stderr
        return proc.returncode, payload, proc.stderr

    def atoms(self, args, limit=200):
        """分页取回全部命中。"""
        items, gap, pages = [], None, 0
        offset = 0
        while True:
            rc, payload, err = self.cli(["atoms", *args, "--limit", str(limit),
                                         "--offset", str(offset)])
            if rc != 0 or payload is None:
                return rc, None, err, pages
            gap = payload.get("gap")
            items += payload.get("items", [])
            pages += 1
            if not payload.get("truncated"):
                break
            offset = payload["next_offset"]
        return 0, {"items": items, "gap": gap}, "", pages


def ids_of(payload):
    return sorted(i["case_id"] for i in (payload or {}).get("items", []))


def op_of(item):
    """命中的目标操作（fix-04 B04 新增结构）。"""
    matches = item.get("step_matches") or {}
    ops = matches.get("operation")
    if isinstance(ops, dict):
        ops = [ops]
    return ops or []


def steps_of(item):
    return {s["step_id"]: s for s in item.get("steps", [])}


# ------------------------------------------------------------- 合成夹具（临时）
SYN_RUN = "run.SYN-op.20261215T000000Z.0001"
SYN_PKG = "SYN-op"
STEP_COLUMNS = ("step_id", "run_id", "case_id", "seq", "phase", "sql", "expected_json",
                "errno", "message", "sqlstate", "sqlstate_available", "affected", "rows_json",
                "fields_json", "diagnostics_json", "ms", "verdict", "basis", "skipped",
                "skip_reason", "diagnostics_count", "diagnostics_truncated",
                "diagnostics_max_retained", "diagnostics_detail_limit", "diagnostics_error",
                "diagnostics_source_unclear", "diagnostics_method", "diagnostics_state")


def build_synthetic_index(path):
    """把真实索引的表结构复制到临时库，再写入合成用例（不改真实索引）。"""
    con = sqlite3.connect(str(path))
    src = sqlite3.connect(f"file:{REAL_INDEX}?mode=ro", uri=True)
    order = "CASE type WHEN 'table' THEN 1 WHEN 'view' THEN 2 ELSE 3 END"
    for (sql,) in src.execute(f"SELECT sql FROM sqlite_master WHERE sql IS NOT NULL "
                              f"ORDER BY {order}, name"):
        con.execute(sql)
    src.close()
    con.execute("INSERT INTO meta(key, value) VALUES ('target', '8.0.22')")
    con.execute(
        "INSERT INTO runs(run_id, package, target, version, version_comment, build_sha256, "
        "host_platform, started_utc, finished_utc, planned_cases, recorded_cases, incomplete, "
        "is_latest, summary_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (SYN_RUN, SYN_PKG, "8.0.22", "8.0.22", "synthetic-fixture-not-a-database-fact",
         "0" * 64, "synthetic", "2026-12-15T00:00:00Z", "2026-12-15T00:01:00Z", 0, 0, 0, 1,
         json.dumps({"synthetic": True})))
    con.commit()
    return con


def add_case(con, case_id, steps, bindings, factors=(), expect="success",
             terminal_state="as_expected", outcome="success", scenario=None):
    scenario = scenario or f"scn.{SYN_PKG}.{case_id.split('.')[-1]}"
    con.execute("INSERT INTO cases(case_id, scenario_id, package, expect, factors_json, "
                "resolved_json, series_json, notes) VALUES (?,?,?,?,?,?,?,?)",
                (case_id, scenario, SYN_PKG, expect, json.dumps(dict(factors)), "{}", "[]",
                 "合成夹具：仅用于 fix-04 B04/B05 检索判定回归，不是数据库事实"))
    con.execute("INSERT INTO case_results(run_id, case_id, package, terminal_state, outcome, "
                "reason, has_observations, shard, expect, reason_code, divergence_json) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (SYN_RUN, case_id, SYN_PKG, terminal_state, outcome, "", 0, 1, expect, None,
                 None))
    for fid, lid in factors:
        con.execute("INSERT INTO case_factors(case_id, factor_id, level_id) VALUES (?,?,?)",
                    (case_id, fid, lid))
    for index, step in enumerate(steps, start=1):
        row = {
            "step_id": f"{case_id}.s{index:02d}", "run_id": SYN_RUN, "case_id": case_id,
            "seq": index, "phase": step["phase"], "sql": step["sql"],
            "expected_json": json.dumps(step.get("expected")), "errno": step.get("errno", 0),
            "message": step.get("message"), "sqlstate": None, "sqlstate_available": 0,
            "affected": step.get("affected"), "rows_json": json.dumps(step.get("rows")),
            "fields_json": None, "diagnostics_json": None, "ms": 0.1,
            "verdict": step.get("verdict", "match"), "basis": None,
            "skipped": 1 if step.get("skipped") else 0,
            "skip_reason": step.get("skip_reason"),
            "diagnostics_count": len(step.get("diagnostics", [])),
            "diagnostics_truncated": 0, "diagnostics_max_retained": 50,
            "diagnostics_detail_limit": 50, "diagnostics_error": None,
            "diagnostics_source_unclear": 0, "diagnostics_method": "synthetic",
            "diagnostics_state": "nonempty" if step.get("diagnostics") else "empty",
        }
        con.execute(f"INSERT INTO steps({','.join(STEP_COLUMNS)}) VALUES "
                    f"({','.join('?' for _ in STEP_COLUMNS)})",
                    [row[c] for c in STEP_COLUMNS])
        for diag in step.get("diagnostics", []):
            con.execute("INSERT INTO diagnostics(run_id, step_id, case_id, level, code, message) "
                        "VALUES (?,?,?,?,?,?)",
                        (SYN_RUN, row["step_id"], case_id, diag["level"], diag["code"],
                         diag.get("message", "")))
    for binding in bindings:
        declared = binding.get("steps", [])
        if declared == "all":
            declared = ["all"]
        con.execute("INSERT INTO case_bindings(binding_id, case_id, alias, entity_kind, "
                    "entity_ref, decl, role, primary_flag, steps_json, note) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (binding["binding_id"], case_id, binding.get("alias"),
                     binding["entity_kind"], binding["entity_ref"], binding.get("decl"),
                     binding["role"], 1 if binding.get("primary") else 0,
                     json.dumps(declared), binding.get("note", "")))
        for fid, lid in binding.get("factors", {}).items():
            con.execute("INSERT INTO case_binding_factors(binding_id, case_id, package, role, "
                        "entity_kind, entity_ref, factor_id, level_id, steps_json) "
                        "VALUES (?,?,?,?,?,?,?,?,?)",
                        (binding["binding_id"], case_id, SYN_PKG, binding["role"],
                         binding["entity_kind"], binding["entity_ref"], fid, lid,
                         json.dumps(declared)))
    con.commit()


def synthetic_cases(con):
    """B04 合成用例：同一次操作不得串列。"""
    fac = "fac.syn.length-relation"
    short = f"{fac}=lvl.syn.length-relation.short"
    overlong = f"{fac}=lvl.syn.length-relation.overlong"
    operation = "fac.syn.operation=lvl.syn.operation.update"

    # A：同例两次 UPDATE，短输入成功、超长输入被拒，两个输入各自挂在自己的步骤上。
    add_case(con, "cas.SYN-op.two-updates.0001",
             steps=[
                 {"phase": "define", "sql": "CREATE TABLE t (id INT, b BINARY(4))"},
                 {"phase": "write", "sql": "UPDATE t SET b = 'AB' WHERE id = 1", "affected": 1},
                 {"phase": "write", "sql": "UPDATE t SET b = 'ABCDE' WHERE id = 2", "errno": 1406,
                  "affected": None, "verdict": "match",
                  "diagnostics": [{"level": "Error", "code": 1406, "message": "Data too long"}]},
                 {"phase": "read", "sql": "SELECT HEX(b) FROM t", "rows": [[{"t": "str", "v": "41"}]]},
             ],
             bindings=[
                 {"binding_id": "cas.SYN-op.two-updates.0001.bnd.b.subject", "role": "subject",
                  "primary": True, "entity_kind": "column", "entity_ref": "t.b",
                  "decl": "BINARY(4)", "steps": "all"},
                 {"binding_id": "cas.SYN-op.two-updates.0001.bnd.short.input", "role": "input",
                  "entity_kind": "literal", "entity_ref": "'AB'", "decl": "'AB'",
                  "steps": ["cas.SYN-op.two-updates.0001.s02"], "factors": {fac: short.split("=")[1]}},
                 {"binding_id": "cas.SYN-op.two-updates.0001.bnd.long.input", "role": "input",
                  "entity_kind": "literal", "entity_ref": "'ABCDE'", "decl": "'ABCDE'",
                  "steps": ["cas.SYN-op.two-updates.0001.s03"], "factors": {fac: overlong.split("=")[1]}},
             ],
             factors=[tuple(operation.split("="))])

    # B：超长输入被错误地登记在成功步骤上；被拒操作并没有声明这个输入。
    add_case(con, "cas.SYN-op.binding-other-step.0002",
             steps=[
                 {"phase": "define", "sql": "CREATE TABLE t (id INT, b BINARY(4))"},
                 {"phase": "write", "sql": "UPDATE t SET b = 'AB' WHERE id = 1", "affected": 1},
                 {"phase": "write", "sql": "UPDATE t SET b = 'ABCDE' WHERE id = 2", "errno": 1406,
                  "affected": None},
                 {"phase": "read", "sql": "SELECT HEX(b) FROM t", "rows": []},
             ],
             bindings=[
                 {"binding_id": "cas.SYN-op.binding-other-step.0002.bnd.b.subject", "role": "subject",
                  "primary": True, "entity_kind": "column", "entity_ref": "t.b", "decl": "BINARY(4)",
                  "steps": "all"},
                 {"binding_id": "cas.SYN-op.binding-other-step.0002.bnd.long.input", "role": "input",
                  "entity_kind": "literal", "entity_ref": "'ABCDE'", "decl": "'ABCDE'",
                  "steps": ["cas.SYN-op.binding-other-step.0002.s02"],
                  "factors": {fac: overlong.split("=")[1]}},
             ],
             factors=[tuple(operation.split("="))])

    # C：输入绑定声明 ["all"]，无法证明「输入属于这一次操作」。
    add_case(con, "cas.SYN-op.all-steps-input.0003",
             steps=[
                 {"phase": "define", "sql": "CREATE TABLE t (id INT, b BINARY(4))"},
                 {"phase": "write", "sql": "UPDATE t SET b = 'AB' WHERE id = 1", "affected": 1},
                 {"phase": "write", "sql": "UPDATE t SET b = 'ABCDE' WHERE id = 2", "errno": 1406,
                  "affected": None},
                 {"phase": "read", "sql": "SELECT HEX(b) FROM t", "rows": []},
             ],
             bindings=[
                 {"binding_id": "cas.SYN-op.all-steps-input.0003.bnd.b.subject", "role": "subject",
                  "primary": True, "entity_kind": "column", "entity_ref": "t.b", "decl": "BINARY(4)",
                  "steps": "all"},
                 {"binding_id": "cas.SYN-op.all-steps-input.0003.bnd.long.input", "role": "input",
                  "entity_kind": "literal", "entity_ref": "'ABCDE'", "decl": "'ABCDE'",
                  "steps": ["all"], "factors": {fac: overlong.split("=")[1]}},
             ],
             factors=[tuple(operation.split("="))])

    # D：前后读回步骤不在输入绑定的步骤里（独立范围 + 依赖关联）。
    add_case(con, "cas.SYN-op.pre-post.0004",
             steps=[
                 {"phase": "define", "sql": "CREATE TABLE t (id INT, b BINARY(4))"},
                 {"phase": "write", "sql": "INSERT INTO t VALUES (1, 'AB')", "affected": 1},
                 {"phase": "read", "sql": "SELECT HEX(b) FROM t", "rows": [[{"t": "str", "v": "41420000"}]]},
                 {"phase": "write", "sql": "UPDATE t SET b = 'ABCDE' WHERE id = 1", "errno": 1406,
                  "affected": None},
                 {"phase": "read", "sql": "SELECT HEX(b) FROM t", "rows": [[{"t": "str", "v": "41420000"}]]},
             ],
             bindings=[
                 {"binding_id": "cas.SYN-op.pre-post.0004.bnd.b.subject", "role": "subject",
                  "primary": True, "entity_kind": "column", "entity_ref": "t.b", "decl": "BINARY(4)",
                  "steps": "all"},
                 {"binding_id": "cas.SYN-op.pre-post.0004.bnd.long.input", "role": "input",
                  "entity_kind": "literal", "entity_ref": "'ABCDE'", "decl": "'ABCDE'",
                  "steps": ["cas.SYN-op.pre-post.0004.s04"],
                  "factors": {fac: overlong.split("=")[1]}},
             ],
             factors=[tuple(operation.split("="))])


# ------------------------------------------------------------------- 检查框架
class Checks:
    def __init__(self):
        self.rows = []

    def add(self, group, name, ok, detail=""):
        self.rows.append({"group": group, "check": name, "ok": bool(ok), "detail": str(detail)[:400]})
        return bool(ok)

    @property
    def failed(self):
        return [r for r in self.rows if not r["ok"]]


def real_checks(checks, runner):
    """真实索引（fix-03 封存快照，只读）上的 B04 断言。"""
    g = "real"
    base = [UPDATE, STRICT, OVERLONG]

    # R1 限定到超长输入后，「UPDATE 成功」在同一次操作口径下必须为 0
    rc, payload, err, _ = runner.atoms(
        base + ["--step-anchor", "sql~^UPDATE", "--step-mode", "operation",
                "--step-cond", "errno=none", "--step-cond", "phase=write"])
    ok = rc == 0 and payload is not None
    checks.add(g, "R1 严格模式查询可用（退出码 0 且可解析）", ok, f"exit={rc} {err[:120]}")
    if ok:
        checks.add(g, "R1 超长输入的 UPDATE 成功 = 0 例", ids_of(payload) == [],
                   f"实际 {ids_of(payload)[:5]}")
        reason = ((payload.get("gap") or {}).get("empty_reason") or "")
        checks.add(g, "R1 空结果给出同一次操作缺口说明", "同一次操作" in reason, reason[:160])
        stats = (payload.get("gap") or {}).get("step_conditions") or {}
        checks.add(g, "R1 步骤统计标明 operation 模式", stats.get("mode") == "operation",
                   json.dumps(stats, ensure_ascii=False)[:160])

    # R2 被拒（1406）必须正好是 .1030 与 .1976，且目标操作就是各自被拒的那一步
    rc, payload, err, _ = runner.atoms(
        base + ["--step-anchor", "sql~^UPDATE", "--step-mode", "operation",
                "--step-cond", "errno=1406", "--step-cond", "phase=write",
                "--step-cond", "affected=none", "--with-steps"])
    ok = rc == 0 and payload is not None
    checks.add(g, "R2 严格模式被拒查询可用", ok, f"exit={rc} {err[:120]}")
    if ok:
        checks.add(g, "R2 超长输入被拒 = {.1030, .1976}",
                   ids_of(payload) == sorted([C1030, C1976]), f"实际 {ids_of(payload)}")
        by_id = {i["case_id"]: i for i in payload["items"]}
        for cid, step_tail in ((C1976, ".s06"), (C1030, ".s04")):
            item = by_id.get(cid)
            if not checks.add(g, f"R2 {cid} 命中", item is not None):
                continue
            ops = op_of(item)
            checks.add(g, f"R2 {cid} 给出唯一目标操作", len(ops) == 1,
                       json.dumps(ops, ensure_ascii=False)[:200])
            if not ops:
                continue
            op = ops[0]
            checks.add(g, f"R2 {cid} 目标操作是被拒步骤 {step_tail}",
                       str(op.get("step_id", "")).endswith(step_tail), op.get("step_id"))
            checks.add(g, f"R2 {cid} 目标操作 errno=1406", op.get("errno") == 1406,
                       op.get("errno"))
            checks.add(g, f"R2 {cid} 目标操作受输入绑定约束（input_scope_precise=true）",
                       op.get("input_scope_precise") is True,
                       json.dumps(op.get("binding_ids"), ensure_ascii=False))
            step = steps_of(item).get(op.get("step_id"), {})
            checks.add(g, f"R2 {cid} 该步骤实跑 errno=1406 且未跳过",
                       step.get("errno") == 1406 and step.get("executed") == 1,
                       json.dumps({k: step.get(k) for k in ("errno", "executed", "affected")},
                                  ensure_ascii=False))

    # R3 不得把 s05 的成功交给 s06：成功口径下 .1976 必须消失
    rc, payload, err, _ = runner.atoms(
        base + ["--step-anchor", "sql~^UPDATE", "--step-mode", "operation",
                "--step-cond", "errno=none", "--step-cond", "affected=1", "--with-steps"])
    if checks.add(g, "R3 成功+affected=1 查询可用", rc == 0 and payload is not None, err[:120]):
        checks.add(g, "R3 .1976 不再被算作超长输入的成功", C1976 not in ids_of(payload),
                   f"实际 {ids_of(payload)[:5]}")

    # R4 整例共现查询必须保留（不能因为新增严格模式而改变旧口径）
    rc, payload, err, _ = runner.atoms(
        base + ["--step-anchor", "sql~^UPDATE", "--step-mode", "anchor",
                "--step-cond", "errno=none", "--step-cond", "phase=write"])
    if checks.add(g, "R4 整例共现查询仍可用", rc == 0 and payload is not None, err[:120]):
        checks.add(g, "R4 整例共现仍命中 .1976（保留旧口径）", C1976 in ids_of(payload),
                   f"实际 {ids_of(payload)[:5]}")

    # R5 前后读回：独立范围 + 依赖关联，且不得把目标操作本身算进前后读
    rc, payload, err, _ = runner.atoms(
        base + ["--step-anchor", "sql~^UPDATE", "--step-mode", "operation",
                "--step-cond", "errno=1406", "--step-cond", "phase=write",
                "--step-cond", "pre:phase=read", "--step-cond", "post:phase=read",
                "--with-steps"])
    if checks.add(g, "R5 严格模式 + 前后读回查询可用", rc == 0 and payload is not None, err[:120]):
        by_id = {i["case_id"]: i for i in payload["items"]}
        checks.add(g, "R5 被拒用例仍为 {.1030, .1976}",
                   ids_of(payload) == sorted([C1030, C1976]), f"实际 {ids_of(payload)}")
        item = by_id.get(C1976)
        if checks.add(g, "R5 .1976 命中", item is not None):
            picked = item.get("step_matches") or {}
            pre = sorted(s for s in picked.get("pre:phase=read", []))
            post = sorted(s for s in picked.get("post:phase=read", []))
            checks.add(g, "R5 .1976 之前读回只有 s03", pre == [f"{C1976}.s03"], pre)
            checks.add(g, "R5 .1976 之后读回是 s07 与 s09（含回滚后状态）",
                       post == sorted([f"{C1976}.s07", f"{C1976}.s09"]), post)
            ops = op_of(item)
            checks.add(g, "R5 目标操作不在前后读回里",
                       bool(ops) and ops[0]["step_id"] not in pre + post,
                       json.dumps(ops, ensure_ascii=False)[:120])
            checks.add(g, "R5 前后读回标注了与目标操作的依赖关系",
                       all("depends_on_operation" in s for s in item.get("steps", [])
                           if s["step_id"] in pre + post),
                       json.dumps([s.get("requires") for s in item.get("steps", [])],
                                  ensure_ascii=False)[:200])

    # R6 同一个用例的两次 UPDATE 可以分别按各自输入取回（证明没有把输入与结果拆错）
    exact = ("--binding-cond input:fac.T-type-binary.atom-length-relation="
             "lvl.T-type-binary.atom-length-relation.exact")
    rc, payload, err, _ = runner.atoms(
        [UPDATE, STRICT, exact, "--step-anchor", "sql~^UPDATE", "--step-mode", "operation",
         "--step-cond", "errno=none", "--step-cond", "phase=write", "--with-steps"])
    if checks.add(g, "R6 等长输入的成功 UPDATE 查询可用", rc == 0 and payload is not None, err[:120]):
        by_id = {i["case_id"]: i for i in payload["items"]}
        item = by_id.get(C1976)
        if checks.add(g, "R6 .1976 的 s05 成功更新可按其自身输入取回", item is not None,
                      f"实际 {ids_of(payload)[:5]}"):
            ops = op_of(item)
            checks.add(g, "R6 目标操作是 s05", bool(ops) and ops[0]["step_id"].endswith(".s05"),
                       json.dumps(ops, ensure_ascii=False)[:160])
            checks.add(g, "R6 s05 的 errno 为 0 且 affected=1",
                       bool(ops) and ops[0].get("errno") in (0, None) and ops[0].get("affected") == 1,
                       json.dumps(ops, ensure_ascii=False)[:160])


def synthetic_checks(checks, runner):
    """合成夹具：构造真实索引里不存在的反例组合。"""
    g = "synthetic"
    overlong = "--binding-cond input:fac.syn.length-relation=lvl.syn.length-relation.overlong"
    update = "--case-cond fac.syn.operation=lvl.syn.operation.update"

    # S1 A 用例：超长输入的成功操作必须为 0；整例共现仍会误命中（证明检查能发现串列）。
    # B 用例的超长输入按声明就挂在成功步骤 s02 上，因此它**应该**命中，且目标操作必须是 s02：
    # 结果跟随绑定声明，绝不跨步骤借用别的操作的结果。
    rc, payload, err, _ = runner.atoms(
        [update, overlong, "--step-anchor", "sql~^UPDATE", "--step-mode", "operation",
         "--step-cond", "errno=none", "--step-cond", "phase=write", "--with-steps"])
    if checks.add(g, "S1 合成查询可用", rc == 0 and payload is not None, err[:160]):
        ids = ids_of(payload)
        checks.add(g, "S1 A 用例不命中（不把 s02 的成功交给 s03）",
                   "cas.SYN-op.two-updates.0001" not in ids, f"实际 {ids}")
        by_id = {i["case_id"]: i for i in payload["items"]}
        item = by_id.get("cas.SYN-op.binding-other-step.0002")
        if checks.add(g, "S1 B 用例按其声明命中", item is not None, f"实际 {ids}"):
            ops = op_of(item)
            checks.add(g, "S1 B 用例的目标操作是它声明的 s02",
                       bool(ops) and ops[0]["step_id"].endswith(".s02"),
                       json.dumps(ops, ensure_ascii=False)[:160])
    rc, payload, err, _ = runner.atoms(
        [update, overlong, "--step-anchor", "sql~^UPDATE", "--step-mode", "anchor",
         "--step-cond", "errno=none", "--step-cond", "phase=write"])
    if checks.add(g, "S1 整例共现查询可用", rc == 0 and payload is not None, err[:160]):
        checks.add(g, "S1 整例共现确实会误命中（反例存在）",
                   "cas.SYN-op.two-updates.0001" in ids_of(payload), f"实际 {ids_of(payload)}")

    # S2 被拒操作：只有声明了该输入的 A（s03）与 D（s04）可以命中，且目标操作就是各自那一步
    rc, payload, err, _ = runner.atoms(
        [update, overlong, "--step-anchor", "sql~^UPDATE", "--step-mode", "operation",
         "--step-cond", "errno=1406", "--step-cond", "affected=none", "--with-steps"])
    if checks.add(g, "S2 合成被拒查询可用", rc == 0 and payload is not None, err[:160]):
        checks.add(g, "S2 只命中声明了该输入的 A 与 D",
                   ids_of(payload) == ["cas.SYN-op.pre-post.0004",
                                       "cas.SYN-op.two-updates.0001"],
                   f"实际 {ids_of(payload)}")
        by_id = {i["case_id"]: i for i in payload["items"]}
        for cid, tail in (("cas.SYN-op.two-updates.0001", ".s03"),
                          ("cas.SYN-op.pre-post.0004", ".s04")):
            ops = op_of(by_id.get(cid, {}))
            checks.add(g, f"S2 {cid} 的目标操作是 {tail}",
                       bool(ops) and ops[0]["step_id"].endswith(tail),
                       json.dumps(ops, ensure_ascii=False)[:160])

    # S3 B 用例：超长输入登记在成功步骤上，被拒操作不得命中
    rc, payload, err, _ = runner.atoms(
        [update, overlong, "--step-anchor", "sql~^UPDATE", "--step-mode", "operation",
         "--step-cond", "errno=1406", "--step-cond", "phase=write"])
    if checks.add(g, "S3 查询可用", rc == 0 and payload is not None, err[:160]):
        checks.add(g, "S3 绑定声明在别的步骤上 → 被拒操作不命中",
                   "cas.SYN-op.binding-other-step.0002" not in ids_of(payload),
                   f"实际 {ids_of(payload)}")
        stats = (payload.get("gap") or {}).get("step_conditions") or {}
        detail = json.dumps(stats, ensure_ascii=False)
        checks.add(g, "S3 缺口统计解释了绑定步骤不覆盖目标操作",
                   "binding_steps_not_covering_operation" in detail
                   or "no_precise_binding" in detail, detail[:240])

    # S4 C 用例：["all"] 输入绑定不得用于同一次操作
    rc, payload, err, _ = runner.atoms(
        [update, overlong, "--step-anchor", "sql~^UPDATE", "--step-mode", "operation",
         "--step-cond", "errno=1406", "--step-cond", "phase=write"])
    if checks.add(g, "S4 查询可用", rc == 0 and payload is not None, err[:160]):
        checks.add(g, "S4 声明全部步骤的输入绑定不得命中",
                   "cas.SYN-op.all-steps-input.0003" not in ids_of(payload),
                   f"实际 {ids_of(payload)}")
        stats = json.dumps((payload.get("gap") or {}).get("step_conditions") or {},
                           ensure_ascii=False)
        checks.add(g, "S4 缺口统计标出 all 声明被拒", "all" in stats, stats[:240])

    # S5 D 用例：前后读回用独立范围（不在输入绑定步骤里）
    rc, payload, err, _ = runner.atoms(
        [update, overlong, "--step-anchor", "sql~^UPDATE", "--step-mode", "operation",
         "--step-cond", "errno=1406", "--step-cond", "pre:phase=read",
         "--step-cond", "post:phase=read", "--with-steps"])
    if checks.add(g, "S5 查询可用", rc == 0 and payload is not None, err[:160]):
        by_id = {i["case_id"]: i for i in payload["items"]}
        item = by_id.get("cas.SYN-op.pre-post.0004")
        if checks.add(g, "S5 D 用例命中（前后读回不受输入绑定步骤限制）", item is not None,
                      f"实际 {ids_of(payload)}"):
            picked = item.get("step_matches") or {}
            checks.add(g, "S5 之前读回是 s03",
                       picked.get("pre:phase=read") == ["cas.SYN-op.pre-post.0004.s03"],
                       picked.get("pre:phase=read"))
            checks.add(g, "S5 之后读回是 s05",
                       picked.get("post:phase=read") == ["cas.SYN-op.pre-post.0004.s05"],
                       picked.get("post:phase=read"))

    # S6 参数约束：没有实体级条件 / 与 --entity-group 同用都必须报错退出
    rc, payload, err = runner.cli(["atoms", update, "--step-anchor", "sql~^UPDATE",
                                   "--step-mode", "operation", "--step-cond", "errno=none"],
                                  expect_rc=None)
    checks.add(g, "S6 没有实体级条件时严格模式拒绝执行（原因写明）",
               rc != 0 and "实体级条件" in err, f"exit={rc} {err[-160:]}")
    rc, payload, err = runner.cli(["atoms", update, overlong, "--step-anchor", "sql~^UPDATE",
                                   "--step-mode", "operation",
                                   "--entity-group", "g1:subject:fac.syn.x=lvl.syn.x.a"],
                                  expect_rc=None)
    checks.add(g, "S6 与 --entity-group 同用时严格模式拒绝执行（原因写明）",
               rc != 0 and "entity-group" in err, f"exit={rc} {err[-160:]}")
    rc, payload, err = runner.cli(["atoms", update, overlong, "--step-mode", "operation"],
                                  expect_rc=None)
    checks.add(g, "S6 没有 --step-anchor 时严格模式拒绝执行（原因写明）",
               rc != 0 and "step-anchor" in err, f"exit={rc} {err[-160:]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=("real", "synthetic"))
    ap.add_argument("--legacy-operation", action="store_true",
                    help="负测：打开 KB8022_LEGACY_OPERATION=1，断言必须失败（脚本非零退出）")
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()

    checks = Checks()
    commands = []
    if args.only in (None, "real"):
        runner = Runner(legacy_operation=args.legacy_operation)
        real_checks(checks, runner)
        commands += runner.commands
    if args.only in (None, "synthetic"):
        with tempfile.TemporaryDirectory(prefix="fix04-op-") as tmp:
            index = Path(tmp) / "synthetic.sqlite"
            con = build_synthetic_index(index)
            synthetic_cases(con)
            con.close()
            runner = Runner(index=index, legacy_operation=args.legacy_operation)
            synthetic_checks(checks, runner)
            commands += runner.commands

    failed = checks.failed
    report = {
        "task": "fix-04 B04 同一次操作检索",
        "legacy_operation": bool(args.legacy_operation),
        "total": len(checks.rows), "failed": len(failed),
        "checks": checks.rows, "commands": commands,
    }
    if not args.no_write:
        OUT.mkdir(parents=True, exist_ok=True)
        name = "B04-same-operation-legacy.json" if args.legacy_operation else "B04-same-operation.json"
        (OUT / name).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf8")
    for row in checks.rows:
        print(("PASS " if row["ok"] else "FAIL ") + f"[{row['group']}] {row['check']}"
              + ("" if row["ok"] else f"  ← {row['detail']}"))
    print(f"\n{len(checks.rows) - len(failed)}/{len(checks.rows)} 通过"
          + ("（负测模式：预期出现失败）" if args.legacy_operation else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
