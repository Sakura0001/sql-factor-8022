"""二进制生成列普通二级索引四格试点。"""
PACKAGE = "O-gen-index-pilot"

STORAGES = [("virtual", "VIRTUAL"), ("stored", "STORED")]
PATHS = [("create", "建表时 KEY i(g)"), ("alter", "建表后 ALTER ADD INDEX")]

BASIS = ("生成列可建普通二级索引；写入 A 后改 B，g 随 b 变化；"
         "新旧谓词分别命中 1 行与 0 行；STATISTICS 中存在 i(g) 且为非唯一索引"
         "（候选依据：手册 create-table-generated-columns / create-index）")


def build(conn, kit):
    cases = []
    seq = 1
    for storage_slug, storage_sql in STORAGES:
        for path_slug, path_desc in PATHS:
            g_decl = f"g BINARY(4) GENERATED ALWAYS AS (b) {storage_sql}"
            if path_slug == "create":
                steps = [kit.step(f"CREATE TABLE t (b VARBINARY(4), {g_decl}, KEY i(g)) "
                                  "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define", basis=BASIS)]
            else:
                steps = [
                    kit.step(f"CREATE TABLE t (b VARBINARY(4), {g_decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                             {}, "define", basis=BASIS),
                    kit.step("ALTER TABLE t ADD INDEX i(g)", {}, "define", basis=BASIS),
                ]
            steps += [
                kit.step("INSERT INTO t(b) VALUES ('A')", {}, "write"),
                kit.step("SELECT HEX(b), HEX(g) FROM t",
                         {"rows": [[kit.strcell("41"), kit.strcell("41000000")]]}, "read", basis=BASIS),
                kit.step("UPDATE t SET b = 'B'", {}, "write"),
                kit.step("SELECT HEX(g) FROM t",
                         {"rows": [[kit.strcell("42000000")]]}, "read", basis=BASIS),
                kit.step("SELECT COUNT(*) FROM t WHERE g = X'42000000'",
                         {"rows": [[kit.intcell(1)]]}, "read", basis=BASIS),
                kit.step("SELECT COUNT(*) FROM t WHERE g = X'41000000'",
                         {"rows": [[kit.intcell(0)]]}, "read", basis=BASIS),
                kit.step("SELECT INDEX_NAME, COLUMN_NAME, NON_UNIQUE FROM information_schema.STATISTICS "
                         "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' "
                         "ORDER BY INDEX_NAME, SEQ_IN_INDEX",
                         {"rows": [[kit.strcell("i"), kit.strcell("g"), kit.intcell(1)]]},
                         "observe", basis=BASIS),
                kit.step("SELECT IS_VISIBLE FROM information_schema.STATISTICS "
                         "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't'", None, "observe"),
            ]
            case = kit.case(PACKAGE, f"index-{storage_slug}-{path_slug}", seq, {
                "fac.O-gen-index-pilot.storage": f"lvl.O-gen-index-pilot.storage.{storage_slug}",
                "fac.O-gen-index-pilot.index-path": f"lvl.O-gen-index-pilot.index-path.{path_slug}",
                "fac.shared.column-type": "lvl.shared.column-type.varbinary-4",
                "fac.shared.input-value": "lvl.shared.input-value.letter-a",
                "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
                "fac.shared.observer-function": "lvl.shared.observer-function.hex",
            }, steps, expect="success",
                resolved={"g_decl": g_decl, "index_path": path_desc},
                notes=f"{storage_sql} + {path_desc}")
            cid = case["case_id"]
            def ids(pred):
                return [f"s{i:02d}" for i, st in enumerate(steps, 1) if pred(st)]
            define_ids = ids(lambda st: st["phase"] == "define")
            write_ids = ids(lambda st: st["phase"] == "write")
            read_ids = ids(lambda st: st["phase"] == "read")
            stat_ids = ids(lambda st: "STATISTICS" in st["sql"])
            case["bindings"] = [
                kit.binding(cid, "g", "column", "t.g", "subject",
                            define_ids + write_ids + read_ids[:2],
                            decl=g_decl, primary=True, note="被测：生成列及其索引定义路径"),
                kit.binding(cid, "g", "column", "t.g", "observer", read_ids, decl=g_decl,
                            note="同一列同时是观察目标"),
                kit.binding(cid, "b", "column", "t.b", "input", define_ids + write_ids,
                            decl="VARBINARY(4)", note="生成列来源与写入入口"),
                kit.binding(cid, "b", "column", "t.b", "context", ["all"], decl="VARBINARY(4)",
                            note="固定前提"),
                kit.binding(cid, None, "index", "t.i", "context", define_ids + stat_ids,
                            decl="KEY i(g) 普通单列二级索引", slug="index-i"),
                kit.binding(cid, None, "literal", "'A' / 'B'", "input", write_ids, slug="literal"),
                kit.binding(cid, None, "table", "t", "context", define_ids, decl="InnoDB DYNAMIC",
                            slug="table"),
                kit.binding(cid, None, "function_call", "HEX / COUNT", "observer", read_ids,
                            slug="observers"),
                kit.binding(cid, None, "metadata", "information_schema.STATISTICS", "observer",
                            stat_ids, slug="statistics"),
                kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
            ]
            cases.append(case)
            seq += 1
    return cases
