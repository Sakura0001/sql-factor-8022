"""BINARY / VARBINARY 深度样板聚合器（长度与输入、写入与比较、生成列、触发器、索引与约束）。

每个模块只负责一个维度，输出 (case, statement, dimension)；本文件负责拼装、生成因子与结论。
"""
from __future__ import annotations

from tools.type_specs import binary_deep_base as base
# 五个维度模块都是必需的：缺失任何一个都必须显式失败，不能静默少一个维度
# （审计 P1：聚合器吞掉 ImportError 会让某一维度整体消失）。
from tools.type_specs import (binary_deep_gen, binary_deep_index, binary_deep_length,
                              binary_deep_trigger, binary_deep_write)

DEEP_PACKAGES = {
    "T-type-binary": {"name": "BINARY", "padded": True},
    "T-type-varbinary": {"name": "VARBINARY", "padded": False},
}

MODULES = [binary_deep_length, binary_deep_write, binary_deep_gen,
           binary_deep_trigger, binary_deep_index]

# 历史 case_id 必须稳定：模块仍按原有顺序从 1000 连续编号，
# **新增用例只能使用 ctx.extra_seq()（1900 起）**，不得在模块中间插入，
# 否则会让后续模块的既有 case_id 漂移。漂移由 tools/fix03_id_map.py 显式登记。
EXTRA_SEQ_BASE = 1900


# ---------------------------------------------------------------------------
# fix-03 任务 21：为已有深度结论补挂「原有 value-boundary 用例」的步骤级证据。
#
# clm.T-type-binary.deep-write-short-and-exact-strict 的表述已包含「等长值 X'41424344'
# 回读 HEX 41424344」，但它的 evidence 只绑定深度用例 cas.T-type-binary.write-short-and-exact-strict.1024，
# 没有覆盖 unlinked.tsv 的 cas.T-type-binary.value-boundary.0009（同一命题、严格模式、只回读 HEX）。
# 这里只补一条 evidence，不改表述、不改判据、不改用例生成。
#
# 不能复用深度结论现有条目的 sql_contains：本用例 s03 是 `SELECT HEX(b) FROM t`，
# 不含 `OCTET_LENGTH` / `ORDER BY`，照抄会被发布器记为 contrary 并把结论降级。
# ---------------------------------------------------------------------------
EXTRA_EVIDENCE = {
    ("T-type-binary", "deep-write-short-and-exact-strict"): [{
        "select": {"scenario_id": "scn.T-type-binary.value-boundary",
                   "factors": {"fac.T-type-binary.value": "lvl.T-type-binary.value.exact"}},
        "steps": [
            {"step": "s02", "expect_phase": "write", "sql_contains": "INSERT INTO t VALUES"},
            {"step": "s03", "expect_phase": "read", "sql_contains": "SELECT HEX(b) FROM t",
             "criterion_keys": ["rows"]},
        ],
        "note": "fix-03 任务 21 补挂：value-boundary 场景的等长写入用例（严格模式）：写入 X'41424344' 成功（s02，判据只验证"
                "语句未报错），回读 HEX 的行断言为 41424344（s03）。本用例的表结构没有 id 列、"
                "回读只有 HEX，因此只支撑「等长值原样保存」这一子命题。",
    }],
}

EXTRA_EVIDENCE_NOTES = {
    ("T-type-binary", "deep-write-short-and-exact-strict"): [
        "fix-03 任务 21 补挂：evidence 另含 cas.T-type-binary.value-boundary.0009（严格模式、"
        "只回读 HEX），与本结论表述中的「等长值回读 HEX 41424344」对应。",
        "未补挂 deep-len-m4-short-and-exact：该结论的 conditions 写明 sql_mode=instance-default，"
        "而 value-boundary.0009 是严格模式，条件不一致。",
    ],
}


def _ctx(package):
    spec = DEEP_PACKAGES[package]
    return base.Ctx(package, spec["name"], spec["padded"], extra_seq_base=EXTRA_SEQ_BASE)


def _items(package, kit):
    ctx = _ctx(package)
    items = []
    seq = 1000
    for module in MODULES:
        got, seq = module.build(ctx, kit, seq)
        items.extend(got)
        seq += 1
    seen = set()
    for item in items:
        cid = item["case"]["case_id"]
        if cid in seen:
            raise RuntimeError(f"深度用例 case_id 重复：{cid}")
        seen.add(cid)
    return items


def deep_cases(catalog, kit):
    package = catalog["package"]
    if package not in DEEP_PACKAGES:
        return []
    return [item["case"] for item in _items(package, kit)]


def deep_factors(package):
    """把深度用例实际引用的因子/等级汇总成 catalog 因子（保证计划校验通过）。"""
    from lab.mysql8022 import casekit

    if package not in DEEP_PACKAGES:
        return []
    levels_by_factor = {}
    atom_used = {}
    for item in _items(package, casekit):
        case = item["case"]
        for fid, lid in (case.get("factors") or {}).items():
            if fid.startswith(f"fac.{package}.deep-"):
                levels_by_factor.setdefault(fid, {})[lid.split(".")[-1]] = lid
            elif ".atom-" in fid:
                atom_used.setdefault(fid, set()).add(lid)
        for binding in case.get("bindings", []):
            for fid, lid in (binding.get("factors") or {}).items():
                if ".atom-" in fid:
                    atom_used.setdefault(fid, set()).add(lid)
    out = []
    for fid in sorted(levels_by_factor):
        suffix = fid.split(".")[-1]
        name, applicable, source = base.DIMENSIONS[suffix]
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
            "note": "BINARY/VARBINARY 深度样板维度",
            "levels": [
                {"level_id": lid, "slug": slug, "value": slug, "value_rule": None,
                 "class": "enum", "boundary": False, "unit": "none", "note": ""}
                for slug, lid in sorted(levels.items())
            ],
        })
    out.extend(base.atom_catalog_factors(package, atom_used))
    return out


# fix-04 A05：AFTER 触发器 SET NEW 的历史解释与 8.0.22 裁决之间的关系。
# 依据：sql/parse_tree_nodes.cc:350（AFTER 触发器中对 NEW 赋值 → ER_TRG_CANT_CHANGE_ROW），
# 错误号 1362 见 8.0.22 构建 include/mysqld_error.h；手册侧说法在 2026-12-15 取回的 8.0 在线手册中无法定位。
SUPERSEDED_CLAIMS = {
    ("T-type-binary", "deep-trg-after-assign-new-conflict"): {
        "historical": True,
        "superseded_by": ["clm.T-type-binary.deep-trg-assign-new-after-rejected"],
        "applicable_version": "历史解释，来源无法在 8.0 在线手册中定位；不适用于 8.0.22",
        "adjudication": {
            "date": "2026-12-15",
            "basis": "sql/parse_tree_nodes.cc:350 + include/mysqld_error.h(1362)",
            "replacement": "clm.T-type-binary.deep-trg-assign-new-after-rejected",
            "note": "8.0.22 在 CREATE TRIGGER 解析期即拒绝 AFTER 触发器对 NEW 赋值；"
                    "BEFORE 正例见 clm.T-type-binary.deep-trg-assign-new-before-control",
        },
    },
    ("T-type-binary", "deep-trg-assign-new-after-rejected"): {
        "supersedes": ["clm.T-type-binary.deep-trg-after-assign-new-conflict"],
    },
    ("T-type-varbinary", "deep-trg-assign-new-after-rejected"): {
        "supersedes": ["clm.T-type-varbinary.deep-trg-after-assign-new-conflict"],
    },
    ("T-type-varbinary", "deep-trg-after-assign-new-conflict"): {
        "historical": True,
        "superseded_by": ["clm.T-type-varbinary.deep-trg-assign-new-after-rejected"],
        "applicable_version": "历史解释，来源无法在 8.0 在线手册中定位；不适用于 8.0.22",
        "adjudication": {
            "date": "2026-12-15",
            "basis": "sql/parse_tree_nodes.cc:350 + include/mysqld_error.h(1362)",
            "replacement": "clm.T-type-varbinary.deep-trg-assign-new-after-rejected",
            "note": "8.0.22 在 CREATE TRIGGER 解析期即拒绝 AFTER 触发器对 NEW 赋值；"
                    "BEFORE 正例见 clm.T-type-varbinary.deep-trg-assign-new-before-control",
        },
    },
}


def deep_claims(package):
    """每个深度用例一条结论：只覆盖该用例真正断言到的命题。

    verified  仍只引用带独立判据的步骤（use=support，由发布器按 1.2 全部检查）。
    observed / conflict 不再用整例引用：每一步都带用途（use），
    被跳过的步骤由发布器统一记入 skipped_evidence，不会被当作执行成功。

    用途（tools/claim_publish/publish.py 的 use/1 契约，fix-03 任务 06）：
      prepare     建立对象或写入待测数据，永远不能充当支持证据
      observe     已执行、只记录实测结果（不要求 expected，不得据此升级状态）
      contradict  实测与手册/结论方向相反的步骤
      recheck     目标动作之后的独立状态回查
    """
    # ---------------------------------------------------------------------------
    # 证据用途（tools/claim_publish/publish.py 的 use/1 契约；fix-03 任务 06）
    # ---------------------------------------------------------------------------
    # observed / conflict 结论不再用整例引用：每一步都标出用途，
    #   prepare     建立对象或写入待测数据，永远不能充当支持证据
    #   observe     已执行、只记录实测结果（不要求 expected，不得据此升级状态）
    #   contradict  实测与手册/结论方向相反的步骤
    #   recheck     目标动作之后的独立状态回查
    # 被跳过的步骤由发布器按实测统一记入 skipped_evidence，任何用途都不会被当作执行成功。

    # 建对象 / 建会话的语句前缀：默认按准备步骤处理
    _PREPARE_SQL = ("CREATE TABLE", "CREATE DATABASE", "CREATE VIEW", "CREATE TRIGGER",
                    "CREATE INDEX", "CREATE UNIQUE INDEX", "ALTER TABLE", "SET ", "DROP ", "USE ")
    # 计划作者写明“结果按观察记录”的措辞
    _OBSERVE_MARKERS = ("按观察记录", "只记录", "仅作观察", "不设判据", "按实际输出记录")
    # 实质判据：带这些键的步骤是状态回查，不是观察
    _SUBSTANTIVE_KEYS = ("rows", "rows_count", "error_class", "diagnostic_codes", "warning_subset",
                         "fields", "affected", "warnings")

    # 结构规则分不清“准备写入”与“被测动作”的场景，按场景名逐条写明（步号从 1 起）。
    # 只覆盖真正有歧义的步骤；其余步骤一律走结构规则。
    _STEP_USE_OVERRIDES = {
        # 写入三行不同长度的值只是为了给后续比较提供数据
        "compare-length-mismatch-observed": {2: "prepare"},
        # 先写入一行，表达式层面的 CHARSET/COLLATION 才有取值
        "len-metadata-charset-columns": {3: "prepare"},
        # 写入两行只为让 EXPLAIN 有统计信息
        "idx-explain-observed": {2: "prepare"},
        # INSERT/UPDATE 是触发动作，被观察的是日志与最终列值
        "trg-before-new-padding-observed": {5: "prepare", 6: "prepare"},
        # 触发器体赋超长值后的插入是被测动作，其后的计数是状态回查
        "trg-assign-overlong-observed": {4: "observe", 5: "recheck"},
        # 建表能否成功本身就是被观察的事实（不是单纯准备），后续步骤依赖它
        "len-boundary-65535-single-column": {1: "observe"},
        "len-boundary-65535-not-null": {1: "observe"},
        "len-boundary-65535-with-other-column": {1: "observe"},
    }

    def _is_prepare_sql(sql):
        text = (sql or "").strip().upper()
        return any(text.startswith(prefix) for prefix in _PREPARE_SQL)

    def _has_substantive_expected(expected):
        if not isinstance(expected, dict) or not expected:
            return False
        if any(key in expected for key in _SUBSTANTIVE_KEYS):
            return True
        return isinstance(expected.get("errno"), int) and expected["errno"] != 0

    def _conflict_target_index(steps):
        """分歧用例里“被手册限制的那个动作”：最后一个非建表的 define 步骤。

        找不到时退化为第一个没有判据的步骤；仍然找不到则返回 None（不标反证）。
        """
        for index in range(len(steps) - 1, -1, -1):
            step = steps[index]
            sql = (step.get("sql") or "").strip().upper()
            if step.get("phase") == "define" and not sql.startswith("CREATE TABLE"):
                return index + 1
        for index, step in enumerate(steps, 1):
            if step.get("expected") is None:
                return index
        return None

    def _step_use(case, steps, index):
        """第 index 步（从 1 起）在非 verified 结论里的证据用途。"""
        step = steps[index - 1]
        slug = case["case_id"].split(".")[-2]
        override = _STEP_USE_OVERRIDES.get(slug, {}).get(index)
        if override:
            return override
        phase = step.get("phase")
        sql = step.get("sql") or ""
        basis = step.get("basis") or ""

        if case["expect"] == "conflict":
            target = _conflict_target_index(steps)
            if index == target:
                return "contradict"
            if target is not None and index < target:
                # 目标动作之前的步骤只负责建立对象与初始状态
                return "prepare"
            if phase == "observe" or _has_substantive_expected(step.get("expected")):
                # 目标动作之后的元数据查询或带判据的状态查询：独立回查
                return "recheck"
            # 目标之后的写入与回读：记录实际行为
            return "observe"

        if _has_substantive_expected(step.get("expected")):
            return "recheck"
        if any(marker in basis for marker in _OBSERVE_MARKERS):
            return "observe"
        if _is_prepare_sql(sql):
            return "prepare"
        if phase in ("write", "read", "observe", "metadata"):
            return "observe"
        return "prepare"

    def _evidence_note(use):
        return {
            "prepare": "准备步骤：建立对象或写入待测数据，不构成支持证据",
            "observe": "观察步骤：只记录实测结果，不设独立判据",
            "contradict": "反证步骤：实测与手册/结论方向相反",
            "recheck": "回查步骤：目标动作之后的独立状态检查",
        }.get(use, "")

    from lab.mysql8022 import casekit

    if package not in DEEP_PACKAGES:
        return
    for item in _items(package, casekit):
        case = item["case"]
        cid = case["case_id"]
        steps = case["steps"]
        status = {"no_criterion": "observed", "either": "observed",
                  "conflict": "conflict"}.get(case["expect"], "verified")
        mode = case["session"].get("sql_mode", "instance-default")
        dimension = item["dimension"]
        basis = "。".join(s["basis"] for s in steps if s.get("basis"))
        entry = {
            "slug": "deep-" + cid.split(".")[-2],
            "statement": item["statement"],
            "conditions": {"case_id": cid, "sql_mode": mode, "definition": steps[0]["sql"]},
            "status": status,
            "independent_criterion": status == "verified",
            "criterion": case.get("no_criterion_reason")
            or (basis + "。冻结计划逐步断言，参考 " + base.DIMENSIONS[dimension][2]["url"]),
            "conflict_basis": case.get("conflict_basis"),
            "assertion_scope": case["assertion_scope"],
            "select": {"case_id": cid},
        }
        if status == "verified":
            entry["evidence"] = [{"select": {"case_id": cid}, "steps": [
                {"step": f"s{i:02d}", "expect_phase": s["phase"], "sql_contains": s["sql"],
                 "criterion_keys": sorted(s["expected"])}
                for i, s in enumerate(steps, 1) if s.get("expected") is not None]}]
        else:
            # 步骤级、带用途的证据链接；不伪造 expected，也不改变声明状态。
            specs = []
            for i, s in enumerate(steps, 1):
                use = _step_use(case, steps, i)
                specs.append({"step": f"s{i:02d}", "expect_phase": s["phase"],
                              "sql_contains": s["sql"], "use": use,
                              "note": _evidence_note(use)})
            entry["evidence"] = [{"select": {"case_id": cid}, "steps": specs}]
        extra = EXTRA_EVIDENCE.get((package, entry["slug"]))
        if extra:
            entry["evidence"].extend(extra)
            entry["notes"] = list(EXTRA_EVIDENCE_NOTES.get((package, entry["slug"]), []))
        # fix-04 A05：被替代的历史解释（默认查询/矩阵/发布/渲染排除，显式历史查询仍可追溯）
        relation = SUPERSEDED_CLAIMS.get((package, entry["slug"]))
        if relation:
            entry.update(relation)
        yield entry
