"""Candidate → published claims（B35，返工版：步骤级证据契约）。

    python3 -m tools.claim_publish.publish [--package PKG] [--dry-run]

定义在 claims/definitions/<package>.json，发布结果写到 claims/8022/<package>.json。
T-type-* 包的定义由 tools/type_author.py 从 tools/type_specs/*.py 生成；其余包手写。

======================================================================
一、结论定义契约（claims[] 的每个元素）
======================================================================

必填（发布 verified 的必要条件）：
  claim_id            结论编号（不得删除、不得改名）
  statement           结论表述，只能包含被引用步骤真正断言到的命题
  conditions          成立条件（类型、声明形式、sql_mode、上下文……），不得为空
  criterion_note      独立判据来源（手册章节 / 规则），不得为空
  assertion_scope     "declaration" 或 "behavior"
                        declaration：只能引用 define / observe / metadata 阶段步骤，
                                     不得据此推断写入、更新、约束、触发器行为；
                        behavior   ：必须至少有一个被引用步骤是 write/read 阶段且带独立判据
  status              声明状态（verified / observed / conflict / candidate）
  evidence            步骤级证据选择器列表，见下

可选：
  independent_criterion  默认 true；false 时不得发布为 verified
  conflict_basis         conflict 结论的文档依据
  select                 旧的用例级选择器，仅作参考与兼容（不再单独支撑 verified）
  notes                  备注

----------------------------------------------------------------------
1.1 evidence 选择器
----------------------------------------------------------------------
    "evidence": [
      {"select": {<用例选择器>},
       "steps": ["s03", {"step": "s02", "expect_phase": "write", ...}],
       "note": "这一组步骤证明什么"}
    ]

select（用例选择器，全部为“与”关系，缺省不限制）：
    scenario_id / scenario_ids   场景编号精确匹配
    case_id / case_ids          用例编号精确匹配（重跑后编号会变，慎用）
    case_id_prefix              用例编号前缀
    terminal_state / terminal_states
    expect                      用例声明的 expect（success / reject / either / no_criterion）
    factors                     {因子编号: 取值编号} 精确匹配
    factors_in                  {因子编号: [取值编号, ...]} 取值属于集合
    factors_not                 {因子编号: 取值编号} 排除
    resolved                    {键: 值} 精确匹配（如 literal / declaration / mode）

steps（步骤选择器，按 step_id 定位；"s03" 指该用例的第三个主步骤）：
    "s03"                                  简写
    {"step": "s03",                        以下约束全部为“与”关系
     "expect_phase": "read",               步骤阶段必须等于该值
     "sql_contains": "ORDER BY b",         SQL 必须包含该子串
     "criterion_keys": ["rows"],           独立判据必须声明这些键（rows / errno /
                                           error_class / diagnostic_codes / warning_subset …）
     "criterion_diagnostic_codes": [3856], 判据与实际诊断都必须包含这些诊断码
     "actual_errno": 1264}                 实际错误号必须等于该值（用于保证结论里写出的
                                           错误号与实测一致；只能收紧，不能放宽）

一组 evidence 选中“若干用例 × 若干步骤”，逐个解析；任何一项不满足都会降级。

----------------------------------------------------------------------
1.3 evidence 用途（use，fix-03 任务 06 追加，向后兼容）
----------------------------------------------------------------------
每个 evidence 条目（或其中某个 step 规格）可声明 "use"：

    support     默认值。只有它能支撑 verified，必须满足 1.2 的 (a)–(h)。
    observe     已执行、只作观察记录；不要求 expected，不得据此升级状态。
    contradict  实测与结论/手册方向相反的步骤，记录在 contrary_evidence。
    prepare     建立对象、写入待测数据的准备步骤；永远不能充当支持证据。
    recheck     目标动作之后的独立状态回查步骤；只记录，不充当支持证据。
    skipped     显式断言“该步骤必须没有被执行”；若实测已执行则记为问题。

用途只描述“这条链接是什么”，不改变结论状态；状态仍由 status 与降级规则决定。
被跳过的步骤一律进入 skipped_evidence（带 skip_reason 与 declared_use），
**任何用途的 skipped 步骤都不会被当作已执行成功**：
  - use=support 的跳过步骤 → weak 问题（verified 降级为 observed）；
  - 其余用途的跳过步骤 → 记为“未执行”，不计入观察/准备/回查/反证；
  - 结论若没有任何已执行的被引用步骤 → 降级为 candidate。

----------------------------------------------------------------------
1.2 发布 verified 的必要条件（全部满足才发布）
----------------------------------------------------------------------
  (a) 被引用步骤在该 run 的 cases.jsonl 中真实存在；
  (b) 该步骤 expected 非 null（存在独立判据）；
  (c) 该步骤 verdict == "match"；
  (d) 该步骤未被 skipped；
  (e) 所在用例 terminal_state 不为 error / not_run；
  (f) 步骤 phase 与结论声明的 assertion_scope 相容
      （declaration 不得引用 write/read 步骤；behavior 至少要有一个带判据的 write/read 步骤）；
  (g) 结论写明 conditions 与 criterion_note，且 independent_criterion 不为 false；
  (h) assertion_scope=behavior 的结论，被引用的步骤中至少有一个带**实质判据**
      （rows / rows_count / error_class / diagnostic_codes / warning_subset / fields /
      affected / 非 0 errno）；只有空 `{}`（语句未报错）不足以支撑行为级结论。

======================================================================
二、降级规则（绝不删除任何结论，只降级并写明原因）
======================================================================
  conflict  ：被引用的步骤/用例与结论相反（verdict=mismatch、用例终态 mismatch/conflict、
              步骤约束不成立，例如结论写 1264 而实测是别的错误号）
  observed  ：证据存在但不足以支撑 verified（步骤没有独立判据、被跳过、用例 error/not_run、
              声明级结论引用了写入步骤、缺少 conditions / criterion_note / assertion_scope、
              或声明状态本来就是 observed）
  candidate ：没有任何证据被解析到（选择器没命中用例或步骤不存在）
  旧定义（没有 evidence 字段）一律不得发布为 verified：
  降级为 observed（有命中的用例）或 candidate（没有），并注明“缺少步骤级证据选择器”。

======================================================================
三、输出
======================================================================
每条结论输出：
  evidence           最小支持证据集合：每个通过全部检查的步骤一条记录，含
                     package / run_id / case_id / step_id / phase / sql / expected /
                     actual{errno, message, affected, rows, diagnostics} / verdict /
                     terminal_state / selector。case_ids 字段保留单元素列表，
                     供 tools/factor_index/build.py 的旧读取方式继续可用。
  contrary_evidence  被选中但未通过或与结论相反的步骤/用例，含 reason
                     （use=support 未通过检查的记录 + use=contradict 的记录）。
  observed_evidence / preparation_evidence / recheck_evidence
                     use=observe / prepare / recheck 且**已执行**的步骤记录。
  skipped_evidence   被选中但在运行中被跳过的步骤（任何用途），含 declared_use 与
                     skip_reason；这些步骤没有执行结果，不得当作成功。
  evidence_uses      各用途的已解析记录数（含 skipped），供索引与渲染区分用途。
  downgrade_reasons  降级原因（结构化），notes 里同时写人读文本。
幂等：内容不变则保留 published_utc。
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFS = ROOT / "claims" / "definitions"
OUT = ROOT / "claims" / "8022"
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
APPROVER = "实施者自检（用户授权免独立复核）"

SCHEMA = "claims/8022/1"
STEP_CONTRACT = "steps/1"
LEGACY_CONTRACT = "legacy-case-level/1"
USE_CONTRACT = "use/1"

# 证据用途（fix-03 任务 06）：只有 support 能支撑 verified。
EVIDENCE_USES = ("support", "observe", "contradict", "prepare", "recheck", "skipped")
DEFAULT_USE = "support"
# 非支持用途：如实记录即可，不套用 verified 的判据/阶段/终态检查。
RECORDING_USES = ("observe", "prepare", "recheck")
BUCKET_BY_USE = {"support": "supporting", "observe": "observed",
                 "prepare": "prepared", "recheck": "recheck",
                 "contradict": "contradicting"}
# 解析期内部桶 -> 发布件分桶名（fix-05 05-04：每条记录必须带 bucket，
# 让「声明用途 / 归档所在桶 / 实际可用用途」三者可以同时被看到）。
PUBLISHED_BUCKET = {"supporting": "evidence", "observed": "observed_evidence",
                    "prepared": "preparation_evidence", "recheck": "recheck_evidence",
                    "contradicting": "contrary_evidence", "skipped": "skipped_evidence",
                    "contrary": "contrary_evidence"}
# 实际可用用途（effective_use）词表：在声明用途之外增加 pending（待审）。
# pending 只能由发布器根据封存实测推导出来，任何定义都不能直接声明它。
EFFECTIVE_USES = EVIDENCE_USES + ("pending",)

DECLARATION_PHASES = {"define", "observe", "metadata"}
BEHAVIOR_PHASES = {"write", "read"}
SCOPE_ALLOWED = {
    "declaration": set(DECLARATION_PHASES),
    "behavior": set(DECLARATION_PHASES) | set(BEHAVIOR_PHASES),
}
BLOCKED_CASE_STATES = {"error", "not_run"}
DOWNGRADE_RANK = {"verified": 0, "candidate": 1, "observed": 2, "conflict": 3}
CONTRADICTING_CASE_STATES = {"mismatch", "conflict"}
MAX_ROWS = 20
CLIP = 300


def _clip(text):
    if text is None:
        return None
    text = str(text)
    return text if len(text) <= CLIP else text[:CLIP] + "…"


def latest_run(package):
    base = EVIDENCE / package
    from lab.mysql8022.integrity import complete_runs
    runs = complete_runs(base)
    return runs[-1] if runs else None


def load_run(run_dir):
    records = [json.loads(l) for l in (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines()
               if l.strip()]
    env = json.loads((run_dir / "environment.json").read_text(encoding="utf-8"))
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    return records, env, summary


# ----------------------------------------------------------------------
# 用例选择器
# ----------------------------------------------------------------------
def matches(case, select):
    """用例选择器；所有键为“与”关系，未出现的键不限制。"""
    if select.get("scenario_id") and case["scenario_id"] != select["scenario_id"]:
        return False
    if select.get("scenario_ids") and case["scenario_id"] not in select["scenario_ids"]:
        return False
    if select.get("case_id") and case["case_id"] != select["case_id"]:
        return False
    if select.get("case_ids") and case["case_id"] not in select["case_ids"]:
        return False
    if select.get("case_id_prefix") and not case["case_id"].startswith(select["case_id_prefix"]):
        return False
    if select.get("terminal_state") and case.get("terminal_state") != select["terminal_state"]:
        return False
    if select.get("terminal_states") and case.get("terminal_state") not in select["terminal_states"]:
        return False
    if select.get("expect") and case.get("expect") != select["expect"]:
        return False
    factors = case.get("factors", {}) or {}
    for fid, lid in (select.get("factors") or {}).items():
        if factors.get(fid) != lid:
            return False
    for fid, lids in (select.get("factors_in") or {}).items():
        if factors.get(fid) not in lids:
            return False
    for fid, lid in (select.get("factors_not") or {}).items():
        if factors.get(fid) == lid:
            return False
    resolved = case.get("resolved", {}) or {}
    for key, value in (select.get("resolved") or {}).items():
        if resolved.get(key) != value:
            return False
    return True


# ----------------------------------------------------------------------
# 步骤解析与检查
# ----------------------------------------------------------------------
def _step_tail(step_id):
    return step_id.rsplit(".", 1)[-1] if step_id else ""


def _normalise_use(value):
    """证据用途；缺省为 support（与整改前的 steps/1 契约完全一致）。"""
    if value is None:
        return DEFAULT_USE
    if value not in EVIDENCE_USES:
        raise ValueError(f"未知的证据用途 {value!r}，允许：{', '.join(EVIDENCE_USES)}")
    return value


def _normalise_step_spec(spec, entry_use=None):
    if isinstance(spec, str):
        out = {"step": spec}
    elif isinstance(spec, dict) and spec.get("step"):
        out = dict(spec)
    else:
        raise ValueError(f"步骤选择器必须为 'sNN' 或包含 step 键的对象：{spec!r}")
    # 步骤级 use 优先于条目级 use；两者都缺省时为 support。
    out["use"] = _normalise_use(out.get("use", entry_use))
    return out


def find_steps(case, want):
    hits = [s for s in case.get("steps", []) if s.get("step_id")
            and (s["step_id"] == want or _step_tail(s["step_id"]) == want)]
    return hits


def _diagnostic_codes(step):
    return {d[1] for d in (step.get("diagnostics") or []) if isinstance(d, (list, tuple)) and len(d) > 1}


def check_step_constraints(step, spec):
    """返回 (问题列表, 严重度)；严重度为 "weak"（证据绑错/判据不足）或
    "contradiction"（实测与结论写明的值相反）。"""
    problems, severity = [], None
    expected = step.get("expected")

    def weak(text):
        nonlocal severity
        problems.append(text)
        severity = severity or "weak"

    def contradiction(text):
        nonlocal severity
        problems.append(text)
        severity = "contradiction"

    if spec.get("expect_phase") and step.get("phase") != spec["expect_phase"]:
        weak(f"步骤阶段为 {step.get('phase')}，与声明的 expect_phase={spec['expect_phase']} 不符")
    if spec.get("sql_contains") and spec["sql_contains"] not in (step.get("sql") or ""):
        weak(f"步骤 SQL 不包含 {spec['sql_contains']!r}，绑定的可能不是预期步骤")
    if spec.get("criterion_keys"):
        if not isinstance(expected, dict):
            weak("步骤没有独立判据，无法满足 criterion_keys")
        else:
            missing = [k for k in spec["criterion_keys"] if k not in expected]
            if missing:
                weak(f"独立判据缺少键 {missing}")
    if spec.get("criterion_diagnostic_codes"):
        want = set(spec["criterion_diagnostic_codes"])
        if not isinstance(expected, dict) or not want.issubset(set(expected.get("diagnostic_codes") or [])):
            weak(f"独立判据未声明诊断码 {sorted(want)}")
        elif not want.issubset(_diagnostic_codes(step)):
            contradiction(f"实际诊断未出现 {sorted(want)}")
    if spec.get("actual_errno") is not None and step.get("errno") != spec["actual_errno"]:
        contradiction(f"实际错误号为 {step.get('errno')}，与结论声明的 {spec['actual_errno']} 不符")
    return problems, severity


def step_skipped(step):
    return bool(step.get("skipped")) or step.get("verdict") == "skipped"


def effective_use_of(*, declared_use, executed, verdict, has_criterion, case_state,
                     support_passed=False, constraint_contradiction=False):
    """声明用途 -> 实际可用用途（fix-05 05-04）。

    declared_use 是发布者声明的用途（历史字段，必须保留）；
    返回的 (effective_use, reason) 是这条引用**实际**能被用来做什么，
    只由封存实测（是否执行、步骤自带判据是否成立、所在用例终态）推导，
    不允许把观察、弱证据或相反证据升级成支持证据。

    规则（按顺序，第一条命中即返回）：
      1. 未执行（被跳过）            -> skipped   任何用途都不得当作执行成功
      2. 声明 skipped 但实测已执行    -> contradict 声明「必须未执行」被证伪
      3. 声明 contradict             -> contradict 声明为反证且已执行
      4. 声明 observe/prepare/recheck：
           步骤自带判据不成立         -> contradict 实测与声明判据相反，必须暴露
           所在用例 error/not_run     -> pending    没有可用执行结果
           否则                       -> 原声明用途
      5. 声明 support：
           通过全部支持检查           -> support
           步骤自带判据不成立         -> contradict
           声明的实测约束被证伪       -> contradict
           所在用例 mismatch/conflict -> pending    用例级分歧未裁决，本步骤既不能
                                                    判支持也不能判反证
           所在用例 error/not_run     -> pending
           步骤没有独立判据           -> observe    只有观察，没有独立判据
           判据成立但与本结论不相容   -> observe    不能作为本结论的支持证据
    """
    if not executed:
        return "skipped", "步骤未执行（被跳过），没有实测结果，任何用途都不得当作执行成功"
    if declared_use == "skipped":
        return "contradict", "声明该步骤必须未执行，但封存记录显示它已执行"
    if declared_use == "contradict":
        return "contradict", "声明为反证步骤且已执行"
    if declared_use in RECORDING_USES:
        if verdict == "mismatch":
            return "contradict", "步骤自带判据不成立（verdict=mismatch），实测与声明相反"
        if case_state in BLOCKED_CASE_STATES:
            return "pending", f"所在用例终态为 {case_state}，没有可用的执行结果，待审"
        return declared_use, f"声明用途 {declared_use} 与实测一致，如实记录"
    # declared_use == "support"
    if support_passed:
        return "support", "通过全部支持检查：独立判据成立、阶段与用例终态相容"
    if verdict == "mismatch":
        return "contradict", "步骤自带判据不成立（verdict=mismatch），实测与声明相反"
    if constraint_contradiction:
        return "contradict", "声明的实测约束（错误号 / 诊断码）与封存实测相反"
    if case_state in CONTRADICTING_CASE_STATES:
        return ("pending",
                f"所在用例终态为 {case_state}（用例级分歧未裁决）；本步骤自身没有相反结果，"
                "既不能判为支持也不能判为反证，待审")
    if case_state in BLOCKED_CASE_STATES:
        return "pending", f"所在用例终态为 {case_state}，没有可用的执行结果，待审"
    if not has_criterion:
        return "observe", "步骤没有独立判据（expected 为 null），只能作为观察"
    return "observe", "步骤判据成立，但与本结论的 assertion_scope / 绑定约束不相容，不能作为支持证据"


def target_criterion_for(case, step_id):
    """该步骤是否落在用例级 conflict_target（目标级独立判据）之内。

    目标级判据的作用范围只是「该分歧用例的目标裁决」，不等于结论 statement 的全部命题；
    它必须随引用一起展示，不能因为步骤 expected 为空就把目标证据整体删掉。
    """
    verification = (case or {}).get("verification") or {}
    conflict = verification.get("conflict") or {}
    declared = conflict.get("declared")
    if not isinstance(declared, dict) or not declared:
        return None
    role, spec = None, None
    if declared.get("step") == step_id:
        role = "target"
        spec = {key: declared.get(key) for key in ("step", "phase", "outcome", "errno",
                                                   "error_class", "sql_contains", "predicates")
                if declared.get(key) is not None}
    else:
        for check in declared.get("state_checks") or []:
            if isinstance(check, dict) and check.get("step") == step_id:
                role, spec = "state_check", check
                break
    if role is None:
        return None
    return {
        "role": role,
        "spec": spec,
        "scope": ("用例级 conflict_target：只覆盖该分歧用例的目标裁决"
                  "（目标步骤的阶段/结果与列出的状态校验），不等于本结论 statement 的全部命题"),
        "source": ("plans/8022/<package>.json 的 conflict_target；"
                   "封存运行 verification.conflict.declared 与之一致"),
        "target_step": conflict.get("target_step"),
        "sealed_ok": conflict.get("ok"),
        "sealed_reason_code": conflict.get("reason_code"),
    }


def step_evidence(package, run_id, case, step, selector, note, use=DEFAULT_USE,
                  target_criterion=None):
    rows = step.get("rows")
    truncated = False
    if isinstance(rows, list) and len(rows) > MAX_ROWS:
        rows = rows[:MAX_ROWS]
        truncated = True
    skipped = step_skipped(step)
    return {
        "package": package,
        "run_id": run_id,
        "case_id": case["case_id"],
        "case_ids": [case["case_id"]],
        "step_id": step.get("step_id"),
        "phase": step.get("phase"),
        "sql": step.get("sql"),
        "expected": step.get("expected"),
        "actual": {
            "errno": step.get("errno"),
            "message": _clip(step.get("message")),
            "affected": step.get("affected"),
            "rows": rows,
            "rows_truncated": truncated,
            "diagnostics": [[d[0], d[1], _clip(d[2])] for d in (step.get("diagnostics") or [])],
        },
        "verdict": step.get("verdict"),
        "terminal_state": case.get("terminal_state"),
        # 用途与执行状态：被跳过的步骤 executed=False，任何用途都不得当作执行成功。
        "use": use,
        "declared_use": use,
        "executed": not skipped,
        "skipped": skipped,
        "skip_reason": _clip(step.get("skip_reason")) if skipped else None,
        # fix-05 05-04：独立判据与目标级判据必须随引用一起发布。
        # independent_criterion 只描述「这一步自己有没有判据」，与声明用途无关。
        "independent_criterion": step.get("expected") is not None,
        "criterion_level": ("step" if step.get("expected") is not None
                            else ("target" if target_criterion else "none")),
        "target_criterion": target_criterion,
        "selector": selector,
        "note": note,
    }


def resolve_evidence_links(item, records, package, run_id):
    """按 evidence 选择器解析证据，并按用途（use）分桶。

    返回 dict：
      supporting     use=support 且通过 1.2 全部检查的步骤记录
      observed / prepared / recheck
                     use=observe / prepare / recheck 且**已执行**的步骤记录
      contradicting  use=contradict 且已执行的步骤记录
      skipped        被选中但运行中被跳过的步骤（任何用途），带 declared_use 与 skip_reason
      contrary       向后兼容：use=support 未通过检查的记录 + contradicting + 不可用记录
      problems       结构化问题列表 {severity, reason, case_id, step_id}
                     severity ∈ {"contradiction", "weak", "missing"}

    规则：
      * 被跳过的步骤永不进入 supporting / observed / prepared / recheck / contradicting；
      * 非支持用途不套用 verified 的判据、阶段与用例终态检查，只要求步骤真实存在；
      * use=skipped 断言“该步骤必须没有被执行”，实际已执行时记为 weak 问题。
    """
    scope = item.get("assertion_scope")
    allowed_phases = SCOPE_ALLOWED.get(scope)
    links = {key: [] for key in ("supporting", "observed", "prepared", "recheck",
                                 "contradicting", "skipped", "contrary", "problems")}
    problems = links["problems"]
    for entry in item.get("evidence") or []:
        select = entry.get("select") or {}
        note = entry.get("note", "")
        entry_use = _normalise_use(entry.get("use"))
        specs = [_normalise_step_spec(sp, entry_use) for sp in (entry.get("steps") or [])]
        selected = [c for c in records if matches(c, select)]
        if not selected:
            problems.append({"severity": "missing", "reason": "证据选择器没有命中任何用例",
                             "case_id": None, "step_id": None, "selector": select})
            continue
        if not specs:
            problems.append({"severity": "missing", "reason": "证据条目没有声明 steps",
                             "case_id": None, "step_id": None, "selector": select})
            continue
        for case in selected:
            state = case.get("terminal_state")
            for spec in specs:
                want = spec["step"]
                use = spec["use"]
                hits = find_steps(case, want)
                if not hits:
                    problems.append({"severity": "missing",
                                     "reason": f"用例中不存在步骤 {want}",
                                     "case_id": case["case_id"], "step_id": want,
                                     "selector": select})
                    continue
                if len(hits) > 1:
                    problems.append({"severity": "missing",
                                     "reason": f"步骤 {want} 在用例中不唯一",
                                     "case_id": case["case_id"], "step_id": want,
                                     "selector": select})
                    continue
                step = hits[0]
                selector = {"select": select, "step": spec}
                record = step_evidence(package, run_id, case, step, selector, note, use,
                                       target_criterion=target_criterion_for(case, step.get("step_id")))
                skipped = record["skipped"]
                reasons, severity = [], None

                def finish(bucket_key, *, support_passed=False, constraint_contradiction=False):
                    """写入归档分桶与实际可用用途（声明用途保持不变）。"""
                    record["bucket"] = PUBLISHED_BUCKET[bucket_key]
                    effective, why = effective_use_of(
                        declared_use=use,
                        executed=record["executed"],
                        verdict=step.get("verdict"),
                        has_criterion=record["independent_criterion"],
                        case_state=state,
                        support_passed=support_passed,
                        constraint_contradiction=constraint_contradiction,
                    )
                    record["effective_use"] = effective
                    record["effective_use_reason"] = why

                def add_problem():
                    problems.append({"severity": severity or "weak",
                                     "reason": record["reason"],
                                     "case_id": case["case_id"],
                                     "step_id": step.get("step_id"),
                                     "selector": select})

                # ---- 被跳过：任何用途都不得当作执行成功 ----
                if skipped:
                    reason = (f"步骤被跳过，未执行（声明用途 {use}）："
                              f"{_clip(step.get('skip_reason')) or '无原因记录'}")
                    # 未执行的步骤没有实测值，只校验“绑的是不是这一步”（阶段与 SQL）。
                    binding_problems, _ = check_step_constraints(
                        step, {k: v for k, v in spec.items()
                               if k in ("expect_phase", "sql_contains")})
                    reasons = [reason] + binding_problems
                    record["reason"] = "；".join(reasons)
                    # 已发布的用途统一记为 skipped（declared_use 保留原声明用途），
                    # 索引与查询据此把“未执行”与“已执行”分开。
                    record["use"] = "skipped"
                    finish("skipped")
                    links["skipped"].append(record)
                    if use == "skipped":
                        # 显式断言“必须未执行”，与实测一致：如实记录，不算问题。
                        continue
                    record["severity"] = "weak"
                    if use == "support":
                        severity = "weak"
                        # 同一条记录同时进 skipped_evidence 与 contrary_evidence：
                        # 两个分桶各发一份副本，bucket 字段如实写各自的分桶。
                        links["contrary"].append(dict(record, bucket="contrary_evidence"))
                    else:
                        severity = "weak"
                    add_problem()
                    continue

                if use == "skipped":
                    severity = "weak"
                    reasons.append("声明为 skipped 的步骤实际被执行，不能按“未执行”引用")
                    record["reason"] = "；".join(reasons)
                    record["severity"] = severity
                    finish("contrary")
                    links["contrary"].append(record)
                    add_problem()
                    continue

                if use == "support":
                    # ---- verified 的严格检查（与整改前完全一致）----
                    if state in CONTRADICTING_CASE_STATES:
                        severity = "contradiction"
                        reasons.append(f"所在用例终态为 {state}")
                    elif state in BLOCKED_CASE_STATES:
                        severity = "weak"
                        reasons.append(f"所在用例终态为 {state}，目标行为未被验证")
                    if step.get("expected") is None:
                        severity = severity or "weak"
                        reasons.append("该步骤没有独立判据（expected 为 null）")
                    elif step.get("verdict") == "mismatch":
                        severity = "contradiction"
                        reasons.append("该步骤判据不成立（verdict=mismatch）")
                    elif step.get("verdict") != "match":
                        severity = severity or "weak"
                        reasons.append(f"该步骤 verdict 为 {step.get('verdict')}，不是 match")
                    if allowed_phases is None:
                        severity = severity or "weak"
                        reasons.append("结论没有声明合法的 assertion_scope")
                    elif step.get("phase") not in allowed_phases:
                        severity = severity or "weak"
                        reasons.append(
                            f"步骤阶段 {step.get('phase')} 与 assertion_scope={scope} 不相容")
                    constraint_problems, constraint_severity = check_step_constraints(step, spec)
                    for problem in constraint_problems:
                        reasons.append(problem)
                    if constraint_severity == "contradiction":
                        severity = "contradiction"
                    elif constraint_severity and severity is None:
                        severity = constraint_severity

                    if reasons:
                        record["reason"] = "；".join(reasons)
                        record["severity"] = severity or "weak"
                        finish("contrary",
                               constraint_contradiction=constraint_severity == "contradiction")
                        links["contrary"].append(record)
                        add_problem()
                    else:
                        finish("supporting", support_passed=True)
                        links["supporting"].append(record)
                    continue

                # ---- 非支持用途：如实记录，不套用 verified 的判据/阶段/终态检查 ----
                # 但“绑的是不是这一步”仍然必须校验，否则用途标签会贴错步骤。
                constraint_problems, constraint_severity = check_step_constraints(step, spec)
                for problem in constraint_problems:
                    reasons.append(problem)
                if constraint_severity:
                    severity = constraint_severity
                if state in BLOCKED_CASE_STATES:
                    severity = severity or "weak"
                    reasons.append(f"所在用例终态为 {state}，没有可用的执行结果")
                if step.get("expected") is not None and step.get("verdict") == "mismatch":
                    # 计划自己声明了判据而实测不符：必须暴露，不能当作普通观察。
                    severity = "contradiction"
                    reasons.append("该步骤判据不成立（verdict=mismatch）")
                if reasons:
                    record["reason"] = "；".join(reasons)
                    record["severity"] = severity or "weak"
                    finish("contrary",
                           constraint_contradiction=constraint_severity == "contradiction")
                    links["contrary"].append(record)
                    add_problem()
                    continue
                finish(BUCKET_BY_USE[use])
                links[BUCKET_BY_USE[use]].append(record)
                if use == "contradict":
                    # 向后兼容：反证步骤同时进入 contrary_evidence。
                    record["severity"] = "contradiction"
                    record["reason"] = record.get("reason") or "声明为反证步骤（use=contradict）：实测与手册/结论方向相反"
                    links["contrary"].append(record)
    return links


def resolve_evidence(item, records, package, run_id):
    """向后兼容的三元组接口：(supporting, contrary, problems)。

    旧定义（条目没有 use）按 use=support 解析，行为与整改前一致。
    """
    links = resolve_evidence_links(item, records, package, run_id)
    return links["supporting"], links["contrary"], links["problems"]


def has_behavior_support(supporting):
    return any(r.get("phase") in BEHAVIOR_PHASES for r in supporting)


SUBSTANTIVE_KEYS = ("rows", "rows_count", "error_class", "diagnostic_codes", "warning_subset",
                    "fields", "affected", "warnings")


def has_substantive_support(supporting):
    """behavior 结论必须至少有一个步骤断言了具体结果，而不只是「该语句未报错」。"""
    for record in supporting:
        exp = record.get("expected")
        if not isinstance(exp, dict):
            continue
        if any(key in exp for key in SUBSTANTIVE_KEYS):
            return True
        if isinstance(exp.get("errno"), int) and exp["errno"] != 0:
            return True
    return False


def _note(notes, text):
    if text not in notes:
        notes.append(text)


def _use_summary(refs):
    """声明用途 vs 实际可用用途（fix-05 05-04）。

    只统计步骤级引用；整例引用（legacy-case-level/1）没有步骤，不参与。
    """
    declared, effective = {}, {}
    divergent = []
    for ref in refs:
        if not ref.get("step_id"):
            continue
        declared_use = ref.get("declared_use") or ref.get("use")
        effective_use = ref.get("effective_use")
        declared[declared_use] = declared.get(declared_use, 0) + 1
        effective[effective_use] = effective.get(effective_use, 0) + 1
        if declared_use != effective_use:
            divergent.append({
                "case_id": ref.get("case_id"),
                "step_id": ref.get("step_id"),
                "bucket": ref.get("bucket"),
                "declared_use": declared_use,
                "effective_use": effective_use,
                "reason": ref.get("effective_use_reason"),
            })
    return {
        "declared": declared,
        "effective": effective,
        "declared_use_differs": len(divergent),
        "items_truncated": len(divergent) > 50,
        "items": divergent[:50],
    }


def _use_counts(links):
    """各用途的已解析记录数（skipped 单独计，含其 declared_use）。"""
    counts = {}
    for key, use in (("supporting", "support"), ("observed", "observe"),
                     ("prepared", "prepare"), ("recheck", "recheck"),
                     ("contradicting", "contradict"), ("skipped", "skipped")):
        counts[use] = len(links[key])
    return counts


def publish_claim(item, package, run_id, records, scope):
    declared = item.get("status", "candidate")
    notes = list(item.get("notes", []))
    evidence_specs = item.get("evidence")
    evidence, contrary, downgrade = [], [], []
    observed = prepared = recheck = skipped = []
    use_counts = {}
    use_contract = None

    if evidence_specs:
        contract = STEP_CONTRACT
        use_contract = USE_CONTRACT
        links = resolve_evidence_links(item, records, package, run_id)
        supporting = links["supporting"]
        contrary = links["contrary"]
        problems = links["problems"]
        observed = links["observed"]
        prepared = links["prepared"]
        recheck = links["recheck"]
        skipped = links["skipped"]
        use_counts = _use_counts(links)
        contradictions = [p for p in problems if p["severity"] == "contradiction"]
        weak = [p for p in problems if p["severity"] == "weak"]
        missing = [p for p in problems if p["severity"] == "missing"]
        evidence = supporting
        # 「是否有已执行的结果」必须覆盖**所有被引用的步骤**：包括未通过支持检查而进入
        # contrary 的记录（例如 legacy 定义的 conflict 结论，其步骤已执行但与结论相反）。
        # 只看 supporting/observed/prepared/recheck/contradicting 会把「已执行但相反」
        # 误判成「全部被跳过」，从而把 conflict 错误降级为 candidate。
        executed = [r for r in (supporting + observed + prepared + recheck
                                + links["contradicting"] + links["contrary"])
                    if r.get("executed")]

        if declared == "verified":
            if not item.get("independent_criterion", True):
                downgrade.append({"to": "observed", "reason": "结论声明 independent_criterion=false"})
            if not item.get("conditions"):
                downgrade.append({"to": "observed", "reason": "缺少 conditions"})
            if not item.get("criterion_note"):
                downgrade.append({"to": "observed", "reason": "缺少 criterion_note"})
            if item.get("assertion_scope") not in SCOPE_ALLOWED:
                downgrade.append({"to": "observed",
                                  "reason": "缺少合法的 assertion_scope（declaration / behavior）"})
            if contradictions or links["contradicting"]:
                reasons = sorted({p["reason"] for p in contradictions}
                                 | {"被引用的反证步骤（use=contradict）未得到解释"})
                downgrade.append({"to": "conflict",
                                  "reason": "被引用的步骤或用例与结论相反："
                                            + "；".join(reasons[:3])})
            if weak:
                downgrade.append({"to": "observed",
                                  "reason": "被引用的步骤不足以支撑 verified："
                                            + "；".join(sorted({p["reason"] for p in weak})[:3])})
            if missing:
                downgrade.append({"to": "candidate" if not supporting else "observed",
                                  "reason": "证据选择器未解析到步骤："
                                            + "；".join(sorted({p["reason"] for p in missing})[:3])})
            if not downgrade and item.get("assertion_scope") == "behavior" \
                    and not has_behavior_support(supporting):
                downgrade.append({"to": "observed",
                                  "reason": "behavior 结论没有任何带独立判据的 write/read 步骤"})
            if not downgrade and item.get("assertion_scope") == "behavior" \
                    and not has_substantive_support(supporting):
                downgrade.append({"to": "observed",
                                  "reason": "behavior 结论引用的步骤只验证了语句未报错，没有实质判据"
                                            "（未验证写入或查询结果）"})
            if not downgrade and not supporting:
                downgrade.append({"to": "candidate", "reason": "没有解析到任何支持步骤"})
            status = declared
            for item_down in downgrade:
                if DOWNGRADE_RANK[item_down["to"]] > DOWNGRADE_RANK[status]:
                    status = item_down["to"]
        else:
            status = declared
            if declared in ("observed", "conflict"):
                if not supporting and not contrary and not observed and not prepared \
                        and not recheck and not skipped:
                    downgrade.append({"to": "candidate", "reason": "没有解析到任何证据"})
                    status = "candidate"
                elif not executed:
                    # 被引用的步骤全部被跳过：没有已执行的结果，不得当作观察或分歧成立。
                    downgrade.append({"to": "candidate",
                                      "reason": "被引用的步骤全部被跳过（未执行），没有任何已执行的结果"})
                    status = "candidate"
            if skipped:
                _note(notes, f"注意：{len(skipped)} 个被引用步骤被跳过（未执行），"
                             "已单独记入 skipped_evidence，不计入观察或反证")
            if contradictions and declared != "conflict":
                _note(notes, "注意：被引用的步骤与结论相反，但声明状态为 " + declared)
        for item_down in downgrade:
            _note(notes, f"降级为 {item_down['to']}：{item_down['reason']}")
    else:
        contract = LEGACY_CONTRACT
        select = item.get("select") or {}
        selected = [c for c in records if matches(c, select)] if records else []
        states = sorted({c.get("terminal_state") for c in selected})
        if run_id and selected:
            evidence.append({"package": package, "run_id": run_id,
                             "case_ids": [c["case_id"] for c in selected],
                             "case_count": len(selected),
                             "terminal_states": states,
                             "note": "旧版用例级证据（无步骤级选择器）"})
            bad = [c["case_id"] for c in selected
                   if c.get("terminal_state") != "as_expected"]
            if bad:
                contrary.append({"package": package, "run_id": run_id, "case_ids": bad,
                                 "note": "终态非 as_expected 的用例"})
        status = declared
        if declared == "verified":
            status = "observed" if selected else "candidate"
            reason = "缺少步骤级证据选择器（旧定义只凭布尔标志与整组 as_expected），不得发布为 verified"
            downgrade.append({"to": status, "reason": reason})
            _note(notes, f"降级为 {status}：{reason}")
        elif declared in ("observed", "conflict") and not selected:
            status = "candidate"
            downgrade.append({"to": "candidate", "reason": "没有匹配证据"})
            _note(notes, "降级为 candidate：没有匹配证据")
        if declared == "conflict" and not item.get("conflict_basis"):
            _note(notes, "缺少 conflict_basis")

    return {
        "claim_id": item["claim_id"],
        "package": package,
        "statement": item["statement"],
        "conditions": item.get("conditions", {}),
        "status": status,
        "declared_status": declared,
        "independent_criterion": bool(item.get("independent_criterion", True)),
        "criterion_note": item.get("criterion_note", ""),
        "conflict_basis": item.get("conflict_basis"),
        "assertion_scope": item.get("assertion_scope"),
        "evidence_contract": contract,
        "evidence_use_contract": use_contract,
        "evidence": evidence,
        "observed_evidence": observed,
        "preparation_evidence": prepared,
        "recheck_evidence": recheck,
        "skipped_evidence": skipped,
        "contrary_evidence": contrary,
        "evidence_uses": use_counts,
        # fix-05 05-04：声明用途与实际可用用途的对照，供索引 / 查询 / 渲染直接读取。
        "evidence_use_summary": _use_summary(evidence + observed + prepared + recheck
                                             + skipped + contrary),
        "downgrade_reasons": downgrade,
        "scope": scope,
        "notes": notes,
        "approved_by": APPROVER if status in ("verified", "observed", "conflict") else None,
        # fix-04 A05：被替代关系与适用版本必须随结论一起发布，供索引/查询/渲染默认排除
        "superseded_by": list(item.get("superseded_by") or []),
        "supersedes": list(item.get("supersedes") or []),
        "historical": bool(item.get("historical")),
        "applicable_version": item.get("applicable_version"),
        "adjudication": item.get("adjudication"),
    }


def publish_package(package, dry_run=False):
    def_path = DEFS / f"{package}.json"
    if not def_path.is_file():
        return None
    definition = json.loads(def_path.read_text(encoding="utf-8"))
    run_dir = latest_run(package)
    records, env, summary = (load_run(run_dir) if run_dir else ([], None, None))
    scope = None
    if env:
        scope = {
            "target": env["target"],
            "version": env["server"]["VERSION()"],
            "version_comment": env["server"]["@@version_comment"],
            "compile_os": env["server"]["@@version_compile_os"],
            "compile_machine": env["server"]["@@version_compile_machine"],
            "mysqld_sha256": env["build"]["mysqld_sha256"],
            "host_platform": env["build"]["host_platform"],
            "translation_note": env["build"]["translation_note"],
            "sql_mode": env["server"]["@@sql_mode"],
        }
    run_id = run_dir.name if run_dir else None
    claims = [publish_claim(item, package, run_id, records, scope)
              for item in definition.get("claims", [])]
    doc = {
        "schema": SCHEMA,
        "package": package,
        "target": "8.0.22",
        "run_id": run_id,
        "claims": claims,
    }
    if dry_run:
        return doc
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{package}.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if old and {k: v for k, v in old.items() if k != "published_utc"} == doc:
        doc["published_utc"] = old.get("published_utc", stamp)
    else:
        doc["published_utc"] = stamp
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return doc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--package", default=None)
    parser.add_argument("--dry-run", action="store_true", help="只解析与判定，不写 claims/8022")
    args = parser.parse_args(argv)
    packages = [args.package] if args.package else sorted(p.stem for p in DEFS.glob("*.json"))
    report = {}
    for pkg in packages:
        doc = publish_package(pkg, dry_run=args.dry_run)
        if doc is None:
            report[pkg] = "缺少定义"
            continue
        counts = {}
        for c in doc["claims"]:
            counts[c["status"]] = counts.get(c["status"], 0) + 1
        downgraded = [c["claim_id"] for c in doc["claims"] if c.get("downgrade_reasons")]
        report[pkg] = {"claims": len(doc["claims"]), "by_status": counts, "run_id": doc["run_id"],
                       "downgraded": downgraded, "dry_run": args.dry_run}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
