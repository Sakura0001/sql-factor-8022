"""深度模块 3：生成列（deep-gen）。

覆盖：BINARY/VARBINARY 分别作为生成列的来源列与结果列；VIRTUAL 与 STORED；恒等表达式与
非恒等表达式（CONCAT 追加、LEFT 截断、RPAD 补齐）；INSERT 后的实际生成值、UPDATE 后的
重新计算、显式 DEFAULT 写入、显式写入生成列被拒（generated_column_assign）及拒绝后的数据
状态；生成列上的二级索引与唯一索引；information_schema 元数据（COLUMN_TYPE、EXTRA、长度）；
SHOW CREATE TABLE 观察；来源列为 NULL 时的结果。

判据只来自手册规则：生成列的定义、求值时机与显式赋值限制（CREATE TABLE and Generated
Columns）、BINARY 右补 0x00 / VARBINARY 不补齐（BINARY and VARBINARY Types）、CONCAT/LEFT/
RPAD 语义、唯一索引重复键与 information_schema 元数据口径。手册没有覆盖的行为
（SHOW CREATE TABLE 的具体文本格式）记为观察，不从实测结果反填预期。
"""
from __future__ import annotations

import re

from tools.type_specs.binary_deep_base import atom_factors, step

D = "deep-gen"

SYNTAX_BASIS = ("手册 CREATE TABLE and Generated Columns：生成列语法为 col_name data_type "
                "[GENERATED ALWAYS] AS (expr) [VIRTUAL|STORED]，缺省为 VIRTUAL，同表可混用 "
                "VIRTUAL 与 STORED")
EVAL_BASIS = ("手册：生成列的值由表达式计算；表达式结果类型与声明类型不同时，按 MySQL 常规类型"
              "转换规则隐式转换到声明类型")
STORAGE_BASIS = ("手册：STORED 生成列在行插入或更新时计算并存储；VIRTUAL 生成列不存储，在读取行时计算")
DEFAULT_BASIS = ("手册：对生成列显式 INSERT、REPLACE 或 UPDATE 时，唯一允许的值是 DEFAULT")
PAD_BASIS = ("手册 BINARY and VARBINARY Types：BINARY 值存储时右补 0x00 到声明长度、取回时不裁掉"
             "尾部字节；VARBINARY 插入时不补齐、取回时不裁剪")
CONCAT_BASIS = ("手册 CONCAT()：返回各参数拼接后的字符串，参数含二进制字符串时结果为二进制字符串，"
                "任一参数为 NULL 时返回 NULL")
LEFT_BASIS = "手册 LEFT(str,len)：返回 str 最左边 len 个字符，任一参数为 NULL 时返回 NULL"
RPAD_BASIS = ("手册 RPAD(str,len,padstr)：返回 str 右补 padstr 到 len 个字符后的字符串，"
              "str 长于 len 时截短到 len 个字符")
VIRTUAL_INDEX_BASIS = "手册 Secondary Indexes and Generated Columns：InnoDB 支持在虚拟生成列上建二级索引"
UNIQUE_INDEX_BASIS = ("手册 Secondary Indexes and Generated Columns：包含虚拟列的二级索引可以定义为 "
                      "UNIQUE；唯一索引不允许重复键值")
META_BASIS = ("手册 INFORMATION_SCHEMA COLUMNS：EXTRA 对生成列为 VIRTUAL GENERATED 或 "
              "STORED GENERATED（其它情况为空）；COLUMN_TYPE 含类型名与长度；"
              "CHARACTER_MAXIMUM_LENGTH / CHARACTER_OCTET_LENGTH 是字符串列的最大长度（字符/字节），"
              "BINARY/VARBINARY 以字节计")
STAT_BASIS = ("手册 INFORMATION_SCHEMA STATISTICS：INDEX_NAME 为索引名、COLUMN_NAME 为索引列名、"
              "NON_UNIQUE 为 0 表示索引不能包含重复值、1 表示可以")
REJECT_BASIS = "被拒绝的语句不产生新行，也不修改已有行"
NULL_BASIS = ("手册：生成列的值取自表达式结果，表达式结果为 NULL 时可空列保存 NULL；"
              "CONCAT() 任一参数为 NULL 时返回 NULL")


def _pad(hexv, m):
    """把十六进制字节串右补 0x00 到 m 字节（BINARY(M) 的存储规则）。"""
    n = len(hexv) // 2
    if n > m:
        raise ValueError(f"{hexv} 已超过 {m} 字节")
    return hexv + "00" * (m - n)


def _src(ctx, hexv, m):
    """来源列写完后的实际字节：BINARY 右补到 m，VARBINARY 原样保存。"""
    return _pad(hexv, m) if ctx.padded else hexv


def _nbytes(hexv):
    return len(hexv) // 2


def _len(kit, hexv):
    return kit.intcell(_nbytes(hexv))


def build(ctx, kit, start):
    items = []
    seq = start
    T = ctx.name
    src = _src(ctx, "4142", 4)          # 来源列 b 写入 X'4142' 后的实际字节
    src_len = _nbytes(src)

    # 1) 恒等表达式：VIRTUAL 的 BINARY 结果列 与 STORED 的 VARBINARY 结果列
    g_hex = _pad(src, 8)
    items.append(ctx.case(kit, seq, D, "gen-identity-virtual-and-stored", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL, "
                  f"h VARBINARY(8) GENERATED ALWAYS AS (b) STORED) "
                  f"ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", basis=SYNTAX_BASIS),
        step(kit, "INSERT INTO t (b) VALUES (X'4142')", {}, "write"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b), HEX(g), OCTET_LENGTH(g), HEX(h), OCTET_LENGTH(h) "
                  "FROM t",
             {"rows": [[kit.strcell(src), _len(kit, src), kit.strcell(g_hex), kit.intcell(8),
                        kit.strcell(src), _len(kit, src)]]}, "read",
             basis=EVAL_BASIS + "。" + PAD_BASIS + "。" + STORAGE_BASIS),
    ], statement=(f"{T}(4) 作为来源列、恒等表达式的生成列：写入 X'4142' 后 b 回读 HEX {src}"
                  f"（{src_len} 字节），结果列 BINARY(8) VIRTUAL 的 g 右补 0x00 到 8 字节为 "
                  f"{g_hex}，结果列 VARBINARY(8) STORED 的 h 按字节保存为 {src}（{src_len} 字节）。")))
    seq += 1

    # 2) 非恒等表达式 CONCAT(b, X'FF')：VARBINARY 结果列 与 BINARY 结果列
    expr = src + "FF"
    g2 = expr
    h2 = _pad(expr, 8)
    items.append(ctx.case(kit, seq, D, "gen-concat-nonidentity", [
        step(kit, f"CREATE TABLE t (b {T}(4), "
                  f"g VARBINARY(8) GENERATED ALWAYS AS (CONCAT(b, X'FF')) VIRTUAL, "
                  f"h BINARY(8) GENERATED ALWAYS AS (CONCAT(b, X'FF')) STORED) "
                  f"ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", basis=SYNTAX_BASIS),
        step(kit, "INSERT INTO t (b) VALUES (X'4142')", {}, "write"),
        step(kit, "SELECT HEX(g), OCTET_LENGTH(g), HEX(h), OCTET_LENGTH(h) FROM t",
             {"rows": [[kit.strcell(g2), _len(kit, g2), kit.strcell(h2), kit.intcell(8)]]}, "read",
             basis=CONCAT_BASIS + "。" + EVAL_BASIS + "。" + PAD_BASIS),
    ], statement=(f"非恒等表达式 CONCAT(b, X'FF') 在 b 为 {src} 时得到 {expr}（{_nbytes(expr)} 字节）："
                  f"结果列 VARBINARY(8) VIRTUAL 的 g 不补齐，为 {g2}（{_nbytes(g2)} 字节）；"
                  f"结果列 BINARY(8) STORED 的 h 右补 0x00 到 8 字节，为 {h2}。")))
    seq += 1

    # 3) 对来源列做截断的表达式 LEFT(b, 2)
    cut = src[:4]
    g3 = _pad(cut, 6)
    h3 = cut
    items.append(ctx.case(kit, seq, D, "gen-expr-truncate-left", [
        step(kit, f"CREATE TABLE t (b {T}(4), "
                  f"g BINARY(6) GENERATED ALWAYS AS (LEFT(b, 2)) VIRTUAL, "
                  f"h VARBINARY(2) GENERATED ALWAYS AS (LEFT(b, 2)) STORED) "
                  f"ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", basis=SYNTAX_BASIS),
        step(kit, "INSERT INTO t (b) VALUES (X'4142')", {}, "write"),
        step(kit, "SELECT HEX(g), OCTET_LENGTH(g), HEX(h), OCTET_LENGTH(h) FROM t",
             {"rows": [[kit.strcell(g3), kit.intcell(6), kit.strcell(h3), kit.intcell(2)]]}, "read",
             basis=LEFT_BASIS + "。" + EVAL_BASIS + "。" + PAD_BASIS),
    ], statement=(f"对来源列做截断的表达式 LEFT(b, 2) 在 b 为 {src} 时得到 {cut}（2 字节）："
                  f"结果列 BINARY(6) VIRTUAL 的 g 右补 0x00 到 6 字节为 {g3}；"
                  f"结果列 VARBINARY(2) STORED 的 h 不补齐，为 {h3}（2 字节）。")))
    seq += 1

    # 4) 对来源列做补齐的表达式 RPAD(b, 6, X'FF')
    rpad = src + "FF" * (6 - src_len)
    g4 = rpad
    h4 = _pad(rpad, 8)
    items.append(ctx.case(kit, seq, D, "gen-expr-pad-rpad", [
        step(kit, f"CREATE TABLE t (b {T}(4), "
                  f"g VARBINARY(6) GENERATED ALWAYS AS (RPAD(b, 6, X'FF')) STORED, "
                  f"h BINARY(8) GENERATED ALWAYS AS (RPAD(b, 6, X'FF')) VIRTUAL) "
                  f"ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", basis=SYNTAX_BASIS),
        step(kit, "INSERT INTO t (b) VALUES (X'4142')", {}, "write"),
        step(kit, "SELECT HEX(g), OCTET_LENGTH(g), HEX(h), OCTET_LENGTH(h) FROM t",
             {"rows": [[kit.strcell(g4), kit.intcell(6), kit.strcell(h4), kit.intcell(8)]]}, "read",
             basis=RPAD_BASIS + "。" + EVAL_BASIS + "。" + PAD_BASIS),
    ], statement=(f"对来源列做补齐的表达式 RPAD(b, 6, X'FF') 在 b 为 {src} 时得到 {rpad}（6 字节）："
                  f"结果列 VARBINARY(6) STORED 的 g 为 {g4}（6 字节）；"
                  f"结果列 BINARY(8) VIRTUAL 的 h 再右补 0x00 到 8 字节，为 {h4}。")))
    seq += 1

    # 5) UPDATE 后的重新计算
    src_u = _src(ctx, "43", 4)
    g5 = _pad(src_u, 8)
    h5 = src_u + "FF"
    items.append(ctx.case(kit, seq, D, "gen-update-recompute", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL, "
                  f"h VARBINARY(8) GENERATED ALWAYS AS (CONCAT(b, X'FF')) STORED) "
                  f"ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", basis=SYNTAX_BASIS),
        step(kit, "INSERT INTO t (b) VALUES (X'4142')", {}, "write"),
        step(kit, "SELECT HEX(g), HEX(h) FROM t",
             {"rows": [[kit.strcell(_pad(src, 8)), kit.strcell(src + "FF")]]}, "read",
             basis=EVAL_BASIS + "。" + PAD_BASIS),
        step(kit, "UPDATE t SET b = X'43'", {}, "write", basis=STORAGE_BASIS),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b), HEX(g), OCTET_LENGTH(g), HEX(h), OCTET_LENGTH(h) "
                  "FROM t",
             {"rows": [[kit.strcell(src_u), _len(kit, src_u), kit.strcell(g5), kit.intcell(8),
                        kit.strcell(h5), _len(kit, h5)]]}, "read",
             basis=STORAGE_BASIS + "。" + EVAL_BASIS + "。" + PAD_BASIS),
    ], statement=(f"UPDATE 把来源列 b 改为 X'43' 后重新计算生成列：b 为 {src_u}（{_nbytes(src_u)} 字节），"
                  f"VIRTUAL 恒等表达式的 g 变为 {g5}（8 字节），"
                  f"STORED 的 CONCAT(b, X'FF') 变为 {h5}（{_nbytes(h5)} 字节）。")))
    seq += 1

    # 6) 显式写入 DEFAULT（生成列唯一允许的显式值）
    src_d = _src(ctx, "43", 4)
    g6a = _pad(src, 8)
    g6b = _pad(src_d, 8)
    items.append(ctx.case(kit, seq, D, "gen-explicit-default-allowed", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL, "
                  f"h VARBINARY(8) GENERATED ALWAYS AS (b) STORED) "
                  f"ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", basis=SYNTAX_BASIS),
        step(kit, "INSERT INTO t (b, g, h) VALUES (X'4142', DEFAULT, DEFAULT)", {}, "write",
             basis=DEFAULT_BASIS),
        step(kit, "SELECT HEX(g), OCTET_LENGTH(g), HEX(h), OCTET_LENGTH(h) FROM t",
             {"rows": [[kit.strcell(g6a), kit.intcell(8), kit.strcell(src), _len(kit, src)]]}, "read",
             basis=DEFAULT_BASIS + "。" + EVAL_BASIS + "。" + PAD_BASIS),
        step(kit, "UPDATE t SET b = X'43', g = DEFAULT, h = DEFAULT", {}, "write",
             basis=DEFAULT_BASIS),
        step(kit, "SELECT HEX(g), OCTET_LENGTH(g), HEX(h), OCTET_LENGTH(h) FROM t",
             {"rows": [[kit.strcell(g6b), kit.intcell(8), kit.strcell(src_d), _len(kit, src_d)]]},
             "read", basis=DEFAULT_BASIS + "。" + STORAGE_BASIS + "。" + PAD_BASIS),
    ], statement=(f"对生成列显式写入 DEFAULT 被接受：INSERT (b, g, h) VALUES (X'4142', DEFAULT, DEFAULT) "
                  f"后 g 为 {g6a}（8 字节）、h 为 {src}（{src_len} 字节）；"
                  f"UPDATE 同时把 b 改为 X'43' 并显式写 g = DEFAULT、h = DEFAULT 后，"
                  f"g 为 {g6b}、h 为 {src_d}。")))
    seq += 1

    # 7) 来源列为 NULL
    items.append(ctx.case(kit, seq, D, "gen-source-null", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL, "
                  f"h VARBINARY(8) GENERATED ALWAYS AS (CONCAT(b, X'FF')) STORED) "
                  f"ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", basis=SYNTAX_BASIS),
        step(kit, "INSERT INTO t (b) VALUES (NULL)", {}, "write",
             basis="手册：可空列写入 NULL 时保存 NULL"),
        step(kit, "SELECT HEX(g), OCTET_LENGTH(g), g IS NULL, HEX(h), OCTET_LENGTH(h), h IS NULL "
                  "FROM t",
             {"rows": [[kit.nullcell(), kit.nullcell(), kit.intcell(1),
                        kit.nullcell(), kit.nullcell(), kit.intcell(1)]]}, "read",
             basis=NULL_BASIS),
    ], statement=("来源列 b 为 NULL 时，恒等表达式的 g BINARY(8) 与 CONCAT(b, X'FF') 的 "
                  "h VARBINARY(8) 都为 NULL（HEX 与 OCTET_LENGTH 为 NULL、IS NULL 为 1），"
                  "BINARY 结果列不对 NULL 右补 0x00。")))
    seq += 1

    # 8) 显式 INSERT 写入生成列被拒 + 拒绝后状态
    items.append(ctx.case(kit, seq, D, "gen-explicit-insert-rejected", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL) "
                  f"ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", basis=SYNTAX_BASIS),
        step(kit, "INSERT INTO t (b) VALUES (X'4142')", {}, "write"),
        step(kit, "INSERT INTO t (b, g) VALUES (X'43', X'4343434343434343')",
             {"error_class": "generated_column_assign"}, "write",
             basis=DEFAULT_BASIS + "；项目错误类别 generated_column_assign（errno 3105）"),
        step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(1)]]}, "read",
             basis=REJECT_BASIS, independent=True),
        step(kit, "SELECT HEX(g) FROM t", {"rows": [[kit.strcell(_pad(src, 8))]]}, "read",
             basis=REJECT_BASIS, independent=True),
    ], expect="reject", reject_step=3,
        statement=(f"INSERT 显式给生成列 g 赋值 X'4343434343434343' 被拒绝（错误类别 "
                   f"generated_column_assign），被拒绝后表内仍只有原先 1 行且 g 为 {_pad(src, 8)}。")))
    seq += 1

    # 9) 显式 UPDATE 写入生成列被拒 + 拒绝后状态
    items.append(ctx.case(kit, seq, D, "gen-explicit-update-rejected", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL) "
                  f"ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", basis=SYNTAX_BASIS),
        step(kit, "INSERT INTO t (b) VALUES (X'4142')", {}, "write"),
        step(kit, "UPDATE t SET g = X'4343434343434343'",
             {"error_class": "generated_column_assign"}, "write",
             basis=DEFAULT_BASIS + "；项目错误类别 generated_column_assign（errno 3105）"),
        step(kit, "SELECT HEX(b), HEX(g) FROM t",
             {"rows": [[kit.strcell(src), kit.strcell(_pad(src, 8))]]}, "read",
             basis=REJECT_BASIS, independent=True),
    ], expect="reject", reject_step=3,
        statement=(f"UPDATE 显式给生成列 g 赋值 X'4343434343434343' 被拒绝（错误类别 "
                   f"generated_column_assign），被拒绝后 b 仍为 {src}、g 仍为 {_pad(src, 8)}。")))
    seq += 1

    # 10) 虚拟生成列上的二级索引：声明、元数据、写入与按生成列查询
    src_a = _src(ctx, "4143", 4)
    items.append(ctx.case(kit, seq, D, "gen-index-virtual-secondary", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL, "
                  f"INDEX idx_g (g)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
             basis=VIRTUAL_INDEX_BASIS),
        step(kit, "SELECT INDEX_NAME, COLUMN_NAME, NON_UNIQUE FROM information_schema.STATISTICS "
                  "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = 'idx_g'",
             {"rows": [[kit.strcell("idx_g"), kit.strcell("g"), kit.intcell(1)]]}, "observe",
             basis=STAT_BASIS),
        step(kit, "INSERT INTO t (b) VALUES (X'4142'), (X'43')", {}, "write"),
        step(kit, "SELECT HEX(g) FROM t WHERE g = X'4142000000000000'",
             {"rows": [[kit.strcell(_pad(src, 8))]]}, "read",
             basis=EVAL_BASIS + "。" + PAD_BASIS),
        step(kit, "UPDATE t SET b = X'4143' WHERE g = X'4142000000000000'", {}, "write",
             basis=STORAGE_BASIS),
        step(kit, "SELECT HEX(b), HEX(g) FROM t ORDER BY HEX(b)",
             {"rows": [[kit.strcell(src_a), kit.strcell(_pad(src_a, 8))],
                       [kit.strcell(_src(ctx, "43", 4)), kit.strcell(_pad(_src(ctx, "43", 4), 8))]]},
             "read", basis=EVAL_BASIS + "。" + PAD_BASIS),
    ], notes="只验证索引的声明、元数据与按生成列查询的结果，不断言优化器是否真的使用该索引。",
        statement=(f"在 VIRTUAL 生成列 g BINARY(8) 上可声明二级索引 idx_g（STATISTICS 中 INDEX_NAME "
                   f"为 idx_g、COLUMN_NAME 为 g、NON_UNIQUE 为 1）；写入两行后按 "
                   f"g = X'4142000000000000' 查询返回 HEX {_pad(src, 8)} 的那一行，"
                   f"把该行 b 改为 X'4143' 后其 g 变为 {_pad(src_a, 8)}。")))
    seq += 1

    # 11) 虚拟生成列上的唯一索引：重复来源值被拒
    items.append(ctx.case(kit, seq, D, "gen-index-unique-duplicate-rejected", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL, "
                  f"UNIQUE KEY uk_g (g)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
             basis=UNIQUE_INDEX_BASIS),
        step(kit, "INSERT INTO t (b) VALUES (X'4142')", {}, "write"),
        step(kit, "INSERT INTO t (b) VALUES (X'4142')", {"error_class": "duplicate_key"}, "write",
             basis=UNIQUE_INDEX_BASIS + "；项目错误类别 duplicate_key（errno 1062）"),
        step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(1)]]}, "read",
             basis=REJECT_BASIS, independent=True),
        step(kit, "SELECT HEX(g) FROM t", {"rows": [[kit.strcell(_pad(src, 8))]]}, "read",
             basis=REJECT_BASIS, independent=True),
    ], expect="reject", reject_step=3,
        statement=(f"在 VIRTUAL 生成列 g BINARY(8) 上声明唯一索引 uk_g 后，第二次写入相同来源值 "
                   f"X'4142' 因生成值 {_pad(src, 8)} 重复被拒绝（错误类别 duplicate_key），"
                   f"被拒绝后表内仍为 1 行。")))
    seq += 1

    # 12) 生成列元数据：COLUMN_TYPE、EXTRA 与长度
    items.append(ctx.case(kit, seq, D, "gen-metadata-column-type-extra", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL, "
                  f"h VARBINARY(8) GENERATED ALWAYS AS (CONCAT(b, X'FF')) STORED) "
                  f"ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", basis=SYNTAX_BASIS),
        step(kit, "SELECT COLUMN_NAME, COLUMN_TYPE, EXTRA, CHARACTER_MAXIMUM_LENGTH, "
                  "CHARACTER_OCTET_LENGTH FROM information_schema.COLUMNS "
                  "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' ORDER BY ORDINAL_POSITION",
             {"rows": [
                 [kit.strcell("b"), kit.strcell(f"{T.lower()}(4)"), kit.strcell(""),
                  kit.intcell(4), kit.intcell(4)],
                 [kit.strcell("g"), kit.strcell("binary(8)"), kit.strcell("VIRTUAL GENERATED"),
                  kit.intcell(8), kit.intcell(8)],
                 [kit.strcell("h"), kit.strcell("varbinary(8)"), kit.strcell("STORED GENERATED"),
                  kit.intcell(8), kit.intcell(8)],
             ]}, "observe", basis=META_BASIS),
    ], statement=(f"{T}(4) 来源列与生成列在 information_schema.COLUMNS 中的元数据：b 的 COLUMN_TYPE 为 "
                  f"{T.lower()}(4)、EXTRA 为空；VIRTUAL 生成列 g 的 COLUMN_TYPE 为 binary(8)、"
                  f"EXTRA 为 VIRTUAL GENERATED；STORED 生成列 h 的 COLUMN_TYPE 为 varbinary(8)、"
                  f"EXTRA 为 STORED GENERATED；两者的 CHARACTER_MAXIMUM_LENGTH 与 "
                  f"CHARACTER_OCTET_LENGTH 均为 8。")))
    seq += 1

    # 13) SHOW CREATE TABLE 的回显文本（手册未规定格式，仅观察）
    items.append(ctx.case(kit, seq, D, "gen-show-create-table-text", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL, "
                  f"h VARBINARY(8) GENERATED ALWAYS AS (CONCAT(b, X'FF')) STORED) "
                  f"ENGINE=InnoDB ROW_FORMAT=DYNAMIC", None, "define"),
        step(kit, "SHOW CREATE TABLE t", None, "observe",
             basis="手册未规定 SHOW CREATE TABLE 的具体文本格式（生成列子句的回显、关键字顺序与缩进），"
                   "只记录实际输出"),
    ], expect="either",
        no_criterion_reason="SHOW CREATE TABLE 的输出文本格式不在手册覆盖范围内（生成列子句如何回显未在 "
                            "8.0 手册中规定），本例只记录实际输出，不设判据",
        statement=("BINARY/VARBINARY 生成列定义在 SHOW CREATE TABLE 中的实际回显文本，"
                   "仅作观察（手册未规定该文本的具体格式）。")))
    seq += 1


    # 14) 生成列带 DEFAULT 子句（手册不允许）
    items.append(ctx.case(kit, seq, D, "gen-default-clause-rejected", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(4) GENERATED ALWAYS AS (b) VIRTUAL "
                  f"DEFAULT X'41') ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             {"error_class": "generated_column_default"}, "define",
             basis="手册：生成列不能带 DEFAULT 子句（Incorrect usage of DEFAULT and generated column）"),
        step(kit, "SELECT COUNT(*) FROM information_schema.TABLES "
                  "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't'",
             {"rows": [[kit.intcell(0)]]}, "observe",
             basis="被拒绝的建表不产生表", independent=True),
    ], expect="reject", reject_step=1,
        statement=f"在 {T}(4) 的 VIRTUAL 生成列上同时声明 DEFAULT 子句时建表被拒，库中不产生该表。"))
    seq += 1

    # 15) 虚拟生成列作为主键（手册不允许）
    items.append(ctx.case(kit, seq, D, "gen-virtual-primary-key-rejected", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(4) GENERATED ALWAYS AS (b) VIRTUAL "
                  f"PRIMARY KEY) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             {"error_class": "generated_column_primary_key"}, "define",
             basis="手册：虚拟生成列不能定义为 PRIMARY KEY"),
        step(kit, "SELECT COUNT(*) FROM information_schema.TABLES "
                  "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't'",
             {"rows": [[kit.intcell(0)]]}, "observe",
             basis="被拒绝的建表不产生表", independent=True),
    ], expect="reject", reject_step=1,
        statement=f"把 {T}(4) 的 VIRTUAL 生成列声明为 PRIMARY KEY 时建表被拒，库中不产生该表。"))
    seq += 1

    # 16) NOT NULL 生成列的来源为 NULL
    items.append(ctx.case(kit, seq, D, "gen-not-null-source-null", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(4) GENERATED ALWAYS AS (b) VIRTUAL NOT NULL) "
                  f"ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "INSERT INTO t(b) VALUES (NULL)", {"error_class": "not_null_violation"}, "write",
             basis="手册：NOT NULL 列写入 NULL 被拒；生成列的值由表达式决定"),
        step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(0)]]}, "read",
             basis="被拒绝的写入不产生行", independent=True),
    ], expect="reject", reject_step=2,
        statement=f"{T}(4) 的 NOT NULL 生成列在来源列为 NULL 时写入被拒，表仍为空。"))
    seq += 1

    # 17) 生成列结果类型比表达式结果窄（严格模式）
    items.append(ctx.case(kit, seq, D, "gen-result-narrower-strict", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(2) GENERATED ALWAYS AS (b) VIRTUAL) "
                  f"ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "INSERT INTO t(b) VALUES (X'41424344')", {"error_class": "data_too_long"}, "write",
             basis="手册：表达式结果按声明类型转换，超过声明长度时按严格模式规则处理"),
        step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(0)]]}, "read",
             basis="被拒绝的写入不产生行", independent=True),
    ], expect="reject", reject_step=2, mode="strict",
        statement=f"严格模式下，向 {T}(4) 的 BINARY(2) 生成列写入 4 字节来源值被拒（超长），表仍为空。"))
    seq += 1

    _apply_meta(ctx, items, _meta_table(ctx))
    return items, seq


# ===========================================================================
# fix-03 批次二 · 任务 10 / 11：原子因子、角色绑定与字节事实
#
# 这里用「场景 -> 元数据」的表驱动方式补齐，而不是在每个 ctx.case(...) 调用上追加参数：
# - 既有用例的 SQL、expected、expect、reject_step 一行未改（见 reviews/fix-03/batch2/）；
# - 任何场景缺元数据都会显式报错，不会静默退化成「没有因子、没有角色」的旧样例；
# - 主体绑定 t.b 的步骤收窄为「真正出现 t.b 的步骤」；生成结果列 g / h 与输入字面量各自
#   作为独立绑定出现（g / h 用 subject 角色、非 primary，object-role=generated-result），
#   这样 queries/factors.sql 的绑定级口径才能区分来源列与结果列。
# ===========================================================================


def _steps_where(case, pattern):
    rx = re.compile(pattern)
    cid = case["case_id"]
    return [f"{cid}.s{i:02d}" for i, s in enumerate(case["steps"], 1) if rx.search(s["sql"])]


def _primary_subject(case):
    for binding in case["bindings"]:
        if binding.get("role") == "subject" and binding.get("primary"):
            return binding
    raise RuntimeError(f"{case['case_id']}: 没有 primary subject 绑定")


def _apply_meta(ctx, items, table):
    """把场景表里的原子因子、角色绑定与 resolved 写进已生成的用例。"""
    for item in items:
        case = item["case"]
        slug = case["case_id"].split(".")[-2]
        spec = table.get(slug)
        if spec is None:
            raise RuntimeError(f"deep-gen 场景 {slug} 缺少原子因子/角色绑定元数据")
        case["factors"].update(atom_factors(ctx.package, spec.get("atoms")))
        subject = _primary_subject(case)
        subject["factors"] = atom_factors(ctx.package, spec["subject_atoms"])
        subject["steps"] = (spec.get("subject_steps")
                            or _steps_where(case, spec.get("subject_pattern", r"\bb\b")))
        subject["steps"] = [f"{case['case_id']}.{s}" if re.fullmatch(r"s\d{2}", s) else s
                            for s in subject["steps"]]
        if not subject["steps"]:
            raise RuntimeError(f"{case['case_id']}: 主体绑定没有匹配到任何步骤")
        case["resolved"] = spec["resolved"]
        for extra in spec.get("extra", []):
            case["bindings"].append(_binding(case, ctx, extra))


def _binding(case, ctx, spec):
    """按实体补一条绑定；步骤取「SQL 中真正出现该实体」的步骤。"""
    from lab.mysql8022 import casekit

    cid = case["case_id"]
    steps = spec.get("steps") or _steps_where(case, spec["pattern"])
    if not steps:
        raise RuntimeError(f"{cid}: 绑定 {spec['alias']} 没有匹配到任何步骤")
    return casekit.binding(
        cid, spec["alias"], spec.get("entity_kind", "column"), spec["entity_ref"],
        spec.get("role", "subject"), steps, decl=spec.get("decl"),
        primary=False, note=spec.get("note", ""), slug=spec.get("slug", spec["alias"]),
        factors=atom_factors(ctx.package, spec.get("atoms")))


def _lit(literal, steps_pattern, atoms, note):
    """输入字面量绑定（role=input）：输入 SQL 与参数不与任何列的属性混在一起。"""
    return {"alias": f"in-{_slug(literal)}", "entity_kind": "literal", "entity_ref": literal,
            "role": "input", "pattern": steps_pattern, "atoms": atoms, "note": note}


def _slug(text):
    out = "".join(ch if (ch.isalnum() or ch == "-") else "-" for ch in text.lower())
    return out.strip("-") or "value"


def _col(alias, ref, pattern, atoms, decl, note):
    return {"alias": alias, "entity_kind": "column", "entity_ref": ref, "role": "subject",
            "pattern": pattern, "atoms": atoms, "decl": decl, "note": note}


def _meta_table(ctx):
    """每个生成列场景的原子因子 / 角色绑定 / 字节事实。"""
    T = ctx.name
    pad = ctx.padded
    src = _src(ctx, "4142", 4)
    src_len = _nbytes(src)
    src_u = _src(ctx, "43", 4)
    src_a = _src(ctx, "4143", 4)
    g8 = _pad(src, 8)
    g8u = _pad(src_u, 8)
    g8a = _pad(src_a, 8)

    base_atoms = {"operation": "insert", "row-shape": "single-row",
                  "table-context": "single-column-nullable"}
    subject_base = {"object-role": "generated-source", "decl-length": "m4",
                    "table-context": "single-column-nullable"}
    in_4142 = _lit("X'4142'", r"X'4142'", {"input-value-type": "hex-literal",
                                          "input-length": "n2",
                                          "length-relation": "shorter",
                                          "zero-byte-position": "none"},
                   "写入来源列 b 的十六进制字面量（2 字节，短于声明长度 4）")
    in_43 = _lit("X'43'", r"X'43'", {"input-value-type": "hex-literal",
                                     "input-length": "n1",
                                     "length-relation": "shorter",
                                     "zero-byte-position": "none"},
                 "写入来源列 b 的十六进制字面量（1 字节）")
    in_null = _lit("NULL", r"VALUES\s*\(NULL\)", {"input-value-type": "sql-null",
                                     "length-relation": "not-applicable",
                                     "zero-byte-position": "not-applicable"},
                   "来源列写入 SQL NULL：没有字节数，不设 input-length")

    def atoms(**kw):
        out = dict(base_atoms)
        out.update(kw)
        return out

    def resolved(input_sql=None, input_hex=None, input_bytes=None,
                 stored_hex=None, stored_length=None, stored_is_null=None, **extra):
        out = {"declared": f"{T}(4)", "declared_length": 4,
               "input_sql": input_sql, "input_hex": input_hex, "input_bytes": input_bytes,
               "stored_hex": stored_hex, "stored_length": stored_length,
               "stored_is_null": stored_is_null,
               "stored_read_back": stored_hex is not None or stored_is_null is not None}
        out.update(extra)
        return out

    g_note = ("生成结果列：与来源列 b 分开绑定；generated-form 表示该列自身的 VIRTUAL/STORED 形态")
    table = {}

    # 1) 恒等表达式：g BINARY(8) VIRTUAL、h VARBINARY(8) STORED
    table["gen-identity-virtual-and-stored"] = {
        "atoms": atoms(**{"input-value-type": "hex-literal", "input-length": "n2",
                          "length-relation": "shorter", "zero-byte-position": "none"}),
        "subject_atoms": subject_base,
        "resolved": resolved("X'4142'", "4142", 2, src, src_len, False,
                            generated=[
                                {"column": "g", "declared": "BINARY(8)", "form": "VIRTUAL",
                                 "stored_hex": g8, "stored_length": 8},
                                {"column": "h", "declared": "VARBINARY(8)", "form": "STORED",
                                 "stored_hex": src, "stored_length": src_len}]),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m8"},
                 "g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL", g_note),
            _col("h", "t.h", r"\bh\b", {"object-role": "generated-result",
                                         "generated-form": "stored-result",
                                         "decl-length": "m8"},
                 "h VARBINARY(8) GENERATED ALWAYS AS (b) STORED", g_note),
            in_4142,
        ],
    }
    # 2) CONCAT(b, X'FF')：g VARBINARY(8) VIRTUAL、h BINARY(8) STORED
    table["gen-concat-nonidentity"] = {
        "atoms": atoms(**{"input-value-type": "hex-literal", "input-length": "n2",
                          "length-relation": "shorter", "zero-byte-position": "none"}),
        "subject_atoms": subject_base,
        "resolved": resolved("X'4142'", "4142", 2, src, src_len, False,
                            generated=[
                                {"column": "g", "declared": "VARBINARY(8)", "form": "VIRTUAL",
                                 "expression": "CONCAT(b, X'FF')", "stored_hex": src + "FF",
                                 "stored_length": _nbytes(src + "FF")},
                                {"column": "h", "declared": "BINARY(8)", "form": "STORED",
                                 "expression": "CONCAT(b, X'FF')",
                                 "stored_hex": _pad(src + "FF", 8), "stored_length": 8}]),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m8"},
                 "g VARBINARY(8) GENERATED ALWAYS AS (CONCAT(b, X'FF')) VIRTUAL", g_note),
            _col("h", "t.h", r"\bh\b", {"object-role": "generated-result",
                                         "generated-form": "stored-result",
                                         "decl-length": "m8"},
                 "h BINARY(8) GENERATED ALWAYS AS (CONCAT(b, X'FF')) STORED", g_note),
            in_4142,
        ],
    }
    # 3) LEFT(b, 2)：g BINARY(6) VIRTUAL、h VARBINARY(2) STORED（声明长度 6 不在枚举等级中 -> other）
    table["gen-expr-truncate-left"] = {
        "atoms": atoms(**{"input-value-type": "hex-literal", "input-length": "n2",
                          "length-relation": "shorter", "zero-byte-position": "none"}),
        "subject_atoms": subject_base,
        "resolved": resolved("X'4142'", "4142", 2, src, src_len, False,
                            generated=[
                                {"column": "g", "declared": "BINARY(6)", "form": "VIRTUAL",
                                 "expression": "LEFT(b, 2)",
                                 "stored_hex": _pad(src[:4], 6), "stored_length": 6},
                                {"column": "h", "declared": "VARBINARY(2)", "form": "STORED",
                                 "expression": "LEFT(b, 2)", "stored_hex": src[:4],
                                 "stored_length": 2}]),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "other"},
                 "g BINARY(6) GENERATED ALWAYS AS (LEFT(b, 2)) VIRTUAL（声明长度 6 无对应等级，取 other）",
                 g_note),
            _col("h", "t.h", r"\bh\b", {"object-role": "generated-result",
                                         "generated-form": "stored-result",
                                         "decl-length": "m2"},
                 "h VARBINARY(2) GENERATED ALWAYS AS (LEFT(b, 2)) STORED", g_note),
            in_4142,
        ],
    }
    # 4) RPAD(b, 6, X'FF')：g VARBINARY(6) STORED、h BINARY(8) VIRTUAL
    table["gen-expr-pad-rpad"] = {
        "atoms": atoms(**{"input-value-type": "hex-literal", "input-length": "n2",
                          "length-relation": "shorter", "zero-byte-position": "none"}),
        "subject_atoms": subject_base,
        "resolved": resolved("X'4142'", "4142", 2, src, src_len, False,
                            generated=[
                                {"column": "g", "declared": "VARBINARY(6)", "form": "STORED",
                                 "expression": "RPAD(b, 6, X'FF')",
                                 "stored_hex": src + "FF" * (6 - src_len), "stored_length": 6},
                                {"column": "h", "declared": "BINARY(8)", "form": "VIRTUAL",
                                 "expression": "RPAD(b, 6, X'FF')",
                                 "stored_hex": _pad(src + "FF" * (6 - src_len), 8),
                                 "stored_length": 8}]),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "stored-result",
                                         "decl-length": "other"},
                 "g VARBINARY(6) GENERATED ALWAYS AS (RPAD(b, 6, X'FF')) STORED（声明长度 6 取 other）",
                 g_note),
            _col("h", "t.h", r"\bh\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m8"},
                 "h BINARY(8) GENERATED ALWAYS AS (RPAD(b, 6, X'FF')) VIRTUAL", g_note),
            in_4142,
        ],
    }
    # 5) UPDATE 后重算：g BINARY(8) VIRTUAL、h VARBINARY(8) STORED
    table["gen-update-recompute"] = {
        "atoms": atoms(**{"operation": "update", "input-value-type": "hex-literal",
                          "input-length": "n2", "length-relation": "shorter",
                          "zero-byte-position": "none"}),
        "subject_atoms": subject_base,
        "resolved": resolved("X'4142'", "4142", 2, src, src_len, False,
                            inputs=[{"input_sql": "X'4142'", "input_hex": "4142",
                                     "input_bytes": 2},
                                    {"input_sql": "X'43'", "input_hex": "43",
                                     "input_bytes": 1}],
                            after_update={"input_sql": "X'43'", "stored_hex": src_u,
                                          "stored_length": _nbytes(src_u),
                                          "g_hex": g8u, "h_hex": src_u + "FF"},
                            generated=[
                                {"column": "g", "declared": "BINARY(8)", "form": "VIRTUAL",
                                 "stored_hex": g8, "stored_length": 8},
                                {"column": "h", "declared": "VARBINARY(8)", "form": "STORED",
                                 "expression": "CONCAT(b, X'FF')", "stored_hex": src + "FF",
                                 "stored_length": _nbytes(src + "FF")}]),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m8"},
                 "g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL", g_note),
            _col("h", "t.h", r"\bh\b", {"object-role": "generated-result",
                                         "generated-form": "stored-result",
                                         "decl-length": "m8"},
                 "h VARBINARY(8) GENERATED ALWAYS AS (CONCAT(b, X'FF')) STORED", g_note),
            in_4142,
            in_43,
        ],
    }
    # 6) 显式 DEFAULT
    table["gen-explicit-default-allowed"] = {
        "atoms": atoms(**{"input-value-type": "hex-literal", "input-length": "n2",
                          "length-relation": "shorter", "zero-byte-position": "none"}),
        "subject_atoms": subject_base,
        "resolved": resolved("X'4142'", "4142", 2, src, src_len, False,
                            inputs=[{"input_sql": "X'4142'", "input_hex": "4142",
                                     "input_bytes": 2},
                                    {"input_sql": "X'43'", "input_hex": "43",
                                     "input_bytes": 1}],
                            generated=[
                                {"column": "g", "declared": "BINARY(8)", "form": "VIRTUAL",
                                 "stored_hex": g8, "stored_length": 8},
                                {"column": "h", "declared": "VARBINARY(8)", "form": "STORED",
                                 "stored_hex": src, "stored_length": src_len}]),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m8"},
                 "g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL", g_note),
            _col("h", "t.h", r"\bh\b", {"object-role": "generated-result",
                                         "generated-form": "stored-result",
                                         "decl-length": "m8"},
                 "h VARBINARY(8) GENERATED ALWAYS AS (b) STORED", g_note),
            in_4142,
            in_43,
            _lit("DEFAULT", r"DEFAULT", {"input-value-type": "default-omitted",
                                         "length-relation": "not-applicable",
                                         "zero-byte-position": "not-applicable"},
                 "对生成列显式写入的 DEFAULT：生成列唯一允许的显式值，不带字节"),
        ],
    }
    # 7) 来源列为 NULL
    table["gen-source-null"] = {
        "atoms": atoms(**{"input-value-type": "sql-null",
                          "length-relation": "not-applicable",
                          "zero-byte-position": "not-applicable"}),
        "subject_atoms": subject_base,
        "resolved": resolved("NULL", None, None, None, None, True,
                            generated=[
                                {"column": "g", "declared": "BINARY(8)", "form": "VIRTUAL",
                                 "stored_hex": None, "stored_length": None,
                                 "stored_is_null": True},
                                {"column": "h", "declared": "VARBINARY(8)", "form": "STORED",
                                 "expression": "CONCAT(b, X'FF')", "stored_hex": None,
                                 "stored_length": None, "stored_is_null": True}]),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m8"},
                 "g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL", g_note),
            _col("h", "t.h", r"\bh\b", {"object-role": "generated-result",
                                         "generated-form": "stored-result",
                                         "decl-length": "m8"},
                 "h VARBINARY(8) GENERATED ALWAYS AS (CONCAT(b, X'FF')) STORED", g_note),
            in_null,
        ],
    }
    # 8) 显式 INSERT 写入生成列被拒
    table["gen-explicit-insert-rejected"] = {
        "atoms": atoms(**{"input-value-type": "hex-literal", "input-length": "n2",
                          "length-relation": "shorter", "zero-byte-position": "none"}),
        "subject_atoms": subject_base,
        "resolved": resolved("X'4142'", "4142", 2, src, src_len, False,
                            generated=[{"column": "g", "declared": "BINARY(8)",
                                        "form": "VIRTUAL", "stored_hex": g8,
                                        "stored_length": 8}],
                            rejected_input={"column": "g", "input_sql": "X'4343434343434343'",
                                            "input_hex": "4343434343434343",
                                            "input_bytes": 8,
                                            "reason": "手册：生成列显式写入只允许 DEFAULT"}),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m8"},
                 "g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL", g_note),
            in_4142,
            _lit("X'4343434343434343'", r"X'4343434343434343'",
                 {"input-value-type": "hex-literal", "input-length": "n8",
                  "length-relation": "exact", "zero-byte-position": "none"},
                 "对生成列 g 的显式写入值（8 字节，等于 g 的声明长度），语句被拒绝"),
        ],
    }
    # 9) 显式 UPDATE 写入生成列被拒
    table["gen-explicit-update-rejected"] = {
        "atoms": atoms(**{"operation": "update", "input-value-type": "hex-literal",
                          "input-length": "n2", "length-relation": "shorter",
                          "zero-byte-position": "none"}),
        "subject_atoms": subject_base,
        "resolved": resolved("X'4142'", "4142", 2, src, src_len, False,
                            generated=[{"column": "g", "declared": "BINARY(8)",
                                        "form": "VIRTUAL", "stored_hex": g8,
                                        "stored_length": 8}],
                            rejected_input={"column": "g", "input_sql": "X'4343434343434343'",
                                            "input_hex": "4343434343434343",
                                            "input_bytes": 8,
                                            "reason": "手册：生成列显式写入只允许 DEFAULT"}),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m8"},
                 "g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL", g_note),
            in_4142,
            _lit("X'4343434343434343'", r"X'4343434343434343'",
                 {"input-value-type": "hex-literal", "input-length": "n8",
                  "length-relation": "exact", "zero-byte-position": "none"},
                 "对生成列 g 的显式更新值（8 字节），语句被拒绝"),
        ],
    }
    # 10) VIRTUAL 生成列上的二级索引
    table["gen-index-virtual-secondary"] = {
        "atoms": atoms(**{"operation": "index-ddl", "row-shape": "multi-row",
                          "input-value-type": "hex-literal", "input-length": "n2",
                          "length-relation": "shorter", "zero-byte-position": "none"}),
        "subject_atoms": subject_base,
        "resolved": resolved("X'4142'", "4142", 2, src, src_len, False,
                            generated=[{"column": "g", "declared": "BINARY(8)",
                                        "form": "VIRTUAL", "stored_hex": g8,
                                        "stored_length": 8,
                                        "index": "idx_g（NON_UNIQUE=1）"}],
                            after_update={"input_sql": "X'4143'", "stored_hex": src_a,
                                          "g_hex": g8a}),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m8"},
                 "g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL，带二级索引 idx_g(g)", g_note),
            in_4142,
            in_43,
            _lit("X'4143'", r"X'4143'", {"input-value-type": "hex-literal",
                                         "input-length": "n2",
                                         "length-relation": "shorter",
                                         "zero-byte-position": "none"},
                 "UPDATE 把来源列改为 X'4143'（2 字节）"),
        ],
    }
    # 11) VIRTUAL 生成列上的唯一索引
    table["gen-index-unique-duplicate-rejected"] = {
        "atoms": atoms(**{"operation": "index-ddl", "input-value-type": "hex-literal",
                          "input-length": "n2", "length-relation": "shorter",
                          "zero-byte-position": "none"}),
        "subject_atoms": subject_base,
        "resolved": resolved("X'4142'", "4142", 2, src, src_len, False,
                            generated=[{"column": "g", "declared": "BINARY(8)",
                                        "form": "VIRTUAL", "stored_hex": g8,
                                        "stored_length": 8,
                                        "index": "uk_g（UNIQUE）"}],
                            rejected_input={"column": "b", "input_sql": "X'4142'",
                                            "input_hex": "4142", "input_bytes": 2,
                                            "reason": "生成值与已有行重复（唯一索引 1062）"}),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m8"},
                 "g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL，带唯一索引 uk_g(g)", g_note),
            in_4142,
        ],
    }
    # 12) 元数据（无写入）
    table["gen-metadata-column-type-extra"] = {
        "atoms": {"operation": "metadata-query", "row-shape": "not-applicable",
                  "table-context": "single-column-nullable"},
        "subject_atoms": subject_base,
        "subject_steps": ["s01", "s02"],
        "resolved": resolved(None, None, None, None, None, None,
                            columns=[
                                {"column": "b", "column_type": f"{T.lower()}(4)", "extra": "",
                                 "character_maximum_length": 4,
                                 "character_octet_length": 4},
                                {"column": "g", "column_type": "binary(8)",
                                 "extra": "VIRTUAL GENERATED",
                                 "character_maximum_length": 8,
                                 "character_octet_length": 8},
                                {"column": "h", "column_type": "varbinary(8)",
                                 "extra": "STORED GENERATED",
                                 "character_maximum_length": 8,
                                 "character_octet_length": 8}],
                            note="本例不写入任何行，列值不可回读"),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m8"},
                 "g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL", g_note)
            | {"steps": ["s01", "s02"]},
            _col("h", "t.h", r"\bh\b", {"object-role": "generated-result",
                                         "generated-form": "stored-result",
                                         "decl-length": "m8"},
                 "h VARBINARY(8) GENERATED ALWAYS AS (CONCAT(b, X'FF')) STORED", g_note)
            | {"steps": ["s01", "s02"]},
        ],
    }
    # 13) SHOW CREATE TABLE 文本（观察）
    table["gen-show-create-table-text"] = {
        "atoms": {"operation": "metadata-query", "row-shape": "not-applicable",
                  "table-context": "single-column-nullable"},
        "subject_atoms": subject_base,
        "resolved": resolved(None, None, None, None, None, None,
                            note="本例不写入任何行，且 SHOW CREATE TABLE 文本只作观察"),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m8"},
                 "g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL", g_note),
            _col("h", "t.h", r"\bh\b", {"object-role": "generated-result",
                                         "generated-form": "stored-result",
                                         "decl-length": "m8"},
                 "h VARBINARY(8) GENERATED ALWAYS AS (CONCAT(b, X'FF')) STORED", g_note),
        ],
    }
    # 14) 生成列带 DEFAULT 子句（建表被拒：未建成的表没有可回读的列值）
    table["gen-default-clause-rejected"] = {
        "atoms": {"operation": "create-table", "row-shape": "not-applicable",
                  "table-context": "single-column-nullable"},
        "subject_atoms": subject_base,
        "resolved": resolved(None, None, None, None, None, None, table_created=False,
                            note="CREATE TABLE 被拒，t.b 与 g 都不存在，不得写可回读的列值"),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m4"},
                 "被拒绝的声明：g BINARY(4) GENERATED ALWAYS AS (b) VIRTUAL DEFAULT X'41'",
                 g_note),
        ],
    }
    # 15) VIRTUAL 生成列作主键（建表被拒）
    table["gen-virtual-primary-key-rejected"] = {
        "atoms": {"operation": "create-table", "row-shape": "not-applicable",
                  "table-context": "single-column-nullable"},
        "subject_atoms": subject_base,
        "resolved": resolved(None, None, None, None, None, None, table_created=False,
                            note="CREATE TABLE 被拒，t.b 与 g 都不存在，不得写可回读的列值"),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m4"},
                 "被拒绝的声明：g BINARY(4) GENERATED ALWAYS AS (b) VIRTUAL PRIMARY KEY",
                 g_note),
        ],
    }
    # 16) NOT NULL 生成列的来源为 NULL（表已建成，写入被拒）
    table["gen-not-null-source-null"] = {
        "atoms": atoms(**{"input-value-type": "sql-null",
                          "length-relation": "not-applicable",
                          "zero-byte-position": "not-applicable"}),
        "subject_atoms": subject_base,
        "resolved": resolved("NULL", None, None, None, None, None, rows_after_reject=0,
                            generated=[{"column": "g", "declared": "BINARY(4)",
                                        "form": "VIRTUAL", "not_null": True,
                                        "stored_hex": None, "stored_length": None,
                                        "stored_is_null": None,
                                        "note": "写入被拒，表内没有行"}]),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m4"},
                 "g BINARY(4) GENERATED ALWAYS AS (b) VIRTUAL NOT NULL", g_note),
            in_null,
        ],
    }
    # 17) 生成列比表达式结果窄（严格模式）
    table["gen-result-narrower-strict"] = {
        "atoms": atoms(**{"input-value-type": "hex-literal", "input-length": "n4",
                          "length-relation": "overlong", "zero-byte-position": "none"}),
        "subject_atoms": subject_base,
        "resolved": resolved("X'41424344'", "41424344", 4, None, None, None,
                            rows_after_reject=0,
                            generated=[{"column": "g", "declared": "BINARY(2)",
                                        "form": "VIRTUAL", "stored_hex": None,
                                        "stored_length": None, "stored_is_null": None,
                                        "note": "写入被拒，表内没有行"}]),
        "extra": [
            _col("g", "t.g", r"\bg\b", {"object-role": "generated-result",
                                         "generated-form": "virtual-result",
                                         "decl-length": "m2"},
                 "g BINARY(2) GENERATED ALWAYS AS (b) VIRTUAL（比来源值窄）", g_note),
            _lit("X'41424344'", r"X'41424344'",
                 {"input-value-type": "hex-literal", "input-length": "n4",
                  "length-relation": "overlong", "zero-byte-position": "none"},
                 "来源列写入 4 字节值；对 g BINARY(2) 而言超长（length-relation 以 g 的声明长度计）"),
        ],
    }

    # 来源列只喂给一个 VIRTUAL 生成列的用例：generated-form 可以无歧义地记为 virtual-source；
    # 来源列同时喂给 VIRTUAL 与 STORED 两个生成列的用例（identity / concat / truncate / rpad /
    # update-recompute / explicit-default / source-null / metadata / show-create）不在来源列上记该因子，
    # 避免把两个形态压成一个取值。
    _single_virtual = ("gen-explicit-insert-rejected", "gen-explicit-update-rejected", "gen-index-virtual-secondary", "gen-index-unique-duplicate-rejected", "gen-default-clause-rejected", "gen-virtual-primary-key-rejected", "gen-not-null-source-null", "gen-result-narrower-strict")
    for _slug_name in _single_virtual:
        table[_slug_name]["subject_atoms"] = dict(table[_slug_name]["subject_atoms"],
                                                   **{"generated-form": "virtual-source"})
    return table
