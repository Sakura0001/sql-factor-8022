"""所有有效字符集与排序规则配对的建列往返（每对一例）。"""
PACKAGE = "T-charset-pairs"

BASIS = ("每个排序规则应可用于 VARCHAR 列声明；写入 _utf8mb4'A' 后转回 utf8mb4 应得到 0x41；"
         "列的 CHARSET/COLLATION 应与实例清单中的规范名一致")


def build(conn, kit):
    with conn.cursor() as cur:
        cur.execute("SELECT COLLATION_NAME, CHARACTER_SET_NAME, ID FROM information_schema.COLLATIONS "
                    "ORDER BY ID")
        rows = cur.fetchall()
    cases = []
    levels = []
    seq = 1
    for coll, cs, cid in rows:
        slug = f"{cs}-{coll}".replace("_", "-")
        level_id = f"lvl.T-charset-pairs.pair.{slug}"
        levels.append({"level_id": level_id, "slug": slug,
                       "value": {"charset": cs, "collation": coll, "id": cid},
                       "value_rule": None, "class": "enum", "boundary": False, "unit": None,
                       "note": "由目标实例 information_schema.COLLATIONS 生成"})
        declared = f"VARCHAR(4) CHARACTER SET {cs} COLLATE {coll}"
        steps = [
            kit.step(f"CREATE TABLE t (b {declared}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
                     basis=BASIS),
            kit.step("INSERT INTO t VALUES (_utf8mb4'A')", {}, "write"),
            kit.step("SELECT HEX(CONVERT(b USING utf8mb4)), CHARSET(b), COLLATION(b) FROM t",
                     {"rows": [[kit.strcell("41"), kit.strcell(cs), kit.strcell(coll)]]},
                     "read", basis=BASIS),
            kit.step("SELECT CHARACTER_SET_NAME, COLLATION_NAME FROM information_schema.COLUMNS "
                     "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'b'",
                     {"rows": [[kit.strcell(cs), kit.strcell(coll)]]}, "observe", basis=BASIS),
            kit.step("SELECT HEX(b) FROM t", None, "observe"),
        ]
        case = kit.case(PACKAGE, "pair-roundtrip", seq, {
            "fac.T-charset-pairs.pair": level_id,
            "fac.T-charset-pairs.roundtrip-value": "lvl.T-charset-pairs.roundtrip-value.letter-a",
            "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
            "fac.shared.observer-function": "lvl.shared.observer-function.convert-utf8mb4",
        }, steps, expect="success",
            resolved={"declared": declared, "charset": cs, "collation": coll, "collation_id": cid},
            notes=f"{cs} / {coll} (ID {cid})")
        c = case["case_id"]
        case["bindings"] = [
            kit.binding(c, "b", "column", "t.b", "subject", ["s01", "s02", "s03", "s04", "s05"],
                        decl=declared, primary=True, note="被测：配对建列与 A 往返"),
            kit.binding(c, None, "literal", "_utf8mb4'A'", "input", ["s02"], slug="literal"),
            kit.binding(c, None, "table", "t", "context", ["s01"], decl="InnoDB DYNAMIC 单列",
                        slug="table"),
            kit.binding(c, None, "function_call", "CONVERT / CHARSET / COLLATION / HEX", "observer",
                        ["s03", "s05"], slug="observers"),
            kit.binding(c, None, "metadata", "information_schema.COLUMNS", "observer", ["s04"],
                        slug="columns-metadata"),
            kit.binding(c, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
        ]
        cases.append(case)
        seq += 1
    cases.extend(_binary_metadata_cases(kit))
    return {"cases": cases, "generated_levels": {"fac.T-charset-pairs.pair": levels}}


# ---------------------------------------------------------------------------
# fix-03 任务 23：binary 列的元数据对照（编号 2001 起，私有区段）
#
# 既有 pair-roundtrip.0062（lvl.T-charset-pairs.pair.binary-binary）按 mismatch 原样保留：
# 它预期 information_schema.COLUMNS 的 CHARACTER_SET_NAME / COLLATION_NAME 为 binary/binary，
# 8.0.22 实测为 NULL/NULL。本段不改它，也不移动它的判据，只新增独立用例，把
# 「声明 → SHOW CREATE TABLE → DATA_TYPE / COLUMN_TYPE → 字符集与排序规则 → 表达式 CHARSET()/COLLATION()」
# 一次记录齐，并用另一条判据链断言：
#   - 手册 §11.3.1 String Data Type Syntax（8.0.22 期快照，SHA256 6a3811ba…）：
#     「Specifying the CHARACTER SET binary attribute for a character string data type causes the
#      column to be created as the corresponding binary string data type: CHAR becomes BINARY,
#      VARCHAR becomes VARBINARY, and TEXT becomes BLOB. For the ENUM and SET data types, this does
#      not occur; they are created as declared.」
#   - 手册 §25.8 The INFORMATION_SCHEMA COLUMNS Table（8.0.22 期快照，SHA256 7420a562…）：
#     CHARACTER_SET_NAME / COLLATION_NAME「For character string columns」——二进制列不是字符列，故为 NULL。
#   - 8.0.22 源码 sql/dd/impl/system_views/columns.cc（SHA256 ca0f1cc2…）：视图对 binary 字符集显式返回 NULL。
#   - 手册 §10.8.5：二进制串的字符集与排序规则名为 binary（解释 CHARSET()/COLLATION() 的结果）。
#   - 手册 BINARY and VARBINARY Types：BINARY 存储时右补 0x00、取回不裁剪；VARBINARY 不补齐。
# 源码只作候选判据，已在 8.0.22 一次性隔离实例上实测确认
# （reviews/fix-03/batch3/l23-probe.json，未写 evidence/）。
# ---------------------------------------------------------------------------

BINARY_META_BASIS = (
    "手册 §11.3.1（CHARACTER SET binary 归一化：CHAR→BINARY、VARCHAR→VARBINARY、TEXT→BLOB；"
    "ENUM/SET 例外，按声明创建）+ 手册 §25.8（CHARACTER_SET_NAME / COLLATION_NAME 仅对字符列有值）+ "
    "8.0.22 源码 sql/dd/impl/system_views/columns.cc（binary 字符集返回 NULL）；"
    "源码为候选判据，已在 8.0.22 隔离实例实测确认")
BINARY_EXPR_BASIS = (
    "手册 §10.8.5：二进制串的字符集与排序规则名为 binary；"
    "BINARY 存储时以 0x00 右补至声明长度，VARBINARY 不补齐")
BINARY_META_SQL = ("SELECT DATA_TYPE, COLUMN_TYPE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, "
                   "CHARACTER_SET_NAME, COLLATION_NAME FROM information_schema.COLUMNS "
                   "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'b'")

ANY = {"t": "any"}

BINARY_META_CASES = [
    # slug, 声明, 写入字面量, (DATA_TYPE, COLUMN_TYPE, char_max, char_octet), 回读 (HEX, OCTET_LENGTH), 备注
    ("varchar-binary", "VARCHAR(4) CHARACTER SET binary COLLATE binary", "_utf8mb4'A'",
     ("varbinary", "varbinary(4)", 4, 4), ("41", 1), "被测：CHARACTER SET binary 使 VARCHAR 归一化为 VARBINARY"),
    ("varchar-binary-nocollate", "VARCHAR(4) CHARACTER SET binary", "_utf8mb4'A'",
     ("varbinary", "varbinary(4)", 4, 4), ("41", 1), "对照：只写 CHARACTER SET binary、不写 COLLATE"),
    ("char-binary", "CHAR(4) CHARACTER SET binary", "_utf8mb4'A'",
     ("binary", "binary(4)", 4, 4), ("41000000", 4), "被测：CHAR 归一化为 BINARY 并右补 0x00"),
    ("text-binary", "TEXT CHARACTER SET binary", "_utf8mb4'A'",
     ("blob", "blob", 65535, 65535), ("41", 1), "被测：TEXT 归一化为 BLOB"),
    ("varbinary-control", "VARBINARY(4)", "_utf8mb4'A'",
     ("varbinary", "varbinary(4)", 4, 4), ("41", 1), "对照：直接声明 VARBINARY(4)，元数据与归一化结果一致"),
    ("binary-control", "BINARY(4)", "_utf8mb4'A'",
     ("binary", "binary(4)", 4, 4), ("41000000", 4), "对照：直接声明 BINARY(4)"),
    ("enum-binary", "ENUM('a','b') CHARACTER SET binary", "'a'",
     ("enum", "enum('a','b')", None, None), ("61", 1),
     "例外：ENUM 不归一化；CHARACTER_MAXIMUM_LENGTH / CHARACTER_OCTET_LENGTH 按观察记录"),
    ("set-binary", "SET('a','b') CHARACTER SET binary", "'a'",
     ("set", "set('a','b')", None, None), ("61", 1),
     "例外：SET 不归一化；CHARACTER_MAXIMUM_LENGTH / CHARACTER_OCTET_LENGTH 按观察记录"),
]


def _binary_metadata_cases(kit):
    cases = []
    seq = 2001
    for slug, decl, literal, meta, readback, note in BINARY_META_CASES:
        data_type, column_type, char_max, char_octet = meta
        meta_row = [kit.strcell(data_type), kit.strcell(column_type),
                    kit.intcell(char_max) if char_max is not None else ANY,
                    kit.intcell(char_octet) if char_octet is not None else ANY,
                    kit.nullcell(), kit.nullcell()]
        steps = [
            kit.step(f"CREATE TABLE t (b {decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
                     basis=BINARY_META_BASIS),
            kit.step("SHOW CREATE TABLE t", None, "observe",
                     basis="记录声明归一化后的建表文本（整段文本按观察记录，不作逐字断言）"),
            kit.step(BINARY_META_SQL, {"rows": [meta_row]}, "observe", basis=BINARY_META_BASIS),
            kit.step(f"INSERT INTO t VALUES ({literal})", {"affected": 1}, "write",
                     basis="单行写入，影响 1 行"),
            kit.step("SELECT HEX(b), OCTET_LENGTH(b), CHARSET(b), COLLATION(b) FROM t",
                     {"rows": [[kit.strcell(readback[0]), kit.intcell(readback[1]),
                                kit.strcell("binary"), kit.strcell("binary")]]},
                     "read", basis=BINARY_EXPR_BASIS),
        ]
        # information_schema 状态查询不依赖建表步骤是否成功（与 plan_expand 的默认规则一致）
        steps[2]["requires"] = []
        steps[2]["independent"] = True
        case = kit.case(PACKAGE, f"binary-metadata-{slug}", seq, {
            "fac.T-charset-pairs.pair": "lvl.T-charset-pairs.pair.binary-binary",
            "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
        }, steps, expect="success",
            resolved={"declared": decl, "literal": literal, "data_type": data_type,
                      "column_type": column_type, "note": note},
            notes=f"{decl}：声明、SHOW CREATE TABLE、DATA_TYPE / COLUMN_TYPE、"
                  f"information_schema 字符集与排序规则、表达式 CHARSET()/COLLATION() 一并记录（{note}）")
        case["assertion_scope"] = "behavior"
        case["asserted_steps"] = [i for i, s in enumerate(steps, 1) if s.get("expected") is not None]
        c = case["case_id"]
        case["bindings"] = [
            kit.binding(c, "b", "column", "t.b", "subject",
                        ["s01", "s02", "s03", "s04", "s05"], decl=decl, primary=True,
                        note=f"被测：{note}"),
            kit.binding(c, None, "literal", literal, "input", ["s04"], slug="literal"),
            kit.binding(c, None, "table", "t", "context", ["s01"], decl="InnoDB DYNAMIC 单列",
                        slug="table"),
            kit.binding(c, None, "function_call", "HEX / OCTET_LENGTH / CHARSET / COLLATION",
                        "observer", ["s05"], slug="observers"),
            kit.binding(c, None, "metadata", "information_schema.COLUMNS", "observer", ["s03"],
                        slug="columns-metadata"),
            kit.binding(c, None, "statement", "SHOW CREATE TABLE", "observer", ["s02"],
                        slug="show-create-table"),
            kit.binding(c, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
        ]
        cases.append(case)
        seq += 1
    return cases
