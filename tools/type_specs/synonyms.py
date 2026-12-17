"""类型同义词与别名声明的归一化（INTEGER / BOOL / SERIAL / REAL / NUMERIC / CHARACTER VARYING / NCHAR …）。"""

MANUAL = [{"type": "manual", "url": "https://dev.mysql.com/doc/refman/8.0/en/data-types.html",
           "note": "类型同义词与别名；SERIAL = BIGINT UNSIGNED NOT NULL AUTO_INCREMENT UNIQUE"}]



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


# 被接受的声明：建表语句本身 + information_schema.COLUMNS 元数据行断言
DECL_ACCEPT = [_s("s01", "define", "CREATE TABLE t (b "),
               _s("s02", "observe", "information_schema.COLUMNS", ["rows"])]


def synonyms_spec():
    package = "T-type-synonyms"
    decls = [
        {"slug": "integer", "sql": "INTEGER", "outcome": "accept",
         "metadata": {"data_type": "int", "column_type": "int"},
         "basis": "INTEGER 是 INT 的同义词"},
        {"slug": "bool", "sql": "BOOL", "outcome": "accept",
         "metadata": {"data_type": "tinyint", "column_type": "tinyint(1)"},
         "basis": "BOOL 是 TINYINT(1) 的同义词"},
        {"slug": "boolean", "sql": "BOOLEAN", "outcome": "accept",
         "metadata": {"data_type": "tinyint", "column_type": "tinyint(1)"}},
        {"slug": "serial", "sql": "SERIAL", "outcome": "accept",
         "metadata": {"data_type": "bigint", "column_type": "bigint unsigned",
                      "is_nullable": "NO", "extra": "auto_increment"},
         "basis": "SERIAL = BIGINT UNSIGNED NOT NULL AUTO_INCREMENT UNIQUE"},
        {"slug": "real", "sql": "REAL", "outcome": "accept",
         "metadata": {"data_type": "double", "column_type": "double"},
         "basis": "REAL 默认等于 DOUBLE（REAL_AS_FLOAT 模式下等于 FLOAT）"},
        {"slug": "double-precision", "sql": "DOUBLE PRECISION", "outcome": "accept",
         "metadata": {"data_type": "double", "column_type": "double"}},
        {"slug": "dec", "sql": "DEC", "outcome": "accept",
         "metadata": {"data_type": "decimal", "column_type": "decimal(10,0)"}},
        {"slug": "fixed", "sql": "FIXED", "outcome": "accept",
         "metadata": {"data_type": "decimal", "column_type": "decimal(10,0)"}},
        {"slug": "numeric", "sql": "NUMERIC", "outcome": "accept",
         "metadata": {"data_type": "decimal", "column_type": "decimal(10,0)"}},
        {"slug": "character", "sql": "CHARACTER", "outcome": "accept",
         "metadata": {"data_type": "char", "column_type": "char(1)"},
         "basis": "CHARACTER 是 CHAR 的同义词，省略长度等于 1"},
        {"slug": "char-varying", "sql": "CHAR VARYING(10)", "outcome": "accept",
         "metadata": {"data_type": "varchar", "column_type": "varchar(10)"}},
        {"slug": "character-varying", "sql": "CHARACTER VARYING(10)", "outcome": "accept",
         "metadata": {"data_type": "varchar", "column_type": "varchar(10)"}},
        {"slug": "nchar", "sql": "NCHAR(10)", "outcome": "accept",
         "metadata": {"data_type": "char", "column_type": "char(10)", "charset": "utf8"},
         "basis": "NCHAR 隐含 utf8mb3；8.0.22 中 utf8mb3 是 utf8 的输入别名"},
        {"slug": "nvarchar", "sql": "NVARCHAR(10)", "outcome": "accept",
         "metadata": {"data_type": "varchar", "column_type": "varchar(10)", "charset": "utf8"}},
        {"slug": "national-char", "sql": "NATIONAL CHAR(10)", "outcome": "accept",
         "metadata": {"data_type": "char", "column_type": "char(10)", "charset": "utf8"}},
        {"slug": "national-varchar", "sql": "NATIONAL VARCHAR(10)", "outcome": "accept",
         "metadata": {"data_type": "varchar", "column_type": "varchar(10)", "charset": "utf8"}},
    ]
    special = [{
        "slug": "serial-auto-increment",
        "declaration": "SERIAL",
        "note": "SERIAL 的自增与唯一约束",
        "steps": [
            {"sql": "CREATE TABLE t (b SERIAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             "expected": {}, "phase": "define"},
            {"sql": "INSERT INTO t VALUES (NULL), (NULL)", "expected": {}, "phase": "write"},
            {"sql": "SELECT b FROM t ORDER BY b",
             "expected": {"rows": [[{"kind": "int", "value": 1}], [{"kind": "int", "value": 2}]]},
             "phase": "read", "basis": "SERIAL 含 AUTO_INCREMENT，插入 NULL 自动取序号"},
            {"sql": "SELECT INDEX_NAME, NON_UNIQUE FROM information_schema.STATISTICS "
                    "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't'",
             "expected": {"rows": [[{"kind": "str", "value": "b"}, {"kind": "int", "value": 0}]]},
             "phase": "observe", "basis": "SERIAL 含 UNIQUE 约束，对应唯一索引"},
        ],
    }, {
        "slug": "bool-values",
        "declaration": "BOOL",
        "note": "BOOL 接受 0/1 之外的值",
        "steps": [
            {"sql": "CREATE TABLE t (b BOOL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             "expected": {}, "phase": "define"},
            {"sql": "INSERT INTO t VALUES (0), (1), (2), (-1)", "expected": {}, "phase": "write"},
            {"sql": "SELECT b FROM t ORDER BY b",
             "expected": {"rows": [[{"kind": "int", "value": -1}], [{"kind": "int", "value": 0}],
                                   [{"kind": "int", "value": 1}], [{"kind": "int", "value": 2}]]},
             "phase": "read", "basis": "BOOL 是 TINYINT(1)，不限制取值范围"},
        ],
    }]
    claims = [
        {"slug": "alias-normalization",
         "statement": "8.0.22 的类型同义词声明均被接受，并在 information_schema.COLUMNS 中归一化为："
                      "INTEGER→DATA_TYPE int、COLUMN_TYPE int；BOOL 与 BOOLEAN→tinyint / tinyint(1)；"
                      "SERIAL→bigint / bigint unsigned，IS_NULLABLE 为 NO、EXTRA 为 auto_increment；"
                      "REAL 与 DOUBLE PRECISION→double / double；DEC、FIXED 与 NUMERIC→decimal / decimal(10,0)；"
                      "CHARACTER→char / char(1)；CHAR VARYING(10) 与 CHARACTER VARYING(10)→varchar / varchar(10)；"
                      "NCHAR(10) 与 NATIONAL CHAR(10)→char / char(10) 且 CHARACTER_SET_NAME 为 utf8；"
                      "NVARCHAR(10) 与 NATIONAL VARCHAR(10)→varchar / varchar(10) 且 CHARACTER_SET_NAME 为 utf8。",
         "conditions": {"declarations": "类型同义词"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [_ev(_decl_select(package, [d["slug"] for d in decls]), DECL_ACCEPT,
                         "十六种同义词声明的建表语句被接受（s01），元数据行断言各自的 DATA_TYPE / COLUMN_TYPE / "
                         "IS_NULLABLE / EXTRA / CHARACTER_SET_NAME（s02）")],
         "criterion": "手册：各同义词的定义与归一化；步骤 s02 的行断言直接验证归一化结果。"},
        {"slug": "serial-behaviour",
         "statement": "SERIAL 列插入 NULL 两次后自增为 1、2；该列带有唯一索引（INDEX_NAME 为 b、NON_UNIQUE 为 0）。",
         "conditions": {"type": "SERIAL"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "special-serial-auto-increment"},
         "evidence": [_ev({"scenario": "special-serial-auto-increment"},
                         [_s("s02", "write", "INSERT INTO t VALUES"),
                          _s("s03", "read", "SELECT b FROM t ORDER BY b", ["rows"]),
                          _s("s04", "observe", "information_schema.STATISTICS", ["rows"])],
                         "两次插入 NULL 成功（s02）；回读行断言为 1、2（s03）；"
                         "information_schema.STATISTICS 行断言 INDEX_NAME=b、NON_UNIQUE=0（s04）")],
         "criterion": "SERIAL = BIGINT UNSIGNED NOT NULL AUTO_INCREMENT UNIQUE；"
                      "步骤 s03 与 s04 的行断言直接验证自增取值与唯一索引。"},
        {"slug": "bool-range",
         "statement": "BOOL（TINYINT(1)）不限制取值：写入 0、1、2、-1 后，SELECT b FROM t ORDER BY b "
                      "按 -1、0、1、2 的顺序原样回读。",
         "conditions": {"type": "BOOL"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "special-bool-values"},
         "evidence": [_ev({"scenario": "special-bool-values"},
                         [_s("s02", "write", "INSERT INTO t VALUES"),
                          _s("s03", "read", "SELECT b FROM t ORDER BY b", ["rows"])],
                         "四个值写入成功（s02）；回读行断言按 -1、0、1、2 排序返回（s03）")],
         "criterion": "BOOL 只是 TINYINT(1) 的同义词，取值范围与 TINYINT 相同；步骤 s03 的行断言直接验证回读值。"},
    ]
    return {
        "package": package,
        "type": {
            "name": "类型同义词", "category": "synonym", "contexts_enabled": False,
            "aliases": ["INTEGER", "BOOL", "BOOLEAN", "SERIAL", "REAL", "DOUBLE PRECISION",
                        "DEC", "FIXED", "NUMERIC", "CHARACTER", "CHAR VARYING",
                        "CHARACTER VARYING", "NCHAR", "NVARCHAR", "NATIONAL CHAR",
                        "NATIONAL VARCHAR"],
            "default_declaration": "INTEGER",
            "storage_bytes": {"value": "取决于归一化后的类型", "source": "manual"},
            "range": {"rule": "取决于归一化后的类型", "source": "manual"},
            "parameters": [], "modifiers": ["NOT NULL", "DEFAULT"],
            "charset_applicable": True, "readback_expr": "b", "value_unit": "none",
            "notes": ["本包只验证声明归一化与两个代表性行为"],
            "sources": MANUAL,
        },
        "declarations": decls, "value_samples": [], "compare_samples": [],
        "convert_samples": [], "special": special, "claims": claims,
        "notes": "类型同义词与别名的归一化。",
    }


SPECS = [synonyms_spec()]
