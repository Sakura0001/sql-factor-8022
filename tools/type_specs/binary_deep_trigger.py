"""深度模块 4：触发器（deep-trigger）。

覆盖：BEFORE/AFTER × INSERT/UPDATE/DELETE 六种时机下对 OLD/NEW 的**实际字节**读取（用 HEX 记入
log）、触发次数与触发后的最终表值；对 NEW 的赋值（BEFORE INSERT / BEFORE UPDATE）单独成例；
INSERT 触发器引用 OLD、DELETE 触发器引用 NEW 在创建触发器时被拒（trigger_row_reference）；
多行写入时 FOR EACH ROW 的触发次数；触发器中读取/赋值生成列按「手册限制 vs 实测成功」登记为
conflict，不改成通过。

判据只来自手册或可从手册规则推导的结论：
- Trigger Syntax and Examples：INSERT 触发器只有 NEW 行、DELETE 触发器只有 OLD 行、UPDATE 触发器
  两者都有；BEFORE 触发器可用 SET NEW.col_name = value 修改待写入的值；FOR EACH ROW
  的触发器体对受影响的每一行执行一次；AFTER 触发器只在行操作成功后执行。
- CREATE TRIGGER：Triggers cannot use NEW.col_name or OLD.col_name to refer to generated columns。
- BINARY and VARBINARY Types：BINARY 值存储时右补 0x00 到声明长度、取回不裁剪；VARBINARY 插入不补齐。

手册没有覆盖的行为一律 expected=None + expect="either" + no_criterion_reason，不从实测反填：
- BEFORE 触发器激活时 NEW.b 是否已完成定长补齐（手册只说「存储/插入时」右补）；
- 触发器体内 SET NEW.b 赋超长值时语句、最终表与日志的具体表现。
"""
from __future__ import annotations

from tools.type_specs.binary_deep_base import step

D = "deep-trigger"

NEW_OLD_BASIS = ("手册 Trigger Syntax and Examples：INSERT 触发器只能用 NEW.col_name（没有旧行），"
                 "DELETE 触发器只能用 OLD.col_name（没有新行），UPDATE 触发器可用 OLD.col_name"
                 "（更新前）与 NEW.col_name（更新后）")
ROW_BASIS = ("手册 Trigger Syntax and Examples：FOR EACH ROW 定义的触发器体在触发事件影响每一行时"
             "执行一次")
BEFORE_BASIS = ("手册 Trigger Syntax and Examples：BEFORE 触发器在行操作之前激活，NEW.col_name 是"
                "待插入新行或待更新行的列值")
AFTER_BASIS = ("手册 Trigger Syntax and Examples：AFTER 触发器只在 BEFORE 触发器与行操作都成功之后"
               "执行，此时行已写入/已更新，NEW.col_name 与 OLD.col_name 指向该行已存储的列值")
ASSIGN_BASIS = ("手册 Trigger Syntax and Examples：BEFORE 触发器中可用 SET NEW.col_name = value 修改"
                "待插入或待更新的值（AFTER 触发器中的该 SET 无效，因为行变更已发生）")
GENCOL_TRIGGER_BASIS = ("手册 CREATE TRIGGER：Triggers cannot use NEW.col_name or OLD.col_name to "
                        "refer to generated columns")
PAD_BASIS = ("手册 BINARY and VARBINARY Types：BINARY 值存储时右补 0x00 到声明长度、取回时不裁掉尾部"
             "字节；VARBINARY 插入时不补齐、取回时不裁剪")
STORED_ROW_BASIS = PAD_BASIS + "；行已存在或已写入时 OLD/NEW 指向的就是该行的存储值"
BEFORE_PAD_UNKNOWN = ("手册只说明 BINARY 值在存储（插入）时右补 0x00、VARBINARY 插入时不补齐，"
                      "没有说明 BEFORE 触发器激活时 NEW.b 是否已经完成补齐；本步骤按观察记录")
TRIGGER_COUNT_SQL = ("SELECT COUNT(*) FROM information_schema.TRIGGERS "
                     "WHERE TRIGGER_SCHEMA = DATABASE() AND TRIGGER_NAME = 'tr'")


def _stored(ctx, hexstr):
    """M=4 列中写入 hexstr 字节后的存储值 HEX（BINARY 右补 0x00，VARBINARY 原样）。"""
    h = hexstr.upper()
    return h.ljust(8, "0") if ctx.padded else h


def _log1(ctx):
    return (f"CREATE TABLE log (id INT AUTO_INCREMENT PRIMARY KEY, tag VARCHAR(32), "
            f"raw {ctx.decl(4)}, h VARCHAR(32)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC")


def _log2(ctx):
    return (f"CREATE TABLE log (id INT AUTO_INCREMENT PRIMARY KEY, tag VARCHAR(32), "
            f"o_raw {ctx.decl(4)}, o_h VARCHAR(32), n_raw {ctx.decl(4)}, n_h VARCHAR(32)) "
            "ENGINE=InnoDB ROW_FORMAT=DYNAMIC")


def _count(kit, n):
    return {"rows": [[kit.intcell(n)]]}


# --------------------------------------------------------------------------- 批次二新增辅助
# 本模块新增用例的编号区段（fix-03 批次二 · 任务 20 触发器部分）。
# **不消费 ctx.extra_seq() 的共享计数器**：批次一已登记的 1901–1907 与索引模块的 1908–1915 必须不变。
NEW_SEQ_BASE = 1990

_N_LEVELS = ("n0", "n1", "n2", "n3", "n4", "n5", "n8", "n255", "n65535")

PRE_STATE_BASIS = "写前状态：表内已存在的行"


def _n_level(n):
    return f"n{n}" if f"n{n}" in _N_LEVELS else "other"


def _facts(input_sql, input_hex, n, stored_hex, stored_len, stored_is_null):
    return {"input_sql": input_sql, "input_hex": input_hex, "input_bytes": n,
            "stored_hex": stored_hex, "stored_length": stored_len,
            "stored_is_null": stored_is_null}


def _resolved(declared, declared_length, primary, additional=None, note=None):
    out = {"declared": declared, "declared_length": declared_length}
    out.update(primary)
    if additional:
        out["additional_inputs"] = list(additional)
    if note:
        out["note"] = note
    return out


def _case_atoms(decl, operation, table_context, row_shape=None, **extra):
    """用例级原子因子：只填能单值化的维度，extra 用来补触发器时机/读写方向/生成列形态。"""
    atoms = {"decl-length": decl, "operation": operation, "table-context": table_context}
    if row_shape is not None:
        atoms["row-shape"] = row_shape
    atoms.update(extra)
    return atoms


def _subject(role="storage-column", decl="m4", table_context="single-column-nullable", **extra):
    out = {"object-role": role, "decl-length": decl, "table-context": table_context}
    out.update(extra)
    return out


def _input_binding(slug, sql_literal, value_type, n, relation, zero_pos, steps, note=""):
    atoms = {"object-role": "input-literal", "input-value-type": value_type,
             "length-relation": relation, "zero-byte-position": zero_pos}
    if n is not None:
        atoms["input-length"] = _n_level(n)
    return {"alias": None, "entity_kind": "literal", "entity_ref": sql_literal, "role": "input",
            "slug": slug, "steps": list(steps), "decl": sql_literal, "note": note, "atoms": atoms}


def _entity_binding(slug, kind, ref, role, steps, decl, atoms, note=""):
    return {"alias": None, "entity_kind": kind, "entity_ref": ref, "role": role,
            "slug": slug, "steps": list(steps), "decl": decl, "note": note, "atoms": atoms}


# --------------------------------------------------------------------------- fix-03 任务 20：触发器原子因子
# 本模块的全部用例（含既有用例、批次一 1901–1907、批次二 1991–1996）都按同一套约定补原子因子：
# - 用例级只填**能单值化**的维度：trigger-timing（整例只有一个时机）与 trigger-io（整例只有一种
#   读写方向）无法单值化时不填，理由逐例写进 reviews/fix-03/batch2/t20-mapping.tsv，不编造；
# - 一个用例若同时读 OLD 与 NEW（或既赋值又读回），读写方向一律落在**绑定级**：
#   触发器读/写的每个对象各有一条绑定，object-role（trigger-new / trigger-old）+ decl-length +
#   trigger-timing + trigger-io 必须落在同一实体上；
# - 触发器内值、写后最终值、触发次数是观察/结果，写进 resolved，不写成因子；
#   没有独立判据的步骤只写 None + 理由，不把实测值反填进 resolved。
_TRIGGER_OLD_IO = ("read-old", "assign-old", "read-generated-old")


def _trigger_atoms(timing=None, io=None, operation="trigger-ddl"):
    """触发器实体（CREATE TRIGGER 语句）自身的原子因子。"""
    atoms = {"operation": operation}
    if timing is not None:
        atoms["trigger-timing"] = timing
    if io is not None:
        atoms["trigger-io"] = io
    return atoms


def _trigger_object(slug, entity_ref, steps, decl, timing, io, note="", decl_length="m4"):
    """触发器读/写的对象绑定：角色、声明长度、时机与读写方向必须落在同一实体上。"""
    role = "trigger-old" if io in _TRIGGER_OLD_IO else "trigger-new"
    atoms = {"object-role": role, "decl-length": decl_length,
             "trigger-timing": timing, "trigger-io": io}
    return _entity_binding(slug, "column", entity_ref, "subject", steps, decl, atoms, note=note)


def _log_column(slug, entity_ref, steps, decl, note="", decl_length="m4"):
    """触发器日志列：只记录触发器内读到的值，不是最终列值。"""
    return _entity_binding(slug, "column", entity_ref, "context", steps, decl,
                           {"object-role": "log-column", "decl-length": decl_length}, note=note)


def _generated_column(slug, steps, decl, form, note="", decl_length="m4"):
    """生成列实体：角色与生成形态必须配套。"""
    return _entity_binding(slug, "column", "t.g", "subject", steps, decl,
                           {"object-role": "generated-result", "decl-length": decl_length,
                            "generated-form": form}, note=note)


def _trigger_observed(trigger, timing, reference, hex_value=None, length=None, count=None,
                      note="", **extra):
    """触发器内值 / 触发次数等观察结果（写进 resolved，不写成因子）。"""
    out = {"trigger": trigger, "timing": timing, "reference": reference,
           "hex": hex_value, "octet_length": length, "count": count, "note": note}
    out.update(extra)
    return out


def _with_trigger_observations(resolved, observations):
    """在既有 resolved 上补触发器观察结果，不改动原有键。"""
    out = dict(resolved)
    out["trigger_observations"] = list(observations)
    return out


def _log1_len(ctx):
    """带 OCTET_LENGTH 列的单值日志表。"""
    return (f"CREATE TABLE log (id INT AUTO_INCREMENT PRIMARY KEY, tag VARCHAR(32), "
            f"raw {ctx.decl(4)}, h VARCHAR(32), n INT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC")


def _log2_len(ctx):
    """带 OCTET_LENGTH 列的 OLD/NEW 日志表。"""
    return (f"CREATE TABLE log (id INT AUTO_INCREMENT PRIMARY KEY, tag VARCHAR(32), "
            f"o_raw {ctx.decl(4)}, o_h VARCHAR(32), o_n INT, "
            f"n_raw {ctx.decl(4)}, n_h VARCHAR(32), n_n INT) "
            "ENGINE=InnoDB ROW_FORMAT=DYNAMIC")


def build(ctx, kit, start):
    items = []
    seq = start
    T = ctx.name
    pad = ctx.padded
    decl = ctx.decl(4)
    table_sql = f"CREATE TABLE t (b {decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC"
    gen_table_sql = (f"CREATE TABLE t (b {decl}, g {decl} GENERATED ALWAYS AS (b) VIRTUAL) "
                     "ENGINE=InnoDB ROW_FORMAT=DYNAMIC")
    pad_note = "右补 0x00 到 4 字节" if pad else "按字节保存不补齐"
    len2 = 4 if pad else 2

    s4142 = _stored(ctx, "4142")
    s4344 = _stored(ctx, "4344")
    s41 = _stored(ctx, "41")
    sempty = _stored(ctx, "")
    s4546 = _stored(ctx, "4546")

    # 1) BEFORE INSERT：读取 NEW.b 的实际字节
    items.append(ctx.case(kit, seq, D, "trg-before-insert-read-new", [
        step(kit, table_sql, {}, "define"),
        step(kit, _log1(ctx), {}, "define"),
        step(kit, "CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h) VALUES ('before-insert', NEW.b, HEX(NEW.b))",
             {}, "define", basis=BEFORE_BASIS + "；" + NEW_OLD_BASIS),
        step(kit, "INSERT INTO t(b) VALUES (X'41424344')", {}, "write"),
        step(kit, "SELECT tag, h FROM log ORDER BY id",
             {"rows": [[kit.strcell("before-insert"), kit.strcell("41424344")]]}, "read",
             basis="写入值本身即 4 字节，触发器读到的 NEW.b 与写入字节一致"),
        step(kit, "SELECT COUNT(*) FROM log", _count(kit, 1), "read", basis=ROW_BASIS),
        step(kit, "SELECT HEX(b) FROM t", {"rows": [[kit.strcell("41424344")]]}, "read",
             basis="触发后最终表值"),
    ], statement=f"BEFORE INSERT 触发器可读取 NEW.b 的实际字节：向 {T}(4) 写入 4 字节 X'41424344' 时，"
                 "触发器记下的 HEX(NEW.b) 为 41424344，触发 1 次，触发后表内 HEX 仍为 41424344。",
        atoms=_case_atoms("m4", "insert", "single-column-nullable", row_shape="single-row",
                          **{"trigger-timing": "before-insert", "trigger-io": "read-new"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s03"],
                            "CREATE TRIGGER tr BEFORE INSERT ON t",
                            _trigger_atoms("before-insert", "read-new"),
                            note="被测触发器：读取 NEW.b 并写入日志"),
            _trigger_object("tr-new-b", "tr.NEW.b", ["s03", "s05"], f"NEW.b {decl}",
                            "before-insert", "read-new",
                            note="触发器内读取的 NEW.b：待插入行的列值"),
            _log_column("log-raw", "log.raw", ["s02", "s05"], f"raw {decl}",
                        note="日志列：只记录触发器内读到的值，不是最终列值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'41424344'", "41424344", 4, "41424344", 4, False),
                      note="stored_* 为写后最终行值（取自表内列 s07）"),
            [_trigger_observed("tr", "before-insert", "NEW.b", hex_value="41424344", count=1,
                               note="s05 断言触发器内 HEX(NEW.b)；s06 断言触发 1 次")])))
    seq += 1

    # 2) AFTER INSERT：读取已存储行的 NEW.b（短值，看补齐）
    items.append(ctx.case(kit, seq, D, "trg-after-insert-read-new", [
        step(kit, table_sql, {}, "define"),
        step(kit, _log1(ctx), {}, "define"),
        step(kit, "CREATE TRIGGER tr AFTER INSERT ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h) VALUES ('after-insert', NEW.b, HEX(NEW.b))",
             {}, "define", basis=AFTER_BASIS + "；" + NEW_OLD_BASIS),
        step(kit, "INSERT INTO t(b) VALUES (X'4142')", {}, "write"),
        step(kit, "SELECT tag, h FROM log ORDER BY id",
             {"rows": [[kit.strcell("after-insert"), kit.strcell(s4142)]]}, "read",
             basis=STORED_ROW_BASIS + "；AFTER 触发器执行时行已写入"),
        step(kit, "SELECT COUNT(*) FROM log", _count(kit, 1), "read", basis=ROW_BASIS),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM t",
             {"rows": [[kit.strcell(s4142), kit.intcell(len2)]]}, "read",
             basis=STORED_ROW_BASIS),
    ], statement=f"AFTER INSERT 触发器可读取 NEW.b 的实际字节：向 {T}(4) 写入 2 字节 X'4142' 后行已存储，"
                 f"触发器记下的 HEX(NEW.b) 为 {s4142}（{pad_note}），触发 1 次，"
                 f"触发后表内 HEX {s4142}、OCTET_LENGTH {len2}。",
        atoms=_case_atoms("m4", "insert", "single-column-nullable", row_shape="single-row",
                          **{"trigger-timing": "after-insert", "trigger-io": "read-new"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s03"],
                            "CREATE TRIGGER tr AFTER INSERT ON t",
                            _trigger_atoms("after-insert", "read-new"),
                            note="被测触发器：行写入后读取 NEW.b 并写入日志"),
            _trigger_object("tr-new-b", "tr.NEW.b", ["s03", "s05"], f"NEW.b {decl}",
                            "after-insert", "read-new",
                            note="触发器内读取的 NEW.b：已存储行的列值"),
            _log_column("log-raw", "log.raw", ["s02", "s05"], f"raw {decl}",
                        note="日志列：只记录触发器内读到的值，不是最终列值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'4142'", "4142", 2, s4142, len2, False),
                      note="stored_* 为写后最终行值（取自表内列 s07）"),
            [_trigger_observed("tr", "after-insert", "NEW.b", hex_value=s4142, length=len2,
                               count=1,
                               note="s05 断言触发器内 HEX(NEW.b)；s06 断言触发 1 次")])))
    seq += 1

    # 3) BEFORE UPDATE：同时读取 OLD.b 与 NEW.b
    items.append(ctx.case(kit, seq, D, "trg-before-update-read-old-new", [
        step(kit, table_sql, {}, "define"),
        step(kit, _log2(ctx), {}, "define"),
        step(kit, "INSERT INTO t(b) VALUES (X'4142')", {}, "write", basis=STORED_ROW_BASIS),
        step(kit, "CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW "
                  "INSERT INTO log(tag, o_raw, o_h, n_raw, n_h) "
                  "VALUES ('before-update', OLD.b, HEX(OLD.b), NEW.b, HEX(NEW.b))",
             {}, "define", basis=BEFORE_BASIS + "；" + NEW_OLD_BASIS),
        step(kit, "UPDATE t SET b = X'41424344'", {}, "write"),
        step(kit, "SELECT tag, o_h, n_h FROM log ORDER BY id",
             {"rows": [[kit.strcell("before-update"), kit.strcell(s4142), kit.strcell("41424344")]]},
             "read",
             basis="OLD.b 是已存在行的存储值（" + pad_note + "）；更新值本身为 4 字节，NEW.b 与之一致"),
        step(kit, "SELECT COUNT(*) FROM log", _count(kit, 1), "read", basis=ROW_BASIS),
        step(kit, "SELECT HEX(b) FROM t", {"rows": [[kit.strcell("41424344")]]}, "read",
             basis="触发后最终表值"),
    ], statement=f"BEFORE UPDATE 触发器可同时读取 OLD.b 与 NEW.b 的实际字节：存储值 HEX {s4142} 的行被更新为 "
                 f"X'41424344'，触发器记下 HEX(OLD.b)={s4142}、HEX(NEW.b)=41424344，触发 1 次，"
                 "更新后表内 HEX 为 41424344。",
        atoms=_case_atoms("m4", "update", "single-column-nullable", row_shape="single-row",
                          **{"trigger-timing": "before-update"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s04"],
                            "CREATE TRIGGER tr BEFORE UPDATE ON t",
                            _trigger_atoms("before-update"),
                            note="被测触发器：同一触发器内同时读 OLD.b 与 NEW.b，"
                                 "用例级 trigger-io 无法单值化，故不填"),
            _trigger_object("tr-old-b", "tr.OLD.b", ["s04", "s06"], f"OLD.b {decl}",
                            "before-update", "read-old",
                            note="触发器内读取的 OLD.b：更新前的存储值"),
            _trigger_object("tr-new-b", "tr.NEW.b", ["s04", "s06"], f"NEW.b {decl}",
                            "before-update", "read-new",
                            note="触发器内读取的 NEW.b：待更新的列值"),
            _log_column("log-o-raw", "log.o_raw", ["s02", "s06"], f"o_raw {decl}",
                        note="日志列：只记录触发器内读到的 OLD 值"),
            _log_column("log-n-raw", "log.n_raw", ["s02", "s06"], f"n_raw {decl}",
                        note="日志列：只记录触发器内读到的 NEW 值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'4142'", "4142", 2, s4142, len2, False),
                      additional=[_facts("X'41424344'", "41424344", 4, "41424344", 4, False)],
                      note="主输入为写前种子行；additional_inputs 为 UPDATE 目标值，"
                           "两者的 stored_* 都取自表内列"),
            [_trigger_observed("tr", "before-update", "OLD.b", hex_value=s4142, count=1,
                               note="s06 断言 HEX(OLD.b)；s07 断言触发 1 次"),
             _trigger_observed("tr", "before-update", "NEW.b", hex_value="41424344",
                               note="s06 断言 HEX(NEW.b)")])))
    seq += 1

    # 4) AFTER UPDATE：OLD/NEW 都是已存储值
    items.append(ctx.case(kit, seq, D, "trg-after-update-read-old-new", [
        step(kit, table_sql, {}, "define"),
        step(kit, _log2(ctx), {}, "define"),
        step(kit, "INSERT INTO t(b) VALUES (X'4142')", {}, "write", basis=STORED_ROW_BASIS),
        step(kit, "CREATE TRIGGER tr AFTER UPDATE ON t FOR EACH ROW "
                  "INSERT INTO log(tag, o_raw, o_h, n_raw, n_h) "
                  "VALUES ('after-update', OLD.b, HEX(OLD.b), NEW.b, HEX(NEW.b))",
             {}, "define", basis=AFTER_BASIS + "；" + NEW_OLD_BASIS),
        step(kit, "UPDATE t SET b = X'4344'", {}, "write"),
        step(kit, "SELECT tag, o_h, n_h FROM log ORDER BY id",
             {"rows": [[kit.strcell("after-update"), kit.strcell(s4142), kit.strcell(s4344)]]},
             "read", basis=STORED_ROW_BASIS + "；更新前后的两行都已存储"),
        step(kit, "SELECT COUNT(*) FROM log", _count(kit, 1), "read", basis=ROW_BASIS),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM t",
             {"rows": [[kit.strcell(s4344), kit.intcell(len2)]]}, "read", basis=STORED_ROW_BASIS),
    ], statement=f"AFTER UPDATE 触发器可同时读取 OLD.b 与 NEW.b 的实际字节：存储值 HEX {s4142} 的行被更新为 "
                 f"2 字节 X'4344'，触发器记下 HEX(OLD.b)={s4142}、HEX(NEW.b)={s4344}（{pad_note}），"
                 f"触发 1 次，更新后表内 HEX {s4344}、OCTET_LENGTH {len2}。",
        atoms=_case_atoms("m4", "update", "single-column-nullable", row_shape="single-row",
                          **{"trigger-timing": "after-update"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s04"],
                            "CREATE TRIGGER tr AFTER UPDATE ON t",
                            _trigger_atoms("after-update"),
                            note="被测触发器：同一触发器内同时读 OLD.b 与 NEW.b，"
                                 "用例级 trigger-io 无法单值化，故不填"),
            _trigger_object("tr-old-b", "tr.OLD.b", ["s04", "s06"], f"OLD.b {decl}",
                            "after-update", "read-old",
                            note="触发器内读取的 OLD.b：更新前的存储值"),
            _trigger_object("tr-new-b", "tr.NEW.b", ["s04", "s06"], f"NEW.b {decl}",
                            "after-update", "read-new",
                            note="触发器内读取的 NEW.b：更新后的存储值"),
            _log_column("log-o-raw", "log.o_raw", ["s02", "s06"], f"o_raw {decl}",
                        note="日志列：只记录触发器内读到的 OLD 值"),
            _log_column("log-n-raw", "log.n_raw", ["s02", "s06"], f"n_raw {decl}",
                        note="日志列：只记录触发器内读到的 NEW 值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'4142'", "4142", 2, s4142, len2, False),
                      additional=[_facts("X'4344'", "4344", 2, s4344, len2, False)],
                      note="主输入为写前种子行；additional_inputs 为 UPDATE 目标值，"
                           "两者的 stored_* 都取自表内列"),
            [_trigger_observed("tr", "after-update", "OLD.b", hex_value=s4142, count=1,
                               note="s06 断言 HEX(OLD.b)；s07 断言触发 1 次"),
             _trigger_observed("tr", "after-update", "NEW.b", hex_value=s4344,
                               note="s06 断言 HEX(NEW.b)")])))
    seq += 1

    # 5) BEFORE DELETE + AFTER DELETE：读取 OLD.b
    items.append(ctx.case(kit, seq, D, "trg-delete-read-old", [
        step(kit, table_sql, {}, "define"),
        step(kit, _log1(ctx), {}, "define"),
        step(kit, "INSERT INTO t(b) VALUES (X'4142')", {}, "write", basis=STORED_ROW_BASIS),
        step(kit, "CREATE TRIGGER trb BEFORE DELETE ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h) VALUES ('before-delete', OLD.b, HEX(OLD.b))",
             {}, "define", basis=BEFORE_BASIS + "；" + NEW_OLD_BASIS),
        step(kit, "CREATE TRIGGER tra AFTER DELETE ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h) VALUES ('after-delete', OLD.b, HEX(OLD.b))",
             {}, "define", basis=AFTER_BASIS + "；" + NEW_OLD_BASIS),
        step(kit, "DELETE FROM t", {}, "write"),
        step(kit, "SELECT tag, h FROM log ORDER BY id",
             {"rows": [[kit.strcell("before-delete"), kit.strcell(s4142)],
                       [kit.strcell("after-delete"), kit.strcell(s4142)]]}, "read",
             basis=STORED_ROW_BASIS + "；OLD.b 是被删除行的存储值"),
        step(kit, "SELECT tag, COUNT(*) FROM log GROUP BY tag ORDER BY tag",
             {"rows": [[kit.strcell("after-delete"), kit.intcell(1)],
                       [kit.strcell("before-delete"), kit.intcell(1)]]}, "read",
             basis=ROW_BASIS + "；BEFORE DELETE 与 AFTER DELETE 各触发一次"),
        step(kit, "SELECT COUNT(*) FROM t", _count(kit, 0), "read", basis="触发后最终表状态：行已删除"),
    ], statement=f"BEFORE DELETE 与 AFTER DELETE 触发器均可读取 OLD.b 的实际字节：删除存储值 HEX {s4142} 的行时，"
                 f"两个触发器各触发 1 次并各记下 HEX(OLD.b)={s4142}，删除后表为空。",
        atoms=_case_atoms("m4", "delete", "single-column-nullable", row_shape="single-row",
                          **{"trigger-io": "read-old"}),
        extra_bindings=[
            _entity_binding("trb", "trigger", "t.trb", "context", ["s04"],
                            "CREATE TRIGGER trb BEFORE DELETE ON t",
                            _trigger_atoms("before-delete", "read-old"),
                            note="BEFORE DELETE 触发器：读 OLD.b"),
            _entity_binding("tra", "trigger", "t.tra", "context", ["s05"],
                            "CREATE TRIGGER tra AFTER DELETE ON t",
                            _trigger_atoms("after-delete", "read-old"),
                            note="AFTER DELETE 触发器：读 OLD.b"),
            _trigger_object("trb-old-b", "trb.OLD.b", ["s04", "s07"], f"OLD.b {decl}",
                            "before-delete", "read-old",
                            note="BEFORE DELETE 触发器内读取的 OLD.b：被删除行的存储值"),
            _trigger_object("tra-old-b", "tra.OLD.b", ["s05", "s07"], f"OLD.b {decl}",
                            "after-delete", "read-old",
                            note="AFTER DELETE 触发器内读取的 OLD.b：被删除行的存储值"),
            _log_column("log-raw", "log.raw", ["s02", "s07"], f"raw {decl}",
                        note="日志列：只记录触发器内读到的值，不是最终列值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'4142'", "4142", 2, None, None, None),
                      note="主输入为被删除的种子行；DELETE 之后表内 0 行（s09 断言），"
                           "该行不再有可回读的存储值，故 stored_* 为 None"),
            [_trigger_observed("trb", "before-delete", "OLD.b", hex_value=s4142, count=1,
                               note="s07 断言 HEX(OLD.b)；s08 断言触发 1 次"),
             _trigger_observed("tra", "after-delete", "OLD.b", hex_value=s4142, count=1,
                               note="s07 断言 HEX(OLD.b)；s08 断言触发 1 次")])))
    seq += 1

    # 6) BEFORE INSERT：对 NEW.b 赋值（与读取分开）
    items.append(ctx.case(kit, seq, D, "trg-before-insert-assign-new", [
        step(kit, table_sql, {}, "define"),
        step(kit, _log1(ctx), {}, "define"),
        step(kit, "CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW BEGIN "
                  "SET NEW.b = X'51525354'; "
                  "INSERT INTO log(tag, raw, h) VALUES ('before-insert-assign', NEW.b, HEX(NEW.b)); END",
             {}, "define", basis=ASSIGN_BASIS),
        step(kit, "INSERT INTO t(b) VALUES (X'41424344')", {}, "write"),
        step(kit, "SELECT tag, h FROM log ORDER BY id",
             {"rows": [[kit.strcell("before-insert-assign"), kit.strcell("51525354")]]}, "read",
             basis="赋值后触发器内读到的 NEW.b 即赋入的 4 字节值"),
        step(kit, "SELECT COUNT(*) FROM log", _count(kit, 1), "read", basis=ROW_BASIS),
        step(kit, "SELECT HEX(b) FROM t", {"rows": [[kit.strcell("51525354")]]}, "read",
             basis="被修改的 NEW.b 就是最终写入行的值"),
    ], statement="BEFORE INSERT 触发器中对 NEW.b 的赋值生效：写入 X'41424344' 时 NEW.b 被改为 X'51525354'，"
                 "触发器内记下的 HEX(NEW.b) 为 51525354，触发 1 次，最终表内 HEX 为 51525354。",
        atoms=_case_atoms("m4", "insert", "single-column-nullable", row_shape="single-row",
                          **{"trigger-timing": "before-insert"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s03"],
                            "CREATE TRIGGER tr BEFORE INSERT ON t",
                            _trigger_atoms("before-insert"),
                            note="被测触发器：先对 NEW.b 赋值再读回写日志，"
                                 "用例级 trigger-io 无法单值化，故不填"),
            _trigger_object("tr-new-b-assign", "tr.NEW.b", ["s03", "s07"], f"NEW.b {decl}",
                            "before-insert", "assign-new",
                            note="触发器内对 NEW.b 的赋值：决定最终写入行的值"),
            _trigger_object("tr-new-b-read", "tr.NEW.b", ["s03", "s05"], f"NEW.b {decl}",
                            "before-insert", "read-new",
                            note="赋值后触发器内读到的 NEW.b（写入日志）"),
            _log_column("log-raw", "log.raw", ["s02", "s05"], f"raw {decl}",
                        note="日志列：只记录触发器内读到的值，不是最终列值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'41424344'", "41424344", 4, "51525354", 4, False),
                      note="stored_* 为写后最终行值（取自表内列 s07）：触发器把 NEW.b 改成了 X'51525354'"),
            [_trigger_observed("tr", "before-insert", "NEW.b", hex_value="51525354", count=1,
                               note="s05 断言赋值后触发器内 HEX(NEW.b)；s06 断言触发 1 次",
                               assigned_sql="X'51525354'")])))
    seq += 1

    # 7) BEFORE UPDATE：对 NEW.b 赋值（与读取分开）
    items.append(ctx.case(kit, seq, D, "trg-before-update-assign-new", [
        step(kit, table_sql, {}, "define"),
        step(kit, _log2(ctx), {}, "define"),
        step(kit, "INSERT INTO t(b) VALUES (X'4142')", {}, "write", basis=STORED_ROW_BASIS),
        step(kit, "CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW BEGIN "
                  "SET NEW.b = X'51525354'; "
                  "INSERT INTO log(tag, o_raw, o_h, n_raw, n_h) "
                  "VALUES ('before-update-assign', OLD.b, HEX(OLD.b), NEW.b, HEX(NEW.b)); END",
             {}, "define", basis=ASSIGN_BASIS),
        step(kit, "UPDATE t SET b = X'41424344'", {}, "write"),
        step(kit, "SELECT tag, o_h, n_h FROM log ORDER BY id",
             {"rows": [[kit.strcell("before-update-assign"), kit.strcell(s4142),
                        kit.strcell("51525354")]]}, "read",
             basis="OLD.b 为更新前的存储值；赋值后触发器内读到的 NEW.b 即赋入的 4 字节值"),
        step(kit, "SELECT COUNT(*) FROM log", _count(kit, 1), "read", basis=ROW_BASIS),
        step(kit, "SELECT HEX(b) FROM t", {"rows": [[kit.strcell("51525354")]]}, "read",
             basis="被修改的 NEW.b 就是最终写入行的值"),
    ], statement=f"BEFORE UPDATE 触发器中对 NEW.b 的赋值生效：存储值 HEX {s4142} 的行被更新为 X'41424344'，"
                 f"NEW.b 被改为 X'51525354'，触发器记下 HEX(OLD.b)={s4142}、HEX(NEW.b)=51525354，"
                 "触发 1 次，更新后表内 HEX 为 51525354。",
        atoms=_case_atoms("m4", "update", "single-column-nullable", row_shape="single-row",
                          **{"trigger-timing": "before-update"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s04"],
                            "CREATE TRIGGER tr BEFORE UPDATE ON t",
                            _trigger_atoms("before-update"),
                            note="被测触发器：读 OLD.b、对 NEW.b 赋值并读回，"
                                 "用例级 trigger-io 无法单值化，故不填"),
            _trigger_object("tr-old-b", "tr.OLD.b", ["s04", "s06"], f"OLD.b {decl}",
                            "before-update", "read-old",
                            note="触发器内读取的 OLD.b：更新前的存储值"),
            _trigger_object("tr-new-b-assign", "tr.NEW.b", ["s04", "s08"], f"NEW.b {decl}",
                            "before-update", "assign-new",
                            note="触发器内对 NEW.b 的赋值：决定最终写入行的值"),
            _trigger_object("tr-new-b-read", "tr.NEW.b", ["s04", "s06"], f"NEW.b {decl}",
                            "before-update", "read-new",
                            note="赋值后触发器内读到的 NEW.b（写入日志）"),
            _log_column("log-o-raw", "log.o_raw", ["s02", "s06"], f"o_raw {decl}",
                        note="日志列：只记录触发器内读到的 OLD 值"),
            _log_column("log-n-raw", "log.n_raw", ["s02", "s06"], f"n_raw {decl}",
                        note="日志列：只记录触发器内读到的 NEW 值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'41424344'", "41424344", 4, "51525354", 4, False),
                      additional=[_facts("X'4142'", "4142", 2, s4142, len2, False)],
                      note="主输入为 UPDATE 目标值；触发器把 NEW.b 改成 X'51525354'，"
                           "stored_* 取自表内列 s08；additional_inputs 为写前种子行"),
            [_trigger_observed("tr", "before-update", "OLD.b", hex_value=s4142, count=1,
                               note="s06 断言 HEX(OLD.b)；s07 断言触发 1 次"),
             _trigger_observed("tr", "before-update", "NEW.b", hex_value="51525354",
                               note="s06 断言赋值后触发器内 HEX(NEW.b)",
                               assigned_sql="X'51525354'")])))
    seq += 1

    # 8) 多行写入：FOR EACH ROW 的触发次数
    items.append(ctx.case(kit, seq, D, "trg-multi-row-counts", [
        step(kit, table_sql, {}, "define"),
        step(kit, _log1(ctx), {}, "define"),
        step(kit, "CREATE TRIGGER trb BEFORE INSERT ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h) VALUES ('before-insert', NEW.b, HEX(NEW.b))",
             {}, "define", basis=BEFORE_BASIS),
        step(kit, "CREATE TRIGGER tra AFTER INSERT ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h) VALUES ('after-insert', NEW.b, HEX(NEW.b))",
             {}, "define", basis=AFTER_BASIS),
        step(kit, "CREATE TRIGGER trbu BEFORE UPDATE ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h) VALUES ('before-update', OLD.b, HEX(NEW.b))",
             {}, "define", basis=BEFORE_BASIS),
        step(kit, "CREATE TRIGGER trad AFTER DELETE ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h) VALUES ('after-delete', OLD.b, HEX(OLD.b))",
             {}, "define", basis=AFTER_BASIS),
        step(kit, "INSERT INTO t(b) VALUES (X'41424344'), (X'41'), (X'')", {}, "write",
             basis="多行写入：一次语句影响 3 行"),
        step(kit, "UPDATE t SET b = X'4546' WHERE b <> X'41424344'", {}, "write",
             basis="多行更新：一次语句影响 2 行"),
        step(kit, "DELETE FROM t WHERE b = X'41424344'", {}, "write",
             basis="删除 1 行"),
        step(kit, "SELECT tag, COUNT(*) FROM log GROUP BY tag ORDER BY tag",
             {"rows": [[kit.strcell("after-delete"), kit.intcell(1)],
                       [kit.strcell("after-insert"), kit.intcell(3)],
                       [kit.strcell("before-insert"), kit.intcell(3)],
                       [kit.strcell("before-update"), kit.intcell(2)]]}, "read",
             basis=ROW_BASIS + "；触发次数等于该事件影响的行数"),
        step(kit, "SELECT h FROM log WHERE tag = 'after-insert' ORDER BY id",
             {"rows": [[kit.strcell("41424344")], [kit.strcell(s41)], [kit.strcell(sempty)]]},
             "read", basis=STORED_ROW_BASIS + "；AFTER INSERT 时三行都已存储"),
        step(kit, "SELECT tag, h FROM log WHERE tag IN ('before-insert', 'before-update') ORDER BY id",
             None, "read", basis=BEFORE_PAD_UNKNOWN),
        step(kit, "SELECT COUNT(*) FROM t", _count(kit, 2), "read",
             basis="触发后最终表状态：删除 1 行后剩 2 行"),
        step(kit, "SELECT HEX(b) FROM t ORDER BY HEX(b)",
             {"rows": [[kit.strcell(s4546)], [kit.strcell(s4546)]]}, "read",
             basis=STORED_ROW_BASIS),
    ], statement=f"多行写入时 FOR EACH ROW 触发器按行触发：INSERT 3 行触发 BEFORE INSERT 3 次、"
                 f"AFTER INSERT 3 次，UPDATE 2 行触发 BEFORE UPDATE 2 次，DELETE 1 行触发 AFTER DELETE 1 次；"
                 f"AFTER INSERT 记下的 HEX(NEW.b) 依次为 41424344、{s41}、{sempty}，"
                 f"最终表内剩 2 行、HEX 均为 {s4546}。",
        atoms={"decl-length": "m4", "table-context": "single-column-nullable"},
        extra_bindings=[
            _entity_binding("trb", "trigger", "t.trb", "context", ["s03"],
                            "CREATE TRIGGER trb BEFORE INSERT ON t",
                            _trigger_atoms("before-insert", "read-new"),
                            note="BEFORE INSERT 触发器：读 NEW.b"),
            _entity_binding("tra", "trigger", "t.tra", "context", ["s04"],
                            "CREATE TRIGGER tra AFTER INSERT ON t",
                            _trigger_atoms("after-insert", "read-new"),
                            note="AFTER INSERT 触发器：读 NEW.b"),
            _entity_binding("trbu", "trigger", "t.trbu", "context", ["s05"],
                            "CREATE TRIGGER trbu BEFORE UPDATE ON t",
                            _trigger_atoms("before-update"),
                            note="BEFORE UPDATE 触发器：同一触发器内读 OLD.b 与 NEW.b"),
            _entity_binding("trad", "trigger", "t.trad", "context", ["s06"],
                            "CREATE TRIGGER trad AFTER DELETE ON t",
                            _trigger_atoms("after-delete", "read-old"),
                            note="AFTER DELETE 触发器：读 OLD.b"),
            _trigger_object("trb-new-b", "trb.NEW.b", ["s03", "s12"], f"NEW.b {decl}",
                            "before-insert", "read-new",
                            note="BEFORE INSERT 触发器内读取的 NEW.b（s12 只作观察）"),
            _trigger_object("tra-new-b", "tra.NEW.b", ["s04", "s11"], f"NEW.b {decl}",
                            "after-insert", "read-new",
                            note="AFTER INSERT 触发器内读取的 NEW.b（s11 断言）"),
            _trigger_object("trbu-old-b", "trbu.OLD.b", ["s05", "s12"], f"OLD.b {decl}",
                            "before-update", "read-old",
                            note="BEFORE UPDATE 触发器内读取的 OLD.b（s12 只作观察）"),
            _trigger_object("trbu-new-b", "trbu.NEW.b", ["s05", "s12"], f"NEW.b {decl}",
                            "before-update", "read-new",
                            note="BEFORE UPDATE 触发器内读取的 NEW.b（s12 只作观察）"),
            _trigger_object("trad-old-b", "trad.OLD.b", ["s06", "s10"], f"OLD.b {decl}",
                            "after-delete", "read-old",
                            note="AFTER DELETE 触发器内读取的 OLD.b"),
            _log_column("log-raw", "log.raw", ["s02", "s10"], f"raw {decl}",
                        note="日志列：只记录触发器内读到的值，不是最终列值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'4546'", "4546", 2, s4546, len2, False),
                      additional=[_facts("X'41424344'", "41424344", 4, None, None, None),
                                  _facts("X'41'", "41", 1, None, None, None),
                                  _facts("X''", "", 0, None, None, None)],
                      note="主输入为 UPDATE 目标值 X'4546'：写后表内剩 2 行、HEX 均为该值（s14 断言）；"
                           "additional_inputs 为三行 INSERT 的输入值，这些行随后被 UPDATE 或 DELETE，"
                           "最终表内已无对应存储值，故 stored_* 为 None"),
            [_trigger_observed("trb", "before-insert", "NEW.b", count=3,
                               note="s10 断言触发 3 次；触发器内读到的值只作观察（s12）"),
             _trigger_observed("tra", "after-insert", "NEW.b",
                               hex_value=["41424344", s41, sempty], count=3,
                               note="s11 断言三行 HEX(NEW.b)；s10 断言触发 3 次"),
             _trigger_observed("trbu", "before-update", "OLD.b", count=2,
                               note="s10 断言触发 2 次；触发器内读到的值只作观察（s12）"),
             _trigger_observed("trbu", "before-update", "NEW.b", count=2,
                               note="s10 断言触发 2 次；触发器内读到的值只作观察（s12）"),
             _trigger_observed("trad", "after-delete", "OLD.b", count=1,
                               note="s10 断言触发 1 次")])))
    seq += 1

    # 9) BEFORE 触发器中 NEW.b 是否已补齐：手册未覆盖，仅观察
    items.append(ctx.case(kit, seq, D, "trg-before-new-padding-observed", [
        step(kit, table_sql, {}, "define"),
        step(kit, _log1(ctx), {}, "define"),
        step(kit, "CREATE TRIGGER trb BEFORE INSERT ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h) VALUES ('before-insert', NEW.b, HEX(NEW.b))",
             {}, "define", basis=BEFORE_BASIS),
        step(kit, "CREATE TRIGGER trbu BEFORE UPDATE ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h) VALUES ('before-update', OLD.b, HEX(NEW.b))",
             {}, "define", basis=BEFORE_BASIS),
        step(kit, "INSERT INTO t(b) VALUES (X'4142')", {}, "write"),
        step(kit, "UPDATE t SET b = X'4344'", {}, "write"),
        step(kit, "SELECT tag, h FROM log ORDER BY id", None, "read", basis=BEFORE_PAD_UNKNOWN),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM t",
             {"rows": [[kit.strcell(s4344), kit.intcell(len2)]]}, "read", basis=STORED_ROW_BASIS),
    ], expect="either",
        no_criterion_reason="手册只说明 BINARY 值在存储（插入）时右补 0x00、VARBINARY 插入时不补齐，"
                            "没有说明 BEFORE 触发器激活时 NEW.b 是否已经完成补齐；"
                            "触发器内读到的 HEX(NEW.b) 只作观察，不设判据",
        statement=f"向 {T}(4) 写入/更新 2 字节值时，BEFORE INSERT 与 BEFORE UPDATE 触发器内读到的 "
                  f"HEX(NEW.b) 是否已按列类型补齐，手册未说明，本例只记录实际值；"
                  f"最终表内 HEX 为 {s4344}、OCTET_LENGTH {len2}。",
        atoms={"decl-length": "m4", "table-context": "single-column-nullable",
               "row-shape": "single-row"},
        extra_bindings=[
            _entity_binding("trb", "trigger", "t.trb", "context", ["s03"],
                            "CREATE TRIGGER trb BEFORE INSERT ON t",
                            _trigger_atoms("before-insert", "read-new"),
                            note="BEFORE INSERT 触发器：读 NEW.b"),
            _entity_binding("trbu", "trigger", "t.trbu", "context", ["s04"],
                            "CREATE TRIGGER trbu BEFORE UPDATE ON t",
                            _trigger_atoms("before-update"),
                            note="BEFORE UPDATE 触发器：同一触发器内读 OLD.b 与 NEW.b"),
            _trigger_object("trb-new-b", "trb.NEW.b", ["s03", "s07"], f"NEW.b {decl}",
                            "before-insert", "read-new",
                            note="BEFORE INSERT 触发器内读取的 NEW.b（是否已补齐手册未覆盖）"),
            _trigger_object("trbu-old-b", "trbu.OLD.b", ["s04", "s07"], f"OLD.b {decl}",
                            "before-update", "read-old",
                            note="BEFORE UPDATE 触发器内读取的 OLD.b"),
            _trigger_object("trbu-new-b", "trbu.NEW.b", ["s04", "s07"], f"NEW.b {decl}",
                            "before-update", "read-new",
                            note="BEFORE UPDATE 触发器内读取的 NEW.b（是否已补齐手册未覆盖）"),
            _log_column("log-raw", "log.raw", ["s02", "s07"], f"raw {decl}",
                        note="日志列：只记录触发器内读到的值，不是最终列值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'4344'", "4344", 2, s4344, len2, False),
                      additional=[_facts("X'4142'", "4142", 2, None, None, None)],
                      note="主输入为 UPDATE 目标值（写后最终值取自表内列 s08）；"
                           "additional_inputs 为 INSERT 的 2 字节值，该行随后被 UPDATE，"
                           "最终表内已无对应存储值，故 stored_* 为 None"),
            [_trigger_observed("trb", "before-insert", "NEW.b",
                               note="s07 按观察记录：BEFORE 触发器激活时 NEW.b 是否已补齐手册未覆盖"),
             _trigger_observed("trbu", "before-update", "OLD.b", note="s07 按观察记录"),
             _trigger_observed("trbu", "before-update", "NEW.b", note="s07 按观察记录")])))
    seq += 1

    # 10) 触发器体内对 NEW.b 赋超长值：手册未覆盖，仅观察
    items.append(ctx.case(kit, seq, D, "trg-assign-overlong-observed", [
        step(kit, table_sql, {}, "define"),
        step(kit, _log1(ctx), {}, "define"),
        step(kit, "CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW BEGIN "
                  "SET NEW.b = X'4142434445'; "
                  "INSERT INTO log(tag, raw, h) VALUES ('assign-overlong', NEW.b, HEX(NEW.b)); END",
             None, "define", basis=ASSIGN_BASIS + "；触发器按创建时的 sql_mode 执行"),
        step(kit, "INSERT INTO t(b) VALUES (X'41')", None, "write",
             basis="触发器体内对 NEW.b 赋 5 字节值，列长为 4"),
        step(kit, "SELECT COUNT(*) FROM t", None, "read",
             basis="插入语句之后的表状态按观察记录", independent=True),
        step(kit, "SELECT tag, h FROM log ORDER BY id", None, "read",
             basis="触发器内日志是否落盘按观察记录", independent=True),
    ], expect="either", mode="strict",
        no_criterion_reason="手册说明严格模式下向 BINARY/VARBINARY 列赋超长值会报错、非严格模式截断并告警，"
                            "也说明 BEFORE 触发器不能把不适合列类型的值转换成合法值；但没有说明触发器体内 "
                            "SET NEW.b 的超长赋值在语句、最终表与日志上的具体表现，本例只记录实际结果",
        statement=f"严格模式下在 BEFORE INSERT 触发器体内对 NEW.b 赋 5 字节值 X'4142434445'（{T}(4) 列长 4）时，"
                  "触发器创建、INSERT 语句、最终表与日志的实际表现手册未覆盖，仅作观察。",
        atoms=_case_atoms("m4", "insert", "single-column-nullable", row_shape="single-row",
                          **{"trigger-timing": "before-insert"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s03"],
                            "CREATE TRIGGER tr BEFORE INSERT ON t",
                            _trigger_atoms("before-insert"),
                            note="被测触发器：对 NEW.b 赋超长值后读回写日志，"
                                 "用例级 trigger-io 无法单值化，故不填"),
            _trigger_object("tr-new-b-assign", "tr.NEW.b", ["s03", "s04"], f"NEW.b {decl}",
                            "before-insert", "assign-new",
                            note="触发器内对 NEW.b 赋 5 字节值 X'4142434445'（列长 4）"),
            _trigger_object("tr-new-b-read", "tr.NEW.b", ["s03", "s06"], f"NEW.b {decl}",
                            "before-insert", "read-new",
                            note="赋值后触发器内读到的 NEW.b（写入日志）"),
            _log_column("log-raw", "log.raw", ["s02", "s06"], f"raw {decl}",
                        note="日志列：只记录触发器内读到的值，不是最终列值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'41'", "41", 1, None, None, None),
                      note="本例无独立判据：INSERT 语句、最终表状态与日志均按观察记录，stored_* 不填"),
            [_trigger_observed("tr", "before-insert", "NEW.b",
                               note="赋超长值后的语句、最终表与日志表现按观察记录",
                               assigned_sql="X'4142434445'")])))
    seq += 1

    # 11) INSERT 触发器引用 OLD：创建时被拒
    items.append(ctx.case(kit, seq, D, "trg-insert-old-reference-rejected", [
        step(kit, table_sql, {}, "define"),
        step(kit, "CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @x = OLD.b",
             {"error_class": "trigger_row_reference"}, "define",
             basis=NEW_OLD_BASIS + "；INSERT 触发器没有 OLD 行，引用 OLD 的触发器在创建时被拒"),
        step(kit, TRIGGER_COUNT_SQL, _count(kit, 0), "observe",
             basis="被拒绝的 CREATE TRIGGER 不产生触发器", independent=True),
    ], expect="reject", reject_step=2,
        statement=f"INSERT 触发器中没有 OLD 行：在 {T}(4) 表的 BEFORE INSERT 触发器体中引用 OLD.b 时，"
                  "CREATE TRIGGER 被拒绝（错误类别 trigger_row_reference），库中不产生该触发器。",
        atoms=_case_atoms("m4", "trigger-ddl", "single-column-nullable",
                          **{"trigger-timing": "before-insert", "trigger-io": "read-old"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s02"],
                            "CREATE TRIGGER tr BEFORE INSERT ON t",
                            _trigger_atoms("before-insert", "read-old"),
                            note="被拒绝的 CREATE TRIGGER：不产生触发器对象（s03 断言计数 0）"),
            _trigger_object("tr-old-b", "tr.OLD.b", ["s02"], f"OLD.b {decl}",
                            "before-insert", "read-old",
                            note="触发器体引用的 OLD.b：INSERT 事件没有 OLD 行，引用即被拒；"
                                 "这是负例，不能当作 E6 的覆盖"),
        ],
        resolved=_with_trigger_observations(
            {"declared": decl, "declared_length": 4,
             "note": "本例没有写入语句：无输入值、无写后行值，只有「声明是否被接受」这一层"},
            [_trigger_observed("tr", "before-insert", "OLD.b",
                               note="CREATE TRIGGER 被拒（error_class=trigger_row_reference）",
                               triggers_in_schema_after=0)])))
    seq += 1

    # 12) DELETE 触发器引用 NEW：创建时被拒
    items.append(ctx.case(kit, seq, D, "trg-delete-new-reference-rejected", [
        step(kit, table_sql, {}, "define"),
        step(kit, "CREATE TRIGGER tr AFTER DELETE ON t FOR EACH ROW SET @x = NEW.b",
             {"error_class": "trigger_row_reference"}, "define",
             basis=NEW_OLD_BASIS + "；DELETE 触发器没有 NEW 行，引用 NEW 的触发器在创建时被拒"),
        step(kit, TRIGGER_COUNT_SQL, _count(kit, 0), "observe",
             basis="被拒绝的 CREATE TRIGGER 不产生触发器", independent=True),
    ], expect="reject", reject_step=2,
        statement=f"DELETE 触发器中没有 NEW 行：在 {T}(4) 表的 AFTER DELETE 触发器体中引用 NEW.b 时，"
                  "CREATE TRIGGER 被拒绝（错误类别 trigger_row_reference），库中不产生该触发器。",
        atoms=_case_atoms("m4", "trigger-ddl", "single-column-nullable",
                          **{"trigger-timing": "after-delete", "trigger-io": "read-new"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s02"],
                            "CREATE TRIGGER tr AFTER DELETE ON t",
                            _trigger_atoms("after-delete", "read-new"),
                            note="被拒绝的 CREATE TRIGGER：不产生触发器对象（s03 断言计数 0）"),
            _trigger_object("tr-new-b", "tr.NEW.b", ["s02"], f"NEW.b {decl}",
                            "after-delete", "read-new",
                            note="触发器体引用的 NEW.b：DELETE 事件没有 NEW 行，引用即被拒；"
                                 "这是负例，不能当作 E6 的覆盖"),
        ],
        resolved=_with_trigger_observations(
            {"declared": decl, "declared_length": 4,
             "note": "本例没有写入语句：无输入值、无写后行值，只有「声明是否被接受」这一层"},
            [_trigger_observed("tr", "after-delete", "NEW.b",
                               note="CREATE TRIGGER 被拒（error_class=trigger_row_reference）",
                               triggers_in_schema_after=0)])))
    seq += 1

    # 13) 生成列：触发器中读取 NEW.g（手册限制 vs 实测，分歧登记）
    items.append(ctx.case(kit, seq, D, "trg-generated-column-read-conflict", [
        step(kit, gen_table_sql, {}, "define",
             basis="手册 CREATE TABLE and Generated Columns：g 为以 b 为表达式的 VIRTUAL 生成列"),
        step(kit, _log1(ctx), {}, "define"),
        step(kit, "CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h) VALUES ('gen-read', NEW.g, HEX(NEW.g))",
             None, "define", basis=GENCOL_TRIGGER_BASIS),
        step(kit, "INSERT INTO t(b) VALUES (X'4142')", None, "write"),
        step(kit, "SELECT tag, h FROM log ORDER BY id", None, "read",
             basis="触发器内读到的 NEW.g 实际字节按观察记录"),
        step(kit, "SELECT HEX(b), HEX(g) FROM t", None, "read",
             basis="触发后表内 b 与 g 的实际字节按观察记录"),
    ], expect="conflict", conflict_expect={"outcome": "rejected"},
        conflict_basis=GENCOL_TRIGGER_BASIS + "；8.0.22 上触发器创建与插入均成功，与手册限制冲突，"
                                              "按分歧登记，不改成通过",
        no_criterion_reason="分歧项：触发器内读取 NEW.g 的实际字节没有可采信的独立判据"
                            "（手册只给出限制，未给出被允许时的取值）",
        statement=f"手册禁止触发器通过 NEW/OLD 引用生成列；在 {T}(4) 的 VIRTUAL 生成列 g 上，"
                  "8.0.22 的 BEFORE INSERT 触发器读取 NEW.g 时创建与插入均成功，与手册限制冲突，"
                  "实际读到的字节只作观察。",
        atoms=_case_atoms("m4", "insert", "with-other-column", row_shape="single-row",
                          **{"trigger-timing": "before-insert",
                             "trigger-io": "read-generated-new",
                             "generated-form": "virtual-result"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s03"],
                            "CREATE TRIGGER tr BEFORE INSERT ON t",
                            _trigger_atoms("before-insert", "read-generated-new"),
                            note="分歧用例：触发器引用生成列 NEW.g，创建与插入均成功"),
            _trigger_object("tr-new-g", "tr.NEW.g", ["s03", "s05"], f"NEW.g {decl}",
                            "before-insert", "read-generated-new",
                            note="触发器内读取的生成列 NEW.g（手册禁止，实测成功）"),
            _generated_column("g", ["s01", "s06"],
                              f"g {decl} GENERATED ALWAYS AS (b) VIRTUAL", "virtual-result",
                              note="被测的生成列：写后最终值以表内列为准"),
            _log_column("log-raw", "log.raw", ["s02", "s05"], f"raw {decl}",
                        note="日志列：只记录触发器内读到的值，不是最终列值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'4142'", "4142", 2, None, None, None),
                      note="分歧用例：写后 b 与 g 的实际字节按观察记录（s06 无判据），stored_* 不填"),
            [_trigger_observed("tr", "before-insert", "NEW.g",
                               note="触发器内读到的 NEW.g 按观察记录；手册只给限制，未给被允许时的取值")])))
    seq += 1

    # 14) 生成列：触发器中对 NEW.g 赋值（手册限制 vs 实测，分歧登记）
    items.append(ctx.case(kit, seq, D, "trg-generated-column-assign-conflict", [
        step(kit, gen_table_sql, {}, "define",
             basis="手册 CREATE TABLE and Generated Columns：g 为以 b 为表达式的 VIRTUAL 生成列"),
        step(kit, _log1(ctx), {}, "define"),
        step(kit, "CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW BEGIN "
                  "SET NEW.g = X'51525354'; "
                  "INSERT INTO log(tag, raw, h) VALUES ('gen-assign', NEW.g, HEX(NEW.g)); END",
             None, "define", basis=GENCOL_TRIGGER_BASIS),
        step(kit, "INSERT INTO t(b) VALUES (X'4142')", None, "write"),
        step(kit, "SELECT tag, h FROM log ORDER BY id", None, "read",
             basis="触发器内赋值后读到的 NEW.g 实际字节按观察记录"),
        step(kit, "SELECT HEX(b), HEX(g) FROM t", None, "read",
             basis="触发后表内 b 与 g 的实际字节按观察记录"),
    ], expect="conflict", conflict_expect={"outcome": "rejected"},
        conflict_basis=GENCOL_TRIGGER_BASIS + "；8.0.22 上触发器创建与插入均成功，与手册限制冲突，"
                                              "按分歧登记，不改成通过",
        no_criterion_reason="分歧项：触发器内对 NEW.g 赋值后的日志值与存储值没有可采信的独立判据",
        statement=f"手册禁止触发器通过 NEW/OLD 引用生成列；在 {T}(4) 的 VIRTUAL 生成列 g 上，"
                  "8.0.22 的 BEFORE INSERT 触发器对 NEW.g 赋值时创建与插入均成功，与手册限制冲突，"
                  "赋值后的日志值与表内值只作观察。",
        atoms=_case_atoms("m4", "insert", "with-other-column", row_shape="single-row",
                          **{"trigger-timing": "before-insert",
                             "generated-form": "virtual-result"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s03"],
                            "CREATE TRIGGER tr BEFORE INSERT ON t",
                            _trigger_atoms("before-insert"),
                            note="分歧用例：触发器对 NEW.g 赋值后读回，"
                                 "用例级 trigger-io 无法单值化，故不填"),
            _trigger_object("tr-new-g-assign", "tr.NEW.g", ["s03", "s06"], f"NEW.g {decl}",
                            "before-insert", "assign-generated-new",
                            note="触发器内对生成列 NEW.g 的赋值（手册禁止，实测成功）"),
            _trigger_object("tr-new-g-read", "tr.NEW.g", ["s03", "s05"], f"NEW.g {decl}",
                            "before-insert", "read-generated-new",
                            note="赋值后触发器内读到的 NEW.g（写入日志）"),
            _generated_column("g", ["s01", "s06"],
                              f"g {decl} GENERATED ALWAYS AS (b) VIRTUAL", "virtual-result",
                              note="被测的生成列：写后最终值以表内列为准"),
            _log_column("log-raw", "log.raw", ["s02", "s05"], f"raw {decl}",
                        note="日志列：只记录触发器内读到的值，不是最终列值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'4142'", "4142", 2, None, None, None),
                      note="分歧用例：赋值后的日志值与表内值按观察记录，stored_* 不填"),
            [_trigger_observed("tr", "before-insert", "NEW.g",
                               note="赋值后触发器内读到的 NEW.g 按观察记录",
                               assigned_sql="X'51525354'")])))
    seq += 1


    # 15) 对 OLD 赋值（手册：OLD 只读）
    items.append(ctx.case(kit, seq, D, "trg-assign-old-rejected", [
        step(kit, f"CREATE TABLE t (b {T}(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW SET OLD.b = X'41424344'",
             {"error_class": "trigger_row_assignment"}, "define",
             basis="手册 Trigger Syntax：OLD.col_name 是只读的，不能在触发器中赋值"),
        step(kit, TRIGGER_COUNT_SQL, {"rows": [[kit.intcell(0)]]}, "observe",
             basis="被拒绝的触发器不会创建", independent=True),
    ], expect="reject", reject_step=2,
        statement=f"在 {T}(4) 表上创建对 OLD.b 赋值的 BEFORE UPDATE 触发器被拒，库中没有该触发器。",
        atoms=_case_atoms("m4", "trigger-ddl", "single-column-nullable",
                          **{"trigger-timing": "before-update", "trigger-io": "assign-old"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s02"],
                            "CREATE TRIGGER tr BEFORE UPDATE ON t",
                            _trigger_atoms("before-update", "assign-old"),
                            note="被拒绝的 CREATE TRIGGER：对 OLD.b 赋值（s03 断言计数 0）"),
            _trigger_object("tr-old-b", "tr.OLD.b", ["s02"], f"OLD.b {decl}",
                            "before-update", "assign-old",
                            note="触发器体对 OLD.b 的赋值：OLD 只读，创建即被拒"),
        ],
        resolved=_with_trigger_observations(
            {"declared": decl, "declared_length": 4,
             "note": "本例没有写入语句：无输入值、无写后行值，只有「声明是否被接受」这一层"},
            [_trigger_observed("tr", "before-update", "OLD.b",
                               note="CREATE TRIGGER 被拒（error_class=trigger_row_assignment）",
                               assigned_sql="X'41424344'", triggers_in_schema_after=0)])))
    seq += 1

    # 16) AFTER 触发器中对 NEW 赋值（手册称无效，实测拒绝创建 → 分歧登记）
    items.append(ctx.case(kit, seq, D, "trg-after-assign-new-conflict", [
        step(kit, f"CREATE TABLE t (b {T}(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        step(kit, "CREATE TRIGGER tr AFTER INSERT ON t FOR EACH ROW SET NEW.b = X'41424344'",
             None, "define",
             basis="手册 Trigger Syntax 称 AFTER 触发器中的 SET NEW.col_name 无效（行变更已发生），"
                   "未说明创建时是否被拒；8.0.22 实测创建被拒，与手册措辞方向相反"),
        step(kit, TRIGGER_COUNT_SQL, None, "observe",
             basis="触发器是否被创建按观察记录"),
        step(kit, "INSERT INTO t(b) VALUES (X'4142')", None, "write",
             basis="若触发器未被创建，插入按普通写入处理"),
        step(kit, "SELECT HEX(b) FROM t", None, "read",
             basis="插入后的实际字节按观察记录"),
    ], expect="conflict", conflict_expect={"outcome": "success"},
        conflict_basis="手册称 AFTER 触发器中的 SET NEW.col_name 无效（暗示触发器可以创建）；"
                       "8.0.22 实测 CREATE TRIGGER 被拒（Updating of NEW row is not allowed in after trigger），"
                       "两者方向相反，按分歧登记，不改成通过",
        no_criterion_reason="分歧项：手册与实测对「AFTER 触发器中对 NEW 赋值」的结论相反，"
                            "本例只记录触发器是否被创建与插入后的实际字节",
        statement=f"手册称 AFTER 触发器中的 SET NEW.b 无效；8.0.22 上在 {T}(4) 表创建该触发器被拒，"
                  "两者方向相反，按分歧登记。",
        atoms=_case_atoms("m4", "insert", "single-column-nullable", row_shape="single-row",
                          **{"trigger-timing": "after-insert", "trigger-io": "assign-new"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s02"],
                            "CREATE TRIGGER tr AFTER INSERT ON t",
                            _trigger_atoms("after-insert", "assign-new"),
                            note="分歧用例：手册称 AFTER 中 SET NEW 无效，8.0.22 实测创建被拒"),
            _trigger_object("tr-new-b", "tr.NEW.b", ["s02", "s05"], f"NEW.b {decl}",
                            "after-insert", "assign-new",
                            note="触发器体对 NEW.b 的赋值：触发器是否被创建按观察记录"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'4142'", "4142", 2, None, None, None),
                      note="分歧用例：触发器是否被创建、插入后的实际字节均按观察记录，stored_* 不填"),
            [_trigger_observed("tr", "after-insert", "NEW.b",
                               note="CREATE TRIGGER 是否被拒、触发器计数与插入后的字节按观察记录",
                               assigned_sql="X'41424344'")])))
    seq += 1

    # ======================================================================
    # fix-03 批次一 · 任务 03 / 04 新增用例（只追加，不改动既有用例）
    # - 编号一律用 ctx.extra_seq()（1900 起），既有 case_id 与顺序保持不变；
    # - build() 仍返回原来的 seq，下游模块（deep-index）的编号不漂移；
    # - 判据只来自 8.0.22 源码、手册或可复算推导，不从实测反填。
    # ======================================================================
    stored_table_sql = (f"CREATE TABLE t (b {decl}, g {decl} GENERATED ALWAYS AS (b) STORED) "
                        "ENGINE=InnoDB ROW_FORMAT=DYNAMIC")

    # ---- 任务 03：AFTER 对 NEW 赋值重新裁决（同表结构、同赋值表达式的正/负对照）----
    AFTER_ASSIGN_SRC = (
        "MySQL 8.0.22 源码 sql/parse_tree_nodes.cc：PT_internal_variable_name_2d::contextualize"
        "（函数自第 326 行起）在触发器内解析 SET 目标 NEW.col 时，"
        "只要 sp->m_trg_chistics.action_time == TRG_ACTION_AFTER 就"
        " my_error(ER_TRG_CANT_CHANGE_ROW, MYF(0), 「NEW」, 「after 」)（第 349–352 行），"
        "即 CREATE TRIGGER 语句本身被拒绝；错误名 ER_TRG_CANT_CHANGE_ROW 对应服务端错误 1362"
        "（share/messages_to_clients.txt：Updating of %s row is not allowed in %strigger；"
        "服务端错误手册 error_er_trg_cant_change_row）。通用手册「AFTER 触发器中的 SET NEW 无效」"
        "只描述运行期效果，不能推出触发器必须允许创建")
    BEFORE_ASSIGN_SRC = (
        "MySQL 8.0.22 源码 sql/parse_tree_nodes.cc：同一函数只在 action_time == TRG_ACTION_AFTER 时报错，"
        "BEFORE 分支把 NEW.col 标记为 trg_new_row_fake_var（第 353–355 行）交给 set_trigger_new_row "
        "记录待写入值；手册 Trigger Syntax and Examples：BEFORE 触发器可用 SET NEW.col_name = value "
        "修改待插入或待更新的值")
    NO_TRIGGER_AFTER_REJECT = (
        "CREATE TRIGGER 语句被拒绝时不产生触发器对象，information_schema.TRIGGERS 只列出已存在的触发器，"
        "因此该名称计数为 0；该查询不依赖被拒绝的步骤，必须照常执行")
    PAIR_NOTE = "与同表结构、同赋值表达式的 BEFORE 正对照成对：CREATE TABLE 与 SET NEW.b = X'41424344' 完全相同，"
    PAIR_NOTE += "仅触发时机不同"

    items.append(ctx.case(kit, ctx.extra_seq(), D, "trg-assign-new-before-control", [
        step(kit, table_sql, {}, "define",
             basis="与 AFTER 负对照使用完全相同的表结构"),
        step(kit, "CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET NEW.b = X'41424344'",
             {}, "define", basis=BEFORE_ASSIGN_SRC),
        step(kit, TRIGGER_COUNT_SQL, _count(kit, 1), "observe",
             basis="CREATE TRIGGER 成功后库中存在该触发器（计数 1）", independent=True, requires=[]),
        step(kit, "INSERT INTO t(b) VALUES (X'4142')", {"affected": 1}, "write",
             basis="单行 INSERT 影响 1 行"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM t",
             {"rows": [[kit.strcell("41424344"), kit.intcell(4)]]}, "read",
             basis="被修改的 NEW.b 就是最终写入行的值：写入 X'4142' 被改为 4 字节 X'41424344'，"
                   "列长 4 无需补齐；触发器体不写日志，最终值以表内列为准"),
    ], notes="fix-03 批次一任务 03 新增（ctx.extra_seq 编号）：AFTER 负对照的 BEFORE 正对照",
        statement=f"在 {T}(4) 表上创建 BEFORE INSERT 触发器并对 NEW.b 赋值 X'41424344'："
                  "触发器创建成功、库中计数 1；写入 X'4142' 后表内 HEX 为 41424344、OCTET_LENGTH 4，"
                  "即 BEFORE 触发器对 NEW.b 的赋值就是最终写入的值。",
        atoms=_case_atoms("m4", "insert", "single-column-nullable", row_shape="single-row",
                          **{"trigger-timing": "before-insert", "trigger-io": "assign-new"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s02"],
                            "CREATE TRIGGER tr BEFORE INSERT ON t",
                            _trigger_atoms("before-insert", "assign-new"),
                            note="BEFORE 正对照：触发器创建成功（s03 断言计数 1）"),
            _trigger_object("tr-new-b", "tr.NEW.b", ["s02", "s05"], f"NEW.b {decl}",
                            "before-insert", "assign-new",
                            note="触发器内对 NEW.b 的赋值：就是最终写入行的值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'4142'", "4142", 2, "41424344", 4, False),
                      note="stored_* 为写后最终行值（取自表内列 s05）：触发器把 NEW.b 改成了 X'41424344'"),
            [_trigger_observed("tr", "before-insert", "NEW.b",
                               note="触发器体不写日志，触发器内的值未单独观察；"
                                    "s03 断言库中触发器计数 1，s05 断言写后最终值",
                               assigned_sql="X'41424344'", triggers_in_schema_after=1)])))
    items.append(ctx.case(kit, ctx.extra_seq(), D, "trg-assign-new-after-rejected", [
        step(kit, table_sql, {}, "define",
             basis="与 BEFORE 正对照使用完全相同的表结构"),
        step(kit, "CREATE TRIGGER tr AFTER INSERT ON t FOR EACH ROW SET NEW.b = X'41424344'",
             {"error_class": "trigger_row_assignment"}, "define",
             basis=AFTER_ASSIGN_SRC),
        step(kit, TRIGGER_COUNT_SQL, _count(kit, 0), "observe",
             basis=NO_TRIGGER_AFTER_REJECT, independent=True, requires=[]),
        step(kit, "INSERT INTO t(b) VALUES (X'4142')", {"affected": 1}, "write",
             basis=PAD_BASIS + "；触发器不存在，INSERT 按普通写入处理", requires=[1]),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b), b IS NULL FROM t",
             {"rows": [[kit.strcell(s4142), kit.intcell(len2), kit.intcell(0)]]}, "read",
             basis=PAD_BASIS + "；写后最终值取自表内列本身，不取日志或内存变量", requires=[4]),
    ], expect="reject", reject_step=2,
        notes="fix-03 批次一任务 03 新增（ctx.extra_seq 编号）：CREATE TRIGGER 目标 1362，"
              "拒绝后独立断言触发器计数 0 与普通 INSERT 的 HEX/长度",
        statement=f"在 {T}(4) 表上创建对 NEW.b 赋值的 AFTER INSERT 触发器，CREATE TRIGGER 被拒绝"
                  "（error_class=trigger_row_assignment，即 1362 Updating of NEW row is not allowed in "
                  "after trigger）；拒绝后库中该名称触发器计数为 0，普通 INSERT 写入 X'4142' 成功，"
                  f"表内 HEX 为 {s4142}、OCTET_LENGTH {len2}、非 NULL。",
        atoms=_case_atoms("m4", "insert", "single-column-nullable", row_shape="single-row",
                          **{"trigger-timing": "after-insert", "trigger-io": "assign-new"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s02"],
                            "CREATE TRIGGER tr AFTER INSERT ON t",
                            _trigger_atoms("after-insert", "assign-new"),
                            note="AFTER 负对照：CREATE TRIGGER 被拒（s03 断言计数 0）"),
            _trigger_object("tr-new-b", "tr.NEW.b", ["s02", "s05"], f"NEW.b {decl}",
                            "after-insert", "assign-new",
                            note="触发器体对 NEW.b 的赋值：触发器未创建，赋值未发生"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'4142'", "4142", 2, s4142, len2, False),
                      note="stored_* 为普通 INSERT 的写后最终行值（取自表内列 s05）"),
            [_trigger_observed("tr", "after-insert", "NEW.b",
                               note="CREATE TRIGGER 被拒（error_class=trigger_row_assignment，1362）；"
                                    "触发器未创建，赋值未发生",
                               assigned_sql="X'41424344'", triggers_in_schema_after=0)])))

    # ---- 任务 04：生成列分歧分格（BINARY/VARBINARY × VIRTUAL/STORED × 读 NEW.g / 赋 NEW.g / 读 OLD.g）----
    GENCOL_VALUE_BASIS = (
        "手册 CREATE TABLE and Generated Columns：生成列的值由生成表达式决定，显式写入生成列只允许 DEFAULT；"
        "因此触发器体内对 NEW.g 的赋值不能改变写后列值，写后 g 仍等于生成表达式对 b 的取值。"
        "写后最终值取自表内列本身，不取触发器日志或内存变量")
    GENCOL_NO_TARGET = (
        "手册 CREATE TRIGGER 只给出限制「Triggers cannot use NEW.col_name or OLD.col_name to refer to "
        "generated columns」，没有给出对应的错误号或错误类别，CREATE TRIGGER 步骤无法声明可判定的目标错误号，"
        "因此本例不声明 conflict_target，按分歧保留；创建是否成功、触发是否发生、触发器内的值三项按观察记录")
    GENCOL_CONFLICT_BASIS = (GENCOL_TRIGGER_BASIS + "；8.0.22 上触发器创建与写入均成功，与手册限制冲突，"
                             "按分歧登记，不改成通过")

    items.append(ctx.case(kit, ctx.extra_seq(), D, "trg-gencol-read-new-stored-conflict", [
        step(kit, stored_table_sql, {}, "define",
             basis="手册 CREATE TABLE and Generated Columns：g 为以 b 为表达式的 STORED 生成列"),
        step(kit, _log2(ctx), {}, "define"),
        step(kit, "CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW "
                  "INSERT INTO log(tag, o_raw, o_h, n_raw, n_h) "
                  "VALUES ('gen-read-stored', NEW.b, HEX(NEW.b), NEW.g, HEX(NEW.g))",
             None, "define", basis=GENCOL_TRIGGER_BASIS + "；同一触发器内同时读取普通列 NEW.b 作对照"),
        step(kit, "INSERT INTO t(b) VALUES (X'41424344')", None, "write",
             basis="触发器是否存在决定本步骤的实际表现，按观察记录", requires=[1]),
        step(kit, "SELECT tag, o_h, n_h FROM log ORDER BY id", None, "read",
             basis="触发器内读到的普通列 NEW.b 与生成列 NEW.g 的实际字节按观察记录（不设判据）"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b), HEX(g), OCTET_LENGTH(g) FROM t",
             {"rows": [[kit.strcell("41424344"), kit.intcell(4),
                        kit.strcell("41424344"), kit.intcell(4)]]}, "read",
             basis=GENCOL_VALUE_BASIS, requires=[4]),
    ], expect="conflict", conflict_expect={"outcome": "rejected"},
        conflict_basis=GENCOL_CONFLICT_BASIS,
        no_criterion_reason=GENCOL_NO_TARGET + "；本例唯一带独立判据的步骤是写后最终列值（由生成表达式推导）",
        notes="fix-03 批次一任务 04 新增（ctx.extra_seq 编号）：STORED × 读取 NEW.g",
        statement=f"手册禁止触发器通过 NEW/OLD 引用生成列；在 {T}(4) 的 STORED 生成列 g 上，"
                  "8.0.22 的 BEFORE INSERT 触发器读取 NEW.g 时创建与插入均成功，与手册限制冲突；"
                  "创建、触发、触发器内的值按观察记录，写后最终列值 b 与 g 均为 41424344、长度 4。",
        atoms=_case_atoms("m4", "insert", "with-other-column", row_shape="single-row",
                          **{"trigger-timing": "before-insert",
                             "generated-form": "stored-result"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s03"],
                            "CREATE TRIGGER tr BEFORE INSERT ON t",
                            _trigger_atoms("before-insert"),
                            note="分歧用例：同一触发器内读普通列 NEW.b 与生成列 NEW.g，"
                                 "用例级 trigger-io 无法单值化，故不填"),
            _trigger_object("tr-new-b", "tr.NEW.b", ["s03", "s05"], f"NEW.b {decl}",
                            "before-insert", "read-new",
                            note="触发器内读取的普通列 NEW.b（对照）"),
            _trigger_object("tr-new-g", "tr.NEW.g", ["s03", "s05"], f"NEW.g {decl}",
                            "before-insert", "read-generated-new",
                            note="触发器内读取的生成列 NEW.g（手册禁止，实测成功）"),
            _generated_column("g", ["s01", "s06"],
                              f"g {decl} GENERATED ALWAYS AS (b) STORED", "stored-result",
                              note="被测的生成列：写后最终值以表内列为准"),
            _log_column("log-o-raw", "log.o_raw", ["s02", "s05"], f"o_raw {decl}",
                        note="日志列：只记录触发器内读到的普通列值"),
            _log_column("log-n-raw", "log.n_raw", ["s02", "s05"], f"n_raw {decl}",
                        note="日志列：只记录触发器内读到的生成列值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'41424344'", "41424344", 4, "41424344", 4, False),
                      note="stored_* 为写后最终列值 b（取自表内列 s06）；g 的写后值由生成表达式推导，"
                           "触发器内读到的 NEW.b / NEW.g 只作观察"),
            [_trigger_observed("tr", "before-insert", "NEW.b",
                               note="触发器内读到的普通列 NEW.b 按观察记录"),
             _trigger_observed("tr", "before-insert", "NEW.g",
                               note="触发器内读到的生成列 NEW.g 按观察记录")])))

    items.append(ctx.case(kit, ctx.extra_seq(), D, "trg-gencol-assign-new-stored-conflict", [
        step(kit, stored_table_sql, {}, "define",
             basis="手册 CREATE TABLE and Generated Columns：g 为以 b 为表达式的 STORED 生成列"),
        step(kit, _log2(ctx), {}, "define"),
        step(kit, "CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW BEGIN "
                  "SET NEW.g = X'51525354'; "
                  "INSERT INTO log(tag, o_raw, o_h, n_raw, n_h) "
                  "VALUES ('gen-assign-stored', NEW.b, HEX(NEW.b), NEW.g, HEX(NEW.g)); END",
             None, "define", basis=GENCOL_TRIGGER_BASIS + "；同一触发器内同时读取普通列 NEW.b 作对照"),
        step(kit, "INSERT INTO t(b) VALUES (X'41424344')", None, "write",
             basis="触发器是否存在决定本步骤的实际表现，按观察记录", requires=[1]),
        step(kit, "SELECT tag, o_h, n_h FROM log ORDER BY id", None, "read",
             basis="触发器内赋值后读到的 NEW.g 与普通列 NEW.b 的实际字节按观察记录（不设判据）"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b), HEX(g), OCTET_LENGTH(g) FROM t",
             {"rows": [[kit.strcell("41424344"), kit.intcell(4),
                        kit.strcell("41424344"), kit.intcell(4)]]}, "read",
             basis=GENCOL_VALUE_BASIS + "；若触发器赋值被写入生成列，本步骤将不符并按 mismatch 记录",
             requires=[4]),
    ], expect="conflict", conflict_expect={"outcome": "rejected"},
        conflict_basis=GENCOL_CONFLICT_BASIS,
        no_criterion_reason=GENCOL_NO_TARGET + "；本例唯一带独立判据的步骤是写后最终列值（由生成表达式推导）",
        notes="fix-03 批次一任务 04 新增（ctx.extra_seq 编号）：STORED × 尝试赋 NEW.g",
        statement=f"手册禁止触发器通过 NEW/OLD 引用生成列；在 {T}(4) 的 STORED 生成列 g 上，"
                  "8.0.22 的 BEFORE INSERT 触发器对 NEW.g 赋值 X'51525354' 时创建与插入均成功，"
                  "与手册限制冲突；触发器内读到的值按观察记录，写后最终列值 b 与 g 均为 41424344、长度 4。",
        atoms=_case_atoms("m4", "insert", "with-other-column", row_shape="single-row",
                          **{"trigger-timing": "before-insert",
                             "generated-form": "stored-result"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s03"],
                            "CREATE TRIGGER tr BEFORE INSERT ON t",
                            _trigger_atoms("before-insert"),
                            note="分歧用例：触发器对 NEW.g 赋值并读回普通列 NEW.b 与生成列 NEW.g，"
                                 "用例级 trigger-io 无法单值化，故不填"),
            _trigger_object("tr-new-b", "tr.NEW.b", ["s03", "s05"], f"NEW.b {decl}",
                            "before-insert", "read-new",
                            note="触发器内读取的普通列 NEW.b（对照）"),
            _trigger_object("tr-new-g-assign", "tr.NEW.g", ["s03", "s06"], f"NEW.g {decl}",
                            "before-insert", "assign-generated-new",
                            note="触发器内对生成列 NEW.g 的赋值（手册禁止，实测成功）"),
            _trigger_object("tr-new-g-read", "tr.NEW.g", ["s03", "s05"], f"NEW.g {decl}",
                            "before-insert", "read-generated-new",
                            note="赋值后触发器内读到的 NEW.g（写入日志）"),
            _generated_column("g", ["s01", "s06"],
                              f"g {decl} GENERATED ALWAYS AS (b) STORED", "stored-result",
                              note="被测的生成列：写后最终值以表内列为准"),
            _log_column("log-o-raw", "log.o_raw", ["s02", "s05"], f"o_raw {decl}",
                        note="日志列：只记录触发器内读到的普通列值"),
            _log_column("log-n-raw", "log.n_raw", ["s02", "s05"], f"n_raw {decl}",
                        note="日志列：只记录触发器内读到的生成列值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'41424344'", "41424344", 4, "41424344", 4, False),
                      note="stored_* 为写后最终列值 b（取自表内列 s06）：生成列 g 的写后值由生成表达式推导，"
                           "触发器内的赋值未改变列值"),
            [_trigger_observed("tr", "before-insert", "NEW.b",
                               note="触发器内读到的普通列 NEW.b 按观察记录"),
             _trigger_observed("tr", "before-insert", "NEW.g",
                               note="赋值后触发器内读到的 NEW.g 按观察记录",
                               assigned_sql="X'51525354'")])))

    for _storage, _table_sql in (("virtual", gen_table_sql), ("stored", stored_table_sql)):
        items.append(ctx.case(kit, ctx.extra_seq(), D,
                              f"trg-gencol-read-old-update-{_storage}-conflict", [
            step(kit, _table_sql, {}, "define",
                 basis=f"手册 CREATE TABLE and Generated Columns：g 为以 b 为表达式的 {_storage.upper()} 生成列"),
            step(kit, _log2(ctx), {}, "define"),
            step(kit, "INSERT INTO t(b) VALUES (X'41424344')", {"affected": 1}, "write",
                 basis="种子行：触发器创建之前的普通写入，单行影响 1 行"),
            step(kit, "CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW "
                      "INSERT INTO log(tag, o_raw, o_h, n_raw, n_h) "
                      "VALUES ('gen-old', OLD.b, HEX(OLD.b), OLD.g, HEX(OLD.g))",
                 None, "define",
                 basis=GENCOL_TRIGGER_BASIS + "；OLD 行只在 UPDATE/DELETE 事件可用，"
                       "同一触发器内同时读取普通列 OLD.b 作对照"),
            step(kit, "UPDATE t SET b = X'4344'", None, "write",
                 basis="触发器是否存在决定本步骤的实际表现，按观察记录", requires=[3]),
            step(kit, "SELECT tag, o_h, n_h FROM log ORDER BY id", None, "read",
                 basis="触发器内读到的 OLD.b 与 OLD.g 实际字节按观察记录（不设判据）"),
            step(kit, "SELECT HEX(b), OCTET_LENGTH(b), HEX(g), OCTET_LENGTH(g) FROM t",
                 {"rows": [[kit.strcell(s4344), kit.intcell(len2),
                            kit.strcell(s4344), kit.intcell(len2)]]}, "read",
                 basis=GENCOL_VALUE_BASIS + "；基列更新后生成列按生成表达式重算", requires=[5]),
        ], expect="conflict", conflict_expect={"outcome": "rejected"},
            conflict_basis=GENCOL_CONFLICT_BASIS,
            no_criterion_reason=GENCOL_NO_TARGET + "；本例唯一带独立判据的步骤是写后最终列值（由生成表达式推导）",
            notes=f"fix-03 批次一任务 04 新增（ctx.extra_seq 编号）：{_storage.upper()} × 读取 OLD.g（UPDATE 事件）",
            statement=f"手册禁止触发器通过 NEW/OLD 引用生成列；在 {T}(4) 的 {_storage.upper()} 生成列 g 上，"
                      "8.0.22 的 BEFORE UPDATE 触发器读取 OLD.g 时创建与更新均成功，与手册限制冲突；"
                      f"触发器内读到的值按观察记录，更新后最终列值 b 与 g 均为 {s4344}、OCTET_LENGTH {len2}。",
        atoms=_case_atoms("m4", "update", "with-other-column", row_shape="single-row",
                          **{"trigger-timing": "before-update",
                             "generated-form": f"{_storage}-result"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s04"],
                            "CREATE TRIGGER tr BEFORE UPDATE ON t",
                            _trigger_atoms("before-update"),
                            note="分歧用例：同一触发器内读普通列 OLD.b 与生成列 OLD.g，"
                                 "用例级 trigger-io 无法单值化，故不填"),
            _trigger_object("tr-old-b", "tr.OLD.b", ["s04", "s06"], f"OLD.b {decl}",
                            "before-update", "read-old",
                            note="触发器内读取的普通列 OLD.b（对照）"),
            _trigger_object("tr-old-g", "tr.OLD.g", ["s04", "s06"], f"OLD.g {decl}",
                            "before-update", "read-generated-old",
                            note="触发器内读取的生成列 OLD.g（手册禁止，实测成功）"),
            _generated_column("g", ["s01", "s07"],
                              f"g {decl} GENERATED ALWAYS AS (b) {_storage.upper()}",
                              f"{_storage}-result",
                              note="被测的生成列：写后最终值以表内列为准"),
            _log_column("log-o-raw", "log.o_raw", ["s02", "s06"], f"o_raw {decl}",
                        note="日志列：只记录触发器内读到的普通列值"),
            _log_column("log-n-raw", "log.n_raw", ["s02", "s06"], f"n_raw {decl}",
                        note="日志列：只记录触发器内读到的生成列值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'4344'", "4344", 2, s4344, len2, False),
                      additional=[_facts("X'41424344'", "41424344", 4, None, None, None)],
                      note="主输入为 UPDATE 目标值（写后最终值取自表内列 s07）；"
                           "additional_inputs 为种子行，该行在 UPDATE 之后已不存在且本例未回读其存储值，"
                           "故 stored_* 为 None"),
            [_trigger_observed("tr", "before-update", "OLD.b",
                               note="触发器内读到的普通列 OLD.b 按观察记录"),
             _trigger_observed("tr", "before-update", "OLD.g",
                               note="触发器内读到的生成列 OLD.g 按观察记录")])))

    items.append(ctx.case(kit, ctx.extra_seq(), D, "trg-gencol-ordinary-column-control", [
        step(kit, gen_table_sql, {}, "define",
             basis="与生成列分歧用例相同的表结构（含 VIRTUAL 生成列 g）"),
        step(kit, _log1(ctx), {}, "define"),
        step(kit, "CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h) VALUES ('ctrl-new-b', NEW.b, HEX(NEW.b))",
             {}, "define",
             basis=BEFORE_BASIS + "；" + NEW_OLD_BASIS + "；触发器只引用普通列 NEW.b，不引用生成列"),
        step(kit, TRIGGER_COUNT_SQL, _count(kit, 1), "observe",
             basis="CREATE TRIGGER 成功后库中存在该触发器（计数 1）", independent=True, requires=[]),
        step(kit, "INSERT INTO t(b) VALUES (X'41424344')", {"affected": 1}, "write",
             basis="单行 INSERT 影响 1 行"),
        step(kit, "SELECT tag, h FROM log ORDER BY id",
             {"rows": [[kit.strcell("ctrl-new-b"), kit.strcell("41424344")]]}, "read",
             basis="写入值本身为 4 字节，BEFORE INSERT 触发器读到的 NEW.b 与写入字节一致"),
        step(kit, "SELECT COUNT(*) FROM log", _count(kit, 1), "read", basis=ROW_BASIS),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b), HEX(g), OCTET_LENGTH(g) FROM t",
             {"rows": [[kit.strcell("41424344"), kit.intcell(4),
                        kit.strcell("41424344"), kit.intcell(4)]]}, "read",
             basis=GENCOL_VALUE_BASIS + "；写后最终值取自表内列本身"),
    ], notes="fix-03 批次一任务 04 新增（ctx.extra_seq 编号）：普通列对照（表结构相同，触发器只引用普通列）",
        statement=f"表结构含 VIRTUAL 生成列 g 但触发器只引用普通列 NEW.b 时，{T}(4) 的 BEFORE INSERT 触发器"
                  "创建成功（计数 1）、触发 1 次、触发器内 HEX(NEW.b)=41424344，"
                  "写后最终列值 b 与 g 均为 41424344、长度 4；分歧用例与本对照的差别只在是否引用生成列。",
        atoms=_case_atoms("m4", "insert", "with-other-column", row_shape="single-row",
                          **{"trigger-timing": "before-insert", "trigger-io": "read-new"}),
        extra_bindings=[
            _entity_binding("tr", "trigger", "t.tr", "context", ["s03"],
                            "CREATE TRIGGER tr BEFORE INSERT ON t",
                            _trigger_atoms("before-insert", "read-new"),
                            note="对照用例：触发器只引用普通列 NEW.b，不引用生成列"),
            _trigger_object("tr-new-b", "tr.NEW.b", ["s03", "s06"], f"NEW.b {decl}",
                            "before-insert", "read-new",
                            note="触发器内读取的普通列 NEW.b"),
            _log_column("log-raw", "log.raw", ["s02", "s06"], f"raw {decl}",
                        note="日志列：只记录触发器内读到的值，不是最终列值"),
        ],
        resolved=_with_trigger_observations(
            _resolved(decl, 4, _facts("X'41424344'", "41424344", 4, "41424344", 4, False),
                      note="stored_* 为写后最终列值 b（取自表内列 s08）；"
                           "生成列 g 的写后值由生成表达式推导，本例触发器不引用 g"),
            [_trigger_observed("tr", "before-insert", "NEW.b", hex_value="41424344", count=1,
                               note="s06 断言触发器内 HEX(NEW.b)；s07 断言触发 1 次",
                               triggers_in_schema_after=1)])))

    # ======================================================================
    # fix-03 批次二 · 任务 20（触发器部分）新增用例（只追加，不改动既有用例）
    # - 编号取本模块专用区段 NEW_SEQ_BASE 起（1990），**不消费 ctx.extra_seq() 的共享计数器**：
    #   批次一已登记的 1901–1907 与索引模块的 1908–1915 必须保持不变；
    # - 先核对批次一已测内容，避免重复：
    #   * 短值：既有 trg-after-insert-read-new 用 2 字节 X'4142'、trg-before-new-padding-observed
    #     只观察 BEFORE 时是否补齐；本批新增的是 1 字节原输入 'A' 的 AFTER INSERT 读 NEW 与
    #     BEFORE UPDATE 读 OLD/NEW，并把触发器内的 OCTET_LENGTH 一并断言；
    #   * STORED 生成列：批次一已测 BEFORE INSERT 读 NEW.g、BEFORE INSERT 赋 NEW.g、
    #     BEFORE UPDATE 读 OLD.g（VIRTUAL/STORED）；本批只补批次一列出的未覆盖格：
    #     AFTER INSERT 读 NEW.g、BEFORE UPDATE 读 NEW.g、BEFORE DELETE 读 OLD.g（均为 STORED）；
    #   * 分区键：批次一与既有触发器用例都没有覆盖，本批新增；
    # - 每例分开记录「声明（创建是否成功、触发器计数）」「读写（触发器内的值）」
    #   与「最终值（表内列本身）」；触发器日志与内存变量不得当作最终列值；
    # - 分区归属只用「按分区查询」（手册 26.5：PARTITION 选项可用于 SELECT 确定行属于哪个分区）
    #   作行级证据；分区个数与 information_schema.PARTITIONS 的行数不作为归属证据；
    # - 判据只来自手册或可复算推导，不从实测反填。
    # ======================================================================
    new_seq = NEW_SEQ_BASE

    def add_new(slug, steps, statement, trigger_atoms=None, trigger_bindings=None,
                trigger_observations=None, **kw):
        """批次二新增用例；trigger_* 三个参数只做「补」，不覆盖既有的 atoms / extra_bindings / resolved。"""
        nonlocal new_seq
        new_seq += 1
        if trigger_atoms:
            atoms = dict(kw.get("atoms") or {})
            atoms.update(trigger_atoms)
            kw["atoms"] = atoms
        if trigger_bindings:
            kw["extra_bindings"] = list(kw.get("extra_bindings") or []) + list(trigger_bindings)
        if trigger_observations:
            kw["resolved"] = _with_trigger_observations(kw.get("resolved") or {},
                                                        trigger_observations)
        items.append(ctx.case(kit, new_seq, D, slug, steps, statement=statement, **kw))

    len41 = len(s41) // 2
    NEW_NOTE = "fix-03 批次二任务 20 新增（专用编号区段 1990 起，不消费 ctx.extra_seq()）"
    DECL_BASIS = ("手册 CREATE TRIGGER：创建成功后 information_schema.TRIGGERS 中存在该触发器；"
                  "本步骤只记录「声明」这一层，不代替触发器内的值与最终列值")
    SHORT_STORED_BASIS = (STORED_ROW_BASIS + "；原输入 'A' 只有 1 字节，"
                          + ("BINARY 存储时右补 0x00 到 4 字节" if pad else "VARBINARY 按字节保存不补齐"))

    # ---- 任务 20-1：短值 'A' × AFTER INSERT 读 NEW（声明 / 触发器内的值 / 最终值分开）----
    add_new("trg-short-value-after-insert", [
        step(kit, table_sql, {}, "define", basis=f"手册 13.3.3：{decl} 的长度以字节计，M=4"),
        step(kit, _log1_len(ctx), {}, "define",
             basis="日志表：tag / 触发器内读到的原始列值 / HEX / OCTET_LENGTH"),
        step(kit, "CREATE TRIGGER tr AFTER INSERT ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h, n) "
                  "VALUES ('after-insert', NEW.b, HEX(NEW.b), OCTET_LENGTH(NEW.b))",
             {}, "define", basis=AFTER_BASIS + "；" + NEW_OLD_BASIS),
        step(kit, TRIGGER_COUNT_SQL, _count(kit, 1), "observe",
             basis=DECL_BASIS, independent=True, requires=[]),
        step(kit, "INSERT INTO t(b) VALUES ('A')", {"affected": 1}, "write",
             basis="单行 INSERT 影响 1 行；原输入为 1 字节 'A'"),
        step(kit, "SELECT tag, h, n FROM log ORDER BY id",
             {"rows": [[kit.strcell("after-insert"), kit.strcell(s41), kit.intcell(len41)]]},
             "read", basis=SHORT_STORED_BASIS + "；AFTER 触发器执行时行已存储"),
        step(kit, "SELECT COUNT(*) FROM log", _count(kit, 1), "read", basis=ROW_BASIS),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b), b IS NULL FROM t",
             {"rows": [[kit.strcell(s41), kit.intcell(len41), kit.intcell(0)]]}, "read",
             basis="触发后最终行值取自表内列本身，不取日志"),
    ], f"向 {T}(4) 写入 1 字节原输入 'A' 时，AFTER INSERT 触发器读到的 NEW.b 为 HEX {s41}、"
       f"OCTET_LENGTH {len41}（{pad_note}），触发 1 次，最终行值同为 HEX {s41}、"
       f"OCTET_LENGTH {len41}、非 NULL。",
        notes=NEW_NOTE + "：短值 × AFTER INSERT 读 NEW",
        atoms=_case_atoms("m4", "insert", "single-column-nullable", row_shape="single-row"),
        subject_atoms=_subject("storage-column", "m4", "single-column-nullable"),
        extra_bindings=[
            _input_binding("input-short", "'A'", "letters", 1, "shorter", "none",
                           ["s05"], note="被测的短值输入：1 字节"),
            _entity_binding("tr", "trigger", "t.tr", "context", ["s03"],
                            "CREATE TRIGGER tr AFTER INSERT ON t",
                            {"operation": "trigger-ddl", "trigger-timing": "after-insert",
                             "trigger-io": "read-new"},
                            note="被测触发器：声明与触发器内的值分开记录"),
            _entity_binding("log-raw", "column", "log.raw", "context", ["s02"],
                            f"raw {decl}", {"object-role": "log-column", "decl-length": "m4"},
                            note="日志列：只记录触发器内读到的值，不是最终列值"),
        ],
        resolved=_resolved(decl, 4, _facts("'A'", "41", 1, s41, len41, False),
                           note="stored_* 为最终行值（取自表内列）；触发器内读到的值与之相同，"
                                "但结论只引用表内列"),
        trigger_atoms={"trigger-timing": "after-insert", "trigger-io": "read-new"},
        trigger_bindings=[
            _trigger_object("tr-new-b", "tr.NEW.b", ["s03", "s06"], f"NEW.b {decl}",
                            "after-insert", "read-new",
                            note="触发器内读取的 NEW.b：已存储行的列值"),
        ],
        trigger_observations=[
            _trigger_observed("tr", "after-insert", "NEW.b", hex_value=s41, length=len41,
                              count=1,
                              note="s06 断言触发器内 HEX/OCTET_LENGTH(NEW.b)；s07 断言触发 1 次"),
        ])

    # ---- 任务 20-2：短值 'A' × BEFORE UPDATE 读 OLD 与 NEW ----
    add_new("trg-short-value-old-new-before-update", [
        step(kit, table_sql, {}, "define", basis=f"手册 13.3.3：{decl} 的长度以字节计，M=4"),
        step(kit, _log2_len(ctx), {}, "define",
             basis="日志表：tag / OLD 的原始值、HEX、长度 / NEW 的原始值、HEX、长度"),
        step(kit, "INSERT INTO t(b) VALUES ('A')", {"affected": 1}, "write",
             basis="种子行：触发器创建之前的普通写入，单行影响 1 行"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b) FROM t",
             {"rows": [[kit.strcell(s41), kit.intcell(len41)]]}, "read",
             basis=PRE_STATE_BASIS + "：写前状态为 1 字节原输入 'A' 的存储值"),
        step(kit, "CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW "
                  "INSERT INTO log(tag, o_raw, o_h, o_n, n_raw, n_h, n_n) "
                  "VALUES ('before-update', OLD.b, HEX(OLD.b), OCTET_LENGTH(OLD.b), "
                  "NEW.b, HEX(NEW.b), OCTET_LENGTH(NEW.b))",
             {}, "define", basis=BEFORE_BASIS + "；" + NEW_OLD_BASIS),
        step(kit, TRIGGER_COUNT_SQL, _count(kit, 1), "observe",
             basis=DECL_BASIS, independent=True, requires=[]),
        step(kit, "UPDATE t SET b = X'41424344'", {"affected": 1}, "write",
             basis="单行 UPDATE 影响 1 行；更新值本身为 4 字节，避开「BEFORE 时 NEW.b 是否已补齐」"
                   "这一手册未覆盖点"),
        step(kit, "SELECT tag, o_h, o_n, n_h, n_n FROM log ORDER BY id",
             {"rows": [[kit.strcell("before-update"), kit.strcell(s41), kit.intcell(len41),
                        kit.strcell("41424344"), kit.intcell(4)]]}, "read",
             basis="OLD.b 是已存在行的存储值（" + pad_note + "）；NEW.b 是 4 字节更新值本身"),
        step(kit, "SELECT COUNT(*) FROM log", _count(kit, 1), "read", basis=ROW_BASIS),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b), b IS NULL FROM t",
             {"rows": [[kit.strcell("41424344"), kit.intcell(4), kit.intcell(0)]]}, "read",
             basis="触发后最终行值取自表内列本身，不取日志"),
    ], f"{T}(4) 的行由 1 字节原输入 'A'（存储值 HEX {s41}、OCTET_LENGTH {len41}）更新为 "
       f"X'41424344' 时，BEFORE UPDATE 触发器记下 HEX(OLD.b)={s41}、OCTET_LENGTH(OLD.b)={len41}、"
       f"HEX(NEW.b)=41424344、OCTET_LENGTH(NEW.b)=4，触发 1 次，更新后表内 HEX 41424344、"
       f"OCTET_LENGTH 4、非 NULL。",
        notes=NEW_NOTE + "：短值 × BEFORE UPDATE 读 OLD 与 NEW",
        atoms=_case_atoms("m4", "update", "single-column-nullable", row_shape="single-row"),
        subject_atoms=_subject("storage-column", "m4", "single-column-nullable"),
        extra_bindings=[
            _input_binding("input-short", "'A'", "letters", 1, "shorter", "none", ["s03"],
                           note="写前状态：1 字节原输入"),
            _input_binding("input-exact", "X'41424344'", "hex-literal", 4, "exact", "none", ["s07"],
                           note="UPDATE 的目标值：4 字节"),
            _entity_binding("tr", "trigger", "t.tr", "context", ["s05"],
                            "CREATE TRIGGER tr BEFORE UPDATE ON t",
                            {"operation": "trigger-ddl", "trigger-timing": "before-update",
                             "trigger-io": "read-old"},
                            note="被测触发器：同一触发器内同时读 OLD.b 与 NEW.b"),
            _entity_binding("log-o-raw", "column", "log.o_raw", "context", ["s02"],
                            f"o_raw {decl}", {"object-role": "log-column", "decl-length": "m4"},
                            note="日志列：只记录触发器内读到的 OLD 值"),
            _entity_binding("log-n-raw", "column", "log.n_raw", "context", ["s02"],
                            f"n_raw {decl}", {"object-role": "log-column", "decl-length": "m4"},
                            note="日志列：只记录触发器内读到的 NEW 值"),
        ],
        resolved=_resolved(decl, 4, _facts("'A'", "41", 1, s41, len41, False),
                           additional=[_facts("X'41424344'", "41424344", 4, "41424344", 4, False)],
                           note="主输入为写前的短值 'A'；additional_inputs 为更新值，"
                                "两者的 stored_* 都取自表内列"),
        trigger_atoms={"trigger-timing": "before-update"},
        trigger_bindings=[
            _trigger_object("tr-old-b", "tr.OLD.b", ["s05", "s08"], f"OLD.b {decl}",
                            "before-update", "read-old",
                            note="触发器内读取的 OLD.b：更新前的存储值"),
            _trigger_object("tr-new-b", "tr.NEW.b", ["s05", "s08"], f"NEW.b {decl}",
                            "before-update", "read-new",
                            note="触发器内读取的 NEW.b：待更新的列值"),
        ],
        trigger_observations=[
            _trigger_observed("tr", "before-update", "OLD.b", hex_value=s41, length=len41,
                              count=1,
                              note="s08 断言 HEX/OCTET_LENGTH(OLD.b)；s09 断言触发 1 次"),
            _trigger_observed("tr", "before-update", "NEW.b", hex_value="41424344", length=4,
                              note="s08 断言 HEX/OCTET_LENGTH(NEW.b)"),
        ])

    # ---- 任务 20-3 / 20-4 / 20-5：STORED 生成列在批次一未覆盖的三个格 ----
    GENCOL_NEW_NOTE = (NEW_NOTE + "：补批次一 generated-column-disposition.md §6 列出的未覆盖格"
                       "（AFTER 时机、UPDATE 事件读 NEW.g、DELETE 事件读 OLD.g），均为 STORED")

    add_new("trg-gencol-read-new-after-insert-stored-conflict", [
        step(kit, stored_table_sql, {}, "define",
             basis="手册 CREATE TABLE and Generated Columns：g 为以 b 为表达式的 STORED 生成列"),
        step(kit, _log1_len(ctx), {}, "define",
             basis="日志表：tag / 触发器内读到的生成列 / HEX / OCTET_LENGTH"),
        step(kit, "CREATE TRIGGER tr AFTER INSERT ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h, n) "
                  "VALUES ('gen-after-insert', NEW.g, HEX(NEW.g), OCTET_LENGTH(NEW.g))",
             None, "define",
             basis=GENCOL_TRIGGER_BASIS + "；批次一只测了 BEFORE INSERT 读 NEW.g，"
                   "AFTER 时机为未覆盖格；创建是否成功按观察记录"),
        step(kit, "INSERT INTO t(b) VALUES (X'41424344')", None, "write",
             basis="触发器是否存在决定本步骤的实际表现，按观察记录", requires=[1]),
        step(kit, "SELECT tag, h, n FROM log ORDER BY id", None, "read",
             basis="触发器内读到的 NEW.g 实际字节与长度按观察记录（手册只给限制，未给被允许时的取值）"),
        step(kit, "SELECT COUNT(*) FROM log", None, "read",
             basis="触发次数按观察记录（触发器是否存在决定结果）"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b), HEX(g), OCTET_LENGTH(g) FROM t",
             {"rows": [[kit.strcell("41424344"), kit.intcell(4),
                        kit.strcell("41424344"), kit.intcell(4)]]}, "read",
             basis=GENCOL_VALUE_BASIS, requires=[4]),
    ], expect="conflict", conflict_expect={"outcome": "rejected"},
        conflict_basis=GENCOL_CONFLICT_BASIS,
        no_criterion_reason=GENCOL_NO_TARGET + "；本例唯一带独立判据的步骤是写后最终列值（由生成表达式推导）",
        notes=GENCOL_NEW_NOTE + "（AFTER INSERT 读 NEW.g）",
        statement=f"手册禁止触发器通过 NEW/OLD 引用生成列；在 {T}(4) 的 STORED 生成列 g 上，"
                  "8.0.22 的 AFTER INSERT 触发器读取 NEW.g 时创建与插入均成功，与手册限制冲突；"
                  "创建、触发、触发器内的值按观察记录，写后最终列值 b 与 g 均为 41424344、长度 4。",
        atoms=_case_atoms("m4", "insert", "single-column-nullable", row_shape="single-row"),
        subject_atoms=_subject("generated-source", "m4", "single-column-nullable",
                               **{"generated-form": "stored-source"}),
        extra_bindings=[
            _input_binding("input-exact", "X'41424344'", "hex-literal", 4, "exact", "none", ["s04"],
                           note="写入基列 b 的值"),
            _entity_binding("g", "column", "t.g", "subject", ["s01", "s07"],
                            f"g {decl} GENERATED ALWAYS AS (b) STORED",
                            {"object-role": "generated-result", "decl-length": "m4",
                             "generated-form": "stored-result"},
                            note="被测的生成列：写后最终值以表内列为准"),
            _entity_binding("tr", "trigger", "t.tr", "context", ["s03"],
                            "CREATE TRIGGER tr AFTER INSERT ON t",
                            {"operation": "trigger-ddl", "trigger-timing": "after-insert",
                             "trigger-io": "read-generated-new"},
                            note="被测触发器：引用生成列 NEW.g"),
        ],
        resolved=_resolved(decl, 4, _facts("X'41424344'", "41424344", 4, "41424344", 4, False),
                           note="主输入写入基列 b；生成列 g 的写后值由生成表达式推导，"
                                "触发器内读到的 NEW.g 只作观察，不写入 resolved"),
        trigger_atoms={"trigger-timing": "after-insert", "trigger-io": "read-generated-new",
                       "generated-form": "stored-result"},
        trigger_bindings=[
            _trigger_object("tr-new-g", "tr.NEW.g", ["s03", "s05"], f"NEW.g {decl}",
                            "after-insert", "read-generated-new",
                            note="触发器内读取的生成列 NEW.g（手册禁止，实测成功）"),
        ],
        trigger_observations=[
            _trigger_observed("tr", "after-insert", "NEW.g",
                              note="触发器内读到的 NEW.g 与触发次数按观察记录（s05/s06 无判据）"),
        ])

    add_new("trg-gencol-read-new-update-stored-conflict", [
        step(kit, stored_table_sql, {}, "define",
             basis="手册 CREATE TABLE and Generated Columns：g 为以 b 为表达式的 STORED 生成列"),
        step(kit, _log1_len(ctx), {}, "define",
             basis="日志表：tag / 触发器内读到的生成列 / HEX / OCTET_LENGTH"),
        step(kit, "INSERT INTO t(b) VALUES (X'41424344')", {"affected": 1}, "write",
             basis="种子行：触发器创建之前的普通写入，单行影响 1 行"),
        step(kit, "CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h, n) "
                  "VALUES ('gen-before-update-new', NEW.g, HEX(NEW.g), OCTET_LENGTH(NEW.g))",
             None, "define",
             basis=GENCOL_TRIGGER_BASIS + "；批次一只测了 UPDATE 事件读 OLD.g，"
                   "读 NEW.g 为未覆盖格；创建是否成功按观察记录"),
        step(kit, "UPDATE t SET b = X'4344'", None, "write",
             basis="触发器是否存在决定本步骤的实际表现，按观察记录", requires=[3]),
        step(kit, "SELECT tag, h, n FROM log ORDER BY id", None, "read",
             basis="触发器内读到的 NEW.g 实际字节与长度按观察记录"),
        step(kit, "SELECT COUNT(*) FROM log", None, "read", basis="触发次数按观察记录"),
        step(kit, "SELECT HEX(b), OCTET_LENGTH(b), HEX(g), OCTET_LENGTH(g) FROM t",
             {"rows": [[kit.strcell(s4344), kit.intcell(len2),
                        kit.strcell(s4344), kit.intcell(len2)]]}, "read",
             basis=GENCOL_VALUE_BASIS + "；基列更新后生成列按生成表达式重算", requires=[5]),
    ], expect="conflict", conflict_expect={"outcome": "rejected"},
        conflict_basis=GENCOL_CONFLICT_BASIS,
        no_criterion_reason=GENCOL_NO_TARGET + "；本例唯一带独立判据的步骤是写后最终列值（由生成表达式推导）",
        notes=GENCOL_NEW_NOTE + "（BEFORE UPDATE 读 NEW.g）",
        statement=f"手册禁止触发器通过 NEW/OLD 引用生成列；在 {T}(4) 的 STORED 生成列 g 上，"
                  "8.0.22 的 BEFORE UPDATE 触发器读取 NEW.g 时创建与更新均成功，与手册限制冲突；"
                  f"触发器内读到的值按观察记录，更新后最终列值 b 与 g 均为 {s4344}、OCTET_LENGTH {len2}。",
        atoms=_case_atoms("m4", "update", "single-column-nullable", row_shape="single-row"),
        subject_atoms=_subject("generated-source", "m4", "single-column-nullable",
                               **{"generated-form": "stored-source"}),
        extra_bindings=[
            _input_binding("input-exact", "X'41424344'", "hex-literal", 4, "exact", "none", ["s03"],
                           note="种子行的基列值"),
            _input_binding("input-update", "X'4344'", "hex-literal", 2, "shorter", "none", ["s05"],
                           note="UPDATE 的目标值：2 字节"),
            _entity_binding("g", "column", "t.g", "subject", ["s01", "s08"],
                            f"g {decl} GENERATED ALWAYS AS (b) STORED",
                            {"object-role": "generated-result", "decl-length": "m4",
                             "generated-form": "stored-result"},
                            note="被测的生成列：写后最终值以表内列为准"),
            _entity_binding("tr", "trigger", "t.tr", "context", ["s04"],
                            "CREATE TRIGGER tr BEFORE UPDATE ON t",
                            {"operation": "trigger-ddl", "trigger-timing": "before-update",
                             "trigger-io": "read-generated-new"},
                            note="被测触发器：引用生成列 NEW.g"),
        ],
        resolved=_resolved(decl, 4, _facts("X'4344'", "4344", 2, s4344, len2, False),
                           additional=[_facts("X'41424344'", "41424344", 4, "41424344", 4, False)],
                           note="主输入为 UPDATE 的目标值（写后最终值）；additional_inputs 为种子行；"
                                "触发器内读到的 NEW.g 只作观察，不写入 resolved"),
        trigger_atoms={"trigger-timing": "before-update", "trigger-io": "read-generated-new",
                       "generated-form": "stored-result"},
        trigger_bindings=[
            _trigger_object("tr-new-g", "tr.NEW.g", ["s04", "s06"], f"NEW.g {decl}",
                            "before-update", "read-generated-new",
                            note="触发器内读取的生成列 NEW.g（手册禁止，实测成功）"),
        ],
        trigger_observations=[
            _trigger_observed("tr", "before-update", "NEW.g",
                              note="触发器内读到的 NEW.g 与触发次数按观察记录"),
        ])

    add_new("trg-gencol-read-old-delete-stored-conflict", [
        step(kit, stored_table_sql, {}, "define",
             basis="手册 CREATE TABLE and Generated Columns：g 为以 b 为表达式的 STORED 生成列"),
        step(kit, _log1_len(ctx), {}, "define",
             basis="日志表：tag / 触发器内读到的生成列 / HEX / OCTET_LENGTH"),
        step(kit, "INSERT INTO t(b) VALUES (X'41424344')", {"affected": 1}, "write",
             basis="种子行：触发器创建之前的普通写入，单行影响 1 行"),
        step(kit, "CREATE TRIGGER tr BEFORE DELETE ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h, n) "
                  "VALUES ('gen-before-delete-old', OLD.g, HEX(OLD.g), OCTET_LENGTH(OLD.g))",
             None, "define",
             basis=GENCOL_TRIGGER_BASIS + "；批次一只测了 UPDATE 事件读 OLD.g，"
                   "DELETE 事件为未覆盖格；创建是否成功按观察记录"),
        step(kit, "DELETE FROM t", None, "write",
             basis="触发器是否存在决定本步骤的实际表现，按观察记录", requires=[3]),
        step(kit, "SELECT tag, h, n FROM log ORDER BY id", None, "read",
             basis="触发器内读到的 OLD.g 实际字节与长度按观察记录"),
        step(kit, "SELECT COUNT(*) FROM log", None, "read", basis="触发次数按观察记录"),
        step(kit, "SELECT COUNT(*) FROM t", _count(kit, 0), "read",
             basis="写后最终表状态：DELETE 不带 WHERE 时删除全部行，表内 0 行", requires=[5]),
    ], expect="conflict", conflict_expect={"outcome": "rejected"},
        conflict_basis=GENCOL_CONFLICT_BASIS,
        no_criterion_reason=GENCOL_NO_TARGET + "；本例唯一带独立判据的步骤是写后最终表状态（DELETE 删除全部行）",
        notes=GENCOL_NEW_NOTE + "（BEFORE DELETE 读 OLD.g）",
        statement=f"手册禁止触发器通过 NEW/OLD 引用生成列；在 {T}(4) 的 STORED 生成列 g 上，"
                  "8.0.22 的 BEFORE DELETE 触发器读取 OLD.g 时创建与删除均成功，与手册限制冲突；"
                  "触发器内读到的值按观察记录，删除后表内 0 行。",
        atoms=_case_atoms("m4", "delete", "single-column-nullable", row_shape="single-row"),
        subject_atoms=_subject("generated-source", "m4", "single-column-nullable",
                               **{"generated-form": "stored-source"}),
        extra_bindings=[
            _input_binding("input-exact", "X'41424344'", "hex-literal", 4, "exact", "none", ["s03"],
                           note="种子行的基列值"),
            _entity_binding("g", "column", "t.g", "subject", ["s01"],
                            f"g {decl} GENERATED ALWAYS AS (b) STORED",
                            {"object-role": "generated-result", "decl-length": "m4",
                             "generated-form": "stored-result"},
                            note="被测的生成列：删除后表内无行，最终值以表状态为准"),
            _entity_binding("tr", "trigger", "t.tr", "context", ["s04"],
                            "CREATE TRIGGER tr BEFORE DELETE ON t",
                            {"operation": "trigger-ddl", "trigger-timing": "before-delete",
                             "trigger-io": "read-generated-old"},
                            note="被测触发器：引用生成列 OLD.g"),
        ],
        resolved=_resolved(decl, 4, _facts("X'41424344'", "41424344", 4, None, None, None),
                           note="主输入为种子行的基列值；DELETE 之后表内无行，"
                                "该行不再有可回读的存储值，故 stored_* 为 None"),
        trigger_atoms={"trigger-timing": "before-delete", "trigger-io": "read-generated-old",
                       "generated-form": "stored-result"},
        trigger_bindings=[
            _trigger_object("tr-old-g", "tr.OLD.g", ["s04", "s06"], f"OLD.g {decl}",
                            "before-delete", "read-generated-old",
                            note="触发器内读取的生成列 OLD.g（手册禁止，实测成功）"),
        ],
        trigger_observations=[
            _trigger_observed("tr", "before-delete", "OLD.g",
                              note="触发器内读到的 OLD.g 与触发次数按观察记录"),
        ])

    # ---- 任务 20-6：分区键（行级归属证据）----
    part_table_sql = (
        f"CREATE TABLE t (id INT NOT NULL, b {decl} NOT NULL, PRIMARY KEY (id, b)) "
        "ENGINE=InnoDB ROW_FORMAT=DYNAMIC "
        "PARTITION BY RANGE COLUMNS(b) ("
        "PARTITION p0 VALUES LESS THAN (X'41000000'), "
        "PARTITION p1 VALUES LESS THAN (X'42000000'), "
        "PARTITION p2 VALUES LESS THAN (MAXVALUE))")
    PART_DDL_BASIS = (
        "手册 26.2.3 COLUMNS Partitioning：分区列支持 BINARY / VARBINARY；"
        "26.2.3.1 RANGE COLUMNS：行的放置基于元组比较；26.2.1 RANGE：每个分区包含分区表达式值"
        "落在 VALUES LESS THAN 所定义范围内的行；本例写入值与边界值都是 4 字节，"
        "按手册 13.3.3 的字节数值比较可直接推导归属")
    PART_PROOF_BASIS = (
        "手册 26.5 Partition Selection：PARTITION 选项可用于 SELECT 语句确定哪些行属于给定分区"
        "——本步骤是行级归属证据；分区个数、information_schema.PARTITIONS 的行数都不能证明行归属")
    PART_COUNT_SQL = ("SELECT COUNT(*) FROM information_schema.TRIGGERS "
                      "WHERE TRIGGER_SCHEMA = DATABASE() AND EVENT_OBJECT_TABLE = 't'")
    PART_META_SQL = ("SELECT PARTITION_NAME, PARTITION_METHOD, PARTITION_EXPRESSION "
                     "FROM information_schema.PARTITIONS "
                     "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' "
                     "ORDER BY PARTITION_ORDINAL_POSITION")

    def part_rows(*pairs):
        return {"rows": [[kit.intcell(i), kit.strcell(h)] for i, h in pairs]}

    add_new("trg-partition-key-rows-and-triggers", [
        step(kit, part_table_sql, {}, "define", basis=PART_DDL_BASIS),
        step(kit, _log1_len(ctx), {}, "define",
             basis="日志表：tag / 触发器内读到的列值 / HEX / OCTET_LENGTH"),
        step(kit, "CREATE TRIGGER trb BEFORE INSERT ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h, n) "
                  "VALUES ('before-insert', NEW.b, HEX(NEW.b), OCTET_LENGTH(NEW.b))",
             {}, "define", basis=BEFORE_BASIS + "；" + NEW_OLD_BASIS),
        step(kit, "CREATE TRIGGER tra AFTER INSERT ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h, n) "
                  "VALUES ('after-insert', NEW.b, HEX(NEW.b), OCTET_LENGTH(NEW.b))",
             {}, "define", basis=AFTER_BASIS + "；" + NEW_OLD_BASIS),
        step(kit, "CREATE TRIGGER trbu BEFORE UPDATE ON t FOR EACH ROW "
                  "INSERT INTO log(tag, raw, h, n) "
                  "VALUES ('before-update-old', OLD.b, HEX(OLD.b), OCTET_LENGTH(OLD.b))",
             {}, "define", basis=BEFORE_BASIS + "；" + NEW_OLD_BASIS),
        step(kit, PART_COUNT_SQL, _count(kit, 3), "observe",
             basis=DECL_BASIS + "；本例按表统计三个触发器", independent=True, requires=[]),
        step(kit, "INSERT INTO t VALUES (1, X'40000000'), (2, X'41424344'), (3, X'42000000')",
             {"affected": 3}, "write", basis="三行 INSERT 影响 3 行：三个分区各一行"),
        step(kit, "SELECT id, HEX(b), OCTET_LENGTH(b) FROM t ORDER BY id",
             {"rows": [[kit.intcell(1), kit.strcell("40000000"), kit.intcell(4)],
                       [kit.intcell(2), kit.strcell("41424344"), kit.intcell(4)],
                       [kit.intcell(3), kit.strcell("42000000"), kit.intcell(4)]]}, "read",
             basis="写后整表有序回读：三个 4 字节值按原值保存"),
        step(kit, "SELECT id, HEX(b) FROM t PARTITION (p0) ORDER BY id",
             part_rows((1, "40000000")), "read",
             basis=PART_PROOF_BASIS + "；X'40000000' < X'41000000' 属于 p0"),
        step(kit, "SELECT id, HEX(b) FROM t PARTITION (p1) ORDER BY id",
             part_rows((2, "41424344")), "read",
             basis=PART_PROOF_BASIS + "；X'41000000' ≤ X'41424344' < X'42000000' 属于 p1"),
        step(kit, "SELECT id, HEX(b) FROM t PARTITION (p2) ORDER BY id",
             part_rows((3, "42000000")), "read",
             basis=PART_PROOF_BASIS + "；X'42000000' 不小于任何边界，属于 MAXVALUE 分区 p2"),
        step(kit, "SELECT tag, COUNT(*) FROM log GROUP BY tag ORDER BY tag",
             {"rows": [[kit.strcell("after-insert"), kit.intcell(3)],
                       [kit.strcell("before-insert"), kit.intcell(3)]]}, "read",
             basis=ROW_BASIS + "：三行 INSERT 各触发一次 BEFORE 与 AFTER"),
        step(kit, "SELECT tag, h, n FROM log ORDER BY tag, h",
             {"rows": [[kit.strcell("after-insert"), kit.strcell("40000000"), kit.intcell(4)],
                       [kit.strcell("after-insert"), kit.strcell("41424344"), kit.intcell(4)],
                       [kit.strcell("after-insert"), kit.strcell("42000000"), kit.intcell(4)],
                       [kit.strcell("before-insert"), kit.strcell("40000000"), kit.intcell(4)],
                       [kit.strcell("before-insert"), kit.strcell("41424344"), kit.intcell(4)],
                       [kit.strcell("before-insert"), kit.strcell("42000000"), kit.intcell(4)]]},
             "read",
             basis="触发器内读到的值：写入值本身为 4 字节，BEFORE 与 AFTER 读到的 NEW.b 都与写入字节一致；"
                   "排序键 (tag, h) 对每行唯一，不依赖触发器之间的执行次序"),
        step(kit, "UPDATE t SET b = X'43000000' WHERE id = 2", {"affected": 1}, "write",
             basis="把 id=2 的分区键改成 X'43000000'：单行 UPDATE 影响 1 行"),
        step(kit, "SELECT id, HEX(b), OCTET_LENGTH(b) FROM t ORDER BY id",
             {"rows": [[kit.intcell(1), kit.strcell("40000000"), kit.intcell(4)],
                       [kit.intcell(2), kit.strcell("43000000"), kit.intcell(4)],
                       [kit.intcell(3), kit.strcell("42000000"), kit.intcell(4)]]}, "read",
             basis="写后整表有序回读：id=2 的值变为 43000000，其余两行不变"),
        step(kit, "SELECT id, HEX(b) FROM t PARTITION (p1) ORDER BY id",
             {"rows": []}, "read",
             basis=PART_PROOF_BASIS + "：id=2 的新值 X'43000000' 不再小于 X'42000000'，p1 中不再有它"),
        step(kit, "SELECT id, HEX(b) FROM t PARTITION (p2) ORDER BY id",
             part_rows((2, "43000000"), (3, "42000000")), "read",
             basis=PART_PROOF_BASIS + "：更新后的行按新的分区键值归属 p2，与 id=3 同分区"),
        step(kit, "SELECT tag, h, n FROM log WHERE tag = 'before-update-old' ORDER BY id",
             {"rows": [[kit.strcell("before-update-old"), kit.strcell("41424344"),
                        kit.intcell(4)]]}, "read",
             basis="OLD.b 是更新前的存储值；BEFORE UPDATE 触发 1 次"),
        step(kit, "SELECT tag, COUNT(*) FROM log GROUP BY tag ORDER BY tag",
             {"rows": [[kit.strcell("after-insert"), kit.intcell(3)],
                       [kit.strcell("before-insert"), kit.intcell(3)],
                       [kit.strcell("before-update-old"), kit.intcell(1)]]}, "read",
             basis=ROW_BASIS + "：INSERT 影响 3 行、UPDATE 影响 1 行"),
        step(kit, PART_META_SQL, None, "read",
             basis="information_schema.PARTITIONS 只记录分区名、方法与表达式，"
                   "不证明任何一行属于哪个分区；本步骤按观察记录"),
    ], f"{T}(4) 作为 RANGE COLUMNS 分区键的表上：写入 X'40000000'、X'41424344'、X'42000000' 后，"
       "按分区查询分别返回 id=1（p0）、id=2（p1）、id=3（p2）；BEFORE / AFTER INSERT 触发器各触发 3 次，"
       "触发器内读到的 HEX 与 OCTET_LENGTH 都与写入字节一致；把 id=2 的分区键改为 X'43000000' 后，"
       "按分区查询显示它离开 p1 并与 id=3 同在 p2，BEFORE UPDATE 触发器记下更新前的 HEX 41424344。",
        notes=NEW_NOTE + "：分区键 × 触发器；行级归属只用「按分区查询」证明，"
                         "分区个数与 information_schema.PARTITIONS 不作为归属证据",
        atoms=_case_atoms("m4", "insert", "partition-key", row_shape="multi-row"),
        subject_atoms=_subject("storage-column", "m4", "partition-key"),
        extra_bindings=[
            _input_binding("input-p0", "X'40000000'", "hex-literal", 4, "exact", "none",
                           ["s07"], note="写入 p0 的值"),
            _input_binding("input-p1", "X'41424344'", "hex-literal", 4, "exact", "none",
                           ["s07"], note="写入 p1 的值"),
            _input_binding("input-p2", "X'42000000'", "hex-literal", 4, "exact", "none",
                           ["s07"], note="写入 p2 的值"),
            _input_binding("input-move", "X'43000000'", "hex-literal", 4, "exact", "none",
                           ["s14"], note="UPDATE 后的分区键值：使该行从 p1 移到 p2"),
            _entity_binding("trb", "trigger", "t.trb", "context", ["s03"],
                            "CREATE TRIGGER trb BEFORE INSERT ON t",
                            {"operation": "trigger-ddl", "trigger-timing": "before-insert",
                             "trigger-io": "read-new"},
                            note="BEFORE INSERT 触发器"),
            _entity_binding("tra", "trigger", "t.tra", "context", ["s04"],
                            "CREATE TRIGGER tra AFTER INSERT ON t",
                            {"operation": "trigger-ddl", "trigger-timing": "after-insert",
                             "trigger-io": "read-new"},
                            note="AFTER INSERT 触发器"),
            _entity_binding("trbu", "trigger", "t.trbu", "context", ["s05"],
                            "CREATE TRIGGER trbu BEFORE UPDATE ON t",
                            {"operation": "trigger-ddl", "trigger-timing": "before-update",
                             "trigger-io": "read-old"},
                            note="BEFORE UPDATE 触发器：读 OLD.b"),
            _entity_binding("log-raw", "column", "log.raw", "context", ["s02"],
                            f"raw {decl}", {"object-role": "log-column", "decl-length": "m4"},
                            note="日志列：只记录触发器内读到的值，不是最终列值"),
        ],
        resolved=_resolved(decl, 4, _facts("X'41424344'", "41424344", 4, "41424344", 4, False),
                           additional=[_facts("X'40000000'", "40000000", 4, "40000000", 4, False),
                                       _facts("X'42000000'", "42000000", 4, "42000000", 4, False),
                                       _facts("X'43000000'", "43000000", 4, "43000000", 4, False)],
                           note="stored_* 取自表内列；分区归属与触发器内读到的值不写入 resolved"),
        trigger_bindings=[
            _trigger_object("trb-new-b", "trb.NEW.b", ["s03", "s13"], f"NEW.b {decl}",
                            "before-insert", "read-new",
                            note="BEFORE INSERT 触发器内读取的 NEW.b（s13 断言）"),
            _trigger_object("tra-new-b", "tra.NEW.b", ["s04", "s13"], f"NEW.b {decl}",
                            "after-insert", "read-new",
                            note="AFTER INSERT 触发器内读取的 NEW.b（s13 断言）"),
            _trigger_object("trbu-old-b", "trbu.OLD.b", ["s05", "s18"], f"OLD.b {decl}",
                            "before-update", "read-old",
                            note="BEFORE UPDATE 触发器内读取的 OLD.b（s18 断言）"),
        ],
        trigger_observations=[
            _trigger_observed("trb", "before-insert", "NEW.b",
                              hex_value=["40000000", "41424344", "42000000"], length=4,
                              count=3,
                              note="s13 断言三行触发器内 HEX/OCTET_LENGTH(NEW.b)；s12 断言触发 3 次"),
            _trigger_observed("tra", "after-insert", "NEW.b",
                              hex_value=["40000000", "41424344", "42000000"], length=4,
                              count=3, note="s13 断言；s12 断言触发 3 次"),
            _trigger_observed("trbu", "before-update", "OLD.b", hex_value="41424344",
                              length=4, count=1,
                              note="s18 断言 HEX/OCTET_LENGTH(OLD.b)；s19 断言触发 1 次"),
        ])

    # fix-04 A04（分组三）：VARBINARY 侧分歧用例的目标步骤声明；BINARY 侧由分组二负责，本调用对其不生效。
    _apply_fix04_varbinary_conflict_targets(items, ctx)

    # fix-04 A04（分组二）：BINARY 侧分歧用例的目标步骤声明；VARBINARY 侧由分组三负责，本调用对其不生效。
    _apply_fix04_binary_conflict_targets(items, ctx)

    return items, seq


"""fix-04 A04（分组三）：把 A02 工作表里 VARBINARY 10 条分歧用例中「有独立判据」的命题
写成计划里可判定的 conflict_target 声明。

依据全部来自 reviews/fix-04/A/A02-basis.md：
  S1（sql/parse_tree_nodes.cc:326-356，AFTER 触发器对 NEW 赋值 → 1362，判定发生在 CREATE TRIGGER 解析期）
  S2（parse_tree_items.cc:410-450 / item.cc:8744-8826：解析期不检查生成列）
  S3（3105 不在触发器 SET NEW.g 路径上）
  S4（fill_record() 末尾先算一次、BEFORE 触发器之后按 write_set 重算）
  S5（AFTER 触发器在行写入之后执行）
  HDR（ER_TRG_CANT_CHANGE_ROW=1362）、M1/M2/M4（手册表述）、KB1a/KB2/KB3（手册补充依据）
判据一律不含触发器内读到的 NEW.g/OLD.g 具体字节（无独立判据）。

**VARBINARY 写入 2 字节时最终 HEX 就是 2 字节（KB1a：不补零、不裁剪），不得照抄 BINARY 的补零值；
本模块用 _stored(ctx, ...) 计算期望值并在 ctx.padded 为真时直接抛错。**
"""


def _cell_str(value):
    return {"t": "str", "v": value}


def _cell_int(value):
    return {"t": "int", "v": int(value)}


FIX04_VARBINARY_TARGET_NOTE = (
    "fix-04 A04（分组三）：目标步骤按 8.0.22 源码声明为 {outcome}（依据 {target_basis}）；"
    "手册侧方向相反，原 conflict_expect 原文保留，二者方向相反即分歧本身"
    "（执行器记 direction_divergence，知识状态保持分歧）。"
    "状态校验步骤只断言写后最终状态（依据 {state_basis}）。"
    "触发器内读到的 NEW.g/OLD.g 具体字节没有独立判据，不写进任何判据。"
    "原 no_criterion_reason 是 fix-03 口径（当时未声明目标步骤），其中"
    "「触发器内读到的值无独立判据」这一结论仍然成立。"
)

FIX04_VARBINARY_PENDING = (
    "P-in-trigger（触发器内读到的 NEW.g/OLD.g 具体字节）无独立判据，保持观察；"
    "P-fire（触发次数）在没有计数步骤的用例上不声明，保持观察。"
)


def _fix04_varbinary_specs(ctx):
    """VARBINARY 专用的声明表；ctx.padded 为真（BINARY）时必须抛错，防止补零值被照抄到 VARBINARY。"""
    if getattr(ctx, "package", None) != "T-type-varbinary" or getattr(ctx, "padded", False):
        raise RuntimeError("fix-04 A04 分组三的 conflict_target 声明只适用于 VARBINARY 包（不补零）")
    h2 = _stored(ctx, "4142")        # 写入 X'4142'（2 字节）后的 VARBINARY(4) 最终 HEX
    h4 = _stored(ctx, "41424344")    # 写入 X'41424344'（4 字节）后的最终 HEX
    u2 = _stored(ctx, "4344")        # UPDATE 成 X'4344'（2 字节）后的最终 HEX
    for value in (h2, u2):
        if len(value) != 4:
            raise RuntimeError(f"VARBINARY 2 字节写入的最终 HEX 必须是 2 字节，got {value!r}")

    two_col_h2 = [[_cell_str(h2), _cell_str(h2)]]
    four_col_h4 = [[_cell_str(h4), _cell_int(4), _cell_str(h4), _cell_int(4)]]
    four_col_u2 = [[_cell_str(u2), _cell_int(2), _cell_str(u2), _cell_int(2)]]
    once = [[_cell_int(1)]]

    gen_target_basis = ("S2（sql/parse_tree_items.cc:410-450 / sql/item.cc:8744-8826：解析期只检查 "
                        "OLD on INSERT / NEW on DELETE→1363 与列存在性 1054，没有生成列拒绝分支）+ "
                        "S3（3105 不在触发器 SET NEW.g 路径上）")
    gen_state_basis = ("M4（生成列的值由生成表达式决定）+ S4（sql/sql_base.cc:9846-9848 与 :9743-9745："
                       "BEFORE 触发器之后按 write_set 重算）+ KB1a（VARBINARY 插入不补齐、取回不裁剪）")
    assign_extra = ("；赋值类用例另引 S1（BEFORE 分支把 NEW.col 标为 trg_new_row_fake_var，解析期允许）"
                    "与 M2（SET NEW.col 需要 UPDATE 权限，root 满足）")

    return {
        # ---- .1077：AFTER INSERT 触发器里 SET NEW.b —— 目标被拒（1362）
        "1077": {
            "target": {
                "step": 2, "phase": "define", "outcome": "rejected", "errno": 1362,
                "sql_contains": "CREATE TRIGGER tr AFTER INSERT ON t FOR EACH ROW SET NEW.b",
                "state_checks": [
                    {"step": 3, "phase": "observe", "expected": {"rows": [[_cell_int(0)]]}},
                    {"step": 5, "phase": "read", "expected": {"rows": [[_cell_str(h2)]]}},
                ],
            },
            "requires": {3: [], 4: [1]},
            "independent": [3],
            "outcome": "rejected（errno=1362）",
            "target_basis": ("S1（sql/parse_tree_nodes.cc:350：AFTER 触发器里的 NEW 赋值 → "
                             "ER_TRG_CANT_CHANGE_ROW，判定发生在 CREATE TRIGGER 解析期）+ "
                             "HDR（ER_TRG_CANT_CHANGE_ROW = 1362）"),
            "state_basis": ("KB3（被拒的 CREATE TRIGGER 不产生 information_schema.TRIGGERS 记录；"
                            "S1 表明语句未执行）+ KB1a（普通 INSERT 写入 2 字节 X'4142'，"
                            "VARBINARY(4) 不补零，回读 HEX 为 2 字节）"),
            "plan_change": ("s03 requires [2]→[]（independent=True）、s04 requires [3]→[1]："
                            "与同包已验证用例 cas.T-type-varbinary.trg-assign-new-after-rejected.1902 同构，"
                            "使「触发器对象计数 0」「普通写入」「最终字节」在目标被拒后仍可执行"),
        },
        # ---- .1074：VIRTUAL 生成列 × BEFORE INSERT × 读 NEW.g
        "1074": {
            "target": {
                "step": 3, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW "
                                 "INSERT INTO log(tag, raw, h) VALUES ('gen-read', NEW.g"),
                "state_checks": [
                    {"step": 6, "phase": "read", "expected": {"rows": two_col_h2}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis,
            "state_basis": gen_state_basis + "（s06 为 SELECT HEX(b), HEX(g) FROM t，2 字节写入回读 2 字节）",
        },
        # ---- .1075：VIRTUAL 生成列 × BEFORE INSERT × 赋值 NEW.g
        "1075": {
            "target": {
                "step": 3, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW BEGIN "
                                 "SET NEW.g = X'51525354'"),
                "state_checks": [
                    {"step": 6, "phase": "read", "expected": {"rows": two_col_h2}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis + assign_extra,
            "state_basis": (gen_state_basis + "（S4d：SET NEW.g 把 g 标进 write_set ⇒ 触发器之后被生成表达式"
                            "重算覆盖，写后 g 仍等于 b）"),
        },
        # ---- .1903：STORED 生成列 × BEFORE INSERT × 读 NEW.b/NEW.g
        "1903": {
            "target": {
                "step": 3, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW "
                                 "INSERT INTO log(tag, o_raw, o_h, n_raw, n_h) "
                                 "VALUES ('gen-read-stored'"),
                "state_checks": [
                    {"step": 6, "phase": "read", "expected": {"rows": four_col_h4}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis,
            "state_basis": gen_state_basis + "（复用 s06 已有的独立断言：4 字节写入回读 4 字节）",
        },
        # ---- .1904：STORED 生成列 × BEFORE INSERT × 赋值 NEW.g
        "1904": {
            "target": {
                "step": 3, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW BEGIN "
                                 "SET NEW.g = X'51525354'"),
                "state_checks": [
                    {"step": 6, "phase": "read", "expected": {"rows": four_col_h4}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis + assign_extra,
            "state_basis": (gen_state_basis + "（S4d：赋值被触发器之后的重算覆盖，写后 g 仍等于 b；"
                            "复用 s06 已有的独立断言）"),
        },
        # ---- .1905 / .1906：VIRTUAL / STORED × BEFORE UPDATE × 读 OLD.b/OLD.g
        "1905": {
            "target": {
                "step": 4, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW "
                                 "INSERT INTO log(tag, o_raw, o_h, n_raw, n_h) "
                                 "VALUES ('gen-old'"),
                "state_checks": [
                    {"step": 7, "phase": "read", "expected": {"rows": four_col_u2}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis,
            "state_basis": (gen_state_basis + "（UPDATE 成 2 字节 X'4344' 后回读 2 字节；"
                            "复用 s07 已有的独立断言）"),
        },
        "1906": {
            "target": {
                "step": 4, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW "
                                 "INSERT INTO log(tag, o_raw, o_h, n_raw, n_h) "
                                 "VALUES ('gen-old'"),
                "state_checks": [
                    {"step": 7, "phase": "read", "expected": {"rows": four_col_u2}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis,
            "state_basis": (gen_state_basis + "（g 为 STORED：UPDATE 后按生成表达式重算并存储；"
                            "复用 s07 已有的独立断言）"),
        },
        # ---- .1993：STORED × AFTER INSERT × 读 NEW.g
        "1993": {
            "target": {
                "step": 3, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr AFTER INSERT ON t FOR EACH ROW "
                                 "INSERT INTO log(tag, raw, h, n) "
                                 "VALUES ('gen-after-insert'"),
                "state_checks": [
                    {"step": 6, "phase": "read", "expected": {"rows": once}},
                    {"step": 7, "phase": "read", "expected": {"rows": four_col_h4}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis + "；S5（sql/sql_insert.cc:2166-2169：AFTER 触发器在行写入之后执行）",
            "state_basis": (gen_state_basis + "；s06 触发次数 1 次依据 KB2（FOR EACH ROW 触发器体对受影响的"
                            "每一行执行一次，本例为单行 INSERT）；s07 复用已有独立断言"),
        },
        # ---- .1994：STORED × BEFORE UPDATE × 读 NEW.g
        "1994": {
            "target": {
                "step": 4, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW "
                                 "INSERT INTO log(tag, raw, h, n) "
                                 "VALUES ('gen-before-update-new'"),
                "state_checks": [
                    {"step": 7, "phase": "read", "expected": {"rows": once}},
                    {"step": 8, "phase": "read", "expected": {"rows": four_col_u2}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis,
            "state_basis": (gen_state_basis + "；s07 触发次数 1 次依据 KB2（单行 UPDATE）；"
                            "s08 复用已有独立断言"),
        },
        # ---- .1995：STORED × BEFORE DELETE × 读 OLD.g
        "1995": {
            "target": {
                "step": 4, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE DELETE ON t FOR EACH ROW "
                                 "INSERT INTO log(tag, raw, h, n) "
                                 "VALUES ('gen-before-delete-old'"),
                "state_checks": [
                    {"step": 7, "phase": "read", "expected": {"rows": once}},
                    {"step": 8, "phase": "read", "expected": {"rows": [[_cell_int(0)]]}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis,
            "state_basis": ("s07 触发次数 1 次依据 KB2（单行 DELETE）；s08 表内 0 行复用已有独立断言"
                            "（M4 + S4：触发器只读 OLD.g，不改变删除结果）"),
        },
    }


def _apply_fix04_varbinary_conflict_targets(items, ctx):
    """把声明表落到 VARBINARY 包的分歧用例上；只影响 ctx.package == "T-type-varbinary"。

    展开期自检（不满足直接抛错，不允许生成「声明与步骤错位」的计划）：
      - 目标步骤存在、phase 与计划一致、sql_contains 锚点命中；
      - state_checks 步骤存在、phase 与计划一致，且不是 reset/session/cleanup；
      - 目标与状态校验步骤不得指向被跳过的依赖（声明写在 requires 改动之后）。
    """
    if getattr(ctx, "package", None) != "T-type-varbinary":
        return
    specs = _fix04_varbinary_specs(ctx)
    applied = []
    for item in items:
        case = item["case"]
        if case.get("expect") != "conflict":
            continue
        seq = case["case_id"].rsplit(".", 1)[-1]
        spec = specs.get(seq)
        if spec is None:
            continue
        steps = case["steps"]
        for step_no, requires in (spec.get("requires") or {}).items():
            steps[step_no - 1]["requires"] = list(requires)
        for step_no in (spec.get("independent") or []):
            steps[step_no - 1]["independent"] = True
        target = spec["target"]
        index = target["step"] - 1
        if not 0 <= index < len(steps):
            raise RuntimeError(f"{case['case_id']}: 目标步骤 s{target['step']:02d} 不在计划步骤范围内")
        sql = steps[index].get("sql") or ""
        if target["sql_contains"] not in sql:
            raise RuntimeError(f"{case['case_id']}: sql_contains 锚点不在目标步骤 SQL 中："
                               f"{target['sql_contains']!r}")
        if steps[index].get("phase") != target["phase"]:
            raise RuntimeError(f"{case['case_id']}: 目标步骤 phase={steps[index].get('phase')!r} "
                               f"与声明 {target['phase']!r} 不符")
        for check in target.get("state_checks") or []:
            cindex = check["step"] - 1
            if not 0 <= cindex < len(steps):
                raise RuntimeError(f"{case['case_id']}: state_checks 步骤 "
                                   f"s{check['step']:02d} 不在计划步骤范围内")
            phase = steps[cindex].get("phase")
            if phase != check["phase"]:
                raise RuntimeError(f"{case['case_id']}: state_checks s{check['step']:02d} "
                                   f"phase={phase!r} 与声明 {check['phase']!r} 不符")
            if phase in ("reset", "session", "cleanup"):
                raise RuntimeError(f"{case['case_id']}: state_checks 不得指向 {phase} 步骤")
        case["conflict_target"] = target
        note = FIX04_VARBINARY_TARGET_NOTE.format(outcome=spec["outcome"],
                                                  target_basis=spec["target_basis"],
                                                  state_basis=spec["state_basis"])
        extra = ""
        if spec.get("plan_change"):
            extra = " 计划改动：" + spec["plan_change"] + "。"
        pending = " 待裁/观察：" + FIX04_VARBINARY_PENDING
        base_note = (case.get("notes") or "").strip()
        case["notes"] = (base_note + "；" if base_note else "") + note + extra + pending
        base_basis = (case.get("conflict_basis") or "").strip()
        case["conflict_basis"] = (base_basis + "；" if base_basis else "") + note + extra
        applied.append(case["case_id"])
    missing = sorted(set(specs) - {cid.rsplit(".", 1)[-1] for cid in applied})
    if missing:
        raise RuntimeError("fix-04 A04（分组三）：以下 VARBINARY 分歧用例未在计划中找到："
                           + ", ".join(missing))


# -*- coding: utf-8 -*-
"""fix-04 A04（分组二）：把 A02 工作表里 T-type-binary 10 条分歧用例中「有独立判据」的命题
写成计划里可判定的 conflict_target 声明。

依据全部来自 reviews/fix-04/A/A02-basis.md（8.0.22 源码/头文件优先于在线手册）：
  S1（sql/parse_tree_nodes.cc:326-356：AFTER 触发器里的 NEW 赋值 → ER_TRG_CANT_CHANGE_ROW，
      判定发生在 CREATE TRIGGER 解析期）
  S2（sql/parse_tree_items.cc:410-450 / sql/item.cc:8744-8826：解析期不检查生成列）
  S3（3105 不在触发器 SET NEW.g 路径上）
  S4（sql/sql_base.cc:9846-9848 与 :9743-9745：fill_record() 末尾先算一次、BEFORE 触发器之后按
      write_set 重算；S4d：SET NEW.g 把 g 标进 write_set ⇒ 赋值被重算覆盖）
  S5（sql/sql_insert.cc:2166-2169：AFTER 触发器在行写入之后执行）
  HDR（ER_TRG_CANT_CHANGE_ROW = 1362）
  M1/M2/M4（手册表述）、KB1b（BINARY 写入右补 0x00 到声明长度）、KB2（FOR EACH ROW 每行触发一次）、
  KB3（被拒的 CREATE TRIGGER 不产生 information_schema.TRIGGERS 记录）、KB4（生成列的值由生成表达式决定）

判据一律不含触发器内读到的 NEW.g/OLD.g 具体字节（无独立判据，硬性规则）。

**BINARY(4) 写入 2 字节时最终 HEX 必须是右补 0x00 的 4 字节（41420000 / 43440000），
不得写成未补零的值；本模块在展开期自检，ctx.padded 为假时直接抛错。**
"""


def _b_cell_str(value):
    return {"t": "str", "v": value}


def _b_cell_int(value):
    return {"t": "int", "v": int(value)}


FIX04_BINARY_TARGET_NOTE = (
    "fix-04 A04（分组二）：目标步骤按 8.0.22 源码声明为 {outcome}（依据 {target_basis}）；"
    "手册侧方向相反，原 conflict_expect 原文保留，二者方向相反即分歧本身"
    "（执行器记 direction_divergence，知识状态保持分歧）。"
    "状态校验步骤只断言写后最终列值与触发次数（依据 {state_basis}），"
    "不含触发器内读到的 NEW.g/OLD.g 具体字节。"
    "原 no_criterion_reason 是 fix-03 口径（当时未声明目标步骤），"
    "其中「触发器内读到的值无独立判据」这一结论仍然成立。"
)

FIX04_BINARY_PENDING = (
    "待裁/观察：P-in-trigger（触发器内读到的 NEW.g/OLD.g 具体字节）无独立判据，保持观察；"
    "P-final 中的「表内 0 行」在 .1995 上缺依据编号（A02-basis 的 KB3 是 TRIGGERS 记录语义，"
    "不是 DELETE 语义），因此不写进状态校验，该步骤既有的独立断言保持原样。"
)


def _fix04_binary_specs(ctx):
    """BINARY 专用的声明表；ctx.padded 为假（VARBINARY）时必须抛错，防止补零值被照抄到 VARBINARY。"""
    if getattr(ctx, "package", None) != "T-type-binary" or not getattr(ctx, "padded", False):
        raise RuntimeError("fix-04 A04 分组二的 conflict_target 声明只适用于 BINARY 包（右补 0x00）")
    h2 = _stored(ctx, "4142")        # 写入 X'4142'（2 字节）后的 BINARY(4) 最终 HEX
    h4 = _stored(ctx, "41424344")    # 写入 X'41424344'（4 字节）后的最终 HEX
    u2 = _stored(ctx, "4344")        # UPDATE 成 X'4344'（2 字节）后的最终 HEX
    for value in (h2, u2):
        if len(value) != 8 or not value.endswith("00"):
            raise RuntimeError(f"BINARY(4) 写入 2 字节的最终 HEX 必须是右补 0x00 的 4 字节，got {value!r}")
    if h4 != "41424344":
        raise RuntimeError(f"BINARY(4) 写入等长 4 字节应原样保存，got {h4!r}")

    two_col_h2 = [[_b_cell_str(h2), _b_cell_str(h2)]]
    four_col_h4 = [[_b_cell_str(h4), _b_cell_int(4), _b_cell_str(h4), _b_cell_int(4)]]
    four_col_u2 = [[_b_cell_str(u2), _b_cell_int(4), _b_cell_str(u2), _b_cell_int(4)]]
    once = [[_b_cell_int(1)]]
    once_rows = {"rows_count": 1}

    gen_target_basis = ("S2（sql/parse_tree_items.cc:410-450 / sql/item.cc:8744-8826：解析期只检查 "
                        "OLD on INSERT / NEW on DELETE→1363 与列存在性 1054，没有生成列拒绝分支）+ "
                        "S3（3105 不在触发器 SET NEW.g 路径上）")
    gen_state_basis = ("M4/KB4（生成列的值由生成表达式决定，g AS (b)）+ "
                       "S4（sql/sql_base.cc:9846-9848 与 :9743-9745：写后按 write_set 重算）+ "
                       "KB1b（BINARY 值存储时右补 0x00 到声明长度、取回不裁剪）")
    fire_basis = ("KB2（FOR EACH ROW 触发器体对受影响的每一行执行一次；本例为单行 DML ⇒ 日志 1 行）")
    assign_extra = ("；赋值类用例另引 S1（BEFORE 分支把 NEW.col 标为 trg_new_row_fake_var，解析期允许）"
                    "与 S4d（SET NEW.g 把 g 标进 write_set ⇒ 触发器之后被生成表达式重算覆盖）")

    return {
        # ---- .1076：AFTER INSERT 触发器里 SET NEW.b —— 目标被拒（1362）
        "1076": {
            "target": {
                "step": 2, "phase": "define", "outcome": "rejected", "errno": 1362,
                "sql_contains": "CREATE TRIGGER tr AFTER INSERT ON t FOR EACH ROW SET NEW.b",
                "state_checks": [
                    {"step": 3, "phase": "observe", "expected": {"rows": [[_b_cell_int(0)]]}},
                    {"step": 5, "phase": "read", "expected": {"rows": [[_b_cell_str(h2)]]}},
                ],
            },
            "requires": {3: [], 4: [1]},
            "independent": [3],
            "outcome": "rejected（errno=1362）",
            "target_basis": ("S1（sql/parse_tree_nodes.cc:350：AFTER 触发器里的 NEW 赋值 → "
                             "ER_TRG_CANT_CHANGE_ROW，判定发生在 CREATE TRIGGER 解析期，"
                             "错误出现在 CREATE TRIGGER 语句本身而不是触发时）+ "
                             "HDR（ER_TRG_CANT_CHANGE_ROW = 1362）"),
            "state_basis": ("KB3（被拒的 CREATE TRIGGER 不产生 information_schema.TRIGGERS 记录；"
                            "S1 表明语句未执行）+ KB1b（触发器不存在，普通 INSERT 写入 2 字节 X'4142'，"
                            f"BINARY(4) 右补 0x00，回读 HEX 为 {h2}）"),
            "plan_change": ("s03 requires [2]→[]（independent=True）、s04 requires [3]→[1]："
                            "与同包已验证用例 cas.T-type-binary.trg-assign-new-after-rejected.1902 同构，"
                            "使「触发器对象计数 0」「普通写入」「最终字节」在目标被拒后仍可执行"),
        },
        # ---- .1073：VIRTUAL 生成列 × BEFORE INSERT × 读 NEW.g
        "1073": {
            "target": {
                "step": 3, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW "
                                 "INSERT INTO log(tag, raw, h) VALUES ('gen-read', NEW.g"),
                "state_checks": [
                    {"step": 5, "phase": "read", "expected": dict(once_rows)},
                    {"step": 6, "phase": "read", "expected": {"rows": two_col_h2}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis,
            "state_basis": (gen_state_basis + f"（s06 为 SELECT HEX(b), HEX(g) FROM t：写入 2 字节 X'4142' "
                            f"后 b 与 g 的最终 HEX 均为 {h2}）；s05 只断言日志行数（{fire_basis}），"
                            "不断言触发器内读到的字节"),
        },
        # ---- .1074：VIRTUAL 生成列 × BEFORE INSERT × 赋值 NEW.g
        "1074": {
            "target": {
                "step": 3, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW BEGIN "
                                 "SET NEW.g = X'51525354'"),
                "state_checks": [
                    {"step": 5, "phase": "read", "expected": dict(once_rows)},
                    {"step": 6, "phase": "read", "expected": {"rows": two_col_h2}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis + assign_extra,
            "state_basis": (gen_state_basis + "（S4d：赋值 X'51525354' 被触发器之后的重算覆盖，"
                            f"写后 g 仍等于 b，即 {h2}）；s05 只断言日志行数（{fire_basis}）"),
        },
        # ---- .1903：STORED 生成列 × BEFORE INSERT × 读 NEW.b/NEW.g
        "1903": {
            "target": {
                "step": 3, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW "
                                 "INSERT INTO log(tag, o_raw, o_h, n_raw, n_h) "
                                 "VALUES ('gen-read-stored'"),
                "state_checks": [
                    {"step": 5, "phase": "read", "expected": dict(once_rows)},
                    {"step": 6, "phase": "read", "expected": {"rows": four_col_h4}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis,
            "state_basis": (gen_state_basis + f"（写入等长 4 字节 X'41424344'，回读 HEX {h4}、长度 4；"
                            "复用 s06 已有的独立断言）；s05 只断言日志行数（" + fire_basis + "）"),
        },
        # ---- .1904：STORED 生成列 × BEFORE INSERT × 赋值 NEW.g
        "1904": {
            "target": {
                "step": 3, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW BEGIN "
                                 "SET NEW.g = X'51525354'"),
                "state_checks": [
                    {"step": 5, "phase": "read", "expected": dict(once_rows)},
                    {"step": 6, "phase": "read", "expected": {"rows": four_col_h4}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis + assign_extra,
            "state_basis": (gen_state_basis + "（S4d：赋值被触发器之后的重算覆盖，写后 g 仍等于 b；"
                            "复用 s06 已有的独立断言）；s05 只断言日志行数（" + fire_basis + "）"),
        },
        # ---- .1905 / .1906：VIRTUAL / STORED × BEFORE UPDATE × 读 OLD.b/OLD.g
        "1905": {
            "target": {
                "step": 4, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW "
                                 "INSERT INTO log(tag, o_raw, o_h, n_raw, n_h) "
                                 "VALUES ('gen-old'"),
                "state_checks": [
                    {"step": 6, "phase": "read", "expected": dict(once_rows)},
                    {"step": 7, "phase": "read", "expected": {"rows": four_col_u2}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis,
            "state_basis": (gen_state_basis + f"（UPDATE 成 2 字节 X'4344' 后 b 与 g 的最终 HEX 均为 {u2}、"
                            "长度 4；复用 s07 已有的独立断言）；s06 只断言日志行数（" + fire_basis + "）"),
        },
        "1906": {
            "target": {
                "step": 4, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW "
                                 "INSERT INTO log(tag, o_raw, o_h, n_raw, n_h) "
                                 "VALUES ('gen-old'"),
                "state_checks": [
                    {"step": 6, "phase": "read", "expected": dict(once_rows)},
                    {"step": 7, "phase": "read", "expected": {"rows": four_col_u2}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis,
            "state_basis": (gen_state_basis + "（g 为 STORED：UPDATE 后按生成表达式重算并存储；"
                            f"最终 HEX {u2}、长度 4；复用 s07 已有的独立断言）；"
                            "s06 只断言日志行数（" + fire_basis + "）"),
        },
        # ---- .1993：STORED × AFTER INSERT × 读 NEW.g
        "1993": {
            "target": {
                "step": 3, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr AFTER INSERT ON t FOR EACH ROW "
                                 "INSERT INTO log(tag, raw, h, n) "
                                 "VALUES ('gen-after-insert'"),
                "state_checks": [
                    {"step": 6, "phase": "read", "expected": {"rows": once}},
                    {"step": 7, "phase": "read", "expected": {"rows": four_col_h4}},
                ],
            },
            "outcome": "success",
            "target_basis": (gen_target_basis + "；S5（sql/sql_insert.cc:2166-2169："
                             "AFTER 触发器在行写入之后执行，触发器体只读不写 t）"),
            "state_basis": (gen_state_basis + f"（s07 写后最终列值 {h4}/4；复用已有独立断言）；"
                            "s06 触发次数 1 次依据 " + fire_basis),
        },
        # ---- .1994：STORED × BEFORE UPDATE × 读 NEW.g
        "1994": {
            "target": {
                "step": 4, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW "
                                 "INSERT INTO log(tag, raw, h, n) "
                                 "VALUES ('gen-before-update-new'"),
                "state_checks": [
                    {"step": 7, "phase": "read", "expected": {"rows": once}},
                    {"step": 8, "phase": "read", "expected": {"rows": four_col_u2}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis,
            "state_basis": (gen_state_basis + f"（s08 写后最终列值 {u2}/4；复用已有独立断言）；"
                            "s07 触发次数 1 次依据 " + fire_basis),
        },
        # ---- .1995：STORED × BEFORE DELETE × 读 OLD.g
        # 只声明 s07（触发次数，KB2）；s08「表内 0 行」缺依据编号，不写进 state_checks。
        "1995": {
            "target": {
                "step": 4, "phase": "define", "outcome": "success",
                "sql_contains": ("CREATE TRIGGER tr BEFORE DELETE ON t FOR EACH ROW "
                                 "INSERT INTO log(tag, raw, h, n) "
                                 "VALUES ('gen-before-delete-old'"),
                "state_checks": [
                    {"step": 7, "phase": "read", "expected": {"rows": once}},
                ],
            },
            "outcome": "success",
            "target_basis": gen_target_basis,
            "state_basis": ("s07 触发次数 1 次依据 " + fire_basis + "；"
                            "s08「DELETE 之后表内 0 行」在 A02-basis 中没有对应依据编号"
                            "（KB3 是 TRIGGERS 记录语义，不是 DELETE 语义），因此不写进状态校验，"
                            "该步骤既有的独立断言保持原样、不受影响"),
        },
    }


def _apply_fix04_binary_conflict_targets(items, ctx):
    """把声明表落到 BINARY 包的分歧用例上；只影响 ctx.package == "T-type-binary"。

    展开期自检（不满足直接抛错，不允许生成「声明与步骤错位」的计划）：
      - 目标步骤存在、phase 与计划一致、sql_contains 锚点命中；
      - state_checks 步骤存在、phase 与计划一致，且不是 reset/session/cleanup，也不等于目标步骤；
      - requires 改动写在自检之前，保证声明指向的步骤确实会被执行。
    """
    if getattr(ctx, "package", None) != "T-type-binary":
        return
    specs = _fix04_binary_specs(ctx)
    applied = []
    for item in items:
        case = item["case"]
        if case.get("expect") != "conflict":
            continue
        seq = case["case_id"].rsplit(".", 1)[-1]
        spec = specs.get(seq)
        if spec is None:
            continue
        steps = case["steps"]
        for step_no, requires in (spec.get("requires") or {}).items():
            steps[step_no - 1]["requires"] = list(requires)
        for step_no in (spec.get("independent") or []):
            steps[step_no - 1]["independent"] = True
        target = spec["target"]
        index = target["step"] - 1
        if not 0 <= index < len(steps):
            raise RuntimeError(f"{case['case_id']}: 目标步骤 s{target['step']:02d} 不在计划步骤范围内")
        sql = steps[index].get("sql") or ""
        if target["sql_contains"] not in sql:
            raise RuntimeError(f"{case['case_id']}: sql_contains 锚点不在目标步骤 SQL 中："
                               f"{target['sql_contains']!r}")
        if steps[index].get("phase") != target["phase"]:
            raise RuntimeError(f"{case['case_id']}: 目标步骤 phase={steps[index].get('phase')!r} "
                               f"与声明 {target['phase']!r} 不符")
        if steps[index].get("phase") in ("reset", "session", "cleanup"):
            raise RuntimeError(f"{case['case_id']}: 目标步骤不得指向 {steps[index].get('phase')} 步骤")
        for check in target.get("state_checks") or []:
            cindex = check["step"] - 1
            if not 0 <= cindex < len(steps):
                raise RuntimeError(f"{case['case_id']}: state_checks 步骤 "
                                   f"s{check['step']:02d} 不在计划步骤范围内")
            if check["step"] == target["step"]:
                raise RuntimeError(f"{case['case_id']}: state_checks 不得指向目标步骤本身")
            phase = steps[cindex].get("phase")
            if phase != check["phase"]:
                raise RuntimeError(f"{case['case_id']}: state_checks s{check['step']:02d} "
                                   f"phase={phase!r} 与声明 {check['phase']!r} 不符")
            if phase in ("reset", "session", "cleanup"):
                raise RuntimeError(f"{case['case_id']}: state_checks 不得指向 {phase} 步骤")
        case["conflict_target"] = target
        note = FIX04_BINARY_TARGET_NOTE.format(outcome=spec["outcome"],
                                               target_basis=spec["target_basis"],
                                               state_basis=spec["state_basis"])
        extra = ""
        if spec.get("plan_change"):
            extra = " 计划改动：" + spec["plan_change"] + "。"
        pending = " 待裁/观察：" + FIX04_BINARY_PENDING
        base_note = (case.get("notes") or "").strip()
        case["notes"] = (base_note + "；" if base_note else "") + note + extra + pending
        base_basis = (case.get("conflict_basis") or "").strip()
        case["conflict_basis"] = (base_basis + "；" if base_basis else "") + note + extra
        applied.append(case["case_id"])
    missing = sorted(set(specs) - {cid.rsplit(".", 1)[-1] for cid in applied})
    if missing:
        raise RuntimeError("fix-04 A04（分组二）：以下 BINARY 分歧用例未在计划中找到："
                           + ", ".join(missing))
