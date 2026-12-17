"""定长与变长的短值保存（BINARY(4) / VARBINARY(4)）。"""
PACKAGE = "T-binary-padding"

SAMPLES = [
    ("null", "NULL", None),
    ("empty", "''", b""),
    ("space", "' '", b" "),
    ("zero-byte", "X'00'", b"\x00"),
    ("letter-a", "'A'", b"A"),
    ("trailing-zero", "X'4100'", b"A\x00"),
    ("trailing-space", "X'4120'", b"A "),
    ("embedded-zero", "X'410042'", b"A\x00B"),
    ("four-bytes", "X'41424344'", b"ABCD"),
]

TYPES = [("binary-4", "BINARY(4)", 4), ("varbinary-4", "VARBINARY(4)", None)]

BASIS = ("BINARY(M) 短值以 0x00 右补至 M 字节；VARBINARY 按原字节保存；"
         "SQL NULL 保持 NULL（候选依据：手册 binary-varbinary）")


def _stored(kind, raw, width):
    if raw is None:
        return None
    if kind == "binary-4":
        return raw.ljust(width, b"\x00")
    return raw


def build(conn, kit):
    cases = []
    seq = 1
    for type_slug, decl, width in TYPES:
        for sample_slug, literal, raw in SAMPLES:
            stored = _stored(type_slug, raw, width or 4)
            if stored is None:
                rows = [[kit.intcell(1), kit.nullcell(), kit.nullcell(), kit.nullcell()]]
            else:
                rows = [[kit.intcell(0), kit.intcell(len(stored)),
                         kit.strcell(stored.hex().upper()),
                         kit.strcell(stored[-1:].hex().upper()) if stored else kit.strcell("")]]
            steps = [
                kit.step(f"CREATE TABLE t (b {decl} NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
                kit.step(f"INSERT INTO t VALUES ({literal})", {}, "write"),
                kit.step("SELECT b IS NULL, OCTET_LENGTH(b), HEX(b), HEX(SUBSTRING(b, -1, 1)) FROM t",
                         {"rows": rows}, "read", basis=BASIS),
            ]
            case = kit.case(PACKAGE, f"padding-{type_slug}", seq, {
                "fac.T-binary-padding.sample": f"lvl.T-binary-padding.sample.{sample_slug}",
                "fac.shared.column-type": f"lvl.shared.column-type.{type_slug}",
                "fac.shared.column-nullability": "lvl.shared.column-nullability.nullable",
                "fac.shared.input-value": f"lvl.shared.input-value.{sample_slug}",
                "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
                "fac.shared.observer-function": "lvl.shared.observer-function.hex",
            }, steps, expect="success",
                resolved={"literal": literal, "declared": decl,
                          "input_bytes": None if raw is None else raw.hex().upper()},
                notes=f"{decl} 写入 {literal}")
            cid = case["case_id"]
            case["bindings"] = [
                kit.binding(cid, "b", "column", "t.b", "subject", ["s01", "s02", "s03"],
                            decl=f"{decl} NULL", primary=True, note="被测：保存后的字节"),
                kit.binding(cid, None, "literal", literal, "input", ["s02"], slug="literal"),
                kit.binding(cid, None, "table", "t", "context", ["s01"], decl="InnoDB DYNAMIC 单列", slug="table"),
                kit.binding(cid, None, "function_call", "HEX / OCTET_LENGTH / SUBSTRING / IS NULL",
                            "observer", ["s03"], slug="observers"),
                kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
            ]
            cases.append(case)
            seq += 1
    return cases
