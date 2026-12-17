"""深度模块 1：长度与输入。

覆盖：省略长度、0、1、普通长度、上界与相邻值；输入 NULL、空串、空格、尾空格、零字节、
嵌入零、数字与数字文本、字母、多字节字符、十六进制字面量（含奇数位）。
判据只来自手册规则（BINARY 定长右补 0x00、VARBINARY 变长按字节保存、越界在严格模式报错、
非严格模式截断并告警）；手册没有覆盖的行为记为观察。

fix-03 批次二（任务 10 / 14 / 15 / 16）补充约定：
- 每个用例补上**实际用到**的原子因子（atoms）、主体绑定因子（subject_atoms）与字节事实（resolved）；
- 单输入用例的输入维度挂在用例级（与 12 个输入用例的参考实现一致）；
  多输入用例把每个输入单独绑定（extra_bindings，role=input），用例级不再填输入维度，
  避免用同一用例的另一列/另一输入拼出伪组合；
  输入绑定的 steps 只列该字面量在 SQL 中出现的步骤；
- `row-shape` 只在目标语句的行形态唯一时填写；目标为 SELECT / 元数据查询时不填；
- 观察用例（expect="either"）的 stored_* 只在手册补齐规则可推导时填写，
  未建成或无法推导时一律留 None 并在 note 说明；观察结果写 resolved，不写成因子；
- 新增用例（任务 14 / 15 / 16）一律**追加在模块末尾**，编号取本模块专用区段
  NEW_SEQ_BASE 起：长度模块在 binary_deep.MODULES 中排第一，直接消费 ctx.extra_seq()
  的共享计数器会把批次一已登记的触发器新增用例（1901–1907）整体后移，
  因此本模块不触碰该计数器（编号仍 ≥1901，且不插入模块中间）。
"""
from __future__ import annotations

from tools.type_specs.binary_deep_base import BINARY_MANUAL, SQLMODE_MANUAL, step

PAD_BASIS = "手册：BINARY(M) 为定长，写入不足 M 字节时右补 0x00；VARBINARY(M) 按字节保存不补齐"
META_SQL = ("SELECT COLUMN_TYPE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH "
            "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
            "AND TABLE_NAME = 't' AND COLUMN_NAME = 'b'")

# --------------------------------------------------------------------------- 批次二新增常量
# 本模块新增用例的编号区段（≥1901；不消费 ctx.extra_seq() 的共享计数器，见模块 docstring）
NEW_SEQ_BASE = 1950
N_LEVELS = ("n0", "n1", "n2", "n3", "n4", "n5", "n8", "n255", "n65535")
# input_hex / stored_hex 只在不超过该字节数时展开，更长时置 None 并在 note 说明
HEX_EXPAND_LIMIT = 255

HEX_LITERAL_BASIS = "手册 9.1.4 Hexadecimal Literals：X'…' 的字节就是字面给出的字节，OCTET_LENGTH 等于其字节数"
ZERO_KEEP_BASIS = ("手册 13.3.3：BINARY(M) 存储时右补 0x00 到 M 字节、读回不删尾随字节，"
                   "VARBINARY 不补齐也不删字节；零字节是普通字节，按原值保存")
SUBSTRING_BYTE_BASIS = "手册 12.8 String Functions：SUBSTRING() 作用于二进制字符串时按字节取子串"
INT_TO_STR_BASIS = ("手册：向字符串列赋非字符串值时先转换为字符串（整数 123 转为 '123'，整数 0 转为 '0'）；"
                    + PAD_BASIS)
MULTIBYTE_BASIS = ("手册 13.3.3：BINARY/VARBINARY 没有字符集，按字节保存；"
                   "'中'（U+4E2D）在 utf8mb4 连接下的 UTF-8 编码为 E4 B8 AD，与 X'E4B8AD' 字节相同。"
                   "本例只覆盖 utf8mb4 连接与该样本，未做其它连接字符集下的转换对照")
ROW_SIZE_MANUAL = "https://dev.mysql.com/doc/refman/8.0/en/column-count-limit.html"
STORAGE_MANUAL = "https://dev.mysql.com/doc/refman/8.0/en/storage-requirements.html"
ROW_SIZE_BASIS = ("手册 Row Size Limits（" + ROW_SIZE_MANUAL + "）：MySQL 表的内部行大小上限为 65535 字节，"
                  "变长列的长度字节计入行大小；手册 Row Size Limit Examples 用 "
                  "VARCHAR(32765)+VARCHAR(32766) NOT NULL（各需 2 个长度字节，合计 65535）说明上限内可建，"
                  "用 VARCHAR(65535) NOT NULL（65535+2>65535）说明报 1118。"
                  "手册 Data Type Storage Requirements（" + STORAGE_MANUAL + "）："
                  "VARBINARY(M) 在 M>255 时需要 M+2 字节")
NULLABLE_ROW_SIZE_REASON = ("手册 Row Size Limits 只给出变长列的长度前缀（M>255 时 2 字节）与 65535 字节上限，"
                            "没有说明可空列的 NULL 位图如何计入行大小；可空单列的 DDL 边界无法独立推导，"
                            "本例只记录 DDL 的实际成败，不设判据。"
                            "T-binary-varwidth 的 varwidth-nullable.0007–0012 已有同条件观察，"
                            "本例只把「DDL 是否可建」与「写入」分开记录")


def _n_level(n):
    """输入字节数 -> input-length 等级 slug；没有等级的字节数记 other。"""
    return f"n{n}" if f"n{n}" in N_LEVELS else "other"


def _padded_hex(input_hex, n, m):
    """BINARY(M) 存储后的 HEX：不足 M 字节时右补 0x00 到 M 字节（手册 13.3.3）。"""
    if n is None or input_hex is None:
        return None
    if n > m:
        return None
    return input_hex + "00" * (m - n)


def _hex_of(text, n):
    """重复字节的 HEX：只在不超过 HEX_EXPAND_LIMIT 时展开，否则返回 None。"""
    if n is None or n > HEX_EXPAND_LIMIT:
        return None
    return text.upper() * n


def _facts(input_sql, input_hex, n, stored_hex, stored_len, stored_is_null):
    return {"input_sql": input_sql, "input_hex": input_hex, "input_bytes": n,
            "stored_hex": stored_hex, "stored_length": stored_len,
            "stored_is_null": stored_is_null}


def _resolved(declared, declared_length, primary, additional=None, note=None, extra=None):
    out = {"declared": declared, "declared_length": declared_length}
    out.update(primary)
    if additional:
        out["additional_inputs"] = list(additional)
    if note:
        out["note"] = note
    if extra:
        out.update(extra)
    return out


def _case_atoms(decl, operation, table_context, value_type=None, n=None, relation=None,
                zero_pos=None, row_shape=None, charset=None):
    """用例级原子因子：只填该用例真正用到的维度。"""
    atoms = {"decl-length": decl, "operation": operation, "table-context": table_context}
    if value_type is not None:
        atoms["input-value-type"] = value_type
    if n is not None:
        atoms["input-length"] = _n_level(n)
    if relation is not None:
        atoms["length-relation"] = relation
    if zero_pos is not None:
        atoms["zero-byte-position"] = zero_pos
    if row_shape is not None:
        atoms["row-shape"] = row_shape
    if charset is not None:
        atoms["connection-charset"] = charset
    return atoms


def _subject(role, decl, table_context):
    return {"object-role": role, "decl-length": decl, "table-context": table_context}


def _input_binding(slug, sql_literal, value_type, n, relation, zero_pos, steps, charset=None,
                   note=""):
    """输入字面量绑定：多输入用例的每个输入各自带原子因子。"""
    atoms = {"object-role": "input-literal", "input-value-type": value_type,
             "length-relation": relation, "zero-byte-position": zero_pos}
    if n is not None:
        atoms["input-length"] = _n_level(n)
    if charset:
        atoms["connection-charset"] = charset
    return {"alias": None, "entity_kind": "literal", "entity_ref": sql_literal, "role": "input",
            "slug": slug, "steps": list(steps), "decl": sql_literal, "note": note, "atoms": atoms}


def _meta(kit, ctx, m):
    return {"rows": [[kit.strcell(f"{ctx.name.lower()}({m})"), kit.intcell(m), kit.intcell(m)]]}


def _read(kit, hexv, length):
    return {"rows": [[kit.strcell(hexv), kit.intcell(length)]]}


def _table_exists_sql():
    return ("SELECT COUNT(*) FROM information_schema.TABLES "
            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't'")


def build(ctx, kit, start):
    items = []
    seq = start
    T = ctx.name
    D = "deep-length"
    pad = ctx.padded

    # 1) 省略长度
    if pad:
        items.append(ctx.case(kit, seq, D, "len-omitted-defaults-to-one", [
            step(kit, f"CREATE TABLE t (b {T}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
                 basis="手册：BINARY 省略 M 时 M 默认为 1"),
            step(kit, META_SQL, _meta(kit, ctx, 1), "observe",
                 basis="元数据 COLUMN_TYPE 为 binary(1)，两个长度均为 1"),
            step(kit, "INSERT INTO t VALUES ('A')", {}, "write"),
            step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM t", _read(kit, "41", 1), "read",
                 basis="写入 1 字节后不补齐，HEX 为 41"),
        ], statement=f"{T} 省略长度时按 M=1 处理：元数据为 {T.lower()}(1)，写入 'A' 回读 HEX 41、OCTET_LENGTH 1。",
            atoms=_case_atoms("omitted", "insert", "single-column-nullable",
                              value_type="letters", n=1, relation="exact", zero_pos="none",
                              row_shape="single-row"),
            subject_atoms=_subject("storage-column", "omitted", "single-column-nullable"),
            resolved=_resolved(T, None, _facts("'A'", "41", 1, "41", 1, False),
                               note="声明省略长度：declared_length 记为 None；"
                                    "手册规定 BINARY 省略 M 时 M=1，步骤 s02 断言元数据为 binary(1)，"
                                    "故另记 effective_length=1",
                               extra={"effective_length": 1})))
        seq += 1
    else:
        items.append(ctx.case(kit, seq, D, "len-omitted-rejected", [
            step(kit, f"CREATE TABLE t (b {T}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                 {"error_class": "syntax"}, "define",
                 basis="手册：VARBINARY 必须给出长度 M，省略时是语法错误"),
            step(kit, "SELECT COUNT(*) FROM information_schema.TABLES "
                      "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't'",
                 {"rows": [[kit.intcell(0)]]}, "observe",
                 basis="被拒绝的建表不产生表", independent=True),
        ], expect="reject", reject_step=1,
            statement=f"{T} 省略长度时建表被拒绝（语法错误），库中不产生该表。",
            atoms=_case_atoms("omitted", "create-table", "single-column-nullable"),
            subject_atoms=_subject("storage-column", "omitted", "single-column-nullable"),
            resolved=_resolved(T, None, _facts(None, None, None, None, None, None),
                               note="建表在解析阶段被拒绝，库中不产生该表：无输入、无列值可记录")))
        seq += 1

    # 2) M=0
    items.append(ctx.case(kit, seq, D, "len-m0-empty-and-overlong", [
        step(kit, f"CREATE TABLE t (b {T}(0)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, META_SQL, _meta(kit, ctx, 0), "observe"),
        step(kit, "INSERT INTO t VALUES ('')", {}, "write"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b), b IS NULL FROM t",
             {"rows": [[kit.strcell(""), kit.intcell(0), kit.intcell(0)]]}, "read",
             basis="空串在 M=0 列中长度为 0 且不是 NULL"),
        step(kit, "INSERT INTO t VALUES ('A')", {"error_class": "data_too_long"}, "write",
             basis="手册：严格模式下超过 M 的值报错"),
        step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(1)]]}, "read",
             basis="被拒绝的写入不产生行", independent=True),
    ], expect="reject", reject_step=5,
        statement=f"{T}(0) 接受空串（HEX 为空、OCTET_LENGTH 0、非 NULL），严格模式写入 'A' 被拒，表内仍为 1 行。",
        atoms=_case_atoms("m0", "insert", "single-column-nullable", row_shape="single-row"),
        subject_atoms=_subject("storage-column", "m0", "single-column-nullable"),
        extra_bindings=[
            _input_binding("input-empty", "''", "empty-string", 0, "exact", "none", ["s03"]),
            _input_binding("input-overlong", "'A'", "letters", 1, "overlong", "none", ["s05"]),
        ],
        resolved=_resolved(f"{T}(0)", 0, _facts("''", "", 0, "", 0, False),
                           additional=[_facts("'A'", "41", 1, None, None, None)],
                           note="主输入为空串；第二个输入 'A'（n=1>M=0）在严格模式被拒绝，不产生存储值")))
    seq += 1

    # 3) M=1
    short_hex = "00" if pad else ""
    items.append(ctx.case(kit, seq, D, "len-m1-values", [
        step(kit, f"CREATE TABLE t (b {T}(1)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "INSERT INTO t VALUES ('A'), ('')", {}, "write"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM t ORDER BY OCTET_LENGTH(b), HEX(b)",
             {"rows": [[kit.strcell(short_hex), kit.intcell(1 if pad else 0)],
                       [kit.strcell("41"), kit.intcell(1)]]}, "read",
             basis=PAD_BASIS),
    ], statement=(f"{T}(1) 写入 'A' 回读 HEX 41、长度 1；写入空串回读 "
                  + ("HEX 00、长度 1（右补一个 0x00）。" if pad else "HEX 为空、长度 0（不补齐）。")),
        atoms=_case_atoms("m1", "insert", "single-column-nullable", row_shape="multi-row"),
        subject_atoms=_subject("storage-column", "m1", "single-column-nullable"),
        extra_bindings=[
            _input_binding("input-letter", "'A'", "letters", 1, "exact", "none", ["s02"]),
            _input_binding("input-empty", "''", "empty-string", 0, "shorter", "none", ["s02"]),
        ],
        resolved=_resolved(f"{T}(1)", 1, _facts("'A'", "41", 1, "41", 1, False),
                           additional=[_facts("''", "", 0, short_hex, 1 if pad else 0, False)],
                           note="主输入为 'A'；空串为第二个输入，两者由同一条多行 INSERT 写入")))
    seq += 1

    # 4) M=4 短值 / 等长
    short4_hex = "41420000" if pad else "4142"
    items.append(ctx.case(kit, seq, D, "len-m4-short-and-exact", [
        step(kit, f"CREATE TABLE t (b {T}(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "INSERT INTO t VALUES ('AB'), (X'41424344')", {}, "write"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM t ORDER BY HEX(b)",
             {"rows": [[kit.strcell(short4_hex), kit.intcell(4 if pad else 2)],
                       [kit.strcell("41424344"), kit.intcell(4)]]}, "read",
             basis=PAD_BASIS),
    ], statement=(f"{T}(4) 写入 'AB' 回读 HEX {short4_hex}、长度 {4 if pad else 2}；"
                  "写入等长的 X'41424344' 回读 HEX 41424344、长度 4。"),
        atoms=_case_atoms("m4", "insert", "single-column-nullable", row_shape="multi-row"),
        subject_atoms=_subject("storage-column", "m4", "single-column-nullable"),
        extra_bindings=[
            _input_binding("input-short", "'AB'", "letters", 2, "shorter", "none", ["s02"]),
            _input_binding("input-exact", "X'41424344'", "hex-literal", 4, "exact", "none", ["s02"]),
        ],
        resolved=_resolved(f"{T}(4)", 4, _facts("'AB'", "4142", 2, short4_hex, 4 if pad else 2, False),
                           additional=[_facts("X'41424344'", "41424344", 4, "41424344", 4, False)],
                           note="主输入为短值 'AB'；等长值 X'41424344' 为第二个输入")))
    seq += 1

    # 5) M=4 超长：严格
    items.append(ctx.case(kit, seq, D, "len-m4-overlong-strict", [
        step(kit, f"CREATE TABLE t (b {T}(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "INSERT INTO t VALUES ('ABCDE')", {"error_class": "data_too_long"}, "write",
             basis="手册：严格模式下超过列长度的值报错（ER_DATA_TOO_LONG）"),
        step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(0)]]}, "read",
             basis="被拒绝的写入不产生行", independent=True),
    ], expect="reject", reject_step=2, mode="strict",
        statement=f"严格模式下向 {T}(4) 写入 5 字节的 'ABCDE' 被拒绝，表内仍为 0 行。",
        atoms=_case_atoms("m4", "insert", "single-column-nullable", value_type="letters", n=5,
                          relation="overlong", zero_pos="none", row_shape="single-row"),
        subject_atoms=_subject("storage-column", "m4", "single-column-nullable"),
        resolved=_resolved(f"{T}(4)", 4, _facts("'ABCDE'", "4142434445", 5, None, None, None),
                           note="严格模式超长被拒绝，不产生存储值")))
    seq += 1

    # 6) M=4 超长：非严格
    items.append(ctx.case(kit, seq, D, "len-m4-overlong-loose", [
        step(kit, f"CREATE TABLE t (b {T}(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "INSERT INTO t VALUES ('ABCDE')", {"warning_subset": [1265]}, "write",
             basis="手册：非严格模式下超长值被截断并产生 1265 告警"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM t", _read(kit, "41424344", 4), "read",
             basis="截断到前 4 字节"),
    ], mode="loose",
        statement=f"非严格模式下向 {T}(4) 写入 'ABCDE' 产生 1265 告警并截断为 HEX 41424344、长度 4。",
        atoms=_case_atoms("m4", "insert", "single-column-nullable", value_type="letters", n=5,
                          relation="overlong", zero_pos="none", row_shape="single-row"),
        subject_atoms=_subject("storage-column", "m4", "single-column-nullable"),
        resolved=_resolved(f"{T}(4)", 4, _facts("'ABCDE'", "4142434445", 5, "41424344", 4, False),
                           note="非严格模式：输入 5 字节被截断为前 4 字节后保存")))
    seq += 1

    # 7) 上界与相邻值
    if pad:
        items.append(ctx.case(kit, seq, D, "len-boundary-255", [
            step(kit, f"CREATE TABLE t (b {T}(255)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
                 basis="手册：BINARY 的 M 上限为 255"),
            step(kit, META_SQL, _meta(kit, ctx, 255), "observe"),
            step(kit, "INSERT INTO t VALUES (REPEAT('A', 255))", {}, "write"),
            step(kit, "SELECT OCTET_LENGTH(b), HEX(b) = REPEAT('41', 255) FROM t",
                 {"rows": [[kit.intcell(255), kit.intcell(1)]]}, "read",
                 basis="写满 255 字节后长度与内容一致"),
        ], statement="BINARY(255) 可建表，元数据长度为 255，写满 255 字节后 OCTET_LENGTH 为 255 且内容全为 0x41。",
            atoms=_case_atoms("m255", "insert", "single-column-nullable", value_type="repeat-fill",
                              n=255, relation="exact", zero_pos="none", row_shape="single-row"),
            subject_atoms=_subject("storage-column", "m255", "single-column-nullable"),
            resolved=_resolved(f"{T}(255)", 255,
                               _facts("REPEAT('A', 255)", _hex_of("41", 255), 255,
                                      _hex_of("41", 255), 255, False),
                               note="输入与存储都是 255 个 0x41；步骤 s04 以 HEX(b) = REPEAT('41', 255) 断言内容")))
        seq += 1
        items.append(ctx.case(kit, seq, D, "len-boundary-256-rejected", [
            step(kit, f"CREATE TABLE t (b {T}(256)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                 {"error_class": "column_length"}, "define",
                 basis="手册：BINARY 的 M 上限为 255，超过时报列长度错误"),
            step(kit, "SELECT COUNT(*) FROM information_schema.TABLES "
                      "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't'",
                 {"rows": [[kit.intcell(0)]]}, "observe",
                 basis="被拒绝的建表不产生表", independent=True),
        ], expect="reject", reject_step=1,
            statement="BINARY(256) 建表被拒绝（列长度超限），库中不产生该表。",
            atoms=_case_atoms("m256", "create-table", "single-column-nullable"),
            subject_atoms=_subject("storage-column", "m256", "single-column-nullable"),
            resolved=_resolved(f"{T}(256)", 256, _facts(None, None, None, None, None, None),
                               note="建表被拒绝（列长度超限），库中不产生该表：无输入、无列值可记录")))
        seq += 1
        items.append(ctx.case(kit, seq, D, "len-adjacent-254", [
            step(kit, f"CREATE TABLE t (b {T}(254)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
            step(kit, META_SQL, _meta(kit, ctx, 254), "observe"),
            step(kit, "INSERT INTO t VALUES (REPEAT('A', 254))", {}, "write"),
            step(kit, "SELECT OCTET_LENGTH(b) FROM t", {"rows": [[kit.intcell(254)]]}, "read"),
        ], statement="BINARY(254)（上界相邻值）可建表并写满 254 字节，OCTET_LENGTH 为 254。",
            atoms=_case_atoms("m254", "insert", "single-column-nullable", value_type="repeat-fill",
                              n=254, relation="exact", zero_pos="none", row_shape="single-row"),
            subject_atoms=_subject("storage-column", "m254", "single-column-nullable"),
            resolved=_resolved(f"{T}(254)", 254,
                               _facts("REPEAT('A', 254)", _hex_of("41", 254), 254,
                                      _hex_of("41", 254), 254, False),
                               note="输入与存储都是 254 个 0x41（本例只断言长度，HEX 为可推导值）")))
        seq += 1
    else:
        items.append(ctx.case(kit, seq, D, "len-boundary-65536-rejected", [
            step(kit, f"CREATE TABLE t (b {T}(65536)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                 {"error_class": "column_length"}, "define",
                 basis="手册：VARBINARY 的 M 上限为 65535，超过时报列长度错误"),
            step(kit, "SELECT COUNT(*) FROM information_schema.TABLES "
                      "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't'",
                 {"rows": [[kit.intcell(0)]]}, "observe",
                 basis="被拒绝的建表不产生表", independent=True),
        ], expect="reject", reject_step=1,
            statement="VARBINARY(65536) 建表被拒绝（列长度超限），库中不产生该表。",
            atoms=_case_atoms("m65536", "create-table", "single-column-nullable"),
            subject_atoms=_subject("storage-column", "m65536", "single-column-nullable"),
            resolved=_resolved(f"{T}(65536)", 65536, _facts(None, None, None, None, None, None),
                               note="建表被拒绝（列长度超限），库中不产生该表：无输入、无列值可记录")))
        seq += 1
        # 以下三例是观察用例：记录运行中建表返回 1118，其后的元数据 / 写入 / 查询步骤被跳过。
        # 因此**不登记 operation 与任何输入维度**，避免把计划中的写入计为已执行。
        skipped_note = ("计划中的写入步骤在记录运行里随建表失败（1118）被跳过，不得计为已写入；"
                        "input_sql / input_bytes 只记录计划输入，stored_* 一律不填；"
                        "用例级不登记 operation 与输入维度")
        items.append(ctx.case(kit, seq, D, "len-boundary-65535-single-column", [
            step(kit, f"CREATE TABLE t (b {T}(65535)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", None,
                 "define", basis="行大小上界取决于可空性、其它列与行格式，单表实测不外推"),
            step(kit, META_SQL, None, "observe"),
            step(kit, "INSERT INTO t VALUES (REPEAT('A', 65535))", None, "write"),
            step(kit, "SELECT OCTET_LENGTH(b) FROM t", None, "read"),
        ], expect="either",
            no_criterion_reason="VARBINARY 上界能否建表取决于行大小与可空性，没有可独立推出的判据；"
                                "本例只记录单列可空表的实际表现，不得推广到任意表",
            statement="VARBINARY(65535) 在单列可空 InnoDB DYNAMIC 表中的建表与写入表现，仅作观察，"
                      "不推广到其它列组合或行格式。",
            atoms={"decl-length": "m65535", "table-context": "single-column-nullable"},
            subject_atoms=_subject("storage-column", "m65535", "single-column-nullable"),
            resolved=_resolved(f"{T}(65535)", 65535,
                               _facts("REPEAT('A', 65535)", None, 65535, None, None, None),
                               note=skipped_note)))
        seq += 1
        items.append(ctx.case(kit, seq, D, "len-boundary-65535-not-null", [
            step(kit, f"CREATE TABLE t (b {T}(65535) NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                 None, "define", basis="NOT NULL 会改变行大小预算，结果按观察记录"),
            step(kit, META_SQL, None, "observe"),
            step(kit, "INSERT INTO t VALUES (REPEAT('A', 65535))", None, "write"),
            step(kit, "SELECT OCTET_LENGTH(b) FROM t", None, "read"),
        ], expect="either",
            no_criterion_reason="与可空列的差异取决于行大小预算，没有可独立推出的判据",
            statement="VARBINARY(65535) NOT NULL 单列表的建表与写入表现，仅作观察。",
            atoms={"decl-length": "m65535", "table-context": "single-column-not-null"},
            subject_atoms=_subject("storage-column", "m65535", "single-column-not-null"),
            resolved=_resolved(f"{T}(65535)", 65535,
                               _facts("REPEAT('A', 65535)", None, 65535, None, None, None),
                               note=skipped_note)))
        seq += 1
        items.append(ctx.case(kit, seq, D, "len-boundary-65535-with-other-column", [
            step(kit, f"CREATE TABLE t (b {T}(65535), c INT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                 None, "define", basis="增加其它列会改变行大小预算，结果按观察记录"),
            step(kit, META_SQL, None, "observe"),
            step(kit, "INSERT INTO t VALUES (REPEAT('A', 65535), 1)", None, "write"),
            step(kit, "SELECT OCTET_LENGTH(b), c FROM t", None, "read"),
        ], expect="either",
            no_criterion_reason="多列组合下的行大小上界没有可独立推出的判据",
            statement="VARBINARY(65535) 与另一列组合时的建表与写入表现，仅作观察。",
            atoms={"decl-length": "m65535", "table-context": "with-other-column"},
            subject_atoms=_subject("storage-column", "m65535", "with-other-column"),
            resolved=_resolved(f"{T}(65535)", 65535,
                               _facts("REPEAT('A', 65535)", None, 65535, None, None, None),
                               note=skipped_note)))
        seq += 1

    # 8) 输入多样性（M=4）
    def input_case(case_seq, slug, literal, hexv, length, statement, basis, expect="success",
                   error_class=None, mode="instance-default", extra=None, atoms=None,
                   resolved=None):
        steps = [step(kit, f"CREATE TABLE t (b {T}(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
                 step(kit, f"INSERT INTO t VALUES ({literal})",
                      {"error_class": error_class} if error_class else {}, "write", basis=basis)]
        if error_class:
            steps.append(step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(0)]]}, "read",
                              basis="被拒绝的写入不产生行", independent=True))
        else:
            steps.append(step(kit, "SELECT HEX(b), OCTET_LENGTH(b), b IS NULL FROM t",
                              {"rows": [[kit.strcell(hexv), kit.intcell(length), kit.intcell(0)]]},
                              "read", basis=PAD_BASIS))
        if extra:
            steps.extend(extra)
        return ctx.case(kit, case_seq, D, slug, steps, statement=statement,
                        expect="reject" if error_class else expect,
                        reject_step=2 if error_class else None, mode=mode,
                        atoms=atoms, resolved=resolved,
                        subject_atoms={"object-role": "storage-column",
                                       "decl-length": "m4",
                                       "table-context": "single-column-nullable"})

    def atoms_for(value_type, n, zero_pos, relation="shorter", charset=None):
        atoms = {
            "decl-length": "m4",
            "input-value-type": value_type,
            "length-relation": relation,
            "zero-byte-position": zero_pos,
            "operation": "insert",
            "row-shape": "single-row",
            "table-context": "single-column-nullable",
        }
        if n is not None:
            atoms["input-length"] = f"n{n}" if f"n{n}" in (
                "n0", "n1", "n2", "n3", "n4", "n5", "n8", "n255", "n65535") else "other"
        if charset:
            atoms["connection-charset"] = charset
        return atoms

    def resolved_for(literal, input_hex, n, stored_hex, stored_len):
        return {
            "declared": f"{T}(4)",
            "declared_length": 4,
            "input_sql": literal,
            "input_hex": input_hex,
            "input_bytes": n,
            "stored_hex": stored_hex,
            "stored_length": stored_len,
            "stored_is_null": False,
        }

    # (slug, literal, 写前 HEX, 输入字节数 n, 存储后 HEX, 存储后长度, 值类型, 零字节位置, 关系, 字符集, statement, basis)
    plan = [
        ("input-null", "NULL", None, None, None, None, "sql-null", "not-applicable",
         "not-applicable", None,
         f"{T}(4) 写入 NULL 后 b IS NULL 为 1，HEX 与 OCTET_LENGTH 均为 NULL。", None),
        ("input-empty", "''", "", 0, "00000000" if pad else "", 4 if pad else 0,
         "empty-string", "none", "shorter", None,
         f"{T}(4) 写入空串回读 HEX {'00000000' if pad else '为空'}、OCTET_LENGTH {4 if pad else 0}。", PAD_BASIS),
        ("input-space", "' '", "20", 1, "20000000" if pad else "20", 4 if pad else 1,
         "space", "none", "shorter", None,
         f"{T}(4) 写入单个空格回读 HEX {'20000000' if pad else '20'}、OCTET_LENGTH {4 if pad else 1}。", PAD_BASIS),
        ("input-trailing-space", "'A '", "4120", 2, "41200000" if pad else "4120", 4 if pad else 2,
         "trailing-space", "none", "shorter", None,
         f"{T}(4) 写入 'A '（含尾空格）回读 HEX {'41200000' if pad else '4120'}，尾空格按字节保留。", PAD_BASIS),
        ("input-zero-byte", "X'00'", "00", 1, "00000000" if pad else "00", 4 if pad else 1,
         "zero-only", "only-zero", "shorter", None,
         f"{T}(4) 写入单字节 0x00 回读 HEX {'00000000' if pad else '00'}、OCTET_LENGTH {4 if pad else 1}。", PAD_BASIS),
        # 历史命名 input-embedded-zero 实际是**尾零**（X'4100' 的零在末尾），此处按尾零登记；
        # 真正的内嵌零由后续新增用例 input-embedded-zero-real 覆盖。
        ("input-embedded-zero", "X'4100'", "4100", 2, "41000000" if pad else "4100", 4 if pad else 2,
         "trailing-zero", "trailing", "shorter", None,
         f"{T}(4) 写入 X'4100'（**尾零**，零字节位于末尾）回读 HEX {'41000000' if pad else '4100'}，"
         f"零字节被保留；内嵌零另见新增用例。",
         PAD_BASIS + "；X'4100' 的零字节位于**末尾**（尾零），不是内嵌零：零字节之后没有非零字节"),
        ("input-integer", "0", "30", 1, "30000000" if pad else "30", 4 if pad else 1,
         "integer", "none", "shorter", None,
         f"{T}(4) 写入整数 0 时按字符串 '0' 存储，回读 HEX {'30000000' if pad else '30'}。",
         "手册：向字符串列赋非字符串值时先转换为字符串"),
        ("input-numeric-text", "'123'", "313233", 3, "31323300" if pad else "313233", 4 if pad else 3,
         "numeric-text", "none", "shorter", None,
         f"{T}(4) 写入数字文本 '123' 回读 HEX {'31323300' if pad else '313233'}、OCTET_LENGTH {4 if pad else 3}。", PAD_BASIS),
        ("input-letters", "'abc'", "616263", 3, "61626300" if pad else "616263", 4 if pad else 3,
         "letters", "none", "shorter", None,
         f"{T}(4) 写入 'abc' 回读 HEX {'61626300' if pad else '616263'}、OCTET_LENGTH {4 if pad else 3}。", PAD_BASIS),
        ("input-multibyte", "'中'", "E4B8AD", 3, "E4B8AD00" if pad else "E4B8AD", 4 if pad else 3,
         "multibyte", "none", "shorter", "utf8mb4",
         f"{T}(4) 在 utf8mb4 连接下写入多字节字符 '中'（三字节）回读 HEX {'E4B8AD00' if pad else 'E4B8AD'}；"
         "本例只覆盖当前连接字符集与该样本，未做转换对照。",
         "手册：binary 字符串按字节保存，不做字符集转换"),
        ("input-hex-literal", "X'41'", "41", 1, "41000000" if pad else "41", 4 if pad else 1,
         "hex-literal", "none", "shorter", None,
         f"{T}(4) 写入十六进制字面量 X'41' 回读 HEX {'41000000' if pad else '41'}、OCTET_LENGTH {4 if pad else 1}。", PAD_BASIS),
        ("input-hex-numeric-literal", "0x41", "41", 1, "41000000" if pad else "41", 4 if pad else 1,
         "hex-numeric-literal", "none", "shorter", None,
         f"{T}(4) 写入 0x41 回读 HEX {'41000000' if pad else '41'}，与 X'41' 等价。", PAD_BASIS),
    ]
    for (slug, literal, input_hex, n, stored_hex, stored_len, value_type, zero_pos,
         relation, charset, statement, basis) in plan:
        atoms = atoms_for(value_type, n, zero_pos, relation, charset)
        if slug == "input-null":
            items.append(ctx.case(kit, seq, D, slug, [
                step(kit, f"CREATE TABLE t (b {T}(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
                step(kit, "INSERT INTO t VALUES (NULL)", {}, "write",
                     basis="手册：可空列写入 NULL 时保存 NULL"),
                step(kit, "SELECT HEX(b), OCTET_LENGTH(b), b IS NULL FROM t",
                     {"rows": [[kit.nullcell(), kit.nullcell(), kit.intcell(1)]]}, "read",
                     basis="NULL 不参与补齐，HEX 与长度均为 NULL"),
            ], statement=statement, atoms=atoms,
                subject_atoms={"object-role": "storage-column", "decl-length": "m4",
                               "table-context": "single-column-nullable"},
                resolved={"declared": f"{T}(4)", "declared_length": 4, "input_sql": literal,
                          "input_hex": None, "input_bytes": None, "stored_hex": None,
                          "stored_length": None, "stored_is_null": True}))
        else:
            items.append(input_case(seq, slug, literal, stored_hex, stored_len, statement, basis,
                                    atoms=atoms,
                                    resolved=resolved_for(literal, input_hex, n,
                                                          stored_hex, stored_len)))
        seq += 1

    # 奇数位十六进制字面量
    items.append(ctx.case(kit, seq, D, "input-odd-hex-literal", [
        step(kit, f"CREATE TABLE t (b {T}(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "INSERT INTO t VALUES (X'4')", {"error_class": "syntax"}, "write",
             basis="手册：X'…' 十六进制字面量必须是偶数位"),
        step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(0)]]}, "read",
             basis="被拒绝的写入不产生行", independent=True),
    ], expect="reject", reject_step=2,
        statement=f"向 {T}(4) 写入奇数位十六进制字面量 X'4' 在解析阶段被拒绝，表内仍为 0 行。",
        atoms=_case_atoms("m4", "insert", "single-column-nullable", value_type="odd-hex",
                          relation="not-applicable", zero_pos="not-applicable",
                          row_shape="single-row"),
        subject_atoms=_subject("storage-column", "m4", "single-column-nullable"),
        resolved=_resolved(f"{T}(4)", 4, _facts("X'4'", None, None, None, None, None),
                           note="奇数位十六进制字面量不是合法字面量：没有输入字节数，"
                                "故不填 input-length，length-relation / zero-byte-position 记 not-applicable；"
                                "语句在解析阶段被拒绝，无存储值")))
    seq += 1

    # 元数据中的字符集列（已知分歧点，这里只记录观察）
    items.append(ctx.case(kit, seq, D, "len-metadata-charset-columns", [
        step(kit, f"CREATE TABLE t (b {T}(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "SELECT CHARACTER_SET_NAME, COLLATION_NAME FROM information_schema.COLUMNS "
                  "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'b'",
             None, "observe",
             basis="手册称 binary 列的字符集为 binary，但 information_schema 的取值口径存在分歧，"
                   "本例只记录实际返回值"),
        step(kit, "INSERT INTO t VALUES (X'41')", {}, "write",
             basis="先写入一行，表达式层面的 CHARSET/COLLATION 才有取值"),
        step(kit, "SELECT CHARSET(b), COLLATION(b) FROM t", None, "read",
             basis="表达式层面的 CHARSET/COLLATION 取值按观察记录"),
    ], expect="either",
        no_criterion_reason="information_schema 对 binary 列的 CHARACTER_SET_NAME/COLLATION_NAME 口径与"
                            "手册表述存在分歧（见 T-charset-pairs 的 mismatch），本例不设判据",
        statement=f"{T}(4) 在 information_schema 中的 CHARACTER_SET_NAME/COLLATION_NAME 与表达式 CHARSET(b)/"
                  "COLLATION(b) 的实际取值，仅作观察。",
        atoms=_case_atoms("m4", "metadata-query", "single-column-nullable"),
        subject_atoms=_subject("storage-column", "m4", "single-column-nullable"),
        extra_bindings=[
            _input_binding("input-hex", "X'41'", "hex-literal", 1, "shorter", "none", ["s03"],
                           note="仅为让表达式层面的 CHARSET/COLLATION 有取值而写入的一行"),
        ],
        resolved=_resolved(f"{T}(4)", 4,
                           _facts("X'41'", "41", 1, "41000000" if pad else "41", 4 if pad else 1, False),
                           note="本例为观察用例：resolved 的存储字节按手册补齐规则推导；"
                                "information_schema 与表达式层面的字符集取值不在 resolved 中，"
                                "用例级不填 row-shape（目标为元数据查询，另含一行 INSERT 准备步骤）")))
    seq += 1

    # ======================================================================= 新增用例（批次二）
    # 编号取本模块专用区段 NEW_SEQ_BASE 起（见模块 docstring），不改动 seq，也不消费 ctx.extra_seq()。
    new_seq = NEW_SEQ_BASE

    def next_new_seq():
        nonlocal new_seq
        new_seq += 1
        return new_seq

    # ---- 任务 14：零字节位置四组（首零 / 内嵌零 / 尾零 / 无零），两个类型分别测试 ----
    zero_plan = [
        ("input-leading-zero", "X'004142'", "004142", "leading-zero", "leading",
         f"{T}(4) 写入首零字节 X'004142'：输入 HEX 004142、OCTET_LENGTH 3；"
         f"回读 HEX {'00414200' if pad else '004142'}、OCTET_LENGTH {4 if pad else 3}、IS NULL 0。"),
        ("input-embedded-zero-real", "X'410042'", "410042", "embedded-zero", "embedded",
         f"{T}(4) 写入内嵌零 X'410042'（零字节之后仍有非零字节 0x42）：输入 HEX 410042、OCTET_LENGTH 3；"
         f"回读 HEX {'41004200' if pad else '410042'}、OCTET_LENGTH {4 if pad else 3}、IS NULL 0，"
         "存储值第 2 字节仍为 0x00、第 3 字节仍为 0x42。"),
        ("input-trailing-zero-three", "X'414200'", "414200", "trailing-zero", "trailing",
         f"{T}(4) 写入尾零 X'414200'：输入 HEX 414200、OCTET_LENGTH 3；"
         f"回读 HEX {'41420000' if pad else '414200'}、OCTET_LENGTH {4 if pad else 3}、IS NULL 0"
         + ("（BINARY 右补的 0x00 与输入尾零同值，无法从存储值区分）。" if pad else "（尾零按字节保留）。")),
        ("input-no-zero-three", "X'414243'", "414243", "hex-literal", "none",
         f"{T}(4) 写入无零字节的 X'414243'：输入 HEX 414243、OCTET_LENGTH 3；"
         f"回读 HEX {'41424300' if pad else '414243'}、OCTET_LENGTH {4 if pad else 3}、IS NULL 0。"),
    ]
    for slug, literal, hexv, value_type, zero_pos, statement in zero_plan:
        stored_hex = _padded_hex(hexv, 3, 4) if pad else hexv
        stored_len = 4 if pad else 3
        steps = [
            step(kit, f"CREATE TABLE t (b {T}(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
            step(kit, f"SELECT HEX({literal}), OCTET_LENGTH({literal})",
                 {"rows": [[kit.strcell(hexv), kit.intcell(3)]]}, "read",
                 basis=HEX_LITERAL_BASIS),
            step(kit, f"INSERT INTO t VALUES ({literal})", {}, "write", basis=ZERO_KEEP_BASIS),
            step(kit, "SELECT HEX(b), OCTET_LENGTH(b), b IS NULL FROM t",
                 {"rows": [[kit.strcell(stored_hex), kit.intcell(stored_len), kit.intcell(0)]]},
                 "read", basis=PAD_BASIS + "；零字节按原值保存"),
        ]
        if slug == "input-embedded-zero-real":
            steps.append(step(
                kit, "SELECT HEX(SUBSTRING(b, 2, 1)), HEX(SUBSTRING(b, 3, 1)) FROM t",
                {"rows": [[kit.strcell("00"), kit.strcell("42")]]}, "read",
                basis=SUBSTRING_BYTE_BASIS + "；第 2 字节为 0x00、第 3 字节为 0x42，"
                                             "证明零字节之后仍有非零字节（内嵌零而非尾零）"))
        items.append(ctx.case(kit, next_new_seq(), D, slug, steps, statement=statement,
                              atoms=_case_atoms("m4", "insert", "single-column-nullable",
                                                value_type=value_type, n=3, relation="shorter",
                                                zero_pos=zero_pos, row_shape="single-row"),
                              subject_atoms=_subject("storage-column", "m4",
                                                     "single-column-nullable"),
                              resolved=_resolved(f"{T}(4)", 4,
                                                 _facts(literal, hexv, 3, stored_hex, stored_len,
                                                        False))))
    # ---- 任务 15：同值不同输入类型对照（数字 vs 文本、0 vs '0'、多字节字符 vs 等价字节） ----
    same_value_ddl = (f"CREATE TABLE t (id INT PRIMARY KEY, b {T}(4)) "
                      f"ENGINE=InnoDB ROW_FORMAT=DYNAMIC")
    same_read = "SELECT id, HEX(b), OCTET_LENGTH(b), b IS NULL FROM t ORDER BY id"
    distinct_read = "SELECT COUNT(DISTINCT HEX(b)) FROM t"

    def same_value_case(slug, first_literal, first_type, second_literal, second_type, input_hex, n,
                        statement, basis, charset=None, observe_charset=False):
        stored_hex = _padded_hex(input_hex, n, 4) if pad else input_hex
        stored_len = 4 if pad else n
        steps = [step(kit, same_value_ddl, {}, "define")]
        if observe_charset:
            steps.append(step(
                kit, "SELECT @@character_set_client, @@character_set_connection", None, "observe",
                basis="记录连接字符集：本执行器以 utf8mb4 连接（lab/mysql8022/instance.py），"
                      "实际取值以本步骤为准；本步骤不设判据"))
        write_no = len(steps) + 1          # INSERT 所在步骤号
        steps.extend([
            step(kit, f"INSERT INTO t VALUES (1, {first_literal}), (2, {second_literal})",
                 {"affected": 2}, "write", basis=basis),
            step(kit, same_read,
                 {"rows": [[kit.intcell(1), kit.strcell(stored_hex), kit.intcell(stored_len),
                            kit.intcell(0)],
                           [kit.intcell(2), kit.strcell(stored_hex), kit.intcell(stored_len),
                            kit.intcell(0)]]}, "read", basis=basis),
            step(kit, distinct_read, {"rows": [[kit.intcell(1)]]}, "read",
                 basis="两个输入存储后的字节完全相同，COUNT(DISTINCT HEX(b)) 为 1"),
        ])
        # 输入绑定的 steps 只列该字面量在 SQL 中出现的步骤（与 T-binary-varwidth 的输入绑定一致）
        input_steps = [f"s{write_no:02d}"]
        items.append(ctx.case(
            kit, next_new_seq(), D, slug, steps, statement=statement,
            atoms=_case_atoms("m4", "insert", "with-other-column", row_shape="multi-row",
                              charset=charset),
            subject_atoms=_subject("storage-column", "m4", "with-other-column"),
            extra_bindings=[
                _input_binding("input-first", first_literal, first_type, n, "shorter", "none",
                               input_steps, charset=charset),
                _input_binding("input-second", second_literal, second_type, n, "shorter", "none",
                               input_steps),
            ],
            resolved=_resolved(
                f"{T}(4)", 4,
                _facts(first_literal, input_hex, n, stored_hex, stored_len, False),
                additional=[_facts(second_literal, input_hex, n, stored_hex, stored_len, False)],
                note="同值不同输入类型对照：主输入为第一个字面量，additional_inputs 为第二个；"
                     "两行存储字节相同")))

    same_value_case(
        "input-same-value-integer-vs-text", "123", "integer", "'123'", "numeric-text", "313233", 3,
        f"{T}(4) 同值不同输入类型对照：整数 123 与文本 '123' 写入后存储字节相同，"
        f"回读 HEX {'31323300' if pad else '313233'}、OCTET_LENGTH {4 if pad else 3}、IS NULL 0。",
        INT_TO_STR_BASIS)
    same_value_case(
        "input-same-value-zero-integer-vs-text", "0", "integer", "'0'", "numeric-text", "30", 1,
        f"{T}(4) 同值不同输入类型对照：整数 0 与文本 '0' 写入后存储字节相同，"
        f"回读 HEX {'30000000' if pad else '30'}、OCTET_LENGTH {4 if pad else 1}、IS NULL 0。",
        INT_TO_STR_BASIS)
    same_value_case(
        "input-same-value-multibyte-vs-bytes", "'中'", "multibyte", "X'E4B8AD'", "hex-literal",
        "E4B8AD", 3,
        f"{T}(4) 同值不同输入类型对照：在 utf8mb4 连接下（连接字符集以本例记录的 "
        "@@character_set_client 为准），多字节字符 '中' 与等价字节 X'E4B8AD' 写入后存储字节相同，"
        f"回读 HEX {'E4B8AD00' if pad else 'E4B8AD'}、OCTET_LENGTH {4 if pad else 3}、IS NULL 0；"
        "本例只覆盖当前连接字符集与该样本，未做其它连接字符集下的转换对照。",
        MULTIBYTE_BASIS, charset="utf8mb4", observe_charset=True)

    # ---- 任务 16：VARBINARY 行长边界与相邻值（仅 VARBINARY；DDL 可建 / 实际写满 / 越界写入分开记录） ----
    if not pad:
        def ddl_not_null(m):
            return f"CREATE TABLE t (b {T}({m}) NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC"

        def row_size_derivation(m):
            return (f"可复算推导：单列 NOT NULL 表的行大小 = VARBINARY({m}) 的 M+2 = {m + 2} 字节"
                    f"（M>255 时 2 个长度字节），{'不超过' if m + 2 <= 65535 else '超过'} 65535 字节上限")

        for m, slug, accepted in ((65533, "len-row-boundary-ddl-not-null-65533", True),
                                  (65534, "len-row-boundary-ddl-not-null-65534", False),
                                  (65535, "len-row-boundary-ddl-not-null-65535", False)):
            expected = {} if accepted else {"errno": 1118}
            steps = [step(kit, ddl_not_null(m), expected, "define",
                          basis=ROW_SIZE_BASIS + "；" + row_size_derivation(m))]
            if accepted:
                steps.append(step(kit, META_SQL, _meta(kit, ctx, m), "observe",
                                  basis="元数据 COLUMN_TYPE 为 varbinary(%d)，两个长度均为 %d" % (m, m)))
            steps.append(step(kit, _table_exists_sql(),
                              {"rows": [[kit.intcell(1 if accepted else 0)]]}, "observe",
                              basis="独立回查：DDL 是否产生表（与写入分开记录）", independent=True))
            items.append(ctx.case(
                kit, next_new_seq(), D, slug, steps,
                expect="success" if accepted else "reject",
                reject_step=None if accepted else 1,
                statement=(f"VARBINARY({m}) NOT NULL 单列表的 DDL："
                           + (f"可建表（行大小 {m}+2=65535 不超过上限），元数据长度为 {m}。"
                              if accepted else
                              f"被拒绝并报 1118（行大小 {m}+2={m + 2} 超过 65535 字节上限），库中不产生该表。")),
                atoms=_case_atoms(f"m{m}", "create-table", "single-column-not-null"),
                subject_atoms=_subject("storage-column", f"m{m}", "single-column-not-null"),
                resolved=_resolved(f"{T}({m})", m, _facts(None, None, None, None, None, None),
                                   note="本例只记录 DDL 是否可建：不写入，无输入、无存储值")))
        # 可空单列的 DDL 边界：手册未给出 NULL 位图的行大小口径，只能观察
        for m in (65532, 65533):
            items.append(ctx.case(
                kit, next_new_seq(), D, f"len-row-boundary-ddl-nullable-{m}", [
                    step(kit, f"CREATE TABLE t (b {T}({m}) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                         None, "define", basis="可空列的 NULL 位图如何计入行大小，手册未给出可复算规则；"
                                              "本步骤只记录实际成败"),
                    step(kit, META_SQL, None, "observe",
                         basis="建表成功时记录声明长度；建表被拒时本步骤被跳过"),
                    step(kit, _table_exists_sql(), None, "observe",
                         basis="独立回查：DDL 是否产生表（与写入分开记录）", independent=True),
                ], expect="either", no_criterion_reason=NULLABLE_ROW_SIZE_REASON,
                statement=f"VARBINARY({m}) 可空单列表的 DDL 是否可建，仅作观察"
                          f"（手册未说明 NULL 位图的行大小口径，不设判据）。",
                atoms=_case_atoms(f"m{m}", "create-table", "single-column-nullable"),
                subject_atoms=_subject("storage-column", f"m{m}", "single-column-nullable"),
                resolved=_resolved(f"{T}({m})", m, _facts(None, None, None, None, None, None),
                                   note="本例只记录 DDL 是否可建：不写入，无输入、无存储值")))
        # 实际写满：NOT NULL 65533（DDL 可建由上面的推导给出）
        items.append(ctx.case(
            kit, next_new_seq(), D, "len-row-boundary-write-full-not-null", [
                step(kit, ddl_not_null(65533), {}, "define",
                     basis=ROW_SIZE_BASIS + "；" + row_size_derivation(65533)),
                step(kit, "INSERT INTO t VALUES (REPEAT('A', 65533))", {"affected": 1}, "write",
                     basis="手册 13.3.3：VARBINARY 按字节保存不补齐；n=M=65533 时原样保存"),
                step(kit, "SELECT OCTET_LENGTH(b), b = REPEAT(X'41', 65533), b IS NULL FROM t",
                     {"rows": [[kit.intcell(65533), kit.intcell(1), kit.intcell(0)]]}, "read",
                     basis="写满 65533 字节：长度与内容一致，非 NULL"),
            ], statement="VARBINARY(65533) NOT NULL 单列表实际写满 65533 字节："
                         "OCTET_LENGTH 为 65533、内容全为 0x41、IS NULL 为 0。",
            atoms=_case_atoms("m65533", "insert", "single-column-not-null", value_type="repeat-fill",
                              n=65533, relation="exact", zero_pos="none", row_shape="single-row"),
            subject_atoms=_subject("storage-column", "m65533", "single-column-not-null"),
            resolved=_resolved(f"{T}(65533)", 65533,
                               _facts("REPEAT('A', 65533)", None, 65533, None, 65533, False),
                               note="输入与存储均为 65533 字节，HEX 过长未展开；"
                                    "步骤 s03 以 b = REPEAT(X'41', 65533) 断言内容全为 0x41")))
        # 越界写入：向 VARBINARY(65533) NOT NULL 写 65534 字节（严格模式）
        items.append(ctx.case(
            kit, next_new_seq(), D, "len-row-boundary-overlong-write-not-null", [
                step(kit, ddl_not_null(65533), {}, "define",
                     basis=ROW_SIZE_BASIS + "；" + row_size_derivation(65533)),
                step(kit, "INSERT INTO t VALUES (REPEAT('A', 65534))",
                     {"error_class": "data_too_long"}, "write",
                     basis="手册 13.3.3 / 7.1.11：严格模式下超过列长度的值报错且不插入"),
                step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(0)]]}, "read",
                     basis="被拒绝的写入不产生行", independent=True),
            ], expect="reject", reject_step=2, mode="strict",
            statement="严格模式下向 VARBINARY(65533) NOT NULL 写入 65534 字节被拒绝（数据过长错误），"
                      "表内仍为 0 行。",
            atoms=_case_atoms("m65533", "insert", "single-column-not-null", value_type="repeat-fill",
                              n=65534, relation="overlong", zero_pos="none", row_shape="single-row"),
            subject_atoms=_subject("storage-column", "m65533", "single-column-not-null"),
            resolved=_resolved(f"{T}(65533)", 65533,
                               _facts("REPEAT('A', 65534)", None, 65534, None, None, None),
                               note="严格模式超长被拒绝，不产生存储值")))

    return items, seq
