"""BLOB 与 TEXT 系列：TINYBLOB/BLOB/MEDIUMBLOB/LONGBLOB、TINYTEXT/TEXT/MEDIUMTEXT/LONGTEXT。"""

MANUAL_BLOB = [{"type": "manual", "url": "https://dev.mysql.com/doc/refman/8.0/en/blob.html",
                "note": "TINYBLOB 255、BLOB 65535、MEDIUMBLOB 16777215、LONGBLOB 4294967295 字节；"
                        "BLOB(M) 映射到能容纳 M 字节的最小类型"}]
MANUAL_TEXT = [{"type": "manual", "url": "https://dev.mysql.com/doc/refman/8.0/en/blob.html",
                "note": "TEXT 系列上限以字节计并受字符集影响；TEXT(M) 映射到最小类型"}]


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


SIZES = {"TINY": 255, "": 65535, "MEDIUM": 16777215, "LONG": 4294967295}


def blob_spec(name, package, max_bytes, testable_max, category="blob"):
    is_text = category == "text"
    decls = [
        {"slug": "bare", "sql": name, "outcome": "accept",
         "metadata": {"data_type": name.lower(), "column_type": name.lower(),
                      "char_octet": max_bytes,
                      "charset": None if not is_text else "utf8mb4"},
         "basis": "手册：上限字节数"},
        {"slug": "not-null", "sql": f"{name} NOT NULL", "outcome": "accept",
         "metadata": {"data_type": name.lower(), "is_nullable": "NO"}},
    ]
    if is_text:
        decls += [
            {"slug": "charset-latin1", "sql": f"{name} CHARACTER SET latin1", "outcome": "accept",
             "metadata": {"data_type": name.lower(), "charset": "latin1"}},
            {"slug": "charset-binary", "sql": f"{name} CHARACTER SET binary", "outcome": "accept",
             "metadata": {"data_type": name.lower().replace("text", "blob"),
                          "column_type": name.lower().replace("text", "blob"),
                          "charset": None, "collation": None},
             "basis": "手册：TEXT 指定 binary 字符集后等同对应的 BLOB 类型"},
        ]
    values = [
        {"slug": "small", "literal": "'A'", "mode": "strict", "outcome": "accept",
         "readback": 1, "readback_kind": "int"},
        {"slug": "empty", "literal": "''", "mode": "strict", "outcome": "accept",
         "readback": 0, "readback_kind": "int", "boundary": True},
        {"slug": "null", "literal": "NULL", "mode": "strict", "outcome": "accept",
         "readback": None, "readback_kind": "null", "boundary": True},
        {"slug": "one-megabyte", "literal": "REPEAT('A', 1000000)", "mode": "strict",
         "outcome": "accept" if max_bytes >= 1000000 else "reject",
         "readback": 1000000 if max_bytes >= 1000000 else None,
         "readback_kind": "int",
         "basis": "1 MB 写入用于确认大对象路径" if max_bytes >= 1000000 else "上限小于 1 MB"},
    ]
    if max_bytes <= 1000000:
        values[-1]["errno"] = 1406
    if testable_max:
        values += [
            {"slug": "max", "literal": f"REPEAT('A', {max_bytes})", "mode": "strict",
             "outcome": "accept", "readback": max_bytes, "readback_kind": "int", "boundary": True,
             "basis": "手册：上限字节数"},
            {"slug": "over-max-strict", "literal": f"REPEAT('A', {max_bytes + 1})", "mode": "strict",
             "outcome": "reject", "errno": 1406, "error_class": "data_too_long", "boundary": True,
             "basis": "严格模式超长报 1406"},
            {"slug": "over-max-loose", "literal": f"REPEAT('A', {max_bytes + 1})", "mode": "loose",
             "outcome": "accept", "warnings": [1265], "readback": max_bytes,
             "readback_kind": "int", "boundary": True,
             "basis": "非严格模式截断到上限并告警 1265"},
        ]
    special = [{
        "slug": "content-and-lengths",
        "declaration": name,
        "note": "内容与长度函数",
        "steps": [
            {"sql": f"CREATE TABLE t (b {name}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             "expected": {}, "phase": "define"},
            {"sql": "INSERT INTO t VALUES ('中')", "expected": {}, "phase": "write"},
            {"sql": "SELECT OCTET_LENGTH(b), CHAR_LENGTH(b), HEX(b) FROM t",
             "expected": {"rows": [[{"kind": "int", "value": 3}, {"kind": "int", "value": 1},
                                    {"kind": "str", "value": "E4B8AD"}]]}
             if is_text else
             {"rows": [[{"kind": "int", "value": 3}, {"kind": "int", "value": 3},
                        {"kind": "str", "value": "E4B8AD"}]]},
             "phase": "read",
             "basis": "utf8mb4 下 '中' 为 3 字节 1 字符；二进制列 CHAR_LENGTH 按字节计"},
        ],
    }]
    blob_name = name.lower().replace("text", "blob")
    claims = [
        {"slug": "charset-binary-normalization",
         "statement": f"{name} CHARACTER SET binary 在 8.0.22 上被接受并归一化为 {blob_name}："
                      f"information_schema.COLUMNS 中 DATA_TYPE 与 COLUMN_TYPE 均为 {blob_name}，"
                      f"CHARACTER_SET_NAME 与 COLLATION_NAME 均为 NULL。",
         "conditions": {"type": f"{name} CHARACTER SET binary"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [_ev(_decl_select(package, ["charset-binary"]), DECL_ACCEPT,
                         "声明被接受（s01）；元数据行断言归一化后的 DATA_TYPE / COLUMN_TYPE 与 NULL 字符集（s02）")],
         "criterion": "手册：文本类型指定 binary 字符集后等同对应的二进制类型；步骤 s02 的行断言直接验证。"}
        if is_text else None,
        {"slug": "declaration-forms",
         "statement": (
             f"{name}、{name} NOT NULL 与 {name} CHARACTER SET latin1 的声明均被接受："
             f"bare 形式 DATA_TYPE 与 COLUMN_TYPE 均为 {name.lower()}，CHARACTER_OCTET_LENGTH 为 {max_bytes}，"
             f"CHARACTER_SET_NAME 为 utf8mb4；NOT NULL 形式 IS_NULLABLE 为 NO；"
             f"latin1 形式 DATA_TYPE 为 {name.lower()}、CHARACTER_SET_NAME 为 latin1。"
             if is_text else
             f"{name} 与 {name} NOT NULL 的声明均被接受：bare 形式 DATA_TYPE 与 COLUMN_TYPE 均为 "
             f"{name.lower()}，CHARACTER_OCTET_LENGTH 为 {max_bytes}，CHARACTER_SET_NAME 为 NULL；"
             f"NOT NULL 形式 IS_NULLABLE 为 NO。"),
         "conditions": {"type": name},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [_ev(_decl_select(package, ["bare", "not-null"] + (["charset-latin1"] if is_text else [])),
                         DECL_ACCEPT,
                         "各声明的建表语句被接受（s01），元数据行断言 DATA_TYPE / COLUMN_TYPE / "
                         "CHARACTER_OCTET_LENGTH / 字符集 / IS_NULLABLE（s02）")],
         "criterion": "手册给出的上限字节数与声明形式；步骤 s02 的行断言直接验证声明结果。"},
        {"slug": "content-and-lengths",
         "statement": f"{name} 写入 '中' 后 OCTET_LENGTH 为 3、CHAR_LENGTH 为 "
                      + ("1" if is_text else "3（按字节计）")
                      + "、HEX 为 E4B8AD。",
         "conditions": {"type": name},
         "status": "verified", "assertion_scope": "behavior",
         "select": {"scenario": "special-content-and-lengths"},
         "evidence": [_ev({"scenario": "special-content-and-lengths"},
                         [_s("s02", "write", "INSERT INTO t VALUES"),
                          _s("s03", "read", "SELECT OCTET_LENGTH(b), CHAR_LENGTH(b), HEX(b) FROM t", ["rows"])],
                         "写入 '中' 成功（s02）；长度与 HEX 的行断言（s03）")],
         "criterion": "utf8mb4 编码与二进制列的长度语义；步骤 s03 的行断言直接验证三个函数的结果。"},
    ]
    claims = [c for c in claims if c]
    # ---- fix-03 任务 21/22：16 条只查 OCTET_LENGTH 的 BLOB/TEXT 候选 ----
    # 这两条用例的回读只有 OCTET_LENGTH(b)，没有 HEX，也没有「同长度不同内容」对照，
    # 因此只发布长度，不写「按原字节保存 / 字节不变 / 不补齐」。
    claims.append({
        "slug": "length-small-and-empty",
        "statement": f"{name} 列在严格模式下写入 'A' 后 OCTET_LENGTH(b) 回读为 1，"
                     "写入空串 '' 后 OCTET_LENGTH(b) 回读为 0。",
        "conditions": dict({"type": name, "declaration": f"裸类型 {name}（可空）",
                            "sql_mode": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
                                        "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
                            "inputs": "'A' / ''", "readback": "OCTET_LENGTH(b)"},
                           **({"charset": "utf8mb4",
                               "connection_charset": "utf8mb4（@@character_set_client / "
                                                     "@@character_set_connection）"}
                              if is_text else {})),
        "status": "verified", "assertion_scope": "behavior",
        "select": {"scenario": "value-boundary"},
        "evidence": [_ev(_value_select(package, ["small", "empty"]),
                         [_s("s02", "write", "INSERT INTO t VALUES"),
                          _s("s03", "read", "SELECT OCTET_LENGTH(b) FROM t", ["rows"])],
                         "写入 'A' 与 '' 成功（s02，判据只验证语句未报错）；"
                         "回读 OCTET_LENGTH 的行断言分别为 1 与 0（s03）")],
        "criterion": f"手册：{name} 的长度以字节计，OCTET_LENGTH 返回值的字节数；"
                     "步骤 s03 的行断言直接验证长度。",
        "notes": ["只断言长度：这两条用例的回读只有 OCTET_LENGTH(b)，没有 HEX，"
                  "也没有「同长度不同内容」的对照，因此不写「按原字节保存 / 字节不变 / 不补齐」。",
                  "补测建议：若要发布字节内容不变的命题，需要在计划中补 HEX(b) 回读与"
                  "同长度不同内容的对照用例并重新执行（本次未执行，不在结论范围内）。",
                  "反例与旁证：同包 content-and-lengths 结论已验证写入 '中' 后 HEX 为 E4B8AD，"
                  "但那是另一个输入，不能替代本结论的字节内容断言。"]})
    if testable_max:
        claims.append({
            "slug": "size-limit",
            "statement": (
                f"{name} 在 8.0.22 上可写入恰好 {max_bytes} 字节（OCTET_LENGTH 回读为 {max_bytes}）；"
                f"{max_bytes + 1} 字节在严格模式被拒绝并报 1406（data_too_long），表保持为空；"
                f"非严格模式写入 {max_bytes + 1} 字节成功并产生告警 1265，"
                f"OCTET_LENGTH 回读为 {max_bytes}；"
                + (f"1,000,000 字节（小于上限 {max_bytes}）在严格模式写入成功，"
                   "OCTET_LENGTH 回读为 1,000,000。"
                   if max_bytes >= 1000000 else
                   "1,000,000 字节（远大于上限）在严格模式同样被拒绝并报 1406，表保持为空。")),
            "notes": ["fix-03 任务 22 合并：unlinked.tsv 的 one-megabyte 用例并入本结论，"
                      "表述与证据同时覆盖 max+1 字节与 1,000,000 字节两种超限输入"
                      "（或上限以内的 1 MB 写入）。"],
            "conditions": {"type": name},
            "status": "verified", "assertion_scope": "behavior",
            "select": {"scenario": "value-boundary"},
            "evidence": [
                _ev(_value_select(package, ["max"]),
                    [_s("s02", "write", "INSERT INTO t VALUES"),
                     _s("s03", "read", "SELECT OCTET_LENGTH(b) FROM t", ["rows"])],
                    f"写入恰好 {max_bytes} 字节成功（s02），回读 OCTET_LENGTH 行断言为 {max_bytes}（s03）"),
                _ev(_value_select(package, ["over-max-strict"]),
                    [_s("s02", "write", "INSERT INTO t VALUES", ["error_class"], 1406),
                     _s("s03", "read", "SELECT OCTET_LENGTH(b) FROM t", ["rows_count"])],
                    f"严格模式写入 {max_bytes + 1} 字节被拒绝，判据 data_too_long，实测 1406（s02）；回查表为空（s03）"),
                _ev(_value_select(package, ["over-max-loose"]),
                    [_s("s02", "write", "INSERT INTO t VALUES", ["warning_subset"]),
                     _s("s03", "read", "SELECT OCTET_LENGTH(b) FROM t", ["rows"])],
                    f"非严格模式写入 {max_bytes + 1} 字节成功并告警 1265（s02），"
                    f"回读 OCTET_LENGTH 行断言为 {max_bytes}（s03）"),
                # fix-03 任务 22：并入 one-megabyte 用例（1 MB 被拒或被接受，取决于上限）
                (_ev(_value_select(package, ["one-megabyte"]),
                     [_s("s02", "write", "INSERT INTO t VALUES"),
                      _s("s03", "read", "SELECT OCTET_LENGTH(b) FROM t", ["rows"])],
                     "fix-03 任务 22 并入：严格模式写入 1,000,000 字节成功（s02，判据只验证语句未报错），"
                     "回读 OCTET_LENGTH 行断言为 1000000（s03）")
                 if max_bytes >= 1000000 else
                 _ev(_value_select(package, ["one-megabyte"]),
                     [_s("s02", "write", "INSERT INTO t VALUES", ["errno"], 1406),
                      _s("s03", "read", "SELECT OCTET_LENGTH(b) FROM t", ["rows_count"])],
                     "fix-03 任务 22 并入：严格模式写入 1,000,000 字节被拒绝：判据 errno=1406，"
                     "实测 1406（s02）；回查表为空（s03）")),
            ],
            "criterion": "手册给出的上限字节数与严格/非严格模式规则；s02 的错误类别/告警判据与 s03 的行断言直接验证。"})
    else:
        claims.append({
            "slug": "size-limit-not-executed",
            "statement": f"{name} 的上限（{max_bytes} 字节）未在本库执行：1 MB 写入已验证，"
                         "上限边界属于未覆盖。",
            "conditions": {"type": name},
            "status": "observed", "independent_criterion": False,
            "assertion_scope": "behavior",
            "select": {"scenario": "value-boundary"},
            "evidence": [_ev(_value_select(package, ["one-megabyte"]),
                            [_s("s02", "write", "INSERT INTO t VALUES"),
                             _s("s03", "read", "SELECT OCTET_LENGTH(b) FROM t", ["rows"])],
                            "1 MB 写入成功（s02），回读 OCTET_LENGTH 行断言为 1000000（s03）；"
                            "本结论只记录已执行的部分，上限边界没有可引用的步骤")],
            "criterion": "上限值过大，未执行边界测试；已执行部分由 s02/s03 支撑，边界部分保持 observed。"})
    return {
        "package": package,
        "type": {
            "name": name, "category": "text" if is_text else "blob",
            "aliases": [name],
            "storage_bytes": {"value": f"最多 {max_bytes} 字节 + 长度前缀", "source": "manual"},
            "range": {"rule": f"最多 {max_bytes} 字节", "source": "manual"},
            "parameters": [{"name": "M", "meaning": "映射到能容纳 M 字节的最小类型",
                            "valid": None, "default": None}],
            "modifiers": ["CHARACTER SET", "COLLATE", "NOT NULL", "DEFAULT"] if is_text
            else ["NOT NULL", "DEFAULT"],
            "charset_applicable": is_text,
            "readback_expr": "OCTET_LENGTH(b)", "value_unit": "byte",
            "notes": [f"上限 {max_bytes} 字节"],
            "sources": MANUAL_TEXT if is_text else MANUAL_BLOB,
        },
        "declarations": decls, "value_samples": values, "compare_samples": [],
        "convert_samples": [], "special": special, "claims": claims,
        "notes": f"{name}：最多 {max_bytes} 字节。",
    }


def blob_m_mapping_spec():
    """BLOB(M) / TEXT(M) 到具体类型的映射。"""
    package = "T-type-blob-m-mapping"
    decls = [
        {"slug": "blob-100", "sql": "BLOB(100)", "outcome": "accept",
         "metadata": {"data_type": "tinyblob", "column_type": "tinyblob"},
         "basis": "手册：BLOB(M) 映射到能容纳 M 字节的最小类型"},
        {"slug": "blob-1000", "sql": "BLOB(1000)", "outcome": "accept",
         "metadata": {"data_type": "blob", "column_type": "blob"}},
        {"slug": "blob-70000", "sql": "BLOB(70000)", "outcome": "accept",
         "metadata": {"data_type": "mediumblob", "column_type": "mediumblob"}},
        {"slug": "blob-20000000", "sql": "BLOB(20000000)", "outcome": "accept",
         "metadata": {"data_type": "longblob", "column_type": "longblob"}},
        {"slug": "blob-255", "sql": "BLOB(255)", "outcome": "accept",
         "metadata": {"data_type": "tinyblob", "column_type": "tinyblob"}},
        {"slug": "blob-256", "sql": "BLOB(256)", "outcome": "accept",
         "metadata": {"data_type": "blob", "column_type": "blob"}},
        {"slug": "text-60", "sql": "TEXT(60)", "outcome": "accept",
         "metadata": {"data_type": "tinytext", "column_type": "tinytext"},
         "basis": "utf8mb4 下 60×4=240 字节 ≤ 255"},
        {"slug": "text-63", "sql": "TEXT(63)", "outcome": "accept",
         "metadata": {"data_type": "tinytext", "column_type": "tinytext"},
         "basis": "utf8mb4 下 63×4=252 字节 ≤ 255"},
        {"slug": "text-64", "sql": "TEXT(64)", "outcome": "accept",
         "metadata": {"data_type": "text", "column_type": "text"},
         "basis": "utf8mb4 下 64×4=256 字节 > 255，需要 TEXT"},
        {"slug": "text-100", "sql": "TEXT(100)", "outcome": "accept",
         "metadata": {"data_type": "text", "column_type": "text"},
         "basis": "utf8mb4 下 100×4=400 字节 > 255"},
        {"slug": "text-1000", "sql": "TEXT(1000)", "outcome": "accept",
         "metadata": {"data_type": "text", "column_type": "text"}},
        {"slug": "text-70000", "sql": "TEXT(70000)", "outcome": "accept",
         "metadata": {"data_type": "mediumtext", "column_type": "mediumtext"}},
        {"slug": "text-20000000", "sql": "TEXT(20000000)", "outcome": "accept",
         "metadata": {"data_type": "longtext", "column_type": "longtext"}},
    ]
    claims = [{
        "slug": "m-mapping",
        "statement": "BLOB(M) 在 8.0.22 上按字节数映射到具体类型：BLOB(100)、BLOB(255) 归一化为 tinyblob；"
                     "BLOB(256)、BLOB(1000) 归一化为 blob；BLOB(70000) 归一化为 mediumblob；"
                     "BLOB(20000000) 归一化为 longblob（各声明的 DATA_TYPE 与 COLUMN_TYPE 一致）。",
        "conditions": {"declarations": "BLOB(M)"},
        "status": "verified", "assertion_scope": "declaration",
        "select": {"scenario": "declaration"},
        "evidence": [_ev(_decl_select(package, ["blob-100", "blob-255", "blob-256", "blob-1000",
                                               "blob-70000", "blob-20000000"]), DECL_ACCEPT,
                        "六个 BLOB(M) 声明的建表语句被接受（s01），元数据行断言各自的 DATA_TYPE / COLUMN_TYPE（s02）")],
        "criterion": "手册：BLOB(M) 映射到能容纳 M 字节的最小类型；步骤 s02 的行断言直接验证映射结果。"},
        {"slug": "text-m-mapping",
         "statement": "TEXT(M) 在 utf8mb4 下按 M×4 字节映射到具体类型：TEXT(60)、TEXT(63) 归一化为 tinytext；"
                      "TEXT(64)、TEXT(100)、TEXT(1000) 归一化为 text；TEXT(70000) 归一化为 mediumtext；"
                      "TEXT(20000000) 归一化为 longtext（各声明的 DATA_TYPE 与 COLUMN_TYPE 一致）。",
         "conditions": {"declarations": "TEXT(M)", "charset": "utf8mb4"},
         "status": "verified", "assertion_scope": "declaration",
         "select": {"scenario": "declaration"},
         "evidence": [_ev(_decl_select(package, ["text-60", "text-63", "text-64", "text-100", "text-1000",
                                               "text-70000", "text-20000000"]), DECL_ACCEPT,
                        "七个 TEXT(M) 声明的建表语句被接受（s01），元数据行断言各自的 DATA_TYPE / COLUMN_TYPE（s02）")],
         "criterion": "TEXT(M) 的容量按字符数乘以字符集最大字节数计算；步骤 s02 的行断言直接验证映射结果。"}]
    return {
        "package": package,
        "type": {
            "name": "BLOB(M)/TEXT(M)", "category": "blob", "contexts_enabled": False,
            "aliases": ["BLOB(M)", "TEXT(M)"],
            "storage_bytes": {"value": "取决于映射到的类型", "source": "manual"},
            "range": {"rule": "映射到最小可容纳类型", "source": "manual"},
            "parameters": [{"name": "M", "meaning": "字节数提示", "valid": None, "default": None}],
            "modifiers": ["CHARACTER SET", "NOT NULL"], "charset_applicable": True,
            "readback_expr": "OCTET_LENGTH(b)", "value_unit": "byte",
            "notes": ["M 只是提示，实际类型由上限决定"],
            "sources": MANUAL_BLOB,
        },
        "declarations": decls, "value_samples": [], "compare_samples": [],
        "convert_samples": [], "special": [], "claims": claims,
        "notes": "BLOB(M)/TEXT(M) 的类型映射。",
    }


SPECS = [
    blob_spec("TINYBLOB", "T-type-tinyblob", 255, True),
    blob_spec("BLOB", "T-type-blob", 65535, True),
    blob_spec("MEDIUMBLOB", "T-type-mediumblob", 16777215, True),
    blob_spec("LONGBLOB", "T-type-longblob", 4294967295, False),
    blob_spec("TINYTEXT", "T-type-tinytext", 255, True, category="text"),
    blob_spec("TEXT", "T-type-text", 65535, True, category="text"),
    blob_spec("MEDIUMTEXT", "T-type-mediumtext", 16777215, True, category="text"),
    blob_spec("LONGTEXT", "T-type-longtext", 4294967295, False, category="text"),
    blob_m_mapping_spec(),
]
