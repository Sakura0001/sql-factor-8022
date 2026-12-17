"""BIT 深度对照用例（fix-03 任务 23）。

原先这些用例是手工追加在 scenarios/8022/T-type-bit/plugin.py 里的；
`tools/type_author.py` 会用模板覆盖插件，因此把它们移到深度模块中，
由 `tools/type_specs/deep_registry.py` 统一注册，重新生成插件后不会丢失。
"""
from __future__ import annotations

PACKAGE = "T-type-bit"
DEEP_PACKAGE = PACKAGE
DEEP_PACKAGES = {PACKAGE: {}}

# ---------------------------------------------------------------------------
# fix-03 任务 23：BIT 的 HEX / 字节表示 / 数值对照（编号 2001 起，私有区段）
#
# 背景：cas.T-type-bit.value-boundary.0008（lvl.T-type-bit.value.zero）按「字符串参数每字节两位
# 十六进制」预期 HEX(b)='00'，8.0.22 实测为 '0'，该用例按 mismatch 原样保留，判据不移动。
# 本段新增**独立用例**，用另一条判据链断言同一事实，并按位宽拆分：
#   - HEX(b) 走数值分支：8.0.22 源码 sql/item_strfunc.cc:3303-3317（Item_func_hex::val_str_ascii 在
#     args[0]->result_type() != STRING_RESULT 时用 longlong2str(dec, ans, 16)，无前导零；
#     文件 SHA256 4205b68f0a075726ca7e6d461558da890ad655931b980a8e0a756c6c9d4fabfb）；
#     sql/field.h:4518 class Field_bit 的 result_type() 返回 INT_RESULT
#     （SHA256 36b8e33571fd5a5152659f033cf064407f90589860c10d36731361fc0a58f308）。
#   - HEX(CAST(b AS BINARY)) 走字符串分支（同函数 3319-3330 octet2hex，每字节两位，含前导零）。
#   - 手册 §12.8 HEX：数值参数等价 CONV(N,10,16)；字符串参数每字节两位十六进制。
#   - 手册 §11.1.5 BIT：赋值不足 M 位时左补零；BIT(M) 占 (M+7)/8 字节。
#   - 手册 §10.8.5：二进制串的字符集与排序规则名为 binary。
# 源码只作候选判据：以上取值已在 8.0.22 一次性隔离实例上实测确认
# （reviews/fix-03/batch3/l23-probe.json，未写 evidence/）。
# ---------------------------------------------------------------------------

STRICT_MODE = ("'STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
               "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION'")

BIT_BASIS_HEX = (
    "8.0.22 源码 sql/item_strfunc.cc:3303-3317（Item_func_hex::val_str_ascii：result_type() 非 "
    "STRING_RESULT 时 longlong2str(dec, ans, 16)，无前导零）+ sql/field.h:4518（Field_bit::"
    "result_type() = INT_RESULT）；手册 §12.8 HEX 数值分支等价 CONV(N,10,16)；"
    "源码为候选判据，已在 8.0.22 隔离实例实测确认")
BIT_BASIS_CAST = (
    "8.0.22 源码 sql/item_strfunc.cc:3319-3330（同一函数的字符串分支 octet2hex，每字节两位）；"
    "CAST(b AS BINARY) 使参数成为二进制字符串；手册 §12.8 HEX 字符串分支；"
    "源码为候选判据，已在 8.0.22 隔离实例实测确认")
BIT_BASIS_LEN = "手册 §11.1.5 Bit-Value Type：BIT(M) 占用 (M+7)/8 字节；OCTET_LENGTH 返回字节数"
BIT_BASIS_NUM = ("手册 §11.1.5：赋值不足 M 位时左补零；位串到数值的映射可独立推出，b+0 返回该数值")
BIT_BASIS_CHARSET = "手册 §10.8.5：二进制串（BINARY/VARBINARY/BLOB）的字符集与排序规则名为 binary"
BIT_BASIS_TOO_WIDE = (
    "8.0.22 源码 sql/field.cc:8616-8637（Field_bit::store：值超过 M 位时 set_warning(ER_DATA_TOO_LONG) "
    "并返回 TYPE_WARN_OUT_OF_RANGE；严格模式下该告警升级为错误 1406，文件 SHA256 "
    "df19fcb09bd8cc79796a12f267e63409a357b05d6495e4a2fa6c3691bc8b8655）+ 手册 §5.1.11 SQL Modes；"
    "源码为候选判据，已在 8.0.22 隔离实例实测确认（errno=1406）")
BIT_BASIS_INT_INPUT = (
    "手册 §11.1.5：写入 BIT(M) 的值不足 M 位时左补零（整数 5 → 00000101）；"
    "回读按 HEX 数值分支推出（源码见 BIT_BASIS_HEX）；已在 8.0.22 隔离实例实测确认")

_ALL_ONES_64 = "b'" + "1" * 64 + "'"


def _num_hex(value):
    """HEX 数值分支：无前导零的大写十六进制（longlong2str(..., 16)）。"""
    return format(value, "X")


def _byte_hex(value, nbytes):
    """HEX 字符串分支：按 (M+7)/8 字节逐字节两位大写十六进制。"""
    return value.to_bytes(nbytes, "big").hex().upper()


def _contrast_rows(kit, width, values):
    nbytes = (width + 7) // 8
    rows = []
    for value in values:
        rows.append([kit.strcell(_num_hex(value)),
                     kit.strcell(_byte_hex(value, nbytes)),
                     kit.intcell(nbytes),
                     kit.intcell(value)])
    return rows


def _bit_contrast_cases(kit):
    """BIT 对照用例：2001-2007。"""
    cases = []
    seq = 2001

    def add(slug, factors, steps, expect, resolved, notes, session=None, reject_step=None,
            scope="behavior", asserted=None):
        nonlocal seq
        case = kit.case(PACKAGE, slug, seq, factors, steps, expect=expect,
                        session=session or {}, resolved=resolved, notes=notes)
        case["assertion_scope"] = scope
        case["asserted_steps"] = asserted or [i for i, s in enumerate(steps, 1)
                                              if s.get("expected") is not None]
        if reject_step:
            case["reject_step"] = reject_step
        cid = case["case_id"]
        all_steps = [f"s{i:02d}" for i in range(1, len(steps) + 1)]
        case["bindings"] = [
            kit.binding(cid, "b", "column", "t.b", "subject", all_steps,
                        decl=resolved["declaration"], primary=True,
                        note="被测：BIT 列的 HEX / 字节表示 / 数值对照"),
            kit.binding(cid, None, "table", "t", "context", ["s01"], decl="InnoDB DYNAMIC 单列",
                        slug="table"),
            kit.binding(cid, None, "function_call",
                        "HEX / CAST / OCTET_LENGTH / CHARSET / COLLATION", "observer", all_steps,
                        slug="observers", note="辅助：回读与核对调用"),
            kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
        ]
        cases.append(case)
        seq += 1
        return case

    special_factor = {"fac.T-type-bit.special": "lvl.T-type-bit.special.hex-vs-octet-length",
                      "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default"}

    # 2001-2004：按位宽拆分的 HEX / 字节 / 数值对照
    for width, literals in (
        (1, [("b'0'", 0), ("b'1'", 1)]),
        (8, [("b'0'", 0), ("b'1'", 1), ("b'10101010'", 170), ("b'11111111'", 255)]),
        (9, [("b'0'", 0), ("b'1'", 1), ("b'111111111'", 511)]),
        (64, [("b'0'", 0), ("b'1'", 1), (_ALL_ONES_64, 2 ** 64 - 1)]),
    ):
        decl = f"BIT({width})"
        values = [v for _, v in literals]
        steps = [
            kit.step(f"CREATE TABLE t (b {decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
                     basis=f"手册 §11.1.5：BIT(M) 的 M 范围为 1..64；{decl} 可建"),
            kit.step("INSERT INTO t VALUES (" + "), (".join(l for l, _ in literals) + ")",
                     {"affected": len(literals)}, "write",
                     basis="手册 §11.1.5：不足 M 位的位串左补零；单条语句写入多行"),
            kit.step("SELECT HEX(b), HEX(CAST(b AS BINARY)), OCTET_LENGTH(b), b + 0 FROM t "
                     "ORDER BY b + 0",
                     {"rows": _contrast_rows(kit, width, sorted(values))}, "read",
                     basis=f"{BIT_BASIS_HEX}；{BIT_BASIS_CAST}；{BIT_BASIS_LEN}；{BIT_BASIS_NUM}"),
            kit.step("SELECT CHARSET(b), COLLATION(b) FROM t LIMIT 1",
                     {"rows": [[kit.strcell("binary"), kit.strcell("binary")]]}, "observe",
                     basis=BIT_BASIS_CHARSET),
        ]
        add(f"bit-hex-contrast-m{width}", dict(special_factor), steps, "success",
            {"declaration": decl, "width": width, "literals": [l for l, _ in literals],
             "expected_bytes": (width + 7) // 8},
            f"{decl} 的 HEX(b) / HEX(CAST(b AS BINARY)) / OCTET_LENGTH(b) / b+0 对照"
            f"（数值分支无前导零，字符串分支按 {(width + 7) // 8} 字节补零）")

    # 2005：整数输入
    steps = [
        kit.step("CREATE TABLE t (b BIT(8)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
                 basis="手册 §11.1.5：BIT(8) 可建"),
        kit.step("INSERT INTO t VALUES (5)", {}, "write", basis=BIT_BASIS_INT_INPUT),
        kit.step("SELECT HEX(b), HEX(CAST(b AS BINARY)), OCTET_LENGTH(b), b + 0 FROM t",
                 {"rows": [[kit.strcell("5"), kit.strcell("05"), kit.intcell(1), kit.intcell(5)]]},
                 "read", basis=f"{BIT_BASIS_INT_INPUT}；{BIT_BASIS_CAST}；{BIT_BASIS_LEN}"),
    ]
    add("bit-integer-input-m8",
        {"fac.T-type-bit.value": "lvl.T-type-bit.value.integer-input",
         "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.strict"},
        steps, "success",
        {"declaration": "BIT(8)", "literal": "5", "stored_bits": "00000101"},
        "BIT(8) 写入整数 5：HEX(b)='5'（数值分支）、HEX(CAST(b AS BINARY))='05'、OCTET_LENGTH=1、b+0=5",
        session={"sql_mode": STRICT_MODE})

    # 2006：超过 M 位的位串（严格模式被拒）+ 独立状态回查
    steps = [
        kit.step("CREATE TABLE t (b BIT(8)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
                 basis="手册 §11.1.5：BIT(8) 可建"),
        kit.step("INSERT INTO t VALUES (b'100000000')", {"error_class": "data_too_long"}, "write",
                 basis=BIT_BASIS_TOO_WIDE),
        kit.step("SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(0)]]}, "read",
                 basis="被拒绝的写入不产生行：表保持为空"),
    ]
    steps[2]["requires"] = []
    steps[2]["independent"] = True
    add("bit-too-wide-m8",
        {"fac.T-type-bit.value": "lvl.T-type-bit.value.too-wide",
         "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.strict"},
        steps, "reject",
        {"declaration": "BIT(8)", "literal": "b'100000000'", "bits": 9},
        "BIT(8) 写入 9 位位串：严格模式被拒（错误类别 data_too_long = 1406），表保持为空",
        session={"sql_mode": STRICT_MODE}, reject_step=2, asserted=[1, 2, 3])

    # 2007：NULL
    steps = [
        kit.step("CREATE TABLE t (b BIT(8)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define",
                 basis="手册 §11.1.5：BIT(8) 可建"),
        kit.step("INSERT INTO t VALUES (NULL)", {"affected": 1}, "write",
                 basis="可空列写入 NULL 不报错且影响 1 行"),
        kit.step("SELECT HEX(b), HEX(CAST(b AS BINARY)), OCTET_LENGTH(b), b + 0, b IS NULL, "
                 "CHARSET(b), COLLATION(b) FROM t",
                 {"rows": [[kit.nullcell(), kit.nullcell(), kit.nullcell(), kit.nullcell(),
                            kit.intcell(1), kit.strcell("binary"), kit.strcell("binary")]]},
                 "read",
                 basis="手册 §11.1.5 / §12.8：NULL 参与 HEX、OCTET_LENGTH 与算术运算的结果均为 NULL；"
                       "b IS NULL 为 1；CHARSET/COLLATION 仍为 binary"),
    ]
    add("bit-null-m8",
        {"fac.T-type-bit.value": "lvl.T-type-bit.value.null",
         "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default"},
        steps, "success",
        {"declaration": "BIT(8)", "literal": "NULL"},
        "BIT(8) 写入 NULL：HEX/CAST/OCTET_LENGTH/b+0 均为 NULL，b IS NULL=1，CHARSET/COLLATION=binary")
    return cases


def deep_cases(catalog, kit):
    if (catalog or {}).get("package") != DEEP_PACKAGE:
        return []
    return _bit_contrast_cases(kit)


def deep_factors(package=DEEP_PACKAGE):
    """用例使用 catalog 中已有的 fac.T-type-bit.value 等级，无需新增深度因子。"""
    return []


def deep_claims(package=DEEP_PACKAGE):
    """BIT 的 5 条收窄结论（HEX 双分支、字符集、整数输入、超宽、NULL）。

    fix-05 05-03：结论来源迁入正式源码 tools/type_specs/bit_claims.py。
    **缺少正式来源时必须显式失败**，不得静默少发布结论（独立审计验证过的退化）。
    """
    from tools.type_specs import bit_claims

    if package != bit_claims.PACKAGE:
        return []
    if not bit_claims.CLAIMS:
        raise RuntimeError("tools/type_specs/bit_claims.py 没有任何结论，拒绝静默少发布")
    return list(bit_claims.CLAIMS)
