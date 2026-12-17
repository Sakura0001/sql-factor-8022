"""深度模块 2：写入与比较。

覆盖：严格/非严格模式下短值、等长、超长的写入与回读（写前状态、HEX、OCTET_LENGTH、IS NULL、
错误或告警、被拒绝后的行状态）；UPDATE 改短/改长/改 NULL 与超长被拒；DELETE（按主键、按 IS NULL、
按字节相等）；多行写入中一行超长时整条语句的成败与表状态；比较、排序、唯一键重复、NULL 各自独立成例。

判据来源（只取手册或可由手册规则推导的结论，不从实测反填）：
- 13.3.3 The BINARY and VARBINARY Types：BINARY 存储时右补 0x00 到 M 字节、读回不删尾随字节；
  VARBINARY 不补齐也不删字节；比较与排序基于字节数值，全部字节都参与比较（含 ORDER BY、DISTINCT）；
  未启用严格模式时超长值被截断并产生告警，启用严格模式则报错且不插入；
  唯一索引下仅尾随填充字节不同的值会报重复键错误。
- 7.1.11 Server SQL Modes：严格模式下事务表（InnoDB）的数据变更语句遇到无效值报错，
  语句被中止并回滚。
- Working with NULL Values：ORDER BY ... ASC 时 NULL 在最前、DESC 时在最后；不能用 = 之类算术比较
  运算符判断 NULL。
- CREATE INDEX：A UNIQUE index permits multiple NULL values（仅作为未覆盖组合登记，本模块未断言）。
手册未覆盖、无法独立推导的比较细节（列值与不同长度二进制串或与字符串字面量的比较）一律
expected=None、expect="either"，只记录观察。

fix-03 批次二（任务 10）补充约定：
- 每个用例补上**实际用到**的原子因子（atoms）、主体绑定因子（subject_atoms）与字节事实（resolved）；
- 单输入用例的输入维度挂在用例级；多输入用例把每个输入单独绑定（extra_bindings，role=input），
  用例级不填输入维度，避免拼出伪组合；输入绑定的 steps 只列该字面量在 SQL 中出现的步骤；
- `row-shape` 只在目标语句是 INSERT/UPDATE/DELETE 时填写；目标为 DDL / SELECT / 元数据查询时不填；
- 唯一索引用例另加一条 index 绑定（operation=index-ddl），把「唯一约束」与列本身分开；
- 观察用例（expect="either"）的 resolved 只填手册可推导的字节事实，比较结果不写入 resolved。
"""
from __future__ import annotations

from tools.type_specs.binary_deep_base import step

PAD_BASIS = ("手册 13.3.3：BINARY 值存储时右补 0x00 到指定长度、读回不删尾随字节；"
             "VARBINARY 不补齐也不删字节")
BYTE_BASIS = "手册 13.3.3：BINARY/VARBINARY 无字符集，比较与排序基于字节的数值，全部字节都参与比较"
STRICT_BASIS = ("手册 7.1.11：严格模式下事务表的数据变更语句遇到无效值报错，语句被中止并回滚；"
                "手册 13.3.3：严格模式下超长值报错且不插入")
LOOSE_BASIS = "手册 13.3.3：未启用严格模式时，超出列最大长度的值被截断以适应列并产生告警"
NULL_SORT_BASIS = "手册 Working with NULL Values：ORDER BY ... ASC 时 NULL 在最前、DESC 时在最后"
NULL_CMP_BASIS = ("手册 Working with NULL Values：不能用 = 等算术比较运算符判断 NULL，"
                  "须用 IS NULL；<=> 为 NULL 安全比较")
DUP_BASIS = ("手册 13.3.3：唯一索引下，仅尾随填充字节不同的值会报重复键错误；"
             "字节完全相同的值必然重复")
PRE_BASIS = "写前基线：表内状态"

READ_ID = "SELECT id, HEX(b), OCTET_LENGTH(b), b IS NULL FROM t ORDER BY id"
COUNT = "SELECT COUNT(*) FROM t"

# --------------------------------------------------------------------------- 批次二新增辅助
# 本模块新增用例的编号区段（fix-03 批次二 · 任务 17 / 18）。
# **不消费 ctx.extra_seq() 的共享计数器**：write 模块排在 trigger / index 之前，
# 用共享计数器会把已登记的 1901–1915 整体后移。
NEW_SEQ_BASE = 1970
N_LEVELS = ("n0", "n1", "n2", "n3", "n4", "n5", "n8", "n255", "n65535")


def _n_level(n):
    return f"n{n}" if f"n{n}" in N_LEVELS else "other"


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


def _case_atoms(decl, operation, table_context, value_type=None, n=None, relation=None,
                zero_pos=None, row_shape=None, charset=None):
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


def _subject(role="storage-column", decl="m4", table_context="with-other-column"):
    return {"object-role": role, "decl-length": decl, "table-context": table_context}


def _input_binding(slug, sql_literal, value_type, n, relation, zero_pos, steps, note=""):
    atoms = {"object-role": "input-literal", "input-value-type": value_type,
             "length-relation": relation, "zero-byte-position": zero_pos}
    if n is not None:
        atoms["input-length"] = _n_level(n)
    return {"alias": None, "entity_kind": "literal", "entity_ref": sql_literal, "role": "input",
            "slug": slug, "steps": list(steps), "decl": sql_literal, "note": note, "atoms": atoms}


def _index_binding(slug="uk-b", ref="t.uk_b", decl="UNIQUE KEY uk_b (b)", note=""):
    return {"alias": None, "entity_kind": "index", "entity_ref": ref, "role": "context",
            "slug": slug, "steps": ["s01"], "decl": decl,
            "note": note or "唯一索引约束：与已有行存储字节相同的值报重复键错误",
            "atoms": {"operation": "index-ddl"}}


def build(ctx, kit, start):
    items = []
    seq = start
    T = ctx.name
    D = "deep-write"
    pad = ctx.padded
    decl = ctx.decl(4)                      # BINARY(4) / VARBINARY(4)
    short_hex, short_len = ("41420000", 4) if pad else ("4142", 2)   # 写入 'AB' 的回读
    one_hex, one_len = ("41000000", 4) if pad else ("41", 1)         # 写入 'A' 的回读
    pad_note = "右补 0x00 到 4 字节" if pad else "按字节保存不补齐"
    dup_lit = "X'41000000'" if pad else "X'41'"
    # dup_lit 的输入维度：BINARY 侧是 4 字节、零字节在末尾；VARBINARY 侧是 1 字节、无零字节
    dup_type, dup_n, dup_rel, dup_zero = (
        ("trailing-zero", 4, "exact", "trailing") if pad else ("hex-literal", 1, "shorter", "none"))

    DDL = f"CREATE TABLE t (id INT PRIMARY KEY, b {decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC"
    DDL_UK = (f"CREATE TABLE t (id INT PRIMARY KEY, b {decl}, UNIQUE KEY uk_b (b)) "
              f"ENGINE=InnoDB ROW_FORMAT=DYNAMIC")
    DDL_BASIS = f"手册 13.3.3：{decl} 的长度以字节计，M=4"

    def row(rid, hexv, length, isnull):
        return [kit.intcell(rid),
                kit.nullcell() if hexv is None else kit.strcell(hexv),
                kit.nullcell() if length is None else kit.intcell(length),
                kit.intcell(isnull)]

    def rows(*rs):
        return {"rows": list(rs)}

    def count(n):
        return {"rows": [[kit.intcell(n)]]}

    def add(slug, steps, statement, **kw):
        nonlocal seq
        items.append(ctx.case(kit, seq, D, slug, steps, statement=statement, **kw))
        seq += 1

    # ------------------------------------------------------------------ 写入：严格模式
    def write_short_and_exact(mode_word):
        return [
            step(kit, DDL, {}, "define", basis=DDL_BASIS),
            step(kit, READ_ID, rows(), "read", basis=PRE_BASIS + "为空"),
            step(kit, "INSERT INTO t VALUES (1, 'AB')", {"affected": 1}, "write",
                 basis="单行 INSERT 影响 1 行"),
            step(kit, READ_ID, rows(row(1, short_hex, short_len, 0)), "read", basis=PAD_BASIS),
            step(kit, "INSERT INTO t VALUES (2, X'41424344')", {"affected": 1}, "write",
                 basis="单行 INSERT 影响 1 行"),
            step(kit, READ_ID, rows(row(1, short_hex, short_len, 0), row(2, "41424344", 4, 0)), "read",
                 basis="等长值原样保存：HEX 41424344、OCTET_LENGTH 4、IS NULL 0"),
        ], (f"{mode_word}下向 {decl} 写入短值 'AB' 与等长值 X'41424344'：写前表为空；"
            f"短值回读 HEX {short_hex}、OCTET_LENGTH {short_len}、IS NULL 0（{pad_note}），"
            f"等长值回读 HEX 41424344、OCTET_LENGTH 4、IS NULL 0。")

    def short_exact_kw():
        return {
            "atoms": _case_atoms("m4", "insert", "with-other-column", row_shape="single-row"),
            "subject_atoms": _subject(),
            "extra_bindings": [
                _input_binding("input-short", "'AB'", "letters", 2, "shorter", "none", ["s03"]),
                _input_binding("input-exact", "X'41424344'", "hex-literal", 4, "exact", "none",
                               ["s05"]),
            ],
            "resolved": _resolved(
                decl, 4, _facts("'AB'", "4142", 2, short_hex, short_len, False),
                additional=[_facts("X'41424344'", "41424344", 4, "41424344", 4, False)],
                note="主输入为短值 'AB'；等长值 X'41424344' 为第二个输入，两条 INSERT 各写一行"),
        }

    steps, statement = write_short_and_exact("严格模式")
    add("write-short-and-exact-strict", steps, statement, mode="strict", **short_exact_kw())

    add("write-overlong-strict", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, READ_ID, rows(), "read", basis=PRE_BASIS + "为空"),
        step(kit, "INSERT INTO t VALUES (1, 'ABCDE')", {"error_class": "data_too_long"}, "write",
             basis=STRICT_BASIS),
        step(kit, COUNT, count(0), "read",
             basis="被拒绝的写入不产生行", independent=True),
        step(kit, READ_ID, rows(), "read",
             basis="拒绝后表内仍为空，无残留行", independent=True),
    ], f"严格模式下向 {decl} 写入 5 字节的 'ABCDE' 被拒绝（数据过长错误），拒绝后表内仍为 0 行。",
        expect="reject", reject_step=3, mode="strict",
        atoms=_case_atoms("m4", "insert", "with-other-column", value_type="letters", n=5,
                          relation="overlong", zero_pos="none", row_shape="single-row"),
        subject_atoms=_subject(),
        resolved=_resolved(decl, 4, _facts("'ABCDE'", "4142434445", 5, None, None, None),
                           note="严格模式超长被拒绝，不产生存储值"))

    steps, statement = write_short_and_exact("非严格模式")
    add("write-short-and-exact-loose", steps, statement, mode="loose", **short_exact_kw())

    add("write-overlong-loose", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, READ_ID, rows(), "read", basis=PRE_BASIS + "为空"),
        step(kit, "INSERT INTO t VALUES (1, 'ABCDE')",
             {"affected": 1, "warning_subset": [1265]}, "write", basis=LOOSE_BASIS),
        step(kit, READ_ID, rows(row(1, "41424344", 4, 0)), "read",
             basis="截断到前 4 字节后保存：HEX 41424344、OCTET_LENGTH 4、IS NULL 0"),
    ], f"非严格模式下向 {decl} 写入 5 字节的 'ABCDE' 产生数据截断告警并存为前 4 字节："
       f"回读 HEX 41424344、OCTET_LENGTH 4、IS NULL 0。",
        mode="loose",
        atoms=_case_atoms("m4", "insert", "with-other-column", value_type="letters", n=5,
                          relation="overlong", zero_pos="none", row_shape="single-row"),
        subject_atoms=_subject(),
        resolved=_resolved(decl, 4, _facts("'ABCDE'", "4142434445", 5, "41424344", 4, False),
                           note="非严格模式：输入 5 字节被截断为前 4 字节后保存"))

    # ------------------------------------------------------------------ UPDATE
    add("update-length-change", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, "INSERT INTO t VALUES (1, X'41424344'), (2, 'AB')", {"affected": 2}, "write",
             basis="两行 INSERT 影响 2 行"),
        step(kit, READ_ID, rows(row(1, "41424344", 4, 0), row(2, short_hex, short_len, 0)), "read",
             basis=PRE_BASIS + "：id=1 为 4 字节，id=2 为短值"),
        step(kit, "UPDATE t SET b = 'AB' WHERE id = 1", {"affected": 1}, "write",
             basis="改短：4 字节值改为短值，影响 1 行"),
        step(kit, READ_ID, rows(row(1, short_hex, short_len, 0), row(2, short_hex, short_len, 0)),
             "read", basis=PAD_BASIS),
        step(kit, "UPDATE t SET b = X'41424344' WHERE id = 2", {"affected": 1}, "write",
             basis="改长：短值改为 4 字节值，影响 1 行"),
        step(kit, READ_ID, rows(row(1, short_hex, short_len, 0), row(2, "41424344", 4, 0)), "read",
             basis="改长后回读 HEX 41424344、OCTET_LENGTH 4、IS NULL 0"),
    ], f"{decl} 的 UPDATE 改短与改长：把 X'41424344' 改为 'AB' 后回读 HEX {short_hex}、"
       f"OCTET_LENGTH {short_len}；再把 'AB' 改为 X'41424344' 后回读 HEX 41424344、OCTET_LENGTH 4。",
        mode="strict",
        atoms=_case_atoms("m4", "update", "with-other-column", row_shape="single-row"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-short", "'AB'", "letters", 2, "shorter", "none", ["s02", "s04"]),
            _input_binding("input-exact", "X'41424344'", "hex-literal", 4, "exact", "none",
                           ["s02", "s06"]),
        ],
        resolved=_resolved(
            decl, 4, _facts("'AB'", "4142", 2, short_hex, short_len, False),
            additional=[_facts("X'41424344'", "41424344", 4, "41424344", 4, False)],
            note="主输入为第一条 UPDATE 的值 'AB'（改短）；X'41424344' 既出现在预置 INSERT，"
                 "也出现在第二条 UPDATE（改长）"))

    add("update-to-null", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, "INSERT INTO t VALUES (1, 'AB'), (2, X'41424344')", {"affected": 2}, "write",
             basis="两行 INSERT 影响 2 行"),
        step(kit, READ_ID, rows(row(1, short_hex, short_len, 0), row(2, "41424344", 4, 0)), "read",
             basis=PRE_BASIS + "：两行均非 NULL"),
        step(kit, "UPDATE t SET b = NULL WHERE id = 1", {"affected": 1}, "write",
             basis="改 NULL：影响 1 行"),
        step(kit, READ_ID, rows(row(1, None, None, 1), row(2, "41424344", 4, 0)), "read",
             basis="NULL 不参与补齐：HEX 与 OCTET_LENGTH 均为 NULL、IS NULL 1；另一行不变"),
    ], f"{decl} 的 UPDATE 改 NULL：把 'AB' 行改为 NULL 后回读 HEX 与 OCTET_LENGTH 均为 NULL、"
       f"IS NULL 为 1，另一行保持 HEX 41424344、OCTET_LENGTH 4。",
        mode="strict",
        atoms=_case_atoms("m4", "update", "with-other-column", row_shape="single-row"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-null", "NULL", "sql-null", None, "not-applicable",
                           "not-applicable", ["s04"],
                           note="UPDATE 的目标值：NULL 没有字节数，不填 input-length"),
            _input_binding("input-short", "'AB'", "letters", 2, "shorter", "none", ["s02"]),
            _input_binding("input-exact", "X'41424344'", "hex-literal", 4, "exact", "none", ["s02"]),
        ],
        resolved=_resolved(
            decl, 4, _facts("NULL", None, None, None, None, True),
            additional=[_facts("'AB'", "4142", 2, short_hex, short_len, False),
                        _facts("X'41424344'", "41424344", 4, "41424344", 4, False)],
            note="主输入为 UPDATE 的目标值 NULL（改写后该行 IS NULL 为 1）；"
                 "additional_inputs 为预置的两行"))

    add("update-overlong-strict", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, "INSERT INTO t VALUES (1, 'AB')", {"affected": 1}, "write",
             basis="单行 INSERT 影响 1 行"),
        step(kit, READ_ID, rows(row(1, short_hex, short_len, 0)), "read",
             basis=PRE_BASIS + "：id=1 为短值"),
        step(kit, "UPDATE t SET b = 'ABCDE' WHERE id = 1", {"error_class": "data_too_long"}, "write",
             basis=STRICT_BASIS),
        step(kit, READ_ID, rows(row(1, short_hex, short_len, 0)), "read",
             basis="语句被中止并回滚：该行保持写前的 HEX 与长度", independent=True),
    ], f"严格模式下把 {decl} 的行更新为 5 字节的 'ABCDE' 被拒绝（数据过长错误），"
       f"该行保持写前的 HEX {short_hex}、OCTET_LENGTH {short_len}。",
        expect="reject", reject_step=4, mode="strict",
        atoms=_case_atoms("m4", "update", "with-other-column", row_shape="single-row"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-overlong", "'ABCDE'", "letters", 5, "overlong", "none", ["s04"],
                           note="UPDATE 的目标值：超长被拒绝"),
            _input_binding("input-short", "'AB'", "letters", 2, "shorter", "none", ["s02"],
                           note="写前基线值：被拒后该行保持此值"),
        ],
        resolved=_resolved(
            decl, 4, _facts("'ABCDE'", "4142434445", 5, None, None, None),
            additional=[_facts("'AB'", "4142", 2, short_hex, short_len, False)],
            note="主输入为被拒绝的 UPDATE 目标值（无存储值）；additional_inputs 为写前基线值，"
                 "拒绝后该行仍保持它"))

    # ------------------------------------------------------------------ DELETE
    add("delete-rows", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, "INSERT INTO t VALUES (1, 'AB'), (2, NULL), (3, X'41424344')", {"affected": 3},
             "write", basis="三行 INSERT 影响 3 行"),
        step(kit, READ_ID, rows(row(1, short_hex, short_len, 0), row(2, None, None, 1),
                                row(3, "41424344", 4, 0)), "read",
             basis=PRE_BASIS + "：短值行、NULL 行、4 字节行"),
        step(kit, "DELETE FROM t WHERE id = 1", {"affected": 1}, "write",
             basis="按主键删除短值行，删除 1 行"),
        step(kit, READ_ID, rows(row(2, None, None, 1), row(3, "41424344", 4, 0)), "read",
             basis="删除后剩余 NULL 行与 4 字节行"),
        step(kit, "DELETE FROM t WHERE b IS NULL", {"affected": 1}, "write",
             basis="按 IS NULL 删除 NULL 行，删除 1 行"),
        step(kit, READ_ID, rows(row(3, "41424344", 4, 0)), "read",
             basis="删除后只剩 4 字节行"),
        step(kit, "DELETE FROM t WHERE b = X'41424344'", {"affected": 1}, "write",
             basis="按字节相等删除：等长二进制串比较按字节进行，删除 1 行"),
        step(kit, READ_ID, rows(), "read", basis="三条 DELETE 之后表为空"),
    ], f"{decl} 的 DELETE：按主键删除短值行、按 IS NULL 删除 NULL 行、按字节相等删除 "
       f"X'41424344' 行，三条语句各删除 1 行，最终表为空。",
        mode="strict",
        atoms=_case_atoms("m4", "delete", "with-other-column", row_shape="single-row"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-short", "'AB'", "letters", 2, "shorter", "none", ["s02"],
                           note="按主键删除的目标行"),
            _input_binding("input-null", "NULL", "sql-null", None, "not-applicable",
                           "not-applicable", ["s02"], note="按 IS NULL 删除的目标行"),
            _input_binding("input-exact", "X'41424344'", "hex-literal", 4, "exact", "none",
                           ["s02", "s08"], note="按字节相等删除的目标行与比较字面量"),
        ],
        resolved=_resolved(
            decl, 4, _facts("'AB'", "4142", 2, short_hex, short_len, False),
            additional=[_facts("NULL", None, None, None, None, True),
                        _facts("X'41424344'", "41424344", 4, "41424344", 4, False)],
            note="主输入为按主键删除的短值行；三条 DELETE 之后表为空"))

    # ------------------------------------------------------------------ 多行写入
    add("multirow-overlong-strict", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, READ_ID, rows(), "read", basis=PRE_BASIS + "为空"),
        step(kit, "INSERT INTO t VALUES (1, 'AB'), (2, X'41424344'), (3, 'ABCDE')",
             {"error_class": "data_too_long"}, "write", basis=STRICT_BASIS),
        step(kit, COUNT, count(0), "read",
             basis="事务表上语句被中止并回滚：前两行也不保留", independent=True),
        step(kit, READ_ID, rows(), "read",
             basis="拒绝后表内仍为空", independent=True),
    ], f"严格模式下向 {decl} 多行写入 (1,'AB')、(2,X'41424344')、(3,'ABCDE')，第三行超长导致整条"
       f"语句被拒绝并回滚，表内仍为 0 行。",
        expect="reject", reject_step=3, mode="strict",
        atoms=_case_atoms("m4", "insert", "with-other-column", row_shape="multi-row-bad-last"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-short", "'AB'", "letters", 2, "shorter", "none", ["s03"]),
            _input_binding("input-exact", "X'41424344'", "hex-literal", 4, "exact", "none", ["s03"]),
            _input_binding("input-overlong", "'ABCDE'", "letters", 5, "overlong", "none", ["s03"],
                           note="多行 INSERT 中的异常行（末行）"),
        ],
        resolved=_resolved(
            decl, 4, _facts("'ABCDE'", "4142434445", 5, None, None, None),
            additional=[_facts("'AB'", "4142", 2, None, None, None),
                        _facts("X'41424344'", "41424344", 4, None, None, None)],
            note="主输入为异常行 'ABCDE'；整条语句被拒绝并回滚，三个输入都没有存储值"))

    add("multirow-overlong-loose", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, READ_ID, rows(), "read", basis=PRE_BASIS + "为空"),
        step(kit, "INSERT INTO t VALUES (1, 'AB'), (2, X'41424344'), (3, 'ABCDE')",
             {"affected": 3, "warning_subset": [1265]}, "write",
             basis=LOOSE_BASIS + "；语句不中止，3 行全部写入"),
        step(kit, READ_ID, rows(row(1, short_hex, short_len, 0), row(2, "41424344", 4, 0),
                                row(3, "41424344", 4, 0)), "read",
             basis="前两行按原值保存，第三行截断到前 4 字节"),
    ], f"非严格模式下向 {decl} 多行写入 (1,'AB')、(2,X'41424344')、(3,'ABCDE')：语句成功影响 3 行"
       f"并产生数据截断告警，前两行按原值保存，第三行截断为 HEX 41424344、OCTET_LENGTH 4。",
        mode="loose",
        atoms=_case_atoms("m4", "insert", "with-other-column", row_shape="multi-row-bad-last"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-short", "'AB'", "letters", 2, "shorter", "none", ["s03"]),
            _input_binding("input-exact", "X'41424344'", "hex-literal", 4, "exact", "none", ["s03"]),
            _input_binding("input-overlong", "'ABCDE'", "letters", 5, "overlong", "none", ["s03"],
                           note="多行 INSERT 中的异常行（末行）：非严格模式下被截断"),
        ],
        resolved=_resolved(
            decl, 4, _facts("'ABCDE'", "4142434445", 5, "41424344", 4, False),
            additional=[_facts("'AB'", "4142", 2, short_hex, short_len, False),
                        _facts("X'41424344'", "41424344", 4, "41424344", 4, False)],
            note="主输入为异常行 'ABCDE'（被截断为前 4 字节）；前两行按原值保存"))

    # ------------------------------------------------------------------ 比较
    add("compare-equal-length-bytes", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, "INSERT INTO t VALUES (1, X'41424344'), (2, X'41424345'), (3, X'41424344')",
             {"affected": 3}, "write", basis="三行 INSERT 影响 3 行"),
        step(kit, READ_ID, rows(row(1, "41424344", 4, 0), row(2, "41424345", 4, 0),
                                row(3, "41424344", 4, 0)), "read",
             basis=PRE_BASIS + "：三行均为 4 字节，id=1 与 id=3 字节相同"),
        step(kit, "SELECT COUNT(*) FROM t WHERE b = X'41424344'", count(2), "read", basis=BYTE_BASIS),
        step(kit, "SELECT COUNT(*) FROM t WHERE b <> X'41424344'", count(1), "read", basis=BYTE_BASIS),
        step(kit, "SELECT COUNT(*) FROM t WHERE b > X'41424344'", count(1), "read", basis=BYTE_BASIS),
        step(kit, "SELECT COUNT(*) FROM t WHERE b < X'41424345'", count(2), "read", basis=BYTE_BASIS),
    ], f"{decl} 中等长二进制值的比较按字节进行：b = X'41424344' 匹配 2 行、b <> X'41424344' 匹配 1 行、"
       f"b > X'41424344' 匹配 1 行、b < X'41424345' 匹配 2 行。",
        mode="strict",
        atoms=_case_atoms("m4", "select", "with-other-column"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-a", "X'41424344'", "hex-literal", 4, "exact", "none",
                           ["s02", "s04", "s05", "s06"], note="既作为写入值，也作为比较字面量"),
            _input_binding("input-b", "X'41424345'", "hex-literal", 4, "exact", "none",
                           ["s02", "s07"], note="既作为写入值，也作为比较字面量"),
        ],
        resolved=_resolved(
            decl, 4, _facts("X'41424344'", "41424344", 4, "41424344", 4, False),
            additional=[_facts("X'41424345'", "41424345", 4, "41424345", 4, False)],
            note="比较结果（匹配行数）不写入 resolved；目标语句为 SELECT，用例级不填 row-shape"))

    if pad:
        add("compare-padded-values-equal", [
            step(kit, DDL, {}, "define", basis=DDL_BASIS),
            step(kit, "INSERT INTO t VALUES (1, 'A'), (2, X'41000000'), (3, X'4100')",
                 {"affected": 3}, "write", basis="三行 INSERT 影响 3 行"),
            step(kit, READ_ID, rows(row(1, one_hex, one_len, 0), row(2, one_hex, one_len, 0),
                                    row(3, one_hex, one_len, 0)), "read",
                 basis=PAD_BASIS + "：三个输入都补齐为 HEX 41000000"),
            step(kit, "SELECT COUNT(*) FROM t WHERE b = X'41000000'", count(3), "read",
                 basis=BYTE_BASIS + "：三行存储值字节相同，与等长字面量比较全部相等"),
        ], "BINARY(4) 中 'A'、X'41000000'、X'4100' 存储时都右补 0x00 成为 HEX 41000000，"
           "因此 WHERE b = X'41000000' 匹配全部 3 行。",
            mode="strict",
            atoms=_case_atoms("m4", "select", "with-other-column"),
            subject_atoms=_subject(),
            extra_bindings=[
                _input_binding("input-letter", "'A'", "letters", 1, "shorter", "none", ["s02"]),
                _input_binding("input-padded", "X'41000000'", "trailing-zero", 4, "exact",
                               "trailing", ["s02", "s04"],
                               note="写入值与比较字面量：零字节位于末尾"),
                _input_binding("input-trailing-zero", "X'4100'", "trailing-zero", 2, "shorter",
                               "trailing", ["s02"], note="尾零输入：补齐后与前两者字节相同"),
            ],
            resolved=_resolved(
                decl, 4, _facts("'A'", "41", 1, one_hex, one_len, False),
                additional=[_facts("X'41000000'", "41000000", 4, one_hex, one_len, False),
                            _facts("X'4100'", "4100", 2, one_hex, one_len, False)],
                note="三个输入存储后字节相同（HEX 41000000）；比较结果不写入 resolved"))
    else:
        add("compare-unpadded-values", [
            step(kit, DDL, {}, "define", basis=DDL_BASIS),
            step(kit, "INSERT INTO t VALUES (1, 'A'), (2, X'41'), (3, X'4100')",
                 {"affected": 3}, "write", basis="三行 INSERT 影响 3 行"),
            step(kit, READ_ID, rows(row(1, one_hex, one_len, 0), row(2, one_hex, one_len, 0),
                                    row(3, "4100", 2, 0)), "read",
                 basis=PAD_BASIS + "：不补齐，X'4100' 保持 2 字节"),
        ], "VARBINARY(4) 中 'A'、X'41'、X'4100' 不补齐：回读 HEX 分别为 41、41、4100，"
           "OCTET_LENGTH 分别为 1、1、2。",
            mode="strict",
            atoms=_case_atoms("m4", "select", "with-other-column"),
            subject_atoms=_subject(),
            extra_bindings=[
                _input_binding("input-letter", "'A'", "letters", 1, "shorter", "none", ["s02"]),
                _input_binding("input-hex", "X'41'", "hex-literal", 1, "shorter", "none", ["s02"]),
                _input_binding("input-trailing-zero", "X'4100'", "trailing-zero", 2, "shorter",
                               "trailing", ["s02"], note="尾零输入：VARBINARY 不补齐，保持 2 字节"),
            ],
            resolved=_resolved(
                decl, 4, _facts("'A'", "41", 1, one_hex, one_len, False),
                additional=[_facts("X'41'", "41", 1, one_hex, one_len, False),
                            _facts("X'4100'", "4100", 2, "4100", 2, False)],
                note="VARBINARY 不补齐：'A' 与 X'41' 字节相同，X'4100' 保持 2 字节"))

    add("compare-length-mismatch-observed", [
        step(kit, DDL, None, "define", basis=DDL_BASIS),
        step(kit, "INSERT INTO t VALUES (1, 'A'), (2, X'41000000'), (3, X'4100')", None, "write",
             basis="三个输入长度不同，用于观察长度不一致时的比较"),
        step(kit, READ_ID, None, "read", basis="回读三行的实际 HEX 与长度，按观察记录"),
        step(kit, "SELECT COUNT(*) FROM t WHERE b = X'41'", None, "read",
             basis="列值与 1 字节二进制串比较，手册未规定是否补齐"),
        step(kit, "SELECT COUNT(*) FROM t WHERE b = X'4100'", None, "read",
             basis="列值与 2 字节二进制串比较，手册未规定是否补齐"),
        step(kit, "SELECT COUNT(*) FROM t WHERE b = 'A'", None, "read",
             basis="列值与字符串字面量比较，手册未给出可推广的规则"),
    ], f"{decl} 中列值与不同长度二进制串（X'41'、X'4100'）以及与字符串字面量 'A' 的比较结果，"
       f"仅作观察。",
        expect="either", mode="strict",
        notes=(f"8.0.22 一次性隔离实例观察（仅记录，不作判据）：三行回读 HEX 为 "
               f"{'41000000、41000000、41000000' if pad else '41、41000000、4100'}；"
               f"WHERE b = X'41'、WHERE b = X'4100'、WHERE b = 'A' 分别匹配 "
               f"{'0、0、0' if pad else '1、1、1'} 行，"
               f"即比较不会把较短的操作数补齐到列长度"),
        no_criterion_reason=("手册 13.3.3 只说明比较基于字节数值、BINARY 存储时右补 0x00，"
                             "没有规定列值与不同长度的二进制串或字符串字面量比较时是否补齐；"
                             "该行为无法独立推导，本例不设判据"),
        atoms=_case_atoms("m4", "select", "with-other-column"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-letter", "'A'", "letters", 1, "shorter", "none", ["s02", "s06"],
                           note="写入值，同时作为 s06 的比较字面量"),
            _input_binding("input-padded", "X'41000000'", "trailing-zero", 4, "exact", "trailing",
                           ["s02"]),
            _input_binding("input-trailing-zero", "X'4100'", "trailing-zero", 2, "shorter",
                           "trailing", ["s02", "s05"],
                           note="写入值，同时作为 s05 的比较字面量"),
            _input_binding("input-operand", "X'41'", "hex-literal", 1, "shorter", "none", ["s04"],
                           note="仅作为比较操作数，未写入表"),
        ],
        resolved=_resolved(
            decl, 4, _facts("'A'", "41", 1, one_hex, one_len, False),
            additional=[_facts("X'41000000'", "41000000", 4, "41000000", 4, False),
                        _facts("X'4100'", "4100", 2, one_hex if pad else "4100",
                               one_len if pad else 2, False),
                        _facts("X'41'", "41", 1, None, None, None)],
            note="本例为观察用例：stored_* 只记录手册补齐规则可推导的存储字节，"
                 "比较结果（匹配行数）仍为观察，不写入 resolved；X'41' 只是比较操作数，无存储值"))

    # ------------------------------------------------------------------ 排序
    add("order-by-byte-order", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, "INSERT INTO t VALUES (1, X'4100'), (2, X'4142'), (3, X'4200')",
             {"affected": 3}, "write", basis="三行 INSERT 影响 3 行"),
        step(kit, READ_ID, rows(row(1, "41000000" if pad else "4100", 4 if pad else 2, 0),
                                row(2, "41420000" if pad else "4142", 4 if pad else 2, 0),
                                row(3, "42000000" if pad else "4200", 4 if pad else 2, 0)), "read",
             basis=PRE_BASIS + "：三行按 id 顺序"),
        step(kit, "SELECT id, HEX(b) FROM t ORDER BY b ASC",
             {"rows": [[kit.intcell(1), kit.strcell("41000000" if pad else "4100")],
                       [kit.intcell(2), kit.strcell("41420000" if pad else "4142")],
                       [kit.intcell(3), kit.strcell("42000000" if pad else "4200")]]},
             "read", basis=BYTE_BASIS + "：升序按字节数值"),
        step(kit, "SELECT id, HEX(b) FROM t ORDER BY b DESC",
             {"rows": [[kit.intcell(3), kit.strcell("42000000" if pad else "4200")],
                       [kit.intcell(2), kit.strcell("41420000" if pad else "4142")],
                       [kit.intcell(1), kit.strcell("41000000" if pad else "4100")]]},
             "read", basis=BYTE_BASIS + "：降序为升序的逆序"),
    ], f"{decl} 的 ORDER BY 按字节数值排序：X'4100' < X'4142' < X'4200'，升序与降序结果互为逆序。",
        mode="strict",
        atoms=_case_atoms("m4", "select", "with-other-column"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-a", "X'4100'", "trailing-zero", 2, "shorter", "trailing", ["s02"]),
            _input_binding("input-b", "X'4142'", "hex-literal", 2, "shorter", "none", ["s02"]),
            _input_binding("input-c", "X'4200'", "trailing-zero", 2, "shorter", "trailing", ["s02"]),
        ],
        resolved=_resolved(
            decl, 4, _facts("X'4100'", "4100", 2, "41000000" if pad else "4100", 4 if pad else 2, False),
            additional=[_facts("X'4142'", "4142", 2, "41420000" if pad else "4142", 4 if pad else 2,
                               False),
                        _facts("X'4200'", "4200", 2, "42000000" if pad else "4200", 4 if pad else 2,
                               False)],
            note="排序结果不写入 resolved；目标语句为 SELECT，用例级不填 row-shape"))

    add("order-by-null-position", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, "INSERT INTO t VALUES (1, X'4142'), (2, NULL), (3, X'4100')",
             {"affected": 3}, "write", basis="三行 INSERT 影响 3 行"),
        step(kit, READ_ID, rows(row(1, "41420000" if pad else "4142", 4 if pad else 2, 0),
                                row(2, None, None, 1),
                                row(3, "41000000" if pad else "4100", 4 if pad else 2, 0)), "read",
             basis=PRE_BASIS + "：id=2 为 NULL"),
        step(kit, "SELECT id, HEX(b), b IS NULL FROM t ORDER BY b ASC",
             {"rows": [[kit.intcell(2), kit.nullcell(), kit.intcell(1)],
                       [kit.intcell(3), kit.strcell("41000000" if pad else "4100"), kit.intcell(0)],
                       [kit.intcell(1), kit.strcell("41420000" if pad else "4142"), kit.intcell(0)]]},
             "read", basis=NULL_SORT_BASIS + "；其余行按字节数值升序"),
        step(kit, "SELECT id, HEX(b), b IS NULL FROM t ORDER BY b DESC",
             {"rows": [[kit.intcell(1), kit.strcell("41420000" if pad else "4142"), kit.intcell(0)],
                       [kit.intcell(3), kit.strcell("41000000" if pad else "4100"), kit.intcell(0)],
                       [kit.intcell(2), kit.nullcell(), kit.intcell(1)]]},
             "read", basis=NULL_SORT_BASIS + "（DESC 时 NULL 在最后）"),
    ], f"{decl} 的 ORDER BY 中 NULL 的位置：升序时 NULL 行在最前、降序时 NULL 行在最后，"
       f"其余行按字节序排列。",
        mode="strict",
        atoms=_case_atoms("m4", "select", "with-other-column"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-a", "X'4142'", "hex-literal", 2, "shorter", "none", ["s02"]),
            _input_binding("input-null", "NULL", "sql-null", None, "not-applicable",
                           "not-applicable", ["s02"], note="NULL 行：没有字节数，不填 input-length"),
            _input_binding("input-c", "X'4100'", "trailing-zero", 2, "shorter", "trailing", ["s02"]),
        ],
        resolved=_resolved(
            decl, 4, _facts("X'4142'", "4142", 2, "41420000" if pad else "4142", 4 if pad else 2,
                            False),
            additional=[_facts("NULL", None, None, None, None, True),
                        _facts("X'4100'", "4100", 2, "41000000" if pad else "4100", 4 if pad else 2,
                               False)],
            note="排序结果不写入 resolved"))

    # ------------------------------------------------------------------ 唯一键
    add("unique-duplicate-equal-bytes", [
        step(kit, DDL_UK, {}, "define",
             basis="手册 CREATE INDEX：UNIQUE 索引要求列值互不相同"),
        step(kit, "INSERT INTO t VALUES (1, 'A')", {"affected": 1}, "write",
             basis="单行 INSERT 影响 1 行"),
        step(kit, READ_ID, rows(row(1, one_hex, one_len, 0)), "read",
             basis=PRE_BASIS + f"：唯一索引列的存储值为 HEX {one_hex}"),
        step(kit, f"INSERT INTO t VALUES (2, {dup_lit})", {"error_class": "duplicate_key"}, "write",
             basis=DUP_BASIS + f"：{dup_lit} 与已有行存储字节完全相同"),
        step(kit, READ_ID, rows(row(1, one_hex, one_len, 0)), "read",
             basis="被拒绝的写入不产生行，唯一索引列仍只有原值", independent=True),
    ], f"{decl} 唯一索引下，写入与已有行存储字节完全相同的值（{dup_lit}）被拒绝（重复键错误），"
       f"表内仍只有原来的 1 行。",
        expect="reject", reject_step=4, mode="strict",
        atoms=_case_atoms("m4", "insert", "with-other-column", row_shape="single-row"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-letter", "'A'", "letters", 1, "shorter", "none", ["s02"],
                           note="写前基线值"),
            _input_binding("input-dup", dup_lit, dup_type, dup_n, dup_rel, dup_zero, ["s04"],
                           note="被拒绝的写入值：与已有行存储字节完全相同"),
            _index_binding(),
        ],
        resolved=_resolved(
            decl, 4, _facts(dup_lit, "41000000" if pad else "41", dup_n, None, None, None),
            additional=[_facts("'A'", "41", 1, one_hex, one_len, False)],
            note="主输入为被拒绝的写入值（无存储值）；additional_inputs 为写前基线值"))

    if pad:
        add("unique-padding-collision", [
            step(kit, DDL_UK, {}, "define",
                 basis="手册 CREATE INDEX：UNIQUE 索引要求列值互不相同"),
            step(kit, "INSERT INTO t VALUES (1, 'A')", {"affected": 1}, "write",
                 basis="单行 INSERT 影响 1 行"),
            step(kit, READ_ID, rows(row(1, one_hex, one_len, 0)), "read",
                 basis=PRE_BASIS + "：'A' 补齐为 HEX 41000000"),
            step(kit, "INSERT INTO t VALUES (2, X'4100')", {"error_class": "duplicate_key"}, "write",
                 basis=DUP_BASIS + "：X'4100' 补齐后与已有行只差尾随填充字节"),
            step(kit, READ_ID, rows(row(1, one_hex, one_len, 0)), "read",
                 basis="被拒绝的写入不产生行，唯一索引列仍只有原值", independent=True),
        ], "BINARY(4) 唯一索引下，已存入 'A'（补齐为 HEX 41000000）后再写入仅尾随填充字节不同的 "
           "X'4100' 被拒绝（重复键错误），表内仍只有 1 行。",
            expect="reject", reject_step=4, mode="strict",
            atoms=_case_atoms("m4", "insert", "with-other-column", row_shape="single-row"),
            subject_atoms=_subject(),
            extra_bindings=[
                _input_binding("input-letter", "'A'", "letters", 1, "shorter", "none", ["s02"],
                               note="写前基线值：补齐为 HEX 41000000"),
                _input_binding("input-trailing-zero", "X'4100'", "trailing-zero", 2, "shorter",
                               "trailing", ["s04"],
                               note="被拒绝的写入值：补齐后与已有行只差尾随填充字节"),
                _index_binding(),
            ],
            resolved=_resolved(
                decl, 4, _facts("X'4100'", "4100", 2, None, None, None),
                additional=[_facts("'A'", "41", 1, one_hex, one_len, False)],
                note="主输入为被拒绝的写入值（无存储值）；additional_inputs 为写前基线值"))
    else:
        add("unique-distinct-length-accepted", [
            step(kit, DDL_UK, {}, "define",
                 basis="手册 CREATE INDEX：UNIQUE 索引要求列值互不相同"),
            step(kit, "INSERT INTO t VALUES (1, 'A')", {"affected": 1}, "write",
                 basis="单行 INSERT 影响 1 行"),
            step(kit, READ_ID, rows(row(1, one_hex, one_len, 0)), "read",
                 basis=PRE_BASIS + "：'A' 保存为 HEX 41（1 字节）"),
            step(kit, "INSERT INTO t VALUES (2, X'4100')", {"affected": 1}, "write",
                 basis="VARBINARY 不补齐：X'4100' 保存为 2 字节，与已有行字节不同，不构成重复"),
            step(kit, READ_ID, rows(row(1, one_hex, one_len, 0), row(2, "4100", 2, 0)), "read",
                 basis="两行并存：HEX 41 与 4100"),
        ], "VARBINARY(4) 唯一索引下，存入 'A'（HEX 41）后再写入 X'4100' 被接受，"
           "回读为 HEX 41 与 4100 两行。",
            mode="strict",
            atoms=_case_atoms("m4", "insert", "with-other-column", row_shape="single-row"),
            subject_atoms=_subject(),
            extra_bindings=[
                _input_binding("input-letter", "'A'", "letters", 1, "shorter", "none", ["s02"],
                               note="写前基线值"),
                _input_binding("input-trailing-zero", "X'4100'", "trailing-zero", 2, "shorter",
                               "trailing", ["s04"], note="被接受的写入值：与已有行字节不同"),
                _index_binding(),
            ],
            resolved=_resolved(
                decl, 4, _facts("X'4100'", "4100", 2, "4100", 2, False),
                additional=[_facts("'A'", "41", 1, one_hex, one_len, False)],
                note="主输入为被接受的写入值 X'4100'；两行并存"))

    # ------------------------------------------------------------------ NULL
    add("null-write-and-comparison", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, "INSERT INTO t VALUES (1, NULL), (2, 'AB')", {"affected": 2}, "write",
             basis="两行 INSERT 影响 2 行"),
        step(kit, READ_ID, rows(row(1, None, None, 1), row(2, short_hex, short_len, 0)), "read",
             basis="NULL 不参与补齐：HEX 与 OCTET_LENGTH 均为 NULL、IS NULL 1；非 NULL 行为 0"),
        step(kit, "SELECT COUNT(*) FROM t WHERE b = NULL", count(0), "read", basis=NULL_CMP_BASIS),
        step(kit, "SELECT COUNT(*) FROM t WHERE b IS NULL", count(1), "read", basis=NULL_CMP_BASIS),
        step(kit, "SELECT COUNT(*) FROM t WHERE b <=> NULL", count(1), "read",
             basis="手册：<=> 为 NULL 安全比较，NULL <=> NULL 为真"),
    ], f"{decl} 写入 NULL 后回读 HEX 与 OCTET_LENGTH 均为 NULL、IS NULL 为 1；"
       f"WHERE b = NULL 匹配 0 行，WHERE b IS NULL 与 WHERE b <=> NULL 各匹配 1 行。",
        mode="strict",
        atoms=_case_atoms("m4", "select", "with-other-column"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-null", "NULL", "sql-null", None, "not-applicable",
                           "not-applicable", ["s02", "s04", "s06"],
                           note="写入值，同时出现在 s04（b = NULL）与 s06（b <=> NULL）"),
            _input_binding("input-short", "'AB'", "letters", 2, "shorter", "none", ["s02"]),
        ],
        resolved=_resolved(
            decl, 4, _facts("NULL", None, None, None, None, True),
            additional=[_facts("'AB'", "4142", 2, short_hex, short_len, False)],
            note="比较结果（匹配行数）不写入 resolved；NULL 没有字节数，不填 input-length"))

    # =======================================================================
    # fix-03 批次二 · 任务 17 / 18 新增用例（只追加，不改动既有用例）
    # - 编号取本模块专用区段 NEW_SEQ_BASE 起（1970），**不消费 ctx.extra_seq() 的共享计数器**：
    #   write 模块在 binary_deep.MODULES 中排在 trigger / index 之前，使用共享计数器会把已登记的
    #   1901–1915（触发器批次一 1901–1907 + 索引任务 19/20 的 1908–1915）整体后移；
    # - 既有用例的 case_id、SQL、判据一律不变；build() 返回的 seq 不变（下游模块编号不漂移）；
    # - 任务 17 每例都记录：写前状态、目标错误或告警、影响行数、写后整表有序回读；
    #   严格与非严格分开成例；批量用例分别覆盖异常行在首行 / 中间行（末行由既有用例
    #   multirow-overlong-strict / multirow-overlong-loose 覆盖，不重复新增）；
    #   显式事务内把「语句失败」与「事务回滚」拆成两条独立断言，不混为一谈；
    # - 任务 18 用相同前缀不同尾零、空串与 NULL 作为输入，断言集合或分组计数；
    #   ORDER BY 一律给出完整排序键；普通相等（=）与 NULL 安全比较（<=>）分开成例；
    # - 判据只来自手册或可复算推导，不从实测反填；手册未覆盖的一律 expect="either"
    #   + no_criterion_reason。
    # =======================================================================
    new_seq = NEW_SEQ_BASE

    def add_new(slug, steps, statement, **kw):
        nonlocal new_seq
        new_seq += 1
        items.append(ctx.case(kit, new_seq, D, slug, steps, statement=statement, **kw))

    STMT_FAIL_BASIS = (
        "手册 7.1.11 Server SQL Modes：对事务表，严格模式下数据变更语句遇到无效值报错，"
        "该语句被中止并回滚；手册 17.21.5 InnoDB Error Handling：InnoDB 有时只回滚失败的那条语句，"
        "有时回滚整个事务——「语句失败」与「事务回滚」必须分开验证")
    TXN_ROLLBACK_BASIS = (
        "手册 15.3.1 START TRANSACTION, COMMIT, and ROLLBACK Statements：START TRANSACTION 之后 "
        "autocommit 一直关闭到 COMMIT / ROLLBACK 为止；ROLLBACK 回滚当前事务并取消它的全部修改")
    STMT_ONLY_BASIS = (
        "手册 17.21.5：失败的那条语句被回滚而事务仍然有效，"
        "因此同一事务内此前已成功语句的结果仍然可见——这是「语句失败」的证据")
    TXN_RESTORE_BASIS = (
        "手册 15.3.1：ROLLBACK 取消当前事务的全部修改，表回到事务开始前的状态"
        "——这是「事务回滚」的证据，与上一条（语句失败）不是同一个命题")
    NO_AFFECTED_BASIS = (
        "被拒绝的语句不产生影响行数（执行器只记录 errno）；本例用写后表内行数记录实际影响")
    CHANGED_ROWS_BASIS = "UPDATE 按主键命中 1 行且新值与旧值字节不同：影响行数为 1"

    # ------------------------------------------------------------------ 任务 17：单行 UPDATE 超长（非严格）
    add_new("update-overlong-loose", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, "INSERT INTO t VALUES (1, 'AB')", {"affected": 1}, "write",
             basis="写前基线：单行 INSERT 影响 1 行"),
        step(kit, READ_ID, rows(row(1, short_hex, short_len, 0)), "read",
             basis=PRE_BASIS + "：id=1 为短值"),
        step(kit, "UPDATE t SET b = 'ABCDE' WHERE id = 1",
             {"affected": 1, "warning_subset": [1265]}, "write",
             basis=LOOSE_BASIS + "；目标告警 1265（Warning 级子集）；语句不中止，" + CHANGED_ROWS_BASIS),
        step(kit, READ_ID, rows(row(1, "41424344", 4, 0)), "read",
             basis="写后整表有序回读：截断到前 4 字节，HEX 41424344、OCTET_LENGTH 4、IS NULL 0"),
    ], f"非严格模式下把 {decl} 的行更新为 5 字节的 'ABCDE'：写前 id=1 为 HEX {short_hex}、"
       f"OCTET_LENGTH {short_len}；语句成功并产生数据截断告警（1265）、影响 1 行；"
       f"写后整表回读 HEX 41424344、OCTET_LENGTH 4、IS NULL 0。",
        mode="loose",
        atoms=_case_atoms("m4", "update", "with-other-column", row_shape="single-row"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-short", "'AB'", "letters", 2, "shorter", "none", ["s02"],
                           note="写前基线值"),
            _input_binding("input-overlong", "'ABCDE'", "letters", 5, "overlong", "none", ["s04"],
                           note="UPDATE 的目标值：非严格模式下被截断为前 4 字节"),
        ],
        resolved=_resolved(
            decl, 4, _facts("'ABCDE'", "4142434445", 5, "41424344", 4, False),
            additional=[_facts("'AB'", "4142", 2, short_hex, short_len, False)],
            note="主输入为被截断的 UPDATE 目标值；additional_inputs 为写前基线值"))

    # ------------------------------------------------------------------ 任务 17：三行批量中的首行 / 中间行超长
    BATCH_INPUTS = [
        ("input-short", "'AB'", "letters", 2, "shorter", "none", "4142"),
        ("input-exact", "X'41424344'", "hex-literal", 4, "exact", "none", "41424344"),
        ("input-overlong", "'ABCDE'", "letters", 5, "overlong", "none", "4142434445"),
    ]

    def batch_case(slug, values_sql, bad_position, row_shape, statement_suffix):
        """bad_position: 'first' / 'middle'（末行由既有用例覆盖）。"""
        bad_row_no = 1 if bad_position == "first" else 2
        if bad_position == "first":
            order = [BATCH_INPUTS[2], BATCH_INPUTS[0], BATCH_INPUTS[1]]   # 超长 / 短 / 等长
        else:
            order = [BATCH_INPUTS[0], BATCH_INPUTS[2], BATCH_INPUTS[1]]   # 短 / 超长 / 等长
        # ---- 严格模式：整条语句被拒并回滚 ----
        add_new(f"multirow-overlong-bad-{bad_position}-strict", [
            step(kit, DDL, {}, "define", basis=DDL_BASIS),
            step(kit, READ_ID, rows(), "read", basis=PRE_BASIS + "为空"),
            step(kit, f"INSERT INTO t VALUES {values_sql}",
                 {"error_class": "data_too_long"}, "write",
                 basis=STRICT_BASIS + f"；异常行位于第 {bad_row_no} 行"),
            step(kit, COUNT, count(0), "read",
                 basis=NO_AFFECTED_BASIS + "：整条语句被中止并回滚，表内 0 行", independent=True),
            step(kit, READ_ID, rows(), "read",
                 basis="写后整表有序回读：表内仍为空，无残留行", independent=True),
        ], f"严格模式下向 {decl} 三行批量写入 {values_sql}，异常行（5 字节 'ABCDE'）位于"
           f"{'首行' if bad_position == 'first' else '中间行'}：整条语句被拒绝（数据过长错误）并回滚，"
           f"写后表内 0 行。{statement_suffix}",
            expect="reject", reject_step=3, mode="strict",
            atoms=_case_atoms("m4", "insert", "with-other-column", row_shape=row_shape),
            subject_atoms=_subject(),
            extra_bindings=[
                _input_binding(slug_, lit, vtype, n, rel, zero, ["s03"],
                               note=("多行 INSERT 中的异常行" if lit == "'ABCDE'"
                                     else "同一语句中的正常行"))
                for slug_, lit, vtype, n, rel, zero, _hex in order
            ],
            resolved=_resolved(
                decl, 4, _facts("'ABCDE'", "4142434445", 5, None, None, None),
                additional=[_facts("'AB'", "4142", 2, None, None, None),
                            _facts("X'41424344'", "41424344", 4, None, None, None)],
                note="主输入为异常行 'ABCDE'；整条语句被拒绝并回滚，三个输入都没有存储值"))

        # ---- 非严格模式：语句成功，异常行截断 ----
        if bad_position == "first":
            loose_rows = rows(row(1, "41424344", 4, 0), row(2, short_hex, short_len, 0),
                              row(3, "41424344", 4, 0))
        else:
            loose_rows = rows(row(1, short_hex, short_len, 0), row(2, "41424344", 4, 0),
                              row(3, "41424344", 4, 0))
        add_new(f"multirow-overlong-bad-{bad_position}-loose", [
            step(kit, DDL, {}, "define", basis=DDL_BASIS),
            step(kit, READ_ID, rows(), "read", basis=PRE_BASIS + "为空"),
            step(kit, f"INSERT INTO t VALUES {values_sql}",
                 {"affected": 3, "warning_subset": [1265]}, "write",
                 basis=LOOSE_BASIS + f"；异常行位于第 {bad_row_no} 行，语句不中止，影响 3 行"),
            step(kit, READ_ID, loose_rows, "read",
                 basis="写后整表有序回读：异常行截断到前 4 字节，其余两行按原值保存"),
        ], f"非严格模式下向 {decl} 三行批量写入 {values_sql}，异常行（5 字节 'ABCDE'）位于"
           f"{'首行' if bad_position == 'first' else '中间行'}：语句成功影响 3 行并产生数据截断告警"
           f"（1265），异常行截断为 HEX 41424344，其余两行按原值保存。{statement_suffix}",
            mode="loose",
            atoms=_case_atoms("m4", "insert", "with-other-column", row_shape=row_shape),
            subject_atoms=_subject(),
            extra_bindings=[
                _input_binding(slug_, lit, vtype, n, rel, zero, ["s03"],
                               note=("多行 INSERT 中的异常行：非严格模式下被截断" if lit == "'ABCDE'"
                                     else "同一语句中的正常行"))
                for slug_, lit, vtype, n, rel, zero, _hex in order
            ],
            resolved=_resolved(
                decl, 4, _facts("'ABCDE'", "4142434445", 5, "41424344", 4, False),
                additional=[_facts("'AB'", "4142", 2, short_hex, short_len, False),
                            _facts("X'41424344'", "41424344", 4, "41424344", 4, False)],
                note="主输入为异常行 'ABCDE'（被截断为前 4 字节）；其余两行按原值保存"))

    batch_case("multirow-overlong-bad-first", "(1, 'ABCDE'), (2, 'AB'), (3, X'41424344')",
               "first", "multi-row-bad-first",
               "与既有用例 multirow-overlong-strict / multirow-overlong-loose（异常行在末行）"
               "合成首/中/尾三格。")
    batch_case("multirow-overlong-bad-middle", "(1, 'AB'), (2, 'ABCDE'), (3, X'41424344')",
               "middle", "multi-row-bad-middle",
               "与既有用例 multirow-overlong-strict / multirow-overlong-loose（异常行在末行）"
               "合成首/中/尾三格。")

    # ------------------------------------------------------------------ 任务 17：显式事务内分开验证语句失败与事务回滚
    add_new("txn-update-statement-failure-strict", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, "INSERT INTO t VALUES (1, 'AB'), (2, X'41424344')", {"affected": 2}, "write",
             basis="写前基线：两行 INSERT 影响 2 行（事务外，autocommit 提交）"),
        step(kit, READ_ID, rows(row(1, short_hex, short_len, 0), row(2, "41424344", 4, 0)), "read",
             basis=PRE_BASIS + "：id=1 为短值，id=2 为 4 字节值"),
        step(kit, "START TRANSACTION", {}, "write", basis=TXN_ROLLBACK_BASIS),
        step(kit, "UPDATE t SET b = X'51525354' WHERE id = 1", {"affected": 1}, "write",
             basis="事务内第一条语句成功：" + CHANGED_ROWS_BASIS),
        step(kit, "UPDATE t SET b = 'ABCDE' WHERE id = 2", {"error_class": "data_too_long"}, "write",
             basis=STMT_FAIL_BASIS + "；异常语句只作用于 id=2"),
        step(kit, READ_ID, rows(row(1, "51525354", 4, 0), row(2, "41424344", 4, 0)), "read",
             basis=STMT_ONLY_BASIS + "：事务内 id=1 已是 51525354，id=2 保持写前值", independent=True),
        step(kit, "ROLLBACK", {}, "write", basis=TXN_ROLLBACK_BASIS, independent=True),
        step(kit, READ_ID, rows(row(1, short_hex, short_len, 0), row(2, "41424344", 4, 0)), "read",
             basis=TXN_RESTORE_BASIS + "：两行都回到事务开始前的字节", independent=True),
    ], f"严格模式显式事务内把「语句失败」与「事务回滚」分开验证：{decl} 的 id=1 在事务内被成功改为 "
       f"X'51525354'，随后把 id=2 更新为 5 字节 'ABCDE' 被拒绝（数据过长错误）；"
       f"事务内回读 id=1 已是 51525354、id=2 保持 41424344（只回滚了失败的那条语句），"
       f"ROLLBACK 之后两行回到写前的 HEX {short_hex} 与 41424344。",
        expect="reject", reject_step=6, mode="strict",
        atoms=_case_atoms("m4", "update", "with-other-column", row_shape="single-row"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-short", "'AB'", "letters", 2, "shorter", "none", ["s02"],
                           note="写前基线值（id=1）"),
            _input_binding("input-exact", "X'41424344'", "hex-literal", 4, "exact", "none", ["s02"],
                           note="写前基线值（id=2）"),
            _input_binding("input-txn", "X'51525354'", "hex-literal", 4, "exact", "none", ["s05"],
                           note="事务内成功语句写入的值：事务内可见，ROLLBACK 后不保留"),
            _input_binding("input-overlong", "'ABCDE'", "letters", 5, "overlong", "none", ["s06"],
                           note="被拒绝的 UPDATE 目标值"),
        ],
        resolved=_resolved(
            decl, 4, _facts("'ABCDE'", "4142434445", 5, None, None, None),
            additional=[_facts("'AB'", "4142", 2, short_hex, short_len, False),
                        _facts("X'41424344'", "41424344", 4, "41424344", 4, False),
                        _facts("X'51525354'", "51525354", 4, "51525354", 4, False)],
            note="主输入为被拒绝的 UPDATE 目标值（无存储值）；X'51525354' 的 stored_* 是事务内回读到的"
                 "值，ROLLBACK 之后表内不再保留"))

    add_new("txn-batch-insert-statement-failure-strict", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, "INSERT INTO t VALUES (1, 'AB')", {"affected": 1}, "write",
             basis="写前基线：单行 INSERT 影响 1 行（事务外，autocommit 提交）"),
        step(kit, READ_ID, rows(row(1, short_hex, short_len, 0)), "read",
             basis=PRE_BASIS + "：id=1 为短值"),
        step(kit, "START TRANSACTION", {}, "write", basis=TXN_ROLLBACK_BASIS),
        step(kit, "INSERT INTO t VALUES (2, X'51525354')", {"affected": 1}, "write",
             basis="事务内第一条语句成功：单行 INSERT 影响 1 行"),
        step(kit, "INSERT INTO t VALUES (3, 'AB'), (4, 'ABCDE'), (5, X'41424344')",
             {"error_class": "data_too_long"}, "write",
             basis=STMT_FAIL_BASIS + "；三行批量中异常行位于第 2 行（中间行）"),
        step(kit, READ_ID, rows(row(1, short_hex, short_len, 0), row(2, "51525354", 4, 0)), "read",
             basis=STMT_ONLY_BASIS + "：失败的批量语句一条行都不留，事务内先前成功的 id=2 仍在",
             independent=True),
        step(kit, "ROLLBACK", {}, "write", basis=TXN_ROLLBACK_BASIS, independent=True),
        step(kit, READ_ID, rows(row(1, short_hex, short_len, 0)), "read",
             basis=TXN_RESTORE_BASIS + "：只剩事务开始前的那一行", independent=True),
    ], f"严格模式显式事务内的三行批量写入（异常行在中间行）：事务内先成功写入 id=2（X'51525354'），"
       f"随后批量写入 (3,'AB')、(4,'ABCDE')、(5,X'41424344') 因中间行超长被拒绝；"
       f"事务内回读只有 id=1 与 id=2（失败语句的 3 行一条都不留），ROLLBACK 之后只剩写前的 id=1。",
        expect="reject", reject_step=6, mode="strict",
        atoms=_case_atoms("m4", "insert", "with-other-column", row_shape="multi-row-bad-middle"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-short", "'AB'", "letters", 2, "shorter", "none", ["s02", "s06"],
                           note="写前基线值，同时是失败批量语句的第 1 行"),
            _input_binding("input-txn", "X'51525354'", "hex-literal", 4, "exact", "none", ["s05"],
                           note="事务内成功语句写入的值：事务内可见，ROLLBACK 后不保留"),
            _input_binding("input-overlong", "'ABCDE'", "letters", 5, "overlong", "none", ["s06"],
                           note="失败批量语句中的异常行（中间行）"),
            _input_binding("input-exact", "X'41424344'", "hex-literal", 4, "exact", "none", ["s06"],
                           note="失败批量语句的第 3 行"),
        ],
        resolved=_resolved(
            decl, 4, _facts("'ABCDE'", "4142434445", 5, None, None, None),
            additional=[_facts("'AB'", "4142", 2, short_hex, short_len, False),
                        _facts("X'51525354'", "51525354", 4, "51525354", 4, False),
                        _facts("X'41424344'", "41424344", 4, None, None, None)],
            note="主输入为失败批量语句的异常行（无存储值）；X'41424344' 只出现在被拒语句里，"
                 "整条语句回滚后无存储值；X'51525354' 的 stored_* 是事务内回读到的值"))

    add_new("txn-update-truncation-rollback-loose", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, "INSERT INTO t VALUES (1, 'AB')", {"affected": 1}, "write",
             basis="写前基线：单行 INSERT 影响 1 行（事务外，autocommit 提交）"),
        step(kit, READ_ID, rows(row(1, short_hex, short_len, 0)), "read",
             basis=PRE_BASIS + "：id=1 为短值"),
        step(kit, "START TRANSACTION", {}, "write", basis=TXN_ROLLBACK_BASIS),
        step(kit, "UPDATE t SET b = 'ABCDE' WHERE id = 1",
             {"affected": 1, "warning_subset": [1265]}, "write",
             basis=LOOSE_BASIS + "；非严格模式下这条语句不失败（与严格模式的语句失败相对照），"
                                 + CHANGED_ROWS_BASIS),
        step(kit, READ_ID, rows(row(1, "41424344", 4, 0)), "read",
             basis="事务内回读：截断后的值 41424344 已写入（语句成功，没有语句级回滚）"),
        step(kit, "ROLLBACK", {}, "write", basis=TXN_ROLLBACK_BASIS),
        step(kit, READ_ID, rows(row(1, short_hex, short_len, 0)), "read",
             basis=TXN_RESTORE_BASIS + "：ROLLBACK 之后该行回到写前字节"),
    ], f"非严格模式显式事务内对 {decl} 更新 5 字节 'ABCDE'：语句不失败，只产生截断告警（1265）"
       f"并影响 1 行，事务内回读为 HEX 41424344；ROLLBACK 之后该行回到写前的 HEX {short_hex}、"
       f"OCTET_LENGTH {short_len}。本例只验证「事务回滚」，与严格模式的「语句失败」用例分开。",
        mode="loose",
        atoms=_case_atoms("m4", "update", "with-other-column", row_shape="single-row"),
        subject_atoms=_subject(),
        extra_bindings=[
            _input_binding("input-short", "'AB'", "letters", 2, "shorter", "none", ["s02"],
                           note="写前基线值"),
            _input_binding("input-overlong", "'ABCDE'", "letters", 5, "overlong", "none", ["s05"],
                           note="UPDATE 的目标值：非严格模式下被截断，语句不失败"),
        ],
        resolved=_resolved(
            decl, 4, _facts("'ABCDE'", "4142434445", 5, "41424344", 4, False),
            additional=[_facts("'AB'", "4142", 2, short_hex, short_len, False)],
            note="主输入的 stored_* 是事务内回读到的截断值；ROLLBACK 之后表内保留的是写前基线值"))

    # ------------------------------------------------------------------ 任务 18：相同前缀不同尾零 + 空串 + NULL
    # 输入统一为：NULL、空串、'A'（1 字节）、X'4100'（2 字节）、X'410000'（3 字节）
    T18 = [
        {"id": 1, "lit": "NULL", "hex": None, "n": None, "type": "sql-null",
         "zero": "not-applicable", "rel": "not-applicable"},
        {"id": 2, "lit": "''", "hex": "", "n": 0, "type": "empty-string",
         "zero": "none", "rel": "shorter"},
        {"id": 3, "lit": "'A'", "hex": "41", "n": 1, "type": "letters",
         "zero": "none", "rel": "shorter"},
        {"id": 4, "lit": "X'4100'", "hex": "4100", "n": 2, "type": "trailing-zero",
         "zero": "trailing", "rel": "shorter"},
        {"id": 5, "lit": "X'410000'", "hex": "410000", "n": 3, "type": "trailing-zero",
         "zero": "trailing", "rel": "shorter"},
    ]
    T18_INSERT = ("INSERT INTO t VALUES (1, NULL), (2, ''), (3, 'A'), (4, X'4100'), "
                  "(5, X'410000')")

    def t18_stored(entry):
        """(stored_hex, stored_len, is_null)：BINARY 右补 0x00 到 4 字节，VARBINARY 原样保存。"""
        if entry["hex"] is None:
            return None, None, 1
        hexv = entry["hex"].ljust(8, "0") if pad else entry["hex"]
        return hexv, len(hexv) // 2, 0

    def t18_read_rows():
        return rows(*[row(e["id"], *t18_stored(e)) for e in T18])

    def t18_written_bindings(extra_steps=None):
        out = []
        for entry in T18:
            steps = ["s02"] + list(extra_steps or [])
            out.append(_input_binding(
                f"input-row{entry['id']}", entry["lit"], entry["type"], entry["n"],
                entry["rel"], entry["zero"], steps,
                note=("写入值：NULL 没有字节数，不填 input-length" if entry["hex"] is None
                      else f"写入值：{entry['n']} 字节")))
        return out

    def t18_additional_facts(extra=None):
        out = []
        for entry in T18:
            if entry["id"] == 3:
                continue                      # 主输入（'A'）
            stored_hex, stored_len, is_null = t18_stored(entry)
            out.append(_facts(entry["lit"], entry["hex"], entry["n"],
                              stored_hex, stored_len, bool(is_null)))
        out.extend(extra or [])
        return out

    T18_PRIMARY = _facts("'A'", "41", 1, one_hex, one_len, False)
    T18_READ_BASIS = (PRE_BASIS + "：写后整表有序回读（ORDER BY id），"
                      + ("BINARY 右补 0x00 到 4 字节" if pad else "VARBINARY 按字节保存不补齐"))

    DISTINCT_BASIS = ("手册 13.3.3：BINARY/VARBINARY 比较与排序基于字节数值，"
                      "全部字节都参与比较，包括 ORDER BY 与 DISTINCT；"
                      "手册 14.19.1 Aggregate Functions：COUNT(DISTINCT expr) 返回不同非 NULL 值的个数")
    HEX_DISTINCT_BASIS = ("HEX() 是字节串到十六进制文本的单射表示，NULL 仍为 NULL："
                          "因此 COUNT(DISTINCT HEX(b)) 与 COUNT(DISTINCT b) 的非 NULL 去重结果一致")
    GROUP_BASIS = ("手册 13.3.3：全部字节都参与比较与分组；"
                   "手册 5.3.4.6 Working with NULL Values：两个 NULL 在 GROUP BY 中被视为相等")
    ORDER_BASIS = ("手册 13.3.3：排序基于字节数值，全部字节都参与；"
                   "手册 5.3.4.6：ORDER BY ... ASC 时 NULL 在最前、DESC 时在最后；"
                   "排序键取 (b, id)，并列值也有确定的次序")
    EQ_BASIS = ("手册 13.3.3：比较基于字节数值，全部字节都参与；"
                "手册 5.3.4.6：不能用 = 等算术比较运算符判断 NULL（与 NULL 比较得到 NULL，不选中任何行）")
    NULLSAFE_BASIS = ("手册 14.4.2 Comparison Functions and Operators：<=> 是 NULL 安全相等，"
                      "与 = 一样做相等比较，但两个操作数都为 NULL 时返回 1、"
                      "只有一个为 NULL 时返回 0，而不是 NULL")

    # ---- 任务 18-1：DISTINCT ----
    add_new("distinct-same-prefix-trailing-zero", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, T18_INSERT, {"affected": 5}, "write",
             basis="五行 INSERT 影响 5 行：NULL、空串、'A'、X'4100'、X'410000'"),
        step(kit, READ_ID, t18_read_rows(), "read", basis=T18_READ_BASIS),
        step(kit, "SELECT COUNT(DISTINCT b) FROM t", count(2 if pad else 4), "read",
             basis=DISTINCT_BASIS),
        step(kit, "SELECT COUNT(DISTINCT HEX(b)) FROM t", count(2 if pad else 4), "read",
             basis=DISTINCT_BASIS + "；" + HEX_DISTINCT_BASIS),
        step(kit, "SELECT COUNT(*) FROM t WHERE b IS NULL", count(1), "read",
             basis="手册 5.3.4.6：IS NULL 判断 NULL；COUNT(DISTINCT) 不计 NULL，"
                   "因此 NULL 行只能由本步骤确认"),
    ], f"{decl} 写入 NULL、空串、'A'、X'4100'、X'410000' 后：COUNT(DISTINCT b) 为 "
       f"{2 if pad else 4}"
       + ("（BINARY 把 'A'、X'4100'、X'410000' 都补齐为 41000000，三行同值）" if pad
          else "（VARBINARY 不补齐，41 / 4100 / 410000 各不相同）")
       + "，COUNT(DISTINCT HEX(b)) 相同，IS NULL 行数为 1。",
        mode="strict",
        atoms=_case_atoms("m4", "select", "with-other-column"),
        subject_atoms=_subject(),
        extra_bindings=t18_written_bindings(),
        resolved=_resolved(decl, 4, T18_PRIMARY, additional=t18_additional_facts(),
                           note="去重结果（COUNT）不写入 resolved；主输入为 'A'"))

    # ---- 任务 18-2：GROUP BY ----
    def group_rows():
        if pad:
            groups = [(None, None, 1), (4, "00000000", 1), (4, "41000000", 3)]
        else:
            groups = [(None, None, 1), (0, "", 1), (1, "41", 1), (2, "4100", 1), (3, "410000", 1)]
        out = []
        for length, hexv, cnt in groups:
            out.append([kit.nullcell() if length is None else kit.intcell(length),
                        kit.nullcell() if hexv is None else kit.strcell(hexv),
                        kit.intcell(cnt)])
        return {"rows": out}

    add_new("group-by-same-prefix-trailing-zero", [
        step(kit, DDL, {}, "define", basis=DDL_BASIS),
        step(kit, T18_INSERT, {"affected": 5}, "write",
             basis="五行 INSERT 影响 5 行：NULL、空串、'A'、X'4100'、X'410000'"),
        step(kit, READ_ID, t18_read_rows(), "read", basis=T18_READ_BASIS),
        step(kit, "SELECT OCTET_LENGTH(b), HEX(b), COUNT(*) FROM t "
                  "GROUP BY b, OCTET_LENGTH(b), HEX(b) ORDER BY OCTET_LENGTH(b), HEX(b)",
             group_rows(), "read",
             basis=GROUP_BASIS + "；排序键 (OCTET_LENGTH(b), HEX(b)) 对每个分组唯一，"
                                 "不依赖未指定的分组次序"),
        step(kit, "SELECT COUNT(*) FROM (SELECT b FROM t GROUP BY b) AS g",
             count(3 if pad else 5), "read",
             basis=GROUP_BASIS + "：分组数 = 不同字节值个数 + NULL 组"),
    ], f"{decl} 写入 NULL、空串、'A'、X'4100'、X'410000' 后按 b 分组："
       + ("NULL、00000000、41000000 三组，计数分别为 1、1、3" if pad
          else "NULL、空串、41、4100、410000 五组，计数各为 1")
       + f"；分组数为 {3 if pad else 5}。",
        mode="strict",
        atoms=_case_atoms("m4", "select", "with-other-column"),
        subject_atoms=_subject(),
        extra_bindings=t18_written_bindings(),
        resolved=_resolved(decl, 4, T18_PRIMARY, additional=t18_additional_facts(),
                           note="分组计数不写入 resolved；主输入为 'A'"))

    # ---- 任务 18-3：ORDER BY（完整排序键） ----
    if pad:
        add_new("order-by-same-prefix-trailing-zero", [
            step(kit, DDL, {}, "define", basis=DDL_BASIS),
            step(kit, T18_INSERT, {"affected": 5}, "write",
                 basis="五行 INSERT 影响 5 行：NULL、空串、'A'、X'4100'、X'410000'"),
            step(kit, READ_ID, t18_read_rows(), "read", basis=T18_READ_BASIS),
            step(kit, "SELECT id, HEX(b) FROM t ORDER BY b ASC, id ASC",
                 {"rows": [[kit.intcell(1), kit.nullcell()],
                           [kit.intcell(2), kit.strcell("00000000")],
                           [kit.intcell(3), kit.strcell("41000000")],
                           [kit.intcell(4), kit.strcell("41000000")],
                           [kit.intcell(5), kit.strcell("41000000")]]}, "read",
                 basis=ORDER_BASIS + "：BINARY(4) 的存储值都是 4 字节，字节次序可直接推导"),
            step(kit, "SELECT id, HEX(b) FROM t ORDER BY b DESC, id DESC",
                 {"rows": [[kit.intcell(5), kit.strcell("41000000")],
                           [kit.intcell(4), kit.strcell("41000000")],
                           [kit.intcell(3), kit.strcell("41000000")],
                           [kit.intcell(2), kit.strcell("00000000")],
                           [kit.intcell(1), kit.nullcell()]]}, "read",
                 basis=ORDER_BASIS + "：DESC 时 NULL 在最后，并列值按 id DESC 排"),
        ], "BINARY(4) 写入 NULL、空串、'A'、X'4100'、X'410000' 后按 (b, id) 排序："
           "ASC 为 NULL、00000000、41000000×3（并列行按 id 升序），"
           "DESC 为 41000000×3（并列行按 id 降序）、00000000、NULL。",
            mode="strict",
            atoms=_case_atoms("m4", "select", "with-other-column"),
            subject_atoms=_subject(),
            extra_bindings=t18_written_bindings(),
            resolved=_resolved(decl, 4, T18_PRIMARY, additional=t18_additional_facts(),
                               note="排序结果不写入 resolved；主输入为 'A'"))
    else:
        add_new("order-by-same-prefix-trailing-zero", [
            step(kit, DDL, {}, "define", basis=DDL_BASIS),
            step(kit, T18_INSERT, {"affected": 5}, "write",
                 basis="五行 INSERT 影响 5 行：NULL、空串、'A'、X'4100'、X'410000'"),
            step(kit, READ_ID, t18_read_rows(), "read", basis=T18_READ_BASIS),
            step(kit, "SELECT id FROM t ORDER BY b ASC, id ASC LIMIT 1",
                 {"rows": [[kit.intcell(1)]]}, "read",
                 basis="手册 5.3.4.6：ORDER BY ... ASC 时 NULL 在最前；"
                       "本例只有一行 NULL，因此 (b, id) 完整排序键下的首行就是 id=1"),
            step(kit, "SELECT id, HEX(b) FROM t ORDER BY b ASC, id ASC", None, "read",
                 basis="非 NULL 行的存储长度各不相同（0/1/2/3 字节），"
                       "手册 13.3.3 只说明排序基于字节数值，未规定长度不同的二进制串谁先谁后，"
                       "本步骤按观察记录"),
            step(kit, "SELECT id, HEX(b) FROM t ORDER BY b DESC, id DESC", None, "read",
                 basis="同上：DESC 的非 NULL 次序同样依赖长度不同的二进制串的比较规则，"
                       "按观察记录"),
        ], "VARBINARY(4) 写入 NULL、空串、'A'、X'4100'、X'410000' 后："
           "按 (b, id) 升序的首行是 NULL 行（id=1，手册可判）；"
           "长度不同的非 NULL 值之间的排序次序手册未覆盖，只作观察。",
            expect="either", mode="strict",
            notes=("本例的观察值（长度不同的非 NULL 值在 ASC / DESC 下的实际次序）不在模块源码里写死："
                   "一次性隔离实例上的实际结果记录在 reviews/fix-03/batch2/w18-probe-new.json，"
                   "只作观察，不得据此反填判据"),
            no_criterion_reason=("手册 13.3.3 只说明 BINARY/VARBINARY 的比较与排序基于字节数值、"
                                 "全部字节都参与比较，没有规定长度不同的二进制串（如 41 与 4100）"
                                 "之间的先后；该行为无法独立推导，本例的非 NULL 排序步骤不设判据"),
            atoms=_case_atoms("m4", "select", "with-other-column"),
            subject_atoms=_subject(),
            extra_bindings=t18_written_bindings(),
            resolved=_resolved(decl, 4, T18_PRIMARY, additional=t18_additional_facts(),
                               note="本例为观察用例：resolved 只记录手册补齐规则可推导的存储字节，"
                                    "排序结果不写入 resolved；主输入为 'A'"))

    # ---- 任务 18-4 / 18-5：普通相等（=）与 NULL 安全比较（<=>）分开成例 ----
    if pad:
        EQ_TARGETS = [
            ("X'41000000'", "41000000", 4, "trailing-zero", "exact", "trailing", 3),
            ("X'00000000'", "00000000", 4, "zero-only", "exact", "only-zero", 1),
        ]
    else:
        EQ_TARGETS = [
            ("X''", "", 0, "empty-string", "shorter", "none", 1),
            ("X'41'", "41", 1, "hex-literal", "shorter", "none", 1),
            ("X'4100'", "4100", 2, "trailing-zero", "shorter", "trailing", 1),
            ("X'410000'", "410000", 3, "trailing-zero", "shorter", "trailing", 1),
        ]

    def equality_case(slug, operator, basis, null_count, self_count, statement):
        steps = [
            step(kit, DDL, {}, "define", basis=DDL_BASIS),
            step(kit, T18_INSERT, {"affected": 5}, "write",
                 basis="五行 INSERT 影响 5 行：NULL、空串、'A'、X'4100'、X'410000'"),
            step(kit, READ_ID, t18_read_rows(), "read", basis=T18_READ_BASIS),
        ]
        operand_bindings = []
        operand_facts = []
        for index, (lit, hexv, n, vtype, rel, zero, expected_count) in enumerate(EQ_TARGETS):
            no = len(steps) + 1
            steps.append(step(
                kit, f"SELECT COUNT(*) FROM t WHERE b {operator} {lit}", count(expected_count),
                "read",
                basis=basis + f"；比较操作数 {lit} 与存储值等长（{n} 字节），按字节比较"))
            operand_bindings.append(_input_binding(
                f"input-operand{index + 1}", lit, vtype, n, rel, zero, [f"s{no:02d}"],
                note=f"仅作为 {operator} 的比较操作数，未写入表"))
            operand_facts.append(_facts(lit, hexv, n, None, None, None))
        null_no = len(steps) + 1
        steps.append(step(kit, f"SELECT COUNT(*) FROM t WHERE b {operator} NULL",
                          count(null_count), "read",
                          basis=basis + "；操作数为 NULL"))
        self_no = len(steps) + 1
        steps.append(step(kit, f"SELECT COUNT(*) FROM t WHERE b {operator} b",
                          count(self_count), "read",
                          basis=basis + "；自身比较：NULL 行是否被选中"))
        add_new(slug, steps, statement, mode="strict",
                atoms=_case_atoms("m4", "select", "with-other-column"),
                subject_atoms=_subject(),
                extra_bindings=t18_written_bindings() + operand_bindings,
                resolved=_resolved(decl, 4, T18_PRIMARY,
                                   additional=t18_additional_facts(operand_facts),
                                   note="比较结果（匹配行数）不写入 resolved；主输入为 'A'，"
                                        "比较操作数没有存储值"))

    equality_case(
        "equality-ordinary-same-prefix-trailing-zero", "=", EQ_BASIS, 0, 4,
        f"{decl} 写入 NULL、空串、'A'、X'4100'、X'410000' 后的普通相等（=）："
        + ("b = X'41000000' 匹配 3 行、b = X'00000000' 匹配 1 行" if pad
           else "b = X''、b = X'41'、b = X'4100'、b = X'410000' 各匹配 1 行")
        + "；b = NULL 匹配 0 行，b = b 匹配 4 行（NULL 行不匹配）。")

    equality_case(
        "equality-null-safe-same-prefix-trailing-zero", "<=>", NULLSAFE_BASIS, 1, 5,
        f"{decl} 写入 NULL、空串、'A'、X'4100'、X'410000' 后的 NULL 安全比较（<=>）："
        + ("b <=> X'41000000' 匹配 3 行、b <=> X'00000000' 匹配 1 行" if pad
           else "b <=> X''、b <=> X'41'、b <=> X'4100'、b <=> X'410000' 各匹配 1 行")
        + "；b <=> NULL 匹配 1 行，b <=> b 匹配 5 行（NULL 行也匹配）。")

    return items, seq
