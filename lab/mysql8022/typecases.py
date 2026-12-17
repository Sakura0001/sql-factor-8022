"""Generic case generator for data-type packages.

A type package's catalog (catalog/8022/T-type-<name>.json) carries the authored
knowledge: declaration forms, value samples with expected outcomes, comparison
and conversion samples, special cases. This module turns that knowledge into
deterministic cases. Nothing here knows about a specific type.
"""
from __future__ import annotations

META_SQL = ("SELECT DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, "
            "CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION, NUMERIC_SCALE, DATETIME_PRECISION, "
            "CHARACTER_SET_NAME, COLLATION_NAME, EXTRA FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'b'")

MODES = {
    "strict": "'STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION'",
    "loose": "'NO_ENGINE_SUBSTITUTION'",
    "instance-default": None,
}


def cell_from(kit, kind, value):
    if kind == "any":
        return {"t": "any"}
    if kind == "null" or value is None:
        return kit.nullcell()
    if kind == "int":
        return kit.intcell(value)
    if kind == "str":
        return kit.strcell(value)
    if kind == "hex":
        return kit.hexcell(value)
    if kind == "decimal":
        return kit.deccell(value)
    if kind == "float":
        return {"t": "float", "v": repr(float(value))}
    if kind == "date":
        return {"t": "date", "v": str(value)}
    if kind == "datetime":
        return {"t": "datetime", "v": str(value)}
    if kind == "time":
        return {"t": "time", "v": str(value)}
    if kind == "cell":
        return value
    raise ValueError(f"未知单元格类型：{kind}")


def _metadata_expected(kit, meta):
    if not meta:
        return None
    order = ["data_type", "column_type", "is_nullable", "char_max", "char_octet",
             "numeric_precision", "numeric_scale", "datetime_precision",
             "charset", "collation", "extra"]
    row = []
    for key in order:
        if key not in meta:
            row.append({"t": "any"})
            continue
        spec = meta[key]
        if isinstance(spec, dict):
            row.append(cell_from(kit, spec.get("kind", "str"), spec.get("value")))
        elif spec is None:
            row.append(kit.nullcell())
        elif isinstance(spec, int):
            row.append(kit.intcell(spec))
        else:
            row.append(kit.strcell(str(spec)))
    return {"rows": [row]}


def _bindings(kit, case, decl, subject_note, extra=None):
    cid = case["case_id"]
    steps = [f"s{i:02d}" for i in range(1, len(case["steps"]) + 1)]
    out = [
        kit.binding(cid, "b", "column", "t.b", "subject", steps, decl=decl, primary=True,
                    note=subject_note),
        kit.binding(cid, None, "table", "t", "context", ["s01"], decl="InnoDB DYNAMIC 单列",
                    slug="table"),
        kit.binding(cid, None, "metadata", "information_schema.COLUMNS", "observer", steps,
                    slug="columns-metadata"),
        kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
    ]
    for item in (extra or []):
        out.append(kit.binding(cid, item.get("alias"), item["entity_kind"], item["entity_ref"],
                               item["role"], item.get("steps", steps), decl=item.get("decl"),
                               slug=item.get("slug"), note=item.get("note", "")))
    return out


def _declares_error(expected):
    return isinstance(expected, dict) and ("errno" in expected or "error_class" in expected)


def _with_requires(steps):
    """默认每个步骤依赖前一个主步骤；步骤可用 requires 显式覆盖。

    审计要求：被拒绝的动作之后，**状态回查必须照常执行**，不能因为前一步报错而被跳过。
    因此在某个步骤声明了预期错误之后，后续的 read/observe 步骤标记为 independent。
    """
    out = []
    after_reject = False
    for index, step in enumerate(steps, 1):
        item = dict(step)
        if item.get("requires") is None:
            if item.get("independent") or item.get("phase") == "cleanup":
                item["requires"] = []
            elif after_reject and item.get("phase") in ("read", "observe"):
                item["requires"] = []
                item["independent"] = True
            else:
                item["requires"] = [index - 1] if index > 1 else []
        if _declares_error(item.get("expected")):
            after_reject = True
        out.append(item)
    return out


def _reject_step(steps):
    """被拒绝的目标步骤：最后一个声明了预期错误号/错误类别的被断言步骤。"""
    for index in range(len(steps), 0, -1):
        if _declares_error(steps[index - 1].get("expected")):
            return index
    return None


def _scope_and_asserted(steps, family="behavior"):
    """返回 (验证范围, 被断言的步骤序号)。

    declaration：只断言了声明本身或描述声明结果的元数据观察；
    behavior：断言了写入、读取或状态回查；
    none：没有任何独立断言。
    """
    asserted = [i for i, s in enumerate(steps, 1) if s.get("expected") is not None]
    if not asserted:
        return "none", []
    if family == "declaration":
        return "declaration", asserted
    behavior = [i for i in asserted if steps[i - 1].get("phase") in ("write", "read")]
    return ("behavior" if behavior else "declaration"), asserted


def build_type_cases(catalog, kit):
    package = catalog["package"]
    spec = catalog["type"]
    default_decl = spec.get("default_declaration", spec["name"])
    readback = spec.get("readback_expr", "b")
    cases = []
    seq = 1

    def add(scenario, factors, steps, expect, resolved, notes, session=None,
            no_criterion_reason=None, extra_bindings=None, decl=None):
        nonlocal seq
        case = kit.case(package, scenario, seq, factors, steps, expect=expect,
                        session=session or {}, resolved=resolved, notes=notes,
                        no_criterion_reason=no_criterion_reason)
        case["bindings"] = _bindings(kit, case, decl or default_decl,
                                     f"被测：{spec['name']} 的{scenario}", extra_bindings)
        cases.append(case)
        seq += 1
        return case

    # ---------------- 1. 声明与归一化 ----------------
    for d in catalog.get("declarations", []):
        sql = f"CREATE TABLE t (b {d['sql']}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC"
        factors = {f"fac.{package}.declaration": f"lvl.{package}.declaration.{d['slug']}",
                   "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default"}
        if d.get("outcome", "accept") == "reject":
            expected = None
            if d.get("error_class"):
                expected = {"error_class": d["error_class"]}
            elif d.get("errno"):
                expected = {"errno": d["errno"]}
            steps = _with_requires([kit.step(sql, expected, "define", basis=d.get("basis", ""))])
            scope, asserted = _scope_and_asserted(steps, "declaration")
            case = add("declaration", factors, steps, "reject", {"sql": d["sql"]},
                       f"声明 {d['sql']} 应被拒绝", decl=d["sql"])
            case["assertion_scope"] = scope
            case["asserted_steps"] = asserted
            case["reject_step"] = 1
            continue
        steps = _with_requires([
            kit.step(sql, {} if d.get("warnings") is None else {"warning_subset": d["warnings"]},
                     "define", basis=d.get("basis", "")),
            kit.step(META_SQL, _metadata_expected(kit, d.get("metadata")), "observe",
                     basis=d.get("metadata_basis", "")),
            kit.step("SHOW CREATE TABLE t", None, "observe")])
        scope, asserted = _scope_and_asserted(steps, "declaration")
        case = add("declaration", factors, steps, "success",
                   {"sql": d["sql"], "normalized": d.get("normalized")},
                   f"声明 {d['sql']} 可用并归一化", decl=d["sql"])
        case["assertion_scope"] = scope
        case["asserted_steps"] = asserted

    # ---------------- 2. 取值边界与回读 ----------------
    for v in catalog.get("value_samples", []):
        decl = v.get("declaration", default_decl)
        mode = v.get("mode", "strict")
        session = {}
        if MODES.get(mode):
            session["sql_mode"] = MODES[mode]
        factors = {f"fac.{package}.value": f"lvl.{package}.value.{v['slug']}",
                   "fac.shared.session-sql-mode": f"lvl.shared.session-sql-mode.{mode}",
                   "fac.shared.column-nullability":
                       "lvl.shared.column-nullability.not-null" if v.get("not_null") else
                       "lvl.shared.column-nullability.nullable"}
        steps = [
            kit.step(f"CREATE TABLE t (b {decl}{' NOT NULL' if v.get('not_null') else ''}) "
                     "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        ]
        outcome = v["outcome"]
        insert_expected = None
        if outcome == "reject":
            if v.get("error_class"):
                insert_expected = {"error_class": v["error_class"]}
            elif v.get("errno"):
                insert_expected = {"errno": v["errno"]}
        elif outcome == "accept":
            insert_expected = {"warning_subset": v["warnings"]} if v.get("warnings") else {}
        steps.append(kit.step(f"INSERT INTO t VALUES ({v['literal']})", insert_expected, "write",
                              basis=v.get("basis", "")))
        if outcome == "accept":
            rows = None
            if v.get("readback") is not None:
                rows = {"rows": [[cell_from(kit, v.get("readback_kind", "str"), v["readback"])]]}
            steps.append(kit.step(f"SELECT {readback} FROM t", rows, "read",
                                  basis=v.get("readback_basis", "")))
        elif outcome == "reject":
            # 被拒绝的写入之后必须回查实际数据状态（审计要求），并给出独立判据：
            # 单行写入被拒绝后，新建的表应保持为空。
            steps.append(kit.step(f"SELECT {readback} FROM t", {"rows_count": 0}, "read",
                                  basis="被拒绝的写入不产生行"))
        else:
            # 结果不确定（either）：状态回查不依赖写入是否成功，必须照常执行
            state_step = kit.step(f"SELECT {readback} FROM t", None, "read")
            state_step["independent"] = True
            steps.append(state_step)
        steps = _with_requires(steps)
        scope, asserted = _scope_and_asserted(steps)
        case = add("value-boundary", factors, steps,
                   {"accept": "success", "reject": "reject"}.get(outcome, "either"),
                   {"literal": v["literal"], "mode": mode, "declaration": decl,
                    "expected_readback": v.get("readback")},
                   f"{decl} 写入 {v['literal']}（{mode}）", session=session, decl=decl)
        case["assertion_scope"] = scope
        case["asserted_steps"] = asserted
        if outcome == "reject":
            case["reject_step"] = 2

    # ---------------- 3. 比较与排序 ----------------
    for c in catalog.get("compare_samples", []):
        decl = c.get("declaration", default_decl)
        rows_sql = ", ".join(f"({i + 1}, {lit})" for i, lit in enumerate(c["literals"]))
        steps = [
            kit.step(f"CREATE TABLE t (id INT PRIMARY KEY, b {decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                     {}, "define"),
            kit.step(f"INSERT INTO t VALUES {rows_sql}", {}, "write"),
            kit.step(c["sql"], {"rows": [[kit.intcell(i) for i in r] for r in c["expect_rows"]]}
                     if c.get("expect_rows") else None, "read", basis=c.get("basis", "")),
        ]
        steps = _with_requires(steps)
        scope, asserted = _scope_and_asserted(steps)
        case = add("compare", {f"fac.{package}.compare": f"lvl.{package}.compare.{c['slug']}",
                               "fac.shared.session-sql-mode":
                                   "lvl.shared.session-sql-mode.instance-default"},
                   steps, "success" if c.get("expect_rows") else "no_criterion",
                   {"literals": c["literals"], "sql": c["sql"]},
                   c.get("note", f"{decl} 比较与排序"),
                   no_criterion_reason=None if c.get("expect_rows") else "比较结果无独立判据",
                   decl=decl)
        case["assertion_scope"] = scope
        case["asserted_steps"] = asserted

    # ---------------- 4. 隐式转换 ----------------
    for c in catalog.get("convert_samples", []):
        decl = c.get("declaration", default_decl)
        insert_expected = ({"error_class": c["error_class"]} if c.get("error_class") else
                           ({"errno": c["errno"]} if c.get("errno") else
                            ({"warning_subset": c["warnings"]} if c.get("warnings") else
                             ({} if c.get("outcome", "accept") == "accept" else None))))
        read_expected = ({"rows": [[cell_from(kit, c.get("readback_kind", "str"), c["readback"])]]}
                         if c.get("readback") is not None else None)
        if read_expected is None and (c.get("errno") or c.get("error_class")):
            # 预期被拒绝的转换：回查实际数据状态（被拒绝的写入不产生行）
            read_expected = {"rows_count": 0}
            read_basis = "被拒绝的写入不产生行"
        else:
            read_basis = c.get("readback_basis", "")
        steps = [
            kit.step(f"CREATE TABLE t (b {decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
            kit.step(f"INSERT INTO t VALUES ({c['literal']})", insert_expected,
                     "write", basis=c.get("basis", "")),
            kit.step(f"SELECT {c.get('readback', readback)} FROM t", read_expected, "read",
                     basis=read_basis),
        ]
        if not (c.get("errno") or c.get("error_class")) and c.get("outcome") == "either":
            # 结果不确定（either）：状态回查不依赖写入是否成功，必须照常执行
            steps[-1]["independent"] = True
        steps = _with_requires(steps)
        scope, asserted = _scope_and_asserted(steps)
        conv_expect = ("reject" if (c.get("errno") or c.get("error_class")) else
                       "either" if c.get("outcome") == "either" else
                       "success" if c.get("readback") is not None else "no_criterion")
        case = add("conversion", {f"fac.{package}.conversion": f"lvl.{package}.conversion.{c['slug']}",
                                  "fac.shared.session-sql-mode":
                                      f"lvl.shared.session-sql-mode.{c.get('mode', 'strict')}"},
                   steps, conv_expect,
                   {"literal": c["literal"]}, c.get("note", f"{decl} 隐式转换"),
                   session={"sql_mode": MODES[c["mode"]]} if MODES.get(c.get("mode", "strict")) else {},
                   no_criterion_reason=None if (c.get("readback") is not None or c.get("errno")
                                                or c.get("error_class"))
                   else "转换结果无独立判据", decl=decl)
        case["assertion_scope"] = scope
        case["asserted_steps"] = asserted
        if c.get("errno") or c.get("error_class"):
            case["reject_step"] = 2

    # ---------------- 5. 类型特有 ----------------
    for s in catalog.get("special", []):
        steps = []
        for item in s["steps"]:
            expected = item.get("expected")
            if expected and "rows" in expected:
                expected = {"rows": [[cell_from(kit, c.get("kind", "str"), c.get("value"))
                                      if isinstance(c, dict) else cell_from(kit, "str", c)
                                      for c in row] for row in expected["rows"]]}
            steps.append(kit.step(item["sql"], expected, item.get("phase", "sql"),
                                  basis=item.get("basis", "")))
        steps = _with_requires(steps)
        scope, asserted = _scope_and_asserted(steps)
        case = add(f"special-{s['slug']}",
                   {f"fac.{package}.special": f"lvl.{package}.special.{s['slug']}",
                    "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default"},
                   steps, s.get("expect", "success"), {"note": s.get("note", "")},
                   s.get("note", s["slug"]), decl=s.get("declaration", default_decl))
        case["assertion_scope"] = scope
        case["asserted_steps"] = asserted
        # ---------------- 6. 对象上下文 ----------------
    for ctx in catalog.get("contexts", []):
        steps = []
        for item in ctx["steps"]:
            expected = item.get("expected")
            if expected and "rows" in expected:
                expected = {"rows": [[cell_from(kit, c.get("kind", "str"), c.get("value"))
                                      if isinstance(c, dict) else cell_from(kit, "str", c)
                                      for c in row] for row in expected["rows"]]}
            steps.append(kit.step(item["sql"], expected, item.get("phase", "sql"),
                                  basis=item.get("basis", "")))
        steps = _with_requires(steps)
        scope, asserted = _scope_and_asserted(steps)
        expect = {"accept": "success", "reject": "reject"}.get(ctx["outcome"], "either")
        case = add(f"context-{ctx['slug']}",
                   {f"fac.{package}.context": f"lvl.{package}.context.{ctx['slug']}",
                    "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default"},
                   steps, expect,
                   {"context": ctx["slug"], "description": ctx.get("description", ""),
                    "expected_outcome": ctx["outcome"]},
                   ctx.get("description", ctx["slug"]),
                   decl=ctx.get("declaration", default_decl))
        case["reset_sql"] = ["DROP TABLE IF EXISTS t", "DROP TABLE IF EXISTS p",
                             "DROP VIEW IF EXISTS v", "DROP PROCEDURE IF EXISTS p",
                             "DROP TRIGGER IF EXISTS tr"]
        case["cleanup_sql"] = list(case["reset_sql"])
        case["assertion_scope"] = scope
        case["asserted_steps"] = asserted
        if expect == "reject":
            target = _reject_step(steps)
            if target is not None:
                case["reject_step"] = target
        case["no_criterion_reason"] = (None if expect != "either"
                                       else "该上下文的行为没有独立判据，按观察记录")
    return cases
