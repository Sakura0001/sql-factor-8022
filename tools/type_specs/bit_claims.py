"""T-type-bit 的 5 条收窄结论（fix-04 C03 交付，fix-05 05-03 迁入正式源码）。

本模块是**正式来源**：tools/type_specs/bit_deep.py 的 deep_claims() 直接从这里读取，
不再依赖 reviews/ 目录里的临时实施脚本（独立审计验证：缺少审计文件时 BIT 结论会从 27 条静默降到 22 条）。

内容与原 reviews/fix-04/C/sc1_bit_claims.py 一致（判据全部来自计划里执行前写入的 step.basis 与
8.0.22 源码/手册，不来自实测反填）。
"""
from __future__ import annotations

PACKAGE = "T-type-bit"

# 判据来源（全部来自计划里执行前写入的 step.basis，不来自实测反填）
BASIS_HEX = ("8.0.22 源码 sql/item_strfunc.cc:3303-3317（Item_func_hex::val_str_ascii：result_type() 非 "
             "STRING_RESULT 时用 longlong2str(dec, ans, 16)，无前导零）与同一函数 3319-3330（字符串分支 "
             "octet2hex，每字节两位）+ sql/field.h:4518（Field_bit::result_type() = INT_RESULT）；"
             "手册 §12.8 HEX 的数值分支与字符串分支、§11.1.5 BIT(M) 占用 (M+7)/8 字节。"
             "判据在执行前写入计划（step.basis），与 8.0.22 实测逐行比对。")
BASIS_CHARSET = ("手册 §10.8.5：二进制串的字符集与排序规则名为 binary；"
                 "判据在执行前写入计划（step.basis）。")
BASIS_INT = ("手册 §11.1.5：写入 BIT(M) 的值不足 M 位时左补零（整数 5 → 00000101）；"
             "回读按 HEX 的数值分支推出（源码依据见 hex-branch-and-byte-length-by-width）。"
             "判据在执行前写入计划（step.basis）。")
BASIS_TOO_WIDE = ("8.0.22 源码 sql/field.cc:8616-8637（Field_bit::store：值超过 M 位时 "
                  "set_warning(ER_DATA_TOO_LONG) 并返回 TYPE_WARN_OUT_OF_RANGE；严格模式下该告警升级为 "
                  "错误 1406）+ 手册 §5.1.11 SQL Modes。判据在执行前写入计划（step.basis）。")
BASIS_NULL = ("手册 §11.1.5 / §12.8：NULL 参与 HEX、OCTET_LENGTH 与算术运算的结果均为 NULL；"
              "b IS NULL 为 1；CHARSET/COLLATION 仍为 binary。判据在执行前写入计划（step.basis）。")

# 步骤选择器片段
PREPARE_STEPS = [
    {"step": "s01", "expect_phase": "define", "sql_contains": "CREATE TABLE t (b BIT(", "use": "prepare"},
    {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES", "use": "prepare"},
]
CONTRAST_READ = {"step": "s03", "expect_phase": "read",
                 "sql_contains": "SELECT HEX(b), HEX(CAST(b AS BINARY)), OCTET_LENGTH(b), b + 0 FROM t",
                 "criterion_keys": ["rows"], "use": "support"}
CHARSET_OBSERVE = {"step": "s04", "expect_phase": "observe",
                   "sql_contains": "SELECT CHARSET(b), COLLATION(b) FROM t LIMIT 1",
                   "criterion_keys": ["rows"], "use": "support"}

CONTRAST_SCENARIOS = [
    ("scn.T-type-bit.bit-hex-contrast-m1", "BIT(1)", "b'0'、b'1'", 1),
    ("scn.T-type-bit.bit-hex-contrast-m8", "BIT(8)", "b'0'、b'1'、b'10101010'、b'11111111'", 1),
    ("scn.T-type-bit.bit-hex-contrast-m9", "BIT(9)", "b'0'、b'1'、b'111111111'", 2),
    ("scn.T-type-bit.bit-hex-contrast-m64", "BIT(64)", "b'0'、b'1'、64 位全 1", 8),
]

CLAIMS = [
    {
        "slug": "hex-branch-and-byte-length-by-width",
        "statement": (
            "在 BIT(1)、BIT(8)、BIT(9) 与 BIT(64) 上，同一行的 HEX(b) 与 HEX(CAST(b AS BINARY)) 给出两种十六进制："
            "前者按数值输出、没有前导零，后者按 (M+7)/8 字节逐字节输出两位十六进制。"
            "BIT(1) 的 b'0' 为 '0' 与 '00'；BIT(8) 的 b'0' 为 '0' 与 '00'、b'1' 为 '1' 与 '01'；"
            "BIT(9) 的 b'0' 为 '0' 与 '0000'、b'111111111' 为 '1FF' 与 '01FF'；"
            "BIT(64) 的 b'0' 为 '0' 与 '0000000000000000'、b'1' 为 '1' 与 '0000000000000001'。"
            "同一查询的 OCTET_LENGTH(b) 分别为 1、1、2、8，b + 0 为位串对应的数值。"),
        "conditions": {
            "declarations": "BIT(1) / BIT(8) / BIT(9) / BIT(64)",
            "inputs": "b'0'、b'1'、b'10101010'、b'11111111'、b'111111111'、64 位全 1",
            "sql": "SELECT HEX(b), HEX(CAST(b AS BINARY)), OCTET_LENGTH(b), b + 0 FROM t ORDER BY b + 0",
            "sql_mode": "实例默认",
        },
        "status": "verified",
        "independent_criterion": True,
        "criterion": BASIS_HEX,
        "assertion_scope": "behavior",
        "evidence": [
            {"select": {"scenario_id": scen},
             "steps": PREPARE_STEPS + [dict(CONTRAST_READ)],
             "note": f"{decl}（{inputs}）：s01 建表、s02 写入为准备步骤；s03 的 rows 判据逐行断言 "
                     f"HEX(b)、HEX(CAST(b AS BINARY))、OCTET_LENGTH(b)={nbytes} 与 b + 0。"}
            for scen, decl, inputs, nbytes in CONTRAST_SCENARIOS
        ],
        "notes": [
            "本结论只断言 s03 查询里的四列；同一用例的 s04（CHARSET/COLLATION）由 charset-and-collation-binary 承担。",
            "与既有的 hex-leading-zeros（conflict）记录的是同一现象的两面：那条结论保留「按字符串参数推出的 '00' 与实测 '0' 不一致」的分歧登记，本结论用另一条独立判据链（数值分支 + 字符串分支对照）给出可复算的实测事实，不改写也不消除那条分歧。",
            "未覆盖：BIT(M) 的 M 只测了 1、8、9、64 四种；(M+7)/8 的换算只在这四种宽度上得到验证。",
        ],
    },
    {
        "slug": "charset-and-collation-binary",
        "statement": "BIT(1)、BIT(8)、BIT(9) 与 BIT(64) 列的 CHARSET(b) 与 COLLATION(b) 均为 binary。",
        "conditions": {
            "declarations": "BIT(1) / BIT(8) / BIT(9) / BIT(64)",
            "sql": "SELECT CHARSET(b), COLLATION(b) FROM t LIMIT 1",
            "sql_mode": "实例默认",
        },
        "status": "verified",
        "independent_criterion": True,
        "criterion": BASIS_CHARSET,
        "assertion_scope": "declaration",
        "evidence": [
            {"select": {"scenario_id": scen},
             "steps": PREPARE_STEPS + [dict(CHARSET_OBSERVE)],
             "note": f"{decl}：s04 的 rows 判据断言 CHARSET(b)='binary' 与 COLLATION(b)='binary'。"}
            for scen, decl, _inputs, _nbytes in CONTRAST_SCENARIOS
        ],
        "notes": [
            "assertion_scope=declaration：只引用 define / observe 阶段步骤，不据此推断写入、比较或排序行为。",
        ],
    },
    {
        "slug": "integer-input-left-padded",
        "statement": (
            "向 BIT(8) 写入整数 5（不足 8 位，左补零为 00000101）后，HEX(b) 回读为 '5'（数值分支，无前导零）；"
            "在 bit-integer-input-m8 用例中，同一查询还断言 HEX(CAST(b AS BINARY))='05'、OCTET_LENGTH(b)=1 与 b + 0 = 5。"),
        "conditions": {
            "declaration": "BIT(8)",
            "input": "5（整数）",
            "sql_mode": "strict",
            "readback": "HEX(b) / HEX(CAST(b AS BINARY)) / OCTET_LENGTH(b) / b + 0",
        },
        "status": "verified",
        "independent_criterion": True,
        "criterion": BASIS_INT,
        "assertion_scope": "behavior",
        "evidence": [
            {"select": {"scenario_id": "scn.T-type-bit.bit-integer-input-m8"},
             "steps": PREPARE_STEPS + [dict(CONTRAST_READ)],
             "note": "bit-integer-input-m8：s03 的 rows 判据断言 HEX(b)='5'、HEX(CAST(b AS BINARY))='05'、"
                     "OCTET_LENGTH(b)=1 与 b + 0 = 5。"},
            {"select": {"scenario_id": "scn.T-type-bit.value-boundary",
                        "factors": {"fac.T-type-bit.value": "lvl.T-type-bit.value.integer-input"}},
             "steps": [
                 {"step": "s01", "expect_phase": "define", "sql_contains": "CREATE TABLE t (b BIT(8))",
                  "use": "prepare"},
                 {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES (5)",
                  "use": "prepare"},
                 {"step": "s03", "expect_phase": "read", "sql_contains": "SELECT HEX(b) FROM t",
                  "criterion_keys": ["rows"], "use": "support"},
             ],
             "note": "value-boundary 的 integer-input 用例：s03 的 rows 判据只断言 HEX(b)='5'（该查询没有 "
                     "HEX(CAST(b AS BINARY))、OCTET_LENGTH 与 b + 0 三列），因此本条目只支撑表述的前半句。"},
        ],
        "notes": [
            "本结论与既有 integer-and-overflow-observed（observed、整例级）记录的是同一命题；那条结论的判据说明已由本结论的步骤级证据取代，是否标记被替代由集成人裁定（SC1 无权改写既有结论）。",
        ],
    },
    {
        "slug": "too-wide-value-rejected",
        "statement": ("向 BIT(8) 写入 9 位位串 b'100000000'（严格模式）被拒绝，错误类别为 data_too_long、"
                      "错误号 1406，写入后表内为 0 行。"),
        "conditions": {
            "declaration": "BIT(8)",
            "input": "b'100000000'（9 位）",
            "sql_mode": "strict",
        },
        "status": "verified",
        "independent_criterion": True,
        "criterion": BASIS_TOO_WIDE,
        "assertion_scope": "behavior",
        "evidence": [
            {"select": {"scenario_id": "scn.T-type-bit.bit-too-wide-m8"},
             "steps": [
                 {"step": "s01", "expect_phase": "define", "sql_contains": "CREATE TABLE t (b BIT(8))",
                  "use": "prepare"},
                 {"step": "s02", "expect_phase": "write",
                  "sql_contains": "INSERT INTO t VALUES (b'100000000')",
                  "criterion_keys": ["error_class"], "actual_errno": 1406, "use": "support"},
                 {"step": "s03", "expect_phase": "read", "sql_contains": "SELECT COUNT(*) FROM t",
                  "criterion_keys": ["rows"], "use": "support"},
             ],
             "note": "bit-too-wide-m8：s02 的 error_class 判据断言 data_too_long（实测 errno=1406），"
                     "s03 的 rows 判据断言写入后表内 0 行。"},
            {"select": {"scenario_id": "scn.T-type-bit.value-boundary",
                        "factors": {"fac.T-type-bit.value": "lvl.T-type-bit.value.too-wide"}},
             "steps": [
                 {"step": "s01", "expect_phase": "define", "sql_contains": "CREATE TABLE t (b BIT(8))",
                  "use": "prepare"},
                 {"step": "s02", "expect_phase": "write",
                  "sql_contains": "INSERT INTO t VALUES (b'100000000')",
                  "criterion_keys": ["error_class"], "actual_errno": 1406, "use": "support"},
                 {"step": "s03", "expect_phase": "read", "sql_contains": "SELECT HEX(b) FROM t",
                  "criterion_keys": ["rows_count"], "use": "support"},
             ],
             "note": "value-boundary 的 too-wide 用例：s02 的 error_class 判据断言 data_too_long（实测 "
                     "errno=1406），s03 的 rows_count 判据断言写入后表内 0 行。"},
        ],
        "notes": [
            "只覆盖严格模式；非严格模式下同一输入的表现未在本组用例内。",
            "本结论与既有 integer-and-overflow-observed（observed、整例级）记录的是同一命题；是否标记被替代由集成人裁定。",
        ],
    },
    {
        "slug": "null-value-functions-return-null",
        "statement": ("BIT(8) 列写入 NULL 后，HEX(b)、HEX(CAST(b AS BINARY))、OCTET_LENGTH(b) 与 b + 0 的结果均为 NULL，"
                      "b IS NULL 为 1，CHARSET(b) 与 COLLATION(b) 仍为 binary。"),
        "conditions": {
            "declaration": "BIT(8)（可空）",
            "input": "NULL",
            "sql_mode": "实例默认",
        },
        "status": "verified",
        "independent_criterion": True,
        "criterion": BASIS_NULL,
        "assertion_scope": "behavior",
        "evidence": [
            {"select": {"scenario_id": "scn.T-type-bit.bit-null-m8"},
             "steps": [
                 {"step": "s01", "expect_phase": "define", "sql_contains": "CREATE TABLE t (b BIT(8))",
                  "use": "prepare"},
                 {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES (NULL)",
                  "use": "prepare"},
                 {"step": "s03", "expect_phase": "read",
                  "sql_contains": "SELECT HEX(b), HEX(CAST(b AS BINARY)), OCTET_LENGTH(b), b + 0, b IS NULL,"
                                  " CHARSET(b), COLLATION(b) FROM t",
                  "criterion_keys": ["rows"], "use": "support"},
             ],
             "note": "bit-null-m8：s03 的 rows 判据断言四个表达式均为 NULL、b IS NULL 为 1、"
                     "CHARSET/COLLATION 为 binary。"},
            {"select": {"scenario_id": "scn.T-type-bit.value-boundary",
                        "factors": {"fac.T-type-bit.value": "lvl.T-type-bit.value.null"}},
             "steps": [
                 {"step": "s01", "expect_phase": "define", "sql_contains": "CREATE TABLE t (b BIT(8))",
                  "use": "prepare"},
                 {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES (NULL)",
                  "use": "prepare"},
                 {"step": "s03", "expect_phase": "read", "sql_contains": "SELECT HEX(b) FROM t",
                  "use": "observe"},
             ],
             "note": "value-boundary 的 null 用例：s03 没有独立判据（expected 为 null），只作观察记录，"
                     "不支撑本结论的 verified 状态。"},
        ],
        "notes": [
            "第二条例证的用途是 observe：该用例的 s03 没有独立判据，发布后进入 observed_evidence，不计入支持证据。",
        ],
    },
]


def deep_claims(package: str = PACKAGE):
    """供 tools/type_specs/bit_deep.py 合并的 deep_claims() 实现（SC1 交付的补丁内容）。"""
    if package != PACKAGE:
        return []
    return list(CLAIMS)
