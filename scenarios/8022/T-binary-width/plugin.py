"""BINARY 声明宽度与写满。"""
PACKAGE = "T-binary-width"

WIDTHS = [
    ("omitted", None, "no_criterion"),
    ("w0", 0, "success"),
    ("w1", 1, "success"),
    ("w4", 4, "success"),
    ("w127", 127, "success"),
    ("w254", 254, "success"),
    ("w255", 255, "success"),
    ("w256", 256, "reject"),
]

BASIS = ("BINARY(M) 最多 255 字节；写满后 OCTET_LENGTH 等于 M 且与同宽输入等值"
         "（候选依据：手册 binary-varbinary / column-count-limit）")


def build(conn, kit):
    cases = []
    seq = 1
    for slug, width, expect in WIDTHS:
        decl = "BINARY" if width is None else f"BINARY({width})"
        create_sql = f"CREATE TABLE t (b {decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC"
        if expect == "success":
            steps = [
                kit.step(create_sql, {}, "define", basis=BASIS),
                kit.step(f"INSERT INTO t VALUES (REPEAT('A', {width}))", {}, "write"),
                kit.step("SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t",
                         {"rows": [[kit.intcell(width), kit.intcell(1)]]}, "read", basis=BASIS),
                kit.step("SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH "
                         "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
                         "AND TABLE_NAME = 't' AND COLUMN_NAME = 'b'",
                         {"rows": [[kit.strcell(f"binary({width})"), kit.strcell("YES"),
                                    kit.intcell(width), kit.intcell(width)]]}, "observe", basis=BASIS),
            ]
        elif expect == "reject":
            steps = [
                kit.step(create_sql, {"errno": 1074}, "define", basis=BASIS),
                kit.step(f"INSERT INTO t VALUES (REPEAT('A', {width}))", None, "write"),
                kit.step("SELECT OCTET_LENGTH(b) FROM t", None, "read"),
                kit.step("SELECT COLUMN_TYPE FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
                         "AND TABLE_NAME = 't' AND COLUMN_NAME = 'b'", None, "observe"),
            ]
        else:
            steps = [
                kit.step(create_sql, None, "define"),
                kit.step("INSERT INTO t VALUES ('A')", None, "write"),
                kit.step("SELECT OCTET_LENGTH(b), HEX(b) FROM t", None, "read"),
                kit.step("SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH "
                         "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
                         "AND TABLE_NAME = 't' AND COLUMN_NAME = 'b'", None, "observe"),
            ]
        case = kit.case(PACKAGE, "declared-width", seq, {
            "fac.T-binary-width.declared-width": f"lvl.T-binary-width.declared-width.{slug}",
            "fac.shared.column-nullability": "lvl.shared.column-nullability.nullable",
            "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
            "fac.shared.observer-function": "lvl.shared.observer-function.octet-length",
        }, steps, expect=expect,
            no_criterion_reason="省略长度时的行为没有独立依据，先记录观察" if expect == "no_criterion" else None,
            resolved={"declared": decl, "width": width},
            notes=f"声明 {decl}")
        cid = case["case_id"]
        case["bindings"] = [
            kit.binding(cid, "b", "column", "t.b", "subject", ["s01", "s02", "s03", "s04"],
                        decl=decl, primary=True, note="被测：声明宽度与写满"),
            kit.binding(cid, None, "literal", f"REPEAT('A', {width})" if width is not None else "'A'",
                        "input", ["s02"], slug="literal"),
            kit.binding(cid, None, "table", "t", "context", ["s01"],
                        decl="InnoDB DYNAMIC 单列无显式主键", slug="table"),
            kit.binding(cid, None, "function_call", "OCTET_LENGTH / REPEAT / HEX", "observer",
                        ["s03", "s04"], slug="observers"),
            kit.binding(cid, None, "metadata", "information_schema.COLUMNS", "observer", ["s04"],
                        slug="columns-metadata"),
            kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
        ]
        cases.append(case)
        seq += 1
    return cases
