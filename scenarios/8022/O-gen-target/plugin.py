"""生成列结果类型和存储方式（CREATE 路径，无索引）。"""
PACKAGE = "O-gen-target"

TYPES = [("binary-4", "BINARY(4)"), ("varbinary-4", "VARBINARY(4)")]
STORAGES = [("virtual", "VIRTUAL"), ("stored", "STORED"), ("omitted", "")]
INPUTS = [("letter-a", "'A'", b"A"), ("empty", "''", b""), ("null", "NULL", None)]

BASIS = ("生成列按声明类型保存：BINARY(4) 短值补 0x00 至 4 字节，VARBINARY(4) 按原字节；"
         "NULL 输入得到 NULL；省略存储词时默认 VIRTUAL（候选依据：手册 create-table-generated-columns）")


def expected_rows(kit, type_slug, raw):
    if raw is None:
        return [[kit.nullcell(), kit.nullcell(), kit.nullcell(), kit.nullcell()]]
    if type_slug == "binary-4":
        stored = raw.ljust(4, b"\x00")
    else:
        stored = raw
    return [[kit.strcell(raw.hex().upper()), kit.strcell(stored.hex().upper()),
             kit.intcell(len(raw)), kit.intcell(len(stored))]]


def build(conn, kit):
    cases = []
    seq = 1
    for type_slug, type_decl in TYPES:
        for storage_slug, storage_sql in STORAGES:
            for input_slug, literal, raw in INPUTS:
                g_decl = f"g {type_decl} GENERATED ALWAYS AS (b) {storage_sql}".strip()
                extra = "VIRTUAL GENERATED" if storage_slug in ("virtual", "omitted") else "STORED GENERATED"
                steps = [
                    kit.step(f"CREATE TABLE t (b VARBINARY(4), {g_decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                             {}, "define", basis=BASIS),
                    kit.step(f"INSERT INTO t(b) VALUES ({literal})", {}, "write"),
                    kit.step("SELECT HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM t",
                             {"rows": expected_rows(kit, type_slug, raw)}, "read", basis=BASIS),
                    kit.step("SELECT EXTRA FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
                             "AND TABLE_NAME = 't' AND COLUMN_NAME = 'g'",
                             {"rows": [[kit.strcell(extra)]]}, "observe", basis=BASIS),
                    kit.step("SELECT GENERATION_EXPRESSION FROM information_schema.COLUMNS "
                             "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'g'",
                             None, "observe"),
                ]
                case = kit.case(PACKAGE, f"target-{type_slug}", seq, {
                    "fac.O-gen-target.result-type": f"lvl.O-gen-target.result-type.{type_slug}",
                    "fac.O-gen-target.storage": f"lvl.O-gen-target.storage.{storage_slug}",
                    "fac.shared.input-value": f"lvl.shared.input-value.{input_slug}",
                    "fac.shared.column-type": "lvl.shared.column-type.varbinary-4",
                    "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
                    "fac.shared.observer-function": "lvl.shared.observer-function.hex",
                }, steps, expect="success",
                    resolved={"g_decl": g_decl, "literal": literal,
                              "expected_extra": extra},
                    notes=f"{g_decl} 写入 {literal}")
                cid = case["case_id"]
                case["bindings"] = [
                    kit.binding(cid, "g", "column", "t.g", "subject",
                                ["s01", "s02", "s03", "s04", "s05"], decl=g_decl, primary=True,
                                note="被测：生成列结果类型与存储方式"),
                    kit.binding(cid, "g", "column", "t.g", "observer", ["s03", "s04", "s05"], decl=g_decl,
                                note="同一列同时是被观察对象"),
                    kit.binding(cid, "b", "column", "t.b", "input", ["s01", "s02"], decl="VARBINARY(4)",
                                note="生成列表达式来源"),
                    kit.binding(cid, "b", "column", "t.b", "context", ["all"], decl="VARBINARY(4)",
                                note="固定前提：源列类型"),
                    kit.binding(cid, None, "literal", literal, "input", ["s02"], slug="literal"),
                    kit.binding(cid, None, "table", "t", "context", ["s01"],
                                decl="InnoDB DYNAMIC 两列", slug="table"),
                    kit.binding(cid, None, "function_call", "HEX / OCTET_LENGTH", "observer", ["s03"],
                                slug="observers"),
                    kit.binding(cid, None, "metadata", "information_schema.COLUMNS", "observer",
                                ["s04", "s05"], slug="columns-metadata"),
                    kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
                ]
                cases.append(case)
                seq += 1
    return cases
