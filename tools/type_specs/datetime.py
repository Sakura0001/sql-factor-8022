"""日期时间类型：DATE / TIME / DATETIME / TIMESTAMP / YEAR。"""

MANUAL = [{"type": "manual", "url": "https://dev.mysql.com/doc/refman/8.0/en/date-and-time-types.html",
           "note": "取值范围、存储字节与 fsp 0..6"}]


# 声明场景的步骤绑定（四个 spec 共用）：只引用 define / observe 阶段，
# 步骤编号漂移或判据缺失时宁可降级也不绑错步骤
DEFINE_OK = {"step": "s01", "expect_phase": "define", "sql_contains": "CREATE TABLE t (b "}
META_ROWS = {"step": "s02", "expect_phase": "observe",
             "sql_contains": "information_schema.COLUMNS", "criterion_keys": ["rows"]}
DEFINE_REJECT = {"step": "s01", "expect_phase": "define",
                 "sql_contains": "CREATE TABLE t (b ", "criterion_keys": ["error_class"]}
REJECTED_WRITE = {"step": "s02", "expect_phase": "write",
                  "sql_contains": "INSERT INTO t VALUES", "actual_errno": 1292}
READ_EMPTY = {"step": "s03", "expect_phase": "read", "sql_contains": "FROM t",
              "criterion_keys": ["rows_count"]}


def decl_ev(package, levels, steps, note):
    """声明场景的步骤级证据条目：按声明形式因子选中用例。"""
    return {"select": {"scenario": "declaration",
                       "factors_in": {f"fac.{package}.declaration":
                                      [f"lvl.{package}.declaration.{lv}" for lv in levels]}},
            "steps": steps, "note": note}


def cmp_ev(package, levels, steps, note):
    """比较场景的步骤级证据条目：按比较因子选中用例（fix-03 任务 21/22 补挂未关联用例用）。"""
    return {"select": {"scenario": "compare",
                       "factors_in": {f"fac.{package}.compare":
                                      [f"lvl.{package}.compare.{lv}" for lv in levels]}},
            "steps": steps, "note": note}


CMP_WRITE = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES"}
ORDER_ROWS = {"step": "s03", "expect_phase": "read", "sql_contains": "ORDER BY b, id",
              "criterion_keys": ["rows"]}
STRICT_SQL_MODE = ("STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                   "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION")


def not_null_claim(package, type_name, data_type):
    """NOT NULL 声明（fix-03 任务 21/22）：只断言 DATA_TYPE 与 IS_NULLABLE。"""
    return {
        "slug": "not-null-declaration",
        "statement": f"{type_name} NOT NULL 的声明在 8.0.22 上被接受："
                     f"information_schema.COLUMNS 中 DATA_TYPE 为 {data_type}、IS_NULLABLE 为 NO。",
        "conditions": {"type": f"{type_name} NOT NULL", "engine": "InnoDB ROW_FORMAT=DYNAMIC",
                       "sql_mode": "instance-default"},
        "status": "verified", "assertion_scope": "declaration",
        "select": {"scenario": "declaration"},
        "evidence": [decl_ev(package, ["not-null"], [DEFINE_OK, META_ROWS],
                             "NOT NULL 声明的建表被接受（s01）；元数据查询 s02 的行断言验证 "
                             "DATA_TYPE 与 IS_NULLABLE")],
        "criterion": f"MySQL 8.0 手册中 {type_name} 的类型小节与 15.1.20 CREATE TABLE（NOT NULL 列的 "
                     "IS_NULLABLE 为 NO）；步骤 s02 的行断言直接验证元数据。",
        "notes": ["只断言 DATA_TYPE 与 IS_NULLABLE：s02 判据中 COLUMN_TYPE 为 any、"
                  "s03（SHOW CREATE TABLE）没有判据，因此不写 COLUMN_TYPE 的具体形式。",
                  "反例：同包 declaration 的其余形式（如带 fsp / 长度参数）见 declaration-forms 结论。"]}


def date_spec():
    package = "T-type-date"
    decls = [
        {"slug": "bare", "sql": "DATE", "outcome": "accept",
         "metadata": {"data_type": "date", "column_type": "date", "datetime_precision": None},
         "basis": "手册：DATE 无参数；DATETIME_PRECISION 为 NULL"},
        {"slug": "not-null", "sql": "DATE NOT NULL", "outcome": "accept",
         "metadata": {"data_type": "date", "is_nullable": "NO"}},
        {"slug": "with-fsp", "sql": "DATE(6)", "outcome": "reject", "error_class": "syntax", "basis": "DATE 不接受 fsp"},
        {"slug": "with-length", "sql": "DATE(10)", "outcome": "reject", "error_class": "syntax", "basis": "DATE 不接受长度"},
    ]
    values = [
        {"slug": "min", "literal": "'1000-01-01'", "mode": "strict", "outcome": "accept",
         "readback": "1000-01-01", "readback_kind": "date", "boundary": True,
         "basis": "手册：DATE 下界"},
        {"slug": "max", "literal": "'9999-12-31'", "mode": "strict", "outcome": "accept",
         "readback": "9999-12-31", "readback_kind": "date", "boundary": True,
         "basis": "手册：DATE 上界"},
        {"slug": "below-min", "literal": "'0999-12-31'", "mode": "strict", "outcome": "either",
         "boundary": True,
         "basis": "手册下界为 1000-01-01；实际是否强制按观察记录（见分歧结论）"},
        {"slug": "above-max", "literal": "'10000-01-01'", "mode": "strict", "outcome": "reject", "error_class": "invalid_datetime",
         "errno": 1292, "boundary": True},
        {"slug": "invalid-day", "literal": "'2020-02-30'", "mode": "strict", "outcome": "reject", "error_class": "invalid_datetime",
         "errno": 1292, "basis": "不存在的日期报 1292"},
        {"slug": "normal", "literal": "'2020-01-01'", "mode": "strict", "outcome": "accept",
         "readback": "2020-01-01", "readback_kind": "date"},
        {"slug": "loose-format", "literal": "'2020-1-1'", "mode": "strict", "outcome": "accept",
         "readback": "2020-01-01", "readback_kind": "date",
         "basis": "非补零写法可被接受并归一化"},
        {"slug": "integer-input", "literal": "20200101", "mode": "strict", "outcome": "accept",
         "readback": "2020-01-01", "readback_kind": "date"},
        {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
         "readback": None, "readback_kind": "null", "boundary": True},
        {"slug": "zero-date-strict", "literal": "'0000-00-00'", "mode": "strict", "outcome": "either",
         "boundary": True, "basis": "零日期在严格模式（含 NO_ZERO_DATE）下的行为按观察记录"},
        {"slug": "zero-date-loose", "literal": "'0000-00-00'", "mode": "loose", "outcome": "either",
         "boundary": True, "basis": "零日期在非严格模式下的行为按观察记录"},
        {"slug": "datetime-input", "literal": "'2020-01-01 10:00:00'", "mode": "strict",
         "outcome": "either", "basis": "带时间部分写入 DATE 的行为按观察记录"},
    ]
    compare = [{
        "slug": "order-date", "declaration": "DATE",
        "literals": ["NULL", "'9999-12-31'", "'1000-01-01'", "'2020-01-01'"],
        "sql": "SELECT id FROM t ORDER BY b, id",
        "expect_rows": [[1], [3], [4], [2]],
        "basis": "升序：NULL 最前，其余按时间先后",
    }]
    def ev(levels, steps, note):
        """步骤级证据条目：按取值因子选中用例，再绑定具体步骤。"""
        return {"select": {"scenario": "value-boundary",
                           "factors_in": {f"fac.{package}.value":
                                          [f"lvl.{package}.value.{lv}" for lv in levels]}},
                "steps": steps, "note": note}

    write_ok = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES"}
    read_rows = {"step": "s03", "expect_phase": "read", "sql_contains": "FROM t",
                 "criterion_keys": ["rows"]}

    claims = [
        {"slug": "declaration-forms",
         "statement": "DATE 在 8.0.22 上可声明为 DATE（无参数）：建表被接受，"
                      "information_schema 中 DATA_TYPE 为 date、COLUMN_TYPE 为 date、"
                      "DATETIME_PRECISION 为 NULL；DATE(6) 与 DATE(10) 被拒绝。",
         "conditions": {"type": "DATE", "declarations": "DATE / DATE(6) / DATE(10)",
                        "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [decl_ev(package, ["bare"], [DEFINE_OK, META_ROWS],
                              "DATE 的建表被接受（s01）；元数据查询 s02 的行断言验证 "
                              "DATA_TYPE / COLUMN_TYPE / DATETIME_PRECISION"),
                      decl_ev(package, ["with-fsp", "with-length"], [DEFINE_REJECT],
                              "DATE(6) 与 DATE(10) 的建表被拒绝（s01 的 error_class 判据）")],
         "criterion": "MySQL 8.0 手册 13.2.2 The DATE, DATETIME, and TIMESTAMP Types："
                      "DATE 不接受长度或 fsp；步骤 s02 的行断言直接验证元数据，"
                      "被拒绝的声明由 s01 的 error_class 判据验证。"},
        {"slug": "range",
         "statement": "DATE 的手册下界 1000-01-01 与上界 9999-12-31 均可写入，并原样回读为同样的日期。"
                      "（手册下界在 8.0.22 上的实际表现见结论 lower-bound-not-enforced；本结论不涉及。）",
         "conditions": {"type": "DATE", "declaration": "DATE（可空）", "sql_mode": "strict",
                        "inputs": "'1000-01-01' / '9999-12-31'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["min", "max"], [write_ok, read_rows],
                         "边界值写入成功（s02）并按原值回读（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.2.2 The DATE, DATETIME, and TIMESTAMP Types："
                      "DATE 的支持范围为 1000-01-01..9999-12-31；步骤 s03 的行断言直接验证"
                      "“写入值 == 回读值”。"},
        {"slug": "invalid-date-strict",
         "statement": "向 DATE 写入超出上界的 '10000-01-01' 与不存在的日期 '2020-02-30'，"
                      "在严格模式下被拒绝并报 1292。",
         "conditions": {"type": "DATE", "declaration": "DATE（可空）",
                        "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                    "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
                        "inputs": "'10000-01-01' / '2020-02-30'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["above-max", "invalid-day"],
                         [{"step": "s02", "expect_phase": "write",
                           "sql_contains": "INSERT INTO t VALUES", "actual_errno": 1292}],
                         "非法日期写入在严格模式被拒绝，错误号 1292")],
         "criterion": "MySQL 8.0 手册 13.2.2 The DATE, DATETIME, and TIMESTAMP Types（支持范围）"
                      "与 5.1.11 Server SQL Modes：严格模式下非法日期值报 "
                      "ER_TRUNCATED_WRONG_VALUE（1292）。"},
        {"slug": "lower-bound-not-enforced",
         "statement": "DATE 的手册下界未被强制：0999-12-31 在 8.0.22 上可以写入。",
         "conditions": {"type": "DATE", "declaration": "DATE（可空）", "sql_mode": "strict",
                        "input": "'0999-12-31'"},
         "status": "conflict", "independent_criterion": False,
         "conflict_basis": "手册声明 DATE 支持范围为 1000-01-01..9999-12-31；实测 0999-12-31 可写入。",
         "select": {"scenario": "value-boundary"},
         "criterion": "该命题没有带独立判据的步骤可绑定（below-min 用例的 s02/s03 判据均为空），"
                      "因此只登记为待复核分歧，不升级为 verified。",
         "notes": ["保持 conflict：value-boundary 用例 below-min 的 outcome 为 either，"
                   "s02 写入与 s03 回读的 expected 均为 null，没有任何步骤断言“0999-12-31 可写入”，"
                   "无法绑定步骤级证据；不硬绑到只断言了建表的 s01。",
                   "保持 conflict：手册与实测存在差异，必须标记待复核（审计要求不得自行消除差异）。"
                   "该用例没有独立判据，因此不能升级为 verified；差异依据保留在 conflict_basis。"]},
        {"slug": "input-formats",
         "statement": "DATE 接受非补零写法 '2020-1-1' 与整数 20200101，两者回读均为 2020-01-01。",
         "conditions": {"type": "DATE", "declaration": "DATE（可空）", "sql_mode": "strict",
                        "inputs": "'2020-1-1' / 20200101"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["loose-format", "integer-input"], [write_ok, read_rows],
                         "两种输入写入成功（s02），回读归一化为 2020-01-01（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.2.2 The DATE, DATETIME, and TIMESTAMP Types 与 "
                      "9.1.3 Date and Time Literals：日期字符串与数字形式按日期解析并归一化；"
                      "步骤 s03 的行断言直接验证回读值。"},
        {"slug": "zero-date-observed",
         "statement": "零日期 0000-00-00 在严格与非严格模式下的行为已实测记录，本库未给出独立判据。",
         "conditions": {"type": "DATE", "input": "'0000-00-00'"},
         "status": "observed", "independent_criterion": False,
         "select": {"scenario": "value-boundary"},
         "criterion": "零日期行为依赖 sql_mode 组合，没有单一独立判据。"},
        # ---- fix-03 任务 21/22：补挂 unlinked.tsv 的 NOT NULL 声明与排序用例 ----
        not_null_claim(package, "DATE", "date"),
        {"slug": "null-order",
         "statement": "DATE 列升序排序（ORDER BY b, id）时 NULL 排在最前，"
                      "其余按日期先后排列（1000-01-01 < 2020-01-01 < 9999-12-31），返回 id 1、3、4、2。",
         "conditions": {"type": "DATE", "declaration": "DATE（可空）", "order": "ORDER BY b, id",
                        "sql_mode": "instance-default",
                        "inputs": "NULL / '9999-12-31' / '1000-01-01' / '2020-01-01'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "compare"},
         "evidence": [cmp_ev(package, ["order-date"], [CMP_WRITE, ORDER_ROWS],
                             "四行写入成功（s02）；排序查询 s03 的行断言给出 id 顺序 [1,3,4,2]")],
         "criterion": "MySQL 8.0 手册 Working with NULL Values：ORDER BY ... ASC 时 NULL 排在最前；"
                      "DATE 按日期值比较；步骤 s03 的行断言直接验证排序结果。",
         "notes": ["只覆盖升序与这四个输入；未测 DESC，也未测相同日期的多行次序。",
                   "反例：同包 lower-bound-not-enforced 记录了 0999-12-31 可写入的分歧，"
                   "该分歧不影响本结论的四个输入。"]},
    ]
    return {
        "package": package,
        "type": {
            "name": "DATE", "category": "datetime", "aliases": ["DATE"],
            "storage_bytes": {"value": 3, "source": "manual"},
            "range": {"min": "1000-01-01", "max": "9999-12-31", "source": "manual"},
            "parameters": [], "modifiers": ["NOT NULL", "DEFAULT"],
            "charset_applicable": False, "readback_expr": "b", "value_unit": "none",
            "notes": ["不接受 fsp 或长度参数"],
            "sources": MANUAL,
        },
        "declarations": decls, "value_samples": values, "compare_samples": compare,
        "convert_samples": [], "special": [], "claims": claims,
        "notes": "DATE：3 字节，1000-01-01..9999-12-31。",
    }


def time_spec():
    package = "T-type-time"
    decls = [
        {"slug": "bare", "sql": "TIME", "outcome": "accept",
         "metadata": {"data_type": "time", "column_type": "time", "datetime_precision": 0}},
        {"slug": "fsp0", "sql": "TIME(0)", "outcome": "accept",
         "metadata": {"data_type": "time"}, "basis": "fsp=0 的 COLUMN_TYPE 形式按观察记录"},
        {"slug": "fsp6", "sql": "TIME(6)", "outcome": "accept",
         "metadata": {"data_type": "time", "column_type": "time(6)", "datetime_precision": 6}},
        {"slug": "fsp7", "sql": "TIME(7)", "outcome": "reject", "error_class": "precision_too_big", "basis": "fsp 上限 6"},
        {"slug": "not-null", "sql": "TIME NOT NULL", "outcome": "accept",
         "metadata": {"data_type": "time", "is_nullable": "NO"}},
    ]
    values = [
        {"slug": "max", "literal": "'838:59:59'", "mode": "strict", "outcome": "accept",
         "readback": "838:59:59", "readback_kind": "str", "boundary": True,
         "basis": "手册：TIME 上界"},
        {"slug": "min", "literal": "'-838:59:59'", "mode": "strict", "outcome": "accept",
         "readback": "-838:59:59", "readback_kind": "str", "boundary": True},
        {"slug": "above-max", "literal": "'839:00:00'", "mode": "strict", "outcome": "reject", "error_class": "invalid_datetime",
         "errno": 1292, "boundary": True},
        {"slug": "normal", "literal": "'10:00:00'", "mode": "strict", "outcome": "accept",
         "readback": "10:00:00", "readback_kind": "str"},
        {"slug": "negative", "literal": "'-10:00:00'", "mode": "strict", "outcome": "accept",
         "readback": "-10:00:00", "readback_kind": "str"},
        {"slug": "loose-format", "literal": "'1:2:3'", "mode": "strict", "outcome": "accept",
         "readback": "01:02:03", "readback_kind": "str", "basis": "非补零写法归一化"},
        {"slug": "over-24h", "literal": "'24:00:00'", "mode": "strict", "outcome": "accept",
         "readback": "24:00:00", "readback_kind": "str", "basis": "TIME 允许超过 24 小时"},
        {"slug": "fraction", "literal": "'10:00:00.123456'", "mode": "strict", "outcome": "accept",
         "declaration": "TIME(6)", "readback": "10:00:00.123456", "readback_kind": "str"},
        {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
         "readback": None, "readback_kind": "null", "boundary": True},
        {"slug": "invalid-text", "literal": "'abc'", "mode": "strict", "outcome": "either",
         "basis": "非法时间文本的错误号按观察记录"},
    ]
    compare = [{
        "slug": "order-time", "declaration": "TIME",
        "literals": ["NULL", "'10:00:00'", "'-10:00:00'", "'00:00:00'"],
        "sql": "SELECT id FROM t ORDER BY b, id",
        "expect_rows": [[1], [3], [4], [2]],
        "basis": "升序：NULL 最前，负时间最小",
    }]
    def ev(levels, steps, note):
        """步骤级证据条目：按取值因子选中用例，再绑定具体步骤。"""
        return {"select": {"scenario": "value-boundary",
                           "factors_in": {f"fac.{package}.value":
                                          [f"lvl.{package}.value.{lv}" for lv in levels]}},
                "steps": steps, "note": note}

    write_ok = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES"}
    read_rows = {"step": "s03", "expect_phase": "read", "sql_contains": "FROM t",
                 "criterion_keys": ["rows"]}

    claims = [
        {"slug": "declaration-forms",
         "statement": "TIME 在 8.0.22 上可声明为 TIME、TIME(0) 与 TIME(6)：建表都被接受；"
                      "information_schema 中 DATA_TYPE 为 time，TIME 的 COLUMN_TYPE 为 time、"
                      "DATETIME_PRECISION 为 0，TIME(6) 的 COLUMN_TYPE 为 time(6)、"
                      "DATETIME_PRECISION 为 6；TIME(7) 被拒绝。",
         "conditions": {"type": "TIME", "declarations": "TIME / TIME(0) / TIME(6) / TIME(7)",
                        "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [decl_ev(package, ["bare", "fsp0", "fsp6"], [DEFINE_OK, META_ROWS],
                              "三种被接受的声明：建表成功（s01）；元数据查询 s02 的行断言验证 "
                              "DATA_TYPE / COLUMN_TYPE / DATETIME_PRECISION"),
                      decl_ev(package, ["fsp7"], [DEFINE_REJECT],
                              "TIME(7) 的建表被拒绝（s01 的 error_class 判据）")],
         "criterion": "MySQL 8.0 手册 13.2.3 The TIME Type：fsp 取值 0..6（实测 0 与 6 被接受、7 被拒绝）；"
                      "步骤 s02 的行断言直接验证元数据，被拒绝的声明由 s01 的 error_class 判据验证。"},
        {"slug": "range",
         "statement": "TIME 的手册下界 -838:59:59 与上界 838:59:59 均可写入，并按 CAST(b AS CHAR) "
                      "回读为同样的时间值。",
         "conditions": {"type": "TIME", "declaration": "TIME（可空）", "sql_mode": "strict",
                        "inputs": "'-838:59:59' / '838:59:59'", "readback": "CAST(b AS CHAR)"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["min", "max"], [write_ok, read_rows],
                         "边界值写入成功（s02）并按原值回读（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.2.3 The TIME Type：TIME 的范围为 -838:59:59..838:59:59；"
                      "步骤 s03 的行断言直接验证“写入值 == 回读值”。"},
        {"slug": "above-max-strict",
         "statement": "向 TIME 写入超过上界的 '839:00:00'，在严格模式下被拒绝并报 1292。",
         "conditions": {"type": "TIME", "declaration": "TIME（可空）",
                        "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                    "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
                        "input": "'839:00:00'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["above-max"],
                         [{"step": "s02", "expect_phase": "write",
                           "sql_contains": "INSERT INTO t VALUES", "actual_errno": 1292}],
                         "越界时间写入在严格模式被拒绝，错误号 1292")],
         "criterion": "MySQL 8.0 手册 13.2.3 The TIME Type（范围）与 5.1.11 Server SQL Modes："
                      "严格模式下越界时间值报 1292。"},
        {"slug": "over-24h",
         "statement": "TIME 允许超过 24 小时：'24:00:00' 可写入并回读为 24:00:00。",
         "conditions": {"type": "TIME", "declaration": "TIME（可空）", "sql_mode": "strict",
                        "input": "'24:00:00'", "readback": "CAST(b AS CHAR)"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["over-24h"], [write_ok, read_rows],
                         "写入成功（s02），回读为 24:00:00（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.2.3 The TIME Type：TIME 的小时部分不限于 24；"
                      "步骤 s03 的行断言直接验证回读值。"},
        {"slug": "fraction",
         "statement": "TIME(6) 可保存并回读 6 位小数：写入 '10:00:00.123456' 回读为 10:00:00.123456。",
         "conditions": {"type": "TIME(6)", "declaration": "TIME(6)（可空）", "sql_mode": "strict",
                        "input": "'10:00:00.123456'", "readback": "CAST(b AS CHAR)"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["fraction"], [write_ok, read_rows],
                         "写入成功（s02），回读保留 6 位小数（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.2.3 The TIME Type：fsp 决定小数秒位数（0..6）；"
                      "步骤 s03 的行断言直接验证回读值。"},
        # ---- fix-03 任务 21/22：补挂 unlinked.tsv 的 NOT NULL 声明、排序与三个取值用例 ----
        not_null_claim(package, "TIME", "time"),
        {"slug": "null-order",
         "statement": "TIME 列升序排序（ORDER BY b, id）时 NULL 排在最前，"
                      "其余按时间值先后排列（-10:00:00 < 00:00:00 < 10:00:00），返回 id 1、3、4、2。",
         "conditions": {"type": "TIME", "declaration": "TIME（可空）", "order": "ORDER BY b, id",
                        "sql_mode": "instance-default",
                        "inputs": "NULL / '10:00:00' / '-10:00:00' / '00:00:00'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "compare"},
         "evidence": [cmp_ev(package, ["order-time"], [CMP_WRITE, ORDER_ROWS],
                             "四行写入成功（s02）；排序查询 s03 的行断言给出 id 顺序 [1,3,4,2]")],
         "criterion": "MySQL 8.0 手册 Working with NULL Values（ORDER BY ... ASC 时 NULL 排在最前）"
                      "与 13.2.3 The TIME Type（TIME 按值比较）；步骤 s03 的行断言直接验证排序结果。",
         "notes": ["只覆盖升序与这四个输入；负时间排在非负时间之前是本次实测，"
                   "未测 DESC，也未测相同值的多行次序。"]},
        {"slug": "basic-values",
         "statement": "TIME 列在严格模式下写入 '10:00:00'、'-10:00:00' 与 '1:2:3' 均成功（语句未报错），"
                      "CAST(b AS CHAR) 回读分别为 '10:00:00'、'-10:00:00' 与 '01:02:03'。",
         "conditions": {"type": "TIME", "declaration": "TIME（可空）", "sql_mode": STRICT_SQL_MODE,
                        "inputs": "'10:00:00' / '-10:00:00' / '1:2:3'",
                        "readback": "CAST(b AS CHAR)"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["normal", "negative", "loose-format"], [write_ok, read_rows],
                         "三个取值写入成功（s02，判据只验证语句未报错）；"
                         "CAST(b AS CHAR) 的行断言分别为 '10:00:00'、'-10:00:00'、'01:02:03'（s03）")],
         "criterion": "MySQL 8.0 手册 13.2.3 The TIME Type：TIME 以 'HH:MM:SS' 形式存储与检索，"
                      "非补零写法按同一格式归一化；步骤 s03 的行断言直接验证回读值。",
         "notes": ["回读用 CAST(b AS CHAR)：客户端对负 TIME 的原生表示（timedelta）不是本结论的断言对象。",
                   "反例：同包 above-max-strict 显示 '839:00:00' 在严格模式的实测结果已由该用例另行记录；"
                   "invalid-text（'abc'）在本库仍是观察。"]},
    ]
    return {
        "package": package,
        "type": {
            "name": "TIME", "category": "datetime", "aliases": ["TIME"],
            "storage_bytes": {"value": "3 + fsp 存储", "source": "manual"},
            "range": {"min": "-838:59:59", "max": "838:59:59", "source": "manual"},
            "parameters": [{"name": "fsp", "meaning": "小数秒位数", "valid": [0, 6], "default": 0}],
            "modifiers": ["NOT NULL", "DEFAULT"], "charset_applicable": False,
            "readback_expr": "CAST(b AS CHAR)", "value_unit": "none",
            "notes": ["小时部分可超过 24", "回读用 CAST(b AS CHAR) 以避免负时间的 timedelta 表示"],
            "sources": MANUAL,
        },
        "declarations": decls, "value_samples": values, "compare_samples": compare,
        "convert_samples": [], "special": [], "claims": claims,
        "notes": "TIME：-838:59:59..838:59:59，fsp 0..6。",
    }


def datetime_spec(name, package, storage, min_value, max_value, below_min, above_max,
                  extra_values=(), special=(), notes=(), lower_bound_enforced=False):
    decls = [
        {"slug": "bare", "sql": name, "outcome": "accept",
         "metadata": {"data_type": name.lower(), "column_type": name.lower(),
                      "datetime_precision": 0}},
        {"slug": "fsp6", "sql": f"{name}(6)", "outcome": "accept",
         "metadata": {"data_type": name.lower(), "column_type": f"{name.lower()}(6)",
                      "datetime_precision": 6}},
        {"slug": "fsp7", "sql": f"{name}(7)", "outcome": "reject", "error_class": "precision_too_big", "basis": "fsp 上限 6"},
        {"slug": "not-null", "sql": f"{name} NOT NULL", "outcome": "accept",
         "metadata": {"data_type": name.lower(), "is_nullable": "NO"}},
    ]
    values = [
        {"slug": "min", "literal": f"'{min_value}'", "mode": "strict", "outcome": "accept",
         "readback": min_value, "readback_kind": "datetime", "boundary": True,
         "basis": "手册：下界"},
        {"slug": "max", "literal": f"'{max_value}'", "mode": "strict", "outcome": "accept",
         "declaration": f"{name}(6)" if "." in max_value else name,
         "readback": max_value, "readback_kind": "datetime",
         "boundary": True, "basis": "手册：上界（含 6 位小数时需 fsp=6）"},
        {"slug": "max-fsp0", "literal": f"'{max_value.split('.')[0]}'", "mode": "strict",
         "outcome": "accept", "readback": max_value.split('.')[0], "readback_kind": "datetime",
         "boundary": True, "basis": "fsp=0 时的上界"},
        {"slug": "below-min", "literal": f"'{below_min}'", "mode": "strict",
         "outcome": "reject" if lower_bound_enforced else "either",
         "errno": 1292 if lower_bound_enforced else None,
         "boundary": True,
         "basis": "手册下界被强制，越界报 1292" if lower_bound_enforced
                  else "手册下界是否强制按观察记录"},
        {"slug": "above-max", "literal": f"'{above_max}'", "mode": "strict", "outcome": "reject", "error_class": "invalid_datetime",
         "errno": 1292, "boundary": True},
        {"slug": "normal", "literal": "'2020-01-01 10:00:00'", "mode": "strict", "outcome": "accept",
         "readback": "2020-01-01 10:00:00", "readback_kind": "datetime"},
        {"slug": "date-only", "literal": "'2020-01-01'", "mode": "strict", "outcome": "accept",
         "readback": "2020-01-01 00:00:00", "readback_kind": "datetime",
         "basis": "仅日期时时间部分补 00:00:00"},
        {"slug": "fraction", "literal": "'2020-01-01 10:00:00.123456'", "mode": "strict",
         "outcome": "accept", "declaration": f"{name}(6)",
         "readback": "2020-01-01 10:00:00.123456", "readback_kind": "datetime"},
        {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
         "readback": None, "readback_kind": "null", "boundary": True},
        {"slug": "invalid-second", "literal": "'2020-01-01 10:00:60'", "mode": "strict",
         "outcome": "reject", "errno": 1292, "error_class": "invalid_datetime",
         "basis": "秒数越界报 1292"},
    ]
    if "." in max_value:
        values.append({
            "slug": "max-rounding-overflow", "literal": f"'{max_value}'", "mode": "strict",
            "outcome": "reject", "errno": 1441, "error_class": "datetime_overflow",
            "boundary": True,
            "basis": "fsp=0 时 .999999 四舍五入进位到上界之外，报 1441"})
    values += list(extra_values)
    compare = [{
        "slug": "order-datetime", "declaration": name,
        "literals": ["NULL", f"'{max_value.split('.')[0]}'", f"'{min_value}'", "'2020-01-01 10:00:00'"],
        "sql": "SELECT id FROM t ORDER BY b, id",
        "expect_rows": [[1], [3], [4], [2]],
        "basis": "升序：NULL 最前，其余按时间先后",
    }]
    def ev(levels, steps, note):
        """步骤级证据条目：按取值因子选中用例，再绑定具体步骤。"""
        return {"select": {"scenario": "value-boundary",
                           "factors_in": {f"fac.{package}.value":
                                          [f"lvl.{package}.value.{lv}" for lv in levels]}},
                "steps": steps, "note": note}

    write_ok = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES"}
    read_rows = {"step": "s03", "expect_phase": "read", "sql_contains": "FROM t",
                 "criterion_keys": ["rows"]}
    strict_mode = ("STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                   "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION")
    upper_decl = f"{name}(6)" if "." in max_value else name

    claims = [
        {"slug": "declaration-forms",
         "statement": f"{name} 在 8.0.22 上可声明为 {name} 与 {name}(6)：建表都被接受；"
                      f"information_schema 中 DATA_TYPE 为 {name.lower()}，COLUMN_TYPE 分别为 "
                      f"{name.lower()} 与 {name.lower()}(6)（DATETIME_PRECISION 为 0 与 6）；"
                      f"{name}(7) 被拒绝。",
         "conditions": {"type": name, "declarations": f"{name} / {name}(6) / {name}(7)",
                        "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [decl_ev(package, ["bare", "fsp6"], [DEFINE_OK, META_ROWS],
                              "两种被接受的声明：建表成功（s01）；元数据查询 s02 的行断言验证 "
                              "DATA_TYPE / COLUMN_TYPE / DATETIME_PRECISION"),
                      decl_ev(package, ["fsp7"], [DEFINE_REJECT],
                              f"{name}(7) 的建表被拒绝（s01 的 error_class 判据）")],
         "criterion": "MySQL 8.0 手册 13.2.2 The DATE, DATETIME, and TIMESTAMP Types："
                      "fsp 取值 0..6（实测 0 与 6 被接受、7 被拒绝）；"
                      "步骤 s02 的行断言直接验证元数据，被拒绝的声明由 s01 的 error_class 判据验证。"},
        {"slug": "range",
         "statement": f"{name} 的手册下界 {min_value} 与上界 {max_value} 均可写入，并原样回读为同样的值"
                      + (f"（上界含 6 位小数，需声明为 {upper_decl}）" if "." in max_value else "")
                      + "。"
                      + ("（手册下界在 8.0.22 上的实际表现见结论 lower-bound-not-enforced；本结论不涉及。）"
                         if not lower_bound_enforced else ""),
         "conditions": {"type": name, "declarations": f"{name}（下界）/ {upper_decl}（上界）",
                        "sql_mode": "strict", "inputs": f"'{min_value}' / '{max_value}'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["min", "max"], [write_ok, read_rows],
                         "下界与上界写入成功（s02）并按原值回读（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.2.2 The DATE, DATETIME, and TIMESTAMP Types："
                      f"{name} 的支持范围为 {min_value}..{max_value}；"
                      "步骤 s03 的行断言直接验证“写入值 == 回读值”。"},
        {"slug": "upper-bound-fsp0",
         "statement": f"在 fsp=0 的 {name} 列上，手册上界的整秒部分 {max_value.split('.')[0]} "
                      "可写入并原样回读。",
         "conditions": {"type": name, "declaration": f"{name}（fsp=0，可空）", "sql_mode": "strict",
                        "input": f"'{max_value.split('.')[0]}'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["max-fsp0"], [write_ok, read_rows],
                         "fsp=0 的上界整秒值写入成功（s02）并按原值回读（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.2.2 The DATE, DATETIME, and TIMESTAMP Types："
                      "fsp=0 时不保存小数秒，上界取整秒部分；步骤 s03 的行断言直接验证回读值。"},
        {"slug": "above-max-strict",
         "statement": f"向 {name} 写入超过上界的 '{above_max}'，在严格模式下被拒绝并报 1292。",
         "conditions": {"type": name, "declaration": f"{name}（可空）", "sql_mode": strict_mode,
                        "input": f"'{above_max}'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["above-max"],
                         [{"step": "s02", "expect_phase": "write",
                           "sql_contains": "INSERT INTO t VALUES", "actual_errno": 1292}],
                         "越界值写入在严格模式被拒绝，错误号 1292")],
         "criterion": "MySQL 8.0 手册 13.2.2 The DATE, DATETIME, and TIMESTAMP Types（支持范围）"
                      "与 5.1.11 Server SQL Modes：严格模式下越界日期时间值报 1292。"},
        {"slug": "lower-bound-not-enforced",
         "statement": f"{name} 的手册下界未被强制：{below_min} 在 8.0.22 上可以写入。",
         "conditions": {"type": name, "declaration": f"{name}（可空）", "sql_mode": "strict",
                        "input": f"'{below_min}'"},
         "status": "conflict", "independent_criterion": False,
         "conflict_basis": f"手册声明 {name} 支持范围下界为 {min_value.split(' ')[0]}；实测 {below_min} 可写入。",
         "select": {"scenario": "value-boundary"},
         "criterion": "该命题没有带独立判据的步骤可绑定（below-min 用例的 s02/s03 判据均为空），"
                      "因此只登记为待复核分歧，不升级为 verified。",
         "notes": [f"保持 conflict：value-boundary 用例 below-min 的 outcome 为 either，"
                   f"s02 写入与 s03 回读的 expected 均为 null，没有任何步骤断言“{below_min} 可写入”，"
                   "无法绑定步骤级证据；不硬绑到只断言了建表的 s01。",
                   "手册与实测存在差异，必须标记待复核（审计要求不得自行消除差异）；"
                   "差异依据保留在 conflict_basis。"]} if not lower_bound_enforced else
        {"slug": "lower-bound-enforced",
         "statement": f"{name} 的下界被强制：向 {name} 列写入 '{below_min}' 在严格模式下被拒绝并报 1292，"
                      "被拒绝后表中不产生该行。",
         "conditions": {"type": name, "declaration": f"{name}（可空）", "sql_mode": strict_mode,
                        "input": f"'{below_min}'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["below-min"], [REJECTED_WRITE, READ_EMPTY],
                         "低于下界的写入在严格模式被拒绝，错误号 1292（s02）；"
                         "回查表为空（s03 rows_count=0）")],
         "criterion": "MySQL 8.0 手册 13.2.2 The DATE, DATETIME, and TIMESTAMP Types（支持范围下界）"
                      "与 5.1.11 Server SQL Modes：严格模式下越界值报 1292；"
                      "s02 的 errno 判据与 s03 的 rows_count=0 判据共同验证。"},
        {"slug": "fraction-and-date-only",
         "statement": f"{name}(6) 可保存并回读 6 位小数：写入 '2020-01-01 10:00:00.123456' "
                      "回读为 2020-01-01 10:00:00.123456。",
         "conditions": {"type": f"{name}(6)", "declaration": f"{name}(6)（可空）",
                        "sql_mode": "strict", "input": "'2020-01-01 10:00:00.123456'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["fraction"], [write_ok, read_rows],
                         "写入成功（s02），回读保留 6 位小数（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.2.2 The DATE, DATETIME, and TIMESTAMP Types："
                      "fsp 决定小数秒位数（0..6）；步骤 s03 的行断言直接验证回读值。"},
        {"slug": "date-only-fills-midnight",
         "statement": f"向 {name} 写入仅日期 '2020-01-01' 时，时间部分补为 00:00:00，"
                      "回读为 2020-01-01 00:00:00。",
         "conditions": {"type": name, "declaration": f"{name}（可空）", "sql_mode": "strict",
                        "input": "'2020-01-01'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["date-only"], [write_ok, read_rows],
                         "仅日期写入成功（s02），回读时间部分为 00:00:00（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.2.2 The DATE, DATETIME, and TIMESTAMP Types 与 "
                      "9.1.3 Date and Time Literals：缺省时间部分按 00:00:00 处理；"
                      "步骤 s03 的行断言直接验证回读值。"},
    ]
    if "." in max_value:
        claims.append({
            "slug": "fsp0-rounding-overflow",
            "statement": f"向 fsp=0 的 {name} 列写入手册上界 {max_value}（含 .999999），"
                         "因四舍五入进位超出上界，在严格模式下被拒绝并报 1441。",
            "conditions": {"type": name, "declaration": f"{name}（fsp=0，可空）",
                           "sql_mode": strict_mode, "input": f"'{max_value}'"},
            "status": "verified", "assertion_scope": "behavior",
            "select": {"scenario": "value-boundary"},
            "evidence": [ev(["max-rounding-overflow"],
                            [{"step": "s02", "expect_phase": "write",
                              "sql_contains": "INSERT INTO t VALUES", "actual_errno": 1441}],
                            "进位后越界的写入在严格模式被拒绝，错误号 1441")],
            "criterion": "MySQL 8.0 手册 13.2.2 The DATE, DATETIME, and TIMESTAMP Types（支持范围）"
                         "与 5.1.11 Server SQL Modes：四舍五入进位后超出上界时报 "
                         "ER_DATETIME_FUNCTION_OVERFLOW（1441）。"})
    # ---- fix-03 任务 21/22：补挂 unlinked.tsv 的 NOT NULL 声明与排序用例（两个包共用） ----
    claims.append(not_null_claim(package, name, name.lower()))
    claims.append({
        "slug": "null-order",
        "statement": f"{name} 列升序排序（ORDER BY b, id）时 NULL 排在最前，"
                     f"其余按日期时间先后排列（{min_value} < 2020-01-01 10:00:00 < "
                     f"{max_value.split('.')[0]}），返回 id 1、3、4、2。",
        "conditions": {"type": name, "declaration": f"{name}（可空）", "order": "ORDER BY b, id",
                       "sql_mode": "instance-default",
                       "inputs": f"NULL / '{max_value.split('.')[0]}' / '{min_value}' / "
                                 "'2020-01-01 10:00:00'"},
        "status": "verified", "assertion_scope": "behavior",
        "select": {"scenario": "compare"},
        "evidence": [cmp_ev(package, ["order-datetime"], [CMP_WRITE, ORDER_ROWS],
                            "四行写入成功（s02）；排序查询 s03 的行断言给出 id 顺序 [1,3,4,2]")],
        "criterion": "MySQL 8.0 手册 Working with NULL Values（ORDER BY ... ASC 时 NULL 排在最前）"
                     "与 13.2.2 The DATE, DATETIME, and TIMESTAMP Types（按值比较）；"
                     "步骤 s03 的行断言直接验证排序结果。",
        "notes": ["只覆盖升序与这四个输入；未测 DESC，也未测相同值的多行次序。"]})
    if package == "T-type-timestamp":
        # TIMESTAMP 独有的三个未关联用例：普通写入、秒值越界被拒、会话时区换算
        claims.append({
            "slug": "normal-write",
            "statement": "TIMESTAMP 列在严格模式下写入 '2020-01-01 10:00:00' 成功（语句未报错），"
                         "回读为 2020-01-01 10:00:00。",
            "conditions": {"type": "TIMESTAMP", "declaration": "TIMESTAMP（可空）",
                           "sql_mode": STRICT_SQL_MODE, "input": "'2020-01-01 10:00:00'",
                           "session_time_zone": "+00:00（实例默认 @@time_zone，用例未改时区）"},
            "status": "verified", "assertion_scope": "behavior",
            "select": {"scenario": "value-boundary"},
            "evidence": [ev(["normal"], [write_ok, read_rows],
                            "写入成功（s02，判据只验证语句未报错）；回读行断言为 2020-01-01 10:00:00（s03）")],
            "criterion": "MySQL 8.0 手册 13.2.2 The DATE, DATETIME, and TIMESTAMP Types："
                         "TIMESTAMP 在写入与检索时按会话 time_zone 换算；本用例写入与回读的会话时区相同，"
                         "回读应与写入相同。步骤 s03 的行断言直接验证回读值。",
            "notes": ["会话时区为实例默认的 +00:00（environment.json 的 @@time_zone），用例没有改时区；"
                      "时区换算本身见 timezone-conversion 结论。",
                      "反例：同包 invalid-second-strict 显示秒值越界的输入的实测结果已由该用例另行记录。"]})
        claims.append({
            "slug": "invalid-second-strict",
            "statement": "TIMESTAMP 列在严格模式下写入秒值为 60 的 '2020-01-01 10:00:60' 被拒绝："
                         "步骤 s02 的判据为 error_class=invalid_datetime（实测错误号 1292），"
                         "被拒绝后表保持为空。",
            "conditions": {"type": "TIMESTAMP", "declaration": "TIMESTAMP（可空）",
                           "sql_mode": STRICT_SQL_MODE, "input": "'2020-01-01 10:00:60'"},
            "status": "verified", "assertion_scope": "behavior",
            "select": {"scenario": "value-boundary"},
            "evidence": [ev(["invalid-second"],
                            [{"step": "s02", "expect_phase": "write",
                              "sql_contains": "INSERT INTO t VALUES",
                              "criterion_keys": ["error_class"], "actual_errno": 1292},
                             {"step": "s03", "expect_phase": "read", "sql_contains": "FROM t",
                              "criterion_keys": ["rows_count"]}],
                            "秒值越界的写入被拒绝：判据 invalid_datetime，实测 1292（s02）；"
                            "回查表为空（s03）")],
            "criterion": "MySQL 8.0 手册 13.2.2 The DATE, DATETIME, and TIMESTAMP Types（合法范围）"
                         "与 5.1.11 Server SQL Modes：严格模式下非法日期时间值报 "
                         "ER_TRUNCATED_WRONG_VALUE（1292）；步骤 s02 的 error_class 判据与 s03 的 "
                         "rows_count 判据直接验证。",
            "notes": ["错误号 1292 是实测值，判据只声明 error_class=invalid_datetime；"
                      "步骤选择器用 actual_errno=1292 约束结论文字与实测一致。",
                      "反例：同包 normal-write 显示合法输入可写入并原样回读。"]})
        claims.append({
            "slug": "timezone-conversion",
            "statement": "TIMESTAMP 列的读写按会话 time_zone 换算：会话 time_zone 为 +08:00 时写入 "
                         "'2020-01-01 10:00:00' 并回读为 2020-01-01 10:00:00；"
                         "同一行在会话 time_zone 改为 +00:00 后回读为 2020-01-01 02:00:00（相差 8 小时）。",
            "conditions": {"type": "TIMESTAMP", "declaration": "TIMESTAMP（可空）",
                           "sql_mode": "instance-default",
                           "session_time_zone": "+08:00（写入与首次回读）→ +00:00（第二次回读）",
                           "input": "'2020-01-01 10:00:00'"},
            "status": "verified", "assertion_scope": "behavior",
            "select": {"scenario": "special-timezone-conversion"},
            "evidence": [{"select": {"scenario": "special-timezone-conversion",
                                     "factors": {f"fac.{package}.special":
                                                 f"lvl.{package}.special.timezone-conversion"}},
                          "steps": [
                              {"step": "s02", "expect_phase": "write",
                               "sql_contains": "SET SESSION time_zone = '+08:00'", "use": "prepare",
                               "note": "准备步骤：建立写入与首次回读所用的会话时区，不构成支持证据"},
                              {"step": "s03", "expect_phase": "write",
                               "sql_contains": "INSERT INTO t VALUES"},
                              {"step": "s04", "expect_phase": "read",
                               "sql_contains": "SELECT b FROM t", "criterion_keys": ["rows"]},
                              {"step": "s05", "expect_phase": "write",
                               "sql_contains": "SET SESSION time_zone = '+00:00'"},
                              {"step": "s06", "expect_phase": "read",
                               "sql_contains": "SELECT b FROM t", "criterion_keys": ["rows"]}],
                          "note": "写入成功（s03）；+08:00 下回读行断言为 2020-01-01 10:00:00（s04）；"
                                  "改会话时区（s05）后同一行回读行断言为 2020-01-01 02:00:00（s06）"}],
            "criterion": "MySQL 8.0 手册 13.2.2 The DATE, DATETIME, and TIMESTAMP Types："
                         "TIMESTAMP 值在写入时由会话 time_zone 换算、检索时再换算回当前会话 time_zone；"
                         "步骤 s04 与 s06 的行断言直接验证两次回读的差异。",
            "notes": ["收窄：不写「按 UTC 存储」。本用例只观察到同一行在两个会话时区下回读值相差 8 小时，"
                      "没有直接观察存储表示；UTC 存储是手册规则与该差值的一致解释，不是被引用步骤的断言。",
                      "反例与边界：未测夏令时命名时区、未测写入与回读使用不同会话时区之外的组合。"]})
    return {
        "package": package,
        "type": {
            "name": name, "category": "datetime", "aliases": [name],
            "storage_bytes": {"value": storage, "source": "manual"},
            "range": {"min": min_value, "max": max_value, "source": "manual"},
            "parameters": [{"name": "fsp", "meaning": "小数秒位数", "valid": [0, 6], "default": 0}],
            "modifiers": ["NOT NULL", "DEFAULT", "ON UPDATE CURRENT_TIMESTAMP"],
            "charset_applicable": False, "readback_expr": "b", "value_unit": "none",
            "notes": list(notes), "sources": MANUAL,
        },
        "declarations": decls, "value_samples": values, "compare_samples": compare,
        "convert_samples": [], "special": list(special), "claims": claims,
        "notes": f"{name}：{storage} 字节，{min_value}..{max_value}。",
    }


def timestamp_special():
    return [{
        "slug": "timezone-conversion",
        "declaration": "TIMESTAMP",
        "note": "TIMESTAMP 按 UTC 存储并按会话时区转换",
        "steps": [
            {"sql": "CREATE TABLE t (b TIMESTAMP) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             "expected": {}, "phase": "define"},
            {"sql": "SET SESSION time_zone = '+08:00'", "expected": {}, "phase": "write"},
            {"sql": "INSERT INTO t VALUES ('2020-01-01 10:00:00')", "expected": {}, "phase": "write"},
            {"sql": "SELECT b FROM t",
             "expected": {"rows": [[{"kind": "datetime", "value": "2020-01-01 10:00:00"}]]},
             "phase": "read", "basis": "会话时区 +08:00 下回读为写入的本地时间"},
            {"sql": "SET SESSION time_zone = '+00:00'", "expected": {}, "phase": "write"},
            {"sql": "SELECT b FROM t",
             "expected": {"rows": [[{"kind": "datetime", "value": "2020-01-01 02:00:00"}]]},
             "phase": "read", "basis": "TIMESTAMP 按 UTC 存储：+08:00 的 10:00 对应 UTC 02:00"},
        ],
    }]


def year_spec():
    package = "T-type-year"
    decls = [
        {"slug": "bare", "sql": "YEAR", "outcome": "accept",
         "metadata": {"data_type": "year", "column_type": "year"}, "basis": "手册：默认 YEAR(4)"},
        {"slug": "y4", "sql": "YEAR(4)", "outcome": "accept",
         "metadata": {"data_type": "year", "column_type": "year"}},
        {"slug": "y2", "sql": "YEAR(2)", "outcome": "reject", "error_class": "year_display_width", "basis": "8.0 不支持 YEAR(2)"},
        {"slug": "not-null", "sql": "YEAR NOT NULL", "outcome": "accept",
         "metadata": {"data_type": "year", "is_nullable": "NO"}},
    ]
    values = [
        {"slug": "min", "literal": "1901", "mode": "strict", "outcome": "accept",
         "readback": 1901, "readback_kind": "int", "boundary": True, "basis": "手册：YEAR 下界"},
        {"slug": "max", "literal": "2155", "mode": "strict", "outcome": "accept",
         "readback": 2155, "readback_kind": "int", "boundary": True},
        {"slug": "below-min", "literal": "1900", "mode": "strict", "outcome": "reject", "error_class": "out_of_range",
         "errno": 1264, "boundary": True},
        {"slug": "above-max", "literal": "2156", "mode": "strict", "outcome": "reject", "error_class": "out_of_range",
         "errno": 1264, "boundary": True},
        {"slug": "zero", "literal": "0", "mode": "strict", "outcome": "accept",
         "readback": 0, "readback_kind": "int", "boundary": True, "basis": "YEAR 允许 0000"},
        {"slug": "text", "literal": "'2020'", "mode": "strict", "outcome": "accept",
         "readback": 2020, "readback_kind": "int"},
        {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
         "readback": None, "readback_kind": "null", "boundary": True},
        {"slug": "decimal-input", "literal": "2020.5", "mode": "strict", "outcome": "either",
         "basis": "小数写入 YEAR 的行为按观察记录"},
        {"slug": "two-digit-text", "literal": "'20'", "mode": "strict", "outcome": "either",
         "boundary": True, "basis": "两位年份文本的解释按观察记录"},
    ]
    compare = [{
        "slug": "order-year", "declaration": "YEAR",
        "literals": ["NULL", "2155", "1901", "0"],
        "sql": "SELECT id FROM t ORDER BY b, id",
        "expect_rows": [[1], [4], [3], [2]],
        "basis": "升序：NULL 最前，0 小于 1901",
    }]
    def ev(levels, steps, note):
        """步骤级证据条目：按取值因子选中用例，再绑定具体步骤。"""
        return {"select": {"scenario": "value-boundary",
                           "factors_in": {f"fac.{package}.value":
                                          [f"lvl.{package}.value.{lv}" for lv in levels]}},
                "steps": steps, "note": note}

    write_ok = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES"}
    read_rows = {"step": "s03", "expect_phase": "read", "sql_contains": "FROM t",
                 "criterion_keys": ["rows"]}

    claims = [
        {"slug": "declaration-forms",
         "statement": "YEAR 在 8.0.22 上可声明为 YEAR 与 YEAR(4)：建表都被接受，"
                      "information_schema 中 DATA_TYPE 与 COLUMN_TYPE 均为 year；"
                      "YEAR(2) 被拒绝。",
         "conditions": {"type": "YEAR", "declarations": "YEAR / YEAR(4) / YEAR(2)",
                        "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [decl_ev(package, ["bare", "y4"], [DEFINE_OK, META_ROWS],
                              "YEAR 与 YEAR(4) 的建表被接受（s01）；元数据查询 s02 的行断言验证 "
                              "DATA_TYPE / COLUMN_TYPE"),
                      decl_ev(package, ["y2"], [DEFINE_REJECT],
                              "YEAR(2) 的建表被拒绝（s01 的 error_class 判据）")],
         "criterion": "MySQL 8.0 手册 13.2.4 The YEAR Type：8.0 不支持 YEAR(2)；"
                      "步骤 s02 的行断言直接验证元数据，被拒绝的声明由 s01 的 error_class 判据验证。"},
        {"slug": "range",
         "statement": "YEAR 的手册下界 1901 与上界 2155 均可写入，并原样回读为同样的整数。",
         "conditions": {"type": "YEAR", "declaration": "YEAR（可空）", "sql_mode": "strict",
                        "inputs": "1901 / 2155"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["min", "max"], [write_ok, read_rows],
                         "边界值写入成功（s02）并按原值回读（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.2.4 The YEAR Type：YEAR 的范围为 1901..2155；"
                      "步骤 s03 的行断言直接验证“写入值 == 回读值”。"},
        {"slug": "zero-year",
         "statement": "YEAR 接受 0（对应 0000）：写入 0 回读为 0。",
         "conditions": {"type": "YEAR", "declaration": "YEAR（可空）", "sql_mode": "strict",
                        "input": "0"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["zero"], [write_ok, read_rows],
                         "写入成功（s02），回读为 0（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.2.4 The YEAR Type：YEAR 允许 0000；"
                      "步骤 s03 的行断言直接验证回读值。"},
        {"slug": "out-of-range-strict",
         "statement": "向 YEAR 写入越界值 1900 与 2156，在严格模式下被拒绝并报 1264。",
         "conditions": {"type": "YEAR", "declaration": "YEAR（可空）",
                        "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                    "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
                        "inputs": "1900 / 2156"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["below-min", "above-max"],
                         [{"step": "s02", "expect_phase": "write",
                           "sql_contains": "INSERT INTO t VALUES", "actual_errno": 1264}],
                         "越界年份写入在严格模式被拒绝，错误号 1264")],
         "criterion": "MySQL 8.0 手册 13.2.4 The YEAR Type（范围）与 5.1.11 Server SQL Modes："
                      "严格模式下越界值报 1264。"},
        {"slug": "two-digit-observed",
         "statement": "两位年份文本与小数写入 YEAR 的行为已实测记录，本库未给出独立判据。",
         "conditions": {"type": "YEAR"},
         "status": "observed", "independent_criterion": False,
         "select": {"scenario": "value-boundary"},
         "criterion": "两位年份的解释规则没有独立依据。"},
        # ---- fix-03 任务 21/22：补挂 unlinked.tsv 的 NOT NULL 声明与排序用例 ----
        not_null_claim(package, "YEAR", "year"),
        {"slug": "null-order",
         "statement": "YEAR 列升序排序（ORDER BY b, id）时 NULL 排在最前，"
                      "其余按数值升序排列（0 < 1901 < 2155），返回 id 1、4、3、2。",
         "conditions": {"type": "YEAR", "declaration": "YEAR（可空）", "order": "ORDER BY b, id",
                        "sql_mode": "instance-default", "inputs": "NULL / 2155 / 1901 / 0"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "compare"},
         "evidence": [cmp_ev(package, ["order-year"], [CMP_WRITE, ORDER_ROWS],
                             "四行写入成功（s02）；排序查询 s03 的行断言给出 id 顺序 [1,4,3,2]")],
         "criterion": "MySQL 8.0 手册 Working with NULL Values（ORDER BY ... ASC 时 NULL 排在最前）"
                      "与 13.2.4 The YEAR Type（YEAR 按数值比较，0 对应 0000）；"
                      "步骤 s03 的行断言直接验证排序结果。",
         "notes": ["只覆盖升序与这四个输入；未测 DESC，也未测相同值的多行次序。",
                   "反例：同包 out-of-range-strict 显示 1900 与 2156 在严格模式的实测结果已由该用例另行记录。"]},
    ]
    return {
        "package": package,
        "type": {
            "name": "YEAR", "category": "datetime", "aliases": ["YEAR"],
            "storage_bytes": {"value": 1, "source": "manual"},
            "range": {"min": 1901, "max": 2155, "extra": "0000", "source": "manual"},
            "parameters": [{"name": "M", "meaning": "位数（仅 4）", "valid": [4], "default": 4}],
            "modifiers": ["NOT NULL", "DEFAULT"], "charset_applicable": False,
            "readback_expr": "b", "value_unit": "none",
            "notes": ["8.0 不支持 YEAR(2)"], "sources": MANUAL,
        },
        "declarations": decls, "value_samples": values, "compare_samples": compare,
        "convert_samples": [], "special": [], "claims": claims,
        "notes": "YEAR：1 字节，1901..2155 与 0000。",
    }


SPECS = [
    date_spec(),
    time_spec(),
    datetime_spec("DATETIME", "T-type-datetime", "5 + fsp",
                  "1000-01-01 00:00:00", "9999-12-31 23:59:59.999999",
                  "0999-12-31 23:59:59", "10000-01-01 00:00:00",
                  notes=["不接受时区转换，按字面值存储"]),
    datetime_spec("TIMESTAMP", "T-type-timestamp", "4 + fsp",
                  "1970-01-01 00:00:01", "2038-01-19 03:14:07",
                  "1970-01-01 00:00:00", "2038-01-19 03:14:08",
                  special=timestamp_special(), lower_bound_enforced=True,
                  notes=["按 UTC 存储，读写按会话 time_zone 转换"]),
    year_spec(),
]
