"""Execute a frozen plan against a fresh isolated MySQL 8.0.22 instance (B18).

    python3 -m lab.mysql8022.run --package F-str-substring [--shard N] [--resume RUN_DIR]

Guarantees:
- the plan is read from plans/8022/<package>.json; planning never happens here
- the target version is checked before any business SQL; a rejected build stops the run
- every case runs on its own connection, so session state cannot leak between cases
- each case is appended to cases.jsonl immediately, so an interrupted run can resume
- the run directory is sealed atomically and never overwritten

Conflict cases (expect=conflict) carry an optional ``conflict_target`` declaration
in the plan; see ``_conflict_target`` for the accepted shape.  Without it a
conflict case can never be recorded as ``as_expected`` (fix-03 task 02).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

from lab.mysql8022 import archive as A
from lab.mysql8022 import bounds as B
from lab.mysql8022 import instance as I
from lab.mysql8022 import steps as S
from lab.mysql8022 import version as V

ROOT = Path(__file__).resolve().parents[2]
PLANS = ROOT / "plans" / "8022"
DEFAULT_EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
DB_NAME = "kb_run"
RESET_SQL = "DROP TABLE IF EXISTS t"


def sha256_file(path):
    return A.sha256_file(path)


def load_plan(package):
    path = PLANS / f"{package}.json"
    if not path.is_file():
        raise SystemExit(f"缺少计划文件：{path}（先运行 python3 -m tools.plan_expand.expand --package {package}）")
    plan = json.loads(path.read_text(encoding="utf-8"))
    if plan.get("package") != package:
        raise SystemExit(f"计划文件包名不一致：{plan.get('package')} != {package}")
    if plan.get("target") != "8.0.22":
        raise SystemExit(f"计划目标版本不是 8.0.22：{plan.get('target')}")
    return plan, path


def new_run_id(package):
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    suffix = hashlib.sha256(f"{package}{ts}{time.time_ns()}".encode()).hexdigest()[:4]
    return f"run.{package}.{ts}.{suffix}"


def server_environment(conn):
    with conn.cursor() as cur:
        cur.execute("""SELECT VERSION(), @@version_comment, @@version_compile_os,
                              @@version_compile_machine, @@sql_mode, @@character_set_client,
                              @@character_set_connection, @@collation_connection,
                              @@character_set_database, @@collation_database,
                              @@character_set_server, @@collation_server,
                              @@innodb_page_size, @@innodb_strict_mode, @@lower_case_table_names,
                              @@time_zone, @@system_time_zone, @@skip_networking, @@port,
                              @@max_allowed_packet, @@transaction_isolation, @@autocommit""")
        row = cur.fetchone()
        names = [d[0] for d in cur.description]
    return dict(zip(names, row))


def _skipped_record(case, step, index, broken, records):
    return {
        "step_id": f"{case['case_id']}.s{index:02d}",
        "sql": step["sql"],
        "expected": step.get("expected"),
        "phase": step.get("phase", "sql"),
        "basis": step.get("basis"),
        "errno": None,
        "message": None,
        "error_kind": "none",
        "sqlstate": None,
        "sqlstate_available": False,
        "sqlstate_note": S.SQLSTATE_NOTE,
        "affected": None,
        "rows": None,
        "fields": None,
        "truncated": False,
        "diagnostics": [],
        "diagnostics_count": None,
        "diagnostics_truncated": False,
        "diagnostics_max_retained": None,
        "diagnostics_detail_limit": None,
        "diagnostics_error": None,
        "diagnostics_source_unclear": False,
        "ms": None,
        "verdict": "skipped",
        "checks": [],
        "skipped": True,
        "skip_reason": f"依赖步骤 {broken} 未成功，跳过本步骤",
    }


def _step_status(record):
    if record.get("skipped"):
        return "skipped"
    if record.get("program_error"):
        return "program"
    if record.get("error_kind") == "environment":
        return "environment"
    if record.get("errno"):
        return "failed"
    return "ok"


def execute_case(conn_factory, case, bounds):
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    records = []
    statuses = {}
    conn = conn_factory()
    connection_broken = False
    try:
        with conn.cursor() as cur:
            cur.execute(f"USE {DB_NAME}")
            for sql in (case.get("reset_sql") or [RESET_SQL]):
                rec = S.execute(cur, sql, {}, bounds.max_rows)
                rec["phase"] = "reset"
                records.append(rec)
            for key, value in sorted((case.get("session") or {}).items()):
                rec = S.execute(cur, f"SET SESSION {key}={value}", {}, bounds.max_rows)
                rec["phase"] = "session"
                records.append(rec)
            for index, step in enumerate(case["steps"], 1):
                # 清理步骤必须执行：即使被测主体失败也不能跳过（审计要求）
                requires = [] if step.get("phase") == "cleanup" else (step.get("requires") or [])
                broken = [r for r in requires if statuses.get(r) in
                          ("failed", "skipped", "environment", "program")]
                if connection_broken:
                    rec = _skipped_record(case, step, index, ["连接已断开"], records)
                elif broken:
                    rec = _skipped_record(case, step, index, broken, records)
                else:
                    rec = S.execute(cur, step["sql"], step.get("expected"), bounds.max_rows)
                    rec["phase"] = step.get("phase", "sql")
                    rec["step_id"] = f"{case['case_id']}.s{index:02d}"
                    if step.get("basis"):
                        rec["basis"] = step["basis"]
                    if rec.get("error_kind") == "environment":
                        connection_broken = True
                statuses[index] = _step_status(rec)
                records.append(rec)
            if not connection_broken:
                for sql in (case.get("cleanup_sql") or [RESET_SQL]):
                    rec = S.execute(cur, sql, {}, bounds.max_rows)
                    rec["phase"] = "cleanup"
                    records.append(rec)
            else:
                records.append({
                    "step_id": f"{case['case_id']}.cleanup", "sql": "（连接已断开，清理未执行）",
                    "expected": {}, "phase": "cleanup", "errno": None, "message": None,
                    "error_kind": "environment", "verdict": "skipped", "skipped": True,
                    "skip_reason": "连接已断开，清理未执行", "diagnostics": [], "checks": [],
                    "diagnostics_count": None, "diagnostics_truncated": False,
                    "diagnostics_max_retained": None, "diagnostics_detail_limit": None,
                    "diagnostics_error": None, "diagnostics_source_unclear": False,
                    "rows": None, "fields": None, "affected": None, "ms": None,
                    "truncated": False, "sqlstate": None, "sqlstate_available": False,
                    "sqlstate_note": S.SQLSTATE_NOTE,
                })
    finally:
        try:
            conn.close()
        except Exception:
            pass
    return records, started


def _main_steps(records):
    return [r for r in records if r.get("phase") not in ("reset", "session", "cleanup")]


SUBSTANTIVE_KEYS = ("rows", "rows_count", "error_class", "diagnostic_codes", "warning_subset",
                    "fields", "affected", "warnings", "diagnostics_empty")


def _has_substantive(main):
    """是否存在实质判据：断言了具体结果（行、错误类别、诊断码、影响行数等）。

    空 `{}` 或 `{"errno": 0}` 只说明「该语句未报错」，属于接受级判据，
    不能用来支撑行为级结论（审计要求：不能用准备步骤成功证明业务结果）。
    """
    for rec in main:
        exp = rec.get("expected")
        if not isinstance(exp, dict) or rec.get("skipped"):
            continue
        if any(key in exp for key in SUBSTANTIVE_KEYS):
            return True
        if isinstance(exp.get("errno"), int) and exp["errno"] != 0:
            return True
    return False


def _reject_target(case, main):
    """返回 (目标步骤在主步骤中的序号, 该步骤记录)；无法确定时返回 (None, None)。"""
    declared = case.get("reject_step")
    if declared is not None:
        for offset, rec in enumerate(main, 1):
            if rec.get("step_id", "").endswith(f".s{declared:02d}"):
                return offset, rec
        return None, None
    candidates = [(offset, rec) for offset, rec in enumerate(main, 1)
                  if isinstance(rec.get("expected"), dict)
                  and ("errno" in rec["expected"] or "error_class" in rec["expected"])]
    if not candidates:
        return None, None
    return candidates[-1]


OUTCOME_ALIASES = {"reject": "rejected", "rejected": "rejected", "success": "success",
                   "succeeded": "success", "ok": "success"}
CONFLICT_PREDICATE_KEYS = ("rows", "rows_count", "fields", "field_type_codes", "affected",
                           "warnings", "warning_subset", "diagnostic_codes", "diagnostics_empty")


def _normalize_outcome(value):
    """把计划里写的 outcome 归一为 rejected / success；无法识别时返回 None。"""
    if not isinstance(value, str):
        return None
    return OUTCOME_ALIASES.get(value.strip().lower())


def _locate_step(reference, main):
    """按序号（从 1 开始）或 step_id 定位主步骤；越界或找不到返回 None。"""
    if isinstance(reference, bool):
        return None
    if isinstance(reference, int):
        return reference if 1 <= reference <= len(main) else None
    if isinstance(reference, str):
        for index, rec in enumerate(main, 1):
            if rec.get("step_id") == reference:
                return index
        match = re.search(r"\.s(\d+)$", reference)
        if match:
            index = int(match.group(1))
            return index if 1 <= index <= len(main) else None
    return None


def _conflict_target(case, main):
    """解析分歧用例的目标步骤声明（fix-03 任务 02）。

    计划里的 ``conflict_target`` 形如::

        {"step": 2, "phase": "define", "outcome": "rejected", "errno": 1362,
         "predicates": {"rows_count": 0},
         "state_checks": [{"step": 3, "phase": "observe",
                           "expected": {"rows": [[{"t": "int", "v": 0}]]}}]}

    - ``step``          主步骤序号（从 1 开始）或完整 step_id，必填
    - ``phase``         目标步骤必须处于的阶段，必填（同错误号错阶段不算通过）
    - ``outcome``       rejected / success，必填
    - ``errno``         允许的错误号（整数或整数列表）；``error_class`` 为等价写法。
                        outcome=rejected 时二者必须给出一个，仅声明 rejected 不算判据
    - ``predicates``    对目标步骤本身的可复算谓词（rows / rows_count / affected / 诊断等）
    - ``state_checks``  “状态不变”一类的附加步骤：必须是已执行、阶段相符且谓词成立的步骤

    outcome=success 时必须至少给出一个可复算谓词或 state_checks，否则只能证明
    “语句没报错”，不足以判定通过。

    返回字典：declared / raw / errors / index / record / outcome / phase /
    errnos / error_class / predicates / state_checks。
    """
    raw = case.get("conflict_target")
    result = {"declared": raw is not None, "raw": raw, "errors": [], "index": None,
              "record": None, "outcome": None, "phase": None, "errnos": None,
              "error_class": None, "predicates": {}, "state_checks": [],
              "reference": None}
    if raw is None:
        return result
    if not isinstance(raw, dict):
        result["errors"].append("conflict_target 必须是对象")
        return result
    result["reference"] = raw.get("step", raw.get("step_id"))
    result["sql_contains"] = raw.get("sql_contains")
    if result["reference"] is None:
        result["errors"].append("缺少 step / step_id")
    else:
        result["index"] = _locate_step(result["reference"], main)
        if result["index"] is None:
            result["errors"].append(f"目标步骤 {result['reference']!r} 不在主步骤范围内")
        else:
            result["record"] = main[result["index"] - 1]
            anchor = result["sql_contains"]
            if anchor is not None:
                if not isinstance(anchor, str) or not anchor:
                    result["errors"].append("sql_contains 必须是非空字符串")
                elif anchor not in (result["record"].get("sql") or ""):
                    # 防止「目标步骤选错」：声明的锚点必须出现在目标步骤 SQL 里
                    result["errors"].append(
                        f"目标步骤 SQL 不包含 sql_contains 锚点 {anchor!r}："
                        f"{(result['record'].get('sql') or '')[:60]}")
    phase = raw.get("phase")
    if not isinstance(phase, str) or not phase:
        result["errors"].append("缺少 phase（目标步骤必须声明阶段）")
    else:
        result["phase"] = phase
    outcome = _normalize_outcome(raw.get("outcome"))
    if outcome is None:
        result["errors"].append(f"outcome={raw.get('outcome')!r} 不是 rejected / success")
    else:
        result["outcome"] = outcome
    errnos = raw.get("errno")
    if errnos is not None:
        values = errnos if isinstance(errnos, (list, tuple, set)) else [errnos]
        if not values or any(isinstance(v, bool) or not isinstance(v, int) or v == 0
                             for v in values):
            result["errors"].append("errno 必须是非零整数或非零整数列表")
        else:
            result["errnos"] = sorted(set(values))
    error_class = raw.get("error_class")
    if error_class is not None:
        if not isinstance(error_class, str) or error_class not in S.ERROR_CLASSES:
            result["errors"].append(f"未知的错误类别：{error_class!r}")
        else:
            result["error_class"] = error_class
    if errnos is not None and error_class is not None:
        result["errors"].append("errno 与 error_class 不能同时声明")
    if outcome == "rejected" and result["errnos"] is None and result["error_class"] is None:
        result["errors"].append("outcome=rejected 时必须声明 errno 或 error_class，"
                                "仅声明被拒绝不足以判定通过")
    predicates = raw.get("predicates") or {}
    if not isinstance(predicates, dict):
        result["errors"].append("predicates 必须是对象")
    else:
        unknown = sorted(set(predicates) - set(CONFLICT_PREDICATE_KEYS))
        if unknown:
            result["errors"].append(f"predicates 含未知判据键 {unknown}")
        else:
            result["predicates"] = dict(predicates)
    checks = raw.get("state_checks") or []
    if not isinstance(checks, list):
        result["errors"].append("state_checks 必须是列表")
    else:
        for item in checks:
            if not isinstance(item, dict):
                result["errors"].append("state_checks 的每一项必须是对象")
                continue
            index = _locate_step(item.get("step", item.get("step_id")), main)
            expected = item.get("expected")
            if index is None:
                result["errors"].append(
                    f"state_checks 指向的步骤 {item.get('step', item.get('step_id'))!r} 不在主步骤范围内")
                continue
            if not isinstance(expected, dict) or not expected:
                result["errors"].append("state_checks 的每一项必须给出 expected 判据")
                continue
            unknown = sorted(set(expected) - set(CONFLICT_PREDICATE_KEYS))
            if unknown:
                result["errors"].append(f"state_checks 含未知判据键 {unknown}")
                continue
            result["state_checks"].append({"index": index, "record": main[index - 1],
                                           "phase": item.get("phase"),
                                           "expected": dict(expected),
                                           "reference": item.get("step", item.get("step_id"))})
    if outcome == "success" and not result["predicates"] and not result["state_checks"]:
        result["errors"].append("outcome=success 时必须给出 predicates 或 state_checks，"
                                "否则只能证明语句未报错")
    return result


def _eval_conflict_target(record, target):
    """目标步骤是否与声明完全一致；返回 (问题列表, 原因码集合)。

    原因码用于把「错阶段 / 错错误号 / 预期拒绝但成功 / 谓词不成立」区分开，
    供 D14 与查询端精确判断失败性质（fix-04 A03）。
    """
    problems = []
    codes = set()
    if target["phase"] and record.get("phase") != target["phase"]:
        problems.append(f"目标步骤阶段 {record.get('phase')!r} 与声明 {target['phase']!r} 不符")
        codes.add("conflict_target_phase_mismatch")
    errno = record.get("errno")
    if target["outcome"] == "rejected":
        if not errno:
            problems.append("预期目标步骤被拒绝，但该步骤没有报错")
            codes.add("conflict_target_unexpected_success")
        elif target["errnos"] is not None and errno not in target["errnos"]:
            problems.append(f"目标步骤错误号 {errno} 不在允许集合 {target['errnos']} 内")
            codes.add("conflict_target_wrong_errno")
        elif target["error_class"] is not None:
            allowed = S.ERROR_CLASSES.get(target["error_class"], set())
            if errno not in allowed:
                problems.append(f"目标步骤错误号 {errno} 不属于预期类别 {target['error_class']}"
                                f"（允许 {sorted(allowed)}）")
                codes.add("conflict_target_wrong_errno")
    elif errno:
        problems.append(f"预期目标步骤成功，但该步骤报错 errno={errno}")
        codes.add("conflict_target_unexpected_error")
    if target["predicates"]:
        verdict, checks = S.judge_predicates(record, target["predicates"])
        if verdict != "match":
            problems.append("目标步骤的可复算谓词不成立：" + short_checks(checks))
            codes.add("conflict_target_predicate_failed")
    return problems, codes


def _eval_state_checks(target):
    """“状态不变”一类的附加步骤是否成立；返回 (problems, 未执行列表, 原因码集合)。"""
    problems, not_run, codes = [], [], set()
    for item in target["state_checks"]:
        record = item["record"]
        label = f"步骤 s{item['index']:02d}"
        if record.get("skipped"):
            not_run.append(f"{label} 被跳过")
            codes.add("conflict_state_check_not_run")
            continue
        if item["phase"] and record.get("phase") != item["phase"]:
            problems.append(f"{label} 阶段 {record.get('phase')!r} 与声明 {item['phase']!r} 不符")
            codes.add("conflict_state_check_phase_mismatch")
        verdict, checks = S.judge_predicates(record, item["expected"])
        if verdict != "match":
            problems.append(f"{label} 的状态判据不成立：" + short_checks(checks))
            codes.add("conflict_state_check_failed")
    return problems, not_run, codes


def short_checks(checks):
    failed = [c for c in checks if c.get("ok") is False]
    if not failed:
        return "无"
    return "; ".join(f"{c.get('check')}: {short_json(c)}" for c in failed[:3])


def short_json(value, size=120):
    text = json.dumps(value, ensure_ascii=False, default=str)
    return text if len(text) <= size else text[:size] + "…"


def _classify_case_impl(case, records, mode):
    """判定一个用例的终态（fix-04 A03：带 mode 与原因码）。

    mode:
      - ``strict``（默认）：当前计划的活动分歧必须声明 ``conflict_target``；没有声明、
        也没有 ``conflict_pending`` / ``conflict_legacy`` 显式标记时按**计划缺陷**返回
        ``error``，不得静默进入 legacy 兼容分支。
      - ``archive``：对历史封存档案做离线重判时使用，保留旧的 legacy 兼容语义，
        但 ``verification.conflict.legacy`` 仍如实记录。
    """
    main = _main_steps(records)
    infra = [r for r in records if r.get("phase") in ("reset", "session", "cleanup")]
    program_errors = [r for r in records if r.get("program_error")]
    env_errors = [r for r in records if r.get("error_kind") == "environment"]
    infra_errors = [r for r in infra if r.get("errno") or r.get("skipped")]
    independent = any(r.get("expected") is not None and not r.get("skipped") for r in main)
    scope = case.get("assertion_scope")
    if scope is None:
        asserted = [r for r in main if r.get("expected") is not None and not r.get("skipped")]
        if not asserted:
            scope = "none"
        elif any(r.get("phase") in ("write", "read") for r in asserted):
            scope = "behavior"
        else:
            scope = "declaration"
    mismatched = [r for r in main if r.get("verdict") == "mismatch"]
    skipped_main = [r for r in main if r.get("skipped")]
    # 只有「带独立判据的步骤被跳过」才意味着计划要验证的行为没有执行；
    # 没有判据的观察步骤被跳过只影响记录完整性，不推翻已验证的断言（原因写入 verification.skipped_steps）。
    skipped_asserted = [r for r in skipped_main if r.get("expected") is not None]
    had_error = any(r.get("errno") for r in main)
    outcome = "rejected" if had_error else "success"
    verification = {
        "independent_criterion": independent,
        "assertion_scope": scope,
        "asserted_steps": case.get("asserted_steps", []),
        "skipped_steps": [{"step_id": r.get("step_id"), "reason": r.get("skip_reason")}
                          for r in records if r.get("skipped")],
        "infra_errors": [{"phase": r.get("phase"), "errno": r.get("errno"),
                          "message": (r.get("message") or "")[:120]} for r in infra_errors],
        "reject": None,
        "conflict": None,
    }
    reason = ""

    if program_errors:
        verification["reason_code"] = "program_error"
        return ("error", outcome,
                "测试程序异常：" + "; ".join((r.get("message") or "")[:80] for r in program_errors[:2]),
                verification, False)
    if env_errors:
        verification["reason_code"] = "environment_disconnect"
        return ("error", outcome,
                "环境/连接异常：" + "; ".join((r.get("message") or "")[:80] for r in env_errors[:2]),
                verification, False)
    if infra_errors:
        verification["reason_code"] = "infra_step_failed"
        return ("error", outcome,
                "准备或清理步骤失败：" + "; ".join(
                    f"{r.get('phase')} errno={r.get('errno')}" for r in infra_errors[:3]),
                verification, False)

    expect = case.get("expect", "success")

    if expect == "conflict":
        # 分歧登记必须定位到目标步骤（fix-03 任务 02；fix-04 A03 增加 mode 与原因码）。
        # strict 模式（当前计划）：没有 conflict_target 且没有显式 pending/legacy 标记时，
        # 一律按计划缺陷返回 error，不得静默进入 legacy 兼容分支。
        # archive 模式（历史封存重判）：保留旧的 legacy 语义，但仍不得把
        # 「整例出现过错误」升级为 as_expected。
        target = _conflict_target(case, main)
        want = _normalize_outcome((case.get("conflict_expect") or {}).get("outcome"))
        has_obs = any(r.get("rows") is not None or r.get("errno")
                      or r.get("affected") is not None for r in main)
        pending = case.get("conflict_pending")
        legacy_marker = case.get("conflict_legacy")
        info = {"target_declared": target["declared"], "legacy": not target["declared"],
                "declared": target["raw"], "target_step": None, "declared_phase": target["phase"],
                "declared_outcome": target["outcome"], "actual_phase": None,
                "actual_errno": None, "ok": False, "problems": [],
                "reason_code": None, "reason_codes": [], "mode": mode,
                "pending": False, "pending_reason": None, "legacy_marker": legacy_marker}
        verification["conflict"] = info

        if not target["declared"]:
            if isinstance(pending, dict) and (pending.get("reason") or "").strip():
                # 明确待裁集合：无独立判据的分歧命题，必须在计划里写明理由（fix-04 A03）。
                info["pending"] = True
                info["pending_reason"] = pending["reason"]
                info["reason_code"] = "conflict_pending_adjudication"
                info["problems"] = ["分歧命题没有独立判据，进入待裁集合：" + pending["reason"]]
                verification["reason_code"] = "conflict_pending_adjudication"
                return ("conflict", outcome,
                        "分歧命题缺少独立判据，按待裁保留（不得升级为 as_expected）："
                        + pending["reason"], verification, has_obs)
            if not (isinstance(legacy_marker, dict) and (legacy_marker.get("reason") or "").strip()) \
                    and mode != "archive":
                info["reason_code"] = "conflict_target_missing"
                info["problems"] = ["当前计划的分歧用例缺少 conflict_target 目标步骤声明，"
                                    "也没有 conflict_pending / conflict_legacy 显式标记"]
                verification["reason_code"] = "conflict_target_missing"
                verification["plan_defect"] = True
                return ("error", outcome,
                        "计划缺陷：分歧用例缺少 conflict_target（strict 模式不得静默按 legacy 处理）",
                        verification, False)
            info["reason_code"] = "conflict_target_missing"
            info["problems"] = ["缺少 conflict_target 目标步骤声明，无法确认被测动作"]
            verification["reason_code"] = "conflict_target_missing"
            if want and want != outcome:
                return ("conflict", outcome, case.get("conflict_basis", ""), verification, has_obs)
            return ("observed", outcome,
                    "分歧用例没有 conflict_target 目标步骤声明，整例 outcome 与声明一致也"
                    "无法确认目标动作，不得升级为 as_expected", verification, has_obs)
        target_errors = list(target["errors"])
        # fix-04 A03：conflict_expect.outcome 记录手册侧（争议方向），conflict_target.outcome
        # 记录按 8.0.22 源码裁决的目标方向；两者方向相反正是「分歧」本身，不再判为声明非法，
        # 但必须如实记录 direction_divergence，供知识层保留冲突状态。
        direction_divergence = None
        if want and target["outcome"] and want != target["outcome"]:
            direction_divergence = {"manual_side": want, "adjudicated_side": target["outcome"]}
        info["direction_divergence"] = direction_divergence
        if target_errors:
            info["problems"] = target_errors
            info["reason_code"] = "conflict_target_declaration_invalid"
            verification["reason_code"] = "conflict_target_declaration_invalid"
            return ("error", outcome,
                    "conflict_target 声明非法：" + "；".join(target_errors),
                    verification, False)

        rec = target["record"]
        info["target_step"] = rec.get("step_id")
        info["actual_phase"] = rec.get("phase")
        info["actual_errno"] = rec.get("errno")

        # 1. 目标没执行 / 依赖跳过 / 前置失败 → 目标动作未被验证，不能记为通过
        if rec.get("skipped"):
            info["problems"] = ["目标步骤被跳过，目标动作未被执行"]
            info["reason_code"] = "conflict_target_skipped"
            verification["reason_code"] = "conflict_target_skipped"
            return ("not_run", outcome,
                    "分歧用例的目标步骤被跳过，目标动作未被执行，不能记为通过",
                    verification, False)
        earlier = [r for r in main[:target["index"] - 1] if r.get("errno") or r.get("skipped")]
        if earlier:
            info["problems"] = ["目标步骤之前的前置步骤失败或被跳过"]
            info["reason_code"] = "conflict_prerequisite_failed"
            verification["reason_code"] = "conflict_prerequisite_failed"
            return ("not_run", outcome,
                    "目标动作之前的前置步骤失败或被跳过（"
                    + "; ".join(str(r.get("step_id")) for r in earlier[:3])
                    + "），目标动作未被执行，不能记为通过", verification, False)

        # 2. 目标步骤自身：阶段、结果、错误号、可复算谓词
        target_problems, target_codes = _eval_conflict_target(rec, target)
        phase_problems = [item for item in target_problems if item.startswith("目标步骤阶段")]
        state_problems, state_not_run, state_codes = _eval_state_checks(target)

        # 3. 其它步骤异常：错误出现在非目标步骤、其它断言不符、带判据步骤被跳过。
        #    这些问题即使目标步骤本身已经不符也必须一并记录。
        other_errors = [r for r in main if r is not rec and not r.get("skipped") and r.get("errno")]
        other_problems = []
        codes = set(target_codes) | set(state_codes)
        if other_errors:
            other_problems.append("错误出现在非目标步骤："
                                  + "; ".join(f"{r.get('step_id')} errno={r.get('errno')}"
                                              for r in other_errors[:3]))
            codes.add("conflict_other_step_error")
        skipped_asserted_others = [r for r in skipped_asserted if r is not rec]
        if skipped_asserted_others:
            other_problems.append("带独立判据的步骤被跳过："
                                  + "; ".join(str(r.get("step_id"))
                                              for r in skipped_asserted_others[:3]))
            codes.add("conflict_asserted_step_skipped")
        # phase_problems 是 target_problems 的子集，只用于判定终态，不重复记录
        info["problems"] = (state_not_run + target_problems + state_problems + other_problems)
        info["reason_codes"] = sorted(codes | ({"conflict_direction_diverges"}
                                               if direction_divergence else set()))

        if phase_problems:
            info["reason_code"] = "conflict_target_phase_mismatch"
            verification["reason_code"] = "conflict_target_phase_mismatch"
            return ("mismatch", outcome,
                    "目标步骤与声明的阶段不符，不能记为通过：" + "；".join(phase_problems),
                    verification, independent)
        if state_not_run:
            info["reason_code"] = "conflict_state_check_not_run"
            verification["reason_code"] = "conflict_state_check_not_run"
            return ("not_run", outcome,
                    "状态校验步骤未执行：" + "；".join(state_not_run), verification, False)
        if target_problems or state_problems:
            primary = sorted(codes - {"conflict_other_step_error", "conflict_asserted_step_skipped"})
            info["reason_code"] = (primary[0] if primary else "conflict_target_mismatch")
            verification["reason_code"] = info["reason_code"]
            return ("conflict", outcome,
                    "目标步骤或状态校验与声明不符："
                    + "；".join((target_problems + state_problems)[:3]),
                    verification, has_obs)
        if other_errors:
            info["reason_code"] = "conflict_other_step_error"
            verification["reason_code"] = "conflict_other_step_error"
            return ("mismatch", outcome,
                    "错误出现在非目标步骤，不能记为通过：" + other_problems[0],
                    verification, independent)
        if mismatched:
            info["problems"].append("其它步骤的断言与实际不符")
            info["reason_codes"] = sorted(codes | {"conflict_other_assertion_mismatch"})
            info["reason_code"] = "conflict_other_assertion_mismatch"
            verification["reason_code"] = "conflict_other_assertion_mismatch"
            return ("mismatch", outcome,
                    "目标步骤与声明一致，但其它步骤的断言与实际不符："
                    + "; ".join(f"{r['sql'][:50]} -> {r['checks']}" for r in mismatched[:2]),
                    verification, independent)
        if skipped_asserted_others:
            info["reason_code"] = "conflict_asserted_step_skipped"
            verification["reason_code"] = "conflict_asserted_step_skipped"
            return ("not_run", outcome,
                    "带独立判据的依赖步骤被跳过，后续行为未被验证："
                    + "; ".join(str(r.get("step_id")) for r in skipped_asserted_others[:3]),
                    verification, False)

        info["ok"] = True
        info["problems"] = []
        info["reason_code"] = "conflict_target_confirmed"
        info["reason_codes"] = ["conflict_target_confirmed"]
        verification["reason_code"] = "conflict_target_confirmed"
        return ("as_expected", outcome,
                f"目标步骤 {rec.get('step_id')}（phase={rec.get('phase')}）与声明完全一致"
                f"（outcome={target['outcome']}，errno={rec.get('errno')}）",
                verification, True)

    if expect == "reject":
        target, rec = _reject_target(case, main)
        if target is None or rec is None:
            verification["reject"] = {"target_step": None, "expected": None,
                                      "actual_errno": None, "ok": False,
                                      "reason_code": "reject_target_missing"}
            verification["reason_code"] = "reject_target_missing"
            return ("observed", outcome, "未声明被拒绝的目标步骤与预期错误号或错误类别",
                    verification, False)
        exp = rec.get("expected") or {}
        verification["reject"] = {"target_step": rec.get("step_id"),
                                  "expected": exp,
                                  "actual_errno": rec.get("errno"), "ok": False,
                                  "reason_code": None}

        def _reject_ret(state, reason, has_obs, code):
            verification["reject"]["reason_code"] = code
            verification["reason_code"] = code
            return (state, outcome, reason, verification, has_obs)

        if rec.get("skipped"):
            return _reject_ret("not_run", "目标步骤因依赖失败被跳过，目标动作未被验证",
                               False, "reject_target_skipped")
        earlier_failed = [r for r in main[:target - 1] if r.get("errno") or r.get("skipped")]
        if earlier_failed:
            return _reject_ret("not_run",
                               "目标动作之前的前置步骤失败，目标动作未被执行，不能记为拒绝通过",
                               False, "reject_prerequisite_failed")
        if not rec.get("errno"):
            return _reject_ret("mismatch", "预期目标步骤被拒绝，但该步骤成功",
                               independent, "reject_unexpected_success")
        if "error_class" in exp:
            allowed = S.ERROR_CLASSES.get(exp["error_class"])
            if not allowed:
                return _reject_ret("error", f"未知的错误类别：{exp['error_class']}",
                                   False, "reject_declaration_invalid")
            if rec.get("errno") not in allowed:
                return _reject_ret("mismatch",
                                   f"目标步骤错误号 {rec.get('errno')} 不属于预期类别 "
                                   f"{exp['error_class']}（允许 {sorted(allowed)}）",
                                   independent, "reject_wrong_errno")
        elif "errno" in exp:
            if rec.get("errno") != exp["errno"]:
                return _reject_ret("mismatch",
                                   f"目标步骤错误号 {rec.get('errno')} 与预期 {exp['errno']} 不符",
                                   independent, "reject_wrong_errno")
        else:
            return _reject_ret("observed",
                               "目标步骤被拒绝，但未声明预期错误号或错误类别，只能记录实际拒绝",
                               independent, "reject_no_criterion")
        if mismatched:
            return _reject_ret("mismatch",
                               "目标步骤被拒绝，但其它步骤的断言不符："
                               + "; ".join(f"{r['sql'][:50]} -> {r['checks']}" for r in mismatched[:2]),
                               independent, "reject_other_assertion_mismatch")
        if skipped_asserted:
            return _reject_ret("not_run",
                               "目标步骤被拒绝，但带独立判据的依赖步骤被跳过，后续行为未被验证："
                               + "; ".join(str(r.get("step_id")) for r in skipped_asserted[:3]),
                               False, "reject_asserted_step_skipped")
        verification["reject"]["ok"] = True
        return _reject_ret("as_expected",
                           f"目标步骤按预期被拒绝（errno={rec.get('errno')}）",
                           independent, "reject_confirmed")

    if expect == "success":
        if skipped_asserted:
            return ("not_run", outcome, "带独立判据的依赖步骤失败，目标行为未被执行", verification, False)
        if mismatched:
            return ("mismatch", outcome,
                    "; ".join(f"{r['sql'][:50]} -> {r['checks']}" for r in mismatched[:2]),
                    verification, independent)
        if had_error:
            first = next(r for r in main if r.get("errno"))
            return ("mismatch", outcome,
                    f"预期成功但步骤报错 errno={first.get('errno')}：{first['sql'][:60]}",
                    verification, independent)
        if not independent or scope == "none":
            return ("observed", outcome,
                    case.get("no_criterion_reason") or "主步骤没有独立判据，仅记录实际表现",
                    verification, independent)
        if scope == "behavior" and not _has_substantive(main):
            return ("observed", outcome,
                    "被断言步骤只验证了语句未报错，没有实质判据（未验证写入或查询结果），按观察记录",
                    verification, independent)
        return ("as_expected", outcome, "", verification, True)

    # either / no_criterion：只有声明了允许结果集合且有独立判据时才可能通过
    if mismatched:
        return ("mismatch", outcome,
                "步骤断言与实际不符：" + "; ".join(
                    f"{r['sql'][:50]} -> {r['checks']}" for r in mismatched[:2]),
                verification, independent)
    if skipped_asserted:
        return ("not_run", outcome, "带独立判据的依赖步骤失败，后续行为未被执行", verification, False)
    allowed = case.get("allowed_outcomes")
    if allowed and independent and scope != "none" and not mismatched and not skipped_main \
            and outcome in allowed:
        return ("as_expected", outcome, f"结果 {outcome} 在允许集合 {allowed} 内", verification, True)
    return ("observed", outcome,
            case.get("no_criterion_reason") or "没有独立判据或未声明允许结果集合，仅记录实际表现",
            verification, independent)


def classify_case(case, records, mode="strict"):
    """公共入口：默认 strict（当前计划），离线重判历史档案时显式传 mode="archive"。"""
    if mode not in ("strict", "archive"):
        raise ValueError(f"未知的判定模式：{mode!r}（只接受 strict / archive）")
    return _classify_case_impl(case, records, mode)


def plan_conflict_defects(plan):
    """当前计划的分歧用例声明检查（供展开器与运行器前置校验共用）。

    返回问题列表；空表示通过。规则与 _conflict_target / _eval_conflict_target 一致：
      - expect=conflict 必须有 conflict_target，或显式 conflict_pending / conflict_legacy；
      - 目标步骤序号必须在主步骤范围内，声明 phase 必须等于该步骤在计划里的 phase；
      - outcome=rejected 必须给 errno 或 error_class；outcome=success 必须给 predicates 或 state_checks；
      - state_checks 指向的步骤必须存在、phase 必须相符、expected 只能含可复算判据键。
    """
    problems = []
    for case in plan.get("cases", []):
        if case.get("expect") != "conflict":
            continue
        cid = case.get("case_id")
        steps = case.get("steps", [])
        raw = case.get("conflict_target")
        if raw is None:
            pending = case.get("conflict_pending")
            legacy = case.get("conflict_legacy")
            if isinstance(pending, dict) and (pending.get("reason") or "").strip():
                continue
            if isinstance(legacy, dict) and (legacy.get("reason") or "").strip():
                continue
            problems.append(f"{cid}: expect=conflict 缺少 conflict_target，"
                            "也没有 conflict_pending / conflict_legacy 显式标记")
            continue
        if not isinstance(raw, dict):
            problems.append(f"{cid}: conflict_target 必须是对象")
            continue
        anchor = raw.get("sql_contains")
        if not isinstance(anchor, str) or not anchor:
            problems.append(f"{cid}: conflict_target 必须声明 sql_contains 锚点"
                            "（防止目标步骤选错）")
        index = _locate_step(raw.get("step", raw.get("step_id")), steps)
        if index is None:
            problems.append(f"{cid}: conflict_target 指向的步骤 "
                            f"{raw.get('step', raw.get('step_id'))!r} 不在计划步骤范围内")
        else:
            plan_sql = steps[index - 1].get("sql") or ""
            if isinstance(anchor, str) and anchor and anchor not in plan_sql:
                problems.append(f"{cid}: conflict_target.sql_contains={anchor!r} 不在计划步骤 "
                                f"s{index:02d} 的 SQL 中")
            plan_phase = steps[index - 1].get("phase")
            if raw.get("phase") != plan_phase:
                problems.append(f"{cid}: conflict_target.phase={raw.get('phase')!r} 与计划步骤 "
                                f"s{index:02d} 的 phase={plan_phase!r} 不符")
        outcome = _normalize_outcome(raw.get("outcome"))
        if outcome is None:
            problems.append(f"{cid}: conflict_target.outcome 必须是 rejected / success")
        if outcome == "rejected" and raw.get("errno") is None and raw.get("error_class") is None:
            problems.append(f"{cid}: outcome=rejected 必须声明 errno 或 error_class")
        if raw.get("errno") is not None and raw.get("error_class") is not None:
            problems.append(f"{cid}: errno 与 error_class 不能同时声明")
        if raw.get("error_class") is not None and raw.get("error_class") not in S.ERROR_CLASSES:
            problems.append(f"{cid}: 未知的错误类别 {raw.get('error_class')!r}")
        predicates = raw.get("predicates") or {}
        unknown = sorted(set(predicates) - set(CONFLICT_PREDICATE_KEYS))
        if unknown:
            problems.append(f"{cid}: predicates 含未知判据键 {unknown}")
        checks = raw.get("state_checks") or []
        if outcome == "success" and not predicates and not checks:
            problems.append(f"{cid}: outcome=success 必须给出 predicates 或 state_checks")
        for item in checks:
            if not isinstance(item, dict):
                problems.append(f"{cid}: state_checks 的每一项必须是对象")
                continue
            sub = _locate_step(item.get("step", item.get("step_id")), steps)
            if sub is None:
                problems.append(f"{cid}: state_checks 指向的步骤不在计划步骤范围内")
                continue
            if item.get("phase") and item.get("phase") != steps[sub - 1].get("phase"):
                problems.append(f"{cid}: state_checks 的 phase 与计划步骤 s{sub:02d} 不符")
            expected = item.get("expected")
            if not isinstance(expected, dict) or not expected:
                problems.append(f"{cid}: state_checks 必须给出 expected 判据")
                continue
            unknown = sorted(set(expected) - set(CONFLICT_PREDICATE_KEYS))
            if unknown:
                problems.append(f"{cid}: state_checks 含未知判据键 {unknown}")
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--package", required=True)
    parser.add_argument("--shard", type=int, default=None, help="只执行第 N 个分片（从 1 开始）")
    parser.add_argument("--resume", type=Path, default=None, help="继续一次未封存的运行目录")
    parser.add_argument("--out-root", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--run-timeout", type=float, default=900.0)
    parser.add_argument("--statement-timeout", type=float, default=10.0)
    parser.add_argument("--max-rows", type=int, default=1000)
    parser.add_argument("--max-cases", type=int, default=0, help="本次最多执行多少例（0 表示不限制）")
    parser.add_argument("--keep-instance", action="store_true")
    parser.add_argument("--basedir", default=None)
    args = parser.parse_args(argv)

    if args.resume:
        args.resume = args.resume.resolve()
        if args.resume.parent.name != args.package or not args.resume.is_dir():
            parser.error("续跑目录不存在或主题不符")
        if any((args.resume / n).exists() for n in ("manifest.json", "summary.json")):
            parser.error("已封存的目录不可续跑")
    if args.max_cases < 0 or args.max_rows < 1:
        parser.error("max-cases 必须非负且 max-rows 必须大于 0")
    plan, plan_path = load_plan(args.package)
    defects = plan_conflict_defects(plan)
    if defects:
        # fix-04 A03：当前计划的活动分歧必须声明目标步骤；计划缺陷在执行任何 SQL 之前失败。
        print(json.dumps({"blocked": True, "reason": "plan_conflict_defects",
                          "package": args.package, "problems": defects[:40]},
                         ensure_ascii=False, indent=2))
        return 2
    bounds = B.Bounds(statement_timeout=args.statement_timeout, run_timeout=args.run_timeout,
                      max_rows=args.max_rows)
    cases = plan["cases"]
    shards = plan.get("shards") or []
    if args.shard is not None:
        if args.shard < 1 or args.shard > len(shards):
            parser.error("分片编号超出范围")
        selected = set(next(s["case_ids"] for s in shards if s["shard_id"] == f"shard-{args.shard:04d}"))
        cases = [c for c in cases if c["case_id"] in selected]
    if args.max_cases:
        cases = cases[: args.max_cases]

    run_id = args.resume.name if args.resume else new_run_id(args.package)
    out_root = args.resume.parents[1] if args.resume else args.out_root

    if len(cases) < len(plan["cases"]) and not args.resume and out_root.resolve() == DEFAULT_EVIDENCE.resolve():
        out_root = DEFAULT_EVIDENCE.parent / "samples-8.0.22"
    inst = I.Instance(basedir=args.basedir)
    guard = B.RunGuard(bounds=bounds, total_cases=len(cases))
    guard.install_sigint()
    environment = None
    archive = None
    summary = None
    try:
        inst.initialize()
        inst.start()
        conn = inst.connect(**bounds.connect_kwargs())
        from lab.mysql8022.integrity import QUALIFIED
        check = V.check_connection(conn, source_ok=inst.fingerprint["mysqld_sha256"] in QUALIFIED)
        if check["verdict"] != "target":
            print(json.dumps({"blocked": True, "check": check}, ensure_ascii=False, indent=2))
            return 3
        with conn.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
        env = server_environment(conn)
        conn.close()
        environment = {
            "target": "8.0.22",
            "version_check": check,
            "server": env,
            "build": inst.fingerprint,
            "database": {"name": DB_NAME, "charset": "utf8mb4", "collation": "utf8mb4_0900_ai_ci"},
            "plan": {"path": str(plan_path.relative_to(ROOT)), "sha256": sha256_file(plan_path),
                     "planned_cases": len(plan["cases"]), "selected_cases": len(cases),
                     **({"selection": [c["case_id"] for c in cases]} if len(cases) != len(plan["cases"]) else {})},
            "bounds": {"max_cases_per_shard": bounds.max_cases_per_shard,
                       "statement_timeout": bounds.statement_timeout,
                       "run_timeout": bounds.run_timeout, "max_rows": bounds.max_rows},
            "started_utc": inst.started_utc,
            "host": {"platform": inst.fingerprint["host_platform"], "machine": inst.fingerprint["host_machine"]},
        }
        if args.resume:
            archive = A.RunArchive(out_root, args.package, run_id, plan, environment, resume=True)
            archive.create()
        else:
            archive = A.RunArchive(out_root, args.package, run_id, plan, environment)
            archive.create()
        done = archive.existing_case_ids()
        if not done <= {c["case_id"] for c in cases}:
            raise ValueError("续跑目录含选择范围以外的记录")
        conn_factory = lambda: inst.connect(**bounds.connect_kwargs())
        states = Counter()
        executed = 0
        for index, case in enumerate(cases):
            if case["case_id"] in done:
                continue
            guard.case_started()
            try:
                records, started = execute_case(conn_factory, case, bounds)
                state, outcome, reason, verification, has_obs = classify_case(case, records)
            except B.BoundsExceeded:
                raise
            except KeyboardInterrupt:
                raise
            except Exception as error:  # 测试程序异常
                records, started = [], time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                state, outcome, reason = "error", "error", f"测试程序异常：{type(error).__name__}: {error}"
                verification, has_obs = {"independent_criterion": False, "assertion_scope": "none",
                                         "asserted_steps": [], "skipped_steps": [], "infra_errors": [],
                                         "reject": None}, False
            record = {
                "case_id": case["case_id"],
                "scenario_id": case["scenario_id"],
                "package": case["package"],
                "expect": case.get("expect", "success"),
                "factors": case.get("factors", {}),
                "resolved": case.get("resolved", {}),
                "series": case.get("series"),
                "bindings": case.get("bindings", []),
                "session": case.get("session", {}),
                "terminal_state": state,
                "outcome": outcome,
                "reason": reason,
                "has_observations": has_obs,
                "verification": verification,
                "shard": guard.shard_of(index),
                "started_utc": started,
                "steps": records,
            }
            archive.append_case(record)
            states[state] += 1
            executed += 1
            if executed % 25 == 0:
                print(f"[run] {args.package}: {executed} 例已执行", flush=True)
        summary = {
            "run_id": run_id,
            "package": args.package,
            "target": "8.0.22",
            "planned_cases": len(plan["cases"]),
            "selected_cases": len(cases),
            "executed_this_invocation": executed,
            "already_recorded": len(done),
            "terminal_states": dict(states),
            "incomplete": bool(guard.incomplete_reason) or len(done) + executed != len(plan["cases"]),
            "incomplete_reason": guard.incomplete_reason or (
                "partial_selection" if len(done) + executed != len(plan["cases"]) else None),
            "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        # merge with previously recorded cases when resuming
        if done:
            all_states = Counter()
            for line in archive.cases_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    all_states[json.loads(line)["terminal_state"]] += 1
            summary["terminal_states"] = dict(all_states)
            summary["recorded_cases"] = sum(all_states.values())
        archive.seal(summary)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    except (KeyboardInterrupt, B.BoundsExceeded) as stop:
        reason = guard.incomplete_reason or ("interrupted" if isinstance(stop, KeyboardInterrupt) else "run_timeout")
        if archive is not None:
            partial = {
                "run_id": run_id, "package": args.package, "target": "8.0.22",
                "planned_cases": len(plan["cases"]), "selected_cases": len(cases),
                "incomplete": True, "incomplete_reason": reason,
                "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "terminal_states": {}, "note": "未封存：目录中没有 summary.json，不得当作完整快照",
            }
            (archive.dir / "INCOMPLETE.json").write_text(
                json.dumps(partial, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps(partial, ensure_ascii=False, indent=2))
        return 4
    finally:
        guard.restore_sigint()
        if args.keep_instance:
            inst.stop()
            print(f"[instance] 保留：{inst.root}", flush=True)
        else:
            inst.cleanup()


if __name__ == "__main__":
    raise SystemExit(main())
