"""Cross-record validation and isolation checks (B12).

    python3 -m tools.factor_validate.validate [--strict]

Diagnostics are machine readable: {"file": ..., "record_id": ..., "code": ..., "message": ...}
Exit code 0 when no error; 1 when errors exist; warnings do not fail the run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "catalog" / "8022"
PLANS = ROOT / "plans" / "8022"
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
CLAIMS = ROOT / "claims" / "8022"

PK = r"(?:E|T|O|F|S)-[a-z0-9]+(?:-[a-z0-9]+)*"
NS = rf"(?:shared|{PK})"
SLUG = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
FACTOR_RE = re.compile(rf"^fac\.{NS}\.{SLUG}$")
LEVEL_RE = re.compile(rf"^lvl\.{NS}\.{SLUG}\.{SLUG}$")
SCENARIO_RE = re.compile(rf"^scn\.{PK}\.{SLUG}$")
CASE_RE = re.compile(rf"^cas\.{PK}\.{SLUG}\.\d{{4}}$")
STEP_RE = re.compile(rf"^cas\.{PK}\.{SLUG}\.\d{{4}}\.s\d{{2}}$")
RUN_RE = re.compile(rf"^run\.{PK}\.\d{{8}}T\d{{6}}Z\.[0-9a-f]{{4}}$")
BINDING_RE = re.compile(rf"^cas\.{PK}\.{SLUG}\.\d{{4}}\.bnd\.[a-z0-9-]+\.(subject|input|context|observer|subject-arg|observer-arg)$")
TERMINAL = {"as_expected", "mismatch", "observed", "conflict", "blocked", "not_run", "error"}
# 证据分桶：与 tools/claim_publish/publish.py 的 steps/1 + use/1 契约一致。
# 只有 evidence（use=support）能支撑 verified；被跳过的步骤只在 skipped_evidence。
EVIDENCE_BUCKETS = ("evidence", "contrary_evidence", "observed_evidence",
                    "preparation_evidence", "recheck_evidence", "skipped_evidence")
BUCKET_USE = {"evidence": "support", "observed_evidence": "observe",
              "preparation_evidence": "prepare", "recheck_evidence": "recheck",
              "skipped_evidence": "skipped"}
USE_CONTRACT = "use/1"
CONTRADICTING_CASE_STATES = {"mismatch", "conflict"}


def ref_case_ids(ref):
    ids = ref.get("case_ids") or ([ref["case_id"]] if ref.get("case_id") else [])
    return [case_id for case_id in ids if case_id]


def step_is_skipped(step):
    return bool(step.get("skipped")) or step.get("verdict") == "skipped"
ROLES = {"subject", "input", "context", "observer", "subject-arg", "observer-arg"}
UNITS = {"byte", "char", "row", "none", "byte|char", "bit", "unknown"}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Report:
    def __init__(self):
        self.items = []

    def add(self, level, file, code, message, record_id=None):
        self.items.append({"level": level, "file": str(file), "record_id": record_id,
                           "code": code, "message": message})

    def error(self, file, code, message, record_id=None):
        self.add("error", file, code, message, record_id)

    def warn(self, file, code, message, record_id=None):
        self.add("warning", file, code, message, record_id)

    @property
    def errors(self):
        return [i for i in self.items if i["level"] == "error"]


def load_catalog(report):
    factors, levels = {}, {}
    for path in sorted(CATALOG.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        rel = path.relative_to(ROOT)
        if doc.get("target") != "8.0.22":
            report.error(rel, "catalog.target", f"target 不是 8.0.22：{doc.get('target')}")
        for factor in doc.get("factors", []):
            fid = factor.get("factor_id")
            if not FACTOR_RE.match(fid or ""):
                report.error(rel, "factor.id", f"factor_id 不符合 ID 规则：{fid}", fid)
            if fid in factors:
                report.error(rel, "factor.duplicate", f"factor_id 重复：{fid}", fid)
            factors[fid] = {"file": rel, "factor": factor}
            if factor.get("unit") not in UNITS:
                report.error(rel, "factor.unit", f"单位缺失或非法：{factor.get('unit')}", fid)
            if not factor.get("applicable_when"):
                report.error(rel, "factor.applicable", "缺少适用条件", fid)
            if not factor.get("source"):
                report.warn(rel, "factor.source", "缺少来源", fid)
            all_levels = list(factor.get("levels", [])) + list(factor.get("generated_levels", []))
            if not all_levels and not factor.get("levels_generated"):
                report.error(rel, "factor.levels", "既没有等级也没有生成规则", fid)
            for lv in all_levels:
                lid = lv.get("level_id")
                if not LEVEL_RE.match(lid or ""):
                    report.error(rel, "level.id", f"level_id 不符合 ID 规则：{lid}", lid)
                if lid in levels:
                    report.error(rel, "level.duplicate", f"level_id 重复：{lid}", lid)
                levels[lid] = {"file": rel, "factor_id": fid, "level": lv}
                if not re.match(rf"^{SLUG}$", lv.get("slug", "")):
                    report.error(rel, "level.slug", f"slug 不合法：{lv.get('slug')}", lid)
    return factors, levels


def check_plan(path, factors, levels, report):
    doc = json.loads(path.read_text(encoding="utf-8"))
    rel = path.relative_to(ROOT)
    if doc.get("target") != "8.0.22":
        report.error(rel, "plan.target", f"target 不是 8.0.22：{doc.get('target')}")
    cases = doc.get("cases", [])
    seen = set()
    for case in cases:
        cid = case.get("case_id")
        if not CASE_RE.match(cid or ""):
            report.error(rel, "case.id", f"case_id 不合法：{cid}", cid)
        if cid in seen:
            report.error(rel, "case.duplicate", f"case_id 重复：{cid}", cid)
        seen.add(cid)
        if not SCENARIO_RE.match(case.get("scenario_id", "")):
            report.error(rel, "scenario.id", f"scenario_id 不合法：{case.get('scenario_id')}", cid)
        if case.get("expect") not in {"success", "reject", "either", "no_criterion", "conflict"}:
            report.error(rel, "case.expect", f"expect 非法：{case.get('expect')}", cid)
        if not case.get("steps"):
            report.error(rel, "case.steps", "用例没有步骤", cid)
        for fid, lid in (case.get("factors") or {}).items():
            if fid not in factors:
                report.error(rel, "case.factor_ref", f"引用了不存在的因子：{fid}", cid)
            elif lid not in levels:
                report.error(rel, "case.level_ref", f"引用了不存在的等级：{lid}", cid)
            elif levels[lid]["factor_id"] != fid:
                report.error(rel, "case.level_mismatch",
                             f"等级 {lid} 不属于因子 {fid}", cid)
        step_ids = {f"{cid}.s{i:02d}" for i in range(1, len(case.get("steps", [])) + 1)}
        subjects = [b for b in case.get("bindings", []) if b.get("role") == "subject"]
        primaries = [b for b in subjects if b.get("primary")]
        if len(primaries) != 1:
            report.error(rel, "binding.primary", f"subject primary 数量应为 1，实际 {len(primaries)}", cid)
        if not case.get("bindings"):
            report.error(rel, "binding.missing", "用例没有角色绑定", cid)
        for b in case.get("bindings", []):
            if b.get("role") not in ROLES:
                report.error(rel, "binding.role", f"角色非法：{b.get('role')}", cid)
            if not BINDING_RE.match(b.get("binding_id", "")):
                report.error(rel, "binding.id", f"binding_id 不合法：{b.get('binding_id')}", cid)
            for s in b.get("steps", []):
                if s != "all" and s not in step_ids:
                    report.error(rel, "binding.step", f"绑定引用了不存在的步骤：{s}", cid)
            for fid, lid in (b.get("factors") or {}).items():
                if fid not in factors:
                    report.error(rel, "binding.factor_ref", f"绑定引用了不存在的因子：{fid}", cid)
                elif lid not in levels:
                    report.error(rel, "binding.level_ref", f"绑定引用了不存在的等级：{lid}", cid)
                elif levels[lid]["factor_id"] != fid:
                    report.error(rel, "binding.level_mismatch",
                                 f"等级 {lid} 不属于因子 {fid}", cid)
    denom = doc.get("denominator", {})
    if denom.get("planned_cases") != len(cases):
        report.error(rel, "plan.denominator",
                     f"分母 {denom.get('planned_cases')} 与用例数 {len(cases)} 不一致")
    shard_ids = []
    for shard in doc.get("shards", []):
        if len(shard.get("case_ids", [])) > denom.get("shard_size", 32):
            report.error(rel, "plan.shard_size", f"分片超过 {denom.get('shard_size')} 例", shard.get("shard_id"))
        shard_ids.extend(shard.get("case_ids", []))
    if sorted(shard_ids) != sorted(seen):
        report.error(rel, "plan.shard_cover", "分片未恰好覆盖全部用例")
    return doc


def check_run(run_dir, plan_path, report):
    """证据按其自带的 plan.json 校验；当前计划文件的一致性在 main 中只对最新运行要求。"""
    rel = run_dir.relative_to(ROOT)
    required = ["environment.json", "plan.json", "cases.jsonl", "summary.json", "manifest.json"]
    missing = [n for n in required if not (run_dir / n).is_file()]
    if missing:
        report.error(rel, "run.files", f"缺少文件：{missing}")
        return
    own_plan_path = run_dir / "plan.json"
    try:
        plan_doc = json.loads(own_plan_path.read_text(encoding="utf-8"))
    except Exception as error:
        report.error(rel, "run.plan_snapshot", f"证据自带的 plan.json 无法解析：{error}")
        return
    env = json.loads((run_dir / "environment.json").read_text(encoding="utf-8"))
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    if env.get("version_check", {}).get("verdict") != "target":
        report.error(rel, "run.version", "版本检查未通过却产生了证据")
    if env.get("target") != "8.0.22":
        report.error(rel, "run.target", f"target 不是 8.0.22：{env.get('target')}")
    if env.get("plan", {}).get("sha256") != sha256_file(own_plan_path):
        report.error(rel, "run.plan_snapshot", "环境记录的计划摘要与证据自带的 plan.json 不一致")
    if not RUN_RE.match(summary.get("run_id", "")):
        report.error(rel, "run.id", f"run_id 不合法：{summary.get('run_id')}")
    lines = [l for l in (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    records = [json.loads(l) for l in lines]
    counts = {}
    plan_ids = {c["case_id"] for c in plan_doc["cases"]}
    seen = set()
    for rec in records:
        cid = rec.get("case_id")
        if cid in seen:
            report.error(rel, "run.duplicate_case", f"用例重复记录：{cid}", cid)
        seen.add(cid)
        if cid not in plan_ids:
            report.error(rel, "run.unknown_case", f"证据中的用例不在计划内：{cid}", cid)
        state = rec.get("terminal_state")
        if state not in TERMINAL:
            report.error(rel, "run.terminal_state", f"终态非法：{state}", cid)
        counts[state] = counts.get(state, 0) + 1
        for step in rec.get("steps", []):
            if step.get("verdict") not in {"match", "mismatch", "observed", "skipped"}:
                report.error(rel, "run.step_verdict", f"步骤判定非法：{step.get('verdict')}", cid)
            if step.get("sqlstate") is not None and not step.get("sqlstate_available"):
                report.error(rel, "run.sqlstate", "sqlstate 不可用却出现取值", cid)
    if summary.get("terminal_states") != counts:
        report.error(rel, "run.summary_counts",
                     f"summary 计数 {summary.get('terminal_states')} 与逐例统计 {counts} 不一致")
    if summary.get("incomplete") and summary.get("incomplete_reason") != "partial_selection":
        report.error(rel, "run.incomplete", "未完成的运行不应带 summary.json")
    for f in manifest.get("files", []):
        p = run_dir / f["path"]
        if not p.is_file():
            report.error(rel, "manifest.missing", f"清单引用了不存在的文件：{f['path']}")
        elif sha256_file(p) != f["sha256"]:
            report.error(rel, "manifest.sha", f"文件摘要不一致：{f['path']}")
    lines_txt = "\n".join(f"{f['sha256']}  {f['bytes']:>10}  {f['path']}" for f in manifest.get("files", []))
    if hashlib.sha256(lines_txt.encode()).hexdigest() != manifest.get("manifest_sha256"):
        report.error(rel, "manifest.self", "清单自身摘要不一致")
    return records


def check_claims(report, run_index, step_index, case_index=None):
    """结论的证据引用必须可追溯，且不得把未执行的步骤当作证据。

    * 全部分桶（evidence / contrary_evidence / observed_evidence /
      preparation_evidence / recheck_evidence / skipped_evidence）的 run_id /
      case_id / step_id 都必须存在；
    * 被跳过的步骤只能出现在 skipped_evidence，其它分桶引用已执行的步骤；
    * observed / conflict 结论被引用的步骤全部未执行 → 没有任何实测结果可依据；
    * verified 结论不得引用反证步骤、判据不成立（mismatch）的步骤或未执行的步骤；
    * use/1 发布件的 use 必须与分桶相符，evidence_uses 计数必须与分桶条数一致。
    """
    case_index = case_index or {}
    for path in sorted(CLAIMS.glob("*.json")):
        rel = path.relative_to(ROOT)
        doc = json.loads(path.read_text(encoding="utf-8"))
        for claim in doc.get("claims", []):
            cid = claim.get("claim_id")
            status = claim.get("status")
            refs = claim.get("evidence", [])
            use_contract = claim.get("evidence_use_contract") == USE_CONTRACT
            step_refs = []           # (bucket, ref, case_id, step)
            declared_contradictions = []
            for bucket in EVIDENCE_BUCKETS:
                for ref in claim.get(bucket) or []:
                    if not isinstance(ref, dict):
                        report.error(rel, "claim.evidence_shape",
                                     f"证据引用不是对象（分桶 {bucket}）", cid)
                        continue
                    ids = ref_case_ids(ref)
                    if not ids:
                        report.error(rel, "claim.empty_evidence",
                                     f"证据引用没有用例（分桶 {bucket}）", cid)
                    for case_id in ids:
                        key = (ref.get("package"), ref.get("run_id"), case_id)
                        if key not in run_index:
                            report.error(rel, "claim.dangling_evidence",
                                         f"证据引用不存在：{key}（分桶 {bucket}）", cid)
                    if ref.get("step_id"):
                        skey = (ref.get("package"), ref.get("run_id"), ref.get("case_id"),
                                ref.get("step_id"))
                        if skey not in step_index:
                            report.error(rel, "claim.dangling_step",
                                         f"证据引用的步骤不存在：{skey}（分桶 {bucket}）", cid)
                        else:
                            step = step_index[skey]
                            step_refs.append((bucket, ref, ref.get("case_id"), step))
                            if step_is_skipped(step) != (bucket == "skipped_evidence"):
                                report.error(
                                    rel, "claim.step_execution_state",
                                    f"步骤 {skey[3]} 的执行状态与分桶 {bucket} 不符："
                                    f"记录 skipped={step_is_skipped(step)}", cid)
                            if ref.get("executed") is not None \
                                    and bool(ref.get("executed")) == step_is_skipped(step):
                                report.error(
                                    rel, "claim.step_executed_flag",
                                    f"步骤 {skey[3]} 声明 executed={ref.get('executed')}，"
                                    f"与记录 skipped={step_is_skipped(step)} 矛盾", cid)
                            if use_contract and bucket in BUCKET_USE \
                                    and ref.get("use") not in (None, BUCKET_USE[bucket]):
                                report.error(
                                    rel, "claim.use_bucket_mismatch",
                                    f"步骤 {skey[3]} 在 {bucket} 分桶却声明 use={ref.get('use')}", cid)
                    if ref.get("use") == "contradict" or (
                            bucket == "contrary_evidence" and ref.get("severity") == "contradiction"):
                        declared_contradictions.append(ref)
            if status != "verified":
                if status in ("observed", "conflict") and step_refs \
                        and all(step_is_skipped(item[3]) for item in step_refs):
                    report.error(rel, "claim.all_steps_skipped",
                                 f"{status} 结论引用的 {len(step_refs)} 个步骤全部被跳过（未执行），"
                                 "没有任何已执行的实测结果", cid)
            else:
                if not refs:
                    report.error(rel, "claim.no_evidence", "verified 结论没有证据引用", cid)
                if not any(ref.get("step_id") for ref in refs):
                    report.error(rel, "claim.no_step_evidence",
                                 "verified 结论没有步骤级证据（不能只凭用例级引用发布）", cid)
                if not claim.get("conditions"):
                    report.error(rel, "claim.no_conditions", "verified 结论缺少条件", cid)
                if claim.get("independent_criterion") is not True:
                    report.error(rel, "claim.no_criterion", "verified 结论缺少独立判据标记", cid)
                if not claim.get("criterion_note"):
                    report.error(rel, "claim.no_criterion_note", "verified 结论缺少判据来源说明", cid)
                if not claim.get("assertion_scope"):
                    report.error(rel, "claim.no_scope", "verified 结论缺少 assertion_scope", cid)
                if declared_contradictions:
                    report.error(rel, "claim.verified_contradiction",
                                 f"verified 结论引用了 {len(declared_contradictions)} 个反证步骤"
                                 "（use=contradict / severity=contradiction）", cid)
                for bucket, ref, case_id, step in step_refs:
                    if step_is_skipped(step):
                        report.error(rel, "claim.verified_skipped_step",
                                     f"verified 结论引用了未执行的步骤 {step.get('step_id')}", cid)
                    elif step.get("verdict") == "mismatch":
                        report.error(rel, "claim.verified_failed_step",
                                     f"verified 结论引用了判据不成立的步骤 {step.get('step_id')}"
                                     "（verdict=mismatch）", cid)
                    else:
                        record = case_index.get((ref.get("package"), ref.get("run_id"), case_id))
                        if record is not None \
                                and record.get("terminal_state") in CONTRADICTING_CASE_STATES:
                            report.error(rel, "claim.verified_failed_step",
                                         f"verified 结论引用的用例 {case_id} 终态为 "
                                         f"{record.get('terminal_state')}", cid)
                if use_contract and not any(ref.get("step_id") for ref in refs):
                    report.error(rel, "claim.use_contract_no_support",
                                 "use/1 发布件声称 verified，却没有任何 use=support 的步骤级证据", cid)
            if use_contract:
                uses = claim.get("evidence_uses")
                expected = {"support": len(claim.get("evidence") or []),
                            "observe": len(claim.get("observed_evidence") or []),
                            "prepare": len(claim.get("preparation_evidence") or []),
                            "recheck": len(claim.get("recheck_evidence") or []),
                            "skipped": len(claim.get("skipped_evidence") or [])}
                if not isinstance(uses, dict):
                    report.error(rel, "claim.evidence_uses",
                                 "use/1 发布件缺少 evidence_uses 计数", cid)
                else:
                    bad = {use: {"declared": uses.get(use), "buckets": count}
                           for use, count in expected.items() if uses.get(use) != count}
                    if bad:
                        report.error(rel, "claim.evidence_uses",
                                     f"evidence_uses 与分桶条数不一致：{sorted(bad)}", cid)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="把警告也视为失败")
    args = parser.parse_args(argv)
    report = Report()
    factors, levels = load_catalog(report)
    run_index = set()
    step_index = {}
    case_index = {}
    for plan_path in sorted(PLANS.glob("*.json")):
        plan_doc = check_plan(plan_path, factors, levels, report)
        pkg = plan_doc.get("package")
        run_dirs = [d for d in sorted((EVIDENCE / pkg).glob("*")) if d.is_dir()] \
            if (EVIDENCE / pkg).is_dir() else []
        from lab.mysql8022.integrity import complete_runs
        try:
            sealed = complete_runs(EVIDENCE / pkg, current=False)
        except (ValueError, OSError, KeyError, TypeError) as exc:
            report.error(pkg, "run.integrity", str(exc))
            sealed = []
        latest = sealed[-1] if sealed else None
        for run_dir in run_dirs:
            if (run_dir / "INCOMPLETE.json").is_file():
                report.warn(run_dir.relative_to(ROOT), "run.incomplete_marker", "未封存运行目录")
                continue
            records = check_run(run_dir, plan_path, report) or []
            for rec in records:
                run_index.add((pkg, run_dir.name, rec.get("case_id")))
                case_index[(pkg, run_dir.name, rec.get("case_id"))] = rec
                for step in rec.get("steps", []):
                    if step.get("step_id"):
                        step_index[(pkg, run_dir.name, rec.get("case_id"), step["step_id"])] = step
        if latest is not None:
            env = json.loads((latest / "environment.json").read_text(encoding="utf-8"))
            if env.get("plan", {}).get("sha256") != sha256_file(plan_path):
                report.error(latest.relative_to(ROOT), "run.plan_current",
                             "最新运行记录的计划摘要与当前计划文件不一致（索引与结论只引用最新运行）")
    check_claims(report, run_index, step_index, case_index)
    out = {"errors": len(report.errors), "warnings": len(report.items) - len(report.errors),
           "diagnostics": report.items}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if report.errors or (args.strict and report.items):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
