"""定点、浮点与位类型：DECIMAL / FLOAT / DOUBLE / BIT。"""

MANUAL_DEC = [{"type": "manual", "url": "https://dev.mysql.com/doc/refman/8.0/en/fixed-point-types.html",
               "note": "M 1..65、D 0..30、D≤M；默认 (10,0)"}]
MANUAL_FLT = [{"type": "manual", "url": "https://dev.mysql.com/doc/refman/8.0/en/floating-point-types.html",
               "note": "FLOAT 4 字节、DOUBLE 8 字节；FLOAT(p) p>24 时为 DOUBLE"}]
MANUAL_BIT = [{"type": "manual", "url": "https://dev.mysql.com/doc/refman/8.0/en/bit-type.html",
               "note": "BIT(M) M 1..64，默认 1"}]


# ---- fix-03 任务 21/22：比较场景与 UNSIGNED / NOT NULL 声明的共用步骤绑定 ----
CMP_WRITE = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES"}
ORDER_ROWS = {"step": "s03", "expect_phase": "read", "sql_contains": "ORDER BY b, id",
              "criterion_keys": ["rows"]}


def cmp_ev(package, levels, steps, note):
    """比较场景的步骤级证据条目：按比较因子选中用例。"""
    return {"select": {"scenario": "compare",
                       "factors_in": {f"fac.{package}.compare":
                                      [f"lvl.{package}.compare.{lv}" for lv in levels]}},
            "steps": steps, "note": note}


def decimal_spec():
    package = "T-type-decimal"
    decls = [
        {"slug": "bare", "sql": "DECIMAL", "outcome": "accept",
         "metadata": {"data_type": "decimal", "column_type": "decimal(10,0)",
                      "numeric_precision": 10, "numeric_scale": 0},
         "basis": "手册：省略 M、D 时为 (10,0)"},
        {"slug": "precision-only", "sql": "DECIMAL(5)", "outcome": "accept",
         "metadata": {"data_type": "decimal", "column_type": "decimal(5,0)",
                      "numeric_precision": 5, "numeric_scale": 0}},
        {"slug": "precision-scale", "sql": "DECIMAL(5,2)", "outcome": "accept",
         "metadata": {"data_type": "decimal", "column_type": "decimal(5,2)",
                      "numeric_precision": 5, "numeric_scale": 2}},
        {"slug": "max", "sql": "DECIMAL(65,30)", "outcome": "accept",
         "metadata": {"data_type": "decimal", "column_type": "decimal(65,30)",
                      "numeric_precision": 65, "numeric_scale": 30},
         "basis": "手册：M 上限 65、D 上限 30"},
        {"slug": "precision-too-large", "sql": "DECIMAL(66,0)", "outcome": "reject", "error_class": "precision_too_big",
         "basis": "M 上限 65"},
        {"slug": "scale-gt-precision", "sql": "DECIMAL(5,6)", "outcome": "reject", "error_class": "m_ge_d",
         "basis": "D 不得大于 M"},
        {"slug": "scale-too-large", "sql": "DECIMAL(40,31)", "outcome": "reject", "error_class": "scale_too_big",
         "basis": "D 上限 30"},
        {"slug": "alias-numeric", "sql": "NUMERIC(5,2)", "outcome": "accept",
         "metadata": {"data_type": "decimal", "column_type": "decimal(5,2)"},
         "basis": "NUMERIC 是 DECIMAL 的同义词"},
        {"slug": "alias-dec", "sql": "DEC(5,2)", "outcome": "accept",
         "metadata": {"data_type": "decimal", "column_type": "decimal(5,2)"}},
        {"slug": "alias-fixed", "sql": "FIXED(5,2)", "outcome": "accept",
         "metadata": {"data_type": "decimal", "column_type": "decimal(5,2)"}},
        {"slug": "unsigned", "sql": "DECIMAL(5,2) UNSIGNED", "outcome": "accept",
         "metadata": {"data_type": "decimal"},
         "basis": "DECIMAL 的 UNSIGNED 已弃用；COLUMN_TYPE 形式按观察记录"},
    ]
    values = [
        {"slug": "max", "literal": "999.99", "mode": "strict", "outcome": "accept",
         "declaration": "DECIMAL(5,2)", "readback": "999.99", "readback_kind": "decimal",
         "boundary": True, "basis": "DECIMAL(5,2) 的上界"},
        {"slug": "min", "literal": "-999.99", "mode": "strict", "outcome": "accept",
         "declaration": "DECIMAL(5,2)", "readback": "-999.99", "readback_kind": "decimal",
         "boundary": True},
        {"slug": "above-max", "literal": "1000.00", "mode": "strict", "outcome": "reject", "error_class": "out_of_range",
         "errno": 1264, "declaration": "DECIMAL(5,2)", "boundary": True,
         "basis": "严格模式越界报 1264"},
        {"slug": "below-min", "literal": "-1000.00", "mode": "strict", "outcome": "reject", "error_class": "out_of_range",
         "errno": 1264, "declaration": "DECIMAL(5,2)", "boundary": True},
        {"slug": "zero", "literal": "0", "mode": "strict", "outcome": "accept",
         "declaration": "DECIMAL(5,2)", "readback": "0.00", "readback_kind": "decimal",
         "basis": "按标度补零"},
        {"slug": "integer-input", "literal": "12", "mode": "strict", "outcome": "accept",
         "declaration": "DECIMAL(5,2)", "readback": "12.00", "readback_kind": "decimal"},
        {"slug": "text-input", "literal": "'12.34'", "mode": "strict", "outcome": "accept",
         "declaration": "DECIMAL(5,2)", "readback": "12.34", "readback_kind": "decimal"},
        {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
         "declaration": "DECIMAL(5,2)", "readback": None, "readback_kind": "null", "boundary": True},
        {"slug": "rounding-half", "literal": "1.005", "mode": "strict", "outcome": "either",
         "declaration": "DECIMAL(5,2)", "basis": "超出标度的小数如何舍入按观察记录"},
        {"slug": "rounding-loose", "literal": "1.23456", "mode": "loose", "outcome": "either",
         "declaration": "DECIMAL(5,2)", "basis": "非严格模式下超出标度的处理按观察记录"},
        {"slug": "invalid-text", "literal": "'abc'", "mode": "strict", "outcome": "reject",
         "error_class": "incorrect_value",
         "declaration": "DECIMAL(5,2)",
         "basis": "手册 §5.1.11 Server SQL Modes：严格模式下无法转换为列类型的值被拒绝；"
                  "错误类别 incorrect_value = 1366（ER_TRUNCATED_WRONG_VALUE_FOR_FIELD，"
                  "服务端错误参考）；已在 8.0.22 隔离实例实测确认"},
        {"slug": "scale-zero-max", "literal": "99999", "mode": "strict", "outcome": "accept",
         "declaration": "DECIMAL(5,0)", "readback": "99999", "readback_kind": "decimal",
         "boundary": True},
    ]
    compare = [{
        "slug": "order-decimal", "declaration": "DECIMAL(5,2)",
        "literals": ["NULL", "999.99", "-999.99", "0"],
        "sql": "SELECT id FROM t ORDER BY b, id",
        "expect_rows": [[1], [3], [4], [2]],
        "basis": "升序：NULL 最前，负数与零按数值序",
    }]
    special = [{
        "slug": "scale-padding",
        "declaration": "DECIMAL(5,2)",
        "note": "标度补零与整数输入的表示",
        "steps": [
            {"sql": "CREATE TABLE t (b DECIMAL(5,2)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             "expected": {}, "phase": "define"},
            {"sql": "INSERT INTO t VALUES (1), (1.5), (-0.5)", "expected": {}, "phase": "write"},
            {"sql": "SELECT b FROM t ORDER BY b",
             "expected": {"rows": [[{"kind": "decimal", "value": "-0.50"}],
                                   [{"kind": "decimal", "value": "1.00"}],
                                   [{"kind": "decimal", "value": "1.50"}]]},
             "phase": "read", "basis": "DECIMAL 按标度补零"},
        ],
    }]
    def dec_ev(levels, steps, note):
        return {"select": {"scenario": "value-boundary",
                           "factors_in": {f"fac.{package}.value":
                                          [f"lvl.{package}.value.{lv}" for lv in levels]}},
                "steps": steps, "note": note}

    dec_write = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES"}
    dec_read = {"step": "s03", "expect_phase": "read", "sql_contains": "FROM t",
                "criterion_keys": ["rows"]}

    # 声明场景的步骤绑定：只引用 define / observe 阶段
    define_ok = {"step": "s01", "expect_phase": "define", "sql_contains": "CREATE TABLE t (b "}
    meta_rows = {"step": "s02", "expect_phase": "observe",
                 "sql_contains": "information_schema.COLUMNS", "criterion_keys": ["rows"]}
    define_reject = {"step": "s01", "expect_phase": "define",
                     "sql_contains": "CREATE TABLE t (b ", "criterion_keys": ["error_class"]}

    def dec_decl_ev(levels, steps, note):
        """声明场景的步骤级证据条目：按声明形式因子选中用例。"""
        return {"select": {"scenario": "declaration",
                           "factors_in": {f"fac.{package}.declaration":
                                          [f"lvl.{package}.declaration.{lv}" for lv in levels]}},
                "steps": steps, "note": note}

    claims = [
        {"slug": "declaration-forms",
         "statement": "DECIMAL 在 8.0.22 上可声明为 DECIMAL、DECIMAL(M)、DECIMAL(M,D)："
                      "DECIMAL、DECIMAL(5)、DECIMAL(5,2)、DECIMAL(65,30) 的建表都被接受，"
                      "information_schema 中 DATA_TYPE 为 decimal，COLUMN_TYPE 分别为 "
                      "decimal(10,0)、decimal(5,0)、decimal(5,2)、decimal(65,30)；"
                      "同义词 NUMERIC(5,2)、DEC(5,2)、FIXED(5,2) 同样被接受，"
                      "DATA_TYPE 归一化为 decimal、COLUMN_TYPE 为 decimal(5,2)；"
                      "DECIMAL(66,0)（M>65）、DECIMAL(5,6)（D>M）、DECIMAL(40,31)（D>30）被拒绝。",
         "conditions": {"type": "DECIMAL", "aliases": "NUMERIC / DEC / FIXED",
                        "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [dec_decl_ev(["bare", "precision-only", "precision-scale", "max",
                                   "alias-numeric", "alias-dec", "alias-fixed"],
                                  [define_ok, meta_rows],
                                  "七种被接受的声明：建表成功（s01）；元数据查询 s02 的行断言验证 "
                                  "DATA_TYPE / COLUMN_TYPE / NUMERIC_PRECISION / NUMERIC_SCALE"),
                      dec_decl_ev(["precision-too-large", "scale-gt-precision", "scale-too-large"],
                                  [define_reject],
                                  "三种越界声明：建表被拒绝（s01 的 error_class 判据）")],
         "criterion": "MySQL 8.0 手册 13.1.3 Fixed-Point Types：M 1..65、D 0..30、D≤M，"
                      "NUMERIC/DEC/FIXED 为同义词；步骤 s02 的行断言直接验证元数据，"
                      "被拒绝的声明由 s01 的 error_class 判据验证。"},
        {"slug": "range-and-scale",
         "statement": "DECIMAL(5,2) 的手册边界值 999.99 与 -999.99 均可写入，并原样回读为同样的十进制数。",
         "conditions": {"type": "DECIMAL(5,2)", "declaration": "DECIMAL(5,2)（可空）",
                        "sql_mode": "strict", "inputs": "999.99 / -999.99"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [dec_ev(["max", "min"], [dec_write, dec_read],
                             "边界值写入成功（s02）并按原值回读（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.1.3 Fixed-Point Types：M=5、D=2 时可表示范围为 "
                      "-999.99..999.99；步骤 s03 的行断言直接验证“写入值 == 回读值”。"},
        {"slug": "out-of-range-strict",
         "statement": "向 DECIMAL(5,2) 写入越界值 1000.00 与 -1000.00，在严格模式下被拒绝并报 1264。",
         "conditions": {"type": "DECIMAL(5,2)", "declaration": "DECIMAL(5,2)（可空）",
                        "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                    "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
                        "inputs": "1000.00 / -1000.00"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [dec_ev(["above-max", "below-min"],
                             [{"step": "s02", "expect_phase": "write",
                               "sql_contains": "INSERT INTO t VALUES", "actual_errno": 1264}],
                             "越界写入在严格模式被拒绝，错误号 1264")],
         "criterion": "MySQL 8.0 手册 13.1.3 Fixed-Point Types（取值范围）与 5.1.11 Server SQL Modes："
                      "严格模式下越界值报 1264。"},
        {"slug": "scale-padding",
         "statement": "DECIMAL(5,2) 按标度补零：写入 0 回读为 0.00，写入整数 12 回读为 12.00。",
         "conditions": {"type": "DECIMAL(5,2)", "declaration": "DECIMAL(5,2)（可空）",
                        "sql_mode": "strict", "inputs": "0 / 12"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [dec_ev(["zero", "integer-input"], [dec_write, dec_read],
                             "写入成功（s02），回读按标度补零（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.1.3 Fixed-Point Types：D 决定小数位数，"
                      "存储值按标度补零；步骤 s03 的行断言直接验证回读形式。"},
        {"slug": "rounding-observed",
         "statement": "向 DECIMAL(5,2) 写入超出标度的小数（1.005、1.23456）时的舍入与告警行为已实测记录，"
                      "本库未给出独立判据。",
         "conditions": {"type": "DECIMAL(5,2)", "inputs": "1.005 / 1.23456"},
         "status": "observed", "independent_criterion": False,
         "select": {"scenario": "value-boundary"},
         "criterion": "舍入方向与告警组合没有独立依据，按观察记录。"},
        # ---- fix-03 任务 21/22：补挂 unlinked.tsv 的 UNSIGNED 声明、排序与标度补零用例 ----
        {"slug": "unsigned-declaration",
         "statement": "DECIMAL(5,2) UNSIGNED 的声明在 8.0.22 上被接受："
                      "information_schema.COLUMNS 中 DATA_TYPE 为 decimal。",
         "conditions": {"type": "DECIMAL(5,2) UNSIGNED", "engine": "InnoDB ROW_FORMAT=DYNAMIC",
                        "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [dec_decl_ev(["unsigned"], [define_ok, meta_rows],
                                  "UNSIGNED 声明的建表被接受（s01）；元数据查询 s02 的行断言只验证 DATA_TYPE")],
         "criterion": "MySQL 8.0 手册 13.1.6 Numeric Type Attributes（UNSIGNED 属性；8.0.17 起对 "
                      "FLOAT/DOUBLE/DECIMAL 弃用）与 13.1.3 Fixed-Point Types；"
                      "步骤 s02 的行断言直接验证 DATA_TYPE。",
         "notes": ["只断言 DATA_TYPE：s02 判据中 COLUMN_TYPE 为 any、s03（SHOW CREATE TABLE）没有判据，"
                   "s01 的判据为空（只验证语句未报错），因此 COLUMN_TYPE 的形式与 1681 弃用告警都不写入结论。",
                   "反例：同包 declaration 的 precision-too-large / scale-gt-precision / scale-too-large "
                   "显示越界的 M、D 声明被拒绝。"]},
        {"slug": "null-order",
         "statement": "DECIMAL(5,2) 列升序排序（ORDER BY b, id）时 NULL 排在最前，"
                      "其余按数值升序排列（-999.99 < 0 < 999.99），返回 id 1、3、4、2。",
         "conditions": {"type": "DECIMAL(5,2)", "declaration": "DECIMAL(5,2)（可空）",
                        "order": "ORDER BY b, id", "sql_mode": "instance-default",
                        "inputs": "NULL / 999.99 / -999.99 / 0"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "compare"},
         "evidence": [cmp_ev(package, ["order-decimal"], [CMP_WRITE, ORDER_ROWS],
                             "四行写入成功（s02）；排序查询 s03 的行断言给出 id 顺序 [1,3,4,2]")],
         "criterion": "MySQL 8.0 手册 Working with NULL Values（ORDER BY ... ASC 时 NULL 排在最前）"
                      "与 13.1.3 Fixed-Point Types（DECIMAL 按数值比较）；步骤 s03 的行断言直接验证排序结果。",
         "notes": ["只覆盖升序与这四个输入；未测 DESC，也未测相同值的多行次序。",
                   "反例：同包 out-of-range-strict 显示 1000.00 与 -1000.00 在严格模式的实测结果已由该用例另行记录。"]},
        {"slug": "scale-padding-and-order",
         "statement": "DECIMAL(5,2) 对整数与小数输入按标度补零：写入 1、1.5、-0.5 后 "
                      "ORDER BY b 回读依次为 -0.50、1.00、1.50（按数值升序）。",
         "conditions": {"type": "DECIMAL(5,2)", "declaration": "DECIMAL(5,2)（可空）",
                        "sql_mode": "instance-default", "inputs": "1 / 1.5 / -0.5",
                        "order": "ORDER BY b"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "special-scale-padding"},
         "evidence": [{"select": {"scenario": "special-scale-padding",
                                  "factors": {f"fac.{package}.special":
                                              f"lvl.{package}.special.scale-padding"}},
                       "steps": [{"step": "s02", "expect_phase": "write",
                                  "sql_contains": "INSERT INTO t VALUES"},
                                 {"step": "s03", "expect_phase": "read",
                                  "sql_contains": "SELECT b FROM t ORDER BY b",
                                  "criterion_keys": ["rows"]}],
                       "note": "三行写入成功（s02，判据只验证语句未报错）；"
                               "ORDER BY b 的行断言为 -0.50、1.00、1.50（s03）"}],
         "criterion": "MySQL 8.0 手册 13.1.3 Fixed-Point Types：D 决定小数位数，存储值按标度补零，"
                      "ORDER BY 按数值比较；步骤 s03 的行断言直接验证回读形式与顺序。",
         "notes": ["与同包 scale-padding 结论（写入 0 与 12 回读为 0.00 与 12.00）部分重叠："
                   "本结论覆盖另一组输入并额外断言 ORDER BY b 的数值升序，不是重复命题。",
                   "反例：同包 rounding-observed 记录了超出标度的小数（1.005、1.23456）行为，"
                   "本库仍按观察处理，不并入本结论。"]},
    ]
    return {
        "package": package,
        "type": {
            "name": "DECIMAL", "category": "numeric-fixed",
            "default_declaration": "DECIMAL(5,2)", "context_value": "1.5",
            "aliases": ["DECIMAL", "NUMERIC", "DEC", "FIXED"],
            "storage_bytes": {"value": "随精度变化（每 9 位十进制 4 字节，余数另计）", "source": "manual"},
            "range": {"rule": "±(10^(M-D) - 10^-D)", "source": "manual"},
            "parameters": [{"name": "M", "meaning": "精度（十进制位数）", "valid": [1, 65], "default": 10},
                           {"name": "D", "meaning": "标度（小数位数）", "valid": [0, 30], "default": 0}],
            "modifiers": ["UNSIGNED（弃用）", "ZEROFILL", "NOT NULL", "DEFAULT"],
            "charset_applicable": False,
            "readback_expr": "b", "value_unit": "none",
            "notes": ["D 不得大于 M", "UNSIGNED 对 DECIMAL 无实际意义且已弃用"],
            "sources": MANUAL_DEC,
        },
        "declarations": decls, "value_samples": values, "compare_samples": compare,
        "convert_samples": [], "special": special, "claims": claims,
        "notes": "DECIMAL：定点数，M 1..65、D 0..30。",
    }


def float_spec(name, package, aliases, storage, max_value, extra_decls=(), notes=()):
    precision_form = ({"slug": "precision", "sql": f"{name}(24)", "outcome": "accept",
                       "metadata": {"data_type": name.lower()},
                       "basis": "FLOAT(p) 形式；p>24 时按 DOUBLE 处理"}
                      if name == "FLOAT" else
                      {"slug": "precision-not-allowed", "sql": f"{name}(24)", "outcome": "reject", "error_class": "syntax",
                       "basis": "手册：DOUBLE 只接受 (M,D)，不接受 (p)"})
    decls = [
        {"slug": "bare", "sql": name, "outcome": "accept",
         "metadata": {"data_type": name.lower()}, "basis": "手册：默认声明"},
        precision_form,
        {"slug": "m-d", "sql": f"{name}(10,2)", "outcome": "accept",
         "metadata": {"data_type": name.lower()},
         "basis": "M,D 形式已弃用但仍接受"},
        {"slug": "not-null", "sql": f"{name} NOT NULL", "outcome": "accept",
         "metadata": {"data_type": name.lower(), "is_nullable": "NO"}},
        {"slug": "unsigned", "sql": f"{name} UNSIGNED", "outcome": "accept",
         "metadata": {"data_type": name.lower()},
         "basis": "浮点 UNSIGNED 已弃用"},
    ] + list(extra_decls)
    values = [
        {"slug": "zero", "literal": "0", "mode": "strict", "outcome": "accept",
         "readback": 0.0, "readback_kind": "float"},
        {"slug": "one-half", "literal": "1.5", "mode": "strict", "outcome": "accept",
         "readback": 1.5, "readback_kind": "float"},
        {"slug": "negative", "literal": "-1.5", "mode": "strict", "outcome": "accept",
         "readback": -1.5, "readback_kind": "float"},
        {"slug": "text", "literal": "'1.5'", "mode": "strict", "outcome": "accept",
         "readback": 1.5, "readback_kind": "float"},
        {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
         "readback": None, "readback_kind": "null", "boundary": True},
        {"slug": "max", "literal": max_value, "mode": "strict", "outcome": "either",
         "boundary": True, "basis": "上界值能否写入与回读形式按观察记录"},
        {"slug": "above-max", "literal": "1e400", "mode": "strict", "outcome": "reject",
         "errno": 1367, "boundary": True,
         "basis": "数学推导：1e400 超出 DOUBLE 可表示范围（DBL_MAX ≈ 1.7976931348623157e308），"
                  "字面量在解析期即被拒绝，与列类型和 sql_mode 无关；错误号 1367 "
                  "（ER_ILLEGAL_VALUE_FOR_TYPE，服务端错误参考）；已在 8.0.22 隔离实例实测确认"
                  "（严格与非严格模式同为 1367）"},
        {"slug": "precision-loss", "literal": "0.1", "mode": "strict", "outcome": "either",
         "basis": "二进制浮点无法精确表示 0.1，回读形式按观察记录"},
    ]
    compare = [{
        "slug": "order-float", "declaration": name,
        "literals": ["NULL", "1.5", "-1.5", "0"],
        "sql": "SELECT id FROM t ORDER BY b, id",
        "expect_rows": [[1], [3], [4], [2]],
        "basis": "升序：NULL 最前，其余按数值序",
    }]
    def flt_ev(levels, steps, note):
        return {"select": {"scenario": "value-boundary",
                           "factors_in": {f"fac.{package}.value":
                                          [f"lvl.{package}.value.{lv}" for lv in levels]}},
                "steps": steps, "note": note}

    flt_write = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES"}
    flt_read = {"step": "s03", "expect_phase": "read", "sql_contains": "FROM t",
                "criterion_keys": ["rows"]}

    # 声明场景的步骤绑定：只引用 define / observe 阶段
    define_ok = {"step": "s01", "expect_phase": "define", "sql_contains": "CREATE TABLE t (b "}
    meta_rows = {"step": "s02", "expect_phase": "observe",
                 "sql_contains": "information_schema.COLUMNS", "criterion_keys": ["rows"]}
    define_reject = {"step": "s01", "expect_phase": "define",
                     "sql_contains": "CREATE TABLE t (b ", "criterion_keys": ["error_class"]}

    def flt_decl_ev(levels, steps, note):
        """声明场景的步骤级证据条目：按声明形式因子选中用例。"""
        return {"select": {"scenario": "declaration",
                           "factors_in": {f"fac.{package}.declaration":
                                          [f"lvl.{package}.declaration.{lv}" for lv in levels]}},
                "steps": steps, "note": note}

    # (p) 形式只对 FLOAT 成立；DOUBLE 只接受 (M,D)，DOUBLE(24) 被拒绝（见 precision_form）
    if name == "FLOAT":
        decl_statement = (f"{name} 在 8.0.22 上可声明为裸类型、{name}(24)、{name}(10,2) 与 "
                          f"{name} NOT NULL：四种声明的建表都被接受，information_schema 中 "
                          f"DATA_TYPE 均为 {name.lower()}（{name} NOT NULL 的 IS_NULLABLE 为 NO）。")
        decl_evidence = [flt_decl_ev(["bare", "precision", "m-d", "not-null"],
                                     [define_ok, meta_rows],
                                     "四种声明的建表被接受（s01）；元数据查询 s02 的行断言验证 "
                                     "DATA_TYPE / IS_NULLABLE")]
        decl_criterion = ("MySQL 8.0 手册 13.1.4 Floating-Point Types：FLOAT(p) 与 FLOAT(M,D) "
                          "的声明形式；步骤 s02 的行断言直接验证 DATA_TYPE 与 IS_NULLABLE。")
    else:
        decl_statement = (f"{name} 在 8.0.22 上可声明为裸类型、{name}(10,2) 与 {name} NOT NULL："
                          f"三种声明的建表都被接受，information_schema 中 DATA_TYPE 均为 "
                          f"{name.lower()}（{name} NOT NULL 的 IS_NULLABLE 为 NO）；"
                          f"{name}(24)（(p) 形式）被拒绝。")
        decl_evidence = [flt_decl_ev(["bare", "m-d", "not-null"], [define_ok, meta_rows],
                                     "三种声明的建表被接受（s01）；元数据查询 s02 的行断言验证 "
                                     "DATA_TYPE / IS_NULLABLE"),
                         flt_decl_ev(["precision-not-allowed"], [define_reject],
                                     f"{name}(24) 的建表被拒绝（s01 的 error_class 判据）")]
        decl_criterion = (f"MySQL 8.0 手册 13.1.4 Floating-Point Types：{name} 只接受 (M,D) 形式，"
                          f"不接受 (p)；步骤 s02 的行断言直接验证 DATA_TYPE 与 IS_NULLABLE，"
                          f"被拒绝的声明由 s01 的 error_class 判据验证。")

    claims = [
        {"slug": "declaration-forms",
         "statement": decl_statement,
         "conditions": {"type": name, "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": decl_evidence,
         "criterion": decl_criterion},
        {"slug": "basic-values",
         "statement": f"{name} 可写入 0、1.5、-1.5 与文本 '1.5'，并按浮点回读为同样的数值。",
         "conditions": {"type": name, "declaration": f"裸类型 {name}（可空）", "sql_mode": "strict",
                        "inputs": "0 / 1.5 / -1.5 / '1.5'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [flt_ev(["zero", "one-half", "negative", "text"], [flt_write, flt_read],
                             "四个取值写入成功（s02）并按原值回读（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.1.4 Floating-Point Types：FLOAT/DOUBLE 存储近似数值；"
                      "本结论只覆盖这四个可精确表示的取值，步骤 s03 的行断言直接验证"
                      "“写入值 == 回读值”。"},
        {"slug": "null-write-observed",
         "statement": f"向 {name} 写入 NULL 时语句成功且不报错；回读为 NULL 的步骤没有独立判据，"
                      "按观察记录，不作为已验证结论。",
         "conditions": {"type": name, "declaration": f"裸类型 {name}（可空）", "sql_mode": "strict",
                        "input": "NULL"},
         "status": "observed", "independent_criterion": False,
         "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [flt_ev(["null"], [flt_write, flt_read],
                             "s02 写入成功；s03 回读步骤没有独立判据，只记录观察")],
         "criterion": "回读步骤 s03 的 expected 为 null，没有可独立推出的判据。"},
        {"slug": "range-observed",
         "statement": f"{name} 的上界与 0.1 的精度损失（{max_value}、0.1）仍按观察记录；"
                      f"越界字面量 1e400 已在 fix-03 任务 23 中补上独立判据"
                      f"（超出 DOUBLE 可表示范围，解析期被拒，errno=1367）。",
         "conditions": {"type": name},
         "status": "observed", "independent_criterion": False,
         "select": {"scenario": "value-boundary"},
         "criterion": "上界值的回读形式取决于文本协议的浮点格式化位数，0.1 的回读同理，"
                      "本库不写死；越界字面量的判据见 value_samples 中 above-max 的 basis。",
         "notes": ["本轮未运行 tools.type_author、tools.claim_publish.publish 与 lab.mysql8022.run，"
                   "catalog 与 claims/definitions 尚未更新，状态须由集成人重判。"]},
        # ---- fix-03 任务 21/22：补挂 unlinked.tsv 的 UNSIGNED 声明与排序用例 ----
        {"slug": "unsigned-declaration",
         "statement": f"{name} UNSIGNED 的声明在 8.0.22 上被接受："
                      f"information_schema.COLUMNS 中 DATA_TYPE 为 {name.lower()}。",
         "conditions": {"type": f"{name} UNSIGNED", "engine": "InnoDB ROW_FORMAT=DYNAMIC",
                        "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [flt_decl_ev(["unsigned"], [define_ok, meta_rows],
                                  "UNSIGNED 声明的建表被接受（s01）；元数据查询 s02 的行断言只验证 DATA_TYPE")],
         "criterion": "MySQL 8.0 手册 13.1.6 Numeric Type Attributes（UNSIGNED 属性；8.0.17 起对 "
                      "FLOAT/DOUBLE/DECIMAL 弃用）与 13.1.4 Floating-Point Types；"
                      "步骤 s02 的行断言直接验证 DATA_TYPE。",
         "notes": ["只断言 DATA_TYPE：s02 判据中 COLUMN_TYPE 为 any、s03（SHOW CREATE TABLE）没有判据，"
                   "s01 的判据为空（只验证语句未报错），因此 COLUMN_TYPE 的形式与 1681 弃用告警都不写入结论。",
                   "反例：同包 declaration-forms 记录了的实测结果已由该用例另行记录的声明形式"
                   "（DOUBLE 为 (p) 形式；FLOAT 见 declaration-forms）。"]},
        {"slug": "null-order",
         "statement": f"{name} 列升序排序（ORDER BY b, id）时 NULL 排在最前，"
                      "其余按数值升序排列（-1.5 < 0 < 1.5），返回 id 1、3、4、2。",
         "conditions": {"type": name, "declaration": f"裸类型 {name}（可空）",
                        "order": "ORDER BY b, id", "sql_mode": "instance-default",
                        "inputs": "NULL / 1.5 / -1.5 / 0"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "compare"},
         "evidence": [cmp_ev(package, ["order-float"], [CMP_WRITE, ORDER_ROWS],
                             "四行写入成功（s02）；排序查询 s03 的行断言给出 id 顺序 [1,3,4,2]")],
         "criterion": "MySQL 8.0 手册 Working with NULL Values（ORDER BY ... ASC 时 NULL 排在最前）"
                      "与 13.1.4 Floating-Point Types（按数值比较）；步骤 s03 的行断言直接验证排序结果。",
         "notes": ["只覆盖升序与这四个可精确表示的输入；未测 DESC、NaN 或相同值的多行次序。",
                   "反例：同包 range-observed 记录了上界与 0.1 精度损失，本库仍按观察处理。"]},
    ]
    return {
        "package": package,
        "type": {
            "name": name, "category": "numeric-floating", "aliases": aliases,
            "storage_bytes": {"value": storage, "source": "manual"},
            "range": {"note": "近似范围，见手册", "source": "manual"},
            "parameters": [{"name": "p", "meaning": "精度位数（0..53）", "valid": [0, 53], "default": None},
                           {"name": "M,D", "meaning": "已弃用的显示宽度与标度", "valid": None,
                            "default": None}],
            "modifiers": ["UNSIGNED（弃用）", "ZEROFILL", "NOT NULL", "DEFAULT"],
            "charset_applicable": False,
            "readback_expr": "b", "value_unit": "none",
            "notes": list(notes), "sources": MANUAL_FLT,
        },
        "declarations": decls, "value_samples": values, "compare_samples": compare,
        "convert_samples": [], "special": [], "claims": claims,
        "notes": f"{name}：{storage} 字节二进制浮点。",
    }


def bit_spec():
    package = "T-type-bit"
    decls = [
        {"slug": "bare", "sql": "BIT", "outcome": "accept",
         "metadata": {"data_type": "bit", "column_type": "bit(1)", "numeric_precision": 1},
         "basis": "手册：默认 M=1"},
        {"slug": "m8", "sql": "BIT(8)", "outcome": "accept",
         "metadata": {"data_type": "bit", "column_type": "bit(8)", "numeric_precision": 8}},
        {"slug": "m64", "sql": "BIT(64)", "outcome": "accept",
         "metadata": {"data_type": "bit", "column_type": "bit(64)", "numeric_precision": 64},
         "basis": "M 上限 64"},
        {"slug": "m65", "sql": "BIT(65)", "outcome": "reject", "error_class": "display_width", "basis": "M 上限 64"},
        {"slug": "m0", "sql": "BIT(0)", "outcome": "reject", "error_class": "invalid_size", "basis": "M 下限 1"},
        {"slug": "not-null", "sql": "BIT(8) NOT NULL", "outcome": "accept",
         "metadata": {"data_type": "bit", "is_nullable": "NO"}},
    ]
    values = [
        {"slug": "binary-literal", "literal": "b'10101010'", "mode": "strict", "outcome": "accept",
         "declaration": "BIT(8)", "readback": "AA", "readback_kind": "str", "readback_expr": "HEX(b)",
         "basis": "位串按二进制写入，HEX 回读"},
        {"slug": "zero", "literal": "b'0'", "mode": "strict", "outcome": "accept",
         "declaration": "BIT(8)", "readback": "00", "readback_kind": "str",
         "basis": "手册：HEX 对字符串参数每字节返回两位十六进制；实测结果见分歧结论"},
        {"slug": "max-byte", "literal": "b'11111111'", "mode": "strict", "outcome": "accept",
         "declaration": "BIT(8)", "readback": "FF", "readback_kind": "str", "boundary": True},
        {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
         "declaration": "BIT(8)", "readback": None, "readback_kind": "null", "boundary": True},
        {"slug": "integer-input", "literal": "5", "mode": "strict", "outcome": "accept",
         "declaration": "BIT(8)", "readback": "5", "readback_kind": "str",
         "basis": "手册 §11.1.5：写入 BIT(M) 的值不足 M 位时左补零（5 → 00000101）；"
                  "回读 HEX(b) 走数值分支（8.0.22 源码 sql/item_strfunc.cc:3303-3317 + "
                  "sql/field.h:4518，源码级候选判据），等价 CONV(5,10,16)='5'；"
                  "已在 8.0.22 隔离实例实测确认"},
        {"slug": "too-wide", "literal": "b'100000000'", "mode": "strict", "outcome": "reject",
         "error_class": "data_too_long",
         "declaration": "BIT(8)", "boundary": True,
         "basis": "8.0.22 源码 sql/field.cc:8616-8637（Field_bit::store：值超过 M 位时 "
                  "set_warning(ER_DATA_TOO_LONG) 并返回 TYPE_WARN_OUT_OF_RANGE）+ 手册 §5.1.11 "
                  "（严格模式下该告警升级为错误）；错误类别 data_too_long = 1406；"
                  "源码为候选判据，已在 8.0.22 隔离实例实测确认"},
        {"slug": "m64-max", "literal": "b'1111111111111111111111111111111111111111111111111111111111111111'",
         "mode": "strict", "outcome": "accept", "declaration": "BIT(64)",
         "readback": "FFFFFFFFFFFFFFFF", "readback_kind": "str", "boundary": True},
    ]
    compare = [{
        "slug": "order-bit", "declaration": "BIT(8)",
        "literals": ["NULL", "b'11111111'", "b'0'", "b'10101010'"],
        "sql": "SELECT id FROM t ORDER BY b, id",
        "expect_rows": [[1], [3], [4], [2]],
        "basis": "BIT 按无符号二进制数值比较，NULL 最前",
    }]
    special = [{
        "slug": "hex-vs-octet-length",
        "declaration": "BIT(8)",
        "note": "BIT 列的 HEX、字节长度与数值",
        "steps": [
            {"sql": "CREATE TABLE t (b BIT(8)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             "expected": {}, "phase": "define"},
            {"sql": "INSERT INTO t VALUES (b'0'), (b'10101010'), (b'11111111')",
             "expected": {}, "phase": "write"},
            {"sql": "SELECT OCTET_LENGTH(b), b + 0, HEX(b) FROM t ORDER BY b + 0",
             "expected": {"rows": [[{"kind": "int", "value": 1}, {"kind": "int", "value": 0},
                                    {"kind": "any", "value": None}],
                                   [{"kind": "int", "value": 1}, {"kind": "int", "value": 170},
                                    {"kind": "any", "value": None}],
                                   [{"kind": "int", "value": 1}, {"kind": "int", "value": 255},
                                    {"kind": "any", "value": None}]]},
             "phase": "read",
             "basis": "OCTET_LENGTH=(M+7)/8=1；b+0 为位串的数值；HEX 的输出形式无独立判据"},
        ],
    }]
    def bit_ev(levels, steps, note):
        return {"select": {"scenario": "value-boundary",
                           "factors_in": {f"fac.{package}.value":
                                          [f"lvl.{package}.value.{lv}" for lv in levels]}},
                "steps": steps, "note": note}

    bit_write = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES"}
    bit_read = {"step": "s03", "expect_phase": "read", "sql_contains": "HEX(b)",
                "criterion_keys": ["rows"]}

    # 声明场景的步骤绑定：只引用 define / observe 阶段
    define_ok = {"step": "s01", "expect_phase": "define", "sql_contains": "CREATE TABLE t (b "}
    meta_rows = {"step": "s02", "expect_phase": "observe",
                 "sql_contains": "information_schema.COLUMNS", "criterion_keys": ["rows"]}
    define_reject = {"step": "s01", "expect_phase": "define",
                     "sql_contains": "CREATE TABLE t (b ", "criterion_keys": ["error_class"]}
    octet_read = {"step": "s03", "expect_phase": "read", "sql_contains": "OCTET_LENGTH(b)",
                  "criterion_keys": ["rows"]}

    def bit_decl_ev(levels, steps, note):
        """声明场景的步骤级证据条目：按声明形式因子选中用例。"""
        return {"select": {"scenario": "declaration",
                           "factors_in": {f"fac.{package}.declaration":
                                          [f"lvl.{package}.declaration.{lv}" for lv in levels]}},
                "steps": steps, "note": note}

    def bit_special_ev(slug, steps, note):
        """special-<slug> 场景的步骤级证据条目。"""
        return {"select": {"scenario": f"special-{slug}",
                           "factors": {f"fac.{package}.special":
                                       f"lvl.{package}.special.{slug}"}},
                "steps": steps, "note": note}

    claims = [
        {"slug": "hex-leading-zeros",
         "statement": "HEX(BIT 列) 在 8.0.22 上返回不带前导零的十六进制：BIT(8) 写入 b'0' 后 "
                      "HEX(b) 回读为 '0'，与按“字符串参数每字节两位十六进制”推出的 '00' 不一致"
                      "（分歧）；字节长度改由 OCTET_LENGTH(b) 给出"
                      "（见结论 octet-length-and-numeric-value）。",
         "conditions": {"type": "BIT(8)", "declaration": "BIT(8)（可空）", "sql_mode": "strict",
                        "input": "b'0'", "readback": "HEX(b)"},
         "status": "conflict", "independent_criterion": False,
         "conflict_basis": "手册 HEX() 对字符串参数按字节输出两位十六进制；实测 BIT 列按数值输出且无前导零。",
         "select": {"scenario": "value-boundary"},
         "evidence": [bit_ev(["zero"],
                             [{"step": "s03", "expect_phase": "read", "sql_contains": "HEX(b)",
                               "criterion_keys": ["rows"]}],
                             "s03 的独立判据按手册推出 HEX(b'0')='00'，实测回读为 '0'："
                             "该步骤的 mismatch 就是本分歧结论的步骤级证据")],
         "criterion": "",
         "notes": ["本结论的证据是“判据与实测不一致”的步骤（s03 verdict=mismatch），"
                   "发布器会把它记录在 contrary_evidence 中；声明状态保持 conflict。",
                   "原表述中“字节长度应使用 OCTET_LENGTH(b)”已拆出为新结论 "
                   "octet-length-and-numeric-value，并由 special-hex-vs-octet-length 的 s03 验证。"]},
        {"slug": "declaration-forms",
         "statement": "BIT 在 8.0.22 上可声明为 BIT、BIT(8) 与 BIT(64)：建表都被接受，"
                      "information_schema 中 DATA_TYPE 为 bit，COLUMN_TYPE 分别为 "
                      "bit(1)、bit(8)、bit(64)；BIT(0) 与 BIT(65) 被拒绝。",
         "conditions": {"type": "BIT", "declarations": "BIT / BIT(8) / BIT(64) / BIT(0) / BIT(65)",
                        "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [bit_decl_ev(["bare", "m8", "m64"], [define_ok, meta_rows],
                                  "三种被接受的声明：建表成功（s01）；元数据查询 s02 的行断言验证 "
                                  "DATA_TYPE / COLUMN_TYPE / NUMERIC_PRECISION"),
                      bit_decl_ev(["m65", "m0"], [define_reject],
                                  "BIT(65) 与 BIT(0) 的建表被拒绝（s01 的 error_class 判据）")],
         "criterion": "MySQL 8.0 手册 13.1.5 Bit-Value Type：BIT(M) 的 M 范围为 1..64，默认 1；"
                      "步骤 s02 的行断言直接验证元数据，被拒绝的声明由 s01 的 error_class 判据验证。"},
        {"slug": "bit-values",
         "statement": "BIT(8) 可写入位串并按 HEX 回读：b'10101010' 回读为 AA，b'11111111' 回读为 FF。",
         "conditions": {"type": "BIT(8)", "declaration": "BIT(8)（可空）", "sql_mode": "strict",
                        "inputs": "b'10101010' / b'11111111'", "readback": "HEX(b)"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary",
                    "factors_not": {"fac.T-type-bit.value": "lvl.T-type-bit.value.zero"}},
         "evidence": [bit_ev(["binary-literal", "max-byte"], [bit_write, bit_read],
                             "位串写入成功（s02），HEX(b) 回读为 AA / FF（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.1.5 Bit-Value Type：BIT(M) 按二进制位串存储，"
                      "位串到数值的映射可独立推出；步骤 s03 的行断言直接验证 HEX 回读值。"
                      "零值的前导零问题见分歧结论 hex-leading-zeros。"},
        {"slug": "bit-values-m64",
         "statement": "BIT(64) 可写入 64 位全 1 的位串，并按 HEX 回读为 FFFFFFFFFFFFFFFF。",
         "conditions": {"type": "BIT(64)", "declaration": "BIT(64)（可空）", "sql_mode": "strict",
                        "input": "b'1111…1'（64 位全 1）", "readback": "HEX(b)"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [bit_ev(["m64-max"], [bit_write, bit_read],
                             "64 位全 1 写入成功（s02），HEX(b) 回读为 16 个 F（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.1.5 Bit-Value Type：M 上限 64，64 位全 1 的数值为 "
                      "2^64-1，HEX 回读为 16 位十六进制；步骤 s03 的行断言直接验证。"},
        {"slug": "octet-length-and-numeric-value",
         "statement": "BIT(8) 列的字节长度为 1：OCTET_LENGTH(b) 对 b'0'、b'10101010'、b'11111111' "
                      "均返回 1；b + 0 返回位串对应的数值 0、170、255。",
         "conditions": {"type": "BIT(8)", "declaration": "BIT(8)（可空）",
                        "inputs": "b'0' / b'10101010' / b'11111111'",
                        "sql": "SELECT OCTET_LENGTH(b), b + 0, HEX(b) FROM t ORDER BY b + 0"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "special-hex-vs-octet-length"},
         "evidence": [bit_special_ev("hex-vs-octet-length", [bit_write, octet_read],
                                     "三行写入成功（s02）；s03 的行断言验证 OCTET_LENGTH(b)=1 "
                                     "与 b+0 的数值（同一查询中的 HEX(b) 列在判据里为 any，不构成断言）")],
         "criterion": "MySQL 8.0 手册 13.1.5 Bit-Value Type：BIT(M) 占用 (M+7)/8 字节，BIT(8) 为 1 字节；"
                      "位串到数值的映射可独立推出；步骤 s03 的行断言直接验证。"},
        {"slug": "integer-and-overflow-observed",
         "statement": "整数写入 BIT 与超出 M 位的位串行为：fix-03 任务 23 已在 spec 中为 "
                      "lvl.T-type-bit.value.integer-input 与 lvl.T-type-bit.value.too-wide "
                      "补上独立判据（HEX 数值分支回读 '5'；严格模式拒绝并报 data_too_long=1406）。"
                      "本结论仍按 observed 登记，状态须由集成人重新生成 catalog/claims 并复跑后重判。",
         "conditions": {"type": "BIT(8)"},
         "status": "observed", "independent_criterion": False,
         "select": {"scenario": "value-boundary"},
         "criterion": "原判据「转换与截断规则没有可独立推出的判据」已被 fix-03 任务 23 取代；"
                      "新判据见 value_samples 中 integer-input / too-wide 的 basis。",
         "notes": ["本轮未运行 tools.type_author、tools.claim_publish.publish 与 lab.mysql8022.run，"
                   "catalog/8022/T-type-bit.json 与 claims/definitions/T-type-bit.json 尚未更新。"]},
        # ---- fix-03 任务 21/22：补挂 unlinked.tsv 的 NOT NULL 声明与排序用例 ----
        {"slug": "not-null-declaration",
         "statement": "BIT(8) NOT NULL 的声明在 8.0.22 上被接受："
                      "information_schema.COLUMNS 中 DATA_TYPE 为 bit、IS_NULLABLE 为 NO。",
         "conditions": {"type": "BIT(8) NOT NULL", "engine": "InnoDB ROW_FORMAT=DYNAMIC",
                        "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [bit_decl_ev(["not-null"], [define_ok, meta_rows],
                                  "NOT NULL 声明的建表被接受（s01）；元数据查询 s02 的行断言验证 "
                                  "DATA_TYPE 与 IS_NULLABLE")],
         "criterion": "MySQL 8.0 手册 13.1.5 Bit-Value Type 与 15.1.20 CREATE TABLE"
                      "（NOT NULL 列的 IS_NULLABLE 为 NO）；步骤 s02 的行断言直接验证元数据。",
         "notes": ["只断言 DATA_TYPE 与 IS_NULLABLE：s02 判据中 COLUMN_TYPE 为 any、"
                   "s03（SHOW CREATE TABLE）没有判据，因此不写 COLUMN_TYPE 的具体形式。",
                   "反例：同包 declaration-forms 显示 BIT(0) 与 BIT(65) 的实测结果已由该用例另行记录。"]},
        {"slug": "null-order",
         "statement": "BIT(8) 列升序排序（ORDER BY b, id）时 NULL 排在最前，"
                      "其余三行按位串值升序排列（b'0' < b'10101010' < b'11111111'），返回 id 1、3、4、2。",
         "conditions": {"type": "BIT(8)", "declaration": "BIT(8)（可空）", "order": "ORDER BY b, id",
                        "sql_mode": "instance-default",
                        "inputs": "NULL / b'11111111' / b'0' / b'10101010'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "compare"},
         "evidence": [cmp_ev(package, ["order-bit"], [CMP_WRITE, ORDER_ROWS],
                             "四行写入成功（s02）；排序查询 s03 的行断言给出 id 顺序 [1,3,4,2]")],
         "criterion": "MySQL 8.0 手册 Working with NULL Values（ORDER BY ... ASC 时 NULL 排在最前）"
                      "与 13.1.5 Bit-Value Type（BIT 按无符号二进制数值比较）；"
                      "步骤 s03 的行断言直接验证排序结果。",
         "notes": ["收窄：三个非 NULL 样本都是 BIT(8)（1 字节），按字节比较与按数值比较的结果相同，"
                   "本样本无法区分二者，结论不声称区分了字节比较与数值比较。",
                   "只覆盖升序与这四个输入；未测 DESC，也未测相同值的多行次序。",
                   "旁证：同包 octet-length-and-numeric-value 已验证 b+0 返回 0、170、255。"]},
    ]
    return {
        "package": package,
        "type": {
            "name": "BIT", "category": "numeric-bit", "aliases": ["BIT"],
            "default_declaration": "BIT(8)", "context_value": "b'10101010'",
            "storage_bytes": {"value": "(M+7)/8", "source": "manual"},
            "range": {"rule": "0..2^M-1", "source": "manual"},
            "parameters": [{"name": "M", "meaning": "位数", "valid": [1, 64], "default": 1}],
            "modifiers": ["NOT NULL", "DEFAULT"],
            "charset_applicable": False,
            "readback_expr": "HEX(b)", "value_unit": "bit",
            "notes": ["回读为二进制字符串，HEX 可得到十六进制"],
            "sources": MANUAL_BIT,
        },
        "declarations": decls, "value_samples": values, "compare_samples": compare,
        "convert_samples": [], "special": special, "claims": claims,
        "notes": "BIT：位字段，M 1..64。",
    }


SPECS = [
    decimal_spec(),
    float_spec("FLOAT", "T-type-float", ["FLOAT"], 4, "3.402823466e38",
               notes=["FLOAT(p) 中 p>24 时按 DOUBLE 处理"]),
    float_spec("DOUBLE", "T-type-double", ["DOUBLE", "DOUBLE PRECISION", "REAL"], 8,
               "1.7976931348623157e308",
               notes=["REAL 默认等于 DOUBLE；REAL_AS_FLOAT 模式下等于 FLOAT"]),
    bit_spec(),
]
