"""VARBINARY 行宽上界与可空性。"""
PACKAGE = "T-binary-varwidth"

WIDTHS = [
    ("omitted", None, False),
    ("w0", 0, True),
    ("w1", 1, True),
    ("w255", 255, True),
    ("w256", 256, True),
    ("w32766", 32766, True),
    ("w65531", 65531, False),
    ("w65532", 65532, False),
    ("w65533", 65533, False),
    ("w65534", 65534, False),
    ("w65535", 65535, False),
    ("w65536", 65536, False),
]

NULLABILITY = [("nullable", "NULL", "YES"), ("not-null", "NOT NULL", "NO")]

BASIS = ("VARBINARY(M) 上界与行大小限制随可空性变化；边界点没有独立依据，"
         "按相邻成败点记录（候选依据：手册 column-count-limit）")


# ---------------------------------------------------------------------------
# fix-04 A06：诊断观测（diagnostics_empty）的正例与同一会话的 Note/Warning/Error 对照。
# 依据（独立于实测）：
#   D1 手册 SHOW WARNINGS：「SHOW WARNINGS displays information about the conditions
#      resulting from execution of the most recent nondiagnostic statement in the current
#      session」「SHOW COUNT(*) WARNINGS ... displays the total number of errors, warnings,
#      and notes」→ 不产生条件的语句，诊断总数应为 0（diagnostics_empty）。
#   D2 手册 DROP TABLE：「With IF EXISTS, no error occurs for nonexisting tables. ...
#      generates a NOTE for each table that does not exist」；NOTE 错误号 1051 =
#      ER_BAD_TABLE_ERROR（8.0.22 include/mysqld_error.h）。
#   D3 手册 SQL Mode / Strict SQL Mode：非严格或 IGNORE 时无效或缺失的值被转成最近有效值
#      或隐式默认值，「MySQL generates a warning rather than an error」；NULL 写入 NOT NULL 列
#      的错误号 1048 见手册同页示例。
#   D4 错误号 1146 = ER_NO_SUCH_TABLE（8.0.22 include/mysqld_error.h）。
DIAG_FACTOR = {
    "factor_id": "fac.T-binary-varwidth.diagnostics-capture",
    "name": "诊断观测形态",
    "unit": "none",
    "value_type": "enum",
    "applicable_when": "单条非诊断语句执行后，本会话诊断区（错误/警告/提示）的形态",
    "value_rule": None,
    "levels_generated": False,
    "source": [{"type": "manual",
                "url": "https://dev.mysql.com/doc/refman/8.0/en/show-warnings.html",
                "note": "诊断区反映最近一条非诊断语句产生的条件；SHOW COUNT(*) WARNINGS 给出总数"}],
    "status": "candidate",
    "note": "fix-04 A06 新增：用于区分「零诊断」「有 Note」「有 Warning」「有 Error」",
    "levels": [
        {"level_id": "lvl.T-binary-varwidth.diagnostics-capture.zero-after-plain",
         "slug": "zero-after-plain", "value": "无任何诊断（总数 0）", "value_rule": None,
         "class": "enum", "boundary": False, "unit": "none", "note": "D1"},
        {"level_id": "lvl.T-binary-varwidth.diagnostics-capture.note-1051",
         "slug": "note-1051", "value": "产生 Note 1051", "value_rule": None,
         "class": "enum", "boundary": False, "unit": "none", "note": "D2"},
        {"level_id": "lvl.T-binary-varwidth.diagnostics-capture.warning-1048",
         "slug": "warning-1048", "value": "产生 Warning 1048", "value_rule": None,
         "class": "enum", "boundary": False, "unit": "none", "note": "D3"},
        {"level_id": "lvl.T-binary-varwidth.diagnostics-capture.error-1146",
         "slug": "error-1146", "value": "产生 Error 1146", "value_rule": None,
         "class": "enum", "boundary": False, "unit": "none", "note": "D4"},
    ],
}


def _diag_cases(kit, seq):
    """两个诊断观测用例：正例（零诊断）与同一会话的 Note/Warning/Error 对照。"""
    out = []
    create_sql = "CREATE TABLE t (b VARBINARY(1) NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC"
    base_factors = {
        "fac.T-binary-varwidth.declared-width": "lvl.T-binary-varwidth.declared-width.w1",
        "fac.shared.column-nullability": "lvl.shared.column-nullability.nullable",
        "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
    }

    steps = [
        kit.step(create_sql, {}, "define"),
        kit.step("INSERT INTO t VALUES (X'41')",
                 {"affected": 1, "diagnostics_empty": True}, "write",
                 basis="D1：定长写入不产生条件，诊断总数应为 0"),
        kit.step("SELECT HEX(b), OCTET_LENGTH(b) FROM t",
                 {"rows": [[kit.strcell("41"), kit.intcell(1)]], "diagnostics_empty": True},
                 "read", basis="D1：查询不产生条件，且上一条语句的诊断已被本语句清空；"
                               "HEX() 返回字符串（手册 HEX() 返回十六进制字符串表示）"),
    ]
    case = kit.case(PACKAGE, "diag-zero-after-plain", seq, dict(
        base_factors,
        **{"fac.T-binary-varwidth.diagnostics-capture":
           "lvl.T-binary-varwidth.diagnostics-capture.zero-after-plain"}),
        steps, expect="success",
        resolved={"declared": "VARBINARY(1) NULL", "width": 1,
                  "diagnostics": "zero-after-plain"},
        notes="fix-04 A06：diagnostics_empty 正例（依据 D1）")
    cid = case["case_id"]
    case["bindings"] = [
        kit.binding(cid, "b", "column", "t.b", "subject", ["s01", "s02", "s03"],
                    decl="VARBINARY(1) NULL", primary=True, note="被测：诊断区形态"),
        kit.binding(cid, None, "literal", "X'41'", "input", ["s02"], slug="literal"),
        kit.binding(cid, None, "table", "t", "context", ["s01"],
                    decl="InnoDB DYNAMIC 单列无显式主键", slug="table"),
        kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
    ]
    out.append(case)

    steps = [
        kit.step("CREATE TABLE t (b VARBINARY(1) NOT NULL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
                 {}, "define"),
        kit.step("INSERT INTO t VALUES (X'41')",
                 {"affected": 1, "diagnostics_empty": True}, "write",
                 basis="D1：定长写入不产生条件"),
        kit.step("DROP TABLE IF EXISTS diag_missing_note",
                 {"diagnostic_codes": [1051]}, "observe",
                 basis="D2：IF EXISTS 对不存在的表产生 Note 1051"),
        kit.step("SELECT HEX(b), OCTET_LENGTH(b) FROM t",
                 {"rows": [[kit.strcell("41"), kit.intcell(1)]], "diagnostics_empty": True},
                 "read", basis="D1：上一条语句的 Note 不属于本语句，诊断区应为空；"
                               "HEX() 返回字符串（手册 HEX() 返回十六进制字符串表示）"),
        kit.step("INSERT IGNORE INTO t VALUES (NULL)",
                 {"warning_subset": [1048]}, "write",
                 basis="D3：IGNORE 把 NOT NULL 违例降级为 Warning 1048"),
        kit.step("SELECT * FROM diag_missing_table", {"errno": 1146}, "read",
                 basis="D4：不存在的表报 Error 1146"),
    ]
    case = kit.case(PACKAGE, "diag-controls-note-warning-error", seq + 1, dict(
        base_factors,
        **{"fac.shared.column-nullability": "lvl.shared.column-nullability.not-null",
           "fac.T-binary-varwidth.diagnostics-capture":
           "lvl.T-binary-varwidth.diagnostics-capture.note-1051"}),
        steps, expect="reject",
        resolved={"declared": "VARBINARY(1) NOT NULL", "width": 1,
                  "diagnostics": "note-1051 / warning-1048 / error-1146"},
        notes="fix-04 A06：同一会话的 Note/Warning/Error 对照（依据 D1–D4）；"
              "目标步骤是 s06 的 Error 1146 对照，因此用例按 reject 判定，"
              "其余步骤的零诊断/Note/Warning 判据仍然逐条生效")
    cid = case["case_id"]
    case["bindings"] = [
        kit.binding(cid, "b", "column", "t.b", "subject",
                    ["s01", "s02", "s04", "s05"], decl="VARBINARY(1) NOT NULL",
                    primary=True, note="被测：诊断区形态"),
        kit.binding(cid, None, "literal", "X'41' / NULL", "input", ["s02", "s05"], slug="literal"),
        kit.binding(cid, None, "table", "t", "context", ["s01"],
                    decl="InnoDB DYNAMIC 单列无显式主键", slug="table"),
        kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
    ]
    out.append(case)
    return out


def build(conn, kit):
    cases = []
    seq = 1
    for null_slug, null_sql, is_nullable in NULLABILITY:
        for index, (slug, width, asserted) in enumerate(WIDTHS, 1):
            decl = "VARBINARY" if width is None else f"VARBINARY({width})"
            create_sql = f"CREATE TABLE t (b {decl} {null_sql}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC"
            if asserted:
                steps = [
                    kit.step(create_sql, {}, "define", basis=BASIS),
                    kit.step(f"INSERT INTO t VALUES (REPEAT('A', {width}))", {}, "write"),
                    kit.step("SELECT OCTET_LENGTH(b), b = REPEAT('A', OCTET_LENGTH(b)) FROM t",
                             {"rows": [[kit.intcell(width), kit.intcell(1)]]}, "read", basis=BASIS),
                    kit.step("SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH "
                             "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
                             "AND TABLE_NAME = 't' AND COLUMN_NAME = 'b'",
                             {"rows": [[kit.strcell(f"varbinary({width})"), kit.strcell(is_nullable),
                                        kit.intcell(width), kit.intcell(width)]]}, "observe", basis=BASIS),
                ]
                expect = "success"
                reason = None
            else:
                steps = [
                    kit.step(create_sql, None, "define"),
                    kit.step(f"INSERT INTO t VALUES (REPEAT('A', {width if width is not None else 1}))", None, "write"),
                    kit.step("SELECT OCTET_LENGTH(b), HEX(b) FROM t", None, "read"),
                    kit.step("SELECT COLUMN_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH "
                             "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
                             "AND TABLE_NAME = 't' AND COLUMN_NAME = 'b'", None, "observe"),
                ]
                expect = "either"
                reason = "边界点无独立判据：记录实际成败、错误号与元数据"
            case = kit.case(PACKAGE, f"varwidth-{null_slug}", seq, {
                "fac.T-binary-varwidth.declared-width": f"lvl.T-binary-varwidth.declared-width.{slug}",
                "fac.shared.column-nullability": f"lvl.shared.column-nullability.{null_slug}",
                "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
                "fac.shared.observer-function": "lvl.shared.observer-function.octet-length",
            }, steps, expect=expect, no_criterion_reason=reason,
                resolved={"declared": f"{decl} {null_sql}", "width": width},
                series={"series_id": f"varwidth-{null_slug}", "index": index, "width": width,
                        "nullability": null_slug},
                notes=f"{decl} {null_sql}")
            cid = case["case_id"]
            case["bindings"] = [
                kit.binding(cid, "b", "column", "t.b", "subject", ["s01", "s02", "s03", "s04"],
                            decl=f"{decl} {null_sql}", primary=True, note="被测：声明宽度上界与可空性"),
                kit.binding(cid, None, "literal", "REPEAT('A', M)", "input", ["s02"], slug="literal"),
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
    cases.extend(_diag_cases(kit, seq))
    return {"cases": cases, "extra_factors": [DIAG_FACTOR]}
