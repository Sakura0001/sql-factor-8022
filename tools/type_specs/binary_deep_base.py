"""BINARY / VARBINARY 深度样板的公共部分（上下文、判据约定、用例构造器）。

设计约定（与 lab/mysql8022/run.py 的判定语义配套）：
- 每个用例带 reset_sql / cleanup_sql，清理 t / log / p / v / f / sp 等辅助对象，避免跨用例污染。
- 只在**手册或规则能给出独立判据**时写 expected；没有可采信判据的步骤 expected 保持 None，
  并在 no_criterion_reason 写明原因（不得从实测结果反填预期）。
- 含有「预期被拒绝」步骤的用例，expect="reject" 并显式声明 reject_step；
  被拒绝之后的状态回查步骤标记 independent，必须照常执行。
- 步骤默认依赖前一步；需要跨过被拒绝步骤继续执行的，用 requires 显式指定前置步骤。
- 手册与实测不一致时用 expect="conflict" 登记，不强行改成通过。
"""
from __future__ import annotations

RESET_SQL = [
    "DROP TABLE IF EXISTS t",
    "DROP TABLE IF EXISTS log",
    "DROP TABLE IF EXISTS p",
    "DROP VIEW IF EXISTS v",
    "DROP FUNCTION IF EXISTS f",
    "DROP PROCEDURE IF EXISTS sp",
]
CLEANUP_SQL = list(RESET_SQL)

STRICT_MODE = ("'STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,"
               "ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION'")
LOOSE_MODE = "'NO_ENGINE_SUBSTITUTION'"

BINARY_MANUAL = "https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html"
GENCOL_MANUAL = "https://dev.mysql.com/doc/refman/8.0/en/create-table-generated-columns.html"
TRIGGER_MANUAL = "https://dev.mysql.com/doc/refman/8.0/en/create-trigger.html"
INDEX_MANUAL = "https://dev.mysql.com/doc/refman/8.0/en/create-index.html"
FK_MANUAL = "https://dev.mysql.com/doc/refman/8.0/en/create-table-foreign-keys.html"
SQLMODE_MANUAL = "https://dev.mysql.com/doc/refman/8.0/en/sql-mode.html"

# 深度维度 -> (因子后缀, 名称, 适用条件, 手册来源)
DIMENSIONS = {
    "deep-length": (
        "BINARY/VARBINARY 长度与输入深度场景",
        "BINARY(M)/VARBINARY(M) 的声明长度（含省略长度、0、1、普通长度、上界与相邻值）与写入输入"
        "（NULL、空串、空格、尾空格、零字节、嵌入零、数字与数字文本、字母、多字节字符、十六进制字面量）",
        {"type": "manual", "url": BINARY_MANUAL,
         "note": "BINARY 定长右补 0x00、VARBINARY 变长按字节保存；8.0 手册跨补丁更新，仅作候选来源"},
    ),
    "deep-write": (
        "BINARY/VARBINARY 写入与比较深度场景",
        "严格/非严格模式下短值、等长、超长的写入与回读，UPDATE/DELETE、多行写入、比较、排序、唯一键与 NULL",
        {"type": "manual", "url": SQLMODE_MANUAL,
         "note": "严格模式越界报错、非严格模式截断并告警；8.0 手册跨补丁更新，仅作候选来源"},
    ),
    "deep-gen": (
        "BINARY/VARBINARY 生成列深度场景",
        "BINARY/VARBINARY 作为生成列的来源列或结果列（VIRTUAL/STORED、恒等与非恒等表达式、"
        "INSERT/UPDATE 重算、DEFAULT、显式写入限制、索引与拒绝后状态）",
        {"type": "manual", "url": GENCOL_MANUAL,
         "note": "生成列定义、结果类型与显式写入限制；8.0 手册跨补丁更新，仅作候选来源"},
    ),
    "deep-trigger": (
        "BINARY/VARBINARY 触发器深度场景",
        "BINARY/VARBINARY 普通列或生成列在 BEFORE/AFTER INSERT/UPDATE/DELETE 触发器中的读取与赋值",
        {"type": "manual", "url": TRIGGER_MANUAL,
         "note": "NEW/OLD 的适用时机与生成列引用限制；8.0 手册跨补丁更新，仅作候选来源"},
    ),
    "deep-index": (
        "BINARY/VARBINARY 索引与约束深度场景",
        "BINARY/VARBINARY 在普通索引、唯一索引、主键、前缀索引、联合索引与外键中的声明接受与运行效果",
        {"type": "manual", "url": INDEX_MANUAL,
         "note": "索引、前缀索引与外键约束规则；8.0 手册跨补丁更新，仅作候选来源"},
    ),
}


# --------------------------------------------------------------------------- 原子因子
# fix-03 任务 10：把深度用例拆成可复用的原子因子。
# 约定：
# - 原子因子按包命名（fac.<pkg>.atom-<key>），等级 slug 在 BINARY/VARBINARY 两个包中保持一致，
#   便于跨类型检索同一条件；
# - 只记录用例真正用到的维度，不为每例填满无关字段；
# - 输入 SQL / 参数 / 派生特征 / 观察结果分开：观察结果（存储后 HEX、长度、是否 NULL）
#   写入用例的 resolved，不写成因子；
# - NULL 没有字节数：input-length 与 length-relation 对 NULL 输入不设值（或设 not-applicable）。
ATOM_SPECS = {
    "decl-length": {
        "name": "声明长度 M",
        "unit": "byte",
        "applicable_when": "BINARY(M)/VARBINARY(M) 列的声明长度；省略长度单独成级",
        "source": {"type": "manual", "url": BINARY_MANUAL,
                   "note": "BINARY 的 M 默认 1、上限 255；VARBINARY 必须给出 M、上限 65535；"
                           "有效上界还受表结构与行格式约束"},
        "levels": {
            "omitted": {"value": "省略长度", "boundary": False},
            "m0": {"value": "M=0", "boundary": True},
            "m1": {"value": "M=1", "boundary": True},
            "m2": {"value": "M=2", "boundary": False},
            "m3": {"value": "M=3", "boundary": False},
            "m4": {"value": "M=4", "boundary": False},
            "m8": {"value": "M=8", "boundary": False},
            "m254": {"value": "M=254", "boundary": True},
            "m255": {"value": "M=255", "boundary": True},
            "m256": {"value": "M=256", "boundary": True},
            "m32766": {"value": "M=32766", "boundary": False},
            "m65531": {"value": "M=65531", "boundary": True},
            "m65532": {"value": "M=65532", "boundary": True},
            "m65533": {"value": "M=65533", "boundary": True},
            "m65534": {"value": "M=65534", "boundary": True},
            "m65535": {"value": "M=65535", "boundary": True},
            "m65536": {"value": "M=65536", "boundary": True},
            "other": {"value": "其它长度", "boundary": False},
        },
    },
    "input-value-type": {
        "name": "输入值类型",
        "unit": "none",
        "applicable_when": "写入或比较时提供的输入值形态",
        "source": {"type": "manual", "url": BINARY_MANUAL,
                   "note": "字符串、十六进制字面量与数值在进入二进制列时的形态差异"},
        "levels": {
            "sql-null": {"value": "SQL NULL", "boundary": False},
            "empty-string": {"value": "空串 ''", "boundary": True},
            "space": {"value": "单个空格", "boundary": False},
            "trailing-space": {"value": "带尾空格", "boundary": False},
            "leading-zero": {"value": "首零字节", "boundary": False},
            "embedded-zero": {"value": "内嵌零字节（后续仍有非零字节）", "boundary": False},
            "trailing-zero": {"value": "尾零字节", "boundary": False},
            "zero-only": {"value": "全零字节", "boundary": False},
            "integer": {"value": "整数字面量", "boundary": False},
            "numeric-text": {"value": "数字文本", "boundary": False},
            "letters": {"value": "字母文本", "boundary": False},
            "multibyte": {"value": "多字节字符", "boundary": False},
            "hex-literal": {"value": "X'…' 十六进制字面量", "boundary": False},
            "hex-numeric-literal": {"value": "0x… 十六进制字面量", "boundary": False},
            "odd-hex": {"value": "奇数位十六进制字面量", "boundary": True},
            "repeat-fill": {"value": "REPEAT() 填充值", "boundary": False},
            "concat-expression": {"value": "CONCAT() 表达式", "boundary": False},
            "default-omitted": {"value": "省略值（使用 DEFAULT）", "boundary": False},
            "explicit-value": {"value": "显式等长值", "boundary": False},
        },
    },
    "input-length": {
        "name": "输入字节数 n",
        "unit": "byte",
        "applicable_when": "输入值的实际字节数；NULL 输入不设该因子",
        "source": {"type": "manual", "url": BINARY_MANUAL,
                   "note": "n 为输入值按连接字符集编码后的字节数"},
        "levels": {
            "n0": {"value": "n=0", "boundary": True},
            "n1": {"value": "n=1", "boundary": True},
            "n2": {"value": "n=2", "boundary": False},
            "n3": {"value": "n=3", "boundary": False},
            "n4": {"value": "n=4", "boundary": False},
            "n5": {"value": "n=5", "boundary": False},
            "n8": {"value": "n=8", "boundary": False},
            "n255": {"value": "n=255", "boundary": True},
            "n65535": {"value": "n=65535", "boundary": True},
            "other": {"value": "其它字节数", "boundary": False},
        },
    },
    "length-relation": {
        "name": "n 相对 M 的关系",
        "unit": "none",
        "applicable_when": "输入字节数 n 与声明长度 M 的关系；无输入或 NULL 时为 not-applicable",
        "source": {"type": "manual", "url": BINARY_MANUAL,
                   "note": "短值补齐、等长原样、超长在严格模式报错/非严格模式截断"},
        "levels": {
            "shorter": {"value": "n < M", "boundary": False},
            "exact": {"value": "n = M", "boundary": False},
            "overlong": {"value": "n > M", "boundary": True},
            "not-applicable": {"value": "不适用（NULL 或无输入）", "boundary": False},
        },
    },
    "zero-byte-position": {
        "name": "零字节位置",
        "unit": "none",
        "applicable_when": "输入值中 0x00 字节的位置",
        "source": {"type": "manual", "url": BINARY_MANUAL,
                   "note": "尾零与内嵌零对补齐与比较的影响不同，必须区分"},
        "levels": {
            "none": {"value": "无零字节", "boundary": False},
            "leading": {"value": "首字节为零", "boundary": False},
            "embedded": {"value": "中间字节为零且其后仍有非零字节", "boundary": False},
            "trailing": {"value": "末尾字节为零", "boundary": False},
            "only-zero": {"value": "全部为零", "boundary": False},
            "not-applicable": {"value": "不适用（NULL 或无输入）", "boundary": False},
        },
    },
    "operation": {
        "name": "操作类型",
        "unit": "none",
        "applicable_when": "用例中被测的主要语句类型",
        "source": {"type": "manual", "url": BINARY_MANUAL, "note": "DDL 与 DML 行为分开验证"},
        "levels": {
            "create-table": {"value": "CREATE TABLE", "boundary": False},
            "insert": {"value": "INSERT", "boundary": False},
            "update": {"value": "UPDATE", "boundary": False},
            "delete": {"value": "DELETE", "boundary": False},
            "select": {"value": "SELECT", "boundary": False},
            "index-ddl": {"value": "索引 DDL", "boundary": False},
            "constraint-ddl": {"value": "约束 DDL", "boundary": False},
            "trigger-ddl": {"value": "CREATE TRIGGER", "boundary": False},
            "metadata-query": {"value": "information_schema / SHOW 查询", "boundary": False},
            "explain": {"value": "EXPLAIN", "boundary": False},
        },
    },
    "row-shape": {
        "name": "语句行形态",
        "unit": "row",
        "applicable_when": "单行或多行语句，以及异常行在批次中的位置",
        "source": {"type": "manual", "url": SQLMODE_MANUAL,
                   "note": "严格模式下事务表语句失败会整体回滚"},
        "levels": {
            "single-row": {"value": "单行", "boundary": False},
            "multi-row": {"value": "多行", "boundary": False},
            "multi-row-bad-first": {"value": "多行，异常行在首行", "boundary": False},
            "multi-row-bad-middle": {"value": "多行，异常行在中间", "boundary": False},
            "multi-row-bad-last": {"value": "多行，异常行在末行", "boundary": False},
            "not-applicable": {"value": "不适用", "boundary": False},
        },
    },
    "object-role": {
        "name": "对象角色",
        "unit": "none",
        "applicable_when": "被测实体在用例中的角色",
        "source": {"type": "manual", "url": INDEX_MANUAL,
                   "note": "父键/子键、来源列/结果列、OLD/NEW 必须分开"},
        "levels": {
            "storage-column": {"value": "存储列", "boundary": False},
            "generated-source": {"value": "生成列来源列", "boundary": False},
            "generated-result": {"value": "生成列结果列", "boundary": False},
            "parent-key": {"value": "外键父键", "boundary": False},
            "child-key": {"value": "外键子键", "boundary": False},
            "trigger-new": {"value": "触发器 NEW", "boundary": False},
            "trigger-old": {"value": "触发器 OLD", "boundary": False},
            "log-column": {"value": "触发器日志列", "boundary": False},
            "input-literal": {"value": "输入字面量", "boundary": False},
            "metadata-entity": {"value": "元数据实体", "boundary": False},
        },
    },
    "generated-form": {
        "name": "生成列形态",
        "unit": "none",
        "applicable_when": "实体作为生成列时的形态；非生成列为 none",
        "source": {"type": "manual", "url": GENCOL_MANUAL,
                   "note": "VIRTUAL 与 STORED、来源列与结果列分别验证"},
        "levels": {
            "none": {"value": "非生成列", "boundary": False},
            "virtual-source": {"value": "VIRTUAL 来源列", "boundary": False},
            "virtual-result": {"value": "VIRTUAL 结果列", "boundary": False},
            "stored-source": {"value": "STORED 来源列", "boundary": False},
            "stored-result": {"value": "STORED 结果列", "boundary": False},
        },
    },
    "trigger-timing": {
        "name": "触发器时机",
        "unit": "none",
        "applicable_when": "触发器事件与时机；非触发器用例为 none",
        "source": {"type": "manual", "url": TRIGGER_MANUAL,
                   "note": "BEFORE/AFTER × INSERT/UPDATE/DELETE"},
        "levels": {
            "none": {"value": "无触发器", "boundary": False},
            "before-insert": {"value": "BEFORE INSERT", "boundary": False},
            "after-insert": {"value": "AFTER INSERT", "boundary": False},
            "before-update": {"value": "BEFORE UPDATE", "boundary": False},
            "after-update": {"value": "AFTER UPDATE", "boundary": False},
            "before-delete": {"value": "BEFORE DELETE", "boundary": False},
            "after-delete": {"value": "AFTER DELETE", "boundary": False},
        },
    },
    "trigger-io": {
        "name": "触发器读写方向",
        "unit": "none",
        "applicable_when": "触发器中对 OLD/NEW 的读取或赋值；非触发器用例为 none",
        "source": {"type": "manual", "url": TRIGGER_MANUAL,
                   "note": "读取与赋值必须分开；生成列的读取/赋值单列"},
        "levels": {
            "none": {"value": "无", "boundary": False},
            "read-new": {"value": "读取 NEW", "boundary": False},
            "read-old": {"value": "读取 OLD", "boundary": False},
            "assign-new": {"value": "赋值 NEW", "boundary": False},
            "assign-old": {"value": "赋值 OLD", "boundary": False},
            "read-generated-new": {"value": "读取生成列 NEW", "boundary": False},
            "read-generated-old": {"value": "读取生成列 OLD", "boundary": False},
            "assign-generated-new": {"value": "赋值生成列 NEW", "boundary": False},
        },
    },
    "table-context": {
        "name": "表结构上下文",
        "unit": "none",
        "applicable_when": "被测表的可空性、其它列与角色",
        "source": {"type": "manual", "url": BINARY_MANUAL,
                   "note": "行大小上界取决于可空性、其它列与行格式，不能只按类型名计算"},
        "levels": {
            "single-column-nullable": {"value": "单列可空", "boundary": False},
            "single-column-not-null": {"value": "单列 NOT NULL", "boundary": False},
            "with-other-column": {"value": "含其它列", "boundary": False},
            "partition-key": {"value": "作为分区键", "boundary": False},
            "parent-table": {"value": "外键父表", "boundary": False},
            "child-table": {"value": "外键子表", "boundary": False},
            "temp-table": {"value": "临时表", "boundary": False},
            "view": {"value": "视图", "boundary": False},
        },
    },
    "connection-charset": {
        "name": "连接字符集",
        "unit": "none",
        "applicable_when": "输入值依赖连接字符集时记录（执行器固定 utf8mb4）",
        "source": {"type": "manual", "url": BINARY_MANUAL,
                   "note": "多字节输入的字节数取决于连接字符集；未做转换对照时结论必须收窄"},
        "levels": {"utf8mb4": {"value": "utf8mb4", "boundary": False}},
    },
}


def atom_factor_id(package, key):
    return f"fac.{package}.atom-{key}"


def atom_level_id(package, key, slug):
    return f"lvl.{package}.atom-{key}.{slug}"


def atom_factors(package, atoms):
    """{atom_key: slug} -> {factor_id: level_id}"""
    out = {}
    for key, slug in (atoms or {}).items():
        if key not in ATOM_SPECS:
            raise KeyError(f"未知原子因子：{key}")
        if slug not in ATOM_SPECS[key]["levels"]:
            raise KeyError(f"原子因子 {key} 没有等级 {slug}")
        out[atom_factor_id(package, key)] = atom_level_id(package, key, slug)
    return out


def atom_catalog_factors(package, used):
    """把实际用到的原子因子/等级生成 catalog 因子。used: {factor_id: {level_id}}"""
    out = []
    by_key = {}
    for fid, lids in used.items():
        key = fid.split(".atom-")[-1]
        by_key.setdefault(key, {})[fid] = lids
    for key in sorted(by_key):
        spec = ATOM_SPECS[key]
        levels = []
        for fid, lids in by_key[key].items():
            for lid in sorted(lids):
                slug = lid.split(".")[-1]
                meta = spec["levels"][slug]
                levels.append({
                    "level_id": lid, "slug": slug, "value": meta["value"], "value_rule": None,
                    "class": "boundary" if meta.get("boundary") else "enum",
                    "boundary": bool(meta.get("boundary")), "unit": spec["unit"], "note": "",
                })
        out.append({
            "factor_id": atom_factor_id(package, key),
            "name": spec["name"],
            "unit": spec["unit"],
            "value_type": "enum",
            "applicable_when": spec["applicable_when"],
            "value_rule": None,
            "levels_generated": False,
            "source": [spec["source"]],
            "status": "candidate",
            "note": "fix-03 原子因子（可跨类型复用同一 slug）",
            "levels": levels,
        })
    return out


class Ctx:
    """某个类型包（BINARY 或 VARBINARY）的深度用例上下文。"""

    def __init__(self, package, type_name, padded, extra_seq_base=1900):
        self.package = package
        self.name = type_name          # "BINARY" / "VARBINARY"
        self.padded = padded           # BINARY 定长右补 0x00
        self.max_m = 255 if padded else 65535
        self._extra_seq = extra_seq_base

    def extra_seq(self):
        """新增用例专用编号（1900 起），保证既有 case_id 不漂移。"""
        self._extra_seq += 1
        return self._extra_seq

    def decl(self, m):
        return self.name if m is None else f"{self.name}({m})"

    def case(self, kit, seq, dimension, scenario, steps, statement, expect="success", notes="",
             reject_step=None, conflict_expect=None, conflict_basis=None,
             no_criterion_reason=None, resolved=None, mode="instance-default",
             atoms=None, subject_atoms=None, extra_bindings=None):
        factors = {
            f"fac.{self.package}.{dimension}": f"lvl.{self.package}.{dimension}.{scenario}",
            "fac.shared.session-sql-mode": f"lvl.shared.session-sql-mode.{mode}",
        }
        # 原子因子（fix-03 任务 10）：与场景因子并存，场景名只用于描述组合
        factors.update(atom_factors(self.package, atoms))
        session = {"sql_mode": STRICT_MODE} if mode == "strict" else (
            {"sql_mode": LOOSE_MODE} if mode == "loose" else {})
        case = kit.case(self.package, scenario, seq, factors, steps, expect=expect, notes=notes,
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
        subject_factors = atom_factors(self.package, subject_atoms) if subject_atoms else None
        case["bindings"] = [
            kit.binding(cid, "b", "column", "t.b", "subject",
                        [f"s{i:02d}" for i in range(1, len(final) + 1)],
                        decl=final[0]["sql"], primary=True,
                        note=f"被测：{self.name} 列及其上下文行为", factors=subject_factors),
            kit.binding(cid, None, "table", "t", "context", ["s01"], decl="InnoDB DYNAMIC",
                        slug="table"),
            kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
        ]
        for item in (extra_bindings or []):
            case["bindings"].append(kit.binding(
                cid, item.get("alias"), item["entity_kind"], item["entity_ref"], item["role"],
                item.get("steps", ["all"]), decl=item.get("decl"),
                primary=False, note=item.get("note", ""), slug=item.get("slug"),
                factors=atom_factors(self.package, item.get("atoms"))))
        return {"case": case, "statement": statement, "dimension": dimension}


def step(kit, sql, expected=None, phase="sql", basis=None, requires=None, independent=False):
    item = kit.step(sql, expected, phase, basis)
    if independent:
        item["independent"] = True
    if requires is not None:
        item["requires"] = list(requires)
    return item
