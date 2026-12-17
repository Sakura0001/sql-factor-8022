"""ENUM 与 SET。"""

MANUAL_ENUM = [{"type": "manual", "url": "https://dev.mysql.com/doc/refman/8.0/en/enum.html",
                "note": "最多 65535 个成员；按成员序号存储与排序；非法值在严格模式报错"}]
MANUAL_SET = [{"type": "manual", "url": "https://dev.mysql.com/doc/refman/8.0/en/set.html",
               "note": "最多 64 个成员；按位图存储；值按定义顺序归一化"}]


# 声明 / 比较 / special 场景的步骤绑定（ENUM 与 SET 共用）：除序号外再约束阶段、
# SQL 特征与判据键，步骤编号漂移或判据缺失时宁可降级也不绑错步骤
DEFINE_OK = {"step": "s01", "expect_phase": "define", "sql_contains": "CREATE TABLE t (b "}
META_ROWS = {"step": "s02", "expect_phase": "observe",
             "sql_contains": "information_schema.COLUMNS", "criterion_keys": ["rows"]}
DEFINE_REJECT = {"step": "s01", "expect_phase": "define",
                 "sql_contains": "CREATE TABLE t (b ", "criterion_keys": ["error_class"]}
WRITE_OK = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES"}
WRITE_WARN = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES",
              "criterion_keys": ["warning_subset"]}
WRITE_REJECT = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES",
                "actual_errno": 1265}
READ_ROWS = {"step": "s03", "expect_phase": "read", "sql_contains": "FROM t",
             "criterion_keys": ["rows"]}
READ_EMPTY = {"step": "s03", "expect_phase": "read", "sql_contains": "FROM t",
              "criterion_keys": ["rows_count"]}
ORDER_ROWS = {"step": "s03", "expect_phase": "read", "sql_contains": "ORDER BY b, id",
              "criterion_keys": ["rows"]}
ENUM_INDEX_READ = {"step": "s03", "expect_phase": "read",
                   "sql_contains": "CAST(b + 0 AS UNSIGNED)", "criterion_keys": ["rows"]}
SET_BITMASK_READ = {"step": "s03", "expect_phase": "read", "sql_contains": "FIND_IN_SET('a', b)",
                    "criterion_keys": ["rows"]}
SET_ORDER_ROWS = {"step": "s03", "expect_phase": "read", "sql_contains": "ORDER BY b + 0, id",
                  "criterion_keys": ["rows"]}


def decl_ev(package, levels, steps, note):
    """声明场景的步骤级证据条目：按声明形式因子选中用例（只引用 define/observe 步骤）。"""
    return {"select": {"scenario": "declaration",
                       "factors_in": {f"fac.{package}.declaration":
                                      [f"lvl.{package}.declaration.{lv}" for lv in levels]}},
            "steps": steps, "note": note}


def value_ev(package, levels, steps, note):
    """value-boundary 场景的步骤级证据条目：按取值因子选中用例。"""
    return {"select": {"scenario": "value-boundary",
                       "factors_in": {f"fac.{package}.value":
                                      [f"lvl.{package}.value.{lv}" for lv in levels]}},
            "steps": steps, "note": note}


def cmp_ev(package, levels, steps, note):
    """compare 场景的步骤级证据条目：按比较因子选中用例。"""
    return {"select": {"scenario": "compare",
                       "factors_in": {f"fac.{package}.compare":
                                      [f"lvl.{package}.compare.{lv}" for lv in levels]}},
            "steps": steps, "note": note}


def special_ev(package, slug, steps, note):
    """special-<slug> 场景的步骤级证据条目。"""
    return {"select": {"scenario": f"special-{slug}",
                       "factors": {f"fac.{package}.special": f"lvl.{package}.special.{slug}"}},
            "steps": steps, "note": note}


def enum_spec():
    package = "T-type-enum"
    decls = [
        {"slug": "two-members", "sql": "ENUM('a','b')", "outcome": "accept",
         "metadata": {"data_type": "enum", "column_type": "enum('a','b')", "charset": "utf8mb4"},
         "basis": "手册：ENUM 成员列表"},
        {"slug": "single-member", "sql": "ENUM('a')", "outcome": "accept",
         "metadata": {"data_type": "enum", "column_type": "enum('a')"}},
        {"slug": "charset-latin1", "sql": "ENUM('a','b') CHARACTER SET latin1", "outcome": "accept",
         "metadata": {"data_type": "enum", "charset": "latin1"}},
        {"slug": "empty-members", "sql": "ENUM()", "outcome": "reject", "error_class": "syntax", "basis": "成员列表不能为空"},
        {"slug": "not-null", "sql": "ENUM('a','b') NOT NULL", "outcome": "accept",
         "metadata": {"data_type": "enum", "is_nullable": "NO"}},
    ]
    values = [
        {"slug": "member-a", "literal": "'a'", "mode": "strict", "outcome": "accept",
         "readback": "a", "readback_kind": "str"},
        {"slug": "member-b", "literal": "'b'", "mode": "strict", "outcome": "accept",
         "readback": "b", "readback_kind": "str"},
        {"slug": "invalid-strict", "literal": "'c'", "mode": "strict", "outcome": "reject", "error_class": "data_truncated",
         "errno": 1265, "boundary": True, "basis": "严格模式非法成员报 1265"},
        {"slug": "invalid-loose", "literal": "'c'", "mode": "loose", "outcome": "accept",
         "warnings": [1265], "readback": "", "readback_kind": "str", "boundary": True,
         "basis": "非严格模式写入空串并告警"},
        {"slug": "index-1", "literal": "1", "mode": "strict", "outcome": "accept",
         "readback": "a", "readback_kind": "str", "basis": "序号 1 对应第一个成员"},
        {"slug": "index-2", "literal": "2", "mode": "strict", "outcome": "accept",
         "readback": "b", "readback_kind": "str"},
        {"slug": "index-0-strict", "literal": "0", "mode": "strict", "outcome": "reject", "error_class": "data_truncated",
         "errno": 1265, "boundary": True, "basis": "序号 0 为非法值"},
        {"slug": "empty-string-strict", "literal": "''", "mode": "strict", "outcome": "reject", "error_class": "data_truncated",
         "errno": 1265, "boundary": True, "basis": "空串是非法成员"},
        {"slug": "case-variant", "literal": "'A'", "mode": "strict", "outcome": "accept",
         "readback": "a", "readback_kind": "str",
         "basis": "默认排序规则大小写不敏感，匹配成员 a 并回读规范值"},
        {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
         "readback": None, "readback_kind": "null", "boundary": True},
    ]
    compare = [{
        "slug": "order-by-index", "declaration": "ENUM('b','a')",
        "literals": ["'a'", "'b'"],
        "sql": "SELECT id FROM t ORDER BY b, id",
        "expect_rows": [[2], [1]],
        "basis": "ENUM 按成员序号排序：'b' 是第 1 个成员，'a' 是第 2 个",
    }]
    special = [{
        "slug": "index-value",
        "declaration": "ENUM('a','b')",
        "note": "ENUM 的数值序号",
        "steps": [
            {"sql": "CREATE TABLE t (b ENUM('a','b')) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             "expected": {}, "phase": "define"},
            {"sql": "INSERT INTO t VALUES ('a'), ('b')", "expected": {}, "phase": "write"},
            {"sql": "SELECT b + 0, CAST(b + 0 AS UNSIGNED) FROM t ORDER BY b + 0",
             "expected": {"rows": [[{"kind": "float", "value": 1.0}, {"kind": "int", "value": 1}],
                                   [{"kind": "float", "value": 2.0}, {"kind": "int", "value": 2}]]},
             "phase": "read",
             "basis": "ENUM 参与数值运算时取成员序号；b+0 的结果类型为浮点，CAST 后为整数"},
        ],
    }]
    claims = [
        {"slug": "declaration-forms",
         "statement": "ENUM 在 8.0.22 上可声明为成员列表形式：ENUM('a','b') 与 ENUM('a') 的建表被接受，"
                      "information_schema 中 DATA_TYPE 为 enum、COLUMN_TYPE 保留成员列表"
                      "（enum('a','b')、enum('a')），ENUM('a','b') 的 CHARACTER_SET_NAME 为 utf8mb4；"
                      "带字符集的 ENUM('a','b') CHARACTER SET latin1 也被接受，"
                      "DATA_TYPE 为 enum、CHARACTER_SET_NAME 为 latin1；空成员列表 ENUM() 被拒绝。",
         "conditions": {"type": "ENUM",
                        "declarations": "ENUM('a','b') / ENUM('a') / ENUM('a','b') CHARACTER SET latin1 / ENUM()",
                        "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [decl_ev(package, ["two-members", "single-member", "charset-latin1"],
                              [DEFINE_OK, META_ROWS],
                              "三种被接受的声明：建表成功（s01）；元数据查询 s02 的行断言验证 "
                              "DATA_TYPE / COLUMN_TYPE / CHARACTER_SET_NAME"),
                      decl_ev(package, ["empty-members"], [DEFINE_REJECT],
                              "ENUM() 的建表被拒绝（s01 的 error_class 判据）")],
         "criterion": "MySQL 8.0 手册 13.3.5 The ENUM Type：ENUM 需要非空成员列表，"
                      "成员列表与字符集可显式指定；步骤 s02 的行断言直接验证元数据，"
                      "被拒绝的声明由 s01 的 error_class 判据验证。"},
        {"slug": "member-selection",
         "statement": "ENUM('a','b') 接受成员名与序号：写入 'a'、'b'、1、2 后回读分别为 a、b、a、b；"
                      "大小写变体 'A' 写入后回读为成员规范值 'a'。",
         "conditions": {"type": "ENUM('a','b')", "declaration": "ENUM('a','b')（可空）",
                        "sql_mode": "strict", "inputs": "'a' / 'b' / 1 / 2 / 'A'", "readback": "b"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [value_ev(package, ["member-a", "member-b", "index-1", "index-2", "case-variant"],
                               [WRITE_OK, READ_ROWS],
                               "五种写法写入成功（s02），回读为成员规范值（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.3.5 The ENUM Type：成员名与成员序号都可用于写入，"
                      "枚举值按成员定义保存；步骤 s03 的行断言直接验证回读值。",
         "notes": ["'A' 回读为 'a' 的事实由 s03 的行断言验证；"
                   "“归因于列排序规则大小写不敏感”没有步骤断言，本结论不作此归因。"]},
        {"slug": "invalid-value",
         "statement": "ENUM('a','b') 的非法值在严格模式下被拒绝并报 1265：写入 'c'、序号 0 与空串 '' "
                      "均报 1265，且被拒绝后表中不产生行；"
                      "在非严格模式（sql_mode=NO_ENGINE_SUBSTITUTION）下写入 'c'："
                      "语句成功并产生 1265 警告，列中保存的是空串。",
         "conditions": {"type": "ENUM('a','b')", "declaration": "ENUM('a','b')（可空）",
                        "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                    "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION"
                                    "（严格）/ NO_ENGINE_SUBSTITUTION（非严格）",
                        "inputs": "'c' / 0 / ''", "readback": "b"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [value_ev(package, ["invalid-strict", "index-0-strict", "empty-string-strict"],
                               [WRITE_REJECT, READ_EMPTY],
                               "严格模式下三种非法值写入被拒绝，错误号 1265（s02）；"
                               "回查表为空（s03 rows_count=0）"),
                      value_ev(package, ["invalid-loose"], [WRITE_WARN, READ_ROWS],
                               "非严格模式写入成功并带 1265 警告（s02），回读为空串（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.3.5 The ENUM Type 与 5.1.11 Server SQL Modes："
                      "非法 ENUM 值在严格模式报 ER_TRUNCATED_WRONG_VALUE（1265），"
                      "非严格模式置空串并告警；s02 与 s03 的判据共同验证。"},
        {"slug": "order-by-index",
         "statement": "ENUM('b','a') 按成员序号排序：ORDER BY b, id 时 'b'（第 1 个成员）排在 "
                      "'a'（第 2 个成员）之前，与字典序相反。",
         "conditions": {"type": "ENUM('b','a')", "declaration": "ENUM('b','a')（可空）",
                        "order": "ORDER BY b, id", "inputs": "'a' / 'b'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "compare"},
         "evidence": [cmp_ev(package, ["order-by-index"], [WRITE_OK, ORDER_ROWS],
                             "两行写入成功（s02）；排序查询 s03 的行断言给出 id 顺序 [2,1]，"
                             "即成员 'b'（id=1）排在成员 'a'（id=2）之前")],
         "criterion": "MySQL 8.0 手册 13.3.5 The ENUM Type：ENUM 按成员序号排序；"
                      "步骤 s03 的行断言直接验证排序结果。"},
        {"slug": "numeric-index",
         "statement": "ENUM 参与数值运算时取成员序号（'a'→1、'b'→2）；b+0 的结果类型为浮点，"
                      "CAST(b+0 AS UNSIGNED) 为整数。",
         "conditions": {"type": "ENUM('a','b')", "declaration": "ENUM('a','b')（可空）",
                        "inputs": "'a' / 'b'",
                        "sql": "SELECT b + 0, CAST(b + 0 AS UNSIGNED) FROM t ORDER BY b + 0"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "special-index-value"},
         "evidence": [special_ev(package, "index-value", [WRITE_OK, ENUM_INDEX_READ],
                                 "两行写入成功（s02）；s03 的行断言验证 b+0 为浮点 1.0 / 2.0、"
                                 "CAST(b + 0 AS UNSIGNED) 为整数 1 / 2")],
         "criterion": "MySQL 8.0 手册 13.3.5 The ENUM Type：ENUM 的数值形式为成员序号；"
                      "步骤 s03 的行断言（单元格类型 float / int）直接验证取值与结果类型。"},
        # ---- fix-03 任务 21/22：补挂 unlinked.tsv 的 NOT NULL 声明用例 ----
        {"slug": "not-null-declaration",
         "statement": "ENUM('a','b') NOT NULL 的声明在 8.0.22 上被接受："
                      "information_schema.COLUMNS 中 DATA_TYPE 为 enum、IS_NULLABLE 为 NO。",
         "conditions": {"type": "ENUM('a','b') NOT NULL", "engine": "InnoDB ROW_FORMAT=DYNAMIC",
                        "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [decl_ev(package, ["not-null"], [DEFINE_OK, META_ROWS],
                              "NOT NULL 声明的建表被接受（s01）；元数据查询 s02 的行断言验证 "
                              "DATA_TYPE 与 IS_NULLABLE")],
         "criterion": "MySQL 8.0 手册 13.3.5 The ENUM Type 与 15.1.20 CREATE TABLE"
                      "（NOT NULL 列的 IS_NULLABLE 为 NO）；步骤 s02 的行断言直接验证元数据。",
         "notes": ["只断言 DATA_TYPE 与 IS_NULLABLE：s02 判据中 COLUMN_TYPE 为 any、"
                   "s03（SHOW CREATE TABLE）没有判据，因此不写 COLUMN_TYPE 的具体形式。",
                   "反例：同包 declaration-forms 显示空成员列表 ENUM() 的实测结果已由该用例另行记录。"]},
    ]
    return {
        "package": package,
        "type": {
            "name": "ENUM", "category": "enum", "aliases": ["ENUM"],
            "default_declaration": "ENUM('a','b')",
            "storage_bytes": {"value": "1 字节（≤255 成员）或 2 字节", "source": "manual"},
            "range": {"rule": "最多 65535 个成员", "source": "manual"},
            "parameters": [{"name": "members", "meaning": "成员列表", "valid": [1, 65535],
                            "default": None}],
            "modifiers": ["CHARACTER SET", "COLLATE", "NOT NULL", "DEFAULT"],
            "charset_applicable": True, "readback_expr": "b", "value_unit": "none",
            "notes": ["按成员序号存储与排序", "非法值在非严格模式写入空串"],
            "sources": MANUAL_ENUM,
        },
        "declarations": decls, "value_samples": values, "compare_samples": compare,
        "convert_samples": [], "special": special, "claims": claims,
        "notes": "ENUM：枚举，最多 65535 个成员。",
    }


def set_spec():
    package = "T-type-set"
    decls = [
        {"slug": "two-members", "sql": "SET('a','b')", "outcome": "accept",
         "metadata": {"data_type": "set", "column_type": "set('a','b')", "charset": "utf8mb4"}},
        {"slug": "three-members", "sql": "SET('a','b','c')", "outcome": "accept",
         "metadata": {"data_type": "set", "column_type": "set('a','b','c')"}},
        {"slug": "charset-latin1", "sql": "SET('a','b') CHARACTER SET latin1", "outcome": "accept",
         "metadata": {"data_type": "set", "charset": "latin1"}},
        {"slug": "empty-members", "sql": "SET()", "outcome": "reject", "error_class": "syntax", "basis": "成员列表不能为空"},
        {"slug": "not-null", "sql": "SET('a','b') NOT NULL", "outcome": "accept",
         "metadata": {"data_type": "set", "is_nullable": "NO"}},
    ]
    values = [
        {"slug": "single", "literal": "'a'", "mode": "strict", "outcome": "accept",
         "readback": "a", "readback_kind": "str"},
        {"slug": "two-in-order", "literal": "'a,b'", "mode": "strict", "outcome": "accept",
         "readback": "a,b", "readback_kind": "str"},
        {"slug": "two-reversed", "literal": "'b,a'", "mode": "strict", "outcome": "accept",
         "readback": "a,b", "readback_kind": "str",
         "basis": "手册：SET 值按成员定义顺序归一化"},
        {"slug": "duplicate", "literal": "'a,a'", "mode": "strict", "outcome": "accept",
         "readback": "a", "readback_kind": "str", "basis": "重复成员只保留一次"},
        {"slug": "empty-set", "literal": "''", "mode": "strict", "outcome": "accept",
         "readback": "", "readback_kind": "str", "boundary": True,
         "basis": "空串是合法的空集合"},
        {"slug": "invalid-strict", "literal": "'x'", "mode": "strict", "outcome": "reject", "error_class": "data_truncated",
         "errno": 1265, "boundary": True},
        {"slug": "invalid-loose", "literal": "'x'", "mode": "loose", "outcome": "either",
         "boundary": True, "basis": "非严格模式非法成员的处理按观察记录"},
        {"slug": "bitmask", "literal": "3", "mode": "strict", "outcome": "accept",
         "readback": "a,b", "readback_kind": "str", "basis": "数值按位图解释：3 = a|b"},
        {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
         "readback": None, "readback_kind": "null", "boundary": True},
    ]
    compare = [{
        "slug": "order-by-bitmask", "declaration": "SET('a','b')",
        "literals": ["'a,b'", "'a'", "''"],
        "sql": "SELECT id FROM t ORDER BY b + 0, id",
        "expect_rows": [[3], [2], [1]],
        "basis": "SET 按位图数值排序：空集 0 < a(1) < a,b(3)",
    }]
    special = [{
        "slug": "bitmask-and-find-in-set",
        "declaration": "SET('a','b')",
        "note": "SET 的位图与 FIND_IN_SET",
        "steps": [
            {"sql": "CREATE TABLE t (b SET('a','b')) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             "expected": {}, "phase": "define"},
            {"sql": "INSERT INTO t VALUES ('a,b'), ('a')", "expected": {}, "phase": "write"},
            {"sql": "SELECT b + 0, CAST(b + 0 AS UNSIGNED), FIND_IN_SET('a', b) FROM t ORDER BY b + 0",
             "expected": {"rows": [[{"kind": "float", "value": 1.0}, {"kind": "int", "value": 1},
                                    {"kind": "int", "value": 1}],
                                   [{"kind": "float", "value": 3.0}, {"kind": "int", "value": 3},
                                    {"kind": "int", "value": 1}]]},
             "phase": "read",
             "basis": "位图：a=1、b=2；b+0 为浮点，CAST 后为整数；FIND_IN_SET 返回成员位置"},
        ],
    }]
    def set_ev(levels, steps, note):
        """步骤级证据条目：按取值因子选中用例，再绑定具体步骤。"""
        return {"select": {"scenario": "value-boundary",
                           "factors_in": {f"fac.{package}.value":
                                          [f"lvl.{package}.value.{lv}" for lv in levels]}},
                "steps": steps, "note": note}

    set_write = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES"}
    set_read = {"step": "s03", "expect_phase": "read", "sql_contains": "FROM t",
                "criterion_keys": ["rows"]}

    claims = [
        {"slug": "declaration-forms",
         "statement": "SET 在 8.0.22 上可声明为成员列表形式：SET('a','b') 与 SET('a','b','c') 的建表被接受，"
                      "information_schema 中 DATA_TYPE 为 set、COLUMN_TYPE 保留成员列表"
                      "（set('a','b')、set('a','b','c')），SET('a','b') 的 CHARACTER_SET_NAME 为 utf8mb4；"
                      "带字符集的 SET('a','b') CHARACTER SET latin1 也被接受，"
                      "DATA_TYPE 为 set、CHARACTER_SET_NAME 为 latin1；空成员列表 SET() 被拒绝。",
         "conditions": {"type": "SET",
                        "declarations": "SET('a','b') / SET('a','b','c') / SET('a','b') CHARACTER SET latin1 / SET()",
                        "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [decl_ev(package, ["two-members", "three-members", "charset-latin1"],
                              [DEFINE_OK, META_ROWS],
                              "三种被接受的声明：建表成功（s01）；元数据查询 s02 的行断言验证 "
                              "DATA_TYPE / COLUMN_TYPE / CHARACTER_SET_NAME"),
                      decl_ev(package, ["empty-members"], [DEFINE_REJECT],
                              "SET() 的建表被拒绝（s01 的 error_class 判据）")],
         "criterion": "MySQL 8.0 手册 13.3.6 The SET Type：SET 需要非空成员列表，"
                      "成员列表与字符集可显式指定；步骤 s02 的行断言直接验证元数据，"
                      "被拒绝的声明由 s01 的 error_class 判据验证。"},
        {"slug": "normalization",
         "statement": "SET('a','b') 的成员按定义顺序输出并去重：写入 'a,b' 与 'b,a' 均回读为 'a,b'，"
                      "写入重复成员 'a,a' 回读为 'a'。",
         "conditions": {"type": "SET('a','b')", "declaration": "SET('a','b')（可空）",
                        "sql_mode": "strict", "inputs": "'a,b' / 'b,a' / 'a,a'", "readback": "b"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [set_ev(["two-in-order", "two-reversed", "duplicate"], [set_write, set_read],
                             "三种写法写入成功（s02），回读按成员定义顺序归一化并去重（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.3.6 The SET Type：SET 值按成员定义顺序存储与输出，"
                      "重复成员只保留一份；步骤 s03 的行断言直接验证回读值。"},
        {"slug": "empty-set",
         "statement": "SET('a','b') 接受空串 '' 作为空集合：写入 '' 回读为 ''。",
         "conditions": {"type": "SET('a','b')", "declaration": "SET('a','b')（可空）",
                        "sql_mode": "strict", "input": "''", "readback": "b"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [set_ev(["empty-set"], [set_write, set_read],
                             "空串写入成功（s02），回读为空串（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.3.6 The SET Type：空串是合法的空集合；"
                      "步骤 s03 的行断言直接验证回读值。"},
        {"slug": "numeric-bitmask-input",
         "statement": "SET('a','b') 按位图解释数值输入：写入 3 回读为 'a,b'。",
         "conditions": {"type": "SET('a','b')", "declaration": "SET('a','b')（可空）",
                        "sql_mode": "strict", "input": "3", "readback": "b"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [set_ev(["bitmask"], [set_write, set_read],
                             "数值 3 写入成功（s02），回读为 'a,b'（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 13.3.6 The SET Type：SET 以位图存储，"
                      "第 i 个成员对应第 i 位；3 的位图为 11，对应 'a,b'；"
                      "步骤 s03 的行断言直接验证回读值。"},
        {"slug": "invalid-value",
         "statement": "向 SET('a','b') 写入非法成员 'x'，在严格模式下被拒绝并报 1265。",
         "conditions": {"type": "SET('a','b')", "declaration": "SET('a','b')（可空）",
                        "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                    "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
                        "input": "'x'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [set_ev(["invalid-strict"],
                             [{"step": "s02", "expect_phase": "write",
                               "sql_contains": "INSERT INTO t VALUES", "actual_errno": 1265}],
                             "非法成员写入在严格模式被拒绝，错误号 1265")],
         "criterion": "MySQL 8.0 手册 13.3.6 The SET Type 与 5.1.11 Server SQL Modes："
                      "严格模式下非法 SET 值报 ER_TRUNCATED_WRONG_VALUE（1265）。"},
        {"slug": "bitmask",
         "statement": "SET 参与数值运算时取位图值（'a'→1、'a,b'→3），b+0 为浮点、CAST 后为整数；"
                      "FIND_IN_SET('a', b) 返回成员位置 1。",
         "conditions": {"type": "SET('a','b')", "declaration": "SET('a','b')（可空）",
                        "inputs": "'a,b' / 'a'",
                        "sql": "SELECT b + 0, CAST(b + 0 AS UNSIGNED), FIND_IN_SET('a', b) "
                               "FROM t ORDER BY b + 0"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "special-bitmask-and-find-in-set"},
         "evidence": [special_ev(package, "bitmask-and-find-in-set", [WRITE_OK, SET_BITMASK_READ],
                                 "两行写入成功（s02）；s03 的行断言验证 b+0 为浮点 1.0 / 3.0、"
                                 "CAST(b + 0 AS UNSIGNED) 为整数 1 / 3、FIND_IN_SET('a', b) 为 1")],
         "criterion": "MySQL 8.0 手册 13.3.6 The SET Type：SET 按位图存储，成员序号对应位；"
                      "步骤 s03 的行断言（单元格类型 float / int）直接验证取值与结果类型。"},
        # ---- fix-03 任务 21/22：补挂 unlinked.tsv 的 NOT NULL 声明、单成员取值与位图排序用例 ----
        {"slug": "not-null-declaration",
         "statement": "SET('a','b') NOT NULL 的声明在 8.0.22 上被接受："
                      "information_schema.COLUMNS 中 DATA_TYPE 为 set、IS_NULLABLE 为 NO。",
         "conditions": {"type": "SET('a','b') NOT NULL", "engine": "InnoDB ROW_FORMAT=DYNAMIC",
                        "sql_mode": "instance-default"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [decl_ev(package, ["not-null"], [DEFINE_OK, META_ROWS],
                              "NOT NULL 声明的建表被接受（s01）；元数据查询 s02 的行断言验证 "
                              "DATA_TYPE 与 IS_NULLABLE")],
         "criterion": "MySQL 8.0 手册 13.3.6 The SET Type 与 15.1.20 CREATE TABLE"
                      "（NOT NULL 列的 IS_NULLABLE 为 NO）；步骤 s02 的行断言直接验证元数据。",
         "notes": ["只断言 DATA_TYPE 与 IS_NULLABLE：s02 判据中 COLUMN_TYPE 为 any、"
                   "s03（SHOW CREATE TABLE）没有判据，因此不写 COLUMN_TYPE 的具体形式。",
                   "反例：同包 declaration-forms 显示空成员列表 SET() 的实测结果已由该用例另行记录。"]},
        {"slug": "single-member-roundtrip",
         "statement": "SET('a','b') 列在严格模式下写入单个成员 'a' 成功（语句未报错），回读为 'a'。",
         "conditions": {"type": "SET('a','b')", "declaration": "SET('a','b')（可空）",
                        "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                    "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
                        "input": "'a'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [set_ev(["single"], [set_write, set_read],
                             "写入 'a' 成功（s02，判据只验证语句未报错）；回读行断言为 'a'（s03）")],
         "criterion": "MySQL 8.0 手册 13.3.6 The SET Type：SET 值按成员定义顺序输出，"
                      "单个成员写入后检索不被改写；步骤 s03 的行断言直接验证回读值。",
         "notes": ["与同包 normalization 结论（'a,b' 与 'b,a' 归一化为 'a,b'、'a,a' 去重为 'a'）"
                   "命题不同：本结论只覆盖单个成员的写入与回读。",
                   "反例：同包 invalid-value 显示非法成员 'x' 在严格模式的实测结果已由该用例另行记录并报 1265。"]},
        {"slug": "order-by-bitmask",
         "statement": "SET('a','b') 列按位图值升序排序（ORDER BY b + 0, id）："
                      "'' < 'a' < 'a,b'，返回 id 3、2、1。",
         "conditions": {"type": "SET('a','b')", "declaration": "SET('a','b')（可空）",
                        "order": "ORDER BY b + 0, id", "sql_mode": "instance-default",
                        "inputs": "'a,b' / 'a' / ''"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "compare"},
         "evidence": [cmp_ev(package, ["order-by-bitmask"], [WRITE_OK, SET_ORDER_ROWS],
                             "三行写入成功（s02）；ORDER BY b + 0, id 的行断言给出 id 顺序 [3,2,1]")],
         "criterion": "MySQL 8.0 手册 13.3.6 The SET Type：SET 值在数值上下文取位图值，"
                      "按位图数值排序；步骤 s03 的行断言直接验证排序结果。",
         "notes": ["收窄：被引用步骤只断言 id 顺序，没有回读 b + 0 的具体数值；"
                   "「''=0、'a'=1、'a,b'=3」来自同包 bitmask 结论（已验证 b+0 为 1.0 与 3.0）"
                   "与手册位图规则，不是本结论步骤的断言。",
                   "只覆盖升序与这三个输入；未测 DESC，也未测相同位图值的多行次序。"]},
    ]
    return {
        "package": package,
        "type": {
            "name": "SET", "category": "set", "aliases": ["SET"],
            "default_declaration": "SET('a','b')",
            "storage_bytes": {"value": "1..8 字节（按成员数）", "source": "manual"},
            "range": {"rule": "最多 64 个成员", "source": "manual"},
            "parameters": [{"name": "members", "meaning": "成员列表", "valid": [1, 64], "default": None}],
            "modifiers": ["CHARACTER SET", "COLLATE", "NOT NULL", "DEFAULT"],
            "charset_applicable": True, "readback_expr": "b", "value_unit": "none",
            "notes": ["按位图存储", "值按成员定义顺序归一化"],
            "sources": MANUAL_SET,
        },
        "declarations": decls, "value_samples": values, "compare_samples": compare,
        "convert_samples": [], "special": special, "claims": claims,
        "notes": "SET：集合，最多 64 个成员。",
    }


SPECS = [enum_spec(), set_spec()]
