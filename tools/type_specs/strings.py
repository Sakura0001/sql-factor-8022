"""定长/变长字符串与二进制类型：CHAR / VARCHAR / BINARY / VARBINARY。"""

MANUAL_STR = [{"type": "manual", "url": "https://dev.mysql.com/doc/refman/8.0/en/char.html",
               "note": "CHAR(M) M 0..255；CHAR 省略长度等于 CHAR(1)；检索时去除尾随空格"}]
MANUAL_VAR = [{"type": "manual", "url": "https://dev.mysql.com/doc/refman/8.0/en/varbinary.html",
               "note": "VARCHAR(M) 保留尾随空格；VARBINARY(M) 不补齐"}]
MANUAL_BIN = [{"type": "manual", "url": "https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html",
               "note": "BINARY(M) 以 0x00 右补至 M 字节；VARBINARY 按原字节保存"}]



def _s(step, phase=None, sql_contains=None, criterion_keys=None, actual_errno=None):
    """步骤选择器：只收紧，不放宽（tools/claim_publish/publish.py 的 steps/1 契约）。"""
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


def _ev(select, steps, note):
    """步骤级证据条目：选中一组用例并绑定到具体步骤。"""
    return {"select": select, "steps": steps, "note": note}


def _levels(package, factor, slugs):
    return [f"lvl.{package}.{factor}.{s}" for s in slugs]


def _decl_select(package, slugs):
    """声明场景下指定声明形式（取值因子）的用例。"""
    return {"scenario": "declaration",
            "factors_in": {f"fac.{package}.declaration": _levels(package, "declaration", slugs)}}


def _value_select(package, slugs):
    """value-boundary 场景下指定写入值的用例。"""
    return {"scenario": "value-boundary",
            "factors_in": {f"fac.{package}.value": _levels(package, "value", slugs)}}


# 被接受的声明：建表语句本身 + information_schema.COLUMNS 元数据行断言
DECL_ACCEPT = [_s("s01", "define", "CREATE TABLE t (b "),
               _s("s02", "observe", "information_schema.COLUMNS", ["rows"])]


def char_spec():
    package = "T-type-char"
    decls = [
        {"slug": "bare", "sql": "CHAR", "outcome": "accept",
         "metadata": {"data_type": "char", "column_type": "char(1)", "char_max": 1},
         "basis": "手册：省略长度等于 CHAR(1)"},
        {"slug": "m0", "sql": "CHAR(0)", "outcome": "accept",
         "metadata": {"data_type": "char", "column_type": "char(0)", "char_max": 0}},
        {"slug": "m255", "sql": "CHAR(255)", "outcome": "accept",
         "metadata": {"data_type": "char", "column_type": "char(255)", "char_max": 255},
         "basis": "M 上限 255"},
        {"slug": "m256", "sql": "CHAR(256)", "outcome": "reject", "error_class": "column_length", "basis": "M 上限 255"},
        {"slug": "charset-utf8mb4", "sql": "CHAR(10) CHARACTER SET utf8mb4", "outcome": "accept",
         "metadata": {"data_type": "char", "column_type": "char(10)", "charset": "utf8mb4"}},
        {"slug": "charset-latin1", "sql": "CHAR(10) CHARACTER SET latin1", "outcome": "accept",
         "metadata": {"data_type": "char", "charset": "latin1"}},
        {"slug": "nchar", "sql": "NCHAR(10)", "outcome": "accept",
         "metadata": {"data_type": "char", "column_type": "char(10)"},
         "basis": "NCHAR 是 CHAR 的同义词并隐含 utf8mb3"},
        {"slug": "binary-attribute", "sql": "CHAR(10) BINARY", "outcome": "accept",
         "metadata": {"data_type": "char"}, "basis": "BINARY 属性改变排序规则；具体形式按观察记录"},
        {"slug": "charset-binary", "sql": "CHAR(10) CHARACTER SET binary", "outcome": "accept",
         "metadata": {"data_type": "binary", "column_type": "binary(10)", "char_max": 10,
                      "char_octet": 10, "charset": None, "collation": None},
         "basis": "手册：CHAR 指定 binary 字符集后等同 BINARY"},
    ]
    values = [
        {"slug": "letter", "literal": "'A'", "mode": "strict", "outcome": "accept",
         "declaration": "CHAR(4)", "readback": "A", "readback_kind": "str"},
        {"slug": "empty", "literal": "''", "mode": "strict", "outcome": "accept",
         "declaration": "CHAR(4)", "readback": "", "readback_kind": "str", "boundary": True},
        {"slug": "trailing-spaces", "literal": "'A   '", "mode": "strict", "outcome": "accept",
         "declaration": "CHAR(4)", "readback": "A", "readback_kind": "str", "boundary": True,
         "basis": "手册：CHAR 检索时去除尾随空格"},
        {"slug": "exact", "literal": "'ABCD'", "mode": "strict", "outcome": "accept",
         "declaration": "CHAR(4)", "readback": "ABCD", "readback_kind": "str", "boundary": True},
        {"slug": "over-strict", "literal": "'ABCDE'", "mode": "strict", "outcome": "reject", "error_class": "data_too_long",
         "errno": 1406, "declaration": "CHAR(4)", "boundary": True,
         "basis": "严格模式超长报 1406"},
        {"slug": "over-loose", "literal": "'ABCDE'", "mode": "loose", "outcome": "accept",
         "warnings": [1265], "declaration": "CHAR(4)", "readback": "ABCD", "readback_kind": "str",
         "boundary": True, "basis": "非严格模式截断并告警 1265"},
        {"slug": "multibyte", "literal": "'中'", "mode": "strict", "outcome": "accept",
         "declaration": "CHAR(4)", "readback": "中", "readback_kind": "str"},
        {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
         "declaration": "CHAR(4)", "readback": None, "readback_kind": "null", "boundary": True},
    ]
    compare = [{
        "slug": "case-and-pad", "declaration": "CHAR(4)",
        "literals": ["'A'", "'a'", "'A   '"],
        "sql": "SELECT id FROM t WHERE b = 'A' ORDER BY id",
        "expect_rows": [[1], [2], [3]],
        "basis": "默认排序规则 utf8mb4_0900_ai_ci 大小写不敏感且忽略尾随空格；CHAR 存储时已去除尾空格",
    }]
    special = [{
        "slug": "pad-char-to-full-length",
        "declaration": "CHAR(4)",
        "note": "PAD_CHAR_TO_FULL_LENGTH 改变 CHAR 的回读",
        "steps": [
            {"sql": "CREATE TABLE t (b CHAR(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             "expected": {}, "phase": "define"},
            {"sql": "INSERT INTO t VALUES ('A')", "expected": {}, "phase": "write"},
            {"sql": "SELECT HEX(b), OCTET_LENGTH(b) FROM t",
             "expected": {"rows": [[{"kind": "str", "value": "41"},
                                    {"kind": "int", "value": 1}]]},
             "phase": "read", "basis": "默认回读去除尾随空格，字节长度为 1"},
            {"sql": "SET SESSION sql_mode = CONCAT_WS(',', @@SESSION.sql_mode, 'PAD_CHAR_TO_FULL_LENGTH')",
             "expected": {}, "phase": "write"},
            {"sql": "SELECT HEX(b), OCTET_LENGTH(b) FROM t",
             "expected": {"rows": [[{"kind": "str", "value": "41202020"},
                                    {"kind": "int", "value": 4}]]},
             "phase": "read", "basis": "手册：PAD_CHAR_TO_FULL_LENGTH 时 CHAR 回读补足空格"},
        ],
    }]
    claims = [
        {"slug": "charset-binary-normalization",
         "statement": "CHAR(10) CHARACTER SET binary 在 8.0.22 上被接受并归一化为 binary(10)："
                      "information_schema.COLUMNS 中 DATA_TYPE 为 binary、COLUMN_TYPE 为 binary(10)，"
                      "CHARACTER_MAXIMUM_LENGTH 与 CHARACTER_OCTET_LENGTH 均为 10，"
                      "CHARACTER_SET_NAME 与 COLLATION_NAME 均为 NULL。",
         "conditions": {"type": "CHAR(10) CHARACTER SET binary"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [_ev(_decl_select(package, ["charset-binary"]), DECL_ACCEPT,
                         "声明被接受（s01）；元数据行断言 DATA_TYPE / COLUMN_TYPE / 两个长度与 NULL 字符集（s02）")],
         "criterion": "手册：CHAR 指定 binary 字符集后等同 BINARY；步骤 s02 的行断言直接验证归一化结果。"},
        {"slug": "declaration-forms",
         "statement": "CHAR 在 8.0.22 上的声明：CHAR（省略长度）、CHAR(0)、CHAR(255)、"
                      "CHAR(10) CHARACTER SET utf8mb4、CHAR(10) CHARACTER SET latin1、CHAR(10) BINARY "
                      "与 NCHAR(10) 的建表语句均被接受；省略长度时 COLUMN_TYPE 为 char(1)，"
                      "CHAR(0)、CHAR(255) 的 COLUMN_TYPE 分别为 char(0)、char(255)，"
                      "NCHAR(10) 归一化为 char(10)，两种 CHARACTER SET 形式的 CHARACTER_SET_NAME "
                      "分别为 utf8mb4 与 latin1；CHAR(256) 被拒绝并报 1074（column_length）。",
         "conditions": {"type": "CHAR"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [
             _ev(_decl_select(package, ["bare", "m0", "m255", "charset-utf8mb4", "charset-latin1",
                                        "nchar", "binary-attribute"]), DECL_ACCEPT,
                 "七种声明的建表语句被接受（s01），元数据行断言各自的 COLUMN_TYPE 与字符集（s02）"),
             _ev(_decl_select(package, ["m256"]),
                 [_s("s01", "define", "CREATE TABLE t (b CHAR(256)", ["error_class"], 1074)],
                 "CHAR(256) 的建表语句被拒绝：判据为 column_length，实测错误号 1074（s01）"),
         ],
         "criterion": "手册：CHAR(M) 的 M 范围与省略长度等于 1；s02 的行断言与 s01 的错误类别判据直接验证声明结果。"},
        {"slug": "trailing-space-and-overflow",
         "statement": "CHAR(4) 在 8.0.22 上：写入 'A   ' 后回读为 'A'（检索时去除尾随空格）；"
                      "严格模式下写入 'ABCDE' 被拒绝并报 1406（data_too_long），表保持为空；"
                      "非严格模式下写入 'ABCDE' 成功并产生告警 1265，回读为 'ABCD'。",
         "conditions": {"type": "CHAR(4)"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [
             _ev(_value_select(package, ["trailing-spaces"]),
                 [_s("s02", "write", "INSERT INTO t VALUES"),
                  _s("s03", "read", "SELECT b FROM t", ["rows"])],
                 "写入 'A   ' 成功（s02），回读行断言为 'A'（s03）"),
             _ev(_value_select(package, ["over-strict"]),
                 [_s("s02", "write", "INSERT INTO t VALUES", ["error_class"], 1406),
                  _s("s03", "read", "SELECT b FROM t", ["rows_count"])],
                 "严格模式写入 'ABCDE' 被拒绝，判据 data_too_long，实测 1406（s02）；回查表为空（s03）"),
             _ev(_value_select(package, ["over-loose"]),
                 [_s("s02", "write", "INSERT INTO t VALUES", ["warning_subset"]),
                  _s("s03", "read", "SELECT b FROM t", ["rows"])],
                 "非严格模式写入 'ABCDE' 成功并告警 1265（s02），回读行断言为 'ABCD'（s03）"),
         ],
         "criterion": "手册：CHAR 去除尾随空格；严格/非严格模式的超长处理。s02 的错误类别/告警判据与 s03 的行断言直接验证。"},
        {"slug": "comparison",
         "statement": "CHAR(4) 在默认排序规则 utf8mb4_0900_ai_ci 下：写入 'A'、'a'、'A   ' 三行后，"
                      "SELECT id FROM t WHERE b = 'A' ORDER BY id 返回 id 1、2、3（大小写不敏感且忽略尾随空格）。",
         "conditions": {"type": "CHAR(4)", "collation": "utf8mb4_0900_ai_ci"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "compare"},
         "evidence": [_ev({"scenario": "compare"},
                         [_s("s02", "write", "INSERT INTO t VALUES"),
                          _s("s03", "read", "SELECT id FROM t WHERE b = 'A'", ["rows"])],
                         "三行写入成功（s02）；等值查询的行断言返回 id 1、2、3（s03）")],
         "criterion": "排序规则的大小写不敏感与 PAD SPACE 语义；步骤 s03 的行断言直接验证等值结果。"},
        {"slug": "pad-to-full-length",
         "statement": "CHAR(4) 列写入 'A' 后，默认回读 HEX 为 41、OCTET_LENGTH 为 1；"
                      "会话 sql_mode 加入 PAD_CHAR_TO_FULL_LENGTH 后，回读 HEX 为 41202020、OCTET_LENGTH 为 4。",
         "conditions": {"type": "CHAR(4)", "sql_mode": "PAD_CHAR_TO_FULL_LENGTH"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "special-pad-char-to-full-length"},
         "evidence": [_ev({"scenario": "special-pad-char-to-full-length"},
                         [_s("s02", "write", "INSERT INTO t VALUES"),
                          _s("s03", "read", "SELECT HEX(b), OCTET_LENGTH(b) FROM t", ["rows"]),
                          _s("s04", "write", "PAD_CHAR_TO_FULL_LENGTH"),
                          _s("s05", "read", "SELECT HEX(b), OCTET_LENGTH(b) FROM t", ["rows"])],
                         "写入成功（s02）；默认回读行断言 41 / 1（s03）；打开 PAD_CHAR_TO_FULL_LENGTH（s04）后回读行断言 41202020 / 4（s05）")],
         "criterion": "手册：PAD_CHAR_TO_FULL_LENGTH 使 CHAR 回读时补足空格；s03 与 s05 的行断言直接验证前后差异。"},
        # ---- fix-03 任务 21/22：补挂 unlinked.tsv 的 letter / empty / exact / multibyte 四个取值用例 ----
        {"slug": "short-values-roundtrip",
         "statement": "CHAR(4) 列在严格模式下写入 'A'、''、'ABCD' 与 '中' 均成功（语句未报错），"
                      "回读分别为 'A'、''、'ABCD' 与 '中'。",
         "conditions": {"type": "CHAR(4)", "declaration": "CHAR(4)（可空）",
                        "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                    "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
                        "inputs": "'A' / '' / 'ABCD' / '中'",
                        "charset": "utf8mb4", "collation": "utf8mb4_0900_ai_ci",
                        "connection_charset": "utf8mb4（@@character_set_client / @@character_set_connection）"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [_ev(_value_select(package, ["letter", "empty", "exact", "multibyte"]),
                         [_s("s02", "write", "INSERT INTO t VALUES"),
                          _s("s03", "read", "SELECT b FROM t", ["rows"])],
                         "四个取值写入成功（s02，判据只验证语句未报错）；"
                         "回读行断言分别为 'A'、''、'ABCD' 与 '中'（s03）")],
         "criterion": "手册 13.3.1 The CHAR and VARCHAR Types：不超过 M 个字符的字符串可写入 CHAR(M)，"
                      "检索时只去除尾随空格；这四个输入都不含尾随空格，回读应与写入相同。"
                      "步骤 s03 的行断言直接验证回读值。",
         "notes": ["只覆盖这四个具体输入，不是一般子句：不得据此推出「任意不超过 M 个字符的输入都原样回读」。",
                   "反例：同包 trailing-space-and-overflow 显示写入 'A   ' 后回读为 'A'（检索时去除尾随空格）。",
                   "'中' 的回读只支持当前连接字符集（utf8mb4）下的结果；本库没有做字符集转换对照，"
                   "不能推出「所有输入都不经字符集转换」。"]},
    ]
    return {
        "package": package,
        "type": {
            "name": "CHAR", "category": "string-fixed", "aliases": ["CHAR", "NCHAR", "NATIONAL CHAR"],
            "default_declaration": "CHAR(4)",
            "storage_bytes": {"value": "M × 字符集最大字节数（定长）", "source": "manual"},
            "range": {"rule": "最多 M 个字符", "source": "manual"},
            "parameters": [{"name": "M", "meaning": "字符数", "valid": [0, 255], "default": 1}],
            "modifiers": ["CHARACTER SET", "COLLATE", "BINARY", "NOT NULL", "DEFAULT"],
            "charset_applicable": True, "readback_expr": "b", "value_unit": "char",
            "notes": ["检索时去除尾随空格，除非 sql_mode 含 PAD_CHAR_TO_FULL_LENGTH"],
            "sources": MANUAL_STR,
        },
        "declarations": decls, "value_samples": values, "compare_samples": compare,
        "convert_samples": [], "special": special, "claims": claims,
        "notes": "CHAR：定长，M 0..255，默认 1。",
    }


def varchar_spec():
    package = "T-type-varchar"
    decls = [
        {"slug": "bare", "sql": "VARCHAR", "outcome": "reject", "error_class": "syntax", "basis": "VARCHAR 必须带长度"},
        {"slug": "m0", "sql": "VARCHAR(0)", "outcome": "accept",
         "metadata": {"data_type": "varchar", "column_type": "varchar(0)", "char_max": 0}},
        {"slug": "m255", "sql": "VARCHAR(255)", "outcome": "accept",
         "metadata": {"data_type": "varchar", "column_type": "varchar(255)", "char_max": 255}},
        {"slug": "charset-latin1", "sql": "VARCHAR(10) CHARACTER SET latin1", "outcome": "accept",
         "metadata": {"data_type": "varchar", "charset": "latin1"}},
        {"slug": "char-varying", "sql": "CHARACTER VARYING(10)", "outcome": "accept",
         "metadata": {"data_type": "varchar", "column_type": "varchar(10)"},
         "basis": "CHARACTER VARYING 是 VARCHAR 的同义词"},
        {"slug": "nvarchar", "sql": "NVARCHAR(10)", "outcome": "accept",
         "metadata": {"data_type": "varchar", "column_type": "varchar(10)"},
         "basis": "NVARCHAR 是 VARCHAR 的同义词并隐含 utf8mb3"},
        {"slug": "m65535", "sql": "VARCHAR(65535)", "outcome": "reject", "error_class": "column_length",
         "basis": "utf8mb4 下最大字符数为 65535/4=16383，超出报 1074"},
        {"slug": "m65536", "sql": "VARCHAR(65536)", "outcome": "reject", "error_class": "column_length", "basis": "M 上限 65535"},
    ]
    values = [
        {"slug": "letter", "literal": "'A'", "mode": "strict", "outcome": "accept",
         "declaration": "VARCHAR(4)", "readback": "A", "readback_kind": "str"},
        {"slug": "empty", "literal": "''", "mode": "strict", "outcome": "accept",
         "declaration": "VARCHAR(4)", "readback": "", "readback_kind": "str", "boundary": True},
        {"slug": "trailing-spaces", "literal": "'A   '", "mode": "strict", "outcome": "accept",
         "declaration": "VARCHAR(4)", "readback": "A   ", "readback_kind": "str", "boundary": True,
         "basis": "手册：VARCHAR 保留尾随空格"},
        {"slug": "exact", "literal": "'ABCD'", "mode": "strict", "outcome": "accept",
         "declaration": "VARCHAR(4)", "readback": "ABCD", "readback_kind": "str", "boundary": True},
        {"slug": "over-strict", "literal": "'ABCDE'", "mode": "strict", "outcome": "reject", "error_class": "data_too_long",
         "errno": 1406, "declaration": "VARCHAR(4)", "boundary": True},
        {"slug": "over-loose", "literal": "'ABCDE'", "mode": "loose", "outcome": "accept",
         "warnings": [1265], "declaration": "VARCHAR(4)", "readback": "ABCD", "readback_kind": "str",
         "boundary": True},
        {"slug": "multibyte", "literal": "'中'", "mode": "strict", "outcome": "accept",
         "declaration": "VARCHAR(4)", "readback": "中", "readback_kind": "str"},
        {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
         "declaration": "VARCHAR(4)", "readback": None, "readback_kind": "null", "boundary": True},
    ]
    compare = [{
        "slug": "no-pad-equality", "declaration": "VARCHAR(4)",
        "literals": ["'A'", "'A   '", "'a'"],
        "sql": "SELECT id FROM t WHERE b = 'A' ORDER BY id",
        "expect_rows": [[1], [3]],
        "basis": "默认排序规则 utf8mb4_0900_ai_ci 的 PAD_ATTRIBUTE 为 NO PAD：尾随空格参与比较；"
                 "大小写仍不敏感",
    }]
    special = [{
        "slug": "length-functions",
        "declaration": "VARCHAR(4)",
        "note": "多字节字符的字节长度与字符长度",
        "steps": [
            {"sql": "CREATE TABLE t (b VARCHAR(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             "expected": {}, "phase": "define"},
            {"sql": "INSERT INTO t VALUES ('中')", "expected": {}, "phase": "write"},
            {"sql": "SELECT OCTET_LENGTH(b), CHAR_LENGTH(b), HEX(b) FROM t",
             "expected": {"rows": [[{"kind": "int", "value": 3}, {"kind": "int", "value": 1},
                                    {"kind": "str", "value": "E4B8AD"}]]},
             "phase": "read", "basis": "utf8mb4 下 '中' 为 3 字节 1 字符"},
        ],
    }]
    claims = [
        {"slug": "declaration-forms",
         "statement": "VARCHAR 在 8.0.22 上必须带长度：省略长度的 VARCHAR 建表被拒绝并报 1064（syntax）；"
                      "VARCHAR(0) 与 VARCHAR(255) 被接受，COLUMN_TYPE 分别为 varchar(0) 与 varchar(255)；"
                      "CHARACTER VARYING(10) 与 NVARCHAR(10) 被接受并归一化为 varchar(10)；"
                      "VARCHAR(10) CHARACTER SET latin1 被接受且 CHARACTER_SET_NAME 为 latin1；"
                      "VARCHAR(65536) 被拒绝并报 1074（column_length）。",
         "conditions": {"type": "VARCHAR"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [
             _ev(_decl_select(package, ["m0", "m255", "charset-latin1", "char-varying", "nvarchar"]),
                 DECL_ACCEPT,
                 "五种声明的建表语句被接受（s01），元数据行断言各自的 COLUMN_TYPE 与字符集（s02）"),
             _ev(_decl_select(package, ["bare"]),
                 [_s("s01", "define", "CREATE TABLE t (b VARCHAR)", ["error_class"], 1064)],
                 "省略长度的 VARCHAR 建表被拒绝：判据为 syntax，实测错误号 1064（s01）"),
             _ev(_decl_select(package, ["m65536"]),
                 [_s("s01", "define", "CREATE TABLE t (b VARCHAR(65536)", ["error_class"], 1074)],
                 "VARCHAR(65536) 建表被拒绝：判据为 column_length，实测错误号 1074（s01）"),
         ],
         "criterion": "手册：VARCHAR(M) 的 M 范围与同义词；s02 的行断言与 s01 的错误类别判据直接验证声明结果。"},
        {"slug": "trailing-space-and-overflow",
         "statement": "VARCHAR(4) 在 8.0.22 上：写入 'A   ' 后回读为 'A   '（保留尾随空格）；"
                      "严格模式下写入 'ABCDE' 被拒绝并报 1406（data_too_long），表保持为空；"
                      "非严格模式下写入 'ABCDE' 成功并产生告警 1265，回读为 'ABCD'。",
         "conditions": {"type": "VARCHAR(4)"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [
             _ev(_value_select(package, ["trailing-spaces"]),
                 [_s("s02", "write", "INSERT INTO t VALUES"),
                  _s("s03", "read", "SELECT b FROM t", ["rows"])],
                 "写入 'A   ' 成功（s02），回读行断言为 'A   '（s03）"),
             _ev(_value_select(package, ["over-strict"]),
                 [_s("s02", "write", "INSERT INTO t VALUES", ["error_class"], 1406),
                  _s("s03", "read", "SELECT b FROM t", ["rows_count"])],
                 "严格模式写入 'ABCDE' 被拒绝，判据 data_too_long，实测 1406（s02）；回查表为空（s03）"),
             _ev(_value_select(package, ["over-loose"]),
                 [_s("s02", "write", "INSERT INTO t VALUES", ["warning_subset"]),
                  _s("s03", "read", "SELECT b FROM t", ["rows"])],
                 "非严格模式写入 'ABCDE' 成功并告警 1265（s02），回读行断言为 'ABCD'（s03）"),
         ],
         "criterion": "手册：VARCHAR 保留尾随空格；严格/非严格模式的超长处理。s02 的错误类别/告警判据与 s03 的行断言直接验证。"},
        {"slug": "length-functions",
         "statement": "utf8mb4 的 VARCHAR(4) 列写入 '中' 后，OCTET_LENGTH 为 3、CHAR_LENGTH 为 1、HEX 为 E4B8AD。",
         "conditions": {"type": "VARCHAR(4)", "charset": "utf8mb4"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "special-length-functions"},
         "evidence": [_ev({"scenario": "special-length-functions"},
                         [_s("s02", "write", "INSERT INTO t VALUES"),
                          _s("s03", "read", "SELECT OCTET_LENGTH(b), CHAR_LENGTH(b), HEX(b) FROM t", ["rows"])],
                         "写入 '中' 成功（s02）；长度与 HEX 的行断言为 3 / 1 / E4B8AD（s03）")],
         "criterion": "utf8mb4 编码下 '中' 为 3 字节 1 字符；步骤 s03 的行断言直接验证三个函数的结果。"},
        {"slug": "max-length",
         "statement": "VARCHAR(65535) 在 utf8mb4 默认字符集下建表被拒绝，报 1074（column_length）。",
         "conditions": {"type": "VARCHAR(65535)", "charset": "utf8mb4"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [_ev(_decl_select(package, ["m65535"]),
                         [_s("s01", "define", "CREATE TABLE t (b VARCHAR(65535)", ["error_class"], 1074)],
                         "VARCHAR(65535) 建表被拒绝：判据为 column_length，实测错误号 1074（s01）")],
         "criterion": "65535 ÷ 4 = 16383 为 utf8mb4 下单列可用字符数上限（手册）；"
                      "步骤 s01 断言 error_class=column_length 且实测错误号为 1074（错误信息中的 max 值不作为判据）。"},
        {"slug": "no-pad-comparison",
         "statement": "VARCHAR(4) 在默认排序规则 utf8mb4_0900_ai_ci 下：写入 'A'、'A   '、'a' 三行后，"
                      "SELECT id FROM t WHERE b = 'A' ORDER BY id 只返回 id 1 与 3"
                      "（尾随空格参与比较，大小写不敏感）。",
         "conditions": {"type": "VARCHAR(4)", "collation": "utf8mb4_0900_ai_ci"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "compare"},
         "evidence": [_ev({"scenario": "compare"},
                         [_s("s02", "write", "INSERT INTO t VALUES"),
                          _s("s03", "read", "SELECT id FROM t WHERE b = 'A'", ["rows"])],
                         "三行写入成功（s02）；等值查询的行断言只返回 id 1 与 3（s03）")],
         "criterion": "information_schema.COLLATIONS 中 utf8mb4_0900_ai_ci 的 PAD_ATTRIBUTE 为 NO PAD；"
                      "步骤 s03 的行断言直接验证比较结果。"},
        # ---- fix-03 任务 21/22：补挂 unlinked.tsv 的 letter / empty / exact / multibyte 四个取值用例 ----
        {"slug": "short-values-roundtrip",
         "statement": "VARCHAR(4) 列在严格模式下写入 'A'、''、'ABCD' 与 '中' 均成功（语句未报错），"
                      "回读分别为 'A'、''、'ABCD' 与 '中'。",
         "conditions": {"type": "VARCHAR(4)", "declaration": "VARCHAR(4)（可空）",
                        "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                    "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
                        "inputs": "'A' / '' / 'ABCD' / '中'",
                        "charset": "utf8mb4", "collation": "utf8mb4_0900_ai_ci",
                        "connection_charset": "utf8mb4（@@character_set_client / @@character_set_connection）"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [_ev(_value_select(package, ["letter", "empty", "exact", "multibyte"]),
                         [_s("s02", "write", "INSERT INTO t VALUES"),
                          _s("s03", "read", "SELECT b FROM t", ["rows"])],
                         "四个取值写入成功（s02，判据只验证语句未报错）；"
                         "回读行断言分别为 'A'、''、'ABCD' 与 '中'（s03）")],
         "criterion": "手册 13.3.1 The CHAR and VARCHAR Types：不超过 M 个字符的字符串可写入 VARCHAR(M)，"
                      "VARCHAR 保留尾随空格；这四个输入都不含尾随空格，回读应与写入相同。"
                      "步骤 s03 的行断言直接验证回读值。",
         "notes": ["只覆盖这四个具体输入，不是一般子句：不得据此推出「任意不超过 M 个字符的输入都原样回读」。",
                   "反例：同包 trailing-space-and-overflow 显示严格模式写入 'ABCDE' 的实测结果已由该用例另行记录、"
                   "非严格模式截断为 'ABCD'。",
                   "'中' 的回读只支持当前连接字符集（utf8mb4）下的结果；同包 length-functions 结论"
                   "已验证 '中' 的 OCTET_LENGTH=3 / CHAR_LENGTH=1 / HEX=E4B8AD，本结论不重复断言字节内容。"]},
    ]
    return {
        "package": package,
        "type": {
            "name": "VARCHAR", "category": "string-variable",
            "default_declaration": "VARCHAR(4)",
            "aliases": ["VARCHAR", "CHARACTER VARYING", "NVARCHAR", "NATIONAL VARCHAR"],
            "storage_bytes": {"value": "实际长度 + 长度前缀", "source": "manual"},
            "range": {"rule": "最多 M 个字符；M 上限 65535 且受行大小限制", "source": "manual"},
            "parameters": [{"name": "M", "meaning": "字符数", "valid": [0, 65535], "default": None}],
            "modifiers": ["CHARACTER SET", "COLLATE", "BINARY", "NOT NULL", "DEFAULT"],
            "charset_applicable": True, "readback_expr": "b", "value_unit": "char",
            "notes": ["保留尾随空格", "必须带长度"],
            "sources": MANUAL_VAR,
        },
        "declarations": decls, "value_samples": values, "compare_samples": compare,
        "convert_samples": [], "special": special, "claims": claims,
        "notes": "VARCHAR：变长，M 0..65535。",
    }


# fix-03 任务 23：binary 列的字符集与排序规则元数据判据。
# 依据：手册 §25.8 The INFORMATION_SCHEMA COLUMNS Table（8.0.22 期快照，SHA256 7420a562…）
# 「CHARACTER_SET_NAME / COLLATION_NAME：For character string columns」——二进制列不是字符列，故为 NULL；
# 8.0.22 源码 sql/dd/impl/system_views/columns.cc（SHA256 ca0f1cc2…）对 binary 字符集显式返回 NULL；
# EXTRA 为空串（列既非生成列也无 DEFAULT 表达式）。源码为候选判据，已在 8.0.22 隔离实例实测确认
# （reviews/fix-03/batch3/l23-probe.json）。
BINARY_METADATA_BASIS = (
    "手册 §25.8（CHARACTER_SET_NAME / COLLATION_NAME 仅对字符列有值）+ 8.0.22 源码 "
    "sql/dd/impl/system_views/columns.cc（binary 字符集返回 NULL）；源码为候选判据，"
    "已在 8.0.22 隔离实例实测确认")


def binary_spec(name, package, padded):
    decls = [
        {"slug": "bare", "sql": name,
         "outcome": "accept" if padded else "reject",
         "error_class": None if padded else "syntax",
         "metadata": {"data_type": name.lower(), "column_type": f"{name.lower()}(1)", "char_max": 1,
                      "charset": None, "collation": None, "extra": ""},
         "metadata_basis": BINARY_METADATA_BASIS,
         "basis": "手册：BINARY 省略长度等于 (1)" if padded else "VARBINARY 必须带长度"},

        {"slug": "m0", "sql": f"{name}(0)", "outcome": "accept",
         "metadata": {"data_type": name.lower(), "column_type": f"{name.lower()}(0)",
                      "charset": None, "collation": None, "extra": ""},
         "metadata_basis": BINARY_METADATA_BASIS},
        {"slug": "m255", "sql": f"{name}(255)", "outcome": "accept",
         "metadata": {"data_type": name.lower(), "column_type": f"{name.lower()}(255)",
                      "charset": None, "collation": None, "extra": ""},
         "metadata_basis": BINARY_METADATA_BASIS},
        ({"slug": "m256", "sql": f"{name}(256)", "outcome": "reject",
          "error_class": "column_length", "basis": "BINARY 上限 255"} if padded else
         {"slug": "m256", "sql": f"{name}(256)", "outcome": "accept",
          "metadata": {"data_type": name.lower(), "column_type": f"{name.lower()}(256)",
                       "charset": None, "collation": None, "extra": ""},
          "metadata_basis": BINARY_METADATA_BASIS,
          "basis": "手册：VARBINARY 上限 65535"}),
        {"slug": "not-null", "sql": f"{name}(4) NOT NULL", "outcome": "accept",
         "metadata": {"data_type": name.lower(), "is_nullable": "NO",
                      "charset": None, "collation": None, "extra": ""},
         "metadata_basis": BINARY_METADATA_BASIS},
    ]
    if padded:
        values = [
            {"slug": "letter", "literal": "'A'", "mode": "strict", "outcome": "accept",
             "declaration": f"{name}(4)", "readback": "41000000", "readback_kind": "str",
             "basis": "BINARY(4) 以 0x00 右补"},
            {"slug": "empty", "literal": "''", "mode": "strict", "outcome": "accept",
             "declaration": f"{name}(4)", "readback": "00000000", "readback_kind": "str",
             "boundary": True},
            {"slug": "trailing-zero", "literal": "X'4100'", "mode": "strict", "outcome": "accept",
             "declaration": f"{name}(4)", "readback": "41000000", "readback_kind": "str"},
            {"slug": "exact", "literal": "X'41424344'", "mode": "strict", "outcome": "accept",
             "declaration": f"{name}(4)", "readback": "41424344", "readback_kind": "str",
             "boundary": True},
            {"slug": "over-strict", "literal": "'ABCDE'", "mode": "strict", "outcome": "reject", "error_class": "data_too_long",
             "errno": 1406, "declaration": f"{name}(4)", "boundary": True},
            {"slug": "over-loose", "literal": "'ABCDE'", "mode": "loose", "outcome": "accept",
             "warnings": [1265], "declaration": f"{name}(4)", "readback": "41424344",
             "readback_kind": "str", "boundary": True},
            {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
             "declaration": f"{name}(4)", "readback": None, "readback_kind": "null", "boundary": True},
        ]
        compare = [{
            "slug": "padded-equality", "declaration": f"{name}(4)",
            "literals": ["'A'", "X'41000000'"],
            "sql": "SELECT id FROM t WHERE b = X'41000000' ORDER BY id",
            "expect_rows": [[1], [2]],
            "basis": "BINARY 比较按补齐后的字节进行",
        }]
    else:
        values = [
            {"slug": "letter", "literal": "'A'", "mode": "strict", "outcome": "accept",
             "declaration": f"{name}(4)", "readback": "41", "readback_kind": "str"},
            {"slug": "empty", "literal": "''", "mode": "strict", "outcome": "accept",
             "declaration": f"{name}(4)", "readback": "", "readback_kind": "str", "boundary": True},
            {"slug": "trailing-zero", "literal": "X'4100'", "mode": "strict", "outcome": "accept",
             "declaration": f"{name}(4)", "readback": "4100", "readback_kind": "str"},
            {"slug": "exact", "literal": "X'41424344'", "mode": "strict", "outcome": "accept",
             "declaration": f"{name}(4)", "readback": "41424344", "readback_kind": "str",
             "boundary": True},
            {"slug": "over-strict", "literal": "'ABCDE'", "mode": "strict", "outcome": "reject", "error_class": "data_too_long",
             "errno": 1406, "declaration": f"{name}(4)", "boundary": True},
            {"slug": "over-loose", "literal": "'ABCDE'", "mode": "loose", "outcome": "accept",
             "warnings": [1265], "declaration": f"{name}(4)", "readback": "41424344",
             "readback_kind": "str", "boundary": True},
            {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
             "declaration": f"{name}(4)", "readback": None, "readback_kind": "null", "boundary": True},
        ]
        compare = [{
            "slug": "byte-equality", "declaration": f"{name}(4)",
            "literals": ["'A'", "X'4100'"],
            "sql": "SELECT id FROM t WHERE b = X'4100' ORDER BY id",
            "expect_rows": [[2]],
            "basis": "VARBINARY 按字节比较，不补齐",
        }]
    if padded:
        declaration_forms = {
            "slug": "declaration-forms",
            "statement": f"{name} 在 8.0.22 上的声明：{name}（省略长度）、{name}(0)、{name}(255) 与 "
                         f"{name}(4) NOT NULL 的建表语句均被接受；省略长度时 COLUMN_TYPE 为 {name.lower()}(1)、"
                         f"CHARACTER_MAXIMUM_LENGTH 为 1，{name}(0)、{name}(255) 的 COLUMN_TYPE 分别为 "
                         f"{name.lower()}(0)、{name.lower()}(255)，NOT NULL 形式 IS_NULLABLE 为 NO；"
                         f"{name}(256) 被拒绝并报 1074（column_length）。",
            "conditions": {"type": name},
            "status": "verified", "assertion_scope": "declaration",
            "select": {"scenario": "declaration"},
            "evidence": [
                _ev(_decl_select(package, ["bare", "m0", "m255", "not-null"]), DECL_ACCEPT,
                    "四种声明的建表语句被接受（s01），元数据行断言各自的 COLUMN_TYPE 与 IS_NULLABLE（s02）"),
                _ev(_decl_select(package, ["m256"]),
                    [_s("s01", "define", f"CREATE TABLE t (b {name}(256)", ["error_class"], 1074)],
                    f"{name}(256) 建表被拒绝：判据为 column_length，实测错误号 1074（s01）"),
            ],
            "criterion": "手册：BINARY 的长度范围与默认值；s02 的行断言与 s01 的错误类别判据直接验证声明结果。",
        }
        padding_and_overflow = {
            "slug": "padding-and-overflow",
            "statement": f"{name}(4) 在 8.0.22 上以 0x00 右补至 4 字节：写入 'A' 回读 HEX 为 41000000，"
                         f"写入空串回读 HEX 为 00000000；严格模式下写入 'ABCDE' 被拒绝并报 1406（data_too_long），"
                         f"表保持为空；非严格模式下写入 'ABCDE' 成功并产生告警 1265，回读 HEX 为 41424344。",
            "conditions": {"type": f"{name}(4)"},
            "status": "verified", "assertion_scope": "behavior",
            "select": {"scenario": "value-boundary"},
            "evidence": [
                _ev(_value_select(package, ["letter", "empty"]),
                    [_s("s02", "write", "INSERT INTO t VALUES"),
                     _s("s03", "read", "SELECT HEX(b) FROM t", ["rows"])],
                    "写入 'A' 与空串成功（s02），回读 HEX 行断言分别为 41000000 与 00000000（s03）"),
                _ev(_value_select(package, ["trailing-zero"]),
                    [_s("s02", "write", "INSERT INTO t VALUES"),
                     _s("s03", "read", "SELECT HEX(b) FROM t", ["rows"])],
                    "写入 X'4100' 成功（s02），回读 HEX 行断言为 41000000："
                    "2 字节输入同样以 0x00 右补至 4 字节（s03）"),
                _ev(_value_select(package, ["over-strict"]),
                    [_s("s02", "write", "INSERT INTO t VALUES", ["error_class"], 1406),
                     _s("s03", "read", "SELECT HEX(b) FROM t", ["rows_count"])],
                    "严格模式写入 'ABCDE' 被拒绝，判据 data_too_long，实测 1406（s02）；回查表为空（s03）"),
                _ev(_value_select(package, ["over-loose"]),
                    [_s("s02", "write", "INSERT INTO t VALUES", ["warning_subset"]),
                     _s("s03", "read", "SELECT HEX(b) FROM t", ["rows"])],
                    "非严格模式写入 'ABCDE' 成功并告警 1265（s02），回读 HEX 行断言为 41424344（s03）"),
            ],
            "criterion": "手册：BINARY 补齐；严格/非严格模式超长处理。s02 的错误类别/告警判据与 s03 的行断言直接验证。",
        }
        comparison = {
            "slug": "comparison",
            "statement": f"{name}(4) 的比较按补齐后的字节进行：写入 'A' 与 X'41000000' 两行后，"
                         f"SELECT id FROM t WHERE b = X'41000000' ORDER BY id 返回 id 1 与 2。",
            "conditions": {"type": f"{name}(4)"},
            "status": "verified", "assertion_scope": "behavior",
            "select": {"scenario": "compare"},
            "evidence": [_ev({"scenario": "compare"},
                            [_s("s02", "write", "INSERT INTO t VALUES"),
                             _s("s03", "read", "SELECT id FROM t WHERE b = X'41000000'", ["rows"])],
                            "两行写入成功（s02）；等值查询的行断言返回 id 1 与 2（s03）")],
            "criterion": "二进制字符串按字节比较；BINARY 补齐后比较。步骤 s03 的行断言直接验证等值结果。",
        }
        metadata_charset_null = {
            "slug": "metadata-charset-null",
            "statement": f"{name} 列在 information_schema.COLUMNS 中 CHARACTER_SET_NAME 与 COLLATION_NAME 均为 NULL，"
                         f"EXTRA 为空串（本结论由省略长度的 {name} 声明用例的元数据步骤断言）。",
            "conditions": {"type": name},
            "status": "verified", "assertion_scope": "declaration",
            "select": {"scenario": "declaration"},
            "evidence": [_ev(_decl_select(package, ["bare"]), DECL_ACCEPT,
                            "声明被接受（s01）；元数据行断言 CHARACTER_SET_NAME / COLLATION_NAME 为 NULL、EXTRA 为空串（s02）")],
            "criterion": "二进制字符串列不携带字符集与排序规则；步骤 s02 的行断言直接验证。",
        }
    else:
        declaration_forms = {
            "slug": "declaration-forms",
            "statement": f"{name} 在 8.0.22 上必须带长度：省略长度的 {name} 建表被拒绝并报 1064（syntax）；"
                         f"{name}(0)、{name}(255)、{name}(256) 与 {name}(4) NOT NULL 的声明被接受，COLUMN_TYPE 分别为 "
                         f"{name.lower()}(0)、{name.lower()}(255)、{name.lower()}(256)，NOT NULL 形式 IS_NULLABLE 为 NO。",
            "conditions": {"type": name},
            "status": "verified", "assertion_scope": "declaration",
            "select": {"scenario": "declaration"},
            "evidence": [
                _ev(_decl_select(package, ["m0", "m255", "m256", "not-null"]), DECL_ACCEPT,
                    "四种声明的建表语句被接受（s01），元数据行断言各自的 COLUMN_TYPE 与 IS_NULLABLE（s02）"),
                _ev(_decl_select(package, ["bare"]),
                    [_s("s01", "define", f"CREATE TABLE t (b {name})", ["error_class"], 1064)],
                    f"省略长度的 {name} 建表被拒绝：判据为 syntax，实测错误号 1064（s01）"),
            ],
            "notes": [f"{name}(256) 的声明用例已按手册（{name} 上限 65535）修正为「被接受」并纳入本结论证据；"
                      f"若某次运行中该用例未按预期通过，发布器会按步骤级契约自动降级本结论。"],
            "criterion": "手册：VARBINARY 的长度范围与默认值；s02 的行断言与 s01 的错误类别判据直接验证声明结果。",
        }
        padding_and_overflow = {
            "slug": "padding-and-overflow",
            "statement": f"{name}(4) 在 8.0.22 上按原字节保存、不补齐：写入 'A' 回读 HEX 为 41，"
                         f"写入空串回读 HEX 为空串；严格模式下写入 'ABCDE' 被拒绝并报 1406（data_too_long），"
                         f"表保持为空；非严格模式下写入 'ABCDE' 成功并产生告警 1265，回读 HEX 为 41424344。",
            "conditions": {"type": f"{name}(4)"},
            "status": "verified", "assertion_scope": "behavior",
            "select": {"scenario": "value-boundary"},
            "evidence": [
                _ev(_value_select(package, ["letter", "empty"]),
                    [_s("s02", "write", "INSERT INTO t VALUES"),
                     _s("s03", "read", "SELECT HEX(b) FROM t", ["rows"])],
                    "写入 'A' 与空串成功（s02），回读 HEX 行断言分别为 41 与空串（s03）"),
                _ev(_value_select(package, ["trailing-zero"]),
                    [_s("s02", "write", "INSERT INTO t VALUES"),
                     _s("s03", "read", "SELECT HEX(b) FROM t", ["rows"])],
                    "写入 X'4100' 成功（s02），回读 HEX 行断言为 4100："
                    "尾随 0x00 字节按原字节保存、不补齐（s03）"),
                _ev(_value_select(package, ["exact"]),
                    [_s("s02", "write", "INSERT INTO t VALUES"),
                     _s("s03", "read", "SELECT HEX(b) FROM t", ["rows"])],
                    "写入 X'41424344' 成功（s02），回读 HEX 行断言为 41424344："
                    "等长 4 字节输入按原字节保存（s03）"),
                _ev(_value_select(package, ["over-strict"]),
                    [_s("s02", "write", "INSERT INTO t VALUES", ["error_class"], 1406),
                     _s("s03", "read", "SELECT HEX(b) FROM t", ["rows_count"])],
                    "严格模式写入 'ABCDE' 被拒绝，判据 data_too_long，实测 1406（s02）；回查表为空（s03）"),
                _ev(_value_select(package, ["over-loose"]),
                    [_s("s02", "write", "INSERT INTO t VALUES", ["warning_subset"]),
                     _s("s03", "read", "SELECT HEX(b) FROM t", ["rows"])],
                    "非严格模式写入 'ABCDE' 成功并告警 1265（s02），回读 HEX 行断言为 41424344（s03）"),
            ],
            "criterion": "手册：VARBINARY 不补齐；严格/非严格模式超长处理。s02 的错误类别/告警判据与 s03 的行断言直接验证。",
        }
        comparison = {
            "slug": "comparison",
            "statement": f"{name}(4) 的比较按字节进行且不补齐：写入 'A' 与 X'4100' 两行后，"
                         f"SELECT id FROM t WHERE b = X'4100' ORDER BY id 只返回 id 2。",
            "conditions": {"type": f"{name}(4)"},
            "status": "verified", "assertion_scope": "behavior",
            "select": {"scenario": "compare"},
            "evidence": [_ev({"scenario": "compare"},
                            [_s("s02", "write", "INSERT INTO t VALUES"),
                             _s("s03", "read", "SELECT id FROM t WHERE b = X'4100'", ["rows"])],
                            "两行写入成功（s02）；等值查询的行断言只返回 id 2（s03）")],
            "criterion": "二进制字符串按字节比较；VARBINARY 不补齐。步骤 s03 的行断言直接验证等值结果。",
        }
        metadata_charset_null = {
            "slug": "metadata-charset-null",
            "statement": f"{name} 列在 information_schema.COLUMNS 中 CHARACTER_SET_NAME 与 COLLATION_NAME 均为 NULL，"
                         f"EXTRA 为空串。",
            "conditions": {"type": name},
            "status": "observed", "assertion_scope": "declaration",
            "select": {"scenario": "declaration"},
            "notes": [f"fix-03 任务 23 已在 spec 中为 m0 / m255 / m256 / not-null 四个被接受的声明"
                      f"补上 CHARACTER_SET_NAME / COLLATION_NAME 为 NULL、EXTRA 为空串的元数据判据"
                      f"（依据见 BINARY_METADATA_BASIS）。",
                      "本轮未运行 tools.type_author、tools.claim_publish.publish 与 lab.mysql8022.run："
                      "catalog/8022/T-type-varbinary.json 与 claims/definitions/T-type-varbinary.json 尚未更新，"
                      "本结论状态须由集成人重新生成并复跑后重判，在此之前不得发布为 verified。"],
            "criterion": "二进制字符串列不携带字符集与排序规则（spec 已补可引用的断言步骤，待重生成后生效）。",
        }
    claims = [declaration_forms, padding_and_overflow, comparison, metadata_charset_null]
    return {
        "package": package,
        "type": {
            "name": name, "category": "binary-string",
            "aliases": [name],
            "default_declaration": f"{name}(4)",
            "storage_bytes": {"value": "M 字节（定长）" if padded else "实际长度 + 长度前缀",
                              "source": "manual"},
            "range": {"rule": "最多 M 字节", "source": "manual"},
            "parameters": [{"name": "M", "meaning": "字节数",
                            "valid": [0, 255] if padded else [0, 65535],
                            "default": 1 if padded else None}],
            "modifiers": ["NOT NULL", "DEFAULT"], "charset_applicable": False,
            "readback_expr": "HEX(b)", "value_unit": "byte",
            "notes": ["BINARY 以 0x00 补齐" if padded else "VARBINARY 不补齐"],
            "sources": MANUAL_BIN,
        },
        "declarations": decls, "value_samples": values, "compare_samples": compare,
        "convert_samples": [], "special": [], "claims": claims,
        "notes": f"{name}：{'定长补 0x00' if padded else '变长不补齐'}。",
    }


SPECS = [
    char_spec(),
    varchar_spec(),
    binary_spec("BINARY", "T-type-binary", True),
    binary_spec("VARBINARY", "T-type-varbinary", False),
]
