"""插入前读取 NEW.g 的版本复核（含 NEW.b 控制组）。"""
PACKAGE = "O-trigger-read-new-gen"

TYPES = [("binary-4", "BINARY(4)"), ("varbinary-4", "VARBINARY(4)")]
STORAGES = [("virtual", "VIRTUAL"), ("stored", "STORED")]
REFS = [("g", "NEW.g"), ("b", "NEW.b")]

BASIS = ("手册 CREATE TRIGGER 限制通过 NEW/OLD 引用生成列；8.0.45 快照在同一写法下建触发器与插入均成功，"
         "标记为待复核。本包在 8.0.22 上重新取证：g 引用按 conflict 登记，b 引用为控制组")
BASIS_CONTROL = "BEFORE INSERT 触发器读取 NEW.b 是常规用法，应成功且 @seen 等于写入值"

# fix-04 A04：分歧用例（引用 NEW.g）的目标声明依据。编号见 reviews/fix-04/A/A02-basis.md。
BASIS_G_TARGET = (
    "；fix-04 A04 目标声明：目标步骤 s03（CREATE TRIGGER … SET @seen = NEW.g）按 S1/S2 声明为 "
    "define 阶段 success（8.0.22 解析期不检查生成列，没有拒绝分支）；手册 M1 主张限制，方向相反，"
    "按 R1 记录为 direction_divergence，知识状态保持 conflict。"
    "state_checks：s04 affected=1 与 s05 rows_count=1 依据 S2/S4/R3；"
    "s07 写后回读 HEX(b)/HEX(g) 依据 KB1a/KB1b/KB4(M4)/R2/R3。"
)
BASIS_G_FINAL_VALUE = (
    "KB1a/KB1b + KB4(M4)：b 为 VARBINARY(4)，写入 X'41' 不补齐、不裁剪；"
    "g 由生成表达式 (b) 决定，g 为 BINARY(4) 时右补 0x00 到声明长度，g 为 VARBINARY(4) 时不补齐。"
    "只断言普通列与生成列的最终值，不断言触发器内读到的 NEW.g"
)
PENDING_G = [
    {"proposition_id": "P2", "proposition_type": "P-fire",
     "reason": "触发器是否被调用、调用几次：唯一观测量 @seen 与 NEW.g 的取值纠缠，"
               "且只插入 1 行、没有与 NEW.g 无关的计数观测量，无独立判据"},
    {"proposition_id": "P3", "proposition_type": "P-in-trigger",
     "reason": "触发器体执行时刻 NEW.g 的具体字节：按 R3 与硬性规则一律无独立判据，"
               "实测值只能作为观察记录"},
    {"proposition_id": "P6", "proposition_type": "P-final",
     "reason": "information_schema.TRIGGERS.ACTION_STATEMENT 为触发器体原文：依据库无对应条目，"
               "按 R4 不得凭实测反填"},
]


def build(conn, kit):
    cases = []
    seq = 1
    for type_slug, type_decl in TYPES:
        for storage_slug, storage_sql in STORAGES:
            for ref_slug, ref_sql in REFS:
                g_decl = f"g {type_decl} GENERATED ALWAYS AS (b) {storage_sql}"
                g_hex = "41000000" if type_slug == "binary-4" else "41"
                if ref_slug == "b":
                    steps = [
                        kit.step(f"CREATE TABLE t (b VARBINARY(4), {g_decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                                 {}, "define", basis=BASIS_CONTROL),
                        kit.step("SET @seen = NULL", {}, "write"),
                        kit.step(f"CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = {ref_sql}",
                                 {}, "define", basis=BASIS_CONTROL),
                        kit.step("INSERT INTO t(b) VALUES (X'41')", {}, "write"),
                        kit.step("SELECT HEX(@seen), HEX(b), HEX(g) FROM t",
                                 {"rows": [[kit.strcell("41"), kit.strcell("41"), kit.strcell(g_hex)]]},
                                 "read", basis=BASIS_CONTROL),
                        kit.step("SELECT ACTION_STATEMENT FROM information_schema.TRIGGERS "
                                 "WHERE TRIGGER_SCHEMA = DATABASE() AND TRIGGER_NAME = 'tr'",
                                 None, "observe"),
                    ]
                    expect, conflict_expect, conflict_basis = "success", None, None
                else:
                    steps = [
                        kit.step(f"CREATE TABLE t (b VARBINARY(4), {g_decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                                 None, "define"),
                        kit.step("SET @seen = NULL", None, "write"),
                        kit.step(f"CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = {ref_sql}",
                                 None, "define"),
                        kit.step("INSERT INTO t(b) VALUES (X'41')", None, "write"),
                        kit.step("SELECT HEX(@seen), HEX(b), HEX(g) FROM t", None, "read"),
                        kit.step("SELECT ACTION_STATEMENT FROM information_schema.TRIGGERS "
                                 "WHERE TRIGGER_SCHEMA = DATABASE() AND TRIGGER_NAME = 'tr'",
                                 None, "observe"),
                        # fix-04 A04：写后只读普通列与生成列的最终值（P-final），
                        # 避开 s05 里与 P-in-trigger 纠缠的 @seen；显式依赖 s04（INSERT）。
                        kit.step("SELECT HEX(b), HEX(g) FROM t",
                                 {"rows": [[kit.strcell("41"), kit.strcell(g_hex)]]},
                                 "read", basis=BASIS_G_FINAL_VALUE),
                    ]
                    steps[-1]["requires"] = [4]
                    expect, conflict_expect, conflict_basis = "conflict", {"outcome": "reject"}, BASIS
                case = kit.case(PACKAGE, f"read-new-{ref_slug}-{type_slug}-{storage_slug}", seq, {
                    "fac.O-trigger-read-new-gen.generated-type":
                        f"lvl.O-trigger-read-new-gen.generated-type.{type_slug}",
                    "fac.O-trigger-read-new-gen.storage":
                        f"lvl.O-trigger-read-new-gen.storage.{storage_slug}",
                    "fac.O-trigger-read-new-gen.new-reference":
                        f"lvl.O-trigger-read-new-gen.new-reference.{ref_slug}",
                    "fac.shared.column-type": "lvl.shared.column-type.varbinary-4",
                    "fac.shared.input-value": "lvl.shared.input-value.letter-a",
                    "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
                    "fac.shared.observer-function": "lvl.shared.observer-function.hex",
                }, steps, expect=expect, conflict_expect=conflict_expect, conflict_basis=conflict_basis,
                    resolved={"g_decl": g_decl, "reference": ref_sql, "expected_g_hex": g_hex},
                    notes=f"{g_decl}；触发器读取 {ref_sql}")
                cid = case["case_id"]
                if ref_slug == "g":
                    # fix-04 A04：把 A02 工作表中有独立判据的命题写成可判定的目标声明。
                    case["conflict_target"] = {
                        "step": f"{cid}.s03",
                        "phase": "define",
                        "outcome": "success",
                        "sql_contains": f"CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW "
                                        f"SET @seen = {ref_sql}",
                        "state_checks": [
                            {"step": f"{cid}.s04", "phase": "write",
                             "expected": {"affected": 1}},
                            {"step": f"{cid}.s05", "phase": "read",
                             "expected": {"rows_count": 1}},
                            {"step": f"{cid}.s07", "phase": "read",
                             "expected": {"rows": [[kit.strcell("41"), kit.strcell(g_hex)]]}},
                        ],
                    }
                    case["conflict_basis"] = BASIS + BASIS_G_TARGET
                    case["notes"] += ("；fix-04 A04：目标 s03 按 S1/S2 声明 success（手册 M1 方向相反）；"
                                      "s07 为新增写后回读步骤（KB1a/KB1b/KB4）；"
                                      "P2/P3/P6 无独立判据，保持待裁，见 conflict_pending_propositions")
                    case["conflict_pending_propositions"] = PENDING_G
                case["bindings"] = [
                    kit.binding(cid, None, "trigger", "tr", "subject", ["s03", "s04", "s05"],
                                decl=f"BEFORE INSERT … SET @seen = {ref_sql}", primary=True,
                                slug="trigger-tr", note="被测：触发器中读取 NEW 列"),
                    kit.binding(cid, "g", "column", "t.g", "context", ["s01"], decl=g_decl,
                                note="固定前提：生成列定义"),
                    kit.binding(cid, "b", "column", "t.b", "input", ["s04"], decl="VARBINARY(4)",
                                note="写入入口"),
                    kit.binding(cid, None, "literal", "X'41'", "input", ["s04"], slug="literal"),
                    kit.binding(cid, None, "session_var", "@seen", "observer", ["s02", "s05"],
                                slug="seen-var", note="观察变量"),
                    kit.binding(cid, None, "table", "t", "context", ["s01"], decl="InnoDB DYNAMIC",
                                slug="table"),
                    kit.binding(cid, None, "metadata", "information_schema.TRIGGERS", "observer", ["s06"],
                                slug="triggers-metadata"),
                    kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
                ]
                cases.append(case)
                seq += 1
    return cases
