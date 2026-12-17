"""深度模块 5：索引与约束。

覆盖：普通索引、唯一索引、主键、前缀索引、联合索引、外键（同类型 / 子列更宽 / 父子异类型 /
级联删除），每一类都把「声明接受」与「运行效果」分开验证，并给出拒绝后的数据状态。
判据只来自手册或可从手册规则推导的结论；EXPLAIN 是否命中索引只作观察，不作判据。
"""
from __future__ import annotations

import re

from tools.type_specs.binary_deep_base import FK_MANUAL, INDEX_MANUAL, atom_factors, step

META_STAT = ("SELECT INDEX_NAME, NON_UNIQUE FROM information_schema.STATISTICS "
             "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = '{name}'")
META_SUBPART = ("SELECT SUB_PART FROM information_schema.STATISTICS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = 'u'")
META_SEQ = ("SELECT SEQ_IN_INDEX, COLUMN_NAME FROM information_schema.STATISTICS "
            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = 'i' "
            "ORDER BY SEQ_IN_INDEX")

PAD_BASIS = "手册：BINARY(M) 写入不足 M 字节时右补 0x00；VARBINARY(M) 按字节保存不补齐"
UNIQUE_BASIS = "手册：唯一索引拒绝重复键值（ER_DUP_ENTRY 1062），重复按索引列的存储值判定"
FK_BASIS = ("手册：外键要求子表列的存储值在父表中存在（否则 ER_NO_REFERENCED_ROW_2 1452）；"
            "父行被引用时默认 RESTRICT（ER_ROW_IS_REFERENCED_2 1451）")
# 外键列类型与字节的判据来源（fix-03 批次二任务 19）
FK_TYPE_BASIS = ("手册 FOREIGN KEY Constraints：父子列必须是相似数据类型，字符串类型的长度不必相同；"
                 "非二进制字符串列的字符集与排序规则必须相同（二进制字符串列不受此限）")
PAD_COMPARE_BASIS = ("手册 The BINARY and VARBINARY Types：BINARY 值存储时右补 0x00 到声明长度、"
                     "取回时不裁掉尾部字节，全部字节参与比较；VARBINARY 插入不补齐、取回不裁剪，"
                     "全部字节参与比较")
GENCOL_FK_BASIS = ("手册 CREATE TABLE and Generated Columns：外键约束不能引用虚拟生成列；"
                   "STORED 生成列上的外键不能使用 ON UPDATE 的 CASCADE / SET NULL / SET DEFAULT，"
                   "也不能使用 ON DELETE 的 SET NULL / SET DEFAULT（ON DELETE CASCADE 不在禁止之列）")
ERR_3104_BASIS = ("服务端错误手册：3104 ER_WRONG_FK_OPTION_FOR_GENERATED_COLUMN "
                  "「Cannot define foreign key with %s clause on a generated column.」")
ERR_3733_BASIS = ("服务端错误手册：3733 ER_FK_CANNOT_USE_VIRTUAL_COLUMN "
                  "「Foreign key '%s' uses virtual column '%s' which is not supported.」（8.0.12 起）")
STORED_INDEX_BASIS = ("手册 Secondary Indexes and Generated Columns：InnoDB 支持在生成列上建二级索引；"
                      "STORED 生成列的索引与普通列索引同样按存储值判定唯一性")
# 收窄因果：既有的 4 个跨宽度 / 跨类型样例只断言「写入成败 + 子表行数」，
# 字节差异的因果交给新增用例 idx-fk-*-bytes（父行、成功子行、被拒后字节 + 无外键同定义对照列）。
NARROW_BASIS = ("本例只断言该写入的成败、错误号与子表行数；"
                "「子列存储字节与父键字节不同」这一因果不在本例的断言范围内，"
                "由同包新增用例 idx-fk-child-wider-bytes / idx-fk-cross-type-bytes 用父行、"
                "成功子行与无外键同定义对照列的真实字节另行验证")


def _count(kit, n):
    return {"rows": [[kit.intcell(n)]]}


def build(ctx, kit, start):
    items = []
    seq = start
    T = ctx.name
    pad = ctx.padded
    D = "deep-index"

    # 1) 普通索引：声明、元数据、写入与按列查询（不声称命中索引）
    items.append(ctx.case(kit, seq, D, "idx-plain", [
        step(kit, f"CREATE TABLE t (id INT PRIMARY KEY, b {T}(4), KEY i(b)) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
             basis="手册：BINARY/VARBINARY 列可直接作为索引列"),
        step(kit, META_STAT.format(name="i"),
             {"rows": [[kit.strcell("i"), kit.intcell(1)]]}, "observe",
             basis="普通二级索引 NON_UNIQUE=1"),
        step(kit, "INSERT INTO t VALUES (1, X'41000000'), (2, X'42000000'), (3, X'41000000')",
             {}, "write"),
        step(kit, "SELECT id FROM t WHERE b = X'41000000' ORDER BY id",
             {"rows": [[kit.intcell(1)], [kit.intcell(3)]]}, "read",
             basis="按索引列等值查询返回匹配行；本步骤不判定是否命中索引"),
    ], statement=f"{T}(4) 可建立普通索引 i(b)（NON_UNIQUE=1）；写入三行后按 b = X'41000000' "
                 "查询返回 id 1 与 3。本结论不声称查询命中了该索引。"))
    seq += 1

    # 2) 唯一索引：重复值
    dup_literal = "X'41000000'" if pad else "X'41'"
    dup_note = ("写入 'A' 后再写补齐后相同的 X'41000000'" if pad
                else "写入 'A' 后再写字节相同的 X'41'")
    items.append(ctx.case(kit, seq, D, "idx-unique-duplicate", [
        step(kit, f"CREATE TABLE t (b {T}(4), UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             {}, "define"),
        step(kit, "INSERT INTO t VALUES ('A')", {}, "write"),
        step(kit, f"INSERT INTO t VALUES ({dup_literal})", {"error_class": "duplicate_key"},
             "write", basis=UNIQUE_BASIS + "；" + PAD_BASIS),
        step(kit, "SELECT COUNT(*) FROM t", _count(kit, 1), "read",
             basis="被拒绝的写入不改变行数", independent=True),
    ], expect="reject", reject_step=3,
        statement=f"{T}(4) 唯一索引下，{dup_note} 被拒绝（1062），表内仍为 1 行。"))
    seq += 1

    # 3) 唯一索引：短值是否算重复
    if pad:
        items.append(ctx.case(kit, seq, D, "idx-unique-short-is-duplicate", [
            step(kit, f"CREATE TABLE t (b {T}(4), UNIQUE KEY u(b)) "
                      "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
            step(kit, "INSERT INTO t VALUES ('A')", {}, "write"),
            step(kit, "INSERT INTO t VALUES (X'4100')", {"error_class": "duplicate_key"}, "write",
                 basis=UNIQUE_BASIS + "；" + PAD_BASIS + "：X'4100' 补齐后与 'A' 相同"),
            step(kit, "SELECT COUNT(*) FROM t", _count(kit, 1), "read",
                 basis="被拒绝的写入不改变行数", independent=True),
        ], expect="reject", reject_step=3,
            statement=f"{T}(4) 唯一索引下，写入补齐后与已有值相同的 X'4100' 被拒绝（1062），表内仍为 1 行。"))
    else:
        items.append(ctx.case(kit, seq, D, "idx-unique-short-is-distinct", [
            step(kit, f"CREATE TABLE t (b {T}(4), UNIQUE KEY u(b)) "
                      "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
            step(kit, "INSERT INTO t VALUES ('A')", {}, "write"),
            step(kit, "INSERT INTO t VALUES (X'4100')", {}, "write",
                 basis=UNIQUE_BASIS + "；" + PAD_BASIS + "：VARBINARY 不补齐，字节不同即不同值"),
            step(kit, "SELECT HEX(b) FROM t ORDER BY HEX(b)",
                 {"rows": [[kit.strcell("41")], [kit.strcell("4100")]]}, "read"),
        ], statement=f"{T}(4) 唯一索引下，写入字节不同的 X'4100' 被接受，表内两行分别为 HEX 41 与 4100。"))
    seq += 1

    # 4) 唯一索引：多个 NULL
    items.append(ctx.case(kit, seq, D, "idx-unique-null", [
        step(kit, f"CREATE TABLE t (b {T}(4), UNIQUE KEY u(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             {}, "define"),
        step(kit, "INSERT INTO t VALUES (X'41000000'), (NULL), (NULL)", {}, "write",
             basis="手册：唯一索引允许多个 NULL"),
        step(kit, "SELECT COUNT(*), COUNT(b) FROM t",
             {"rows": [[kit.intcell(3), kit.intcell(1)]]}, "read"),
    ], statement=f"{T}(4) 唯一索引接受两个 NULL 与一个非 NULL 值：COUNT(*) 为 3、COUNT(b) 为 1。"))
    seq += 1

    # 5) 主键：重复与 NULL
    items.append(ctx.case(kit, seq, D, "idx-primary-duplicate", [
        step(kit, f"CREATE TABLE t (b {T}(4) NOT NULL PRIMARY KEY) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "INSERT INTO t VALUES (X'41000000')", {}, "write"),
        step(kit, "INSERT INTO t VALUES (X'41000000')", {"error_class": "duplicate_key"}, "write",
             basis=UNIQUE_BASIS),
        step(kit, "SELECT COUNT(*) FROM t", _count(kit, 1), "read",
             basis="被拒绝的写入不改变行数", independent=True),
    ], expect="reject", reject_step=3,
        statement=f"{T}(4) 主键下重复写入 X'41000000' 被拒绝（1062），表内仍为 1 行。"))
    seq += 1

    items.append(ctx.case(kit, seq, D, "idx-primary-null", [
        step(kit, f"CREATE TABLE t (b {T}(4) NOT NULL PRIMARY KEY) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "INSERT INTO t VALUES (NULL)", {"error_class": "not_null_violation"}, "write",
             basis="手册：主键列隐含 NOT NULL，写入 NULL 被拒"),
        step(kit, "SELECT COUNT(*) FROM t", _count(kit, 0), "read",
             basis="被拒绝的写入不产生行", independent=True),
    ], expect="reject", reject_step=2,
        statement=f"{T}(4) 主键列写入 NULL 被拒，表仍为空。"))
    seq += 1

    # 6) 前缀索引：SUB_PART 与非唯一前缀
    items.append(ctx.case(kit, seq, D, "idx-prefix-subpart", [
        step(kit, f"CREATE TABLE t (b {T}(4), KEY i(b(2))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             {}, "define", basis="手册：字符串与二进制列可使用前缀索引"),
        step(kit, "SELECT SUB_PART FROM information_schema.STATISTICS "
                  "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = 'i'",
             {"rows": [[kit.intcell(2)]]}, "observe", basis="SUB_PART 记录前缀长度 2"),
        step(kit, "INSERT INTO t VALUES (X'41424344'), (X'4142FFFF')", {}, "write",
             basis="非唯一前缀索引不拒绝前缀相同的值"),
        step(kit, "SELECT COUNT(*) FROM t", _count(kit, 2), "read"),
    ], statement=f"{T}(4) 上建立前缀长度 2 的非唯一索引 i(b(2))，SUB_PART 为 2；"
                 "写入两个前两字节相同的值都被接受，表内 2 行。"))
    seq += 1

    # 7) 前缀唯一索引：前缀冲突
    items.append(ctx.case(kit, seq, D, "idx-prefix-unique-collision", [
        step(kit, f"CREATE TABLE t (b {T}(4), UNIQUE KEY u(b(2))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             {}, "define"),
        step(kit, "INSERT INTO t VALUES (X'41424344')", {}, "write"),
        step(kit, "INSERT INTO t VALUES (X'4142FFFF')", {"error_class": "duplicate_key"}, "write",
             basis="手册：唯一前缀索引只按前缀长度比较，前缀相同即重复"),
        step(kit, "SELECT COUNT(*) FROM t", _count(kit, 1), "read",
             basis="被拒绝的写入不改变行数", independent=True),
        step(kit, "INSERT INTO t VALUES (X'4143FFFF')", {}, "write",
             requires=[2], basis="前缀不同的值可以写入"),
        step(kit, "SELECT HEX(b) FROM t ORDER BY HEX(b)",
             {"rows": [[kit.strcell("41424344")], [kit.strcell("4143FFFF")]]}, "read",
             requires=[5]),
    ], expect="reject", reject_step=3,
        statement=f"{T}(4) 的唯一前缀索引 u(b(2)) 下，前两字节相同的 X'4142FFFF' 被拒绝（1062），"
                  "前缀不同的 X'4143FFFF' 可写入，表内两行为 41424344 与 4143FFFF。"))
    seq += 1

    # 8) 联合索引
    items.append(ctx.case(kit, seq, D, "idx-composite", [
        step(kit, f"CREATE TABLE t (a INT, b {T}(4), KEY i(a, b)) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "INSERT INTO t VALUES (1, X'41000000'), (1, X'42000000'), (2, X'41000000')",
             {}, "write"),
        step(kit, "SELECT a, HEX(b) FROM t WHERE a = 1 ORDER BY b",
             {"rows": [[kit.intcell(1), kit.strcell("41000000")],
                       [kit.intcell(1), kit.strcell("42000000")]]}, "read",
             basis="按联合索引首列过滤后按第二列排序"),
        step(kit, META_SEQ,
             {"rows": [[kit.intcell(1), kit.strcell("a")],
                       [kit.intcell(2), kit.strcell("b")]]}, "observe",
             basis="联合索引列顺序为 a、b"),
    ], statement=f"{T}(4) 参与联合索引 i(a, b)：按 a=1 查询并按 b 排序得到 (1,41000000) 与 (1,42000000)，"
                 "元数据列序为 a、b。本结论不声称查询命中了该索引。"))
    seq += 1

    # 9) 外键：同类型
    items.append(ctx.case(kit, seq, D, "idx-fk-same-type", [
        step(kit, f"CREATE TABLE p (b {T}(4) NOT NULL PRIMARY KEY) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, f"CREATE TABLE t (b {T}(4), CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "INSERT INTO p VALUES (X'41000000')", {}, "write"),
        step(kit, "INSERT INTO t VALUES (X'41000000')", {}, "write",
             basis=FK_BASIS),
        step(kit, "INSERT INTO t VALUES (X'42000000')", {"error_class": "no_referenced_row"},
             "write", basis=FK_BASIS),
        step(kit, "SELECT COUNT(*) FROM t", _count(kit, 1), "read",
             basis="被拒绝的写入不改变行数", independent=True),
    ], expect="reject", reject_step=5,
        statement=f"父表 {T}(4) 主键与子表 {T}(4) 外键：写入与父行相同的值成功，"
                  "写入父表中不存在的 X'42000000' 被拒（1452），子表仍为 1 行。"))
    seq += 1

    # 10) 外键：父行删除与更新（RESTRICT）
    items.append(ctx.case(kit, seq, D, "idx-fk-parent-delete-restrict", [
        step(kit, f"CREATE TABLE p (b {T}(4) NOT NULL PRIMARY KEY) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, f"CREATE TABLE t (b {T}(4), CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "INSERT INTO p VALUES (X'41000000')", {}, "write"),
        step(kit, "INSERT INTO t VALUES (X'41000000')", {}, "write"),
        step(kit, "DELETE FROM p WHERE b = X'41000000'", {"error_class": "row_is_referenced"},
             "write", basis=FK_BASIS),
        step(kit, "SELECT (SELECT COUNT(*) FROM p), (SELECT COUNT(*) FROM t)",
             {"rows": [[kit.intcell(1), kit.intcell(1)]]}, "read",
             basis="被拒绝的删除不改变父子表", independent=True),
    ], expect="reject", reject_step=5,
        statement=f"子表引用父行时，未指定级联动作的 DELETE 父行被拒（1451），父子表各保留 1 行。"))
    seq += 1

    items.append(ctx.case(kit, seq, D, "idx-fk-parent-update-restrict", [
        step(kit, f"CREATE TABLE p (b {T}(4) NOT NULL PRIMARY KEY) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, f"CREATE TABLE t (b {T}(4), CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "INSERT INTO p VALUES (X'41000000')", {}, "write"),
        step(kit, "INSERT INTO t VALUES (X'41000000')", {}, "write"),
        step(kit, "UPDATE p SET b = X'42000000' WHERE b = X'41000000'",
             {"error_class": "row_is_referenced"}, "write", basis=FK_BASIS),
        step(kit, "SELECT HEX(b) FROM p", {"rows": [[kit.strcell("41000000")]]}, "read",
             basis="被拒绝的更新不改变父行", independent=True),
        step(kit, "SELECT HEX(b) FROM t", {"rows": [[kit.strcell("41000000")]]}, "read",
             basis="子行未被改变", independent=True),
    ], expect="reject", reject_step=5,
        statement=f"子表引用父行时，把父键更新为 X'42000000' 被拒（1451），父子表的值仍为 41000000。"))
    seq += 1

    # 11) 外键：子列更宽（只断言写入成败与子表行数；字节因果见 idx-fk-child-wider-bytes）
    items.append(ctx.case(kit, seq, D, "idx-fk-child-wider", [
        step(kit, f"CREATE TABLE p (b {T}(4) NOT NULL PRIMARY KEY) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, f"CREATE TABLE t (b {T}(8), CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
             basis="声明层面被接受；运行效果取决于存储后的字节值"),
        step(kit, "INSERT INTO p VALUES (X'41000000')", {}, "write"),
        step(kit, "INSERT INTO t VALUES (X'41000000')",
             {"error_class": "no_referenced_row"} if pad else {}, "write",
             basis=FK_BASIS + "；" + NARROW_BASIS),
        step(kit, "SELECT COUNT(*) FROM t", _count(kit, 0 if pad else 1), "read",
             basis="按上一步的成败回查子表行数；本步骤只回查行数，不回读字节", independent=True),
    ], expect="reject" if pad else "success", reject_step=4 if pad else None,
        statement=(f"父表 {T}(4)、子表 {T}(8) 的外键声明被接受；"
                   + ("向子表写入 X'41000000' 被拒（1452），子表保持 0 行。"
                      if pad else
                      "向子表写入 X'41000000' 成功，子表 1 行。")
                   + "本例只断言写入成败与子表行数，不断言字节差异的因果"
                     "（父行、子行与被拒候选值的真实字节见 idx-fk-child-wider-bytes）。")))
    seq += 1

    # 12) 外键：父子异类型
    other = "VARBINARY" if pad else "BINARY"
    items.append(ctx.case(kit, seq, D, "idx-fk-cross-type", [
        step(kit, f"CREATE TABLE p (b {other}(4) NOT NULL PRIMARY KEY) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, f"CREATE TABLE t (b {T}(4), CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
             basis="声明层面被接受；运行效果取决于存储后的字节值是否等于父行值"),
        step(kit, "INSERT INTO p VALUES (X'41000000')", {}, "write"),
        step(kit, "INSERT INTO t VALUES (X'41000000')", {}, "write", basis=FK_BASIS),
        step(kit, "INSERT INTO t VALUES (X'4100')",
             {} if pad else {"error_class": "no_referenced_row"}, "write",
             basis=FK_BASIS + "；" + NARROW_BASIS),
        step(kit, "SELECT COUNT(*) FROM t", _count(kit, 2 if pad else 1), "read",
             basis="按上一步的成败回查子表行数；本步骤只回查行数，不回读字节", independent=True),
    ], expect="success" if pad else "reject", reject_step=None if pad else 5,
        statement=(f"父表 {other}(4)、子表 {T}(4) 的外键声明被接受；"
                   + ("X'41000000' 与 X'4100' 都写入成功，子表 2 行。"
                      if pad else
                      "写入 X'41000000' 成功，写入 X'4100' 被拒（1452），子表 1 行。")
                   + "本例只断言写入成败与子表行数，不断言字节差异的因果"
                     "（父行、子行与被拒候选值的真实字节见 idx-fk-cross-type-bytes）。")))
    seq += 1

    # 13) 外键：ON DELETE CASCADE
    items.append(ctx.case(kit, seq, D, "idx-fk-cascade-delete", [
        step(kit, f"CREATE TABLE p (b {T}(4) NOT NULL PRIMARY KEY) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, f"CREATE TABLE t (b {T}(4), CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b) "
                  "ON DELETE CASCADE) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "INSERT INTO p VALUES (X'41000000')", {}, "write"),
        step(kit, "INSERT INTO t VALUES (X'41000000')", {}, "write"),
        step(kit, "DELETE FROM p WHERE b = X'41000000'", {}, "write",
             basis="手册：ON DELETE CASCADE 时删除父行会级联删除子行"),
        step(kit, "SELECT (SELECT COUNT(*) FROM p), (SELECT COUNT(*) FROM t)",
             {"rows": [[kit.intcell(0), kit.intcell(0)]]}, "read"),
    ], statement=f"子表外键声明 ON DELETE CASCADE 时，删除父行后父子表都为空。"))
    seq += 1

    # 14) EXPLAIN：只作观察
    items.append(ctx.case(kit, seq, D, "idx-explain-observed", [
        step(kit, f"CREATE TABLE t (id INT PRIMARY KEY, b {T}(4), KEY i(b)) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "INSERT INTO t VALUES (1, X'41000000'), (2, X'42000000')", {}, "write"),
        step(kit, "EXPLAIN SELECT id FROM t WHERE b = X'41000000'", None, "read",
             basis="执行计划是否命中索引依赖优化器与统计信息，本例只记录实际输出"),
    ], expect="either",
        no_criterion_reason="EXPLAIN 输出依赖优化器选择，没有可独立推出的判据；"
                            "查询结果正确不能证明命中索引，故本例不设判据",
        statement=f"{T}(4) 普通索引下 EXPLAIN SELECT 的实际输出，仅作观察，不作为命中索引的证据。"))
    seq += 1

    # ======================================================================
    # fix-03 批次二 · 任务 19 / 20 新增用例（只追加；编号用 ctx.extra_seq()）
    # - 既有 case_id 与 build() 返回的 seq 都不变；
    # - 判据来自手册或可复算推导（见各步骤 basis），不从实测反填；
    # - 外键类新例给出父行、成功子行、被拒后子表与「无外键同定义对照列」的真实字节，
    #   只有对照充分时才写因果；被拒的候选值在子表里读不到，改由对照列给出它的存储字节。
    # ======================================================================
    child_wider_hex = _pad_hex("41000000", 8) if pad else "41000000"
    child_short_hex = _pad_hex("4100", 8) if pad else "4100"
    ctl_wider_rows = ([[kit.strcell(child_wider_hex), kit.intcell(8)],
                       [kit.strcell(child_short_hex), kit.intcell(8 if pad else 2)]]
                      if pad else
                      [[kit.strcell("4100"), kit.intcell(2)],
                       [kit.strcell("41000000"), kit.intcell(4)]])

    # ---- 任务 19-1：跨宽度（父 T(4)、子 T(8)）的真实字节 ----
    items.append(ctx.case(kit, ctx.extra_seq(), D, "idx-fk-child-wider-bytes", [
        step(kit, f"CREATE TABLE p (b {T}(4) NOT NULL PRIMARY KEY) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, f"CREATE TABLE t (b {T}(8), CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", basis=FK_TYPE_BASIS),
        step(kit, f"CREATE TABLE log (b {T}(8)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
             basis="无外键的同定义对照列：只用于确认被拒候选值本应存储成什么字节"),
        step(kit, "INSERT INTO p VALUES (X'41000000')", {}, "write"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM p",
             {"rows": [[kit.strcell("41000000"), kit.intcell(4)]]}, "read",
             basis="父行的真实字节：写入 4 字节字面量，父列声明长度也是 4"),
        step(kit, "INSERT INTO t VALUES (X'41000000')",
             {"error_class": "no_referenced_row"} if pad else {}, "write", basis=FK_BASIS),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM t",
             {"rows": []} if pad else
             {"rows": [[kit.strcell("41000000"), kit.intcell(4)]]}, "read",
             basis="成功子行的真实字节；被拒时子表为空", independent=True),
        step(kit, "INSERT INTO t VALUES (X'4100')", {"error_class": "no_referenced_row"}, "write",
             requires=[2], basis=FK_BASIS),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM t",
             {"rows": []} if pad else
             {"rows": [[kit.strcell("41000000"), kit.intcell(4)]]}, "read",
             basis="被拒后的子表真实字节：行数与内容都不得变化", independent=True),
        step(kit, "INSERT INTO log VALUES (X'41000000'), (X'4100')", {}, "write", requires=[3],
             basis="对照列写入与子表完全相同的两个候选值"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM log ORDER BY HEX(b), OCTET_LENGTH(b)",
             {"rows": ctl_wider_rows}, "read", requires=[10],
             basis=PAD_COMPARE_BASIS + "；对照列没有外键，因此可以回读被拒候选值的存储字节"),
    ], expect="reject", reject_step=6 if pad else 8,
        notes="fix-03 批次二任务 19 新增：跨宽度外键的字节对照",
        statement=(
            f"父表 {T}(4) 主键与子表 {T}(8) 外键：父行真实字节为 41000000（4 字节）；"
            + ("向子表写入 X'41000000' 与 X'4100' 都被拒（1452），子表保持 0 行；"
               "无外键的同定义列 log.b 显示这两个候选值存储后都是 "
               f"{child_wider_hex}（8 字节）。在本例样本上，子列存储字节（8 字节）与父键字节"
               "（4 字节）不同与被拒同时出现；本例未做全值域验证，不声称「任何子表值都无法匹配」。"
               if pad else
               "向子表写入 X'41000000' 成功且回读为 41000000（4 字节）；写入 X'4100' 被拒（1452），"
               "子表仍只有该行；无外键的同定义列 log.b 显示 X'4100' 存储为 4100（2 字节），"
               "与父键字节 41000000 不同。"))))

    # ---- 任务 19-2：跨类型（父 other(4)、子 T(4)）的真实字节 ----
    cross_short = _pad_hex("4100", 4) if pad else "4100"
    cross_bad = _pad_hex("42", 4) if pad else "42"
    cross_child_rows_after_short = (
        [[kit.strcell("41000000"), kit.intcell(4)],
         [kit.strcell("41000000"), kit.intcell(4)]] if pad else
        [[kit.strcell("41000000"), kit.intcell(4)]])
    ctl_cross_rows = ([[kit.strcell(cross_short), kit.intcell(4 if pad else 2)],
                       [kit.strcell(cross_bad), kit.intcell(4 if pad else 1)]])
    items.append(ctx.case(kit, ctx.extra_seq(), D, "idx-fk-cross-type-bytes", [
        step(kit, f"CREATE TABLE p (b {other}(4) NOT NULL PRIMARY KEY) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, f"CREATE TABLE t (b {T}(4), CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", basis=FK_TYPE_BASIS),
        step(kit, f"CREATE TABLE log (b {T}(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
             basis="无外键的同定义对照列：只用于确认被拒候选值本应存储成什么字节"),
        step(kit, "INSERT INTO p VALUES (X'41000000')", {}, "write"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM p",
             {"rows": [[kit.strcell("41000000"), kit.intcell(4)]]}, "read",
             basis="父行（" + other + "(4)）的真实字节"),
        step(kit, "INSERT INTO t VALUES (X'41000000')", {}, "write", basis=FK_BASIS),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM t",
             {"rows": [[kit.strcell("41000000"), kit.intcell(4)]]}, "read",
             basis="成功子行的真实字节", independent=True),
        step(kit, "INSERT INTO t VALUES (X'4100')",
             {} if pad else {"error_class": "no_referenced_row"}, "write",
             requires=[2], basis=FK_BASIS),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM t ORDER BY HEX(b)",
             {"rows": cross_child_rows_after_short}, "read",
             basis="第二行写入后的子表真实字节", independent=True),
        step(kit, "INSERT INTO t VALUES (X'42')", {"error_class": "no_referenced_row"}, "write",
             requires=[2], basis=FK_BASIS),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM t ORDER BY HEX(b)",
             {"rows": cross_child_rows_after_short}, "read",
             basis="被拒后的子表真实字节：行数与内容都不得变化", independent=True),
        step(kit, "INSERT INTO log VALUES (X'4100'), (X'42')", {}, "write", requires=[3],
             basis="对照列写入与子表完全相同的两个候选值"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM log ORDER BY HEX(b)",
             {"rows": ctl_cross_rows}, "read", requires=[12],
             basis=PAD_COMPARE_BASIS + "；对照列没有外键，因此可以回读被拒候选值的存储字节"),
    ], expect="reject", reject_step=10 if pad else 8,
        notes="fix-03 批次二任务 19 新增：跨类型外键的字节对照",
        statement=(
            f"父表 {other}(4) 主键与子表 {T}(4) 外键：父行真实字节为 41000000（4 字节）；"
            "写入子表 X'41000000' 成功且回读为 41000000（4 字节）；"
            + ("写入 X'4100' 也成功，子表两行的真实字节都是 41000000（4 字节）；"
               if pad else
               "写入 X'4100' 被拒（1452），子表仍只有 41000000 那一行；")
            + f"写入 X'42' 被拒（1452），子表字节不变；无外键的同定义列 log.b 显示 "
              f"X'4100' 存储为 {cross_short}（{4 if pad else 2} 字节）、"
              f"X'42' 存储为 {cross_bad}（{4 if pad else 1} 字节）。")))

    # ---- 任务 20-1：STORED 生成列上的二级索引 ----
    src_4142 = _pad_hex("4142", 4) if pad else "4142"
    src_43 = _pad_hex("43", 4) if pad else "43"
    src_4143 = _pad_hex("4143", 4) if pad else "4143"
    g_4142 = _pad_hex(src_4142, 8)
    g_43 = _pad_hex(src_43, 8)
    g_4143 = _pad_hex(src_4143, 8)
    items.append(ctx.case(kit, ctx.extra_seq(), D, "idx-gencol-stored-secondary", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(8) GENERATED ALWAYS AS (b) STORED, "
                  "INDEX idx_g (g)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
             basis=STORED_INDEX_BASIS),
        step(kit, "SELECT INDEX_NAME, COLUMN_NAME, NON_UNIQUE FROM information_schema.STATISTICS "
                  "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = 'idx_g'",
             {"rows": [[kit.strcell("idx_g"), kit.strcell("g"), kit.intcell(1)]]}, "observe",
             basis="手册 INFORMATION_SCHEMA STATISTICS：NON_UNIQUE=1 表示可含重复值"),
        step(kit, "INSERT INTO t (b) VALUES (X'4142'), (X'43')", {}, "write"),
        step(kit, "SELECT HEX(b), HEX(g), OCTET_LENGTH(g) FROM t ORDER BY HEX(b)",
             {"rows": [[kit.strcell(src_4142), kit.strcell(g_4142), kit.intcell(8)],
                       [kit.strcell(src_43), kit.strcell(g_43), kit.intcell(8)]]}, "read",
             basis=PAD_COMPARE_BASIS + "；STORED 生成列的值由表达式对来源列求值后再按声明类型存储"),
        step(kit, "SELECT HEX(g) FROM t WHERE g = X'4142000000000000'",
             {"rows": [[kit.strcell(g_4142)]]}, "read",
             basis="按生成列等值查询返回匹配行；本步骤不判定是否命中索引"),
        step(kit, "UPDATE t SET b = X'4143' WHERE g = X'4142000000000000'", {}, "write",
             requires=[3], basis="手册：STORED 生成列在行更新时重新计算"),
        step(kit, "SELECT HEX(b), HEX(g) FROM t ORDER BY HEX(b)",
             {"rows": [[kit.strcell(src_4143), kit.strcell(g_4143)],
                       [kit.strcell(src_43), kit.strcell(g_43)]]}, "read", requires=[6],
             basis="更新后 STORED 生成列随来源列重算"),
    ], notes="fix-03 批次二任务 20 新增：STORED 生成列上的二级索引（gen 模块已有 VIRTUAL 索引用例）",
        statement=(f"在 STORED 生成列 g BINARY(8) 上可声明二级索引 idx_g（STATISTICS 中 "
                   f"INDEX_NAME=idx_g、COLUMN_NAME=g、NON_UNIQUE=1）；写入 X'4142' 与 X'43' 后 "
                   f"g 分别为 {g_4142} 与 {g_43}（均 8 字节）；按 g = X'4142000000000000' 查询返回 "
                   f"{g_4142} 那一行；把该行 b 改为 X'4143' 后 g 变为 {g_4143}。"
                   "本结论不声称查询命中了该索引。")))

    # ---- 任务 20-2：STORED 生成列上的唯一索引 ----
    items.append(ctx.case(kit, ctx.extra_seq(), D, "idx-gencol-stored-unique-duplicate", [
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(8) GENERATED ALWAYS AS (b) STORED, "
                  "UNIQUE KEY uk_g (g)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
             basis=STORED_INDEX_BASIS),
        step(kit, "INSERT INTO t (b) VALUES (X'4142')", {}, "write"),
        step(kit, "INSERT INTO t (b) VALUES (X'4142')", {"error_class": "duplicate_key"}, "write",
             basis=UNIQUE_BASIS + "；生成值 " + g_4142 + " 与已有行重复"),
        step(kit, "SELECT COUNT(*) FROM t", _count(kit, 1), "read",
             basis="被拒绝的写入不改变行数", independent=True),
        step(kit, "SELECT HEX(b), HEX(g) FROM t",
             {"rows": [[kit.strcell(src_4142), kit.strcell(g_4142)]]}, "read",
             basis="被拒绝后已有行的字节不变", independent=True),
    ], expect="reject", reject_step=3,
        notes="fix-03 批次二任务 20 新增：STORED 生成列上的唯一索引",
        statement=(f"在 STORED 生成列 g BINARY(8) 上声明唯一索引 uk_g 后，第二次写入相同来源值 "
                   f"X'4142' 因生成值 {g_4142} 重复被拒（1062）；被拒后表内仍为 1 行，"
                   f"其 b 为 {src_4142}、g 为 {g_4142}。")))

    # ---- 任务 20-3：外键落在 STORED 生成列上（父键与生成列同类型同宽）----
    items.append(ctx.case(kit, ctx.extra_seq(), D, "idx-fk-on-stored-gencol", [
        step(kit, "CREATE TABLE p (b BINARY(8) NOT NULL PRIMARY KEY) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(8) GENERATED ALWAYS AS (b) STORED, "
                  "CONSTRAINT fk FOREIGN KEY (g) REFERENCES p(b)) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
             basis=FK_TYPE_BASIS + "；" + GENCOL_FK_BASIS),
        step(kit, "SELECT CONSTRAINT_NAME, TABLE_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME, "
                  "REFERENCED_COLUMN_NAME FROM information_schema.KEY_COLUMN_USAGE "
                  "WHERE TABLE_SCHEMA = DATABASE() AND CONSTRAINT_NAME = 'fk'",
             {"rows": [[kit.strcell("fk"), kit.strcell("t"), kit.strcell("g"),
                        kit.strcell("p"), kit.strcell("b")]]}, "observe",
             basis="手册 INFORMATION_SCHEMA KEY_COLUMN_USAGE：外键列与被引用列"),
        step(kit, "INSERT INTO p VALUES (X'4100000000000000')", {}, "write"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM p",
             {"rows": [[kit.strcell("4100000000000000"), kit.intcell(8)]]}, "read",
             basis="父行真实字节（8 字节，与生成列同类型同宽）"),
        step(kit, "INSERT INTO t (b) VALUES (X'41000000')", {}, "write", basis=FK_BASIS),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b), HEX(g), OCTET_LENGTH(g) FROM t",
             {"rows": [[kit.strcell("41000000"), kit.intcell(4),
                        kit.strcell("4100000000000000"), kit.intcell(8)]]}, "read",
             basis=PAD_COMPARE_BASIS + "；成功子行的来源列字节与生成列（外键子键）字节"),
        step(kit, "INSERT INTO t (b) VALUES (X'42')", {"error_class": "no_referenced_row"}, "write",
             requires=[2], basis=FK_BASIS),
        step(kit, "SELECT HEX(b), HEX(g) FROM t",
             {"rows": [[kit.strcell("41000000"), kit.strcell("4100000000000000")]]}, "read",
             basis="被拒后子表字节不变", independent=True),
    ], expect="reject", reject_step=8,
        notes="fix-03 批次二任务 20 新增：外键子键落在 STORED 生成列上",
        statement=(f"子表把外键定义在 STORED 生成列 g BINARY(8) 上、引用父表 p.b BINARY(8) 主键："
                   f"KEY_COLUMN_USAGE 显示 fk 的列是 t.g、引用 p.b；写入 b = X'41000000' 成功，"
                   f"子行 b 为 41000000、g 为 4100000000000000（8 字节）；写入 b = X'42' 被拒（1452），"
                   f"子表仍只有原来那一行。")))

    # ---- 任务 20-4：STORED 生成列外键上的 ON UPDATE CASCADE（手册禁止）----
    items.append(ctx.case(kit, ctx.extra_seq(), D,
                          "idx-fk-stored-gencol-on-update-cascade-rejected", [
        step(kit, "CREATE TABLE p (b BINARY(8) NOT NULL PRIMARY KEY) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(8) GENERATED ALWAYS AS (b) STORED, "
                  "CONSTRAINT fk FOREIGN KEY (g) REFERENCES p(b) ON UPDATE CASCADE) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             {"errno": 3104}, "define", basis=GENCOL_FK_BASIS + "；" + ERR_3104_BASIS),
        step(kit, "SELECT COUNT(*) FROM information_schema.TABLES "
                  "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't'",
             _count(kit, 0), "observe", basis="被拒绝的建表不产生表", independent=True),
    ], expect="reject", reject_step=2,
        notes="fix-03 批次二任务 20 新增：STORED 生成列外键的禁止 referential action",
        statement=("手册规定 STORED 生成列上的外键不能使用 ON UPDATE 的 CASCADE / SET NULL / "
                   "SET DEFAULT；在 t 上声明 FOREIGN KEY (g) REFERENCES p(b) ON UPDATE CASCADE "
                   "（g 为 STORED 生成列）时建表被拒（3104），库中不产生表 t。")))

    # ---- 任务 20-5：同一外键的 ON DELETE CASCADE（手册未禁止，正对照）----
    items.append(ctx.case(kit, ctx.extra_seq(), D,
                          "idx-fk-stored-gencol-on-delete-cascade", [
        step(kit, "CREATE TABLE p (b BINARY(8) NOT NULL PRIMARY KEY) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, f"CREATE TABLE t (b {T}(4), g BINARY(8) GENERATED ALWAYS AS (b) STORED, "
                  "CONSTRAINT fk FOREIGN KEY (g) REFERENCES p(b) ON DELETE CASCADE) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
             basis=GENCOL_FK_BASIS + "；ON DELETE CASCADE 不在禁止之列"),
        step(kit, "SELECT COUNT(*) FROM information_schema.TABLES "
                  "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't'",
             _count(kit, 1), "observe", basis="建表成功时库中存在表 t", independent=True),
        step(kit, "INSERT INTO p VALUES (X'4100000000000000')", {}, "write"),
        step(kit, "INSERT INTO t (b) VALUES (X'41000000')", {}, "write", basis=FK_BASIS),
        step(kit, "SELECT HEX(b), HEX(g) FROM t",
             {"rows": [[kit.strcell("41000000"), kit.strcell("4100000000000000")]]}, "read",
             basis="写入后子行的来源列与生成列字节"),
        step(kit, "DELETE FROM p WHERE b = X'4100000000000000'", {}, "write",
             basis="手册 FOREIGN KEY Constraints：ON DELETE CASCADE 时删除父行会级联删除子行"),
        step(kit, "SELECT (SELECT COUNT(*) FROM p), (SELECT COUNT(*) FROM t)",
             {"rows": [[kit.intcell(0), kit.intcell(0)]]}, "read"),
    ], notes="fix-03 批次二任务 20 新增：ON UPDATE CASCADE 拒绝用例的正对照",
        statement=("同一张 STORED 生成列外键改用 ON DELETE CASCADE 时建表被接受（手册只禁止 "
                   "ON DELETE 的 SET NULL / SET DEFAULT）；写入父行与子行后删除父行，"
                   "父子表都为空。")))

    # ---- 任务 20-6：外键引用虚拟生成列（手册禁止）----
    items.append(ctx.case(kit, ctx.extra_seq(), D,
                          "idx-fk-referencing-virtual-gencol-rejected", [
        step(kit, f"CREATE TABLE p (b {T}(4) NOT NULL, "
                  "g BINARY(8) GENERATED ALWAYS AS (b) VIRTUAL, UNIQUE KEY uk_g (g)) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, f"CREATE TABLE t (b {T}(4), CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(g)) "
                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
             {"errno": 3733}, "define", basis=GENCOL_FK_BASIS + "；" + ERR_3733_BASIS),
        step(kit, "SELECT COUNT(*) FROM information_schema.TABLES "
                  "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't'",
             _count(kit, 0), "observe", basis="被拒绝的建表不产生表", independent=True),
    ], expect="reject", reject_step=2,
        notes="fix-03 批次二任务 20 新增：外键引用虚拟生成列",
        statement=(f"父表 p 的 g 为 {T}(4) 来源列上的 VIRTUAL 生成列（带唯一索引 uk_g）："
                   "声明 FOREIGN KEY (b) REFERENCES p(g) 时建表被拒（3733），库中不产生表 t。")))

    _apply_meta(ctx, items, _meta_table(ctx))
    return items, seq


# ===========================================================================
# fix-03 批次二 · 任务 10 / 11：原子因子、角色绑定与字节事实
#
# 与 deep-gen 一样用「场景 -> 元数据」的表驱动方式补齐，不改动任何既有用例的
# SQL / expected / expect / reject_step（见 reviews/fix-03/batch2/ 的基线比对）。
# 外键用例的主体绑定在这里被显式改成「子表自己的 DDL」：
#   - 父表 DDL 不再充当 t.b 的声明（审计 P0-3）；
#   - p.b 作为独立绑定出现（object-role=parent-key，带自己的 decl-length）；
#   - 输入字面量按「值 × 目标列」分别绑定，length-relation 相对各自的目标列，
#     避免用另一个列的属性拼出伪组合。
# ===========================================================================


def _pad_hex(hexv, m):
    """BINARY(M) 的存储字节：不足 M 字节时右补 0x00。"""
    n = len(hexv) // 2
    if n > m:
        raise ValueError(f"{hexv} 已超过 {m} 字节")
    return hexv + "00" * (m - n)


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
    for item in items:
        case = item["case"]
        slug = case["case_id"].split(".")[-2]
        spec = table.get(slug)
        if spec is None:
            raise RuntimeError(f"deep-index 场景 {slug} 缺少原子因子/角色绑定元数据")
        case["factors"].update(atom_factors(ctx.package, spec.get("atoms")))
        subject = _primary_subject(case)
        subject["factors"] = atom_factors(ctx.package, spec["subject_atoms"])
        subject["steps"] = (spec.get("subject_steps")
                            or _steps_where(case, spec.get("subject_pattern", r"\bb\b")))
        subject["steps"] = [f"{case['case_id']}.{s}" if re.fullmatch(r"s\d{2}", s) else s
                            for s in subject["steps"]]
        if not subject["steps"]:
            raise RuntimeError(f"{case['case_id']}: 主体绑定没有匹配到任何步骤")
        decl_step = spec.get("subject_decl_step")
        if decl_step is not None:
            subject["decl"] = case["steps"][decl_step - 1]["sql"]
        case["resolved"] = spec["resolved"]
        for extra in spec.get("extra", []):
            case["bindings"].append(_binding(case, ctx, extra))


def _binding(case, ctx, spec):
    from lab.mysql8022 import casekit

    cid = case["case_id"]
    steps = spec.get("steps") or _steps_where(case, spec["pattern"])
    if not steps:
        raise RuntimeError(f"{cid}: 绑定 {spec['alias']} 没有匹配到任何步骤")
    decl = spec.get("decl")
    if decl is None and spec.get("decl_step") is not None:
        decl = case["steps"][spec["decl_step"] - 1]["sql"]
    return casekit.binding(
        cid, spec["alias"], spec.get("entity_kind", "column"), spec["entity_ref"],
        spec.get("role", "subject"), steps, decl=decl, primary=False,
        note=spec.get("note", ""), slug=spec.get("slug", spec["alias"]),
        factors=atom_factors(ctx.package, spec.get("atoms")))


def _slug(text):
    out = "".join(ch if (ch.isalnum() or ch == "-") else "-" for ch in text.lower())
    return out.strip("-") or "value"


def _in(alias, literal, steps, atoms, note):
    """输入字面量绑定（role=input）：一个值 × 一个目标列，length-relation 相对该列。"""
    return {"alias": alias, "entity_kind": "literal", "entity_ref": literal, "role": "input",
            "steps": steps, "atoms": atoms, "note": note}


def _in_pat(alias, literal, pattern, atoms, note):
    return {"alias": alias, "entity_kind": "literal", "entity_ref": literal, "role": "input",
            "pattern": pattern, "atoms": atoms, "note": note}


def _col(alias, ref, pattern, atoms, note, decl=None, decl_step=None, role="subject"):
    return {"alias": alias, "entity_kind": "column", "entity_ref": ref, "role": role,
            "pattern": pattern, "atoms": atoms, "note": note, "decl": decl,
            "decl_step": decl_step}


def _hex_atoms(n, relation, zero="none"):
    return {"input-value-type": "hex-literal", "input-length": f"n{n}",
            "length-relation": relation, "zero-byte-position": zero}


def _null_atoms():
    return {"input-value-type": "sql-null", "length-relation": "not-applicable",
            "zero-byte-position": "not-applicable"}


def _resolved(decl, m, input_sql=None, input_hex=None, input_bytes=None,
              stored_hex=None, stored_length=None, stored_is_null=None, **extra):
    out = {"declared": decl, "declared_length": m,
           "input_sql": input_sql, "input_hex": input_hex, "input_bytes": input_bytes,
           "stored_hex": stored_hex, "stored_length": stored_length,
           "stored_is_null": stored_is_null,
           "stored_read_back": stored_hex is not None or stored_is_null is not None}
    out.update(extra)
    return out


def _meta_table(ctx):
    """每个索引/约束场景的原子因子、角色绑定与字节事实。"""
    T = ctx.name
    pad = ctx.padded
    other = "VARBINARY" if pad else "BINARY"
    dup_literal = "X'41000000'" if pad else "X'41'"
    dup_atoms = _hex_atoms(4, "exact", "trailing") if pad else _hex_atoms(1, "exact")
    a_letters = {"input-value-type": "letters", "input-length": "n1",
                 "length-relation": "shorter", "zero-byte-position": "none"}

    storage_subject = {"object-role": "storage-column", "decl-length": "m4"}
    table = {}

    # ---- 1) 普通索引 ----
    table["idx-plain"] = {
        "atoms": {"operation": "index-ddl", "row-shape": "multi-row",
                  "table-context": "with-other-column", **_hex_atoms(4, "exact", "trailing")},
        "subject_atoms": dict(storage_subject, **{"table-context": "with-other-column"}),
        "resolved": _resolved(f"{T}(4)", 4, "X'41000000'", "41000000", 4,
                              note="本例只回读 id，不回读 b 的字节",
                              written_rows=3, query_result_ids=[1, 3]),
        "extra": [
            _in_pat("in-41000000", "X'41000000'", r"X'41000000'", _hex_atoms(4, "exact", "trailing"),
                    "写入 b 的 4 字节字面量（等于声明长度 4，尾零字节）"),
            _in_pat("in-42000000", "X'42000000'", r"X'42000000'", _hex_atoms(4, "exact", "trailing"),
                    "写入 b 的 4 字节字面量（等于声明长度 4，尾零字节）"),
        ],
    }

    # ---- 2) 唯一索引：重复值 ----
    table["idx-unique-duplicate"] = {
        "atoms": {"operation": "insert", "row-shape": "single-row",
                  "table-context": "single-column-nullable"},
        "subject_atoms": dict(storage_subject, **{"table-context": "single-column-nullable"}),
        "resolved": _resolved(f"{T}(4)", 4, "'A'", "41", 1,
                              note="本例只回查行数，不回读字节",
                              rows_after_reject=1,
                              rejected_input={"input_sql": dup_literal,
                                              "input_hex": dup_literal[2:-1],
                                              "reason": "与已有行的存储值重复（1062）"}),
        "extra": [
            _in_pat("in-a", "'A'", r"'A'", a_letters, "写入 b 的 1 字节字母文本（短于声明长度 4）"),
            _in_pat("in-dup", dup_literal, re.escape(dup_literal), dup_atoms,
                    "第二次写入 b 的值：与已有行的存储值相同"),
        ],
    }

    # ---- 3) 唯一索引：短值是否算重复 ----
    short_slug = "idx-unique-short-is-duplicate" if pad else "idx-unique-short-is-distinct"
    table[short_slug] = {
        "atoms": {"operation": "insert", "row-shape": "single-row",
                  "table-context": "single-column-nullable"},
        "subject_atoms": dict(storage_subject, **{"table-context": "single-column-nullable"}),
        "resolved": _resolved(f"{T}(4)", 4, "'A'", "41", 1,
                              **({"note": "本例只回查行数，不回读字节", "rows_after_reject": 1}
                                 if pad else
                                 {"stored_hex": "41", "stored_length": 1, "stored_is_null": False,
                                  "stored_rows": [{"input_sql": "'A'", "stored_hex": "41",
                                                   "stored_length": 1},
                                                  {"input_sql": "X'4100'", "stored_hex": "4100",
                                                   "stored_length": 2}]})),
        "extra": [
            _in_pat("in-a", "'A'", r"'A'", a_letters, "写入 b 的 1 字节字母文本"),
            _in_pat("in-4100", "X'4100'", r"X'4100'", _hex_atoms(2, "shorter", "trailing"),
                    "写入 b 的 2 字节十六进制字面量（尾零字节，短于声明长度 4）"),
        ],
    }

    # ---- 4) 唯一索引：多个 NULL ----
    table["idx-unique-null"] = {
        "atoms": {"operation": "insert", "row-shape": "multi-row",
                  "table-context": "single-column-nullable"},
        "subject_atoms": dict(storage_subject, **{"table-context": "single-column-nullable"}),
        "resolved": _resolved(f"{T}(4)", 4, "X'41000000'", "41000000", 4,
                              note="本例只回查 COUNT(*)/COUNT(b)，不回读字节",
                              count_star=3, count_b=1),
        "extra": [
            _in_pat("in-41000000", "X'41000000'", r"X'41000000'", _hex_atoms(4, "exact", "trailing"),
                    "写入 b 的 4 字节字面量"),
            _in_pat("in-null", "NULL", r"\(NULL\)", _null_atoms(),
                    "写入 b 的 SQL NULL：没有字节数，不设 input-length"),
        ],
    }

    # ---- 5) 主键：重复与 NULL ----
    table["idx-primary-duplicate"] = {
        "atoms": {"operation": "insert", "row-shape": "single-row",
                  "table-context": "single-column-not-null", **_hex_atoms(4, "exact", "trailing")},
        "subject_atoms": dict(storage_subject, **{"table-context": "single-column-not-null"}),
        "resolved": _resolved(f"{T}(4)", 4, "X'41000000'", "41000000", 4,
                              note="本例只回查行数，不回读字节", rows_after_reject=1),
        "extra": [
            _in_pat("in-41000000", "X'41000000'", r"X'41000000'", _hex_atoms(4, "exact", "trailing"),
                    "两次写入主键列的同一个 4 字节字面量"),
        ],
    }
    table["idx-primary-null"] = {
        "atoms": {"operation": "insert", "row-shape": "single-row",
                  "table-context": "single-column-not-null", **_null_atoms()},
        "subject_atoms": dict(storage_subject, **{"table-context": "single-column-not-null"}),
        "resolved": _resolved(f"{T}(4)", 4, "NULL", None, None,
                              note="写入被拒，表内没有行，没有可回读的列值", rows_after_reject=0),
        "extra": [
            _in_pat("in-null", "NULL", r"VALUES \(NULL\)", _null_atoms(),
                    "向主键列写入 SQL NULL"),
        ],
    }

    # ---- 6) 前缀索引 ----
    table["idx-prefix-subpart"] = {
        "atoms": {"operation": "index-ddl", "row-shape": "multi-row",
                  "table-context": "single-column-nullable", **_hex_atoms(4, "exact")},
        "subject_atoms": dict(storage_subject, **{"table-context": "single-column-nullable"}),
        "resolved": _resolved(f"{T}(4)", 4, "X'41424344'", "41424344", 4,
                              note="本例只回查行数，不回读字节",
                              prefix_length=2, rows_after_write=2),
        "extra": [
            _in_pat("in-41424344", "X'41424344'", r"X'41424344'", _hex_atoms(4, "exact"),
                    "写入 b 的 4 字节字面量（无零字节）"),
            _in_pat("in-4142ffff", "X'4142FFFF'", r"X'4142FFFF'", _hex_atoms(4, "exact"),
                    "写入 b 的 4 字节字面量（前两字节与上一行相同）"),
        ],
    }
    table["idx-prefix-unique-collision"] = {
        "atoms": {"operation": "insert", "row-shape": "single-row",
                  "table-context": "single-column-nullable", **_hex_atoms(4, "exact")},
        "subject_atoms": dict(storage_subject, **{"table-context": "single-column-nullable"}),
        "resolved": _resolved(f"{T}(4)", 4, "X'41424344'", "41424344", 4,
                              stored_hex="41424344", stored_length=4, stored_is_null=False,
                              stored_rows=[{"input_sql": "X'41424344'", "stored_hex": "41424344",
                                            "stored_length": 4},
                                           {"input_sql": "X'4143FFFF'", "stored_hex": "4143FFFF",
                                            "stored_length": 4}],
                              rejected_input={"input_sql": "X'4142FFFF'", "input_hex": "4142FFFF",
                                              "reason": "唯一前缀索引只比较前 2 字节（1062）"}),
        "extra": [
            _in_pat("in-41424344", "X'41424344'", r"X'41424344'", _hex_atoms(4, "exact"),
                    "写入 b 的 4 字节字面量"),
            _in_pat("in-4142ffff", "X'4142FFFF'", r"X'4142FFFF'", _hex_atoms(4, "exact"),
                    "前缀与已有行相同的 4 字节字面量"),
            _in_pat("in-4143ffff", "X'4143FFFF'", r"X'4143FFFF'", _hex_atoms(4, "exact"),
                    "前缀不同的 4 字节字面量"),
        ],
    }

    # ---- 7) 联合索引 ----
    table["idx-composite"] = {
        "atoms": {"operation": "index-ddl", "row-shape": "multi-row",
                  "table-context": "with-other-column", **_hex_atoms(4, "exact", "trailing")},
        "subject_atoms": dict(storage_subject, **{"table-context": "with-other-column"}),
        "resolved": _resolved(f"{T}(4)", 4, "X'41000000'", "41000000", 4,
                              stored_hex="41000000", stored_length=4, stored_is_null=False,
                              stored_rows=[{"input_sql": "X'41000000'", "a": 1,
                                            "stored_hex": "41000000", "stored_length": 4},
                                           {"input_sql": "X'42000000'", "a": 1,
                                            "stored_hex": "42000000", "stored_length": 4}],
                              index_columns=["a", "b"]),
        "extra": [
            _in_pat("in-41000000", "X'41000000'", r"X'41000000'", _hex_atoms(4, "exact", "trailing"),
                    "写入 b 的 4 字节字面量（尾零字节）"),
            _in_pat("in-42000000", "X'42000000'", r"X'42000000'", _hex_atoms(4, "exact", "trailing"),
                    "写入 b 的 4 字节字面量（尾零字节）"),
        ],
    }

    # ---- 8) 外键：同类型 ----
    parent_atoms = {"object-role": "parent-key", "decl-length": "m4",
                    "table-context": "parent-table"}
    child_atoms = {"object-role": "child-key", "decl-length": "m4",
                   "table-context": "child-table"}
    parent_col = _col("pb", "p.b", r"\bp\b", parent_atoms,
                      "父键：独立绑定，声明取父表自己的 DDL", decl_step=1)
    child_in_41000000 = _in("in-t-41000000", "X'41000000'", ["s04"],
                            _hex_atoms(4, "exact", "trailing"),
                            "写入子键 t.b 的 4 字节字面量（等于子列声明长度 4）")
    parent_in = _in("in-p-41000000", "X'41000000'", ["s03"],
                    _hex_atoms(4, "exact", "trailing"),
                    "写入父键 p.b 的 4 字节字面量（等于父列声明长度 4）")

    table["idx-fk-same-type"] = {
        "atoms": {"operation": "insert", "row-shape": "single-row"},
        "subject_atoms": child_atoms, "subject_pattern": r"\bt\b", "subject_decl_step": 2,
        "resolved": _resolved(f"{T}(4)", 4, "X'41000000'", "41000000", 4,
                              note="本例只回查子表行数，不回读字节",
                              parent_declared=f"{T}(4)", parent_declared_length=4,
                              rows_after_reject=1,
                              rejected_input={"input_sql": "X'42000000'", "input_hex": "42000000",
                                              "reason": "父表中不存在该值（1452）"}),
        "extra": [parent_col, parent_in, child_in_41000000,
                  _in("in-t-42000000", "X'42000000'", ["s05"],
                      _hex_atoms(4, "exact", "trailing"),
                      "写入子键 t.b 的 4 字节字面量（父表中不存在）")],
    }

    # ---- 9) 父行删除 / 更新（RESTRICT）----
    table["idx-fk-parent-delete-restrict"] = {
        "atoms": {"operation": "delete", "row-shape": "single-row"},
        "subject_atoms": child_atoms, "subject_pattern": r"\bt\b", "subject_decl_step": 2,
        "resolved": _resolved(f"{T}(4)", 4, "X'41000000'", "41000000", 4,
                              note="本例只回查父子表行数，不回读字节",
                              parent_declared=f"{T}(4)", parent_declared_length=4,
                              rows_after_reject={"p": 1, "t": 1}),
        "extra": [parent_col, parent_in, child_in_41000000],
    }
    table["idx-fk-parent-update-restrict"] = {
        "atoms": {"operation": "update", "row-shape": "single-row"},
        "subject_atoms": child_atoms, "subject_pattern": r"\bt\b", "subject_decl_step": 2,
        "resolved": _resolved(f"{T}(4)", 4, "X'41000000'", "41000000", 4,
                              stored_hex="41000000", stored_length=4, stored_is_null=False,
                              parent_declared=f"{T}(4)", parent_declared_length=4,
                              parent_key={"stored_hex": "41000000", "stored_length": 4},
                              rejected_input={"input_sql": "X'42000000'", "input_hex": "42000000",
                                              "target": "p.b",
                                              "reason": "父行被子行引用时默认 RESTRICT（1451）"}),
        "extra": [parent_col, parent_in, child_in_41000000,
                  _in("in-p-42000000", "X'42000000'", ["s05"],
                      _hex_atoms(4, "exact", "trailing"),
                      "把父键 p.b 更新为 4 字节字面量（被拒）")],
    }

    # ---- 10) 子列更宽（只断言成败与行数，字节因果见 idx-fk-child-wider-bytes）----
    table["idx-fk-child-wider"] = {
        "atoms": {"operation": "insert", "row-shape": "single-row"},
        "subject_atoms": {"object-role": "child-key", "decl-length": "m8",
                          "table-context": "child-table"},
        "subject_pattern": r"\bt\b", "subject_decl_step": 2,
        "resolved": _resolved(f"{T}(8)", 8, "X'41000000'", "41000000", 4,
                              note="本例只回查子表行数，不回读字节",
                              parent_declared=f"{T}(4)", parent_declared_length=4,
                              rows_after_write=0 if pad else 1,
                              causal_scope="仅断言写入成败与子表行数；"
                                           "字节差异的因果由 idx-fk-child-wider-bytes 另行验证"),
        "extra": [parent_col, parent_in,
                  _in("in-t-41000000", "X'41000000'", ["s04"],
                      _hex_atoms(4, "shorter", "trailing"),
                      "写入子键 t.b 的 4 字节字面量（短于子列声明长度 8）")],
    }

    # ---- 11) 父子异类型（只断言成败与行数，字节因果见 idx-fk-cross-type-bytes）----
    table["idx-fk-cross-type"] = {
        "atoms": {"operation": "insert", "row-shape": "single-row"},
        "subject_atoms": child_atoms, "subject_pattern": r"\bt\b", "subject_decl_step": 2,
        "resolved": _resolved(f"{T}(4)", 4, "X'41000000'", "41000000", 4,
                              note="本例只回查子表行数，不回读字节",
                              parent_declared=f"{other}(4)", parent_declared_length=4,
                              rows_after_write=2 if pad else 1,
                              causal_scope="仅断言写入成败与子表行数；"
                                           "字节差异的因果由 idx-fk-cross-type-bytes 另行验证"),
        "extra": [
            _col("pb", "p.b", r"\bp\b", parent_atoms,
                 f"父键：{other}(4)，独立绑定，声明取父表自己的 DDL", decl_step=1),
            parent_in,
            _in("in-t-41000000", "X'41000000'", ["s04"],
                _hex_atoms(4, "exact", "trailing"),
                "写入子键 t.b 的 4 字节字面量（等于子列声明长度 4）"),
            _in("in-t-4100", "X'4100'", ["s05"], _hex_atoms(2, "shorter", "trailing"),
                "写入子键 t.b 的 2 字节字面量（短于子列声明长度 4，尾零字节）"),
        ],
    }

    # ---- 12) ON DELETE CASCADE ----
    table["idx-fk-cascade-delete"] = {
        "atoms": {"operation": "delete", "row-shape": "single-row"},
        "subject_atoms": child_atoms, "subject_pattern": r"\bt\b", "subject_decl_step": 2,
        "resolved": _resolved(f"{T}(4)", 4, "X'41000000'", "41000000", 4,
                              note="本例只回查父子表行数，不回读字节",
                              parent_declared=f"{T}(4)", parent_declared_length=4,
                              rows_after_delete={"p": 0, "t": 0}),
        "extra": [parent_col, parent_in, child_in_41000000],
    }

    # ---- 13) EXPLAIN：观察 ----
    table["idx-explain-observed"] = {
        "atoms": {"operation": "explain", "row-shape": "multi-row",
                  "table-context": "with-other-column", **_hex_atoms(4, "exact", "trailing")},
        "subject_atoms": dict(storage_subject, **{"table-context": "with-other-column"}),
        "resolved": _resolved(f"{T}(4)", 4, "X'41000000'", "41000000", 4,
                              note="本例只记录 EXPLAIN 输出，不回读字节"),
        "extra": [
            _in_pat("in-41000000", "X'41000000'", r"X'41000000'", _hex_atoms(4, "exact", "trailing"),
                    "写入 b 的 4 字节字面量（尾零字节）"),
            _in_pat("in-42000000", "X'42000000'", r"X'42000000'", _hex_atoms(4, "exact", "trailing"),
                    "写入 b 的 4 字节字面量（尾零字节）"),
        ],
    }

    # ======================================================================
    # fix-03 批次二新增用例（任务 19 / 20）
    # ======================================================================
    ctl_wider_atoms = {"object-role": "storage-column", "decl-length": "m8",
                       "table-context": "single-column-nullable"}
    ctl_cross_atoms = {"object-role": "storage-column", "decl-length": "m4",
                       "table-context": "single-column-nullable"}
    ctl_note = ("无外键的同定义对照列：只用于回读被拒候选值本应存储成的字节，"
                "本身不参与外键判定")
    child_wider_hex = _pad_hex("41000000", 8) if pad else "41000000"
    child_short_hex = _pad_hex("4100", 8) if pad else "4100"
    cross_short = _pad_hex("4100", 4) if pad else "4100"
    cross_bad = _pad_hex("42", 4) if pad else "42"

    table["idx-fk-child-wider-bytes"] = {
        "atoms": {"operation": "insert", "row-shape": "single-row"},
        "subject_atoms": {"object-role": "child-key", "decl-length": "m8",
                          "table-context": "child-table"},
        "subject_pattern": r"\bt\b", "subject_decl_step": 2,
        "resolved": _resolved(f"{T}(8)", 8, "X'41000000'", "41000000", 4,
                              stored_hex=None if pad else "41000000",
                              stored_length=None if pad else 4,
                              stored_is_null=None if pad else False,
                              parent_key={"declared": f"{T}(4)", "declared_length": 4,
                                          "input_sql": "X'41000000'",
                                          "stored_hex": "41000000", "stored_length": 4},
                              control_column={"entity_ref": "log.b", "declared": f"{T}(8)",
                                              "declared_length": 8,
                                              "rows": [{"input_sql": "X'41000000'",
                                                        "stored_hex": child_wider_hex,
                                                        "stored_length": 8 if pad else 4},
                                                       {"input_sql": "X'4100'",
                                                        "stored_hex": child_short_hex,
                                                        "stored_length": 8 if pad else 2}]},
                              child_rows_after_candidates=0 if pad else 1,
                              causal_scope="父行、子行与对照列字节均已回读；"
                                           "因果只在本例样本上成立，未做全值域验证"),
        "extra": [
            parent_col,
            _col("lb", "log.b", r"\blog\b", ctl_wider_atoms, ctl_note, decl_step=3,
                 role="observer"),
            _in("in-p-41000000", "X'41000000'", ["s04", "s05"],
                _hex_atoms(4, "exact", "trailing"), "写入父键 p.b 的 4 字节字面量"),
            _in("in-t-41000000", "X'41000000'", ["s06"], _hex_atoms(4, "shorter", "trailing"),
                "写入子键 t.b 的 4 字节字面量（短于子列声明长度 8）"),
            _in("in-t-4100", "X'4100'", ["s08"], _hex_atoms(2, "shorter", "trailing"),
                "写入子键 t.b 的 2 字节字面量（短于子列声明长度 8）"),
            _in("in-log-41000000", "X'41000000'", ["s10"],
                _hex_atoms(4, "shorter", "trailing"),
                "写入对照列 log.b 的 4 字节字面量（短于该列声明长度 8）"),
            _in("in-log-4100", "X'4100'", ["s10"], _hex_atoms(2, "shorter", "trailing"),
                "写入对照列 log.b 的 2 字节字面量（短于该列声明长度 8）"),
        ],
    }

    table["idx-fk-cross-type-bytes"] = {
        "atoms": {"operation": "insert", "row-shape": "single-row"},
        "subject_atoms": child_atoms, "subject_pattern": r"\bt\b", "subject_decl_step": 2,
        "resolved": _resolved(f"{T}(4)", 4, "X'41000000'", "41000000", 4,
                              stored_hex="41000000", stored_length=4, stored_is_null=False,
                              parent_key={"declared": f"{other}(4)", "declared_length": 4,
                                          "input_sql": "X'41000000'",
                                          "stored_hex": "41000000", "stored_length": 4},
                              control_column={"entity_ref": "log.b", "declared": f"{T}(4)",
                                              "declared_length": 4,
                                              "rows": [{"input_sql": "X'4100'",
                                                        "stored_hex": cross_short,
                                                        "stored_length": 4 if pad else 2},
                                                       {"input_sql": "X'42'",
                                                        "stored_hex": cross_bad,
                                                        "stored_length": 4 if pad else 1}]},
                              child_rows_after_candidates=2 if pad else 1,
                              causal_scope="父行、子行与对照列字节均已回读；"
                                           "因果只在本例样本上成立，未做全值域验证"),
        "extra": [
            _col("pb", "p.b", r"\bp\b", parent_atoms,
                 f"父键：{other}(4)，独立绑定，声明取父表自己的 DDL", decl_step=1),
            _col("lb", "log.b", r"\blog\b", ctl_cross_atoms, ctl_note, decl_step=3,
                 role="observer"),
            _in("in-p-41000000", "X'41000000'", ["s04", "s05"],
                _hex_atoms(4, "exact", "trailing"), "写入父键 p.b 的 4 字节字面量"),
            _in("in-t-41000000", "X'41000000'", ["s06"], _hex_atoms(4, "exact", "trailing"),
                "写入子键 t.b 的 4 字节字面量（等于子列声明长度 4）"),
            _in("in-t-4100", "X'4100'", ["s08"], _hex_atoms(2, "shorter", "trailing"),
                "写入子键 t.b 的 2 字节字面量（短于子列声明长度 4）"),
            _in("in-t-42", "X'42'", ["s10"], _hex_atoms(1, "shorter"),
                "写入子键 t.b 的 1 字节字面量（短于子列声明长度 4）"),
            _in("in-log-4100", "X'4100'", ["s12"], _hex_atoms(2, "shorter", "trailing"),
                "写入对照列 log.b 的 2 字节字面量（短于该列声明长度 4）"),
            _in("in-log-42", "X'42'", ["s12"], _hex_atoms(1, "shorter"),
                "写入对照列 log.b 的 1 字节字面量（短于该列声明长度 4）"),
        ],
    }

    # ---- STORED 生成列上的索引 ----
    src_4142 = _pad_hex("4142", 4) if pad else "4142"
    src_43 = _pad_hex("43", 4) if pad else "43"
    src_4143 = _pad_hex("4143", 4) if pad else "4143"
    g_4142 = _pad_hex(src_4142, 8)
    g_43 = _pad_hex(src_43, 8)
    g_4143 = _pad_hex(src_4143, 8)
    gen_src_subject = {"object-role": "generated-source", "decl-length": "m4",
                       "table-context": "with-other-column",
                       "generated-form": "stored-source"}
    gen_result = {"object-role": "generated-result", "generated-form": "stored-result",
                  "decl-length": "m8"}
    g_col = _col("g", "t.g", r"\bg\b", gen_result,
                 "生成结果列 g BINARY(8) GENERATED ALWAYS AS (b) STORED", decl_step=1)
    in_4142 = _in("in-4142", "X'4142'", ["s03"], _hex_atoms(2, "shorter"),
                  "写入来源列 b 的 2 字节字面量（短于声明长度 4）")

    table["idx-gencol-stored-secondary"] = {
        "atoms": {"operation": "index-ddl", "row-shape": "multi-row",
                  "table-context": "with-other-column", **_hex_atoms(2, "shorter")},
        "subject_atoms": gen_src_subject,
        "resolved": _resolved(f"{T}(4)", 4, "X'4142'", "4142", 2,
                              stored_hex=src_4142, stored_length=4 if pad else 2,
                              stored_is_null=False,
                              stored_rows=[{"input_sql": "X'4142'", "stored_hex": src_4142,
                                            "stored_length": 4 if pad else 2},
                                           {"input_sql": "X'43'", "stored_hex": src_43,
                                            "stored_length": 4 if pad else 1}],
                              generated=[{"column": "g", "declared": "BINARY(8)",
                                          "form": "STORED", "stored_hex": g_4142,
                                          "stored_length": 8,
                                          "index": "idx_g（NON_UNIQUE=1）"}],
                              after_update={"input_sql": "X'4143'", "stored_hex": src_4143,
                                            "g_hex": g_4143}),
        "extra": [g_col, in_4142,
                  _in("in-43", "X'43'", ["s03"], _hex_atoms(1, "shorter"),
                      "写入来源列 b 的 1 字节字面量（短于声明长度 4）"),
                  _in("in-4143", "X'4143'", ["s06"], _hex_atoms(2, "shorter"),
                      "UPDATE 把来源列 b 改为 2 字节字面量")],
    }
    table["idx-gencol-stored-unique-duplicate"] = {
        "atoms": {"operation": "index-ddl", "row-shape": "single-row",
                  "table-context": "with-other-column", **_hex_atoms(2, "shorter")},
        "subject_atoms": gen_src_subject,
        "resolved": _resolved(f"{T}(4)", 4, "X'4142'", "4142", 2,
                              stored_hex=src_4142, stored_length=4 if pad else 2,
                              stored_is_null=False,
                              generated=[{"column": "g", "declared": "BINARY(8)",
                                          "form": "STORED", "stored_hex": g_4142,
                                          "stored_length": 8, "index": "uk_g（UNIQUE）"}],
                              rows_after_reject=1,
                              rejected_input={"column": "b", "input_sql": "X'4142'",
                                              "input_hex": "4142",
                                              "reason": "生成值 " + g_4142 + " 与已有行重复（1062）"}),
        "extra": [g_col, _in("in-4142", "X'4142'", ["s02", "s03"], _hex_atoms(2, "shorter"),
                             "两次写入来源列 b 的同一个 2 字节字面量")],
    }

    # ---- 外键与生成列 ----
    fk_gen_subject = {"object-role": "generated-source", "decl-length": "m4",
                      "table-context": "with-other-column",
                      "generated-form": "stored-source"}
    fk_g_child = {"object-role": "child-key", "generated-form": "stored-result",
                  "decl-length": "m8"}
    fk_p_parent = {"object-role": "parent-key", "decl-length": "m8",
                   "table-context": "parent-table"}
    p8_col = _col("pb", "p.b", r"\bp\b", fk_p_parent,
                  "父键 p.b BINARY(8)：独立绑定，声明取父表自己的 DDL", decl_step=1)
    g_fk_col = _col("g", "t.g", r"\bg\b", fk_g_child,
                    "外键子键落在 STORED 生成列 g BINARY(8) 上；"
                    "object-role 取 child-key（被测约束是外键），"
                    "generated-form=stored-result 表示其生成列身份",
                    decl_step=2)
    in_p8 = _in("in-p-4100000000000000", "X'4100000000000000'", ["s04", "s05", "s07"],
                _hex_atoms(8, "exact", "trailing"),
                "写入父键 p.b 的 8 字节字面量（等于父列声明长度 8，尾零字节）")

    table["idx-fk-on-stored-gencol"] = {
        "atoms": {"operation": "insert", "row-shape": "single-row"},
        "subject_atoms": fk_gen_subject, "subject_pattern": r"\bb\b", "subject_decl_step": 2,
        "resolved": _resolved(f"{T}(4)", 4, "X'41000000'", "41000000", 4,
                              stored_hex="41000000", stored_length=4, stored_is_null=False,
                              generated=[{"column": "g", "declared": "BINARY(8)",
                                          "form": "STORED", "stored_hex": "4100000000000000",
                                          "stored_length": 8,
                                          "fk_role": "child-key → p.b"}],
                              parent_key={"declared": "BINARY(8)", "declared_length": 8,
                                          "stored_hex": "4100000000000000",
                                          "stored_length": 8},
                              rows_after_reject=1,
                              rejected_input={"column": "b", "input_sql": "X'42'",
                                              "input_hex": "42",
                                              "reason": "生成值 4200000000000000 在父表中不存在（1452）"}),
        "extra": [p8_col, g_fk_col, in_p8,
                  _in("in-t-41000000", "X'41000000'", ["s06", "s07"],
                      _hex_atoms(4, "exact", "trailing"),
                      "写入来源列 b 的 4 字节字面量（等于声明长度 4）"),
                  _in("in-t-42", "X'42'", ["s08"], _hex_atoms(1, "shorter"),
                      "写入来源列 b 的 1 字节字面量（短于声明长度 4）")],
    }

    table["idx-fk-stored-gencol-on-update-cascade-rejected"] = {
        "atoms": {"operation": "constraint-ddl", "row-shape": "not-applicable"},
        "subject_atoms": fk_gen_subject, "subject_pattern": r"\bb\b", "subject_decl_step": 2,
        "resolved": _resolved(f"{T}(4)", 4, None, None, None, None, None,
                              table_created=False,
                              note="CREATE TABLE 被拒，t.b / t.g / p 之外的对象不存在；"
                                   "不得写可回读的列值",
                              rejected_ddl={"errno": 3104,
                                            "clause": "ON UPDATE CASCADE",
                                            "reason": "手册禁止 STORED 生成列外键使用 "
                                                      "ON UPDATE 的 CASCADE / SET NULL / SET DEFAULT"}),
        "extra": [p8_col, g_fk_col],
    }

    table["idx-fk-stored-gencol-on-delete-cascade"] = {
        "atoms": {"operation": "delete", "row-shape": "single-row"},
        "subject_atoms": fk_gen_subject, "subject_pattern": r"\bb\b", "subject_decl_step": 2,
        "resolved": _resolved(f"{T}(4)", 4, "X'41000000'", "41000000", 4,
                              stored_hex="41000000", stored_length=4, stored_is_null=False,
                              generated=[{"column": "g", "declared": "BINARY(8)",
                                          "form": "STORED", "stored_hex": "4100000000000000",
                                          "stored_length": 8,
                                          "fk_role": "child-key → p.b"}],
                              parent_key={"declared": "BINARY(8)", "declared_length": 8,
                                          "stored_hex": "4100000000000000",
                                          "stored_length": 8},
                              rows_after_delete={"p": 0, "t": 0}),
        "extra": [p8_col, g_fk_col,
                  _in("in-p-4100000000000000", "X'4100000000000000'", ["s04", "s07"],
                      _hex_atoms(8, "exact", "trailing"),
                      "写入父键 p.b 的 8 字节字面量；同一字面量用于按父键删除"),
                  _in("in-t-41000000", "X'41000000'", ["s05", "s06"],
                      _hex_atoms(4, "exact", "trailing"),
                      "写入来源列 b 的 4 字节字面量（等于声明长度 4）")],
    }

    table["idx-fk-referencing-virtual-gencol-rejected"] = {
        "atoms": {"operation": "constraint-ddl", "row-shape": "not-applicable"},
        "subject_atoms": {"object-role": "child-key", "decl-length": "m4",
                          "table-context": "child-table"},
        "subject_pattern": r"\bt\b", "subject_decl_step": 2,
        "resolved": _resolved(f"{T}(4)", 4, None, None, None, None, None,
                              table_created=False,
                              note="CREATE TABLE t 被拒，t.b 不存在；不得写可回读的列值",
                              rejected_ddl={"errno": 3733,
                                            "referenced_column": "p.g",
                                            "reason": "手册：外键约束不能引用虚拟生成列"}),
        "extra": [
            _col("pb", "p.b", r"\bp\b",
                 {"object-role": "generated-source", "generated-form": "virtual-source",
                  "decl-length": "m4", "table-context": "parent-table"},
                 "父表来源列 p.b：VIRTUAL 生成列 g 的来源", decl_step=1),
            _col("pg", "p.g", r"\bg\b",
                 {"object-role": "parent-key", "generated-form": "virtual-result",
                  "decl-length": "m8"},
                 "被引用的目标列 p.g：VIRTUAL 生成列（带唯一索引 uk_g），外键引用它被拒",
                 decl_step=1),
        ],
    }
    return table
