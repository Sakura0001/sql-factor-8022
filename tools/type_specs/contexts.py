"""类型在对象上下文中的适用性（生成列、索引、默认值、主键/自增、外键、分区、触发器、视图、临时表、例程参数、预处理绑定）。

期望来自手册规则；实测与期望不符时由发布流程降级为 conflict，不会被抹平。
"""

CATEGORY_DEFAULT_VALUE = {
    "numeric-integer": "1",
    "numeric-fixed": "1.5",
    "numeric-floating": "1.5",
    "numeric-bit": "b'1'",
    "datetime": "'2020-01-01 10:00:00'",
    "string-fixed": "'A'",
    "string-variable": "'A'",
    "binary-string": "'A'",
    "blob": "'A'",
    "text": "'A'",
    "enum": "'a'",
    "set": "'a'",
    "json": "'{\"a\":1}'",
    "spatial": "ST_GeomFromText('POINT(1 1)')",
    "synonym": "1",
}

# 手册规则：哪些上下文对哪些类别不适用
NO_DEFAULT_LITERAL = {"blob", "text", "json", "spatial"}
NO_PLAIN_INDEX = {"blob", "text", "json", "spatial"}
NO_PRIMARY_KEY = {"blob", "text", "json", "spatial"}
NO_FOREIGN_KEY = {"blob", "text", "json", "spatial"}
NO_PARTITION_KEY = {"blob", "text", "json", "spatial"}
AUTO_INCREMENT_OK = {"numeric-integer"}
AUTO_INCREMENT_FLOATING = {"numeric-floating"}
# 声明被拒绝时的错误类别（手册错误参考）
INDEX_PLAIN_CLASS = {"blob": "blob_key_without_length", "text": "blob_key_without_length",
                     "json": "json_key", "spatial": "spatial_not_null"}
INDEX_UNIQUE_CLASS = {"blob": "blob_key_without_length", "text": "blob_key_without_length",
                      "json": "json_key", "spatial": "spatial_unique"}
PRIMARY_KEY_CLASS = {"blob": "blob_key_without_length", "text": "blob_key_without_length",
                     "json": "json_key", "spatial": "spatial_unique"}
DEFAULT_LITERAL_CLASS = {"blob": "blob_default", "text": "blob_default", "json": "blob_default",
                         "spatial": "syntax"}
PREFIX_INDEX_OK = {"string-fixed", "string-variable", "binary-string", "blob", "text"}


def _foreign_key_steps(cat, decl):
    """受限类型的外键上下文：父表必须先建成，子表外键才是被测主体。

    实测（8.0.22，InnoDB DYNAMIC）：
    - BLOB/TEXT：父表用前缀索引可建；子表外键列需要可用索引，报 1170
      （BLOB/TEXT column used in key specification without a key length）。
    - JSON：父表不建索引可建；子表外键报 3152（JSON 列只能通过生成列索引）。
    - 空间类型：父表用非唯一 SPATIAL KEY 且列 NOT NULL 可建；子表外键列需要可用索引，
      可空列报 1252（SPATIAL 索引各部分必须 NOT NULL）。
    """
    if cat in ("blob", "text"):
        parent = (f"CREATE TABLE p (b {decl} NOT NULL, KEY k(b(10))) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC")
        child_expected = {"error_class": "blob_key_without_length"}
        basis = "手册：BLOB/TEXT 列用于键规范必须给出前缀长度，而外键列不能使用前缀索引"
    elif cat == "json":
        parent = f"CREATE TABLE p (b {decl} NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC"
        child_expected = {"error_class": "json_key"}
        basis = "手册：JSON 列只能通过生成列索引，不能直接作为外键列"
    else:  # spatial
        parent = (f"CREATE TABLE p (b {decl} NOT NULL, SPATIAL KEY k(b)) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC")
        child_expected = {"error_class": "spatial_not_null"}
        basis = "手册：空间索引各部分必须 NOT NULL；子表外键列需要可用索引"
    return [
        (parent, {}, "define", "父表（可建）"),
        (f"CREATE TABLE t (b {decl}, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) "
         "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", child_expected, "define",
         "子表外键：被测主体"),
    ]


def rep_value(spec):
    for v in spec.get("value_samples", []):
        lit = v.get("literal", "")
        if v.get("outcome") == "accept" and not lit.upper().startswith("NULL") \
                and not lit.upper().startswith("REPEAT") and not lit.upper().startswith("ST_GEOMFROMTEXT"):
            return lit
    return CATEGORY_DEFAULT_VALUE.get(spec["type"].get("category"), "1")


def _steps(sql_expect):
    return [{"sql": sql, "expected": exp, "phase": phase, "basis": basis}
            for sql, exp, phase, basis in sql_expect]


def context_samples(spec):
    if spec["type"].get("contexts_enabled", True) is False:
        return []
    name = spec["type"]["name"]
    cat = spec["type"].get("category", "")
    decl = spec["type"].get("default_declaration", name)
    val = spec["type"].get("context_value") or rep_value(spec)
    out = []

    # 1) 生成列：作为结果类型（VIRTUAL / STORED）
    for storage in ("VIRTUAL", "STORED"):
        out.append({
            "slug": f"generated-{storage.lower()}-target",
            "description": f"作为 {storage} 生成列的结果类型",
            "outcome": "accept",
            "basis": "手册：生成列的结果类型可以是任意数据类型",
            "steps": _steps([
                (f"CREATE TABLE t (b {decl}, g {decl} GENERATED ALWAYS AS (b) {storage}) "
                 "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", "生成列定义"),
                (f"INSERT INTO t(b) VALUES ({val})", {}, "write", "写入源列"),
                ("SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
                 "AND TABLE_NAME = 't' AND COLUMN_NAME = 'g' AND EXTRA LIKE '%GENERATED%'",
                 {"rows": [[{"kind": "int", "value": 1}]]}, "observe", "生成列存在且带 GENERATED"),
            ]),
        })
    # 2) 生成列：作为来源列
    out.append({
        "slug": "generated-source",
        "description": "作为生成列表达式的来源列",
        "outcome": "accept",
        "basis": "手册：生成列表达式可引用同表的其他列",
        "steps": _steps([
            (f"CREATE TABLE t (b {decl}, g BLOB GENERATED ALWAYS AS (b) VIRTUAL) "
             "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", "以 b 为来源、目标为 BLOB 的生成列"),
            (f"INSERT INTO t(b) VALUES ({val})", {}, "write", "写入源列"),
            ("SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
             "AND TABLE_NAME = 't' AND COLUMN_NAME = 'g'",
             {"rows": [[{"kind": "int", "value": 1}]]}, "observe", "生成列存在"),
        ]),
    })
    # 3) 普通索引
    if cat in NO_PLAIN_INDEX:
        out.append({
            "slug": "index-plain",
            "description": "不带前缀长度的普通索引",
            "outcome": "reject", "error_class": INDEX_PLAIN_CLASS[cat],
            "basis": "手册：BLOB/TEXT 建索引必须指定前缀长度；JSON 只能通过生成列索引；"
                     "空间索引要求列 NOT NULL",
            "steps": _steps([
                (f"CREATE TABLE t (b {decl}, KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                 {"error_class": INDEX_PLAIN_CLASS[cat]}, "define", "索引定义"),
            ]),
        })
    else:
        out.append({
            "slug": "index-plain",
            "description": "普通二级索引",
            "outcome": "accept",
            "basis": "手册：该类型可直接作为索引列",
            "steps": _steps([
                (f"CREATE TABLE t (b {decl}, KEY i(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                 {}, "define", "索引定义"),
                (f"INSERT INTO t(b) VALUES ({val})", {}, "write", "写入"),
                ("SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() "
                 "AND TABLE_NAME = 't' AND INDEX_NAME = 'i'",
                 {"rows": [[{"kind": "int", "value": 1}]]}, "observe", "索引存在"),
            ]),
        })
    # 4) 前缀索引
    if cat in PREFIX_INDEX_OK:
        prefix = 2 if cat in ("string-fixed", "string-variable", "binary-string") else 4
        out.append({
            "slug": "index-prefix",
            "description": f"带前缀长度 {prefix} 的索引",
            "outcome": "accept",
            "basis": "手册：字符串与 BLOB/TEXT 可使用前缀索引；前缀短于列长时 STATISTICS.SUB_PART 记录该长度",
            "steps": _steps([
                (f"CREATE TABLE t (b {decl}, KEY i(b({prefix}))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                 {}, "define", "前缀索引定义"),
                ("SELECT SUB_PART FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() "
                 "AND TABLE_NAME = 't' AND INDEX_NAME = 'i'",
                 {"rows": [[{"kind": "int", "value": prefix}]]}, "observe",
                 f"SUB_PART 记录为 {prefix}"),
            ]),
        })
    else:
        out.append({
            "slug": "index-prefix",
            "description": "带前缀长度的索引",
            "outcome": "either",
            "basis": "前缀长度只适用于字符串与二进制列；其他类型的行为按观察记录",
            "steps": _steps([
                (f"CREATE TABLE t (b {decl}, KEY i(b(4))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                 None, "define", "前缀索引定义"),
            ]),
        })
    # 5) 唯一索引
    out.append({
        "slug": "index-unique",
        "description": "唯一索引",
        "outcome": "reject" if cat in NO_PLAIN_INDEX else "accept",
        "error_class": INDEX_UNIQUE_CLASS.get(cat),
        "basis": "手册：唯一索引同样受前缀长度与类型限制；空间索引不能是唯一索引",
        "steps": _steps([
            (f"CREATE TABLE t (b {decl}, UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             ({"error_class": INDEX_UNIQUE_CLASS[cat]} if cat in NO_PLAIN_INDEX else {}),
             "define", "唯一索引定义"),
        ]),
    })
    # 6) 默认值（字面量）
    out.append({
        "slug": "default-literal",
        "description": "DEFAULT 字面量",
        "outcome": "reject" if cat in NO_DEFAULT_LITERAL else "accept",
        "error_class": DEFAULT_LITERAL_CLASS.get(cat),
        "basis": "手册：BLOB、TEXT、GEOMETRY、JSON 列不能有字面量默认值；空间类型没有合法字面量",
        "steps": _steps([
            (f"CREATE TABLE t (b {decl} DEFAULT {val}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             ({"error_class": DEFAULT_LITERAL_CLASS[cat]} if cat in NO_DEFAULT_LITERAL else {}),
             "define", "默认值定义"),
        ]),
    })
    # 7) 默认值（表达式）
    out.append({
        "slug": "default-expression",
        "description": "DEFAULT (表达式)",
        "outcome": "either",
        "basis": "8.0.13 起支持表达式默认值；本类型是否接受按观察记录",
        "steps": _steps([
            (f"CREATE TABLE t (b {decl} DEFAULT ({val})) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             None, "define", "表达式默认值定义"),
        ]),
    })
    # 8) 主键
    out.append({
        "slug": "primary-key",
        "description": "作为主键",
        "outcome": "reject" if cat in NO_PRIMARY_KEY else "accept",
        "error_class": PRIMARY_KEY_CLASS.get(cat),
        "basis": "手册：主键需要 NOT NULL 且可完整索引；BLOB/TEXT/JSON/空间类型不能作为主键",
        "steps": _steps([
            (f"CREATE TABLE t (b {decl} NOT NULL PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             ({"error_class": PRIMARY_KEY_CLASS[cat]} if cat in NO_PRIMARY_KEY else {}),
             "define", "主键定义"),
        ]),
    })
    # 9) 自增
    if cat in AUTO_INCREMENT_FLOATING:
        out.append({
            "slug": "auto-increment",
            "description": "AUTO_INCREMENT（浮点类型）",
            "outcome": "accept",
            "basis": "MySQL 8.0 CREATE TABLE 文档列出浮点类型并注明自 8.0.17 起弃用",
            "steps": _steps([
                (f"CREATE TABLE t (b {decl} NOT NULL AUTO_INCREMENT PRIMARY KEY) "
                 "ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                 {"diagnostic_codes": [3856]}, "define", "自增定义并产生弃用警告 3856"),
                ("INSERT INTO t VALUES (NULL), (NULL)", {}, "write", "连续插入 NULL"),
                ("SELECT b FROM t ORDER BY b",
                 {"rows": [[{"kind": "float", "value": 1.0}], [{"kind": "float", "value": 2.0}]]},
                 "read", "连续生成 1、2"),
            ]),
        })
    else:
        out.append({
            "slug": "auto-increment",
            "description": "AUTO_INCREMENT",
            "outcome": "accept" if cat in AUTO_INCREMENT_OK else "reject",
            "error_class": None if cat in AUTO_INCREMENT_OK else "column_specifier",
            "basis": "MySQL 8.0 CREATE TABLE：整数或浮点列可带 AUTO_INCREMENT，"
                     "且自增列必须定义为键；浮点自 8.0.17 起弃用（浮点见另一分支）",
            "steps": _steps([
                (f"CREATE TABLE t (b {decl} NOT NULL AUTO_INCREMENT PRIMARY KEY) "
                 "ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                 {} if cat in AUTO_INCREMENT_OK else {"error_class": "column_specifier"},
                 "define", "自增定义"),
            ]),
        })
    # 10) 外键
    out.append({
        "slug": "foreign-key",
        "description": "作为外键列",
        "outcome": "reject" if cat in NO_FOREIGN_KEY else "accept",
        "basis": ("外键要求两端类型一致且父表有索引。"
                  if cat not in NO_FOREIGN_KEY else
                  "受限类型：父表先建成可用的索引形态，再单独验证**子表外键自身**的限制，"
                  "避免把父表索引失败误当成子表外键的结论"),
        "steps": _steps(
            _foreign_key_steps(cat, decl)
            if cat in NO_FOREIGN_KEY else [
                (f"CREATE TABLE p (b {decl} NOT NULL, UNIQUE KEY u(b)) "
                 "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", "父表"),
                (f"CREATE TABLE t (b {decl}, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) "
                 "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", "子表外键"),
            ]),
    })
    # 11) 分区键
    out.append({
        "slug": "partition-key",
        "description": "作为分区键",
        "outcome": "either" if cat in NO_PARTITION_KEY else "accept",
        "basis": "手册：BLOB/TEXT/JSON/空间类型不能作为分区键；其余类型按观察记录",
        "steps": _steps([
            (f"CREATE TABLE t (b {decl}) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2",
             {} if cat not in NO_PARTITION_KEY else None, "define", "KEY 分区"),
        ]),
    })
    # 12) 触发器读取与赋值
    out.append({
        "slug": "trigger-new-old",
        "description": "触发器中读取 NEW.b",
        "outcome": "accept",
        "basis": "手册：触发器可通过 NEW/OLD 引用普通列",
        "steps": _steps([
            (f"CREATE TABLE t (b {decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", "表定义"),
            ("CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b",
             {}, "define", "触发器定义"),
            (f"INSERT INTO t(b) VALUES ({val})", {}, "write", "插入"),
            ("SELECT @seen IS NULL", {"rows": [[{"kind": "int", "value": 0}]]}, "read",
             "触发器读到了 NEW.b"),
        ]),
    })
    # 13) 视图
    out.append({
        "slug": "view-column",
        "description": "作为视图列",
        "outcome": "accept",
        "basis": "手册：视图列沿用基表列类型",
        "steps": _steps([
            (f"CREATE TABLE t (b {decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", "表定义"),
            ("CREATE VIEW v AS SELECT b FROM t", {}, "define", "视图定义"),
            ("SELECT DATA_TYPE FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
             "AND TABLE_NAME = 'v' AND COLUMN_NAME = 'b'", None, "observe", "视图列类型"),
        ]),
    })
    # 14) 临时表
    out.append({
        "slug": "temporary-table",
        "description": "作为临时表列",
        "outcome": "accept",
        "basis": "手册：临时表支持与普通表相同的列类型",
        "steps": _steps([
            (f"CREATE TEMPORARY TABLE tt (b {decl})", {}, "define", "临时表定义"),
            (f"INSERT INTO tt VALUES ({val})", {}, "write", "写入"),
            ("SELECT COUNT(*) FROM tt", {"rows": [[{"kind": "int", "value": 1}]]}, "read", "行数"),
        ]),
    })
    # 15) 例程参数
    out.append({
        "slug": "routine-parameter",
        "description": "作为存储过程参数",
        "outcome": "accept",
        "basis": "手册：存储过程参数可使用任意数据类型",
        "steps": _steps([
            (f"CREATE PROCEDURE p(IN x {decl}) BEGIN END", {}, "define", "过程定义"),
            ("DROP PROCEDURE p", {}, "cleanup", "清理"),
        ]),
    })
    # 16) SQL 级预处理绑定
    out.append({
        "slug": "prepare-binding",
        "description": "SQL 级 PREPARE/EXECUTE 绑定",
        "outcome": "accept",
        "basis": "手册：SQL 级预处理可用 USING 绑定用户变量",
        "steps": _steps([
            (f"CREATE TABLE t (b {decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", "表定义"),
            ("PREPARE s FROM 'INSERT INTO t VALUES (?)'", {}, "define", "准备语句"),
            (f"SET @v = {val}", {}, "write", "绑定值"),
            ("EXECUTE s USING @v", {}, "write", "执行"),
            ("SELECT COUNT(*) FROM t", {"rows": [[{"kind": "int", "value": 1}]]}, "read", "行数"),
            ("DEALLOCATE PREPARE s", {}, "cleanup", "释放"),
        ]),
    })
    return out


def _ev(package, slug, steps, note):
    """步骤级证据条目：选中某个上下文场景的用例，并绑定到具体步骤。"""
    return {"select": {"scenario_id": f"scn.{package}.context-{slug}"},
            "steps": steps, "note": note}


def _s(step, phase=None, sql_contains=None, criterion_keys=None, actual_errno=None):
    spec = {"step": step}
    if phase:
        spec["expect_phase"] = phase
    if sql_contains:
        spec["sql_contains"] = sql_contains
    if criterion_keys:
        spec["criterion_keys"] = criterion_keys
    if actual_errno is not None:
        spec["actual_errno"] = actual_errno
    return spec


OBSERVED_LABEL = {"default-expression": "表达式默认值", "index-prefix": "前缀索引",
                  "partition-key": "KEY 分区键"}


def context_claims(package, spec):
    """上下文结论：一条结论只覆盖一个可单独成立的命题，并绑定到具体步骤。

    审计要求：混合声明必须拆开；只验证了声明的，结论只能写「声明被接受」。
    原有的 claim_id 全部保留（收窄表述），拆分出的新命题使用新的 slug。
    """
    if spec["type"].get("contexts_enabled", True) is False:
        return []
    cat = spec["type"].get("category", "")
    name = spec["type"]["name"]
    decl = spec["type"].get("default_declaration", name)
    base = {"type": name, "engine": "InnoDB ROW_FORMAT=DYNAMIC"}
    claims = []

    # 1) 生成列（保留原 ID，收窄为生成列本身）
    claims.append({
        "slug": "context-generated-columns",
        "statement": (f"{name} 可作为 VIRTUAL 与 STORED 生成列的结果类型，也可作为生成列表达式的来源列："
                      "这三种声明均被接受，源列写入成功，且 information_schema.COLUMNS 中存在对应的生成列"
                      "（结果类型场景下 EXTRA 含 GENERATED）。本结论不涉及生成列的具体取值。"),
        "conditions": dict(base, contexts="生成列结果类型（VIRTUAL/STORED）与生成列表达式来源列"),
        "status": "verified", "assertion_scope": "behavior",
        "select": {"scenario_ids": [f"scn.{package}.context-generated-virtual-target",
                                    f"scn.{package}.context-generated-stored-target",
                                    f"scn.{package}.context-generated-source"]},
        "evidence": [
            _ev(package, "generated-virtual-target",
                [_s("s01", "define", "GENERATED ALWAYS AS"),
                 _s("s02", "write", "INSERT INTO t(b)"),
                 _s("s03", "observe", "information_schema.COLUMNS", ["rows"])],
                "VIRTUAL 生成列：声明被接受、源列写入成功、生成列存在且 EXTRA 含 GENERATED"),
            _ev(package, "generated-stored-target",
                [_s("s01", "define", "GENERATED ALWAYS AS"),
                 _s("s02", "write", "INSERT INTO t(b)"),
                 _s("s03", "observe", "information_schema.COLUMNS", ["rows"])],
                "STORED 生成列：声明被接受、源列写入成功、生成列存在且 EXTRA 含 GENERATED"),
            _ev(package, "generated-source",
                [_s("s01", "define", "GENERATED ALWAYS AS"),
                 _s("s02", "write", "INSERT INTO t(b)"),
                 _s("s03", "observe", "information_schema.COLUMNS", ["rows"])],
                "以 b 为来源列的生成列：声明被接受、源列写入成功、生成列存在"),
        ],
        "criterion": "手册：生成列的结果类型可以是任意数据类型，生成列表达式可引用同表其他列；"
                     "步骤 s03 的行断言验证生成列确实出现在 information_schema.COLUMNS 中。",
    })

    # 2) 触发器读取 NEW.b
    claims.append({
        "slug": "context-trigger-new",
        "statement": (f"{name} 列可在 BEFORE INSERT 触发器中通过 NEW.b 读取：触发器定义与插入均被接受，"
                      "触发器内读到的 NEW.b 非 NULL（@seen IS NULL 为 0）。本结论不涉及读到的具体值。"),
        "conditions": dict(base, context="BEFORE INSERT 触发器读取 NEW.b"),
        "status": "verified", "assertion_scope": "behavior",
        "select": {"scenario_ids": [f"scn.{package}.context-trigger-new-old"]},
        "evidence": [_ev(package, "trigger-new-old",
                         [_s("s02", "define", "CREATE TRIGGER"),
                          _s("s03", "write", "INSERT INTO t(b)"),
                          _s("s04", "read", "@seen IS NULL", ["rows"])],
                         "触发器定义与插入被接受；s04 断言触发器读到的 NEW.b 非 NULL")],
        "criterion": "手册：触发器可通过 NEW 引用普通列；s04 的行断言验证读到的值非 NULL。",
    })

    # 3) 视图列
    claims.append({
        "slug": "context-view-column",
        "statement": (f"{name} 列可作为视图列：基表与视图声明均被接受。"
                      "视图列的类型元数据本轮没有独立判据，不在本结论范围内。"),
        "conditions": dict(base, context="视图列"),
        "status": "verified", "assertion_scope": "declaration",
        "select": {"scenario_ids": [f"scn.{package}.context-view-column"]},
        "evidence": [_ev(package, "view-column",
                         [_s("s01", "define", "CREATE TABLE t"),
                          _s("s02", "define", "CREATE VIEW v")],
                         "基表与视图声明被接受")],
        "criterion": "手册：视图列沿用基表列类型；本结论只覆盖声明被接受。",
    })

    # 4) 临时表
    claims.append({
        "slug": "context-temporary-table",
        "statement": f"{name} 列可用于临时表：声明被接受，写入一行后 COUNT(*) 为 1。",
        "conditions": dict(base, context="临时表"),
        "status": "verified", "assertion_scope": "behavior",
        "select": {"scenario_ids": [f"scn.{package}.context-temporary-table"]},
        "evidence": [_ev(package, "temporary-table",
                         [_s("s01", "define", "CREATE TEMPORARY TABLE"),
                          _s("s02", "write", "INSERT INTO tt"),
                          _s("s03", "read", "COUNT(*)", ["rows"])],
                         "临时表声明被接受、写入成功、COUNT(*) 为 1")],
        "criterion": "手册：临时表支持与普通表相同的列类型；s03 的行断言验证写入的行数。",
    })

    # 5) 存储过程参数
    claims.append({
        "slug": "context-routine-parameter",
        "statement": f"{name} 可作为存储过程参数类型：过程声明被接受（不涉及参数传递与计算行为）。",
        "conditions": dict(base, context="存储过程参数"),
        "status": "verified", "assertion_scope": "declaration",
        "select": {"scenario_ids": [f"scn.{package}.context-routine-parameter"]},
        "evidence": [_ev(package, "routine-parameter",
                         [_s("s01", "define", "CREATE PROCEDURE")], "过程声明被接受")],
        "criterion": "手册：存储过程参数可使用任意数据类型；本结论只覆盖声明被接受。",
    })

    # 6) SQL 级预处理绑定
    claims.append({
        "slug": "context-prepare-binding",
        "statement": f"{name} 列可通过 SQL 级 PREPARE/EXECUTE 绑定写入：执行后 COUNT(*) 为 1。",
        "conditions": dict(base, context="SQL 级 PREPARE/EXECUTE"),
        "status": "verified", "assertion_scope": "behavior",
        "select": {"scenario_ids": [f"scn.{package}.context-prepare-binding"]},
        "evidence": [_ev(package, "prepare-binding",
                         [_s("s02", "define", "PREPARE s FROM"),
                          _s("s04", "write", "EXECUTE s USING"),
                          _s("s05", "read", "COUNT(*)", ["rows"])],
                         "预处理语句准备成功、绑定执行成功、COUNT(*) 为 1")],
        "criterion": "手册：SQL 级预处理可用 USING 绑定用户变量；s05 的行断言验证写入的行数。",
    })

    # 7) DEFAULT 字面量（保留原 ID，收窄为只讲默认值）
    if cat in NO_DEFAULT_LITERAL:
        cls = DEFAULT_LITERAL_CLASS[cat]
        claims.append({
            "slug": "context-restrictions",
            "statement": (f"{name} 列不能有 DEFAULT 字面量："
                          f"CREATE TABLE t (b {decl} DEFAULT …) 被拒绝，错误类别 {cls}。"),
            "conditions": dict(base, context="DEFAULT 字面量", error_class=cls),
            "status": "verified", "assertion_scope": "declaration",
            "select": {"scenario_ids": [f"scn.{package}.context-default-literal"]},
            "evidence": [_ev(package, "default-literal",
                             [_s("s01", "define", "DEFAULT", ["error_class"])],
                             "默认值声明被拒绝")],
            "criterion": "手册：BLOB/TEXT/JSON/空间类型不能有字面量默认值。",
        })
    else:
        claims.append({
            "slug": "context-default-and-key",
            "statement": (f"{name} 列可使用 DEFAULT 字面量："
                          f"CREATE TABLE t (b {decl} DEFAULT …) 声明被接受。"
                          "主键、唯一索引、外键与分区键的适用性见各自的独立结论。"),
            "conditions": dict(base, context="DEFAULT 字面量"),
            "status": "verified", "assertion_scope": "declaration",
            "select": {"scenario_ids": [f"scn.{package}.context-default-literal"]},
            "evidence": [_ev(package, "default-literal",
                             [_s("s01", "define", "DEFAULT")], "默认值声明被接受")],
            "criterion": "手册：普通标量类型可使用 DEFAULT 字面量；本结论只覆盖声明被接受。",
        })

    # 8) 主键
    if cat in NO_PRIMARY_KEY:
        cls = PRIMARY_KEY_CLASS[cat]
        claims.append({
            "slug": "context-primary-key-rejected",
            "statement": (f"{name} 列不能作为主键："
                          f"CREATE TABLE t (b {decl} NOT NULL PRIMARY KEY) 被拒绝，错误类别 {cls}。"),
            "conditions": dict(base, context="主键", error_class=cls),
            "status": "verified", "assertion_scope": "declaration",
            "select": {"scenario_ids": [f"scn.{package}.context-primary-key"]},
            "evidence": [_ev(package, "primary-key",
                             [_s("s01", "define", "PRIMARY KEY", ["error_class"])],
                             "主键声明被拒绝")],
            "criterion": "手册：主键需要 NOT NULL 且可完整索引；BLOB/TEXT/JSON/空间类型不能作为主键。",
        })
    else:
        claims.append({
            "slug": "context-primary-key",
            "statement": (f"{name} 列可作为主键："
                          f"CREATE TABLE t (b {decl} NOT NULL PRIMARY KEY) 声明被接受。"),
            "conditions": dict(base, context="主键"),
            "status": "verified", "assertion_scope": "declaration",
            "select": {"scenario_ids": [f"scn.{package}.context-primary-key"]},
            "evidence": [_ev(package, "primary-key",
                             [_s("s01", "define", "PRIMARY KEY")], "主键声明被接受")],
            "criterion": "手册：主键需要 NOT NULL 且可完整索引；本结论只覆盖声明被接受。",
        })

    # 9) 普通索引
    if cat in NO_PLAIN_INDEX:
        cls = INDEX_PLAIN_CLASS[cat]
        claims.append({
            "slug": "context-index-plain-rejected",
            "statement": (f"{name} 列不能直接作为不带前缀长度的普通索引列："
                          f"CREATE TABLE t (b {decl}, KEY i(b)) 被拒绝，错误类别 {cls}。"),
            "conditions": dict(base, context="普通索引", error_class=cls),
            "status": "verified", "assertion_scope": "declaration",
            "select": {"scenario_ids": [f"scn.{package}.context-index-plain"]},
            "evidence": [_ev(package, "index-plain",
                             [_s("s01", "define", "KEY i(b)", ["error_class"])],
                             "普通索引声明被拒绝")],
            "criterion": "手册：BLOB/TEXT 建索引必须指定前缀长度；JSON 只能通过生成列索引；"
                         "空间索引要求列 NOT NULL。",
        })
    else:
        claims.append({
            "slug": "context-index-plain",
            "statement": (f"{name} 列可直接作为普通二级索引列：声明被接受、写入成功，"
                          "且 information_schema.STATISTICS 中存在该索引。"),
            "conditions": dict(base, context="普通索引"),
            "status": "verified", "assertion_scope": "behavior",
            "select": {"scenario_ids": [f"scn.{package}.context-index-plain"]},
            "evidence": [_ev(package, "index-plain",
                             [_s("s01", "define", "KEY i(b)"),
                              _s("s02", "write", "INSERT INTO t(b)"),
                              _s("s03", "observe", "information_schema.STATISTICS", ["rows"])],
                             "索引声明被接受、写入成功、索引存在于元数据中")],
            "criterion": "手册：该类型可直接作为索引列；s03 的行断言验证索引确实建立。",
        })

    # 10) 唯一索引
    if cat in NO_PLAIN_INDEX:
        cls = INDEX_UNIQUE_CLASS[cat]
        claims.append({
            "slug": "context-index-unique-rejected",
            "statement": (f"{name} 列不能直接作为唯一索引列："
                          f"CREATE TABLE t (b {decl}, UNIQUE KEY u(b)) 被拒绝，错误类别 {cls}。"),
            "conditions": dict(base, context="唯一索引", error_class=cls),
            "status": "verified", "assertion_scope": "declaration",
            "select": {"scenario_ids": [f"scn.{package}.context-index-unique"]},
            "evidence": [_ev(package, "index-unique",
                             [_s("s01", "define", "UNIQUE KEY u(b)", ["error_class"])],
                             "唯一索引声明被拒绝")],
            "criterion": "手册：唯一索引同样受前缀长度与类型限制；空间索引不能是唯一索引。",
        })
    else:
        claims.append({
            "slug": "context-index-unique",
            "statement": (f"{name} 列可作为唯一索引列："
                          f"CREATE TABLE t (b {decl}, UNIQUE KEY u(b)) 声明被接受。"),
            "conditions": dict(base, context="唯一索引"),
            "status": "verified", "assertion_scope": "declaration",
            "select": {"scenario_ids": [f"scn.{package}.context-index-unique"]},
            "evidence": [_ev(package, "index-unique",
                             [_s("s01", "define", "UNIQUE KEY u(b)")], "唯一索引声明被接受")],
            "criterion": "手册：唯一索引的列类型限制与普通索引一致；本结论只覆盖声明被接受。",
        })

    # 11) 前缀索引（仅对允许前缀的类型给出结论）
    if cat in PREFIX_INDEX_OK:
        prefix = 2 if cat in ("string-fixed", "string-variable", "binary-string") else 4
        claims.append({
            "slug": "context-index-prefix",
            "statement": (f"{name} 列可使用前缀长度 {prefix} 的索引：声明被接受，"
                          f"information_schema.STATISTICS.SUB_PART 记录为 {prefix}。"),
            "conditions": dict(base, context="前缀索引", prefix=prefix),
            "status": "verified", "assertion_scope": "declaration",
            "select": {"scenario_ids": [f"scn.{package}.context-index-prefix"]},
            "evidence": [_ev(package, "index-prefix",
                             [_s("s01", "define", "KEY i(b("),
                              _s("s02", "observe", "SUB_PART", ["rows"])],
                             "前缀索引声明被接受，SUB_PART 记录前缀长度")],
            "criterion": "手册：字符串与 BLOB/TEXT 可使用前缀索引；s02 的行断言验证 SUB_PART。",
        })

    # 12) 外键
    if cat in NO_FOREIGN_KEY:
        cls = {"blob": "blob_key_without_length", "text": "blob_key_without_length",
               "json": "json_key", "spatial": "spatial_not_null"}[cat]
        claims.append({
            "slug": "context-foreign-key-rejected",
            "statement": (f"{name} 本组 DDL 中父表创建成功，"
                          f"子表 CREATE TABLE t (b {decl}, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) "
                          f"被拒绝，错误类别 {cls}。该结果限本组声明，未单独确定原因或覆盖其他索引和可空性组合。"),
            "conditions": dict(base, context="外键声明", error_class=cls,
                               parent_sql=_foreign_key_steps(cat, decl)[0][0], child_nullable=True),
            "status": "verified", "assertion_scope": "declaration",
            "select": {"scenario_ids": [f"scn.{package}.context-foreign-key"]},
            "evidence": [_ev(package, "foreign-key",
                             [_s("s01", "define", _foreign_key_steps(cat, decl)[0][0]),
                              _s("s02", "define", _foreign_key_steps(cat, decl)[1][0], ["error_class"])],
                             "父表可建；子表外键声明被拒绝")],
            "criterion": "手册：BLOB/TEXT 列用于键规范必须给出前缀长度而外键列不能使用前缀索引；"
                         "JSON 只能通过生成列索引；空间索引各部分必须 NOT NULL。",
        })
    else:
        claims.append({
            "slug": "context-foreign-key",
            "statement": (f"{name} 列可作为外键列：父表（带唯一索引）与子表外键声明均被接受。"
                          "本结论只覆盖声明被接受，不涉及外键约束的写入与级联行为。"),
            "conditions": dict(base, context="外键"),
            "status": "verified", "assertion_scope": "declaration",
            "select": {"scenario_ids": [f"scn.{package}.context-foreign-key"]},
            "evidence": [_ev(package, "foreign-key",
                             [_s("s01", "define", "CREATE TABLE p"),
                              _s("s02", "define", "FOREIGN KEY")],
                             "父表与子表外键声明均被接受")],
            "criterion": "手册：外键要求两端类型一致且父表有索引；本结论只覆盖声明被接受。",
        })

    # 13) 分区键
    if cat not in NO_PARTITION_KEY:
        claims.append({
            "slug": "context-partition-key",
            "statement": (f"{name} 列可作为 KEY 分区键："
                          f"CREATE TABLE t (b {decl}) ENGINE=InnoDB PARTITION BY KEY(b) PARTITIONS 2 "
                          "声明被接受。"),
            "conditions": dict(base, context="KEY 分区键"),
            "status": "verified", "assertion_scope": "declaration",
            "select": {"scenario_ids": [f"scn.{package}.context-partition-key"]},
            "evidence": [_ev(package, "partition-key",
                             [_s("s01", "define", "PARTITION BY KEY")], "分区表声明被接受")],
            "criterion": "手册：KEY 分区要求分区键列可索引；本结论只覆盖声明被接受。",
        })

    # 自增：按类别分别表述，并绑定到 context-auto-increment 场景的具体步骤。
    # 手册原文是“整数或浮点列可带 AUTO_INCREMENT（浮点自 8.0.17 起弃用）”，
    # 不能概括成“只适用于整数类型”；拒绝分支也只覆盖本样本这一条带 PRIMARY KEY 的声明。
    decl = spec["type"].get("default_declaration", name)
    ai_select = {"scenario_ids": [f"scn.{package}.context-auto-increment"]}
    ai_declare = {"step": "s01", "expect_phase": "define", "sql_contains": "AUTO_INCREMENT"}
    ai_conditions = {"type": name, "context": "AUTO_INCREMENT",
                     "declaration": f"{decl} NOT NULL AUTO_INCREMENT PRIMARY KEY",
                     "engine": "InnoDB ROW_FORMAT=DYNAMIC"}
    if cat in AUTO_INCREMENT_OK:
        claims.append({
            "slug": "context-auto-increment",
            "statement": f"{name} 列可以声明 AUTO_INCREMENT："
                         f"CREATE TABLE t (b {decl} NOT NULL AUTO_INCREMENT PRIMARY KEY) "
                         "ENGINE=InnoDB ROW_FORMAT=DYNAMIC 在 8.0.22 上被接受（无错误）。"
                         "本结论只覆盖声明本身，不涉及自增取值、索引或约束行为。",
            "conditions": dict(ai_conditions),
            "status": "verified", "assertion_scope": "declaration",
            "select": ai_select,
            "evidence": [{"select": ai_select, "steps": [ai_declare],
                          "note": "s01：带 PRIMARY KEY 的自增声明被接受"}],
            "criterion": "MySQL 8.0 手册 13.1.20.3 CREATE TABLE：整数或浮点列可带 AUTO_INCREMENT，"
                         "且自增列必须定义为键；本样本的声明已带 PRIMARY KEY。"})
    elif cat in AUTO_INCREMENT_FLOATING:
        claims.append({
            "slug": "context-auto-increment",
            "statement": f"{name} 列的 AUTO_INCREMENT 声明在 8.0.22 上仍被接受："
                         f"CREATE TABLE t (b {decl} NOT NULL AUTO_INCREMENT PRIMARY KEY) "
                         "ENGINE=InnoDB ROW_FORMAT=DYNAMIC 成功（无错误）。"
                         "该用法自 MySQL 8.0.17 起弃用，本结论只覆盖声明被接受这一点。",
            "conditions": dict(ai_conditions),
            "status": "verified", "assertion_scope": "declaration",
            "select": ai_select,
            "evidence": [{"select": ai_select, "steps": [ai_declare],
                          "note": "s01：浮点自增声明被接受"}],
            "criterion": "MySQL 8.0 手册 13.1.20.3 CREATE TABLE：整数或浮点列可带 AUTO_INCREMENT，"
                         "FLOAT/DOUBLE 的 AUTO_INCREMENT 自 8.0.17 起弃用（当前版本仍支持）。"})
        claims.append({
            "slug": "context-auto-increment-deprecated-warning",
            "statement": f"上述 {name} AUTO_INCREMENT 声明在 8.0.22 上立即产生弃用警告 3856："
                         "“AUTO_INCREMENT support for FLOAT/DOUBLE columns is deprecated and will "
                         "be removed in a future release.”",
            "conditions": dict(ai_conditions, diagnostic="Warning 3856"),
            "status": "verified", "assertion_scope": "declaration",
            "select": ai_select,
            "evidence": [{"select": ai_select,
                          "steps": [dict(ai_declare, criterion_keys=["diagnostic_codes"],
                                         criterion_diagnostic_codes=[3856])],
                          "note": "s01：判据要求诊断中出现 3856，实测诊断包含该警告"}],
            "criterion": "MySQL 8.0 手册 13.1.20.3 CREATE TABLE：FLOAT/DOUBLE 的 AUTO_INCREMENT "
                         "自 8.0.17 起弃用；弃用警告的诊断码 3856 由步骤 s01 的 diagnostic_codes 判据断言。"})
        claims.append({
            "slug": "context-auto-increment-sequence",
            "statement": f"在上述 {name} AUTO_INCREMENT 表中连续插入两个 NULL 后，"
                         "按 b 升序读回 1.0 与 2.0。",
            "conditions": dict(ai_conditions, inputs="NULL, NULL", readback="SELECT b FROM t ORDER BY b"),
            "status": "verified", "assertion_scope": "behavior",
            "select": ai_select,
            "evidence": [{"select": ai_select,
                          "steps": [{"step": "s02", "expect_phase": "write",
                                     "sql_contains": "INSERT INTO t VALUES (NULL), (NULL)"},
                                    {"step": "s03", "expect_phase": "read",
                                     "sql_contains": "ORDER BY b", "criterion_keys": ["rows"]}],
                          "note": "s02：连续插入两个 NULL 成功；s03：升序读回 1.0、2.0"}],
            "criterion": "MySQL 8.0 手册 13.1.20.3 CREATE TABLE：向 AUTO_INCREMENT 列插入 NULL 时"
                         "取下一个序号；步骤 s03 的行断言直接验证生成的两个值。"})
    else:
        claims.append({
            "slug": "context-auto-increment",
            "statement": f"声明 b {decl} NOT NULL AUTO_INCREMENT PRIMARY KEY 在 8.0.22 上被拒绝，"
                         "错误号 1063（Incorrect column specifier for column 'b'）。"
                         "本结论只覆盖这一条带 PRIMARY KEY 的声明；"
                         "自增列缺键时是另一条规则（整数类型实测为 1075），不在本样本范围内。",
            "conditions": dict(ai_conditions, errno=1063),
            "status": "verified", "assertion_scope": "declaration",
            "select": ai_select,
            "evidence": [{"select": ai_select,
                          "steps": [dict(ai_declare, actual_errno=1063)],
                          "note": "s01：自增声明被拒绝，错误号 1063"}],
            "criterion": "MySQL 8.0 手册 13.1.20.3 CREATE TABLE：AUTO_INCREMENT 仅适用于整数或浮点列；"
                         "8.0.22 实测错误号为 1063（ER_WRONG_FIELD_SPEC）。"})
    observed_slugs = ["default-expression"]
    if cat not in PREFIX_INDEX_OK:
        observed_slugs.append("index-prefix")
    if cat in NO_PARTITION_KEY:
        observed_slugs.append("partition-key")
    claims.append({
        "slug": "context-observed",
        "statement": (f"{name} 在以下上下文中的实际行为已实测记录，但本库没有可独立推出的判据："
                      + "、".join(OBSERVED_LABEL[s] for s in observed_slugs) + "。"),
        "conditions": {"type": name, "contexts": " / ".join(observed_slugs)},
        "status": "observed", "independent_criterion": False,
        "select": {"scenario_ids": [f"scn.{package}.context-{s}" for s in observed_slugs]},
        "criterion": "这些上下文的行为没有可独立推出的判据，只记录实测表现。"})
    return claims
