"""JSON 与空间类型（GEOMETRY / POINT / LINESTRING / POLYGON / MULTI* / GEOMETRYCOLLECTION）。"""

MANUAL_JSON = [{"type": "manual", "url": "https://dev.mysql.com/doc/refman/8.0/en/json.html",
                "note": "JSON 以二进制存储；非法 JSON 文本在严格模式报 3140"}]
MANUAL_GIS = [{"type": "manual", "url": "https://dev.mysql.com/doc/refman/8.0/en/spatial-types.html",
               "note": "空间类型按 WKB 存储；可用 SRID 属性"}]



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


def json_spec():
    package = "T-type-json"
    decls = [
        {"slug": "bare", "sql": "JSON", "outcome": "accept",
         "metadata": {"data_type": "json", "column_type": "json"},
         "basis": "手册：JSON 无参数"},
        {"slug": "with-length", "sql": "JSON(10)", "outcome": "reject", "error_class": "syntax", "basis": "JSON 不接受长度"},
        {"slug": "not-null", "sql": "JSON NOT NULL", "outcome": "accept",
         "metadata": {"data_type": "json", "is_nullable": "NO"}},
    ]
    values = [
        {"slug": "object", "literal": "'{\"a\":1}'", "mode": "strict", "outcome": "accept",
         "readback": "OBJECT", "readback_kind": "str"},
        {"slug": "array", "literal": "'[1,2]'", "mode": "strict", "outcome": "accept",
         "readback": "ARRAY", "readback_kind": "str"},
        {"slug": "integer", "literal": "'1'", "mode": "strict", "outcome": "accept",
         "readback": "INTEGER", "readback_kind": "str"},
        {"slug": "double", "literal": "'1.5'", "mode": "strict", "outcome": "accept",
         "readback": "DOUBLE", "readback_kind": "str"},
        {"slug": "string", "literal": "'\"s\"'", "mode": "strict", "outcome": "accept",
         "readback": "STRING", "readback_kind": "str"},
        {"slug": "boolean", "literal": "'true'", "mode": "strict", "outcome": "accept",
         "readback": "BOOLEAN", "readback_kind": "str"},
        {"slug": "json-null", "literal": "'null'", "mode": "strict", "outcome": "accept",
         "readback": "NULL", "readback_kind": "str", "boundary": True,
         "basis": "JSON 字面量 null 与 SQL NULL 不同"},
        {"slug": "sql-null", "literal": "NULL", "mode": "strict", "outcome": "accept",
         "readback": None, "readback_kind": "null", "boundary": True},
        {"slug": "invalid-strict", "literal": "'{'", "mode": "strict", "outcome": "reject", "error_class": "invalid_json",
         "errno": 3140, "boundary": True, "basis": "严格模式非法 JSON 报 3140"},
        {"slug": "invalid-loose", "literal": "'{'", "mode": "loose", "outcome": "either",
         "boundary": True, "basis": "非严格模式非法 JSON 的行为按观察记录"},
        {"slug": "duplicate-keys", "literal": "'{\"a\":1,\"a\":2}'", "mode": "strict",
         "outcome": "either", "basis": "重复键的保留规则按观察记录"},
    ]
    special = [{
        "slug": "storage-and-extract",
        "declaration": "JSON",
        "note": "JSON 的存储大小、键顺序与取值",
        "steps": [
            {"sql": "CREATE TABLE t (b JSON) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             "expected": {}, "phase": "define"},
            {"sql": "INSERT INTO t VALUES ('{\"b\":2,\"a\":1}')", "expected": {}, "phase": "write"},
            {"sql": "SELECT JSON_EXTRACT(b, '$.a'), JSON_KEYS(b) FROM t",
             "expected": {"rows": [[{"kind": "str", "value": "1"}, {"kind": "any", "value": None}]]},
             "phase": "read", "basis": "JSON_EXTRACT 取值；键顺序按观察记录"},
            {"sql": "SELECT JSON_VALID(b), JSON_STORAGE_SIZE(b) > 0 FROM t",
             "expected": {"rows": [[{"kind": "int", "value": 1}, {"kind": "int", "value": 1}]]},
             "phase": "read", "basis": "合法 JSON 的 JSON_VALID 为 1，存储大小大于 0"},
        ],
    }]
    def ev(levels, steps, note):
        """步骤级证据条目：按取值因子选中用例，再绑定具体步骤。"""
        return {"select": {"scenario": "value-boundary",
                           "factors_in": {f"fac.{package}.value":
                                          [f"lvl.{package}.value.{lv}" for lv in levels]}},
                "steps": steps, "note": note}

    write_ok = {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES"}

    read_type = {"step": "s03", "expect_phase": "read", "sql_contains": "JSON_TYPE(b)",
                 "criterion_keys": ["rows"]}

    claims = [
        {"slug": "declaration-forms",
         "statement": "JSON 在 8.0.22 上：JSON 与 JSON NOT NULL 的建表声明被接受，"
                      "information_schema.COLUMNS 中 DATA_TYPE 与 COLUMN_TYPE 均为 json，"
                      "NOT NULL 形式 IS_NULLABLE 为 NO；带长度参数的 JSON(10) 被拒绝并报 1064（syntax）。",
         "conditions": {"type": "JSON"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [
             _ev(_decl_select(package, ["bare", "not-null"]), DECL_ACCEPT,
                 "两种声明的建表语句被接受（s01），元数据行断言 DATA_TYPE / COLUMN_TYPE / IS_NULLABLE（s02）"),
             _ev(_decl_select(package, ["with-length"]),
                 [_s("s01", "define", "CREATE TABLE t (b JSON(10)", ["error_class"], 1064)],
                 "JSON(10) 建表被拒绝：判据为 syntax，实测错误号 1064（s01）"),
         ],
         "criterion": "手册：JSON 类型不接受长度参数；s02 的行断言与 s01 的错误类别判据直接验证声明结果。"},
        {"slug": "type-detection",
         "statement": "JSON 列按内容识别类型，JSON_TYPE(b) 回读为：对象→OBJECT、数组→ARRAY、"
                      "整数→INTEGER、小数→DOUBLE、字符串→STRING、布尔→BOOLEAN、"
                      "JSON 字面量 null→NULL。（SQL NULL 的回读没有独立判据，见 sql-null-observed。）",
         "conditions": {"type": "JSON", "declaration": "JSON（可空）", "sql_mode": "strict",
                        "inputs": "'{\"a\":1}' / '[1,2]' / '1' / '1.5' / '\"s\"' / 'true' / 'null'",
                        "readback": "JSON_TYPE(b)"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["object", "array", "integer", "double", "string", "boolean", "json-null"],
                         [write_ok, read_type],
                         "七种 JSON 值写入成功（s02），JSON_TYPE(b) 回读为对应类型名（s03 行断言）")],
         "criterion": "MySQL 8.0 手册 12.20.2 Functions That Return JSON Value Attributes："
                      "JSON_TYPE 的取值由 JSON 值类型唯一确定；步骤 s03 的行断言直接验证回读值。"},
        {"slug": "sql-null-observed",
         "statement": "向 JSON 列写入 SQL NULL 时语句成功且不报错；回读为 NULL 的步骤没有独立判据，"
                      "按观察记录，不作为已验证结论。",
         "conditions": {"type": "JSON", "declaration": "JSON（可空）", "sql_mode": "strict",
                        "input": "NULL", "readback": "JSON_TYPE(b)"},
         "status": "observed", "independent_criterion": False,
         "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["sql-null"], [write_ok, read_type],
                         "s02 写入成功；s03 回读步骤没有独立判据，只记录观察")],
         "criterion": "回读步骤 s03 的 expected 为 null，没有可独立推出的判据。"},
        {"slug": "invalid-json",
         "statement": "向 JSON 列写入非法 JSON 文本 '{'，在严格模式下被拒绝并报 3140。",
         "conditions": {"type": "JSON", "declaration": "JSON（可空）",
                        "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                    "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
                        "input": "'{'"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "value-boundary"},
         "evidence": [ev(["invalid-strict"],
                         [{"step": "s02", "expect_phase": "write",
                           "sql_contains": "INSERT INTO t VALUES", "actual_errno": 3140}],
                         "非法 JSON 文本写入在严格模式被拒绝，错误号 3140")],
         "criterion": "MySQL 8.0 手册 13.5 The JSON Data Type 与 5.1.11 Server SQL Modes："
                      "严格模式下非法 JSON 文本报 ER_INVALID_JSON_TEXT_IN_PARAM（3140）。"},
        {"slug": "key-order-observed",
         "statement": "JSON 对象的键顺序与重复键处理已实测记录，本库未给出独立判据。",
         "conditions": {"type": "JSON"},
         "status": "observed", "independent_criterion": False,
         "select": {"scenario": "value-boundary"},
         "criterion": "键顺序由内部二进制格式决定，没有可独立推出的判据。"},
        # ---- fix-03 任务 21/22：补挂 unlinked.tsv 的 storage-and-extract 用例（收窄后发布） ----
        {"slug": "storage-and-extract",
         "statement": "JSON 列写入 '{\"b\":2,\"a\":1}' 后：JSON_EXTRACT(b, '$.a') 回读为 JSON 文本 1"
                      "（客户端以字符串返回）；JSON_VALID(b) 为 1；JSON_STORAGE_SIZE(b) > 0 为 1。",
         "conditions": {"type": "JSON", "declaration": "裸类型 JSON（可空）",
                        "sql_mode": "instance-default", "input": "'{\"b\":2,\"a\":1}'",
                        "client": "PyMySQL（JSON 值以字符串返回）"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "special-storage-and-extract"},
         "evidence": [{"select": {"scenario": "special-storage-and-extract",
                                  "factors": {f"fac.{package}.special":
                                              f"lvl.{package}.special.storage-and-extract"}},
                       "steps": [{"step": "s02", "expect_phase": "write",
                                  "sql_contains": "INSERT INTO t VALUES"},
                                 {"step": "s03", "expect_phase": "read",
                                  "sql_contains": "JSON_EXTRACT(b, '$.a')",
                                  "criterion_keys": ["rows"]},
                                 {"step": "s04", "expect_phase": "read",
                                  "sql_contains": "JSON_STORAGE_SIZE(b) > 0",
                                  "criterion_keys": ["rows"]}],
                       "note": "写入成功（s02，判据只验证语句未报错）；s03 的行断言验证 "
                               "JSON_EXTRACT(b, '$.a') 为字符串 '1'（同一行中的 JSON_KEYS 在判据里为 any）；"
                               "s04 的行断言验证 JSON_VALID(b) 为 1 且 JSON_STORAGE_SIZE(b) > 0 为 1"}],
         "criterion": "MySQL 8.0 手册 14.17 JSON Functions：JSON_EXTRACT 按路径取值，"
                      "JSON_VALID 对合法 JSON 返回 1，JSON_STORAGE_SIZE 返回存储字节数；"
                      "步骤 s03 与 s04 的行断言直接验证结果。",
         "notes": ["收窄：s03 判据中 JSON_KEYS(b) 为 any，因此不写键顺序（与 key-order-observed 一致）；"
                   "s04 只断言 JSON_STORAGE_SIZE(b) > 0，不写具体字节数。",
                   "JSON_EXTRACT 的回读在判据中是字符串 '1'（客户端把 JSON 值作为字符串返回），"
                   "结论按此表述，不写「整数 1」。",
                   "反例：同包 invalid-json 显示非法 JSON 文本 '{' 在严格模式的实测结果已由该用例另行记录并报 3140。"]},
    ]
    return {
        "package": package,
        "type": {
            "name": "JSON", "category": "json", "aliases": ["JSON"],
            "default_declaration": "JSON",
            "storage_bytes": {"value": "二进制 JSON（变长）", "source": "manual"},
            "range": {"rule": "受 max_allowed_packet 与 LONGTEXT 上限约束", "source": "manual"},
            "parameters": [], "modifiers": ["NOT NULL", "DEFAULT"],
            "charset_applicable": False, "readback_expr": "JSON_TYPE(b)", "value_unit": "none",
            "notes": ["以二进制 JSON 存储", "JSON null 与 SQL NULL 不同"],
            "sources": MANUAL_JSON,
        },
        "declarations": decls, "value_samples": values, "compare_samples": [],
        "convert_samples": [], "special": special, "claims": claims,
        "notes": "JSON：二进制 JSON 存储。",
    }


SPATIAL = [
    ("GEOMETRY", "GEOMETRY", "POINT(1 1)", True),
    ("POINT", "POINT", "POINT(1 1)", True),
    ("LINESTRING", "LINESTRING", "LINESTRING(0 0,1 1)", True),
    ("POLYGON", "POLYGON", "POLYGON((0 0,1 0,1 1,0 0))", True),
    ("MULTIPOINT", "MULTIPOINT", "MULTIPOINT(0 0,1 1)", False),
    ("MULTILINESTRING", "MULTILINESTRING", "MULTILINESTRING((0 0,1 1))", False),
    ("MULTIPOLYGON", "MULTIPOLYGON", "MULTIPOLYGON(((0 0,1 0,1 1,0 0)))", False),
    ("GEOMETRYCOLLECTION", "GEOMETRYCOLLECTION", "GEOMETRYCOLLECTION(POINT(1 1))", False),
]


def spatial_spec(name, wkt, assert_roundtrip):
    package = f"T-type-{name.lower()}"
    data_type = "geomcollection" if name == "GEOMETRYCOLLECTION" else name.lower()
    decls = [
        {"slug": "bare", "sql": name, "outcome": "accept",
         "metadata": {"data_type": data_type, "column_type": data_type},
         "basis": "GEOMETRYCOLLECTION 的 DATA_TYPE 归一化为 geomcollection"
                  if name == "GEOMETRYCOLLECTION" else ""},
        {"slug": "srid", "sql": f"{name} SRID 4326", "outcome": "accept",
         "metadata": {"data_type": data_type},
         "basis": "8.0 支持 SRID 列属性"},
        {"slug": "not-null", "sql": f"{name} NOT NULL", "outcome": "accept",
         "metadata": {"data_type": data_type, "is_nullable": "NO"}},
    ]
    values = [
        {"slug": "wkt", "literal": f"ST_GeomFromText('{wkt}')", "mode": "strict",
         "outcome": "accept",
         "readback": wkt if assert_roundtrip else None,
         "readback_kind": "str" if assert_roundtrip else "str",
         "basis": "WKT 往返" if assert_roundtrip else "WKT 往返的输出形式按观察记录"},
        {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
         "readback": None, "readback_kind": "null", "boundary": True},
        {"slug": "invalid-wkt", "literal": "ST_GeomFromText('NOT A GEOMETRY')", "mode": "strict",
         "outcome": "either", "boundary": True, "basis": "非法 WKT 的行为按观察记录"},
    ]
    if name != "GEOMETRY":
        values.append({
            "slug": "wrong-geometry-type",
            "literal": "ST_GeomFromText('LINESTRING(0 0,1 1)')" if name != "LINESTRING"
            else "ST_GeomFromText('POINT(1 1)')",
            "mode": "strict", "outcome": "either", "boundary": True,
            "basis": "类型不匹配时的行为按观察记录"})
    special = [{
        "slug": "srid-and-geomtype",
        "declaration": name,
        "note": "空间类型的 SRID 与几何类型",
        "steps": [
            {"sql": f"CREATE TABLE t (b {name}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             "expected": {}, "phase": "define"},
            {"sql": f"INSERT INTO t VALUES (ST_GeomFromText('{wkt}'))", "expected": {}, "phase": "write"},
            {"sql": "SELECT ST_SRID(b), ST_GeometryType(b) FROM t",
             "expected": {"rows": [[{"kind": "int", "value": 0}, {"kind": "any", "value": None}]]},
             "phase": "read",
             "basis": "未指定 SRID 时为 0；ST_GeometryType 的返回形式按观察记录"},
        ],
    }, {
        "slug": "geomtype-function-missing",
        "declaration": name,
        "note": "ST_GeomType 在 8.0.22 上不存在",
        "expect": "reject",
        "steps": [
            {"sql": f"CREATE TABLE t (b {name}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             "expected": {}, "phase": "define"},
            {"sql": f"INSERT INTO t VALUES (ST_GeomFromText('{wkt}'))", "expected": {}, "phase": "write"},
            {"sql": "SELECT ST_GeomType(b) FROM t", "expected": {"errno": 1305}, "phase": "read",
             "basis": "8.0.22 不存在 ST_GeomType 函数（应为 ST_GeometryType）"},
        ],
    }]
    claims = [
        {"slug": "declaration-forms",
         "statement": f"{name}、{name} SRID 4326 与 {name} NOT NULL 的建表声明均被接受："
                      f"bare 形式 DATA_TYPE 与 COLUMN_TYPE 均为 {data_type}，"
                      f"SRID 形式 DATA_TYPE 为 {data_type}，"
                      f"NOT NULL 形式 DATA_TYPE 为 {data_type} 且 IS_NULLABLE 为 NO。",
         "conditions": {"type": name},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [_ev(_decl_select(package, ["bare", "srid", "not-null"]), DECL_ACCEPT,
                         "三种声明的建表语句被接受（s01），元数据行断言 DATA_TYPE / COLUMN_TYPE / IS_NULLABLE（s02）")],
         "criterion": "手册：空间类型与 SRID 属性；步骤 s02 的行断言直接验证声明结果。"},
        {"slug": "srid-default",
         "statement": f"{name} 列写入 ST_GeomFromText('{wkt}') 后，ST_SRID(b) 为 0；"
                      f"同一查询中的 ST_GeometryType(b) 可被调用并返回一行（其返回值未设判据）。",
         "conditions": {"type": name},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "special-srid-and-geomtype"},
         "evidence": [_ev({"scenario": "special-srid-and-geomtype"},
                         [_s("s02", "write", "INSERT INTO t VALUES"),
                          _s("s03", "read", "SELECT ST_SRID(b), ST_GeometryType(b) FROM t", ["rows"])],
                         "写入成功（s02）；回读行断言 ST_SRID(b) 为 0，且含 ST_GeometryType(b) 的查询返回一行（s03）")],
         "criterion": "手册：未指定 SRID 的几何对象 SRID 为 0；步骤 s03 的行断言直接验证 ST_SRID 的返回值。"},
        {"slug": "geomtype-function-missing",
         "statement": f"在 {name} 列上调用 ST_GeomType(b) 在 8.0.22 上报 1305（函数不存在）。",
         "conditions": {"type": name, "function": "ST_GeomType"},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "special-geomtype-function-missing"},
         "evidence": [_ev({"scenario": "special-geomtype-function-missing"},
                         [_s("s02", "write", "INSERT INTO t VALUES"),
                          _s("s03", "read", "SELECT ST_GeomType(b) FROM t", ["errno"], 1305)],
                         "写入成功（s02）；调用 ST_GeomType(b) 的步骤判据为 errno=1305，实测错误号一致（s03）")],
         "criterion": "函数名不存在时服务器报 1305；步骤 s03 的错误号判据直接验证。"},
    ]
    if assert_roundtrip:
        claims.append({
            "slug": "wkt-roundtrip",
            "statement": f"{name} 写入 ST_GeomFromText('{wkt}') 后，ST_AsText(b) 回读为 '{wkt}'。",
            "conditions": {"type": name, "declaration": f"{name}（可空，未指定 SRID）",
                           "sql_mode": "strict", "input": f"ST_GeomFromText('{wkt}')",
                           "readback": "ST_AsText(b)"},
            "status": "verified", "assertion_scope": "behavior",
            "select": {"scenario": "value-boundary"},
            "evidence": [{"select": {"scenario": "value-boundary",
                                     "factors": {f"fac.{package}.value":
                                                 f"lvl.{package}.value.wkt"}},
                          "steps": [{"step": "s02", "expect_phase": "write",
                                     "sql_contains": "INSERT INTO t VALUES"},
                                    {"step": "s03", "expect_phase": "read",
                                     "sql_contains": "ST_AsText(b)", "criterion_keys": ["rows"]}],
                          "note": "写入成功（s02），ST_AsText(b) 回读为同一 WKT（s03 行断言）"}],
            "criterion": "MySQL 8.0 手册 13.4.1 Spatial Data Types 与 12.16.2 Functions That "
                         "Create Geometry Values from WKT Values：WKT 文本与内部表示一一对应，"
                         "ST_AsText 输出同一 WKT；步骤 s03 的行断言直接验证回读值。"})
    else:
        claims.append({
            "slug": "wkt-roundtrip-observed",
            "statement": f"{name} 的 WKT 往返输出形式已实测记录，本库未给出独立判据。",
            "conditions": {"type": name},
            "status": "observed", "independent_criterion": False,
            "assertion_scope": "behavior",
            "select": {"scenario": "value-boundary"},
            "evidence": [_ev(_value_select(package, ["wkt"]),
                            [_s("s02", "write", "INSERT INTO t VALUES"),
                             _s("s03", "read", "SELECT ST_AsText(b) FROM t")],
                            "写入成功（s02）；回读步骤 s03 没有独立判据（expected 为 null），只记录观察")],
            "criterion": "MULTI 与集合类型的 WKT 输出形式没有可独立推出的判据。"})
    return {
        "package": package,
        "type": {
            "name": name, "category": "spatial", "aliases": [name],
            "default_declaration": name, "context_value": f"ST_GeomFromText('{wkt}')",
            "storage_bytes": {"value": "WKB 变长", "source": "manual"},
            "range": {"rule": "坐标范围取决于 SRID", "source": "manual"},
            "parameters": [{"name": "SRID", "meaning": "空间参考系", "valid": None, "default": 0}],
            "modifiers": ["SRID", "NOT NULL", "DEFAULT"],
            "charset_applicable": False, "readback_expr": "ST_AsText(b)", "value_unit": "none",
            "notes": ["按 WKB 存储", "可用 ST_GeomFromText / ST_AsText 读写"],
            "sources": MANUAL_GIS,
        },
        "declarations": decls, "value_samples": values, "compare_samples": [],
        "convert_samples": [], "special": special, "claims": claims,
        "notes": f"{name}：空间类型。",
    }


SPECS = [json_spec()] + [spatial_spec(n, wkt, ok) for n, _, wkt, ok in SPATIAL]
