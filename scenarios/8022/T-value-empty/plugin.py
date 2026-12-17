"""NULL、空串和零字节的身份（VARBINARY(8) 单值）。"""
PACKAGE = "T-value-empty"

SAMPLES = [
    ("null-literal", "NULL", "null"),
    ("empty-string", "''", "empty"),
    ("empty-hex", "X''", "empty"),
    ("zero-byte-hex", "X'00'", "zero-byte"),
    ("digit-text", "'0'", "digit-text"),
    ("integer-zero", "0", "integer-zero"),
]

# (IS NULL, OCTET_LENGTH, HEX, b = '')
EXPECT = {
    "null": (1, None, None, None),
    "empty": (0, 0, "", 1),
    "zero-byte": (0, 1, "00", 0),
    "digit-text": (0, 1, "30", 0),
    "integer-zero": (0, 1, "30", 0),
}

BASIS = ("VARBINARY 按原字节保存；SQL NULL 与零长度字节串不同；"
         "整数写入二进制列按隐式转换存为文本（候选依据：手册 string-literals / binary-varbinary）")


def _rows(kit, kind):
    is_null, olen, hexv, eq = EXPECT[kind]
    return [[kit.intcell(is_null),
             kit.nullcell() if olen is None else kit.intcell(olen),
             kit.nullcell() if hexv is None else kit.strcell(hexv),
             kit.nullcell() if eq is None else kit.intcell(eq)]]


def _bindings(kit, case, literal):
    cid = case["case_id"]
    return [
        kit.binding(cid, "b", "column", "t.b", "subject", ["s02", "s03"],
                    decl="VARBINARY(8) NULL", primary=True, note="被测：写入值的身份"),
        kit.binding(cid, None, "literal", literal, "input", ["s02"], slug="literal"),
        kit.binding(cid, None, "table", "t", "context", ["s01"], decl="InnoDB DYNAMIC 单列", slug="table"),
        kit.binding(cid, None, "function_call", "IS NULL / OCTET_LENGTH / HEX / =", "observer", ["s03"],
                    slug="observers"),
        kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
    ]


def build(conn, kit):
    cases = []
    seq = 1
    for slug, literal, kind in SAMPLES:
        steps = [
            kit.step("CREATE TABLE t (b VARBINARY(8) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
            kit.step(f"INSERT INTO t VALUES ({literal})", {}, "write"),
            kit.step("SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), b = '' FROM t",
                     {"rows": _rows(kit, kind)}, "read", basis=BASIS),
        ]
        case = kit.case(PACKAGE, "single-value", seq, {
            "fac.T-value-empty.input-syntax": f"lvl.T-value-empty.input-syntax.{slug}",
            "fac.shared.input-value": f"lvl.shared.input-value.{kind}",
            "fac.shared.column-type": "lvl.shared.column-type.varbinary-8",
            "fac.shared.column-nullability": "lvl.shared.column-nullability.nullable",
            "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
        }, steps, expect="success",
            resolved={"literal": literal, "value_kind": kind},
            notes=f"写入 {literal}")
        case["bindings"] = _bindings(kit, case, literal)
        cases.append(case)
        seq += 1

    rows = []
    for slug, literal, kind in SAMPLES:
        is_null, olen, hexv, eq = EXPECT[kind]
        rows.append([kit.intcell(seq_i) for seq_i in [len(rows) + 1]] +
                    [kit.intcell(is_null),
                     kit.nullcell() if olen is None else kit.intcell(olen),
                     kit.nullcell() if hexv is None else kit.strcell(hexv),
                     kit.nullcell() if eq is None else kit.intcell(eq)])
    steps = [
        kit.step("CREATE TABLE t (id INT PRIMARY KEY, b VARBINARY(8) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                 {}, "define"),
        kit.step("INSERT INTO t VALUES (1, NULL), (2, ''), (3, X''), (4, X'00'), (5, '0'), (6, 0)", {}, "write"),
        kit.step("SELECT id, b IS NULL, OCTET_LENGTH(b), HEX(b), b = '' FROM t ORDER BY id",
                 {"rows": rows}, "read", basis=BASIS),
    ]
    case = kit.case(PACKAGE, "all-samples", seq, {
        "fac.T-value-empty.input-syntax": "lvl.T-value-empty.input-syntax.null-literal",
        "fac.shared.input-value": "lvl.shared.input-value.null",
        "fac.shared.column-type": "lvl.shared.column-type.varbinary-8",
        "fac.shared.column-nullability": "lvl.shared.column-nullability.nullable",
        "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
    }, steps, expect="success",
        resolved={"literals": [s[1] for s in SAMPLES]},
        notes="六个样本同表保存，核对逐行身份与顺序")
    case["bindings"] = _bindings(kit, case, "多值 INSERT")
    cases.append(case)
    return cases
