"""fix-04 B05：步骤与结论筛选（先失败回归测试，后修复验证）。

    python3 -B checks/fix04_step_filters.py                    # 全部检查，退出码即结论
    python3 -B checks/fix04_step_filters.py --only real
    python3 -B checks/fix04_step_filters.py --only synthetic
    python3 -B checks/fix04_step_filters.py --legacy-fallback
        # 负测：打开 lookup.py 的 KB8022_LEGACY_MATCHED_FALLBACK=1（恢复修复前
        #       「matched 静默退回全例 / ["all"] 不展开」的行为），同一批断言必须失败
        #       → 本脚本必须以非零退出。
    python3 -B checks/fix04_step_filters.py --no-write

只读：只调用 `lookup.py` 查询；合成夹具写在临时目录（KB8022_INDEX），不触碰
build/kb-8022.sqlite、evidence/、plans/ 与任何封存产物。

B05 合同（fix-04 交接书）：
- 绑定 steps 里的 ["all"] 展开为合同规定的实际步骤（contracts/terms.md §3.3：
  steps 必须是该用例内存在的步骤 ID 列表，或 "all"）；
- --step-scope matched 必须区分三种情况：没有选择绑定 / 绑定无步骤 / 绑定声明全部步骤，
  matched 不得静默退回全例；
- F-str-substring 的 context:column:^t[.]b$ 加 read，在该快照应找回 291 例；
- 同一组条件同实体，不同组有真实不同对象；
- 按 claim-status 过滤时 matched_claim_ids 与返回详情一致，全部上下文另列；
- 覆盖 T-type-date .0005 的三种状态。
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
sys.path.insert(0, str(ROOT))
from checks.fix04_same_operation import (  # noqa: E402  共用合成夹具构造器
    SYN_PKG, SYN_RUN, add_case, build_synthetic_index,
)

OUT = ROOT / "reviews" / "fix-04" / "B"
SUBSTR_COL = "context:column:^t[.]b$"
DATE_CASE = "cas.T-type-date.value-boundary.0005"
DATE_CLAIMS = {
    "verified": "clm.T-type-date.range",
    "observed": "clm.T-type-date.zero-date-observed",
    "conflict": "clm.T-type-date.lower-bound-not-enforced",
}


class Runner:
    def __init__(self, index=None, legacy_fallback=False):
        self.env = dict(os.environ)
        self.env.pop("KB8022_INDEX", None)
        self.env.pop("KB8022_LEGACY_OPERATION", None)
        if index is not None:
            self.env["KB8022_INDEX"] = str(index)
        if legacy_fallback:
            self.env["KB8022_LEGACY_MATCHED_FALLBACK"] = "1"
        self.commands = []

    def cli(self, args, expect_rc=0):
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
        return proc.returncode, payload, proc.stderr

    def atoms(self, args, limit=200):
        items, gap, pages, offset = [], None, 0, 0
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
        return 0, {"items": items, "gap": gap, "pages": pages}, "", pages


def ids_of(payload):
    return sorted(i["case_id"] for i in (payload or {}).get("items", []))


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
    g = "real"

    # F1 绑定声明 ["all"] + read：应找回 291 例，且每例都带步骤
    rc, payload, err, pages = runner.atoms(
        ["--package F-str-substring", f"--entity-cond {SUBSTR_COL}", "--step-scope matched",
         "--with-steps", "--step-cond phase=read"])
    if checks.add(g, "F1 查询可用", rc == 0 and payload is not None, f"exit={rc} {err[:120]}"):
        items = payload["items"]
        checks.add(g, "F1 找回 291 例", len(items) == 291, f"实际 {len(items)}（{pages} 页）")
        empty = [i["case_id"] for i in items if not i.get("steps")]
        checks.add(g, "F1 每例都带步骤（不再出现「291 例全部无步骤」）", not empty,
                   f"无步骤 {len(empty)} 例：{empty[:3]}")
        no_match = [i["case_id"] for i in items
                    if not ((i.get("step_matches") or {}).get("same_step"))]
        checks.add(g, "F1 每例都指出命中的 read 步骤", not no_match, f"缺 {len(no_match)}：{no_match[:3]}")
        bad = []
        for item in items[:50]:
            for step in item["steps"]:
                if step["step_id"] in ((item.get("step_matches") or {}).get("same_step") or []) \
                        and step["phase"] != "read":
                    bad.append((item["case_id"], step["step_id"], step["phase"]))
        checks.add(g, "F1 命中步骤的 phase 确实是 read", not bad, bad[:3])
        binding = (items[0].get("matched_bindings") or [{}])[0] if items else {}
        checks.add(g, "F1 绑定标出 steps_source=all 且给出展开结果",
                   binding.get("steps_source") == "all" and binding.get("steps_expanded"),
                   json.dumps({k: binding.get(k) for k in
                               ("steps", "steps_source", "steps_expanded_count")},
                              ensure_ascii=False)[:200])
        stats = (payload.get("gap") or {}).get("step_conditions") or {}
        checks.add(g, "F1 步骤统计标明 matched 范围来自 all 展开",
                   (stats.get("binding_states") or {}).get("binding_all_steps", 0) > 0,
                   json.dumps(stats.get("binding_states"), ensure_ascii=False))

    # F2 同一条件不加 read：仍 291 例，且步骤不再为空
    rc, payload, err, pages = runner.atoms(
        ["--package F-str-substring", f"--entity-cond {SUBSTR_COL}", "--step-scope matched",
         "--with-steps"])
    if checks.add(g, "F2 查询可用", rc == 0 and payload is not None, f"exit={rc} {err[:120]}"):
        checks.add(g, "F2 仍为 291 例", len(payload["items"]) == 291, len(payload["items"]))
        checks.add(g, "F2 步骤非空", all(i.get("steps") for i in payload["items"]),
                   sum(1 for i in payload["items"] if not i.get("steps")))

    # F3 没有选择任何绑定：matched 不得退回全例
    rc, payload, err, pages = runner.atoms(
        ["--package F-str-substring", "--step-scope matched", "--with-steps",
         "--step-cond phase=read"])
    if checks.add(g, "F3 查询可用", rc == 0 and payload is not None, f"exit={rc} {err[:120]}"):
        checks.add(g, "F3 没有选择绑定时不得退回全例（0 例）", ids_of(payload) == [],
                   f"实际 {len(payload['items'])} 例")
        reason = ((payload.get("gap") or {}).get("empty_reason") or "")
        checks.add(g, "F3 缺口说明写明「没有选择绑定」", "没有选择绑定" in reason, reason[:160])
        stats = (payload.get("gap") or {}).get("step_conditions") or {}
        checks.add(g, "F3 步骤统计记录 no_binding_selected",
                   (stats.get("binding_states") or {}).get("no_binding_selected", 0) > 0,
                   json.dumps(stats.get("binding_states"), ensure_ascii=False))

    # F4 显式步骤的绑定：候选步骤必须正好是声明的那些
    rc, payload, err, pages = runner.atoms(
        ["--package T-type-binary", "--entity-cond input:literal:^X'51525354'$",
         "--step-scope matched", "--with-steps", "--step-cond phase=write"])
    if checks.add(g, "F4 查询可用", rc == 0 and payload is not None, f"exit={rc} {err[:120]}"):
        by_id = {i["case_id"]: i for i in payload["items"]}
        item = by_id.get("cas.T-type-binary.txn-update-statement-failure-strict.1976")
        if checks.add(g, "F4 .1976 命中", item is not None, f"实际 {ids_of(payload)[:5]}"):
            steps = sorted(s["step_id"] for s in item["steps"])
            checks.add(g, "F4 .1976 只返回绑定声明的 s05",
                       steps == ["cas.T-type-binary.txn-update-statement-failure-strict.1976.s05"],
                       steps)
            checks.add(g, "F4 绑定标出 steps_source=explicit",
                       (item["matched_bindings"][0].get("steps_source") == "explicit"),
                       item["matched_bindings"][0].get("steps_source"))

    # F5 claim-status：matched_claim_ids 与详情一致，全部上下文另列（.0005 三种状态）
    seen = {}
    for status, claim_id in DATE_CLAIMS.items():
        rc, payload, err, pages = runner.atoms(
            ["--package T-type-date", f"--claim-status {status}", "--with-claims"])
        if not checks.add(g, f"F5 {status} 查询可用", rc == 0 and payload is not None, err[:120]):
            continue
        by_id = {i["case_id"]: i for i in payload["items"]}
        item = by_id.get(DATE_CASE)
        if not checks.add(g, f"F5 .0005 在 {status} 结果中", item is not None,
                          f"实际 {ids_of(payload)[:5]}"):
            continue
        detail_ids = [c["claim_id"] for c in item.get("claims", [])]
        matched = item.get("matched_claim_ids")
        checks.add(g, f"F5 {status}：matched_claim_ids 与详情一致",
                   matched == detail_ids == [claim_id],
                   f"matched={matched} detail={detail_ids} 期望={[claim_id]}")
        context = item.get("context_claim_ids") or []
        checks.add(g, f"F5 {status}：全部上下文另列且含另外两条结论",
                   sorted(context) == sorted(DATE_CLAIMS.values()) and claim_id in context,
                   context)
        others = {o.get("claim_id"): o.get("status") for o in (item.get("other_claims") or [])}
        expect_others = {v: k for k, v in DATE_CLAIMS.items() if v != claim_id}
        checks.add(g, f"F5 {status}：other_claims 标出被过滤结论的状态",
                   others == expect_others, f"{others} 期望 {expect_others}")
        checks.add(g, f"F5 {status}：详情里没有混入别的状态",
                   all(c["status"] == status for c in item.get("claims", [])),
                   [c["status"] for c in item.get("claims", [])])
        seen[status] = matched
    checks.add(g, "F5 三种状态给出三条不同结论",
               len({tuple(v or ()) for v in seen.values()}) == 3, seen)

    # F6 一次选中三种状态：matched_claim_ids 与详情一致，且不再有「被过滤」的上下文
    rc, payload, err, pages = runner.atoms(
        ["--package T-type-date", "--claim-status verified", "--claim-status observed",
         "--claim-status conflict", "--with-claims"])
    if checks.add(g, "F6 查询可用", rc == 0 and payload is not None, err[:120]):
        by_id = {i["case_id"]: i for i in payload["items"]}
        item = by_id.get(DATE_CASE)
        if checks.add(g, "F6 .0005 命中", item is not None, ids_of(payload)[:5]):
            checks.add(g, "F6 matched_claim_ids 与详情一致（三种状态全选）",
                       item.get("matched_claim_ids") == [c["claim_id"] for c in item["claims"]]
                       == sorted(DATE_CLAIMS.values()),
                       f"{item.get('matched_claim_ids')} / "
                       f"{[c['claim_id'] for c in item['claims']]}")
            checks.add(g, "F6 全部上下文与 matched 一致且 other_claims 为空",
                       sorted(item.get("context_claim_ids") or []) == sorted(DATE_CLAIMS.values())
                       and not item.get("other_claims"),
                       json.dumps({"matched": item.get("matched_claim_ids"),
                                   "context": item.get("context_claim_ids"),
                                   "other": item.get("other_claims")}, ensure_ascii=False))

    # F7 同一组条件同实体：实体分组的两个组必须落在真实不同的对象上
    rc, payload, err, pages = runner.atoms(
        ["--package T-type-binary", "--entity-cond subject:column:^p[.]b$",
         "--entity-cond subject:column:^p[.]g$"])
    if checks.add(g, "F7 查询可用", rc == 0 and payload is not None, err[:120]):
        checks.add(g, "F7 不同对象可以同时命中（p.b 与 p.g）", bool(payload["items"]),
                   len(payload["items"]))


def synthetic_cases(con):
    fac = "fac.syn.kind"
    # 三种绑定步骤状态 + 声明了不存在的步骤
    add_case(con, "cas.SYN-op.binding-states.0001",
             steps=[
                 {"phase": "define", "sql": "CREATE TABLE t (b BINARY(4))"},
                 {"phase": "write", "sql": "INSERT INTO t VALUES ('AB')", "affected": 1},
                 {"phase": "read", "sql": "SELECT HEX(b) FROM t", "rows": [[{"t": "str", "v": "41420000"}]]},
             ],
             bindings=[
                 {"binding_id": "cas.SYN-op.binding-states.0001.bnd.b.subject", "role": "subject",
                  "primary": True, "entity_kind": "column", "entity_ref": "t.b",
                  "decl": "BINARY(4)", "steps": "all"},
                 {"binding_id": "cas.SYN-op.binding-states.0001.bnd.none.input", "role": "input",
                  "entity_kind": "literal", "entity_ref": "'NONE'", "decl": "'NONE'",
                  "steps": [], "factors": {fac: "lvl.syn.kind.none"}},
                 {"binding_id": "cas.SYN-op.binding-states.0001.bnd.all.context", "role": "context",
                  "entity_kind": "column", "entity_ref": "t.b", "decl": "BINARY(4)",
                  "steps": ["all"], "factors": {fac: "lvl.syn.kind.all"}},
                 {"binding_id": "cas.SYN-op.binding-states.0001.bnd.explicit.input", "role": "input",
                  "entity_kind": "column", "entity_ref": "t.b", "decl": "BINARY(4)",
                  "steps": ["cas.SYN-op.binding-states.0001.s02"],
                  "factors": {fac: "lvl.syn.kind.explicit"}},
                 {"binding_id": "cas.SYN-op.binding-states.0001.bnd.ghost.input", "role": "input",
                  "entity_kind": "literal", "entity_ref": "'GHOST'", "decl": "'GHOST'",
                  "steps": ["cas.SYN-op.binding-states.0001.s99"],
                  "factors": {fac: "lvl.syn.kind.ghost"}},
             ])

    # 同一对象两个绑定（subject + context 都指向 t.b）
    add_case(con, "cas.SYN-op.same-object.0002",
             steps=[
                 {"phase": "define", "sql": "CREATE TABLE t (b BINARY(4))"},
                 {"phase": "read", "sql": "SELECT HEX(b) FROM t", "rows": []},
             ],
             bindings=[
                 {"binding_id": "cas.SYN-op.same-object.0002.bnd.b.subject", "role": "subject",
                  "primary": True, "entity_kind": "column", "entity_ref": "t.b",
                  "decl": "BINARY(4)", "steps": "all", "factors": {fac: "lvl.syn.kind.subject"}},
                 {"binding_id": "cas.SYN-op.same-object.0002.bnd.b.context", "role": "context",
                  "entity_kind": "column", "entity_ref": "t.b", "decl": "BINARY(4)",
                  "steps": ["all"], "factors": {fac: "lvl.syn.kind.context"}},
             ])

    # 真实不同的两个对象（父列 p.b 与子列 c.b）
    add_case(con, "cas.SYN-op.two-objects.0003",
             steps=[
                 {"phase": "define", "sql": "CREATE TABLE p (b BINARY(4))"},
                 {"phase": "read", "sql": "SELECT HEX(b) FROM p", "rows": []},
             ],
             bindings=[
                 {"binding_id": "cas.SYN-op.two-objects.0003.bnd.p.subject", "role": "subject",
                  "primary": True, "entity_kind": "column", "entity_ref": "p.b",
                  "decl": "BINARY(4)", "steps": "all", "factors": {fac: "lvl.syn.kind.subject"}},
                 {"binding_id": "cas.SYN-op.two-objects.0003.bnd.c.context", "role": "context",
                  "entity_kind": "column", "entity_ref": "c.b", "decl": "BINARY(4)",
                  "steps": ["all"], "factors": {fac: "lvl.syn.kind.context"}},
             ])

    # 同一组两个条件落在同一对象的两个不同绑定上 → 不算「同实体」
    add_case(con, "cas.SYN-op.split-group.0004",
             steps=[
                 {"phase": "define", "sql": "CREATE TABLE t (b BINARY(4))"},
                 {"phase": "read", "sql": "SELECT HEX(b) FROM t", "rows": []},
             ],
             bindings=[
                 {"binding_id": "cas.SYN-op.split-group.0004.bnd.b1.subject", "role": "subject",
                  "primary": True, "entity_kind": "column", "entity_ref": "t.b",
                  "decl": "BINARY(4)", "steps": "all", "factors": {fac: "lvl.syn.kind.subject"}},
                 {"binding_id": "cas.SYN-op.split-group.0004.bnd.b2.input", "role": "input",
                  "entity_kind": "column", "entity_ref": "t.b", "decl": "BINARY(4)",
                  "steps": ["all"], "factors": {fac: "lvl.syn.kind.context"}},
             ])

    # 结论状态：三条不同状态 + 一条被替代结论
    case_id = "cas.SYN-op.claims.0005"
    add_case(con, case_id,
             steps=[
                 {"phase": "define", "sql": "CREATE TABLE t (b BINARY(4))"},
                 {"phase": "read", "sql": "SELECT HEX(b) FROM t", "rows": []},
             ],
             bindings=[
                 {"binding_id": f"{case_id}.bnd.b.subject", "role": "subject", "primary": True,
                  "entity_kind": "column", "entity_ref": "t.b", "decl": "BINARY(4)",
                  "steps": "all"},
             ])
    for claim_id, status, superseded in (
            ("clm.SYN.verified", "verified", None),
            ("clm.SYN.observed", "observed", None),
            ("clm.SYN.conflict", "conflict", None),
            ("clm.SYN.legacy", "conflict", ["clm.SYN.conflict"])):
        con.execute("INSERT INTO claims(claim_id, package, statement, status, "
                    "independent_criterion, criterion_note, conflict_basis, conditions_json, "
                    "scope_json, notes_json, approved_by, run_id) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (claim_id, SYN_PKG, f"合成结论 {claim_id}（不是数据库事实）", status, 1,
                     None, None, "[]", "{}", "[]", "synthetic", SYN_RUN))
        con.execute("INSERT INTO claim_meta(claim_id, assertion_scope, evidence_contract, "
                    "downgrade_json, evidence_use_contract, evidence_uses_json, historical, "
                    "applicable_version, adjudication_json, superseded_by_json, supersedes_json) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (claim_id, "behavior", None, None, None, None,
                     1 if superseded else 0, "8.0.22" if not superseded else "历史解释",
                     None, json.dumps(superseded or []), "[]"))
        con.execute("INSERT INTO claim_links(claim_id, run_id, case_id, step_id, use) "
                    "VALUES (?,?,?,?,?)",
                    (claim_id, SYN_RUN, case_id, f"{case_id}.s02", "support"))
        con.execute("INSERT INTO claim_step_evidence(claim_id, package, run_id, case_id, step_id, "
                    "phase, sql, expected_json, actual_json, verdict, terminal_state, "
                    "selector_json, note, use, executed, skip_reason) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (claim_id, SYN_PKG, SYN_RUN, case_id, f"{case_id}.s02", "read",
                     "SELECT HEX(b) FROM t", "null", "null", "match", "as_expected", None,
                     "合成", "support", 1, None))
    con.commit()


def synthetic_checks(checks, runner):
    g = "synthetic"

    # G1 绑定无步骤 → 不得命中，且必须说明原因
    rc, payload, err, _ = runner.atoms(
        ["--entity-cond input:literal:^'NONE'$", "--step-scope matched", "--with-steps",
         "--step-cond phase=read"])
    if checks.add(g, "G1 查询可用", rc == 0 and payload is not None, err[:160]):
        checks.add(g, "G1 绑定无步骤 → 0 例", ids_of(payload) == [], ids_of(payload))
        reason = ((payload.get("gap") or {}).get("empty_reason") or "")
        checks.add(g, "G1 缺口说明写明绑定无步骤", "无步骤" in reason, reason[:160])
        stats = (payload.get("gap") or {}).get("step_conditions") or {}
        checks.add(g, "G1 步骤统计记录 binding_no_steps",
                   (stats.get("binding_states") or {}).get("binding_no_steps", 0) > 0,
                   json.dumps(stats.get("binding_states"), ensure_ascii=False))

    # G2 声明不存在的步骤 → 不得命中，且必须报告缺失
    rc, payload, err, _ = runner.atoms(
        ["--entity-cond input:literal:^'GHOST'$", "--step-scope matched", "--with-steps",
         "--step-cond phase=read"])
    if checks.add(g, "G2 查询可用", rc == 0 and payload is not None, err[:160]):
        checks.add(g, "G2 声明不存在的步骤 → 0 例", ids_of(payload) == [], ids_of(payload))
        stats = json.dumps((payload.get("gap") or {}).get("step_conditions") or {},
                           ensure_ascii=False)
        checks.add(g, "G2 报告声明步骤缺失", "missing" in stats or "缺失" in stats, stats[:240])

    # G3 ["all"] 展开 → read 命中
    rc, payload, err, _ = runner.atoms(
        ["--entity-cond context:column:^t[.]b$", "--step-scope matched", "--with-steps",
         "--step-cond phase=read"])
    if checks.add(g, "G3 查询可用", rc == 0 and payload is not None, err[:160]):
        checks.add(g, "G3 all 展开后 read 命中",
                   "cas.SYN-op.binding-states.0001" in ids_of(payload), ids_of(payload))
        item = {i["case_id"]: i for i in payload["items"]}.get("cas.SYN-op.binding-states.0001")
        if item:
            checks.add(g, "G3 all 展开覆盖用例内全部步骤",
                       len(item["steps"]) == 3, [s["step_id"] for s in item["steps"]])

    # G4 显式步骤绑定 → 只返回声明步骤
    rc, payload, err, _ = runner.atoms(
        ["--entity-cond input:column:^t[.]b$", "--step-scope matched", "--with-steps",
         "--step-cond phase=write"])
    if checks.add(g, "G4 查询可用", rc == 0 and payload is not None, err[:160]):
        checks.add(g, "G4 显式步骤绑定只命中 write",
                   "cas.SYN-op.binding-states.0001" in ids_of(payload), ids_of(payload))
        item = {i["case_id"]: i for i in payload["items"]}.get("cas.SYN-op.binding-states.0001")
        if item:
            checks.add(g, "G4 只返回 s02",
                       [s["step_id"] for s in item["steps"]]
                       == ["cas.SYN-op.binding-states.0001.s02"],
                       [s["step_id"] for s in item["steps"]])

    # G5 没有选择绑定 → 0 例并说明
    rc, payload, err, _ = runner.atoms(
        ["--step-scope matched", "--with-steps", "--step-cond phase=read"])
    if checks.add(g, "G5 查询可用", rc == 0 and payload is not None, err[:160]):
        checks.add(g, "G5 没有选择绑定 → 0 例", ids_of(payload) == [], ids_of(payload))
        reason = ((payload.get("gap") or {}).get("empty_reason") or "")
        checks.add(g, "G5 缺口说明写明没有选择绑定", "没有选择绑定" in reason, reason[:160])

    # G6 实体分组：两个组必须落在真实不同的对象上
    rc, payload, err, _ = runner.atoms(
        ["--entity-group g1:subject:fac.syn.kind=lvl.syn.kind.subject",
         "--entity-group g2:context:fac.syn.kind=lvl.syn.kind.context"])
    if checks.add(g, "G6 查询可用", rc == 0 and payload is not None, err[:160]):
        checks.add(g, "G6 不同对象命中", "cas.SYN-op.two-objects.0003" in ids_of(payload),
                   ids_of(payload))
        checks.add(g, "G6 同一对象的两个绑定不算不同对象",
                   "cas.SYN-op.same-object.0002" not in ids_of(payload), ids_of(payload))
        by_id = {i["case_id"]: i for i in payload["items"]}
        item = by_id.get("cas.SYN-op.two-objects.0003")
        if item:
            groups = (payload.get("gap") or {}).get("entity_groups") or []
            checks.add(g, "G6 分组统计给出两组的候选",
                       len(groups) == 2 and all(gr["candidates"] > 0 for gr in groups),
                       json.dumps(groups, ensure_ascii=False)[:200])

    # G7 同一组的两个条件必须落在同一个绑定上
    rc, payload, err, _ = runner.atoms(
        ["--entity-group g1:subject:fac.syn.kind=lvl.syn.kind.subject",
         "--entity-group g1:input:fac.syn.kind=lvl.syn.kind.context"])
    if checks.add(g, "G7 查询可用", rc == 0 and payload is not None, err[:160]):
        checks.add(g, "G7 同组两个条件落在同一对象的两个绑定 → 不命中",
                   "cas.SYN-op.split-group.0004" not in ids_of(payload), ids_of(payload))

    # G8 claim-status 过滤与全部上下文
    for status, expect in (("verified", ["clm.SYN.verified"]),
                           ("observed", ["clm.SYN.observed"]),
                           ("conflict", ["clm.SYN.conflict"])):
        rc, payload, err, _ = runner.atoms([f"--claim-status {status}", "--with-claims"])
        if not checks.add(g, f"G8 {status} 查询可用", rc == 0 and payload is not None, err[:160]):
            continue
        item = {i["case_id"]: i for i in payload["items"]}.get("cas.SYN-op.claims.0005")
        if not checks.add(g, f"G8 {status} 命中", item is not None, ids_of(payload)):
            continue
        checks.add(g, f"G8 {status}：matched_claim_ids 与详情一致且已排除被替代结论",
                   item.get("matched_claim_ids") == [c["claim_id"] for c in item["claims"]]
                   == expect,
                   f"{item.get('matched_claim_ids')} / {[c['claim_id'] for c in item['claims']]}")
        checks.add(g, f"G8 {status}：全部上下文另列（含被替代与其它状态）",
                   set(item.get("context_claim_ids") or [])
                   == {"clm.SYN.verified", "clm.SYN.observed", "clm.SYN.conflict",
                       "clm.SYN.legacy"},
                   item.get("context_claim_ids"))
    rc, payload, err, _ = runner.atoms(
        ["--claim-status conflict", "--with-claims", "--include-superseded"])
    if checks.add(g, "G8 include-superseded 查询可用", rc == 0 and payload is not None, err[:160]):
        item = {i["case_id"]: i for i in payload["items"]}.get("cas.SYN-op.claims.0005")
        if checks.add(g, "G8 include-superseded 命中", item is not None, ids_of(payload)):
            checks.add(g, "G8 include-superseded 时历史解释回到 matched_claim_ids",
                       set(item.get("matched_claim_ids") or [])
                       == {"clm.SYN.conflict", "clm.SYN.legacy"},
                       item.get("matched_claim_ids"))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=("real", "synthetic"))
    ap.add_argument("--legacy-fallback", action="store_true",
                    help="负测：打开 KB8022_LEGACY_MATCHED_FALLBACK=1，断言必须失败")
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()

    checks = Checks()
    commands = []
    if args.only in (None, "real"):
        runner = Runner(legacy_fallback=args.legacy_fallback)
        real_checks(checks, runner)
        commands += runner.commands
    if args.only in (None, "synthetic"):
        with tempfile.TemporaryDirectory(prefix="fix04-step-") as tmp:
            index = Path(tmp) / "synthetic.sqlite"
            con = build_synthetic_index(index)
            synthetic_cases(con)
            con.close()
            runner = Runner(index=index, legacy_fallback=args.legacy_fallback)
            synthetic_checks(checks, runner)
            commands += runner.commands

    failed = checks.failed
    report = {
        "task": "fix-04 B05 步骤与结论筛选",
        "legacy_fallback": bool(args.legacy_fallback),
        "total": len(checks.rows), "failed": len(failed),
        "checks": checks.rows, "commands": commands,
    }
    if not args.no_write:
        OUT.mkdir(parents=True, exist_ok=True)
        name = ("B05-step-filters-legacy.json" if args.legacy_fallback
                else "B05-step-filters.json")
        (OUT / name).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf8")
    for row in checks.rows:
        print(("PASS " if row["ok"] else "FAIL ") + f"[{row['group']}] {row['check']}"
              + ("" if row["ok"] else f"  ← {row['detail']}"))
    print(f"\n{len(checks.rows) - len(failed)}/{len(checks.rows)} 通过"
          + ("（负测模式：预期出现失败）" if args.legacy_fallback else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
