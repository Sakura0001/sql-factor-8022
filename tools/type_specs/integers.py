"""整数类型：TINYINT / SMALLINT / MEDIUMINT / INT / BIGINT（含 UNSIGNED）。"""

MANUAL = [{"type": "manual", "url": "https://dev.mysql.com/doc/refman/8.0/en/integer-types.html",
           "note": "取值范围与存储字节；8.0 手册跨补丁更新，仅作候选来源"}]


def int_spec(name, package, aliases, storage, smin, smax, umin, umax, width_default=None,
             extra_notes=(), precision=None):
    if precision is None:
        precision = len(str(smax))
    decls = [
        {"slug": "bare", "sql": name, "outcome": "accept",
         "metadata": {"data_type": name.lower(), "column_type": name.lower(),
                      "is_nullable": "YES", "numeric_precision": precision,
                      "numeric_scale": 0},
         "basis": "手册：默认有符号；NUMERIC_PRECISION 等于有符号最大值的十进制位数"},
        {"slug": "unsigned", "sql": f"{name} UNSIGNED", "outcome": "accept",
         "metadata": {"data_type": name.lower(), "column_type": f"{name.lower()} unsigned",
                      "is_nullable": "YES"},
         "basis": "手册：UNSIGNED 使下界为 0"},
        {"slug": "display-width", "sql": f"{name}({width_default or 11})", "outcome": "accept",
         "metadata": {"data_type": name.lower(), "column_type": name.lower()},
         "basis": "8.0.17 起显示宽度弃用，COLUMN_TYPE 不再显示宽度"},
        {"slug": "not-null", "sql": f"{name} NOT NULL", "outcome": "accept",
         "metadata": {"data_type": name.lower(), "is_nullable": "NO"},
         "basis": "NOT NULL 改变 IS_NULLABLE"},
        {"slug": "zerofill", "sql": f"{name}({width_default or 11}) ZEROFILL", "outcome": "accept",
         "metadata": {"data_type": name.lower()},
         "basis": "ZEROFILL 隐含 UNSIGNED；COLUMN_TYPE 形式按观察记录"},
        {"slug": "width-too-large", "sql": f"{name}(999)", "outcome": "reject", "error_class": "display_width",
         "basis": "显示宽度上限 255"},
    ]
    values = [
        {"slug": "min", "literal": str(smin), "mode": "strict", "outcome": "accept",
         "readback": smin, "readback_kind": "int", "boundary": True,
         "basis": "手册：有符号下界"},
        {"slug": "max", "literal": str(smax), "mode": "strict", "outcome": "accept",
         "readback": smax, "readback_kind": "int", "boundary": True,
         "basis": "手册：有符号上界"},
        {"slug": "below-min-strict", "literal": str(smin - 1), "mode": "strict",
         "outcome": "reject", "errno": 1264, "error_class": "out_of_range", "boundary": True,
         "basis": "严格模式越界报 1264 Out of range value"},
        {"slug": "below-min-loose", "literal": str(smin - 1), "mode": "loose",
         "outcome": "accept", "warnings": [1264], "readback": smin, "readback_kind": "int",
         "boundary": True, "basis": "非严格模式截断到边界并告警"},
        {"slug": "above-max-strict", "literal": str(smax + 1), "mode": "strict",
         "outcome": "reject", "errno": 1264, "error_class": "out_of_range", "boundary": True,
         "basis": "严格模式越界报 1264"},
        {"slug": "above-max-loose", "literal": str(smax + 1), "mode": "loose",
         "outcome": "accept", "warnings": [1264], "readback": smax, "readback_kind": "int",
         "boundary": True, "basis": "非严格模式截断到边界并告警"},
        {"slug": "zero", "literal": "0", "mode": "strict", "outcome": "accept",
         "readback": 0, "readback_kind": "int"},
        {"slug": "negative-zero", "literal": "-0", "mode": "strict", "outcome": "accept",
         "readback": 0, "readback_kind": "int"},
        {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
         "readback": None, "readback_kind": "null", "boundary": True},
        {"slug": "text-numeric", "literal": "'12'", "mode": "strict", "outcome": "accept",
         "readback": 12, "readback_kind": "int", "basis": "文本按隐式转换写入"},
        {"slug": "text-prefix-strict", "literal": "'12abc'", "mode": "strict",
         "outcome": "either", "basis": "前缀数字加非法尾部的严格模式行为按观察记录"},
        {"slug": "text-prefix-loose", "literal": "'12abc'", "mode": "loose",
         "outcome": "either", "basis": "前缀数字加非法尾部的非严格模式行为按观察记录"},
        {"slug": "text-invalid-strict", "literal": "'abc'", "mode": "strict", "outcome": "reject", "error_class": "incorrect_value",
         "errno": 1366, "basis": "严格模式非法整数报 1366"},
        {"slug": "text-invalid-loose", "literal": "'abc'", "mode": "loose", "outcome": "accept",
         "warnings": [1366], "readback": 0, "readback_kind": "int",
         "basis": "非严格模式写入 0 并告警"},
        {"slug": "decimal-input", "literal": "1.5", "mode": "strict", "outcome": "either",
         "basis": "小数写入整数列的行为按观察记录"},
        {"slug": "unsigned-max", "literal": str(umax), "mode": "strict", "outcome": "accept",
         "declaration": f"{name} UNSIGNED", "readback": umax, "readback_kind": "int",
         "boundary": True, "basis": "手册：无符号上界"},
        {"slug": "unsigned-min", "literal": str(umin), "mode": "strict", "outcome": "accept",
         "declaration": f"{name} UNSIGNED", "readback": umin, "readback_kind": "int",
         "boundary": True},
        {"slug": "unsigned-below-min", "literal": str(umin - 1), "mode": "strict",
         "outcome": "reject", "errno": 1264, "error_class": "out_of_range",
         "declaration": f"{name} UNSIGNED",
         "boundary": True, "basis": "无符号下界为 0"},
    ]
    compare = [{
        "slug": "order-with-null",
        "literals": ["NULL", str(smin), "0", str(smax)],
        "sql": "SELECT id FROM t ORDER BY b, id",
        "expect_rows": [[1], [2], [3], [4]],
        "basis": "ORDER BY 升序时 NULL 排在最前（手册：NULL 值在升序中最先）",
        "note": "含 NULL 的升序排序",
    }]
    convert = [{
        "slug": "text-to-int-loose", "literal": "'12abc'", "mode": "loose",
        "outcome": "either",
        "basis": "非严格模式下前缀数字的转换结果按观察记录",
        "note": "文本前缀数字（非严格）",
    }]
    def ev(levels, steps, note):
        """步骤级证据条目：按取值因子选中用例，再绑定具体步骤（s02 写入 / s03 回读）。"""
        return {"select": {"scenario": "value-boundary",
                           "factors_in": {f"fac.{package}.value":
                                          [f"lvl.{package}.value.{lv}" for lv in levels]}},
                "steps": steps, "note": note}

    # 步骤绑定：除序号外再约束阶段与 SQL 特征，步骤编号漂移时宁可降级也不绑错步骤
    write_ok = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES"}
    read_rows = {"step": "s03", "expect_phase": "read", "sql_contains": "FROM t",
                 "criterion_keys": ["rows"]}

    # 声明场景 / 比较场景的步骤绑定：同样同时约束阶段、SQL 特征与判据键
    define_ok = {"step": "s01", "expect_phase": "define", "sql_contains": "CREATE TABLE t (b "}
    meta_rows = {"step": "s02", "expect_phase": "observe",
                 "sql_contains": "information_schema.COLUMNS", "criterion_keys": ["rows"]}
    cmp_write = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES"}
    order_rows = {"step": "s03", "expect_phase": "read", "sql_contains": "ORDER BY b, id",
                  "criterion_keys": ["rows"]}

    def decl_ev(levels, steps, note):
        """声明场景的步骤级证据条目：按声明形式因子选中用例（只引用 define/observe 步骤）。"""
        return {"select": {"scenario": "declaration",
                           "factors_in": {f"fac.{package}.declaration":
                                          [f"lvl.{package}.declaration.{lv}" for lv in levels]}},
                "steps": steps, "note": note}

    def cmp_ev(levels, steps, note):
        """比较场景的步骤级证据条目：按比较因子选中用例。"""
        return {"select": {"scenario": "compare",
                           "factors_in": {f"fac.{package}.compare":
                                          [f"lvl.{package}.compare.{lv}" for lv in levels]}},
                "steps": steps, "note": note}

    claims = [
        {"slug": "declaration-forms",
         "statement": f"{name} 在 8.0.22 上可声明为裸类型、UNSIGNED、显示宽度与 NOT NULL："
                      f"四种声明的建表都被接受；information_schema 中 DATA_TYPE 均为 {name.lower()}，"
                      f"{name}({width_default or 11}) 的 COLUMN_TYPE 为 {name.lower()}（不含显示宽度），"
                      f"UNSIGNED 形式的 COLUMN_TYPE 为 {name.lower()} unsigned，"
                      "NOT NULL 形式的 IS_NULLABLE 为 NO。",
         "conditions": {"type": name, "declarations": "bare / unsigned / display-width / not-null",
                        "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [decl_ev(["bare", "unsigned", "display-width", "not-null"],
                              [define_ok, meta_rows],
                              "四种声明的建表被接受（s01）；元数据查询 s02 的行断言验证 "
                              "DATA_TYPE / COLUMN_TYPE / IS_NULLABLE")],
         "criterion": "MySQL 8.0 手册 13.1.3 Integer Types（声明形式）与显示宽度自 8.0.17 起弃用的说明："
                      "显示宽度不再出现在 COLUMN_TYPE 中；步骤 s02 的行断言直接验证元数据。"},
        {"slug": "signed-range",
         "statement": f"{name} 的手册有符号下界 {smin} 与上界 {smax} 均可写入，并原样回读为同样的整数。",
         "conditions": {"type": name, "declaration": "裸类型（默认有符号，可空）",
                        "sql_mode": "strict", "inputs": f"{smin} / {smax}"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["min", "max"], [write_ok, read_rows],
                         "边界值写入成功（s02）并按原值回读（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.1.3 Integer Types：各整数类型的有符号取值范围；"
                      "步骤 s03 的行断言直接验证“写入值 == 回读值”。"},
        {"slug": "signed-out-of-range-strict",
         "statement": f"向 {name} 写入越过有符号边界 {smin}..{smax} 的值（{smin - 1}、{smax + 1}），"
                      "在严格模式下被拒绝并报 1264。",
         "conditions": {"type": name, "declaration": "裸类型（默认有符号，可空）",
                        "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                    "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
                        "inputs": f"{smin - 1} / {smax + 1}"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["below-min-strict", "above-max-strict"],
                         [{"step": "s02", "expect_phase": "write",
                           "sql_contains": "INSERT INTO t VALUES", "actual_errno": 1264}],
                         "越界写入在严格模式被拒绝，错误号 1264")],
         "criterion": "MySQL 8.0 手册 13.1.3 Integer Types（取值范围）与 5.1.11 Server SQL Modes："
                      "严格模式下越界值报错 ER_WARN_DATA_OUT_OF_RANGE（1264）；"
                      "步骤 s02 的 error_class=out_of_range 判据要求错误号属于 {1264}。"},
        {"slug": "signed-out-of-range-nonstrict",
         "statement": f"在非严格模式（sql_mode=NO_ENGINE_SUBSTITUTION）下向 {name} 写入越界值 "
                      f"{smin - 1}、{smax + 1}：语句成功并产生 1264 警告，"
                      f"列中实际保存的是边界值 {smin}、{smax}。",
         "conditions": {"type": name, "declaration": "裸类型（默认有符号，可空）",
                        "sql_mode": "NO_ENGINE_SUBSTITUTION",
                        "inputs": f"{smin - 1} / {smax + 1}"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["below-min-loose", "above-max-loose"],
                         [{"step": "s02", "expect_phase": "write",
                           "sql_contains": "INSERT INTO t VALUES",
                           "criterion_keys": ["warning_subset"]}, read_rows],
                         "写入成功并带 1264 警告（s02），回读为边界值（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 5.1.11 Server SQL Modes：非严格模式下越界值被截断到边界并告警；"
                      "s02 的 warning_subset=[1264] 与 s03 的行断言共同验证“截断到边界”。"},
        {"slug": "unsigned-range",
         "statement": f"{name} UNSIGNED 的手册下界 {umin} 与上界 {umax} 均可写入，并原样回读为同样的整数。",
         "conditions": {"type": f"{name} UNSIGNED", "declaration": f"{name} UNSIGNED（可空）",
                        "sql_mode": "strict", "inputs": f"{umin} / {umax}"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary", "factors": {}},
         "evidence": [ev(["unsigned-min", "unsigned-max"], [write_ok, read_rows],
                         "无符号边界值写入成功（s02）并按原值回读（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.1.3 Integer Types：UNSIGNED 使下界为 0、上界为 "
                      f"{umax}；步骤 s03 的行断言直接验证“写入值 == 回读值”。"},
        {"slug": "unsigned-below-min-strict",
         "statement": f"向 {name} UNSIGNED 写入低于下界 {umin} 的值（{umin - 1}），"
                      "在严格模式下被拒绝并报 1264。",
         "conditions": {"type": f"{name} UNSIGNED", "declaration": f"{name} UNSIGNED（可空）",
                        "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                    "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
                        "inputs": f"{umin - 1}"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary", "factors": {}},
         "evidence": [ev(["unsigned-below-min"],
                         [{"step": "s02", "expect_phase": "write",
                           "sql_contains": "INSERT INTO t VALUES", "actual_errno": 1264}],
                         "低于无符号下界的写入在严格模式被拒绝，错误号 1264")],
         "criterion": "MySQL 8.0 手册 13.1.3 Integer Types（UNSIGNED 下界为 0）与 5.1.11 Server SQL Modes："
                      "严格模式下越界值报 1264。"},
        {"slug": "invalid-text",
         "statement": f"向 {name} 写入非数字文本 'abc'，在严格模式下被拒绝并报 1366。",
         "conditions": {"type": name, "declaration": "裸类型（默认有符号，可空）",
                        "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                    "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
                        "input": "'abc'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["text-invalid-strict"],
                         [{"step": "s02", "expect_phase": "write",
                           "sql_contains": "INSERT INTO t VALUES", "actual_errno": 1366}],
                         "非法文本写入在严格模式被拒绝，错误号 1366")],
         "criterion": "MySQL 8.0 手册 5.1.11 Server SQL Modes 与 13.2 Type Conversion："
                      "严格模式下非法整数值报 ER_TRUNCATED_WRONG_VALUE_FOR_FIELD（1366）。"},
        {"slug": "invalid-text-nonstrict",
         "statement": f"在非严格模式（sql_mode=NO_ENGINE_SUBSTITUTION）下向 {name} 写入非数字文本 'abc'："
                      "语句成功并产生 1366 警告，列中实际保存的是 0。",
         "conditions": {"type": name, "declaration": "裸类型（默认有符号，可空）",
                        "sql_mode": "NO_ENGINE_SUBSTITUTION", "input": "'abc'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["text-invalid-loose"],
                         [{"step": "s02", "expect_phase": "write",
                           "sql_contains": "INSERT INTO t VALUES",
                           "criterion_keys": ["warning_subset"]}, read_rows],
                         "写入成功并带 1366 警告（s02），回读为 0（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 5.1.11 Server SQL Modes：非严格模式下非法值被转换为 0 并告警；"
                      "s02 的 warning_subset=[1366] 与 s03 的行断言共同验证。"},
        {"slug": "null-order",
         "statement": f"{name} 升序排序（ORDER BY b, id）时 NULL 排在所有非 NULL 值之前，"
                      f"非 NULL 值按数值升序排列（{smin} < 0 < {smax}）。",
         "conditions": {"type": name, "declaration": f"裸类型 {name}（可空）",
                        "order": "ORDER BY b, id", "inputs": f"NULL / {smin} / 0 / {smax}"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "compare"},
         "evidence": [cmp_ev(["order-with-null"], [cmp_write, order_rows],
                             "四行写入成功（s02）；排序查询 s03 的行断言给出 id 顺序 [1,2,3,4]，"
                             "即 NULL 行（id=1）排在最前，其余按数值升序")],
         "criterion": "MySQL 8.0 手册 9.2.3 Working with NULL Values：ORDER BY ... ASC 时 NULL 排在最前；"
                      "步骤 s03 的行断言直接验证排序结果。"},
        # ---- fix-03 任务 21/22：补挂 unlinked.tsv 中「可独立发布」的声明与取值用例 ----
        # 判据只覆盖被引用步骤真正断言的键：声明类只断言 DATA_TYPE（COLUMN_TYPE 在判据中为 any），
        # 取值类只断言「语句未报错 + 回读行」。实测到的 COLUMN_TYPE、1681 弃用告警与诊断
        # 一律不写入结论表述，只在 notes 里注明未设判据。
        {"slug": "zerofill-declaration",
         "statement": f"{name}({width_default or 11}) ZEROFILL 的建表在 8.0.22 上被接受："
                      f"information_schema.COLUMNS 中 DATA_TYPE 为 {name.lower()}。",
         "conditions": {"type": f"{name}({width_default or 11}) ZEROFILL",
                        "engine": "InnoDB ROW_FORMAT=DYNAMIC", "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [decl_ev(["zerofill"], [define_ok, meta_rows],
                              "ZEROFILL 声明的建表被接受（s01）；元数据查询 s02 的行断言只验证 DATA_TYPE")],
         "criterion": "MySQL 8.0 手册 13.1.1 Numeric Data Type Syntax（显示宽度上限 255、ZEROFILL 自动加 "
                      "UNSIGNED、8.0.17 起 ZEROFILL 与显示宽度弃用）与 13.1.6 Numeric Type Attributes；"
                      "步骤 s02 的行断言直接验证 DATA_TYPE。",
         "notes": ["只断言 DATA_TYPE：s02 判据中 COLUMN_TYPE 为 any、s03（SHOW CREATE TABLE）没有判据，"
                   "s01 的判据为空（只验证语句未报错），因此 COLUMN_TYPE 的归一化形式与 1681 弃用告警"
                   "都不写入结论。",
                   "反例：同一包 declaration.width-too-large（见结论 display-width-too-large）显示"
                   "显示宽度超过 255 时建表被拒绝。"]},
        {"slug": "display-width-too-large",
         "statement": f"{name}(999) 的建表在 8.0.22 上被拒绝：步骤 s01 的独立判据为 "
                      "error_class=display_width（实测错误号 1439）。",
         "conditions": {"type": f"{name}(999)", "engine": "InnoDB ROW_FORMAT=DYNAMIC",
                        "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [decl_ev(["width-too-large"],
                              [{"step": "s01", "expect_phase": "define",
                                "sql_contains": f"CREATE TABLE t (b {name}(999)",
                                "criterion_keys": ["error_class"], "actual_errno": 1439}],
                              f"{name}(999) 的建表被拒绝：判据为 display_width，实测错误号 1439（s01）")],
         "criterion": "MySQL 8.0 手册 13.1.1 Numeric Data Type Syntax：整数显示宽度上限为 255；"
                      "步骤 s01 的 error_class 判据直接验证被拒绝，actual_errno 只用于保证结论写出的"
                      "错误号与实测一致（只收紧、不放宽）。",
         "notes": ["错误号 1439 是实测值，判据只声明 error_class=display_width；步骤选择器用 "
                   "actual_errno=1439 约束，避免结论文字与实测不一致。",
                   "反例：同包 declaration.zerofill / display-width 显示宽度在 255 以内时建表被接受。"]},
        {"slug": "zero-and-negative-zero",
         "statement": f"严格模式下向 {name} 写入 0 与 -0 均成功（语句未报错），回读均为整数 0。",
         "conditions": {"type": name, "declaration": f"裸类型 {name}（可空）",
                        "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                    "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
                        "inputs": "0 / -0"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["zero", "negative-zero"], [write_ok, read_rows],
                         "写入 0 与 -0 成功（s02，判据只验证语句未报错）；回读行断言均为整数 0（s03）")],
         "criterion": "MySQL 8.0 手册 13.1.2 Integer Types：各整数类型的取值范围包含 0，-0 与 0 是同一个整数；"
                      "步骤 s03 的行断言直接验证回读值。",
         "notes": ["s02 的判据为空（只验证语句未报错），因此结论不写「无告警」；"
                   "实测诊断为空只作记录。",
                   "反例：同包 value-boundary 的 above-max-strict / below-min-strict 显示越界写入的实测结果已由该用例另行记录。"]},
        {"slug": "text-numeric-write",
         "statement": f"严格模式下向 {name} 写入数字文本 '12' 成功（语句未报错），回读为整数 12。",
         "conditions": {"type": name, "declaration": f"裸类型 {name}（可空）",
                        "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                    "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
                        "input": "'12'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["text-numeric"], [write_ok, read_rows],
                         "写入 '12' 成功（s02，判据只验证语句未报错）；回读行断言为整数 12（s03）")],
         "criterion": "MySQL 8.0 手册 Type Conversion（字符串按数值前缀转换为数值）：'12' 的数值前缀就是 12；"
                      "步骤 s03 的行断言直接验证回读值。库内已有同源判据的先例："
                      "clm.T-type-tinyint.deep-val-invalid-text-loose（非严格模式 '12abc' 回读 12）。",
         "notes": ["s02 的判据为空（只验证语句未报错），因此结论不写「无告警」。",
                   "反例：同包 value-boundary 的 text-prefix-strict（'12abc'）在严格模式下的实测结果已由该用例另行记录，"
                   "text-prefix-loose 在非严格模式下带告警写入 12；这两条在本库仍是观察，"
                   "不构成本结论的判据来源。",
                   "待核：手册的字符串→数值前缀规则在表达式比较与列赋值中是否完全同一条，"
                   "发布前建议由集成人对照 type-conversion.html 原文确认。"]},
    ]
    return {
        "package": package,
        "type": {
            "name": name,
            "category": "numeric-integer",
            "aliases": aliases,
            "storage_bytes": {"value": storage, "source": "manual"},
            "range": {"signed": [smin, smax], "unsigned": [umin, umax], "source": "manual"},
            "parameters": [{"name": "M", "meaning": "显示宽度（8.0.17 起弃用）",
                            "valid": [0, 255], "default": None}],
            "modifiers": ["UNSIGNED", "ZEROFILL", "NOT NULL", "DEFAULT", "AUTO_INCREMENT"],
            "charset_applicable": False,
            "readback_expr": "b",
            "value_unit": "none",
            "notes": list(extra_notes),
            "sources": MANUAL,
        },
        "declarations": decls,
        "value_samples": values,
        "compare_samples": compare,
        "convert_samples": convert,
        "special": [],
        "claims": claims,
        "notes": f"{name}：存储 {storage} 字节；有符号 {smin}..{smax}，无符号 {umin}..{umax}。",
    }


SPECS = [
    int_spec("TINYINT", "T-type-tinyint", ["TINYINT"], 1, -128, 127, 0, 255, 4),
    int_spec("SMALLINT", "T-type-smallint", ["SMALLINT"], 2, -32768, 32767, 0, 65535, 6),
    int_spec("MEDIUMINT", "T-type-mediumint", ["MEDIUMINT"], 3, -8388608, 8388607, 0, 16777215, 9),
    int_spec("INT", "T-type-int", ["INT", "INTEGER"], 4, -2147483648, 2147483647, 0, 4294967295, 11),
    int_spec("BIGINT", "T-type-bigint", ["BIGINT"], 8, -9223372036854775808, 9223372036854775807,
             0, 18446744073709551615, 20),
]
