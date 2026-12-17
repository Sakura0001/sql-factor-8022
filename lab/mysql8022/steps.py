"""Statement execution with lossless observation (B15).

Guarantees:
- result columns are kept by position, so duplicate column names survive
- raw bytes are kept as uppercase HEX plus byte length
- NULL, empty string and zero bytes stay distinguishable
- numeric precision is kept (DECIMAL as string, float as repr)
- errno, message and warnings are captured; SQLSTATE availability is recorded
  explicitly because PyMySQL 1.1.x does not expose it

Diagnostic criteria (fix-03 task 05) - the three keys are NOT interchangeable:

- ``warnings``          exact list of *Warning level* codes only.  ``[]`` means
                        "no Warning level diagnostic"; a Note (for example the
                        1051 produced by ``DROP TABLE IF EXISTS`` on a missing
                        table) or an Error still satisfies ``warnings: []``.
- ``warning_subset``    subset of Warning level codes.
- ``diagnostic_codes``  subset of codes of *every* level.  ``[]`` is the empty
                        subset and is therefore satisfied by any diagnostic set;
                        it must never be read as "no diagnostics".
- ``diagnostics_empty`` the only criterion that asserts "this statement produced
                        no diagnostic of any level".  It requires a valid
                        diagnostic *count* and *detail* for the same statement;
                        a collection failure, a truncated detail list or an
                        unreadable count fails the criterion (never "empty").

Every executed statement records ``diagnostics_count`` (SHOW COUNT(*) WARNINGS),
``diagnostics`` (SHOW WARNINGS detail), ``diagnostics_truncated``,
``diagnostics_max_retained`` (@@max_error_count), ``diagnostics_detail_limit``
and ``diagnostics_error`` so that a later re-computation can tell "empty" from
"not collected".
"""
from __future__ import annotations

import datetime as _dt
import re
import time
from decimal import Decimal

import pymysql

SQLSTATE_NOTE = "PyMySQL 1.1.x 不暴露 SQLSTATE（err.py 中被注释），本执行器记为 null"

# 判据键白名单（judge 只接受这些键）
EXPECTED_KEYS = {"errno", "error_class", "rows", "rows_count", "fields", "field_type_codes",
                 "affected", "warnings", "diagnostic_codes", "warning_subset",
                 "diagnostics_empty"}
# 需要完整诊断证据的判据键：采集失败一律判 mismatch，不得当作“无诊断”
DIAGNOSTIC_KEYS = {"warnings", "warning_subset", "diagnostic_codes", "diagnostics_empty"}
# 被测语句本身是诊断语句时，SHOW WARNINGS 读到的是更早一条语句的诊断，
# 无法确认归属，diagnostics_empty 不得成立。
DIAGNOSTIC_STATEMENT = re.compile(r"^\s*SHOW\s+(COUNT\s*\(\s*\*\s*\)\s+)?WARNINGS\b",
                                  re.IGNORECASE)
DIAGNOSTICS_METHOD = "SHOW COUNT(*) WARNINGS + SHOW WARNINGS（均为诊断语句，不清空消息列表）"


def cell(value):
    if value is None:
        return {"t": "null"}
    if isinstance(value, (bytes, bytearray, memoryview)):
        raw = bytes(value)
        return {"t": "bytes", "hex": raw.hex().upper(), "len": len(raw)}
    if isinstance(value, bool):
        return {"t": "int", "v": int(value)}
    if isinstance(value, int):
        return {"t": "int", "v": value}
    if isinstance(value, Decimal):
        return {"t": "decimal", "v": str(value)}
    if isinstance(value, float):
        return {"t": "float", "v": repr(value)}
    if isinstance(value, _dt.datetime):
        return {"t": "datetime", "v": value.isoformat(sep=" ")}
    if isinstance(value, _dt.date):
        return {"t": "date", "v": value.isoformat()}
    if isinstance(value, _dt.timedelta):
        return {"t": "time", "v": str(value)}
    if isinstance(value, _dt.time):
        return {"t": "time", "v": value.isoformat()}
    if isinstance(value, str):
        return {"t": "str", "v": value}
    return {"t": "other", "v": repr(value)}


# 错误类别：每类对应一组有文档依据的错误号，用于“预期被拒绝”的验证
ERROR_CLASSES = {
    "syntax": {1064},
    "column_length": {1074},
    "display_width": {1439},
    "precision_too_big": {1426},
    "scale_too_big": {1425},
    "m_ge_d": {1427},
    "blob_key_without_length": {1170},
    "json_key": {3152},
    "blob_default": {1101},
    "column_specifier": {1063},
    "spatial_unique": {3728},
    "spatial_not_null": {1252},
    "invalid_size": {3013},
    "year_display_width": {1818},
    "invalid_default": {1067},
    "out_of_range": {1264},
    "data_too_long": {1406},
    "data_truncated": {1265},
    "incorrect_value": {1366},
    "invalid_datetime": {1292},
    "invalid_json": {3140},
    "no_referenced_row": {1452},
    "duplicate_key": {1062},
    "generated_column_assign": {3105},
    "not_null_violation": {1048},
    "prefix_key": {1089},
    "row_is_referenced": {1451},
    "check_violation": {3819},
    "not_supported_yet": {1235},
    "datetime_overflow": {1441},
    "function_not_exist": {1305},
    "trigger_row_reference": {1363},
    "unknown_column": {1054},
    "trigger_not_exist": {1360},
    "auto_key_required": {1075},
    # 1362：Updating of OLD row is not allowed in trigger / Updating of NEW row is not allowed in after trigger
    "trigger_row_assignment": {1362},
    # 1221：Incorrect usage of DEFAULT and generated column（手册：生成列不能带 DEFAULT 子句）
    "generated_column_default": {1221},
    # 3106：Defining a virtual generated column as primary key is not supported（手册：虚拟生成列不能作为主键）
    "generated_column_primary_key": {3106},
}

# 服务端连接类错误 + 客户端 CR_* 错误（2000–2999）
CONNECTION_ERRNOS = {1040, 1042, 1043, 1047, 1053, 1158, 1159, 1160, 1161, 1927, 3024}


def classify_error(errno, error=None):
    """区分数据库返回的错误、连接/环境错误与测试程序异常。"""
    if errno is None:
        return "none"
    if 2000 <= errno <= 2999 or errno in CONNECTION_ERRNOS:
        return "environment"
    if errno == -1:
        return "program"
    return "database"


def rows_match(expected_rows, actual_rows):
    """按列位置比较；期望单元格为 {"t": "any"} 时不比较该列。"""
    if actual_rows is None or len(expected_rows) != len(actual_rows):
        return False
    for exp_row, act_row in zip(expected_rows, actual_rows):
        if len(exp_row) != len(act_row):
            return False
        for exp_cell, act_cell in zip(exp_row, act_row):
            if isinstance(exp_cell, dict) and exp_cell.get("t") == "any":
                continue
            if exp_cell != act_cell:
                return False
    return True


def diagnostics_problems(record):
    """诊断证据本身是否有效（与“是否为空”无关）。

    返回问题列表；空列表表示同一条语句的计数与明细都有效且未截断。
    采集失败、计数缺失、明细缺失、明细被截断、计数与明细不一致都算问题。
    """
    problems = []
    detail = record.get("diagnostics")
    count = record.get("diagnostics_count")
    error = record.get("diagnostics_error")
    if error:
        problems.append(f"诊断采集失败：{error}")
    if not isinstance(detail, list):
        problems.append("缺少诊断明细（diagnostics 不是列表）")
    if isinstance(count, bool) or not isinstance(count, int):
        problems.append("缺少有效的诊断计数（diagnostics_count 不是整数）")
    if record.get("diagnostics_source_unclear"):
        problems.append("被测语句本身是诊断语句，无法确认诊断归属")
    if record.get("diagnostics_truncated"):
        kept = len(detail) if isinstance(detail, list) else 0
        problems.append(f"诊断明细被截断（保留 {kept} 条，计数 {count}）")
    if (isinstance(detail, list) and isinstance(count, int) and not isinstance(count, bool)
            and not record.get("diagnostics_truncated") and count != len(detail)):
        problems.append(f"诊断计数 {count} 与明细 {len(detail)} 条不一致")
    return problems


def diagnostics_are_empty(record):
    """diagnostics_empty 判据：全部级别的诊断数为零，且采集有效。

    返回 ``(ok, detail)``；``detail`` 写入 checks，供重算与审计使用。
    """
    problems = diagnostics_problems(record)
    detail = record.get("diagnostics") if isinstance(record.get("diagnostics"), list) else []
    count = record.get("diagnostics_count")
    if not problems and (count != 0 or detail):
        problems.append("存在诊断：计数 {0}，明细 {1}".format(
            count, [(d[0], d[1]) for d in detail][:8]))
    return (not problems), {
        "count": count,
        "levels": sorted({d[0] for d in detail if isinstance(d, list) and d}),
        "detail_len": len(detail),
        "max_retained": record.get("diagnostics_max_retained"),
        "problems": problems,
    }


def collect_diagnostics(cur, sql, limit=1000):
    """采集“刚才那条语句”的诊断计数与明细。

    顺序固定：先 SHOW COUNT(*) WARNINGS（诊断语句，不清空消息列表），再
    SHOW WARNINGS，最后才读 @@max_error_count（普通语句，但此时采集已完成）。
    任何一步失败都记 diagnostics_error，绝不把“采集失败”记成“空诊断”。
    """
    info = {
        "diagnostics": [],
        "diagnostics_count": None,
        "diagnostics_truncated": False,
        "diagnostics_max_retained": None,
        "diagnostics_detail_limit": limit,
        "diagnostics_error": None,
        "diagnostics_source_unclear": bool(DIAGNOSTIC_STATEMENT.match(sql or "")),
        "diagnostics_method": DIAGNOSTICS_METHOD,
    }
    try:
        cur.execute("SHOW COUNT(*) WARNINGS")
        rows = cur.fetchall()
        if not rows or not rows[0]:
            raise ValueError("SHOW COUNT(*) WARNINGS 未返回计数")
        count = rows[0][0]
        if isinstance(count, bool) or not isinstance(count, int):
            count = int(count)
        info["diagnostics_count"] = count
        cur.execute("SHOW WARNINGS")
        detail = cur.fetchmany(limit + 1)
        info["diagnostics_truncated"] = len(detail) > limit
        info["diagnostics"] = [[r[0], r[1], r[2]] for r in detail[:limit]]
        # max_error_count 也会截断明细：计数大于明细条数时同样记为截断
        if info["diagnostics_count"] is not None and info["diagnostics_count"] > len(info["diagnostics"]):
            info["diagnostics_truncated"] = True
    except pymysql.MySQLError as error:  # 连接级问题：诊断不可用
        info["diagnostics_error"] = f"{type(error).__name__}: {error}"
    except Exception as error:  # 采集程序自身的问题，同样不得当作空诊断
        info["diagnostics_error"] = f"{type(error).__name__}: {error}"
    try:
        cur.execute("SELECT @@max_error_count")
        row = cur.fetchone()
        if row and not isinstance(row[0], bool) and isinstance(row[0], int):
            info["diagnostics_max_retained"] = row[0]
    except Exception:  # 最大保留数只用于解释截断，缺失不影响判定
        pass
    return info


def _result_checks(record, expected):
    """errno / error_class 之外的结果判据；返回 ``(ok, checks)``。

    judge 与 judge_predicates 共用这一段，保证两处语义完全一致。
    """
    ok = True
    checks = []
    if "rows" in expected:
        got = record.get("rows")
        same = rows_match(expected["rows"], got)
        checks.append({"check": "rows", "expected": expected["rows"], "actual": got, "ok": same})
        ok = ok and same
    if "rows_count" in expected:
        got = len(record.get("rows") or [])
        same = got == expected["rows_count"]
        checks.append({"check": "rows_count", "expected": expected["rows_count"], "actual": got, "ok": same})
        ok = ok and same
    if "fields" in expected:
        got = [f["name"] for f in (record.get("fields") or [])]
        same = got == expected["fields"]
        checks.append({"check": "fields", "expected": expected["fields"], "actual": got, "ok": same})
        ok = ok and same
    if "field_type_codes" in expected:
        got = [f["type_code"] for f in (record.get("fields") or [])]
        same = got == expected["field_type_codes"]
        checks.append({"check": "field_type_codes", "expected": expected["field_type_codes"],
                       "actual": got, "ok": same})
        ok = ok and same
    if "affected" in expected:
        got = record.get("affected")
        same = got == expected["affected"]
        checks.append({"check": "affected", "expected": expected["affected"], "actual": got, "ok": same})
        ok = ok and same
    if "warnings" in expected:
        got = sorted(d[1] for d in record["diagnostics"] if d[0] == "Warning")
        same = got == sorted(expected["warnings"])
        checks.append({"check": "warnings", "semantics": "warning_level_exact",
                       "expected": sorted(expected["warnings"]), "actual": got, "ok": same})
        ok = ok and same
    if "diagnostic_codes" in expected:
        got = {d[1] for d in record["diagnostics"]}
        same = set(expected["diagnostic_codes"]).issubset(got)
        checks.append({"check": "diagnostic_codes", "semantics": "all_levels_subset",
                       "note": "子集判定：空列表恒成立，不得当作零诊断",
                       "expected": sorted(expected["diagnostic_codes"]),
                       "actual": sorted(got), "ok": same})
        ok = ok and same
    if "warning_subset" in expected:
        got = {d[1] for d in record["diagnostics"] if d[0] == "Warning"}
        same = set(expected["warning_subset"]).issubset(got)
        checks.append({"check": "warning_subset", "semantics": "warning_level_subset",
                       "expected": sorted(expected["warning_subset"]),
                       "actual": sorted(got), "ok": same})
        ok = ok and same
    if "diagnostics_empty" in expected:
        empty_ok, detail = diagnostics_are_empty(record)
        checks.append(dict({"check": "diagnostics_empty", "semantics": "all_levels_zero",
                            "expected": True, "ok": empty_ok}, **detail))
        ok = ok and empty_ok
    return ok, checks


def _expectation_problem(expected, allowed_keys):
    """判据键本身是否非法；返回问题描述或 None。"""
    if not isinstance(expected, dict):
        return "判据不是对象"
    unknown = sorted(set(expected) - allowed_keys)
    if unknown:
        return f"未知判据键 {unknown}"
    if "diagnostics_empty" in expected and expected.get("diagnostics_empty") is not True:
        return "diagnostics_empty 只能写成 true"
    return None


def judge_predicates(record, expected):
    """只评估结果类判据（不含 errno / error_class）。

    供分歧用例的「目标步骤」使用：目标步骤是否报错、报哪个错由调用方按声明
    单独判定，这里只重算 rows / rows_count / fields / affected / 诊断等可复算谓词。
    """
    if expected is None:
        return "observed", [{"check": "no_criterion", "ok": True}]
    problem = _expectation_problem(expected, EXPECTED_KEYS - {"errno", "error_class"})
    if problem:
        return "mismatch", [{"check": "invalid_expectation", "keys": sorted(expected),
                             "problem": problem, "ok": False}]
    if record.get("truncated") and ("rows" in expected or "rows_count" in expected):
        return "mismatch", [{"check": "incomplete_result", "ok": False}]
    if record.get("diagnostics_error") and set(expected) & DIAGNOSTIC_KEYS:
        return "mismatch", [{"check": "diagnostics_unavailable", "ok": False}]
    if record.get("diagnostics_truncated") and set(expected) & DIAGNOSTIC_KEYS:
        return "mismatch", [{"check": "diagnostics_incomplete", "ok": False}]
    ok, checks = _result_checks(record, expected)
    return ("match" if ok else "mismatch"), checks


def judge(record, expected):
    checks = []
    if expected is None:
        return "observed", [{"check": "no_criterion", "ok": True}]
    problem = _expectation_problem(expected, EXPECTED_KEYS)
    if problem or ("error_class" in expected and "errno" in expected):
        return "mismatch", [{"check": "invalid_expectation", "keys": sorted(expected),
                             "problem": problem or "error_class 与 errno 不能同时声明",
                             "ok": False}]
    if record.get("truncated") and ("rows" in expected or "rows_count" in expected):
        return "mismatch", [{"check": "incomplete_result", "ok": False}]
    if record.get("diagnostics_error") and set(expected) & DIAGNOSTIC_KEYS:
        return "mismatch", [{"check": "diagnostics_unavailable", "ok": False}]
    if record.get("diagnostics_truncated") and set(expected) & DIAGNOSTIC_KEYS:
        return "mismatch", [{"check": "diagnostics_incomplete", "ok": False}]
    if "error_class" in expected:
        allowed = ERROR_CLASSES.get(expected["error_class"], set())
        ok = record["errno"] in allowed
        checks.append({"check": "error_class", "expected": expected["error_class"],
                       "allowed_errnos": sorted(allowed), "actual": record["errno"], "ok": ok})
    else:
        exp_errno = expected.get("errno", 0)
        ok = record["errno"] == exp_errno
        checks.append({"check": "errno", "expected": exp_errno, "actual": record["errno"],
                       "ok": ok})
    rest_ok, rest_checks = _result_checks(record, expected)
    checks.extend(rest_checks)
    ok = ok and rest_ok
    return ("match" if ok else "mismatch"), checks


def execute(cur, sql, expected=None, max_rows=1000):
    record = {
        "sql": sql,
        "expected": expected,
        "error_kind": "none",
        "errno": 0,
        "message": None,
        "sqlstate": None,
        "sqlstate_available": False,
        "sqlstate_note": SQLSTATE_NOTE,
        "affected": None,
        "rows": None,
        "fields": None,
        "truncated": False,
        "diagnostics": [],
        "diagnostics_count": None,
        "diagnostics_truncated": False,
        "diagnostics_max_retained": None,
        "diagnostics_detail_limit": max_rows,
        "diagnostics_error": None,
        "diagnostics_source_unclear": False,
        "diagnostics_method": DIAGNOSTICS_METHOD,
        "ms": None,
        "verdict": None,
        "checks": [],
    }
    started = time.monotonic()
    try:
        cur.execute(sql)
        if cur.description:
            record["fields"] = [
                {"name": d[0], "type_code": d[1], "null_ok": (d[5] if len(d) > 5 else None)}
                for d in cur.description
            ]
            rows = cur.fetchmany(max_rows + 1)
            record["rows"] = [[cell(v) for v in row] for row in rows[:max_rows]]
            record["truncated"] = len(rows) > max_rows
        else:
            record["affected"] = cur.rowcount
    except pymysql.MySQLError as error:
        args = error.args
        record["errno"] = args[0] if args and isinstance(args[0], int) else -1
        record["message"] = str(args[1]) if len(args) > 1 else str(error)
        record["error_kind"] = classify_error(record["errno"], error)
    except Exception as error:  # 测试程序自身的异常，必须与数据库行为区分
        record["errno"] = -1
        record["message"] = f"{type(error).__name__}: {error}"
        record["error_kind"] = "program"
        record["program_error"] = True
    record["ms"] = round((time.monotonic() - started) * 1000, 3)
    record.update(collect_diagnostics(cur, sql, max_rows))
    record["verdict"], record["checks"] = judge(record, expected)
    return record
