"""8.0.22 预处理参数类型推导。

2026-12-14 等级缺口复核（reviews/levels-fix-8022）：

- 原有 6 个序列用例（3 上下文 × 2 句柄模式）的步骤、SQL、判据与 case_id 全部保持不变，
  已封存证据与 claims/definitions 中的步骤选择器仍然可以解析。
- 用例级 factors 每个因子只能登记一个等级（contracts/case.schema.json），
  因此序列用例仍按首次绑定值登记 lvl.S-prepare-context.binding.integer-one；
  其余绑定值改为**步骤级**绑定（param-var-text-a / param-var-null），只覆盖该绑定值
  真正使用的 SET @p 与 EXECUTE 两步。
- 追加 6 个单绑定值用例（<context>-text-a / <context>-null），让 text-a 与 null 两个等级
  在用例级可检索，并且单个绑定值的终态不再被同一用例内其它绑定值的不符掩盖。
  这些用例每次执行前重新 PREPARE，与序列用例中对应子序列的 SQL 相同。
"""
PACKAGE = "S-prepare-context"

CONTEXTS = [
    ("select-param", "SELECT ?"),
    ("select-param-plus-one", "SELECT ?+1"),
    ("cast-param-char", "SELECT CAST(? AS CHAR)"),
]
BINDINGS = [("integer-one", "1"), ("text-a", "'a'"), ("null", "NULL")]
MODES = [("same-handle", False), ("reprepare", True)]
# 仅对尚无用例级关联的两个等级追加单绑定值用例；integer-one 已由序列用例登记。
ISOLATED = [("text-a", "'a'"), ("null", "NULL")]

BASIS = ("8.0.22 发行说明：无上下文信息的参数按默认字符集的字符串处理；"
         "参数类型在准备时确定并跨执行保持（候选依据：news-8-0-22 Optimizer Notes）")
NO_CRITERION = "文本绑定到数值上下文的结果无独立依据"


def expected_rows(kit, context_slug, binding_slug):
    if context_slug == "select-param":
        return {"integer-one": [[kit.strcell("1")]],
                "text-a": [[kit.strcell("a")]],
                "null": [[kit.nullcell()]]}[binding_slug]
    if context_slug == "select-param-plus-one":
        return {"integer-one": [[kit.intcell(2)]],
                "text-a": None,
                "null": [[kit.nullcell()]]}[binding_slug]
    return {"integer-one": [[kit.strcell("1")]],
            "text-a": [[kit.strcell("a")]],
            "null": [[kit.nullcell()]]}[binding_slug]


def _read_step(kit, rows):
    return kit.step("EXECUTE s USING @p",
                    {"rows": rows} if rows is not None else None,
                    "read",
                    basis=BASIS if rows is not None else NO_CRITERION)


def _bindings(kit, case, context_sql, value_steps, status_step=None):
    """角色绑定：每个绑定值一条 input 记录，steps 只覆盖该值真正使用的两步。"""
    cid = case["case_id"]
    all_steps = [f"s{i:02d}" for i in range(1, len(case["steps"]) + 1)]
    out = [kit.binding(cid, None, "prepared_statement", "s", "subject", all_steps,
                       decl=context_sql, primary=True, slug="stmt-s",
                       note="被测：参数类型推导与跨执行保持")]
    for binding_slug, literal in BINDINGS:
        if binding_slug not in value_steps:
            continue
        out.append(kit.binding(
            cid, None, "session_var", "@p", "input", value_steps[binding_slug],
            decl=literal, slug=f"param-var-{binding_slug}",
            note=f"输入来源：用户变量绑定 {literal}"
                 f"（lvl.S-prepare-context.binding.{binding_slug}）；"
                 f"只覆盖该绑定值的 SET @p 与对应 EXECUTE 两步"))
    if status_step:
        out.append(kit.binding(cid, None, "statement", "SHOW SESSION STATUS", "observer",
                               [status_step], slug="status",
                               note="辅助：重准备计数；只覆盖该 SHOW 步骤"))
    out.append(kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"))
    return out


def build(conn, kit):
    cases = []
    seq = 1
    for context_slug, context_sql in CONTEXTS:
        for mode_slug, reprepare in MODES:
            steps = []
            value_steps = {}
            status_step = None
            if not reprepare:
                steps.append(kit.step(f"PREPARE s FROM '{context_sql}'", {}, "define", basis=BASIS))
            for binding_slug, literal in BINDINGS:
                if reprepare:
                    steps.append(kit.step(f"PREPARE s FROM '{context_sql}'", {}, "define", basis=BASIS))
                steps.append(kit.step(f"SET @p = {literal}", {}, "write"))
                set_step = len(steps)
                rows = expected_rows(kit, context_slug, binding_slug)
                steps.append(_read_step(kit, rows))
                exec_step = len(steps)
                if reprepare:
                    steps.append(kit.step("DEALLOCATE PREPARE s", {}, "cleanup"))
                value_steps[binding_slug] = [f"s{set_step:02d}", f"s{exec_step:02d}"]
            if not reprepare:
                steps.append(kit.step("SHOW SESSION STATUS LIKE 'Com_stmt_reprepare'", None, "observe"))
                status_step = f"s{len(steps):02d}"
                steps.append(kit.step("DEALLOCATE PREPARE s", {}, "cleanup"))
            case = kit.case(PACKAGE, f"{context_slug}-{mode_slug}", seq, {
                "fac.S-prepare-context.context": f"lvl.S-prepare-context.context.{context_slug}",
                "fac.S-prepare-context.handle-mode": f"lvl.S-prepare-context.handle-mode.{mode_slug}",
                "fac.S-prepare-context.binding": "lvl.S-prepare-context.binding.integer-one",
                "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
            }, steps, expect="success",
                resolved={"context_sql": context_sql, "bindings": [b[1] for b in BINDINGS],
                          "reprepare": reprepare},
                notes=f"{context_sql}（{'每次重新准备' if reprepare else '同一句柄'}）")
            case["bindings"] = _bindings(kit, case, context_sql, value_steps, status_step)
            cases.append(case)
            seq += 1

    # 单绑定值用例：text-a 与 null 的用例级关联（执行前重新 PREPARE）。
    for context_slug, context_sql in CONTEXTS:
        for binding_slug, literal in ISOLATED:
            steps = [kit.step(f"PREPARE s FROM '{context_sql}'", {}, "define", basis=BASIS),
                     kit.step(f"SET @p = {literal}", {}, "write")]
            set_step = len(steps)
            rows = expected_rows(kit, context_slug, binding_slug)
            steps.append(_read_step(kit, rows))
            exec_step = len(steps)
            steps.append(kit.step("DEALLOCATE PREPARE s", {}, "cleanup"))
            case = kit.case(PACKAGE, f"{context_slug}-{binding_slug}", seq, {
                "fac.S-prepare-context.context": f"lvl.S-prepare-context.context.{context_slug}",
                "fac.S-prepare-context.handle-mode": "lvl.S-prepare-context.handle-mode.reprepare",
                "fac.S-prepare-context.binding": f"lvl.S-prepare-context.binding.{binding_slug}",
                "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
            }, steps, expect="success" if rows is not None else "no_criterion",
                no_criterion_reason=None if rows is not None else NO_CRITERION,
                resolved={"context_sql": context_sql, "bindings": [literal], "reprepare": True},
                notes=f"{context_sql}（单次绑定 {literal}，执行前重新准备）")
            case["bindings"] = _bindings(
                kit, case, context_sql, {binding_slug: [f"s{set_step:02d}", f"s{exec_step:02d}"]})
            cases.append(case)
            seq += 1
    return cases + _trace_cases(kit)


# ---------------------------------------------------------------------------
# fix-03 任务 23：SQL PREPARE 的同句柄 / 重新准备逐步追踪（编号 2001 起，私有区段）
#
# 既有 6 个序列用例（0001-0006）与 6 个单绑定值用例（0007-0012）原样保留：
# 其中 select-param-same-handle.0001 与 select-param-reprepare.0002 仍按 mismatch 登记，
# 判据不移动、不改写。本段新增用例只做一件事：把「哪一次 EXECUTE 触发了自动重准备」
# 逐步记录下来，并同时保存字段类型、绑定值与诊断。
#
# 判据链（8.0.22 期手册快照 §13.5.1 PREPARE，SHA256 a3cca759…；8.0.22 发行说明，SHA256 19045f88…）：
#   派生类型：
#     - 「If a parameter is an immediate member of a SELECT list that is not part of an INSERT
#       statement, the derived type of the parameter is VARCHAR」→ SELECT ?
#     - 「A parameter which is an operand of a binary arithmetic operator has the same data type
#       as the other operand」→ SELECT ?+1 的派生类型与字面量 1 相同（INTEGER）
#     - 「A parameter which is the operand of a CAST() has the same type as specified by the
#       CAST()」→ SELECT CAST(? AS CHAR)
#   免重准备条件：
#     - 「NULL is used as the actual parameter value.」
#     - 「A parameter is an operand of a CAST().」
#     - 「A parameter is a string. (In this case, an implicit CAST(? AS derived_type) is performed.)」
#     - 「The derived type and actual type of the parameter are both INTEGER and have the same sign.」
#     - 「Both the derived type and the actual type are string types.」
#   「For cases other than those just listed, the statement is reprepared and the actual parameter
#    types are used instead of the derived parameter types.」
#   字段类型码为 MySQL 协议常量（include/field_types.h，SHA256 7894b4de…）：
#   MYSQL_TYPE_LONGLONG=8、MYSQL_TYPE_VAR_STRING=253。
#   隐式 CAST('a' AS INTEGER) 产生 1292（ER_TRUNCATED_WRONG_VALUE，服务端错误参考）。
#   Com_stmt_reprepare 为会话级累计计数（performance_schema.session_status），增量 = 执行后 − 执行前。
# 原生协议绑定（COM_STMT_PREPARE / COM_STMT_EXECUTE）不在本用例范围，结论不得外推。
# ---------------------------------------------------------------------------

RP_SUB = ("(SELECT VARIABLE_VALUE FROM performance_schema.session_status "
          "WHERE VARIABLE_NAME = 'Com_stmt_reprepare')")

TRACE_BASIS_DERIVED = {
    "select-param": "手册 §13.5.1：SELECT 列表中非 INSERT 的直接成员参数，派生类型为 VARCHAR",
    "select-param-plus-one": "手册 §13.5.1：二元算术运算符的操作数参数，派生类型与另一操作数（字面量 1）相同",
    "cast-param-char": "手册 §13.5.1：CAST() 的操作数参数，派生类型为 CAST() 指定的类型（CHAR）",
}
TRACE_BASIS_MODE = {
    "same-handle": "同一 PREPARE 句柄：首次 EXECUTE 触发的自动重准备会把参数类型改为实际类型，"
                   "此后同一句柄内保持该类型",
    "reprepare": "每次 EXECUTE 前重新 PREPARE：每次都从派生类型重新判定",
}
TRACE_BASIS_FIELD = ("MySQL 协议字段类型常量 include/field_types.h：MYSQL_TYPE_LONGLONG=8、"
                     "MYSQL_TYPE_VAR_STRING=253（tag mysql-8.0.22，SHA256 7894b4de…）")
TRACE_BASIS_DELTA = ("performance_schema.session_status 的 Com_stmt_reprepare 为会话级累计计数；"
                     "增量 = 本次 EXECUTE 之后 − 之前；判据按手册 §13.5.1 的免重准备条件独立推导")


def _trace_expect(kit, context_slug, mode_slug, binding_slug):
    """返回 (rows, field_type_codes, warning_subset 或 None, reprepare 增量)。

    全部由 PREPARE §13.5.1 的派生类型与免重准备条件推出，不取自实测。
    """
    int_rows = {"integer-one": [[kit.intcell(1)]], "text-a": [[kit.intcell(0)]],
                "null": [[kit.nullcell()]]}
    plus_rows = {"integer-one": [[kit.intcell(2)]], "text-a": [[kit.intcell(1)]],
                 "null": [[kit.nullcell()]]}
    cast_rows = {"integer-one": [[kit.strcell("1")]], "text-a": [[kit.strcell("a")]],
                 "null": [[kit.nullcell()]]}
    if context_slug == "select-param":
        if mode_slug == "same-handle":
            # 首次整数绑定：派生 VARCHAR、实际 INTEGER，不属任何免重准备条件 → 重准备，
            # 之后参数类型固定为 INTEGER；文本绑定走「参数是字符串」→ 隐式 CAST，不重准备。
            return (int_rows[binding_slug], [8],
                    [1292] if binding_slug == "text-a" else None,
                    1 if binding_slug == "integer-one" else 0)
        # 重新准备：每次都从派生类型 VARCHAR 重新判定
        return ({"integer-one": [[kit.intcell(1)]], "text-a": [[kit.strcell("a")]],
                 "null": [[kit.nullcell()]]}[binding_slug],
                [8] if binding_slug == "integer-one" else [253],
                None,
                1 if binding_slug == "integer-one" else 0)
    if context_slug == "select-param-plus-one":
        # 派生类型 INTEGER：整数同号、字符串隐式 CAST、NULL 均免重准备
        return (plus_rows[binding_slug], [8],
                [1292] if binding_slug == "text-a" else None, 0)
    # cast-param-char：参数是 CAST() 的操作数 → 永不重准备，结果为字符串
    return (cast_rows[binding_slug], [253], None, 0)


def _trace_cases(kit):
    cases = []
    seq = 2001
    for context_slug, context_sql in CONTEXTS:
        for mode_slug, reprepare in MODES:
            steps = []
            value_steps = {}
            if not reprepare:
                steps.append(kit.step(f"PREPARE s FROM '{context_sql}'", {}, "define",
                                      basis=TRACE_BASIS_DERIVED[context_slug]))
            for binding_slug, literal in BINDINGS:
                if reprepare:
                    steps.append(kit.step(f"PREPARE s FROM '{context_sql}'", {}, "define",
                                          basis=TRACE_BASIS_DERIVED[context_slug]))
                steps.append(kit.step(f"SET @p = {literal}", {}, "write",
                                      basis=f"绑定值 {literal}（用户变量 @p）"))
                set_step = len(steps)
                steps.append(kit.step(f"SET @rp0 = CAST({RP_SUB} AS SIGNED)", {}, "observe",
                                      basis="记录本次 EXECUTE 之前的 Com_stmt_reprepare 累计值"))
                rows, type_codes, warnings, delta = _trace_expect(
                    kit, context_slug, mode_slug, binding_slug)
                expected = {"rows": rows, "field_type_codes": type_codes}
                if warnings:
                    expected["warning_subset"] = warnings
                steps.append(kit.step("EXECUTE s USING @p", expected, "read",
                                      basis=f"{TRACE_BASIS_DERIVED[context_slug]}；"
                                            f"{TRACE_BASIS_MODE[mode_slug]}；{TRACE_BASIS_FIELD}"))
                exec_step = len(steps)
                steps.append(kit.step(f"SELECT CAST({RP_SUB} AS SIGNED) - @rp0",
                                      {"rows": [[kit.intcell(delta)]]}, "observe",
                                      basis=TRACE_BASIS_DELTA))
                if reprepare:
                    steps.append(kit.step("DEALLOCATE PREPARE s", {}, "cleanup"))
                value_steps[binding_slug] = [f"s{set_step:02d}", f"s{exec_step:02d}"]
            if not reprepare:
                steps.append(kit.step("DEALLOCATE PREPARE s", {}, "cleanup"))
            case = kit.case(PACKAGE, f"reprepare-trace-{context_slug}-{mode_slug}", seq, {
                "fac.S-prepare-context.context": f"lvl.S-prepare-context.context.{context_slug}",
                "fac.S-prepare-context.handle-mode":
                    f"lvl.S-prepare-context.handle-mode.{mode_slug}",
                "fac.S-prepare-context.binding": "lvl.S-prepare-context.binding.integer-one",
                "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
            }, steps, expect="success",
                resolved={"context_sql": context_sql, "bindings": [b[1] for b in BINDINGS],
                          "reprepare": reprepare, "trace": "per-execute"},
                notes=f"{context_sql}（{'每次重新准备' if reprepare else '同一句柄'}）："
                      f"逐步记录字段类型、绑定值、诊断与 Com_stmt_reprepare 增量")
            case["assertion_scope"] = "behavior"
            case["asserted_steps"] = [i for i, s in enumerate(steps, 1)
                                      if s.get("expected") is not None]
            case["bindings"] = _bindings(kit, case, context_sql, value_steps)
            cases.append(case)
            seq += 1
    return cases
