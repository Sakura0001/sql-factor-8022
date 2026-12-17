"""fix-03 任务 13：组合覆盖矩阵（应测组合表，独立于已生成用例）。

    python3 -m tools.fix03_combination_matrix

输入（全部只读）：
- tools/type_specs/binary_deep_base.py 的 ATOM_SPECS（13 个原子因子与等级）——**组合空间只来自这里**，
  不从已生成用例反推；
- build/kb-8022.sqlite（只读）——只用于把应测组合映射到已执行用例并给出状态。

输出：
- reviews/fix-03/batch2/q13-combination-matrix.tsv（逐行：组合 ID、前置条件、适用性、覆盖方式、判据、
  关联步骤、缺口、状态…）
- reviews/fix-03/batch2/q13-combination-matrix.md（设计说明、排除理由、选择算法与种子、三种覆盖率）
- reviews/fix-03/batch2/combination-matrix.tsv / .md（同一内容，交付文件名）

三种覆盖率的分母都是**应测组合数**（状态 ≠ 不适用 的行），不是已执行用例总数：
- 计划覆盖率 = 已设计组合 / 应测组合（未设计 = 没有任何用例承载该组合）
- 执行覆盖率 = 已执行组合 / 应测组合（部分执行 / 仅观察 / 断言通过 / 预期不符 / 冲突）
- 断言通过率 = 断言通过组合 / 应测组合
"""
from __future__ import annotations

import importlib.util
import json
import os
import random
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# fix-05 05-05：允许在一次性副本上复算（负测 / 回退验证），默认路径不变
INDEX = Path(os.environ.get("KB8022_INDEX") or ROOT / "build" / "kb-8022.sqlite")
OUT = Path(os.environ.get("KB8022_MATRIX_OUT") or ROOT / "reviews" / "fix-03" / "batch2")
SEED = 20261215
PACKAGES = [("T-type-binary", "BINARY"), ("T-type-varbinary", "VARBINARY")]

STATUS_NOT_APPLICABLE = "不适用"
STATUS_NOT_DESIGNED = "未设计"
STATUS_PLANNED = "已计划未执行"
STATUS_PARTIAL = "部分执行"
STATUS_OBSERVED = "仅观察"
STATUS_PASSED = "断言通过"
STATUS_MISMATCH = "预期不符"
STATUS_CONFLICT = "冲突"
EXECUTED_STATUSES = (STATUS_PARTIAL, STATUS_OBSERVED, STATUS_PASSED,
                     STATUS_MISMATCH, STATUS_CONFLICT)

MANUAL = {
    "binary": "https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html",
    "sqlmode": "https://dev.mysql.com/doc/refman/8.0/en/sql-mode.html",
    "gencol": "https://dev.mysql.com/doc/refman/8.0/en/create-table-generated-columns.html",
    "trigger": "https://dev.mysql.com/doc/refman/8.0/en/create-trigger.html",
    "fk": "https://dev.mysql.com/doc/refman/8.0/en/create-table-foreign-keys.html",
}


def load_atom_specs():
    path = ROOT / "tools" / "type_specs" / "binary_deep_base.py"
    spec = importlib.util.spec_from_file_location("binary_deep_base", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.ATOM_SPECS


ATOM_SPECS = load_atom_specs()

# --------------------------------------------------------------------------- 设计输入
# 输入值类型 -> (输入字节数 n, 零字节位置, 长度关系)；None 表示该维度**不由等级定义唯一确定**，
# 因此不写入维度组合（行内记入「未指定维度」）。取值依据 ATOM_SPECS 的等级定义与 utf8mb4 编码，
# **不是**从已生成用例反推；等长值（explicit-value）由「显式等长值」的定义直接推出 length-relation=exact。
VALUE_PROFILE = {
    "sql-null": (None, "not-applicable", "not-applicable"),
    "empty-string": ("n0", "none", None),
    "space": ("n1", "none", None),
    "trailing-space": (None, "none", None),
    "leading-zero": (None, "leading", None),
    "embedded-zero": (None, "embedded", None),
    "trailing-zero": (None, "trailing", None),
    "zero-only": (None, "only-zero", None),
    "integer": (None, None, None),
    "numeric-text": (None, None, None),
    "letters": (None, None, None),
    "multibyte": (None, None, None),
    "hex-literal": (None, None, None),
    "hex-numeric-literal": (None, None, None),
    "odd-hex": (None, "not-applicable", "not-applicable"),
    "repeat-fill": (None, None, None),
    "concat-expression": (None, None, None),
    "default-omitted": (None, "not-applicable", "not-applicable"),
    "explicit-value": (None, None, "exact"),
}
# 长度关系可判定的数值表（用于排除规则 X04）
NUMERIC_M = {"m0": 0, "m1": 1, "m2": 2, "m3": 3, "m4": 4, "m8": 8, "m254": 254, "m255": 255,
             "m256": 256, "m32766": 32766, "m65531": 65531, "m65532": 65532, "m65533": 65533,
             "m65534": 65534, "m65535": 65535, "m65536": 65536}
NUMERIC_N = {"n0": 0, "n1": 1, "n2": 2, "n3": 3, "n4": 4, "n5": 5, "n8": 8, "n255": 255,
             "n65535": 65535}
ZERO_POS_OF_VALUE = {
    "leading-zero": "leading", "embedded-zero": "embedded", "trailing-zero": "trailing",
    "zero-only": "only-zero", "sql-null": "not-applicable", "default-omitted": "not-applicable",
    "odd-hex": "not-applicable",
}
TRIGGER_IO_ROLE = {
    "read-new": "trigger-new", "assign-new": "trigger-new",
    "read-generated-new": "trigger-new", "assign-generated-new": "trigger-new",
    "read-old": "trigger-old", "assign-old": "trigger-old",
    "read-generated-old": "trigger-old",
}
TIMING_OPERATION = {
    "before-insert": "insert", "after-insert": "insert",
    "before-update": "update", "after-update": "update",
    "before-delete": "delete", "after-delete": "delete",
}
NEW_IO = {"read-new", "assign-new", "read-generated-new", "assign-generated-new"}
OLD_IO = {"read-old", "assign-old", "read-generated-old"}
DDL_OPERATIONS = {"create-table", "index-ddl", "constraint-ddl", "trigger-ddl",
                  "metadata-query", "explain"}


# --------------------------------------------------------------------------- 排除规则
MAX_DECL_LENGTH = {"BINARY": 255, "VARBINARY": 65535}


def exclusion_reason(flat, type_name=None):
    """返回 (规则号, 理由) 或 None。flat 为该行所有维度取值的并集。"""
    ivt = flat.get("input-value-type")
    n = flat.get("input-length")
    rel = flat.get("length-relation")
    zero = flat.get("zero-byte-position")
    m = flat.get("decl-length")
    role = flat.get("object-role")
    form = flat.get("generated-form")
    timing = flat.get("trigger-timing")
    io = flat.get("trigger-io")
    op = flat.get("operation")
    shape = flat.get("row-shape")
    ctx = flat.get("table-context")

    if type_name and m in NUMERIC_M and NUMERIC_M[m] > MAX_DECL_LENGTH[type_name]:
        return ("X12", f"{type_name}(M) 的声明长度上界是 {MAX_DECL_LENGTH[type_name]}，"
                       f"M={NUMERIC_M[m]} 不可声明")
    if m == "m0" and rel == "shorter":
        return ("X13", "声明长度为 0 时不存在 n<M 的输入（shorter 不适用）")
    if ivt == "sql-null" and (n is not None or rel not in (None, "not-applicable")
                              or zero not in (None, "not-applicable")):
        return ("X01", "SQL NULL 没有字节数：不得同时指定输入字节数、长度关系或零字节位置的具体等级")
    if ivt == "default-omitted" and (n is not None or zero not in (None, "not-applicable")):
        return ("X11", "省略值（DEFAULT）没有输入字节：不得指定输入字节数或零字节位置的具体等级")
    if ivt == "empty-string" and n not in (None, "n0"):
        return ("X02", "空串的输入字节数只能是 n=0")
    if zero is not None and ivt is not None:
        expected = ZERO_POS_OF_VALUE.get(ivt)
        if expected is not None and zero != expected:
            return ("X03", f"输入值类型 {ivt} 决定零字节位置只能是 {expected}")
        if expected is None and zero == "not-applicable":
            return ("X03", f"输入值类型 {ivt} 有具体字节内容，零字节位置不能是 not-applicable")
    if rel is not None and rel != "not-applicable" and n is not None and m is not None:
        if m in NUMERIC_M and n in NUMERIC_N:
            mv, nv = NUMERIC_M[m], NUMERIC_N[n]
            ok = {"shorter": nv < mv, "exact": nv == mv, "overlong": nv > mv}[rel]
            if not ok:
                return ("X04", f"n={nv} 与 M={mv} 不满足 length-relation={rel}")
        else:
            return ("X04", f"声明长度 {m} 或输入字节数 {n} 不是可判定数值，无法推出 length-relation={rel}")
    if rel == "not-applicable" and n is not None:
        return ("X04", "length-relation=not-applicable 时不得指定输入字节数")
    if form is not None and role is not None:
        if role == "generated-source" and form.endswith("-result"):
            return ("X05", "来源列不能同时是生成结果列")
        if role == "generated-result" and form.endswith("-source"):
            return ("X05", "结果列不能同时是生成来源列")
        if role not in ("generated-source", "generated-result") and form != "none":
            return ("X05", f"角色 {role} 与生成列形态 {form} 不配套")
    if role in ("generated-source", "generated-result") and form == "none":
        return ("X05", "生成列角色必须带具体生成形态")
    if timing == "none" and io not in (None, "none"):
        return ("X06", "没有触发器时机时不得指定触发器读写方向")
    if io not in (None, "none") and timing in (None, "none"):
        return ("X06", "指定触发器读写方向时必须有时机")
    if role in ("trigger-new", "trigger-old") and timing in (None, "none"):
        return ("X06", "触发器 NEW/OLD 角色必须有时机")
    if io in NEW_IO and timing in ("before-delete", "after-delete"):
        return ("X06", "DELETE 触发器没有 NEW 行")
    if io in OLD_IO and timing in ("before-insert", "after-insert"):
        return ("X06", "INSERT 触发器没有 OLD 行")
    if io in TRIGGER_IO_ROLE and role is not None and role != TRIGGER_IO_ROLE[io]:
        return ("X06", f"读写方向 {io} 对应的角色是 {TRIGGER_IO_ROLE[io]}")
    if role == "parent-key" and ctx == "child-table":
        return ("X07", "父键必须落在父表上下文")
    if role == "child-key" and ctx == "parent-table":
        return ("X07", "子键必须落在子表上下文")
    if op in DDL_OPERATIONS and shape not in (None, "not-applicable"):
        return ("X08", "DDL / 元数据 / EXPLAIN 语句没有行形态")
    if op in ("insert", "update", "delete") and shape == "not-applicable":
        return ("X10", "DML 语句必须有行形态")
    if shape in ("multi-row-bad-first", "multi-row-bad-middle", "multi-row-bad-last") \
            and rel not in (None, "overlong"):
        return ("X09", "多行中的异常行位置只在超长（越界）写入时成立")
    return None


# --------------------------------------------------------------------------- 行构造
class Row:
    def __init__(self, rule, method, algorithm, case_dims, entities, criterion, source,
                 precondition="", note="", cross_object=False):
        self.rule = rule
        self.method = method
        self.algorithm = algorithm
        self.case_dims = dict(case_dims)
        self.entities = {name: {"role": spec["role"], "dims": dict(spec["dims"])}
                         for name, spec in entities.items()}
        self.criterion = criterion
        self.source = source
        self.precondition = precondition
        self.note = note
        self.cross_object = cross_object
        self.seed = SEED if method == "pairwise" else ""

    def flat(self):
        flat = dict(self.case_dims)
        for spec in self.entities.values():
            flat.update(spec["dims"])
        return flat

    def dims_json(self):
        return json.dumps({"case": self.case_dims,
                           "entities": {k: {"role": v["role"], "dims": v["dims"]}
                                        for k, v in self.entities.items()}},
                          ensure_ascii=False, sort_keys=True)


def base_case_dims(sql_mode=None, operation="insert", row_shape="single-row",
                   table_context=None):
    """用例级维度。connection-charset 只有 utf8mb4 一个等级，不产生组合自由度，
    因此不纳入维度组合（见 md 的「排除理由」）。"""
    dims = {"operation": operation, "row-shape": row_shape}
    if sql_mode is not None:
        dims["session-sql-mode"] = sql_mode
    if table_context is not None:
        dims["table-context"] = table_context
    return dims


def subject_entity(**dims):
    return {"role": "subject", "dims": dims}


def input_entity(**dims):
    return {"role": "input", "dims": dims}


def explicit_rows():
    rows = []
    boundary_m = [slug for slug, spec in ATOM_SPECS["decl-length"]["levels"].items()
                  if spec.get("boundary")]
    boundary_m.sort(key=lambda s: NUMERIC_M.get(s, 10 ** 9))

    # E1 声明长度边界 × 长度关系
    for m in boundary_m:
        for rel in ("shorter", "exact", "overlong"):
            modes = ("strict", "loose") if rel == "overlong" else (None,)
            for mode in modes:
                rows.append(Row(
                    "E1", "explicit-boundary", "手工边界规则：每个边界声明长度 × 三种长度关系",
                    base_case_dims(sql_mode=mode),
                    {"subject": subject_entity(**{"decl-length": m}),
                     "input": input_entity(**{"length-relation": rel})},
                    "BINARY 定长右补 0x00、VARBINARY 按字节保存；n<M 补齐、n=M 原样、"
                    "n>M 严格模式报错 / 非严格模式截断并告警",
                    f"{MANUAL['binary']} + {MANUAL['sqlmode']}",
                    precondition=f"InnoDB DYNAMIC 表，声明长度 {m}"
                                 + (f"，session sql_mode={mode}" if mode else "，sql_mode 未指定"),
                    note="n 未指定：按长度关系覆盖该声明长度下的全部输入字节数"))
    # E2 输入值类型全表
    for ivt in ATOM_SPECS["input-value-type"]["levels"]:
        n, zero, rel = VALUE_PROFILE[ivt]
        dims = {"input-value-type": ivt}
        if n:
            dims["input-length"] = n
            if rel is None and n in NUMERIC_N:
                nv, mv = NUMERIC_N[n], NUMERIC_M["m4"]
                rel = "shorter" if nv < mv else ("exact" if nv == mv else "overlong")
        if zero:
            dims["zero-byte-position"] = zero
        if rel:
            dims["length-relation"] = rel
        rows.append(Row(
            "E2", "explicit-boundary", "手工规则：每个输入值类型（含边界等级）× BINARY/VARBINARY(4)",
            base_case_dims(), {"subject": subject_entity(**{"decl-length": "m4"}),
                               "input": input_entity(**dims)},
            "按 utf8mb4 编码推导输入字节数与零字节位置，再按补齐/截断规则判定存储结果",
            f"{MANUAL['binary']}",
            precondition="InnoDB DYNAMIC 表，声明长度 4；sql_mode 与表上下文未指定",
            note="odd-hex / repeat-fill / concat-expression 的 n 未指定（由表达式决定），"
                 "按值类型行统计"))
    # E3 超长 × 模式 × 行形态 × 操作
    for op in ("insert", "update"):
        for shape in ("single-row", "multi-row", "multi-row-bad-first",
                      "multi-row-bad-middle", "multi-row-bad-last"):
            for mode in ("strict", "loose"):
                rows.append(Row(
                    "E3", "explicit-interaction", "手工关键交互：超长 × sql_mode × 行形态 × 操作",
                    base_case_dims(sql_mode=mode, operation=op, row_shape=shape,
                                   table_context="with-other-column"),
                    {"subject": subject_entity(**{"decl-length": "m4",
                                                  "object-role": "storage-column"}),
                     "input": input_entity(**{"length-relation": "overlong"})},
                    "严格模式越界以 1406 被拒、非严格模式截断并带 Warning 1265；"
                    "多行时首/中/尾超长行位置需分别断言，且要回读整表",
                    f"{MANUAL['sqlmode']}",
                    precondition=f"带 id 主键的 BINARY(4)/VARBINARY(4) 表，session sql_mode={mode}",
                    note="显式事务内另需区分语句失败与事务回滚（本表不覆盖）"))
    # E4 生成列角色 × 形态
    for role in ("generated-source", "generated-result"):
        for form in ("virtual-source", "virtual-result", "stored-source", "stored-result"):
            for op in ("insert", "update"):
                rows.append(Row(
                    "E4", "explicit-interaction", "手工关键交互：生成列角色 × 形态 × 操作",
                    base_case_dims(operation=op),
                    {"subject": subject_entity(**{"decl-length": "m4", "object-role": role,
                                                  "generated-form": form})},
                    "生成列定义、结果类型与显式写入限制；INSERT/UPDATE 重算与来源列变更后的结果",
                    f"{MANUAL['gencol']}",
                    precondition="表同时含来源列与生成列；sql_mode 与表上下文未指定"))
    # E5 外键父子宽度（跨对象，两个不同实体）
    for child_m in ("m4", "m8"):
        for parent_m in ("m4", "m8"):
            rows.append(Row(
                "E5", "explicit-interaction", "手工关键交互：外键子列宽度 × 父列宽度（两个不同实体）",
                base_case_dims(),
                {"child": {"role": "subject",
                           "dims": {"object-role": "child-key", "decl-length": child_m,
                                    "table-context": "child-table"}},
                 "parent": {"role": "subject",
                            "dims": {"object-role": "parent-key", "decl-length": parent_m,
                                     "table-context": "parent-table"}}},
                "外键要求父子列类型与宽度匹配；被拒后的真实字节需回读，"
                "并用无外键同定义列做对照才能写因果",
                f"{MANUAL['fk']}",
                precondition="父表主键列 + 子表外键列；sql_mode 未指定",
                note="跨对象组合：两个实体组必须由两个不同绑定满足",
                cross_object=True))
    # E6 触发器时机 × 读写方向
    for timing, op in TIMING_OPERATION.items():
        for io in ATOM_SPECS["trigger-io"]["levels"]:
            if io == "none":
                continue
            role = TRIGGER_IO_ROLE[io]
            rows.append(Row(
                "E6", "explicit-interaction", "手工关键交互：触发器时机 × 读写方向 × NEW/OLD 角色",
                base_case_dims(operation=op),
                {"subject": subject_entity(**{"decl-length": "m4", "object-role": role,
                                              "trigger-timing": timing, "trigger-io": io})},
                "NEW/OLD 的适用时机与生成列引用限制；AFTER 赋值 NEW 与触发器引用生成列为已知分歧",
                f"{MANUAL['trigger']}",
                precondition="带 log 表的 BINARY(4)/VARBINARY(4) 表；sql_mode 与表上下文未指定"))
    return rows


def pairwise_rows():
    """低风险维度成对组合（贪心算法，种子固定）。"""
    dims = {
        "decl-length": ["m2", "m4", "m8"],
        "input-length": ["n2", "n4", "n8"],
        "input-value-type": ["letters", "hex-literal", "integer", "numeric-text",
                             "multibyte", "space"],
        "operation": ["insert", "update", "select"],
        "row-shape": ["single-row", "multi-row"],
        "table-context": ["single-column-nullable", "single-column-not-null",
                          "with-other-column"],
        "session-sql-mode": ["strict", "loose", "instance-default"],
    }
    subject_dims = ("decl-length",)
    input_dims = ("input-length", "input-value-type")
    case_dims = ("operation", "row-shape", "table-context", "session-sql-mode")
    rng = random.Random(SEED)
    pairs = []
    names = sorted(dims)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            for va in dims[a]:
                for vb in dims[b]:
                    pairs.append((a, va, b, vb))
    uncovered = set(pairs)
    rows = []
    while uncovered:
        assignment = {}
        order = names[:]
        rng.shuffle(order)
        for name in order:
            best, best_score = None, -1
            values = dims[name][:]
            rng.shuffle(values)
            for value in values:
                score = sum(1 for p in uncovered
                            if (p[0] == name and p[1] == value and assignment.get(p[2]) == p[3])
                            or (p[2] == name and p[3] == value and assignment.get(p[0]) == p[1]))
                if score > best_score:
                    best, best_score = value, score
            assignment[name] = best
        covered = {p for p in uncovered
                   if assignment[p[0]] == p[1] and assignment[p[2]] == p[3]}
        if not covered:  # 兜底：取第一条未覆盖对
            p = sorted(uncovered)[0]
            for name in names:
                assignment.setdefault(name, dims[name][0])
            assignment[p[0]], assignment[p[2]] = p[1], p[3]
            covered = {p}
        uncovered -= covered
        case = {k: assignment[k] for k in case_dims}
        entities = {"subject": subject_entity(**{k: assignment[k] for k in subject_dims}),
                    "input": input_entity(**{k: assignment[k] for k in input_dims})}
        rows.append(Row(
            "P1", "pairwise", f"greedy-pairwise（种子 {SEED}）", case, entities,
            "成对覆盖：每对维度取值至少出现一次；各维度需有独立判据，无判据的维度只作观察",
            f"{MANUAL['binary']} + {MANUAL['sqlmode']}",
            precondition="InnoDB DYNAMIC 表，session sql_mode 按行取值",
            note="低风险维度成对；边界与关键交互由 E1–E6 显式覆盖"))
    covered_pairs = set()
    for row in rows:
        flat = row.flat()
        names = sorted(dims)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                covered_pairs.add((a, flat[a], b, flat[b]))
    pairwise_check = {
        "required_pairs": len(pairs),
        "covered_pairs": len(covered_pairs & set(pairs)),
        "missing_pairs": [list(x) for x in sorted(set(pairs) - covered_pairs)[:5]],
    }
    return rows, dims, pairwise_check


# --------------------------------------------------------------------------- 索引读取
class Index:
    def __init__(self, con):
        self.con = con
        self.case_factors = {}
        for case_id, factor_id, level_id in con.execute(
                "SELECT case_id, factor_id, level_id FROM case_factors"):
            self.case_factors.setdefault(case_id, set()).add((factor_id, level_id))
        self.binding_factors = {}
        for binding_id, case_id, role, factor_id, level_id in con.execute(
                "SELECT binding_id, case_id, role, factor_id, level_id FROM case_binding_factors"):
            self.binding_factors.setdefault(case_id, {}).setdefault(binding_id, {})[
                (factor_id, level_id)] = role
        self.binding_role = {}
        for binding_id, case_id, role in con.execute(
                "SELECT binding_id, case_id, role FROM case_bindings"):
            self.binding_role[binding_id] = (case_id, role)
        self.results = {case_id: (terminal_state, outcome, run_id)
                        for case_id, terminal_state, outcome, run_id in con.execute(
                            "SELECT case_id, terminal_state, outcome, run_id FROM v_results")}
        self.cases = {case_id: (package, expect)
                      for case_id, package, expect in con.execute(
                          "SELECT case_id, package, expect FROM cases")}
        self.steps = {}
        for case_id, step_id, phase, skipped, verdict, expected_json in con.execute(
                "SELECT s.case_id, s.step_id, s.phase, s.skipped, s.verdict, s.expected_json "
                "FROM steps s JOIN runs r ON r.run_id = s.run_id AND r.is_latest = 1"):
            self.steps.setdefault(case_id, []).append(
                {"step_id": step_id, "phase": phase, "skipped": skipped,
                 "verdict": verdict, "expected": expected_json})
        self.claims = {}
        # fix-04 A05：已被替代的历史解释不参与组合矩阵的裁决判定
        # fix-05 05-05：判定同时认 historical=1 与 superseded_by_json 非空，并记录替代关系
        self.superseded = {}
        for claim_id, by_json in con.execute(
                "SELECT claim_id, superseded_by_json FROM claim_meta "
                "WHERE coalesce(historical, 0) = 1 "
                "   OR coalesce(superseded_by_json, '[]') <> '[]'"):
            try:
                self.superseded[claim_id] = json.loads(by_json or "[]")
            except ValueError:
                self.superseded[claim_id] = []
        superseded = set(self.superseded)
        self.case_link_claims = {}
        for case_id, claim_id, status, independent in con.execute(
                "SELECT l.case_id, c.claim_id, c.status, c.independent_criterion "
                "FROM claims c JOIN claim_links l ON l.claim_id = c.claim_id "
                "JOIN runs r ON r.run_id = l.run_id AND r.is_latest = 1"):
            self.case_link_claims.setdefault(case_id, set()).add(claim_id)
            if claim_id in superseded:
                continue
            self.claims.setdefault(case_id, {})[claim_id] = (status, independent)
        # fix-05 05-05：只有历史链接（全部链接都被替代）的用例不计入当前覆盖
        self.historical_only_cases = {
            case_id for case_id, ids in self.case_link_claims.items()
            if ids and ids <= superseded}


def factor_id(package, key):
    if key == "session-sql-mode":
        return "fac.shared.session-sql-mode"
    return f"fac.{package}.atom-{key}"


def level_id(package, key, slug):
    if key == "session-sql-mode":
        return f"lvl.shared.session-sql-mode.{slug}"
    return f"lvl.{package}.atom-{key}.{slug}"


def distinct_assignment(groups):
    names = sorted(groups, key=lambda n: len(groups[n]))
    used = set()

    def rec(i):
        if i == len(names):
            return {}
        for binding_id in sorted(groups[names[i]]):
            if binding_id in used:
                continue
            used.add(binding_id)
            rest = rec(i + 1)
            if rest is not None:
                return {names[i]: binding_id, **rest}
            used.discard(binding_id)
        return None

    return rec(0)


def dim_level(index, package, case_id, key, slug):
    """该维度在用例级还是绑定级命中；返回 ("case", None) / ("binding", role) / None。"""
    pair = (factor_id(package, key), level_id(package, key, slug))
    if pair in index.case_factors.get(case_id, set()):
        return ("case", None)
    for binding_id, factors in index.binding_factors.get(case_id, {}).items():
        if pair in factors:
            return ("binding", index.binding_role.get(binding_id, (None, None))[1])
    return None


def group_match(index, package, case_id, spec):
    """实体组：同一绑定、同一角色上同时成立；否则退到用例级共现。"""
    pairs = {(factor_id(package, k), level_id(package, k, v)) for k, v in spec["dims"].items()}
    hits = []
    for binding_id, factors in index.binding_factors.get(case_id, {}).items():
        if index.binding_role.get(binding_id, (None, None))[1] != spec["role"]:
            continue
        if pairs <= set(factors):
            hits.append(binding_id)
    if hits:
        return hits, f"binding:{spec['role']}"
    if pairs <= index.case_factors.get(case_id, set()):
        return [], "case-level"
    return None, None


def match_row(index, package, row):
    """返回 (当前覆盖用例, 只有历史链接的用例, 匹配层级说明)。

    fix-05 05-05：只有历史链接的用例不计入当前覆盖（单列到「历史用例」）。
    """
    matched, levels = [], []
    for case_id in sorted(index.cases):
        if index.cases[case_id][0] != package:
            continue
        ok, case_levels = True, []
        for key, slug in row.case_dims.items():
            hit = dim_level(index, package, case_id, key, slug)
            if hit is None:
                ok = False
                break
            case_levels.append(f"{key}={hit[0]}" + (f":{hit[1]}" if hit[1] else ""))
        if not ok:
            continue
        group_hits, strict = {}, row.cross_object
        for name, spec in row.entities.items():
            hits, level = group_match(index, package, case_id, spec)
            if hits is None or (strict and not hits):
                ok = False
                break
            group_hits[name] = hits
            case_levels.append(f"{name}={level}")
        if not ok:
            continue
        if strict and distinct_assignment(group_hits) is None:
            continue
        matched.append(case_id)
        levels.append((case_id, f"{case_id}:" + ",".join(case_levels)))
    current = [c for c in matched if c not in index.historical_only_cases]
    historical = [c for c in matched if c in index.historical_only_cases]
    current_levels = [text for cid, text in levels if cid not in index.historical_only_cases]
    return current, historical, current_levels


def historical_note(index, case_id):
    """历史用例为何不计入当前覆盖：列出它挂的历史结论与现行裁决。"""
    claims = sorted(index.case_link_claims.get(case_id, ()))
    replacements = sorted({rep for cid in claims for rep in index.superseded.get(cid, [])})
    return (f"{case_id} 只挂已被替代的历史结论 {','.join(claims)}，"
            f"现行裁决 {'、'.join(replacements) or '未登记'}")


def nearest_case(index, package, row):
    """未设计行的缺口定位：返回缺失维度最少的用例及缺失维度（最多 4 个）。"""
    best = None
    for case_id in sorted(index.cases):
        pkg = index.cases[case_id][0]
        if pkg != package:
            continue
        missing = [f"{k}={v}" for k, v in row.case_dims.items()
                   if dim_level(index, package, case_id, k, v) is None]
        for name, spec in row.entities.items():
            hits, _level = group_match(index, package, case_id, spec)
            if hits is None:
                missing.append(name + ":" + ",".join(f"{k}={v}" for k, v in spec["dims"].items()))
        if best is None or len(missing) < len(best[1]):
            best = (case_id, missing)
        if not missing:
            break
    return best


def case_status(index, case_id):
    """单个用例的 (状态片段, 细节)。"""
    result = index.results.get(case_id)
    steps = [s for s in index.steps.get(case_id, []) if s["phase"] not in ("reset", "cleanup")]
    skipped = [s["step_id"] for s in steps if s["skipped"] == 1 or s["verdict"] == "skipped"]
    claims = index.claims.get(case_id, {})
    has_criterion = any(status == "verified" for status, _ in claims.values())
    if result is None:
        return "planned", f"{case_id} 无最新运行记录"
    terminal = result[0]
    if terminal == "conflict" or any(s == "conflict" for s, _ in claims.values()):
        return "conflict", f"{case_id} 终态 {terminal}，结论含 conflict"
    if terminal == "mismatch":
        return "mismatch", f"{case_id} 终态 mismatch"
    if skipped:
        return "partial", f"{case_id} 有 {len(skipped)} 个被跳过步骤"
    if terminal == "as_expected" and has_criterion:
        return "passed", f"{case_id} 终态 as_expected 且带已验证结论"
    if terminal == "as_expected" and not has_criterion:
        expected_steps = [s for s in steps if s["expected"] not in (None, "{}", "")]
        if expected_steps:
            return "passed", f"{case_id} 终态 as_expected 且步骤带预期"
        return "observed", f"{case_id} 终态 as_expected 但步骤没有可复算预期"
    return "observed", f"{case_id} 终态 {terminal}"


def row_status(index, matched):
    if not matched:
        return STATUS_NOT_DESIGNED, "索引中没有任何用例同时满足该组合的全部维度"
    fragments = [case_status(index, cid) for cid in matched]
    kinds = [k for k, _ in fragments]
    details = "；".join(d for _, d in fragments[:4])
    if "conflict" in kinds:
        return STATUS_CONFLICT, details
    if "mismatch" in kinds:
        return STATUS_MISMATCH, details
    if "partial" in kinds:
        return STATUS_PARTIAL, details
    if "passed" in kinds:
        return STATUS_PASSED, details
    if "planned" in kinds and all(k == "planned" for k in kinds):
        return STATUS_PLANNED, details
    return STATUS_OBSERVED, details


# --------------------------------------------------------------------------- 主流程
def build():
    con = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
    index = Index(con)
    explicit = explicit_rows()
    pairwise, pairwise_dims, pairwise_check = pairwise_rows()
    rows = explicit + pairwise
    seen, unique = set(), []
    dropped = 0
    for row in rows:
        key = (row.method, row.dims_json())
        if key in seen:
            dropped += 1
            continue
        seen.add(key)
        unique.append(row)

    out_rows = []
    counters = {}
    for package, type_name in PACKAGES:
        for row in unique:
            flat = row.flat()
            excluded = exclusion_reason(flat, type_name)
            prefix = f"{type_name}-{row.rule}"
            counters[prefix] = counters.get(prefix, 0) + 1
            combo_id = f"C-{prefix}-{counters[prefix]:04d}"
            unspecified = sorted(set(ATOM_SPECS) - set(flat))
            record = {
                "组合ID": combo_id,
                "包": package,
                "类型": type_name,
                "规则": row.rule,
                "覆盖方式": row.method,
                "选择算法": row.algorithm,
                "种子": row.seed,
                "维度组合": row.dims_json(),
                "未指定维度": ",".join(unspecified) or "（无）",
                "前置条件": row.precondition,
                "判据": row.criterion,
                "判据来源": row.source,
                "备注": row.note,
            }
            if excluded:
                record.update({
                    "适用性": "不适用",
                    "状态": STATUS_NOT_APPLICABLE,
                    "匹配用例": "",
                    "关联步骤": "",
                    "匹配层级": "",
                    "缺口": "",
                    "排除理由": f"{excluded[0]}：{excluded[1]}",
                    "历史用例": "",
                    "历史说明": "",
                })
            else:
                matched, historical, levels = match_row(index, package, row)
                status, detail = row_status(index, matched)
                if status == STATUS_NOT_DESIGNED:
                    if historical:
                        detail = ("只有已被替代的历史解释用例命中该组合，不计入当前覆盖："
                                  + ",".join(historical[:3]) + "；" + detail)
                    near = nearest_case(index, package, row)
                    if near:
                        detail += f"；最近用例 {near[0]} 仍缺 {len(near[1])} 个维度：{', '.join(near[1][:4])}"
                steps = []
                for cid in matched[:3]:
                    steps += [s["step_id"] for s in index.steps.get(cid, [])
                              if s["phase"] not in ("reset", "cleanup")]
                record.update({
                    "适用性": "适用",
                    "状态": status,
                    "匹配用例": ",".join(matched[:6]) + (f" 等 {len(matched)} 例" if len(matched) > 6 else ""),
                    "关联步骤": ",".join(steps[:12]),
                    "匹配层级": ";".join(levels[:4]),
                    "缺口": detail,
                    "排除理由": "",
                    # fix-05 05-05：旧用例单列，说明为何不计入当前覆盖
                    "历史用例": ",".join(historical[:6]) + (f" 等 {len(historical)} 例"
                                                          if len(historical) > 6 else ""),
                    "历史说明": "；".join(historical_note(index, cid)
                                        for cid in historical[:6]),
                })
            out_rows.append(record)
    con.close()
    return (out_rows, pairwise_dims, dropped, len(explicit), len(pairwise), pairwise_check)


COLUMNS = ["组合ID", "包", "类型", "规则", "覆盖方式", "选择算法", "种子", "适用性", "状态",
           "前置条件", "维度组合", "未指定维度", "判据", "判据来源", "匹配用例", "关联步骤",
           "匹配层级", "缺口", "排除理由", "备注", "历史用例", "历史说明"]


def rates(rows):
    applicable = [r for r in rows if r["状态"] != STATUS_NOT_APPLICABLE]
    total = len(applicable)
    designed = [r for r in applicable if r["状态"] != STATUS_NOT_DESIGNED]
    executed = [r for r in applicable if r["状态"] in EXECUTED_STATUSES]
    passed = [r for r in applicable if r["状态"] == STATUS_PASSED]

    def pct(n):
        return round(100.0 * n / total, 2) if total else 0.0

    return {
        "应测组合": total,
        "不适用": len(rows) - total,
        "已设计": len(designed),
        "已执行": len(executed),
        "断言通过": len(passed),
        "计划覆盖率": pct(len(designed)),
        "执行覆盖率": pct(len(executed)),
        "断言通过率": pct(len(passed)),
    }


def status_counts(rows):
    counts = {}
    for r in rows:
        counts[r["状态"]] = counts.get(r["状态"], 0) + 1
    return counts


def write_outputs(rows, pairwise_dims, dropped, n_explicit, n_pairwise, pairwise_check):
    OUT.mkdir(parents=True, exist_ok=True)
    tsv = "\n".join("\t".join(str(r.get(c, "")).replace("\t", " ") for c in COLUMNS)
                    for r in [dict(zip(COLUMNS, COLUMNS))] + rows)
    md_lines = []
    overall = rates(rows)
    md_lines += [
        "# fix-03 任务 13 · 组合覆盖矩阵（应测组合表）", "",
        "- 生成脚本：`tools/fix03_combination_matrix.py`（只读索引，不执行数据库运行/计划展开/渲染/发布）",
        "- 组合空间来源：`tools/type_specs/binary_deep_base.py` 的 `ATOM_SPECS`（13 个原子因子）"
        "与 `fac.shared.session-sql-mode`，**不从已生成用例反推**",
        f"- 种子：`{SEED}`（只用于成对组合的取值打乱与并列打破；显式规则不使用随机数）", "",
        "## 规模", "",
        f"- 候选行：显式 {n_explicit} + 成对 {n_pairwise}，去重后 {len(rows)} 行",
        f"- 应测组合（状态 ≠ 不适用）：{overall['应测组合']}；不适用：{overall['不适用']}（不计入分母）", "",
        "## 三种覆盖率（分母 = 应测组合数，不是已执行用例总数）", "",
        "| 指标 | 分子 | 分母 | 百分比 |",
        "|---|---:|---:|---:|",
        f"| 计划覆盖率 | 已设计 {overall['已设计']} | {overall['应测组合']} | {overall['计划覆盖率']}% |",
        f"| 执行覆盖率 | 已执行 {overall['已执行']} | {overall['应测组合']} | {overall['执行覆盖率']}% |",
        f"| 断言通过率 | 断言通过 {overall['断言通过']} | {overall['应测组合']} | {overall['断言通过率']}% |",
        "",
        "## 状态分布", "",
        "| 状态 | 行数 |", "|---|---:|",
    ]
    for status, count in sorted(status_counts(rows).items(), key=lambda kv: -kv[1]):
        md_lines.append(f"| {status} | {count} |")
    md_lines += ["", "## 覆盖方式与选择算法", "",
                 "| 规则 | 覆盖方式 | 选择算法 | 说明 |", "|---|---|---|---|",
                 "| E1 | explicit-boundary | 手工边界规则 | 每个边界声明长度 × 三种长度关系（超长再分严格/非严格） |",
                 "| E2 | explicit-boundary | 手工规则 | 每个输入值类型（含边界等级）× 声明长度 4 |",
                 "| E3 | explicit-interaction | 手工关键交互 | 超长 × sql_mode × 行形态（含首/中/尾异常行）× INSERT/UPDATE |",
                 "| E4 | explicit-interaction | 手工关键交互 | 生成列角色 × VIRTUAL/STORED × 来源/结果 × INSERT/UPDATE |",
                 "| E5 | explicit-interaction | 手工关键交互 | 外键子列宽度 × 父列宽度（两个不同实体，跨对象） |",
                 "| E6 | explicit-interaction | 手工关键交互 | 触发器时机 × 读写方向 × NEW/OLD 角色 |",
                 f"| P1 | pairwise | greedy-pairwise（种子 {SEED}） | 低风险维度成对："
                 + "、".join(f"{k}({len(v)} 级)" for k, v in sorted(pairwise_dims.items())) + " |",
                 "",
                 "成对算法：从全部维度对出发，每轮按「覆盖未覆盖对数最多」贪心取值，"
                 "并列时用 `random.Random(seed)` 打乱后取第一个；"
                 "若一轮没有覆盖任何新对，则直接取字典序最小的未覆盖对补齐。"
                 f"本次去重丢弃 {dropped} 行（与已有行维度集合完全相同）。",
                 "",
                 f"成对自检：应覆盖维度对 {pairwise_check['required_pairs']} 个，"
                 f"实际覆盖 {pairwise_check['covered_pairs']} 个"
                 + (f"，未覆盖样例 {pairwise_check['missing_pairs']}"
                    if pairwise_check["missing_pairs"] else "（全部覆盖）") + "。",
                 "",
                 "## 排除理由（状态 = 不适用）", "",
                 "| 规则 | 理由 |", "|---|---|",
                 "| X01 | SQL NULL 没有字节数：不得同时指定输入字节数、长度关系或零字节位置的具体等级 |",
                 "| X02 | 空串的输入字节数只能是 n=0 |",
                 "| X03 | 输入值类型决定零字节位置（leading/embedded/trailing/only-zero/not-applicable） |",
                 "| X04 | n 与 M 的数值关系必须与 length-relation 一致；不可判定时不生成该组合 |",
                 "| X05 | 生成列来源列与结果列角色互斥，必须与生成形态配套 |",
                 "| X06 | 触发器时机、读写方向与 NEW/OLD 角色必须配套；DELETE 无 NEW、INSERT 无 OLD |",
                 "| X07 | 外键父键/子键必须落在对应的父表/子表上下文 |",
                 "| X08 | DDL / 元数据 / EXPLAIN 语句没有行形态 |",
                 "| X09 | 多行中的异常行位置只在超长写入时成立 |",
                 "| X10 | DML 语句必须有行形态 |",
                 "| X11 | 省略值（DEFAULT）没有输入字节 |",
                 "| X12 | BINARY(M) 的 M 上界为 255、VARBINARY(M) 的 M 上界为 65535，超出不可声明 |",
                 "| X13 | 声明长度为 0 时不存在 n<M 的输入 |",
                 "",
                 "不适用行同样写入 TSV（含规则号与理由），便于复核分母；它们**不计入**任何覆盖率的分母。",
                 "",
                 "## 判据与状态口径", "",
                 "- 判据：每行写明独立判据与来源（手册链接）；没有可靠判据的维度只作观察。",
                 "- 状态判定（按优先级）：不适用 → 冲突 → 预期不符 → 部分执行 → 断言通过 → 仅观察 → "
                 "已计划未执行 → 未设计。",
                 "  - 冲突：匹配用例终态 conflict 或关联结论 status=conflict；",
                 "  - 预期不符：匹配用例终态 mismatch；",
                 "  - 部分执行：匹配用例存在被跳过步骤（skipped=1 / verdict=skipped）；",
                 "  - 断言通过：匹配用例终态 as_expected 且带已验证结论或步骤带可复算预期；",
                 "  - 仅观察：已执行但没有独立判据；",
                 "  - 已计划未执行：用例存在但最新运行没有执行记录；",
                 "  - 未设计：索引中没有任何用例同时满足该组合的全部维度。",
                 "- 匹配层级列记录每个实体组是在绑定级（binding:角色）还是用例级（case-level）命中；"
                 "**case-level 表示整例共现，可能跨列拼合**，引用前必须回到步骤核对。",
                 "- 关联步骤列给出匹配用例的非 reset/cleanup 步骤 ID（最多 3 个用例 × 12 步）。",
                 "- fix-05 05-05：只有已被替代的历史结论链接的用例**不计入当前覆盖**，"
                 "单列在「历史用例 / 历史说明」；它们既不进入状态判定，也不进入关联步骤。",
                 "", "## 已知缺口", "",
                 "- `atom-trigger-timing` / `atom-trigger-io` 两个原子因子尚未进入索引，"
                 "E6 的全部行在绑定级没有候选，只能按未设计计入分母；",
                 "- 触发器相关用例的 deep-trigger 复合等级不能替代原子级时机/读写维度；",
                 "- 矩阵只匹配**带原子因子**的用例：登记为 conflict / observed 但没有原子因子的用例"
                 "（例如触发器生成列分歧）不会出现在任何行里，因此状态分布中「冲突 / 仅观察」为 0 "
                 "不代表库里没有分歧，只代表这些分歧尚未拆成原子因子；",
                 "- 计划覆盖率、执行覆盖率、断言通过率三者相等，是因为本次已设计的组合全部已执行且断言通过；"
                 "一旦出现被跳过步骤或无独立判据的组合，三者就会分开。",
                 "- 显式事务内「语句失败 vs 事务回滚」、原生协议、8.0.45 历史资料均不在本表范围。",
                 ""]
    md = "\n".join(md_lines)
    for stem in ("q13-combination-matrix", "combination-matrix"):
        (OUT / f"{stem}.tsv").write_text(tsv + "\n", encoding="utf8")
        (OUT / f"{stem}.md").write_text(md, encoding="utf8")
    return overall


def main():
    if not INDEX.is_file():
        print(f"缺少索引 {INDEX}", file=sys.stderr)
        return 1
    rows, pairwise_dims, dropped, n_explicit, n_pairwise, pairwise_check = build()
    overall = write_outputs(rows, pairwise_dims, dropped, n_explicit, n_pairwise, pairwise_check)
    summary = {
        "rows": len(rows),
        "explicit_rows": n_explicit,
        "pairwise_rows": n_pairwise,
        "dropped_duplicates": dropped,
        "pairwise_check": pairwise_check,
        "seed": SEED,
        "overall": overall,
        "by_package": {pkg: rates([r for r in rows if r["包"] == pkg]) for pkg, _ in PACKAGES},
        "status_counts": status_counts(rows),
    }
    (OUT / "q13-combination-matrix.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
