"""目标实例字符集与排序规则全量清单。

2026-12-14 等级缺口复核（reviews/levels-fix-8022）：

- 旧绑定在全部 5 个用例上都把「SHOW CHARACTER SET / SHOW COLLATION」登记为覆盖所有步骤的
  observer，但只有 show-matches-is 用例的 s01/s03 真正发出 SHOW 语句，其余 4 个用例的步骤里
  没有 SHOW。现改为按步骤实际内容登记：没有 SHOW 的用例不再声明该绑定。
- show-matches-is 用例里 SHOW 不是辅助观察，而是被测来源（不变式是「SHOW 与
  information_schema 一致」），因此该用例把 SHOW 登记为 subject（primary），
  information_schema 登记为对照来源（input），并把 metadata-source 因子登记为
  show-statement；其余 4 个用例仍为 information-schema。
- 步骤、SQL、判据与 case_id 全部不变；逐项相等的派生检查仍未实现，四步仍无独立判据。
"""
PACKAGE = "T-charset-inventory"

BASIS = "清单不变式：名称唯一、默认排序规则存在、排序规则所属字符集存在、SHOW 与 information_schema 一致"


def _fetch(conn, sql):
    with conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def build(conn, kit):
    charsets = _fetch(conn, "SELECT CHARACTER_SET_NAME, DEFAULT_COLLATE_NAME, MAXLEN, DESCRIPTION "
                            "FROM information_schema.CHARACTER_SETS ORDER BY CHARACTER_SET_NAME")
    collations = _fetch(conn, "SELECT COLLATION_NAME, CHARACTER_SET_NAME, ID, IS_DEFAULT, IS_COMPILED, "
                              "PAD_ATTRIBUTE FROM information_schema.COLLATIONS ORDER BY ID")
    inventory = {
        "source": "MySQL 8.0.22 目标实例 information_schema",
        "charset_count": len(charsets),
        "collation_count": len(collations),
        "charsets": [{"name": r[0], "default_collation": r[1], "maxlen": r[2], "description": r[3]}
                     for r in charsets],
        "collations": [{"name": r[0], "charset": r[1], "id": r[2], "is_default": r[3],
                        "is_compiled": r[4], "pad_attribute": r[5]} for r in collations],
    }

    def case(seq, scenario, invariant_slug, steps, notes, expect="success"):
        show_steps = [f"s{i:02d}" for i, step in enumerate(steps, 1)
                      if (step["sql"] or "").lstrip().upper().startswith("SHOW ")]
        is_steps = [f"s{i:02d}" for i, step in enumerate(steps, 1)
                    if "information_schema" in (step["sql"] or "")]
        uses_show = bool(show_steps)
        c = kit.case(PACKAGE, scenario, seq, {
            "fac.T-charset-inventory.invariant": f"lvl.T-charset-inventory.invariant.{invariant_slug}",
            "fac.T-charset-inventory.metadata-source":
                "lvl.T-charset-inventory.metadata-source.show-statement" if uses_show
                else "lvl.T-charset-inventory.metadata-source.information-schema",
            "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
        }, steps, expect=expect, resolved={"invariant": invariant_slug}, notes=notes)
        cid = c["case_id"]
        all_steps = [f"s{i:02d}" for i in range(1, len(steps) + 1)]
        bindings = []
        if uses_show:
            bindings.append(kit.binding(
                cid, None, "statement", "SHOW CHARACTER SET / SHOW COLLATION", "subject",
                show_steps, primary=True, slug="show-statements",
                note="被测：SHOW 清单与 information_schema 清单逐项一致"
                     "（lvl.T-charset-inventory.metadata-source.show-statement；派生检查尚未实现）"))
            bindings.append(kit.binding(
                cid, None, "metadata", "information_schema.CHARACTER_SETS / COLLATIONS", "input",
                is_steps, slug="charset-metadata",
                note="对照来源：与 SHOW 清单逐项比较，只覆盖读取 information_schema 的步骤"))
        else:
            bindings.append(kit.binding(
                cid, None, "metadata", "information_schema.CHARACTER_SETS / COLLATIONS", "subject",
                all_steps, primary=True, slug="charset-metadata", note="被测：清单不变式"))
        bindings.append(kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"))
        c["bindings"] = bindings
        return c

    cases = []
    seq = 1
    cases.append(case(seq, "unique-names", "unique-names", [
        kit.step("SELECT COUNT(*) = COUNT(DISTINCT CHARACTER_SET_NAME) FROM information_schema.CHARACTER_SETS",
                 {"rows": [[kit.intcell(1)]]}, "read", basis=BASIS),
        kit.step("SELECT COUNT(*) = COUNT(DISTINCT COLLATION_NAME) FROM information_schema.COLLATIONS",
                 {"rows": [[kit.intcell(1)]]}, "read", basis=BASIS),
        kit.step("SELECT CHARACTER_SET_NAME, DEFAULT_COLLATE_NAME, MAXLEN FROM information_schema.CHARACTER_SETS "
                 "ORDER BY CHARACTER_SET_NAME", None, "observe"),
    ], "名称唯一性"))
    seq += 1
    cases.append(case(seq, "default-collation-exists", "default-collation-exists", [
        kit.step("SELECT COUNT(*) FROM information_schema.CHARACTER_SETS cs "
                 "LEFT JOIN information_schema.COLLATIONS c ON c.COLLATION_NAME = cs.DEFAULT_COLLATE_NAME "
                 "WHERE c.COLLATION_NAME IS NULL", {"rows": [[kit.intcell(0)]]}, "read", basis=BASIS),
        kit.step("SELECT COUNT(*) FROM information_schema.CHARACTER_SETS cs "
                 "JOIN information_schema.COLLATIONS c ON c.COLLATION_NAME = cs.DEFAULT_COLLATE_NAME "
                 "WHERE c.IS_DEFAULT <> 'Yes'", {"rows": [[kit.intcell(0)]]}, "read", basis=BASIS),
    ], "默认排序规则存在且标记为默认"))
    seq += 1
    cases.append(case(seq, "collation-charset-exists", "collation-charset-exists", [
        kit.step("SELECT COUNT(*) FROM information_schema.COLLATIONS c "
                 "LEFT JOIN information_schema.CHARACTER_SETS cs "
                 "ON cs.CHARACTER_SET_NAME = c.CHARACTER_SET_NAME WHERE cs.CHARACTER_SET_NAME IS NULL",
                 {"rows": [[kit.intcell(0)]]}, "read", basis=BASIS),
        kit.step("SELECT COLLATION_NAME, CHARACTER_SET_NAME, ID FROM information_schema.COLLATIONS ORDER BY ID",
                 None, "observe"),
    ], "排序规则所属字符集存在"))
    seq += 1
    cases.append(case(seq, "show-matches-is", "show-matches-is", [
        kit.step("SHOW CHARACTER SET", None, "observe"),
        kit.step("SELECT CHARACTER_SET_NAME FROM information_schema.CHARACTER_SETS ORDER BY CHARACTER_SET_NAME",
                 None, "observe"),
        kit.step("SHOW COLLATION", None, "observe"),
        kit.step("SELECT COLLATION_NAME FROM information_schema.COLLATIONS ORDER BY COLLATION_NAME",
                 None, "observe"),
    ], "SHOW 与 information_schema 名称清单一致（由派生检查判定）"))
    seq += 1
    cases.append(case(seq, "no-unpaired", "no-unpaired", [
        kit.step("SELECT COUNT(*) FROM information_schema.CHARACTER_SETS cs WHERE NOT EXISTS "
                 "(SELECT 1 FROM information_schema.COLLATIONS c "
                 "WHERE c.CHARACTER_SET_NAME = cs.CHARACTER_SET_NAME)",
                 {"rows": [[kit.intcell(0)]]}, "read", basis=BASIS),
        kit.step("SELECT COUNT(*) FROM information_schema.COLLATIONS WHERE IS_COMPILED <> 'Yes'",
                 None, "observe"),
        kit.step("SELECT PAD_ATTRIBUTE, COUNT(*) FROM information_schema.COLLATIONS GROUP BY PAD_ATTRIBUTE "
                 "ORDER BY PAD_ATTRIBUTE", None, "observe"),
    ], "不存在无排序规则的字符集；记录未编译项与 PAD_ATTRIBUTE 分布"))
    return {"cases": cases, "inventory": inventory}
