"""utf8、utf8mb3 和 utf8mb4 原名映射。"""
PACKAGE = "T-charset-alias"

CANONICAL_CHARSET = {"utf8": "utf8", "utf8mb3": "utf8", "utf8mb4": "utf8mb4", "latin1": "latin1"}
CANONICAL_COLLATION = {
    "utf8_general_ci": "utf8_general_ci",
    "utf8mb3_general_ci": "utf8_general_ci",
    "utf8mb4_general_ci": "utf8mb4_general_ci",
    "latin1_swedish_ci": "latin1_swedish_ci",
}
CHARSET_WARNINGS = {"utf8": [3719], "utf8mb3": [1287]}
COLLATION_WARNINGS = {"utf8_general_ci": [3778], "utf8mb3_general_ci": [3778]}

BASIS_CHARSET = ("8.0.22 mysys/charset.cc:515-518 把 utf8mb3 映射为 utf8；"
                 "sql/sql_error.cc 对书写名 utf8 推 ER_DEPRECATED_UTF8_ALIAS（推导号 3719），"
                 "对 utf8mb3 推 ER_WARN_DEPRECATED_SYNTAX（推导号 1287）")
BASIS_COLLATION = ("8.0.22 mysys/charset.cc:455-460 把 utf8mb3_ 前缀映射为 utf8_；"
                   "utf8mb3 排序规则推 ER_WARN_DEPRECATED_UTF8MB3_COLLATION（推导号 3778）")


def _default_collation(conn, cs):
    with conn.cursor() as cur:
        cur.execute("SELECT DEFAULT_COLLATE_NAME FROM information_schema.CHARACTER_SETS "
                    "WHERE CHARACTER_SET_NAME = %s", (cs,))
        row = cur.fetchone()
    return row[0] if row else None


def _bindings(kit, case, declared, role_note):
    cid = case["case_id"]
    return [
        kit.binding(cid, "b", "column", "t.b", "subject", ["s01", "s02", "s03", "s04"],
                    decl=declared, primary=True, note=role_note),
        kit.binding(cid, None, "literal", "'A'", "input", ["s02"], slug="literal"),
        kit.binding(cid, None, "table", "t", "context", ["s01"], decl="InnoDB DYNAMIC 单列", slug="table"),
        kit.binding(cid, None, "function_call", "CHARSET / COLLATION / HEX", "observer", ["s03"],
                    slug="observers"),
        kit.binding(cid, None, "metadata", "information_schema.COLUMNS", "observer", ["s04"],
                    slug="columns-metadata"),
        kit.binding(cid, None, "statement", "SHOW CREATE TABLE", "observer", ["s05"], slug="show-create"),
        kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
    ]


def build(conn, kit):
    cases = []
    seq = 1
    for cs in ("utf8", "utf8mb3", "utf8mb4", "latin1"):
        canonical = CANONICAL_CHARSET[cs]
        default_coll = _default_collation(conn, canonical)
        declared = f"VARCHAR(4) CHARACTER SET {cs}"
        expected_create = {"warning_subset": CHARSET_WARNINGS[cs]} if cs in CHARSET_WARNINGS else {}
        steps = [
            kit.step(f"CREATE TABLE t (b {declared}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                     expected_create, "define", basis=BASIS_CHARSET),
            kit.step("INSERT INTO t VALUES ('A')", {}, "write"),
            kit.step("SELECT CHARSET(b), COLLATION(b), HEX(b) FROM t",
                     {"rows": [[kit.strcell(canonical), kit.strcell(default_coll), kit.strcell("41")]]},
                     "read", basis=BASIS_CHARSET),
            kit.step("SELECT CHARACTER_SET_NAME, COLLATION_NAME FROM information_schema.COLUMNS "
                     "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'b'",
                     {"rows": [[kit.strcell(canonical), kit.strcell(default_coll)]]},
                     "observe", basis=BASIS_CHARSET),
            kit.step("SHOW CREATE TABLE t", None, "observe"),
        ]
        case = kit.case(PACKAGE, "charset-name", seq, {
            "fac.T-charset-alias.charset-name": f"lvl.T-charset-alias.charset-name.{cs}",
            "fac.T-charset-alias.collation-name": "lvl.T-charset-alias.collation-name.none",
            "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
            "fac.shared.observer-function": "lvl.shared.observer-function.hex",
        }, steps, expect="success",
            resolved={"declared": declared, "canonical_charset": canonical,
                      "default_collation": default_coll},
            notes=f"书写 {cs}，预期规范名 {canonical}")
        case["bindings"] = _bindings(kit, case, declared, "被测：字符集名映射")
        cases.append(case)
        seq += 1

    for cs, coll in (("utf8", "utf8_general_ci"), ("utf8mb3", "utf8mb3_general_ci"),
                     ("utf8mb4", "utf8mb4_general_ci"), ("latin1", "latin1_swedish_ci")):
        canonical_cs = CANONICAL_CHARSET[cs]
        canonical_coll = CANONICAL_COLLATION[coll]
        declared = f"VARCHAR(4) CHARACTER SET {cs} COLLATE {coll}"
        expected_create = {"warning_subset": COLLATION_WARNINGS[coll]} if coll in COLLATION_WARNINGS else {}
        steps = [
            kit.step(f"CREATE TABLE t (b {declared}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                     expected_create, "define", basis=BASIS_COLLATION),
            kit.step("INSERT INTO t VALUES ('A')", {}, "write"),
            kit.step("SELECT CHARSET(b), COLLATION(b), HEX(b) FROM t",
                     {"rows": [[kit.strcell(canonical_cs), kit.strcell(canonical_coll), kit.strcell("41")]]},
                     "read", basis=BASIS_COLLATION),
            kit.step("SELECT CHARACTER_SET_NAME, COLLATION_NAME FROM information_schema.COLUMNS "
                     "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'b'",
                     {"rows": [[kit.strcell(canonical_cs), kit.strcell(canonical_coll)]]},
                     "observe", basis=BASIS_COLLATION),
            kit.step("SHOW CREATE TABLE t", None, "observe"),
        ]
        coll_slug = coll.replace("_", "-")
        case = kit.case(PACKAGE, "collation-name", seq, {
            "fac.T-charset-alias.charset-name": f"lvl.T-charset-alias.charset-name.{cs}",
            "fac.T-charset-alias.collation-name": f"lvl.T-charset-alias.collation-name.{coll_slug}",
            "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
            "fac.shared.observer-function": "lvl.shared.observer-function.hex",
        }, steps, expect="success",
            resolved={"declared": declared, "canonical_charset": canonical_cs,
                      "canonical_collation": canonical_coll},
            notes=f"书写 {cs} / {coll}")
        case["bindings"] = _bindings(kit, case, declared, "被测：排序规则名映射")
        cases.append(case)
        seq += 1

    steps = [
        kit.step("SELECT CHARACTER_SET_NAME FROM information_schema.CHARACTER_SETS "
                 "WHERE CHARACTER_SET_NAME IN ('utf8','utf8mb3','utf8mb4','latin1') "
                 "ORDER BY CHARACTER_SET_NAME",
                 {"rows": [[kit.strcell("latin1")], [kit.strcell("utf8")], [kit.strcell("utf8mb4")]]},
                 "read", basis=BASIS_CHARSET),
        kit.step("SELECT COUNT(*) FROM information_schema.COLLATIONS WHERE COLLATION_NAME LIKE 'utf8mb3%'",
                 {"rows": [[kit.intcell(0)]]}, "read", basis=BASIS_COLLATION),
        kit.step("SHOW CHARACTER SET LIKE 'utf8%'", None, "observe"),
        kit.step("SELECT COLLATION_NAME, CHARACTER_SET_NAME, ID FROM information_schema.COLLATIONS "
                 "WHERE COLLATION_NAME IN ('utf8_general_ci','utf8mb3_general_ci') ORDER BY COLLATION_NAME",
                 None, "observe"),
    ]
    case = kit.case(PACKAGE, "metadata-query", seq, {
        "fac.T-charset-alias.charset-name": "lvl.T-charset-alias.charset-name.utf8mb3",
        "fac.T-charset-alias.collation-name": "lvl.T-charset-alias.collation-name.utf8mb3-general-ci",
        "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
    }, steps, expect="success",
        resolved={"query": "CHARACTER_SETS / COLLATIONS 名称清单"},
        notes="元数据中是否列出 utf8mb3 名称")
    cid = case["case_id"]
    case["bindings"] = [
        kit.binding(cid, None, "metadata", "information_schema.CHARACTER_SETS / COLLATIONS", "subject",
                    ["s01", "s02", "s04"], primary=True, slug="charset-metadata",
                    note="被测：元数据中的名称清单"),
        kit.binding(cid, None, "statement", "SHOW CHARACTER SET", "observer", ["s03"], slug="show-charset"),
        kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
    ]
    cases.append(case)
    return cases
