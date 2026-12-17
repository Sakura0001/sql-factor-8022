"""TINYINT 深度样板（审计返工）：生成列、触发器、AUTO_INCREMENT、索引与约束、其他上下文。

设计约定（与 lab/mysql8022/run.py 的判定语义配套）：
- 每个用例都带 reset_sql / cleanup_sql，清理 t / log / p / v / f / sp 等辅助对象，
  避免用例之间互相污染（审计要求：每例重置标记与状态）。
- 断言**具体数据值**或**具体错误类别**；没有独立判据的步骤 expected 保持 None。
- 含有「预期被拒绝」步骤的用例，expect="reject" 并显式声明 reject_step；
  被拒绝之后的**状态回查步骤**标记 independent，必须照常执行（审计要求：状态回查仍执行）。
- 步骤之间的默认依赖是「前一步」；需要跨过被拒绝步骤继续执行的，用 requires 显式指定前置步骤。
- 触发器引用生成列等「手册限制 vs 实测成功」的分歧，用 expect="conflict" 登记，不强行改成通过。
"""
from __future__ import annotations

DEEP_PACKAGE = "T-type-tinyint"

# 每个深度用例独占连接，但仍需清理辅助对象，避免用例之间互相污染
RESET_SQL = [
    "DROP TABLE IF EXISTS t",
    "DROP TABLE IF EXISTS log",
    "DROP TABLE IF EXISTS p",
    "DROP VIEW IF EXISTS v",
    "DROP FUNCTION IF EXISTS f",
    "DROP PROCEDURE IF EXISTS sp",
]
CLEANUP_SQL = list(RESET_SQL)

# 深度维度 -> (因子后缀, 名称, 适用条件, 手册来源)
DIMENSIONS = {
    "deep-gen": (
        "TINYINT 生成列深度场景",
        "TINYINT 作为 VIRTUAL/STORED 生成列的结果类型，或作为生成列表达式的来源列",
        {"type": "manual",
         "url": "https://dev.mysql.com/doc/refman/8.0/en/create-table-generated-columns.html",
         "note": "生成列定义、结果类型、显式写入限制；8.0 手册跨补丁更新，仅作候选来源"},
    ),
    "deep-trigger": (
        "TINYINT 触发器深度场景",
        "TINYINT 普通列或生成列在 BEFORE/AFTER INSERT/UPDATE/DELETE 触发器中的读写",
        {"type": "manual",
         "url": "https://dev.mysql.com/doc/refman/8.0/en/create-trigger.html",
         "note": "NEW/OLD 的适用时机与生成列引用限制；8.0 手册跨补丁更新，仅作候选来源"},
    ),
    "deep-auto-increment": (
        "TINYINT AUTO_INCREMENT 深度场景",
        "TINYINT 自增列的声明、键要求、写入值与类型上界",
        {"type": "manual",
         "url": "https://dev.mysql.com/doc/refman/8.0/en/example-auto-increment.html",
         "note": "自增计数器与显式值规则；8.0 手册跨补丁更新，仅作候选来源"},
    ),
    "deep-index": (
        "TINYINT 索引与约束深度场景",
        "TINYINT 在普通索引、主键、唯一索引、联合索引、前缀索引、外键中的行为",
        {"type": "manual",
         "url": "https://dev.mysql.com/doc/refman/8.0/en/create-index.html",
         "note": "索引与外键约束规则；8.0 手册跨补丁更新，仅作候选来源"},
    ),
    "deep-value": (
        "TINYINT 取值与转换深度场景",
        "向 TINYINT 写入非法文本、小数等需要转换的值时的实际行为",
        {"type": "manual",
         "url": "https://dev.mysql.com/doc/refman/8.0/en/type-conversion.html",
         "note": "字符串/小数到整数的转换与严格模式规则；8.0 手册跨补丁更新，仅作候选来源"},
    ),
    "deep-context": (
        "TINYINT 其他上下文深度场景",
        "TINYINT 在默认值、表达式默认值、CHECK、分区、视图、存储过程、存储函数、临时表、预处理语句中的行为",
        {"type": "manual",
         "url": "https://dev.mysql.com/doc/refman/8.0/en/create-table.html",
         "note": "列定义与上下文适用性；8.0 手册跨补丁更新，仅作候选来源"},
    ),
}


def _step(kit, sql, expected=None, phase="sql", basis=None, requires=None, independent=False):
    item = kit.step(sql, expected, phase, basis)
    if independent:
        item["independent"] = True
    if requires is not None:
        item["requires"] = list(requires)
    return item


STRICT_MODE = ("'STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
               "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION'")
LOOSE_MODE = "'NO_ENGINE_SUBSTITUTION'"


def _case(kit, seq, dimension, scenario, steps, expect="success", notes="", reject_step=None,
          conflict_expect=None, conflict_basis=None, no_criterion_reason=None, resolved=None,
          mode="instance-default"):
    factors = {
        f"fac.{DEEP_PACKAGE}.{dimension}": f"lvl.{DEEP_PACKAGE}.{dimension}.{scenario}",
        "fac.shared.session-sql-mode": f"lvl.shared.session-sql-mode.{mode}",
    }
    session = {"sql_mode": STRICT_MODE} if mode == "strict" else (
        {"sql_mode": LOOSE_MODE} if mode == "loose" else {})
    case = kit.case(DEEP_PACKAGE, scenario, seq, factors, steps, expect=expect, notes=notes,
                    resolved=resolved or {}, no_criterion_reason=no_criterion_reason,
                    conflict_expect=conflict_expect, conflict_basis=conflict_basis,
                    session=session, reset_sql=list(RESET_SQL), cleanup_sql=list(CLEANUP_SQL))
    final = []
    for index, step in enumerate(case["steps"], 1):
        item = dict(step)
        if item.get("requires") is None:
            if item.get("independent") or item.get("phase") == "cleanup":
                item["requires"] = []
            else:
                item["requires"] = [index - 1] if index > 1 else []
        final.append(item)
    case["steps"] = final
    asserted = [i for i, s in enumerate(final, 1) if s.get("expected") is not None]
    case["asserted_steps"] = asserted
    case["assertion_scope"] = (
        "none" if not asserted else
        "behavior" if any(final[i - 1].get("phase") in ("write", "read") for i in asserted)
        else "declaration")
    if expect == "reject" and reject_step is None:
        for i in reversed(asserted):
            exp = final[i - 1].get("expected") or {}
            if "error_class" in exp or "errno" in exp:
                reject_step = i
                break
    if reject_step is not None:
        case["reject_step"] = reject_step
    cid = case["case_id"]
    case["bindings"] = [
        kit.binding(cid, "b", "column", "t.b", "subject",
                    [f"s{i:02d}" for i in range(1, len(final) + 1)],
                    decl="见步骤 s01", primary=True, note="被测：TINYINT 列及其上下文行为"),
        kit.binding(cid, None, "table", "t", "context", ["s01"], decl="InnoDB DYNAMIC",
                    slug="table"),
        kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
    ]
    # Routine-only probes have no table. Make role lookup refer to the object actually used.
    if scenario in ("ctx-procedure", "ctx-function"):
        obj = "sp" if scenario == "ctx-procedure" else "f"
        case["bindings"] = [
            kit.binding(cid, obj, "routine", obj, "subject", ["all"], primary=True,
                        decl=final[0]["sql"], note="TINYINT 参数及返回值"),
            case["bindings"][-1],
        ]
    elif scenario == "ctx-temp-table":
        case["bindings"][0]["entity_ref"] = "tt.b"
        case["bindings"][1].update(entity_ref="tt", decl=final[0]["sql"])
    elif scenario.startswith("fk-"):
        case["bindings"][1].update(steps=[cid+".s02"], decl=final[1]["sql"])
        case["bindings"][0]["decl"] = "见步骤 s02"
        case["bindings"].append(kit.binding(cid, None, "table", "p", "context", ["s01"],
                                             decl=final[0]["sql"], slug="parent"))
    elif scenario == "ctx-partition-key":
        case["bindings"][1]["decl"] = final[0]["sql"]
    return case


# --------------------------------------------------------------------------- fix-04 A04
def _declare_generated_column_target(kit, case, trigger_sql, pending):
    """给「触发器引用生成列」的分歧用例写入可判定的 conflict_target（fix-04 A04）。

    依据编号见 reviews/fix-04/A/A02-basis.md：
      - 目标步骤 s02（CREATE TRIGGER）按 S1/S2 声明为 define 阶段 success
        （8.0.22 解析期不检查生成列，没有拒绝分支）；手册 M1 主张限制，方向相反，
        按 R1 记为 direction_divergence，知识状态保持 conflict。
      - 状态校验步骤：s03 affected=1 依据 S2/S4/R3；s05 回读 g=5 依据 M4/KB4/R2/R3。
      - 触发器内读到的 NEW.g 具体值、触发次数、赋值是否被重算覆盖一律无独立判据，
        记入 conflict_pending_propositions，不得写入判据。
    """
    cid = case["case_id"]
    case["conflict_target"] = {
        "step": f"{cid}.s02",
        "phase": "define",
        "outcome": "success",
        "sql_contains": f"CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW {trigger_sql}",
        "state_checks": [
            {"step": f"{cid}.s03", "phase": "write", "expected": {"affected": 1}},
            {"step": f"{cid}.s05", "phase": "read",
             "expected": {"rows": [[kit.intcell(5)]]}},
        ],
    }
    case["conflict_basis"] = (case.get("conflict_basis") or "") + (
        "；fix-04 A04 目标声明：目标步骤 s02 按 S1/S2 声明为 define 阶段 success"
        "（8.0.22 解析期不检查生成列）；手册 M1 主张限制，方向相反，按 R1 记为 direction_divergence。"
        "状态校验步骤：s03 affected=1 依据 S2/S4/R3；s05 写后回读 g=5 依据 M4/KB4/R2/R3。"
        "未声明 P2/P3/P6（无独立判据）")
    case["notes"] = (case.get("notes") or "") + (
        "；fix-04 A04：新增 s05「SELECT g FROM t」写后回读步骤（requires=[3]），"
        "目标 s02 按 S1/S2 声明 success（手册 M1 方向相反）；"
        "P2/P3/P6 无独立判据，保持待裁，见 conflict_pending_propositions")
    case["conflict_pending_propositions"] = list(pending)
    return case


# --------------------------------------------------------------------------- 生成列
def _gen_cases(kit, start):
    seq = start
    out = []
    out.append(_case(kit, seq, "deep-gen", "gen-virtual-identity-signed", [
        _step(kit, "CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t(b) VALUES (-128)", {}, "write"),
        _step(kit, "SELECT b, g FROM t", {"rows": [[kit.intcell(-128), kit.intcell(-128)]]},
               "read", basis="恒等表达式：INSERT 后 g 等于 b"),
        _step(kit, "UPDATE t SET b = 127", {}, "write"),
        _step(kit, "SELECT b, g FROM t", {"rows": [[kit.intcell(127), kit.intcell(127)]]},
               "read", basis="UPDATE 后 VIRTUAL 生成列重新计算"),
        _step(kit, "UPDATE t SET b = NULL", {}, "write"),
        _step(kit, "SELECT b IS NULL, g IS NULL FROM t",
               {"rows": [[kit.intcell(1), kit.intcell(1)]]}, "read",
               basis="b 为 NULL 时 g 为 NULL"),
        _step(kit, "SELECT DATA_TYPE, COLUMN_TYPE, EXTRA FROM information_schema.COLUMNS "
                   "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'g'",
               {"rows": [[kit.strcell("tinyint"), kit.strcell("tinyint"),
                          kit.strcell("VIRTUAL GENERATED")]]}, "observe",
               basis="VIRTUAL 生成列的结果类型与 EXTRA"),
    ], notes="VIRTUAL 恒等生成列：边界、NULL、UPDATE 重算与结果类型"))
    seq += 1
    out.append(_case(kit, seq, "deep-gen", "gen-stored-identity-signed", [
        _step(kit, "CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) STORED) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t(b) VALUES (-128), (0), (127)", {}, "write"),
        _step(kit, "SELECT b, g FROM t ORDER BY b",
               {"rows": [[kit.intcell(-128), kit.intcell(-128)],
                         [kit.intcell(0), kit.intcell(0)],
                         [kit.intcell(127), kit.intcell(127)]]}, "read",
               basis="STORED 恒等：INSERT 后 g 等于 b"),
        _step(kit, "UPDATE t SET b = 1 WHERE b = 0", {}, "write"),
        _step(kit, "SELECT b, g FROM t WHERE b = 1",
               {"rows": [[kit.intcell(1), kit.intcell(1)]]}, "read",
               basis="UPDATE 后 STORED 生成列重新计算"),
        _step(kit, "SELECT EXTRA FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
                   "AND TABLE_NAME = 't' AND COLUMN_NAME = 'g'",
               {"rows": [[kit.strcell("STORED GENERATED")]]}, "observe",
               basis="STORED 生成列的 EXTRA"),
    ], notes="STORED 恒等生成列：三行边界值、UPDATE 重算与 EXTRA"))
    seq += 1
    out.append(_case(kit, seq, "deep-gen", "gen-virtual-identity-unsigned", [
        _step(kit, "CREATE TABLE t (b TINYINT UNSIGNED, g TINYINT UNSIGNED "
                   "GENERATED ALWAYS AS (b) VIRTUAL) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
               {}, "define"),
        _step(kit, "INSERT INTO t(b) VALUES (0), (255)", {}, "write"),
        _step(kit, "SELECT b, g FROM t ORDER BY b",
               {"rows": [[kit.intcell(0), kit.intcell(0)],
                         [kit.intcell(255), kit.intcell(255)]]}, "read",
               basis="无符号边界 0 与 255 的生成结果"),
        _step(kit, "SELECT COLUMN_TYPE FROM information_schema.COLUMNS "
                   "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'g'",
               {"rows": [[kit.strcell("tinyint unsigned")]]}, "observe",
               basis="无符号生成列的 COLUMN_TYPE"),
    ], notes="无符号 VIRTUAL 生成列：边界值与结果类型"))
    seq += 1
    out.append(_case(kit, seq, "deep-gen", "gen-non-identity-overflow", [
        _step(kit, "CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b + 1) VIRTUAL) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t(b) VALUES (126)", {}, "write"),
        _step(kit, "SELECT b, g FROM t", {"rows": [[kit.intcell(126), kit.intcell(127)]]}, "read",
               basis="非恒等表达式：g = b + 1"),
        _step(kit, "INSERT INTO t(b) VALUES (127)", {"error_class": "out_of_range"}, "write",
               basis="g = 128 超出 TINYINT 上界，写入被拒绝"),
        _step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(1)]]}, "read",
               basis="越界写入被拒绝后行数不变", independent=True),
    ], expect="reject", reject_step=4,
        notes="非恒等表达式生成列：正常计算与越界拒绝后的状态"))
    seq += 1
    out.append(_case(kit, seq, "deep-gen", "gen-source-column", [
        _step(kit, "CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL, "
                   "h TINYINT GENERATED ALWAYS AS (g * 2) VIRTUAL) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t(b) VALUES (10)", {}, "write"),
        _step(kit, "SELECT b, g, h FROM t",
               {"rows": [[kit.intcell(10), kit.intcell(10), kit.intcell(20)]]}, "read",
               basis="TINYINT 作为另一生成列表达式的来源列"),
        _step(kit, "UPDATE t SET b = -64", {}, "write"),
        _step(kit, "SELECT b, g, h FROM t",
               {"rows": [[kit.intcell(-64), kit.intcell(-64), kit.intcell(-128)]]}, "read",
               basis="链式生成列在 UPDATE 后重新计算"),
    ], notes="生成列作为另一生成列的来源（链式）"))
    seq += 1
    out.append(_case(kit, seq, "deep-gen", "gen-default-write", [
        _step(kit, "CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t(b, g) VALUES (5, DEFAULT)", {}, "write"),
        _step(kit, "SELECT b, g FROM t", {"rows": [[kit.intcell(5), kit.intcell(5)]]}, "read",
               basis="DEFAULT 写入生成列时按表达式计算"),
    ], notes="生成列的 DEFAULT 写入"))
    seq += 1
    out.append(_case(kit, seq, "deep-gen", "gen-explicit-write-insert-rejected", [
        _step(kit, "CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t(b, g) VALUES (1, 2)",
               {"error_class": "generated_column_assign"}, "write",
               basis="INSERT 显式写入生成列被拒绝"),
        _step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(0)]]}, "read",
               basis="被拒绝的写入不产生行", independent=True),
    ], expect="reject", reject_step=2, notes="INSERT 显式写入生成列的限制与拒绝后状态"))
    seq += 1
    out.append(_case(kit, seq, "deep-gen", "gen-explicit-write-update-rejected", [
        _step(kit, "CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t(b) VALUES (5)", {}, "write"),
        _step(kit, "UPDATE t SET g = 1", {"error_class": "generated_column_assign"}, "write",
               basis="UPDATE 显式写入生成列被拒绝"),
        _step(kit, "SELECT b, g FROM t", {"rows": [[kit.intcell(5), kit.intcell(5)]]}, "read",
               basis="被拒绝的更新不改变已存储的值", independent=True),
    ], expect="reject", reject_step=3, notes="UPDATE 显式写入生成列的限制与拒绝后状态"))
    seq += 1
    out.append(_case(kit, seq, "deep-gen", "gen-stored-non-identity", [
        _step(kit, "CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b * 2) STORED) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t(b) VALUES (63)", {}, "write"),
        _step(kit, "SELECT b, g FROM t", {"rows": [[kit.intcell(63), kit.intcell(126)]]}, "read",
               basis="STORED 非恒等表达式：g = b * 2"),
        _step(kit, "UPDATE t SET b = -64", {}, "write"),
        _step(kit, "SELECT b, g FROM t", {"rows": [[kit.intcell(-64), kit.intcell(-128)]]}, "read",
               basis="UPDATE 后 STORED 非恒等表达式重新计算"),
    ], notes="STORED 非恒等表达式生成列"))
    return out, seq


# --------------------------------------------------------------------------- 触发器
def _trigger_cases(kit, start):
    seq = start
    out = []
    out.append(_case(kit, seq, "deep-trigger", "trg-before-insert", [
        _step(kit, "CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "CREATE TABLE log (id INT AUTO_INCREMENT PRIMARY KEY, v TINYINT) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW "
                   "BEGIN SET NEW.b = NEW.b + 1; INSERT INTO log(v) VALUES (NEW.b); END",
               {}, "define"),
        _step(kit, "INSERT INTO t(b) VALUES (10)", {}, "write"),
        _step(kit, "SELECT b FROM t", {"rows": [[kit.intcell(11)]]}, "read",
               basis="BEFORE INSERT 中对 NEW.b 赋值生效"),
        _step(kit, "SELECT v FROM log", {"rows": [[kit.intcell(11)]]}, "read",
               basis="触发器内读到的是赋值后的 NEW.b"),
        _step(kit, "SELECT COUNT(*) FROM log", {"rows": [[kit.intcell(1)]]}, "read",
               basis="单行插入触发一次"),
    ], notes="BEFORE INSERT：赋值 NEW.b、读取 NEW.b、触发次数"))
    seq += 1
    out.append(_case(kit, seq, "deep-trigger", "trg-after-insert", [
        _step(kit, "CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "CREATE TABLE log (v TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "CREATE TRIGGER tr AFTER INSERT ON t FOR EACH ROW "
                   "INSERT INTO log(v) VALUES (NEW.b)", {}, "define"),
        _step(kit, "INSERT INTO t(b) VALUES (-128), (127)", {}, "write"),
        _step(kit, "SELECT v FROM log ORDER BY v",
               {"rows": [[kit.intcell(-128)], [kit.intcell(127)]]}, "read",
               basis="AFTER INSERT 读取 NEW.b 的实际值"),
        _step(kit, "SELECT COUNT(*) FROM log", {"rows": [[kit.intcell(2)]]}, "read",
               basis="两行插入触发两次"),
    ], notes="AFTER INSERT：读取 NEW.b 与每行触发一次"))
    seq += 1
    out.append(_case(kit, seq, "deep-trigger", "trg-before-update", [
        _step(kit, "CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "CREATE TABLE log (oldv TINYINT, newv TINYINT) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t(b) VALUES (10)", {}, "write"),
        _step(kit, "CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW "
                   "INSERT INTO log(oldv, newv) VALUES (OLD.b, NEW.b)", {}, "define"),
        _step(kit, "UPDATE t SET b = 20", {}, "write"),
        _step(kit, "SELECT oldv, newv FROM log",
               {"rows": [[kit.intcell(10), kit.intcell(20)]]}, "read",
               basis="BEFORE UPDATE 可读 OLD.b 与 NEW.b"),
        _step(kit, "SELECT b FROM t", {"rows": [[kit.intcell(20)]]}, "read",
               basis="更新后的实际值"),
    ], notes="BEFORE UPDATE：OLD/NEW 实际值与更新后状态"))
    seq += 1
    out.append(_case(kit, seq, "deep-trigger", "trg-after-update", [
        _step(kit, "CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "CREATE TABLE log (oldv TINYINT, newv TINYINT) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t(b) VALUES (10)", {}, "write"),
        _step(kit, "CREATE TRIGGER tr AFTER UPDATE ON t FOR EACH ROW "
                   "INSERT INTO log(oldv, newv) VALUES (OLD.b, NEW.b)", {}, "define"),
        _step(kit, "UPDATE t SET b = -128", {}, "write"),
        _step(kit, "SELECT oldv, newv FROM log",
               {"rows": [[kit.intcell(10), kit.intcell(-128)]]}, "read",
               basis="AFTER UPDATE 读取 OLD/NEW"),
        _step(kit, "SELECT b FROM t", {"rows": [[kit.intcell(-128)]]}, "read",
               basis="更新后的实际值"),
    ], notes="AFTER UPDATE：OLD/NEW 实际值与更新后状态"))
    seq += 1
    out.append(_case(kit, seq, "deep-trigger", "trg-before-update-assign", [
        _step(kit, "CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "CREATE TABLE log (v TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t(b) VALUES (60)", {}, "write"),
        _step(kit, "CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW "
                   "BEGIN SET NEW.b = NEW.b * 2; INSERT INTO log(v) VALUES (NEW.b); END",
               {}, "define"),
        _step(kit, "UPDATE t SET b = 61", {}, "write"),
        _step(kit, "SELECT b FROM t", {"rows": [[kit.intcell(122)]]}, "read",
               basis="BEFORE UPDATE 中对 NEW.b 赋值生效"),
        _step(kit, "SELECT v FROM log", {"rows": [[kit.intcell(122)]]}, "read",
               basis="触发器内读到的是赋值后的 NEW.b"),
    ], notes="BEFORE UPDATE：赋值 NEW.b 的适用场景"))
    seq += 1
    out.append(_case(kit, seq, "deep-trigger", "trg-delete", [
        _step(kit, "CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "CREATE TABLE log (phase VARCHAR(16), v TINYINT) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t(b) VALUES (7)", {}, "write"),
        _step(kit, "CREATE TRIGGER trb BEFORE DELETE ON t FOR EACH ROW "
                   "INSERT INTO log(phase, v) VALUES ('before', OLD.b)", {}, "define"),
        _step(kit, "CREATE TRIGGER tra AFTER DELETE ON t FOR EACH ROW "
                   "INSERT INTO log(phase, v) VALUES ('after', OLD.b)", {}, "define"),
        _step(kit, "DELETE FROM t", {}, "write"),
        _step(kit, "SELECT phase, v FROM log ORDER BY phase",
               {"rows": [[kit.strcell("after"), kit.intcell(7)],
                         [kit.strcell("before"), kit.intcell(7)]]}, "read",
               basis="BEFORE/AFTER DELETE 均可读 OLD.b，各触发一次"),
        _step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(0)]]}, "read",
               basis="删除后表为空"),
    ], notes="BEFORE/AFTER DELETE：读取 OLD.b、触发次数与删除后状态"))
    seq += 1
    out.append(_case(kit, seq, "deep-trigger", "trg-old-in-before-insert", [
        _step(kit, "CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @x = OLD.b",
               {"error_class": "trigger_row_reference"}, "define",
               basis="手册：BEFORE INSERT 触发器中没有 OLD 行"),
    ], expect="reject", reject_step=2,
        notes="NEW/OLD 适用条件：INSERT 触发器引用 OLD 被拒绝"))
    seq += 1
    out.append(_case(kit, seq, "deep-trigger", "trg-new-in-after-delete", [
        _step(kit, "CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "CREATE TRIGGER tr AFTER DELETE ON t FOR EACH ROW SET @x = NEW.b",
               {"error_class": "trigger_row_reference"}, "define",
               basis="手册：DELETE 触发器中没有 NEW 行"),
    ], expect="reject", reject_step=2,
        notes="NEW/OLD 适用条件：DELETE 触发器引用 NEW 被拒绝"))
    seq += 1
    case_read = _case(kit, seq, "deep-trigger", "trg-generated-column-read", [
        _step(kit, "CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.g",
               {}, "define"),
        _step(kit, "INSERT INTO t(b) VALUES (5)", {}, "write"),
        _step(kit, "SELECT @seen", None, "read",
               basis="触发器内读取 NEW.g 的实际值按观察记录（手册限制与实测存在分歧）"),
        # fix-04 A04：新增写后回读最终列值步骤（P-final）。只断言生成列 g，不断言普通列 b
        # （依据库没有普通列回读条目），显式依赖 s03（INSERT）。
        _step(kit, "SELECT g FROM t", {"rows": [[kit.intcell(5)]]}, "read", requires=[3],
               basis="M4/KB4：VIRTUAL 生成列的值由生成表达式 (b) 决定；本次写入 b=5，故回读 g=5。"
                     "只断言生成列，不连带断言普通列回读（依据库无普通列回读条目）"),
    ], expect="conflict", conflict_expect={"outcome": "rejected"},
        conflict_basis="手册 CREATE TRIGGER 限制通过 NEW/OLD 引用生成列；8.0.22 实测触发器创建与插入均成功，"
                       "按分歧登记，不改写为通过",
        no_criterion_reason="分歧项：读取 NEW.g 的实际值没有可采信的独立判据",
        notes="生成列在触发器中的读取：手册限制 vs 实测")
    _declare_generated_column_target(kit, case_read, trigger_sql="SET @seen = NEW.g", pending=[
        {"proposition_id": "P2", "proposition_type": "P-fire",
         "reason": "触发器是否被调用、调用几次：本用例没有 SET @seen = NULL 前置步骤，"
                   "唯一观测量 @seen 与 NEW.g 取值纠缠，未触发与触发且读到 NULL 不可区分"},
        {"proposition_id": "P3", "proposition_type": "P-in-trigger",
         "reason": "触发器体执行时刻 NEW.g 的具体取值：按 R3 与硬性规则一律无独立判据，"
                   "实测值只能作为观察记录"},
        {"proposition_id": "P6", "proposition_type": "P-final",
         "reason": "写入前重算与读取时重算在观测上不可区分，本用例不对 write_set 归属下结论"},
    ])
    out.append(case_read)
    seq += 1
    case_assign = _case(kit, seq, "deep-trigger", "trg-generated-column-assign", [
        _step(kit, "CREATE TABLE t (b TINYINT, g TINYINT GENERATED ALWAYS AS (b) VIRTUAL) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET NEW.g = 1",
               {}, "define"),
        _step(kit, "INSERT INTO t(b) VALUES (5)", {}, "write"),
        _step(kit, "SELECT b, g FROM t", None, "read",
               basis="对生成列赋值后的实际存储结果按观察记录（手册限制与实测存在分歧）"),
        # fix-04 A04：新增写后回读最终列值步骤（P-final）。只断言生成列 g，不断言普通列 b；
        # 显式依赖 s03（INSERT）。
        _step(kit, "SELECT g FROM t", {"rows": [[kit.intcell(5)]]}, "read", requires=[3],
               basis="M4/KB4：VIRTUAL 生成列在读取时按生成表达式 (b) 计算，与触发器内对 NEW.g 的赋值无关；"
                     "本次写入 b=5，故回读 g=5。只断言生成列，不连带断言普通列回读"
                     "（依据库无普通列回读条目）"),
    ], expect="conflict", conflict_expect={"outcome": "rejected"},
        conflict_basis="手册限制对生成列赋值；8.0.22 实测触发器创建与插入均成功，按分歧登记",
        no_criterion_reason="分歧项：对 NEW.g 赋值后的存储结果没有可采信的独立判据",
        notes="生成列在触发器中的赋值：手册限制 vs 实测")
    _declare_generated_column_target(kit, case_assign, trigger_sql="SET NEW.g = 1", pending=[
        {"proposition_id": "P2", "proposition_type": "P-fire",
         "reason": "触发器是否被调用、调用几次：本用例没有任何与触发器副作用相关的独立观测量，"
                   "未触发与触发但赋值未生效不可区分"},
        {"proposition_id": "P3", "proposition_type": "P-in-trigger",
         "reason": "触发器体内 SET NEW.g = 1 是否生效、以及执行时刻 NEW.g 的取值："
                   "按 R3 与硬性规则无独立判据"},
        {"proposition_id": "P6", "proposition_type": "P-final",
         "reason": "赋值是否被 update_generated_write_fields 重算覆盖："
                   "写入前重算与读取时重算在观测上不可区分，本用例不对 write_set 归属下结论"},
    ])
    out.append(case_assign)
    return out, seq


# --------------------------------------------------------------------------- AUTO_INCREMENT
AI_UNDEFINED = ("InnoDB 对负数赋值或生成值超出列类型上限后的自增行为未作定义，仅记录当前构建。"
                "https://dev.mysql.com/doc/refman/8.0/en/innodb-auto-increment-handling.html")


def _auto_increment_cases(kit, start):
    seq = start
    out = []
    out.append(_case(kit, seq, "deep-auto-increment", "ai-basic-sequence", [
        _step(kit, "CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (NULL), (NULL), (NULL)", {}, "write"),
        _step(kit, "SELECT b FROM t ORDER BY b",
               {"rows": [[kit.intcell(1)], [kit.intcell(2)], [kit.intcell(3)]]}, "read",
               basis="连续插入 NULL 生成 1、2、3"),
    ], notes="AUTO_INCREMENT 基本连续生成"))
    seq += 1
    out.append(_case(kit, seq, "deep-auto-increment", "ai-explicit-positive", [
        _step(kit, "CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (10)", {}, "write"),
        _step(kit, "INSERT INTO t VALUES (NULL)", {}, "write"),
        _step(kit, "SELECT b FROM t ORDER BY b",
               {"rows": [[kit.intcell(10)], [kit.intcell(11)]]}, "read",
               basis="显式正数之后的自动值为当前最大值 + 1"),
    ], notes="显式正数对后续生成值的影响"))
    seq += 1
    out.append(_case(kit, seq, "deep-auto-increment", "ai-explicit-negative", [
        _step(kit, "CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (-5)", {}, "write"),
        _step(kit, "INSERT INTO t VALUES (NULL)", None, "write"),
        _step(kit, "SELECT b FROM t ORDER BY b", None, "read", independent=True),
    ], expect="no_criterion", no_criterion_reason=AI_UNDEFINED, notes="显式负数后的自增值仅作观察"))
    seq += 1
    out.append(_case(kit, seq, "deep-auto-increment", "ai-zero-default", [
        _step(kit, "CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (0)", {}, "write"),
        _step(kit, "SELECT b FROM t", {"rows": [[kit.intcell(1)]]}, "read",
               basis="默认模式下写入 0 等同 NULL，生成 1"),
    ], notes="写入 0 的默认行为"))
    seq += 1
    out.append(_case(kit, seq, "deep-auto-increment", "ai-zero-no-auto-value-on-zero", [
        _step(kit, "CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "SET SESSION sql_mode = CONCAT_WS(',', @@SESSION.sql_mode, "
                   "'NO_AUTO_VALUE_ON_ZERO')", {}, "write"),
        _step(kit, "INSERT INTO t VALUES (0)", {}, "write"),
        _step(kit, "SELECT b FROM t", {"rows": [[kit.intcell(0)]]}, "read",
               basis="NO_AUTO_VALUE_ON_ZERO 下 0 按字面值存储"),
    ], notes="NO_AUTO_VALUE_ON_ZERO 模式下的 0"))
    seq += 1
    out.append(_case(kit, seq, "deep-auto-increment", "ai-requires-key", [
        _step(kit, "CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {"error_class": "auto_key_required"},
               "define", basis="手册：自增列必须定义为键（ER_WRONG_AUTO_KEY 1075）"),
    ], expect="reject", reject_step=1, notes="AUTO_INCREMENT 列必须是索引的一部分"))
    seq += 1
    out.append(_case(kit, seq, "deep-auto-increment", "ai-upper-bound", [
        _step(kit, "CREATE TABLE t (b TINYINT NOT NULL AUTO_INCREMENT PRIMARY KEY) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (127)", {}, "write"),
        _step(kit, "INSERT INTO t VALUES (NULL)", None, "write"),
        _step(kit, "SELECT b FROM t ORDER BY b", None, "read", independent=True),
    ], expect="no_criterion", no_criterion_reason=AI_UNDEFINED, notes="达到有符号上界 127后的自增行为仅作观察"))
    seq += 1
    out.append(_case(kit, seq, "deep-auto-increment", "ai-unsigned-upper-bound", [
        _step(kit, "CREATE TABLE t (b TINYINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (255)", {}, "write"),
        _step(kit, "INSERT INTO t VALUES (NULL)", None, "write"),
        _step(kit, "SELECT b FROM t ORDER BY b", None, "read", independent=True),
    ], expect="no_criterion", no_criterion_reason=AI_UNDEFINED, notes="达到无符号上界 255后的自增行为仅作观察"))
    return out, seq


# --------------------------------------------------------------------------- 索引与约束
def _index_cases(kit, start):
    seq = start
    out = []
    out.append(_case(kit, seq, "deep-index", "idx-plain-and-query", [
        _step(kit, "CREATE TABLE t (id INT PRIMARY KEY, b TINYINT, KEY i(b)) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (1, -128), (2, 0), (3, 127)", {}, "write"),
        _step(kit, "SELECT id FROM t WHERE b = 0 ORDER BY id",
               {"rows": [[kit.intcell(2)]]}, "read",
               basis="按索引列等值查询返回对应行"),
        _step(kit, "SELECT INDEX_NAME, NON_UNIQUE FROM information_schema.STATISTICS "
                   "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = 'i'",
               {"rows": [[kit.strcell("i"), kit.intcell(1)]]}, "observe",
               basis="普通二级索引 NON_UNIQUE=1"),
    ], notes="普通索引：写入、等值查询与索引元数据"))
    seq += 1
    out.append(_case(kit, seq, "deep-index", "idx-primary-duplicate", [
        _step(kit, "CREATE TABLE t (b TINYINT NOT NULL PRIMARY KEY) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (1)", {}, "write"),
        _step(kit, "INSERT INTO t VALUES (1)", {"error_class": "duplicate_key"}, "write",
               basis="主键重复被拒绝"),
        _step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(1)]]}, "read",
               basis="拒绝后行数不变", independent=True),
    ], expect="reject", reject_step=3, notes="主键：重复值被拒及拒绝后的数据状态"))
    seq += 1
    out.append(_case(kit, seq, "deep-index", "idx-primary-null", [
        _step(kit, "CREATE TABLE t (b TINYINT NOT NULL PRIMARY KEY) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (NULL)", {"error_class": "not_null_violation"}, "write",
               basis="主键列不接受 NULL"),
        _step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(0)]]}, "read",
               basis="拒绝后表为空", independent=True),
    ], expect="reject", reject_step=2, notes="主键：NULL 被拒及拒绝后的数据状态"))
    seq += 1
    out.append(_case(kit, seq, "deep-index", "idx-unique-null", [
        _step(kit, "CREATE TABLE t (b TINYINT, UNIQUE KEY u(b)) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (1), (NULL), (NULL)", {}, "write"),
        _step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(3)]]}, "read",
               basis="唯一索引允许多个 NULL"),
        _step(kit, "INSERT INTO t VALUES (1)", {"error_class": "duplicate_key"}, "write",
               basis="非 NULL 重复值被拒绝"),
        _step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(3)]]}, "read",
               basis="拒绝后行数不变", independent=True),
    ], expect="reject", reject_step=4, notes="唯一索引：NULL 可重复、非 NULL 重复被拒"))
    seq += 1
    out.append(_case(kit, seq, "deep-index", "idx-composite", [
        _step(kit, "CREATE TABLE t (a TINYINT, b TINYINT, KEY i(a, b)) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (1, 1), (1, 2), (2, 1)", {}, "write"),
        _step(kit, "SELECT a, b FROM t WHERE a = 1 ORDER BY b",
               {"rows": [[kit.intcell(1), kit.intcell(1)],
                         [kit.intcell(1), kit.intcell(2)]]}, "read",
               basis="联合索引按前缀列查询"),
        _step(kit, "SELECT SEQ_IN_INDEX, COLUMN_NAME FROM information_schema.STATISTICS "
                   "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND INDEX_NAME = 'i' "
                   "ORDER BY SEQ_IN_INDEX",
               {"rows": [[kit.intcell(1), kit.strcell("a")],
                         [kit.intcell(2), kit.strcell("b")]]}, "observe",
               basis="联合索引列顺序"),
    ], notes="联合索引：写入、前缀查询与列顺序"))
    seq += 1
    out.append(_case(kit, seq, "deep-index", "idx-prefix-not-applicable", [
        _step(kit, "CREATE TABLE t (b TINYINT, KEY i(b(4))) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
               {"error_class": "prefix_key"}, "define",
               basis="前缀长度只适用于字符串与二进制列"),
    ], expect="reject", reject_step=1, notes="TINYINT 不支持前缀索引"))
    seq += 1
    out.append(_case(kit, seq, "deep-index", "fk-parent-missing", [
        _step(kit, "CREATE TABLE p (b TINYINT NOT NULL PRIMARY KEY) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "CREATE TABLE t (b TINYINT, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO p VALUES (1)", {}, "write"),
        _step(kit, "INSERT INTO t VALUES (2)", {"error_class": "no_referenced_row"}, "write",
               basis="父行不存在时外键拒绝"),
        _step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(0)]]}, "read",
               basis="拒绝后子表为空", independent=True),
        _step(kit, "INSERT INTO t VALUES (1)", {}, "write", requires=[3],
               basis="父行存在时可写入（与被拒绝的插入无关）"),
        _step(kit, "SELECT b FROM t", {"rows": [[kit.intcell(1)]]}, "read", requires=[6],
               basis="成功写入后的子表数据"),
    ], expect="reject", reject_step=4, notes="外键：父行不存在被拒、拒绝后状态、父行存在可写入"))
    seq += 1
    out.append(_case(kit, seq, "deep-index", "fk-parent-delete-restrict", [
        _step(kit, "CREATE TABLE p (b TINYINT NOT NULL PRIMARY KEY) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "CREATE TABLE t (b TINYINT, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO p VALUES (1)", {}, "write"),
        _step(kit, "INSERT INTO t VALUES (1)", {}, "write"),
        _step(kit, "DELETE FROM p WHERE b = 1", {"error_class": "row_is_referenced"}, "write",
               basis="默认 RESTRICT：父行被引用时删除被拒"),
        _step(kit, "SELECT COUNT(*) FROM p", {"rows": [[kit.intcell(1)]]}, "read",
               basis="父行仍在", independent=True),
        _step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(1)]]}, "read",
               basis="子表行仍在", independent=True),
    ], expect="reject", reject_step=5, notes="外键：父行删除被拒及拒绝后的数据状态"))
    seq += 1
    out.append(_case(kit, seq, "deep-index", "fk-parent-update-restrict", [
        _step(kit, "CREATE TABLE p (b TINYINT NOT NULL PRIMARY KEY) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "CREATE TABLE t (b TINYINT, CONSTRAINT fk FOREIGN KEY (b) REFERENCES p(b)) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO p VALUES (1)", {}, "write"),
        _step(kit, "INSERT INTO t VALUES (1)", {}, "write"),
        _step(kit, "UPDATE p SET b = 2 WHERE b = 1", {"error_class": "row_is_referenced"},
               "write", basis="默认 RESTRICT：父行被引用时更新被拒"),
        _step(kit, "SELECT b FROM p", {"rows": [[kit.intcell(1)]]}, "read",
               basis="父行值未改变", independent=True),
        _step(kit, "SELECT b FROM t", {"rows": [[kit.intcell(1)]]}, "read",
               basis="子表行未改变", independent=True),
    ], expect="reject", reject_step=5, notes="外键：父行更新被拒及拒绝后的数据状态"))
    return out, seq


# --------------------------------------------------------------------------- 其他上下文
def _other_cases(kit, start):
    seq = start
    out = []
    out.append(_case(kit, seq, "deep-context", "ctx-default-literal", [
        _step(kit, "CREATE TABLE t (b TINYINT DEFAULT -128) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
               {}, "define"),
        _step(kit, "INSERT INTO t () VALUES ()", {}, "write"),
        _step(kit, "SELECT b FROM t", {"rows": [[kit.intcell(-128)]]}, "read",
               basis="字面量默认值在缺省写入时生效"),
        _step(kit, "SELECT COLUMN_DEFAULT, EXTRA FROM information_schema.COLUMNS "
                   "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'b'",
               {"rows": [[kit.strcell("-128"), kit.strcell("")]]}, "observe",
               basis="字面量默认值的元数据"),
    ], notes="字面量默认值：缺省写入的实际值与元数据"))
    seq += 1
    out.append(_case(kit, seq, "deep-context", "ctx-default-expression", [
        _step(kit, "CREATE TABLE t (b TINYINT DEFAULT (-128)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC",
               {}, "define"),
        _step(kit, "INSERT INTO t () VALUES ()", {}, "write"),
        _step(kit, "SELECT b FROM t", {"rows": [[kit.intcell(-128)]]}, "read",
               basis="表达式默认值在缺省写入时生效"),
        _step(kit, "SELECT COLUMN_DEFAULT, EXTRA FROM information_schema.COLUMNS "
                   "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' AND COLUMN_NAME = 'b'",
               {"rows": [[kit.strcell("-(128)"), kit.strcell("DEFAULT_GENERATED")]]}, "observe",
               basis="表达式默认值在元数据中标记 DEFAULT_GENERATED"),
    ], notes="表达式默认值：缺省写入的实际值与元数据"))
    seq += 1
    out.append(_case(kit, seq, "deep-context", "ctx-not-null-null-rejected", [
        _step(kit, "CREATE TABLE t (b TINYINT NOT NULL DEFAULT 0) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (1)", {}, "write"),
        _step(kit, "INSERT INTO t VALUES (NULL)", {"error_class": "not_null_violation"}, "write",
               basis="NOT NULL 列写入 NULL 被拒绝"),
        _step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(1)]]}, "read",
               basis="拒绝后行数不变", independent=True),
    ], expect="reject", reject_step=3, notes="NOT NULL：写入 NULL 被拒及拒绝后的状态"))
    seq += 1
    out.append(_case(kit, seq, "deep-context", "ctx-check-constraint", [
        _step(kit, "CREATE TABLE t (b TINYINT, CONSTRAINT chk CHECK (b >= 0)) "
                   "ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (1)", {}, "write"),
        _step(kit, "INSERT INTO t VALUES (-1)", {"error_class": "check_violation"}, "write",
               basis="CHECK 约束拒绝"),
        _step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(1)]]}, "read",
               basis="拒绝后行数不变", independent=True),
        _step(kit, "SELECT CONSTRAINT_NAME FROM information_schema.TABLE_CONSTRAINTS "
                   "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' "
                   "AND CONSTRAINT_TYPE = 'CHECK'",
               {"rows": [[kit.strcell("chk")]]}, "observe", basis="CHECK 约束存在",
               independent=True),
    ], expect="reject", reject_step=3, notes="CHECK 约束：拒绝、拒绝后状态与约束元数据"))
    seq += 1
    out.append(_case(kit, seq, "deep-context", "ctx-partition-key", [
        _step(kit, "CREATE TABLE t (b TINYINT NOT NULL) ENGINE=InnoDB "
                   "PARTITION BY KEY(b) PARTITIONS 2", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (-128), (0), (127)", {}, "write"),
        _step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(3)]]}, "read",
               basis="三行均写入"),
        _step(kit, "SELECT COUNT(DISTINCT PARTITION_NAME) FROM information_schema.PARTITIONS "
                   "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't' "
                   "AND PARTITION_NAME IS NOT NULL",
               {"rows": [[kit.intcell(2)]]}, "observe", basis="两个分区存在"),
    ], notes="KEY 分区：写入与分区数"))
    seq += 1
    out.append(_case(kit, seq, "deep-context", "ctx-view", [
        _step(kit, "CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (-128), (127)", {}, "write"),
        _step(kit, "CREATE VIEW v AS SELECT b FROM t", {}, "define"),
        _step(kit, "SELECT b FROM v ORDER BY b",
               {"rows": [[kit.intcell(-128)], [kit.intcell(127)]]}, "read",
               basis="视图返回基表数据"),
        _step(kit, "SELECT DATA_TYPE FROM information_schema.COLUMNS "
                   "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'v' AND COLUMN_NAME = 'b'",
               {"rows": [[kit.strcell("tinyint")]]}, "observe", basis="视图列类型"),
    ], notes="视图：数据与列类型"))
    seq += 1
    out.append(_case(kit, seq, "deep-context", "ctx-procedure", [
        _step(kit, "CREATE PROCEDURE sp(IN x TINYINT, OUT y TINYINT) "
                   "BEGIN SET y = x + 1; END", {}, "define"),
        _step(kit, "CALL sp(126, @y)", {}, "write"),
        _step(kit, "SELECT @y", {"rows": [[kit.intcell(127)]]}, "read",
               basis="存储过程参数按 TINYINT 计算"),
    ], notes="存储过程 IN/OUT 参数"))
    seq += 1
    out.append(_case(kit, seq, "deep-context", "ctx-function", [
        _step(kit, "CREATE FUNCTION f(x TINYINT) RETURNS TINYINT DETERMINISTIC "
                   "RETURN x * 2", {}, "define"),
        _step(kit, "SELECT f(63)", {"rows": [[kit.intcell(126)]]}, "read",
               basis="返回值在 TINYINT 范围内时按 TINYINT 返回"),
        _step(kit, "SELECT f(64)", {"error_class": "out_of_range"}, "read",
               basis="返回值 128 超出 TINYINT 上界，严格模式下报错"),
        _step(kit, "SELECT f(-64)", {"rows": [[kit.intcell(-128)]]}, "read",
               basis="负数返回值在范围内", independent=True),
    ], expect="reject", reject_step=3, notes="存储函数返回 TINYINT：范围内、越界与边界"))
    seq += 1
    out.append(_case(kit, seq, "deep-context", "ctx-temp-table", [
        _step(kit, "CREATE TEMPORARY TABLE tt (b TINYINT)", {}, "define"),
        _step(kit, "INSERT INTO tt VALUES (-128), (127)", {}, "write"),
        _step(kit, "SELECT b FROM tt ORDER BY b",
               {"rows": [[kit.intcell(-128)], [kit.intcell(127)]]}, "read",
               basis="临时表保存边界值"),
    ], notes="临时表"))
    seq += 1
    out.append(_case(kit, seq, "deep-context", "ctx-prepared-statement", [
        _step(kit, "CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "PREPARE s FROM 'INSERT INTO t VALUES (?)'", {}, "define"),
        _step(kit, "SET @v = -128", {}, "write"),
        _step(kit, "EXECUTE s USING @v", {}, "write"),
        _step(kit, "SET @v = 127", {}, "write"),
        _step(kit, "EXECUTE s USING @v", {}, "write"),
        _step(kit, "SELECT b FROM t ORDER BY b",
               {"rows": [[kit.intcell(-128)], [kit.intcell(127)]]}, "read",
               basis="SQL 级预处理绑定写入边界值"),
    ], notes="SQL 级预处理绑定（会话级句柄随连接关闭释放）"))
    return out, seq


# --------------------------------------------------------------------------- 取值与转换
def _value_cases(kit, start):
    seq = start
    out = []
    out.append(_case(kit, seq, "deep-value", "val-invalid-text-strict", [
        _step(kit, "CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES ('12abc')", {"error_class": "data_truncated"}, "write",
               basis="严格模式：带尾随字符的数字文本写入整数列报错 1265"),
        _step(kit, "SELECT COUNT(*) FROM t", {"rows": [[kit.intcell(0)]]}, "read",
               basis="被拒绝的写入不产生行", independent=True),
    ], expect="reject", reject_step=2, mode="strict",
        notes="严格模式写入 '12abc'：拒绝阶段、错误类别与拒绝后状态"))
    seq += 1
    out.append(_case(kit, seq, "deep-value", "val-invalid-text-loose", [
        _step(kit, "CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES ('12abc')", {"warning_subset": [1265]}, "write",
               basis="非严格模式：截断为数字前缀并告警 1265"),
        _step(kit, "SELECT b FROM t", {"rows": [[kit.intcell(12)]]}, "read",
               basis="实际存储值为数字前缀 12"),
    ], mode="loose", notes="非严格模式写入 '12abc'：告警与实际存储值"))
    seq += 1
    out.append(_case(kit, seq, "deep-value", "val-decimal-rounding", [
        _step(kit, "CREATE TABLE t (b TINYINT) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
        _step(kit, "INSERT INTO t VALUES (1.5), (-1.5), (2.5)", {}, "write"),
        _step(kit, "SELECT b FROM t ORDER BY b",
               {"rows": [[kit.intcell(-2)], [kit.intcell(2)], [kit.intcell(3)]]}, "read",
               basis="小数写入整数列时四舍五入到最近整数（1.5→2、-1.5→-2、2.5→3）"),
    ], notes="小数写入：四舍五入的实际存储值"))
    return out, seq


def deep_cases(catalog, kit):
    out = []
    seq = 1000
    for builder in (_gen_cases, _trigger_cases, _auto_increment_cases, _index_cases,
                    _value_cases, _other_cases):
        cases, seq = builder(kit, seq)
        out.extend(cases)
        seq += 1
    return out


def deep_factors(package=DEEP_PACKAGE):
    """把深度用例实际引用的因子/等级汇总成 catalog 因子（保证计划校验通过）。"""
    from lab.mysql8022 import casekit

    cases = deep_cases(None, casekit)
    levels_by_factor = {}
    for case in cases:
        for fid, lid in (case.get("factors") or {}).items():
            if not fid.startswith(f"fac.{package}.deep-"):
                continue
            levels_by_factor.setdefault(fid, {})[lid.split(".")[-1]] = lid
    out = []
    for fid in sorted(levels_by_factor):
        suffix = fid.split(".")[-1]
        name, applicable, source = DIMENSIONS[suffix]
        levels = levels_by_factor[fid]
        out.append({
            "factor_id": fid,
            "name": name,
            "unit": "none",
            "value_type": "enum",
            "applicable_when": applicable,
            "value_rule": None,
            "levels_generated": False,
            "source": [source],
            "status": "candidate",
            "note": "TINYINT 深度样板维度（审计返工新增）",
            "levels": [
                {"level_id": lid, "slug": slug, "value": slug, "value_rule": None,
                 "class": "enum", "boundary": False, "unit": "none", "note": ""}
                for slug, lid in sorted(levels.items())
            ],
        })
    return out


# Reviewed against the frozen predicates. Keep the scope of each claim at one concrete case.
DEEP_STATEMENTS = {
    1000: "VIRTUAL g AS (b) 随 b 从 -128 更新到 127，再更新到 NULL，每次 g 均与 b 相同。",
    1001: "STORED g AS (b) 在 -128、0、127 三行上等于 b。将 0 更新为 1 后，g 也为 1。",
    1002: "无符号 VIRTUAL g AS (b) 对 0 和 255 原样返回，列类型包含 unsigned。",
    1003: "VIRTUAL g AS (b+1) 在 b=126 时得到 127。写入导致 g=128 的行被拒，表内仍为一行。",
    1004: "VIRTUAL g AS (b) 可供下一列 h AS (g*2) 引用。b 从 10 改成 -64 后 h 从 20 变为 -128。",
    1005: "给 VIRTUAL g AS (b) 显式写 DEFAULT 且 b=5，回读 (b,g) 为 (5,5)。",
    1006: "向 VIRTUAL g AS (b) 显式 INSERT (b,g)=(1,2) 被拒，表仍为空。",
    1007: "在 (b,g)=(5,5) 上显式 UPDATE 虚拟生成列 g=1 被拒，回读仍为 (5,5)。",
    1008: "STORED g AS (b*2) 在 b=63 时为 126，更新 b=-64 后为 -128。",
    1009: "BEFORE INSERT 将 NEW.b 加 1。输入 10 后表值和日志值均为 11，日志一行。",
    1010: "AFTER INSERT 对 -128 和 127 各记一条 NEW.b，日志共两行。",
    1011: "BEFORE UPDATE 将 OLD.b 与 NEW.b 记为 10 和 20，更新后表值为 20。",
    1012: "AFTER UPDATE 将 OLD.b 与 NEW.b 记为 10 和 -128，更新后表值为 -128。",
    1013: "BEFORE UPDATE 将 NEW.b 翻倍，更新请求值 61，日志和表内值均为 122。",
    1014: "删除值 7 时 BEFORE DELETE 和 AFTER DELETE 各记录一次 OLD.b=7，删除后表为空。",
    1015: "BEFORE INSERT 触发器引用 OLD.b，创建触发器时被拒。",
    1016: "AFTER DELETE 触发器引用 NEW.b，创建触发器时被拒。",
    1017: "BEFORE INSERT 读取虚拟生成列 NEW.g，当前样例创建和插入成功，@seen 为 5。与手册限制冲突。",
    1018: "BEFORE INSERT 对虚拟生成列赋 NEW.g=1，插入 b=5 后回读 (5,5)。与手册限制冲突。",
    1019: "空表自增主键一次插入三个 NULL，得到 1、2、3。",
    1020: "空表自增主键先写 10 再写 NULL，得到 10、11。",
    1021: "自增主键先写 -5 再写 NULL，本次回读 -5、1。仅为观察。",
    1022: "默认模式下向空表自增主键写 0，回读 1。",
    1023: "会话加入 NO_AUTO_VALUE_ON_ZERO 后向空表自增主键写 0，回读 0。",
    1024: "只声明一个无键的 NOT NULL AUTO_INCREMENT 列，建表被拒。",
    1025: "有符号自增主键先写 127 再写 NULL，本次收到 1062，回读只有 127。仅为观察。",
    1026: "无符号自增主键先写 255 再写 NULL，本次收到 1062，回读只有 255。仅为观察。",
    1027: "普通索引 i(b) 的 NON_UNIQUE=1，三行中按 b=0 查询得到 id=2。未判定执行计划。",
    1028: "主键第二次写入 1 被拒，行数仍为 1。",
    1029: "向非空主键写入 NULL 被拒，表仍为空。",
    1030: "唯一索引接受 1、NULL、NULL，重复写 1 被拒，表内仍有三行。",
    1031: "联合索引元数据列序为 a、b。按 a=1 查询得到 (1,1) 和 (1,2)。未判定执行计划。",
    1032: "用 KEY i(b(4)) 为整数列定义前缀索引，建表被拒。",
    1033: "父表仅含 1，子表写 2 被拒且表仍为空，随后写 1 成功并回读为 1。",
    1034: "子表引用父键 1，未指定级联动作时删除该父行被拒，父子表各保留一行。",
    1035: "子表引用父键 1，未指定级联动作时把父键更新为 2 被拒，父子表值仍为 1。",
    1036: "严格模式向整数列写入 '12abc' 被拒，表仍为空。",
    1037: "非严格模式写入 '12abc' 得到告警 1265，回读 12。",
    1038: "写入 1.5、-1.5、2.5 后，按值排序回读 -2、2、3。",
    1039: "DEFAULT -128 在缺省写入时得到 -128，元数据默认值为 -128，EXTRA 为空串。",
    1040: "DEFAULT (-128) 在缺省写入时得到 -128，EXTRA 为 DEFAULT_GENERATED。",
    1041: "NOT NULL DEFAULT 0 列已有一行，显式写 NULL 被拒，行数仍为 1。",
    1042: "CHECK (b >= 0) 接受 1，拒绝 -1，表内仍有一行，元数据包含约束 chk。",
    1043: "KEY(b) 两分区表接受 -128、0、127 三行，元数据列出两个分区。未验证行的分区归属。",
    1044: "视图读回 -128、127，视图列 DATA_TYPE 为 tinyint。",
    1045: "存储过程使用 TINYINT IN 和 OUT 参数，输入 126 执行加一后读回 127。",
    1046: "返回 TINYINT 的函数计算 x*2，f(63)=126，f(64) 越界被拒，之后 f(-64)=-128。",
    1047: "临时表 tt 的整数列可写入并回读 -128、127。",
    1048: "SQL 级 PREPARE 绑定两次插入后读回 -128、127。范围限 SQL 级会话变量绑定。",
}


def deep_claims():
    from lab.mysql8022 import casekit
    for case in deep_cases(None, casekit):
        cid = case["case_id"]
        n = int(cid.rsplit(".", 1)[1])
        steps = case["steps"]
        status = {"no_criterion":"observed", "conflict":"conflict"}.get(case["expect"], "verified")
        mode = case["session"].get("sql_mode", "instance-default")
        dim = next(k.split(".")[-1] for k in case["factors"] if ".deep-" in k)
        if n == 1023:
            mode = "instance-default + NO_AUTO_VALUE_ON_ZERO"
        basis = "。".join(step["basis"] for step in steps if step.get("basis"))
        item = {
            "slug": "deep-" + cid.split(".")[-2],
            "statement": "TINYINT 样例中，" + DEEP_STATEMENTS[n],
            "conditions": {"case_id": cid, "sql_mode": mode, "definition": steps[0]["sql"]},
            "status": status, "independent_criterion": status == "verified",
            "criterion": case.get("no_criterion_reason") or basis + "。冻结计划逐步断言，参考 " + DIMENSIONS[dim][2]["url"],
            "conflict_basis": case.get("conflict_basis"),
            "assertion_scope": case["assertion_scope"],
            "select": {"case_id":cid},
        }
        if status == "verified":
            item["evidence"] = [{"select":{"case_id":cid}, "steps":[
                {"step":f"s{i:02d}", "expect_phase":s["phase"], "sql_contains":s["sql"],
                 "criterion_keys":sorted(s["expected"])} for i,s in enumerate(steps,1)]}]
        yield item
