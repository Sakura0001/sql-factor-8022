"""Semantic audit of the MySQL 8.0.22 factor knowledge base (audit fix 4).

    python3 -m checks.semantic                    # audit this repository
    python3 -m checks.semantic --no-cli           # skip the lookup.py contract checks
    python3 -m checks.semantic --root DIR --out FILE

The audit reads the *sealed* evidence (evidence/mysql-8.0.22), the frozen plans
(plans/8022), the published claims (claims/8022), the rendered knowledge
documents (knowledge/8022, README.md) and the read-only index
(build/kb-8022.sqlite).  It never executes SQL against MySQL, never writes to
the knowledge area and never re-runs a plan.

Detectors (category -> what is proved wrong):

D1 no_independent_criterion   a case is ``as_expected`` without an independent
                              criterion (all main steps have a null expected, or
                              only ``{}`` = "must not error", or the runner itself
                              recorded ``verification.independent_criterion=false``),
                              and a verified claim that rests only on such cases
D2 wrong_result_marked_pass   a main step is recorded ``mismatch`` (or an
                              independent re-computation of its expected rows /
                              errno / error class disagrees) while the case is
                              still ``as_expected``
D3 reject_wrong_stage         ``expect=reject`` is ``as_expected`` although the
                              error is not on the declared reject target step, a
                              precondition step failed first, or the observed
                              errno is outside the declared error class
D4 constraint_not_enforced    a claim asserts that a constraint / uniqueness /
                              foreign key / CHECK takes effect, but none of the
                              referenced evidence contains a step that verified a
                              rejection
D5 trigger_value_wrong        a trigger case reads OLD/NEW values whose read-back
                              differs from the expectation without being recorded
                              as a mismatch
D6 unrelated_evidence         a claim cites cases from another package, or cases
                              that share no subject token with the claim
D7 broken_evidence_ref        a claim references a run_id / case_id / step_id that
                              does not exist in the sealed evidence, or the
                              reference metadata contradicts the records
D8 foreign_version            8.0.45 evidence is referenced, or a claim scope /
                              run environment is not the 8.0.22 build
D9 doc_evidence_mismatch      knowledge/8022, README.md or docs disagree with
                              claims/8022 or with the sealed evidence

Extra detectors kept in the same report:

D10 stale_evidence            a claim cites a superseded run whose case states no
                              longer match the latest run
D11 index_drift               build/kb-8022.sqlite disagrees with the files it is
                              supposed to index (the index is what a model reads)
D12 synthetic_contamination   synthetic fixtures leaked into evidence/ or claims/
D13 cli_contract              the real lookup.py CLI breaks its paging contract
                              or hides planned cases without an execution record
D15 diagnostics_criterion     a step or a verified claim treats an empty subset
                              (``diagnostic_codes: []``) or the Warning-only
                              ``warnings: []`` as "no diagnostics", or a
                              ``diagnostics_empty`` criterion rests on invalid
                              diagnostic evidence
D14 conflict_target           an ``expect=conflict`` case is recorded as a pass
                              (or as a divergence) although the declared target
                              step was not executed, ran in another phase, did
                              not produce the declared outcome / errno, or the
                              error happened on a step that is not the target;
                              old records without a target declaration are never
                              upgraded
D16 evidence_use              the published evidence buckets (steps/1 + use/1)
                              contradict the sealed records: an observed /
                              conflict claim whose cited steps were all skipped,
                              a verified claim that cites contradicting or failed
                              or skipped steps, a use/1 verified claim without any
                              use=support step, or evidence_uses that disagrees
                              with the buckets.  fix-05 05-04 adds the
                              declared_use / effective_use split: a step whose
                              effective use is support must be executed, carry an
                              independent criterion, match it, sit in the supporting
                              bucket and not be filed as a contradiction; skipped
                              steps can never carry an executed use; a mismatching
                              step can never be anything but contradict; a reference
                              must point at the run the claim was published from;
                              and a claimed conflict_target criterion must be
                              independently reproducible

Exit code is non-zero when at least one violation is found.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = "8.0.22"
EXPECTED_SHA256 = "e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c"
INFRA_PHASES = ("reset", "session", "cleanup")
DEFAULT_REPORT = ROOT / "checks" / "reports" / "semantic-8022.json"

CATEGORIES = {
    "D1": "no_independent_criterion",
    "D2": "wrong_result_marked_pass",
    "D3": "reject_wrong_stage",
    "D4": "constraint_not_enforced",
    "D5": "trigger_value_wrong",
    "D6": "unrelated_evidence",
    "D7": "broken_evidence_ref",
    "D8": "foreign_version",
    "D9": "doc_evidence_mismatch",
    "D10": "stale_evidence",
    "D11": "index_drift",
    "D12": "synthetic_contamination",
    "D13": "cli_contract",
    "D14": "conflict_target",
    "D15": "diagnostics_criterion",
    "D16": "evidence_use",
}

try:  # the error-class table is the runner's own contract; reuse it when importable
    from lab.mysql8022.steps import ERROR_CLASSES  # type: ignore
except Exception:  # pragma: no cover - pymysql may be absent in a bare checkout
    ERROR_CLASSES = None

# Tokens that carry no subject information and must not create a false overlap.
STOP_TOKENS = {
    "the", "and", "for", "with", "not", "sql", "select", "insert", "update",
    "delete", "create", "from", "where", "into", "values",
    "run", "cas", "clm", "scn", "lvl", "fac", "bnd", "mysql", "8022", "8045", "true",
    "false", "engine", "innodb", "dynamic", "row", "format", "session", "default",
    "all", "any", "one", "two", "set", "add", "drop", "if", "exists",
}

ASCII_TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9_.\-]{2,}")
ENFORCE_PATTERNS = [
    r"生效", r"强制", r"保证", r"阻止", r"违反", r"不允许", r"拒绝", r"冲突",
    r"重复键", r"孤儿", r"起作用", r"无法插入", r"不能插入",
]
CONSTRAINT_NOUN_PATTERNS = [
    r"唯一索引", r"唯一键", r"唯一约束", r"UNIQUE", r"外键", r"FOREIGN\s*KEY",
    r"CHECK\s*约束", r"CHECK", r"主键", r"约束",
]
ACCEPT_ONLY_PATTERNS = [
    r"声明被接受", r"仅验证声明", r"只验证声明", r"仅声明", r"可作为", r"可以建立",
    r"可建立", r"被接受", r"未验证", r"不能推及",
]
TRIGGER_SQL = re.compile(r"CREATE\s+TRIGGER", re.IGNORECASE)
NEW_OLD_SQL = re.compile(r"\b(NEW|OLD)\s*\.", re.IGNORECASE)
USER_VAR_SQL = re.compile(r"@[A-Za-z_][A-Za-z0-9_]*")
NULLNESS_SQL = re.compile(r"IS\s+(NOT\s+)?NULL", re.IGNORECASE)


# --------------------------------------------------------------------------- root
@dataclass
class Root:
    """Filesystem layout of a knowledge base (real repository or a fixture)."""

    path: Path
    index_path: Path | None = None

    def __post_init__(self):
        self.path = Path(self.path)
        if self.index_path is None:
            self.index_path = self.path / "build" / "kb-8022.sqlite"

    @property
    def plans(self):
        return self.path / "plans" / "8022"

    @property
    def evidence(self):
        return self.path / "evidence" / "mysql-8.0.22"

    @property
    def foreign_evidence(self):
        return self.path / "evidence" / "mysql-8.0.45"

    @property
    def claims(self):
        return self.path / "claims" / "8022"

    @property
    def knowledge(self):
        return self.path / "knowledge" / "8022"

    @property
    def docs(self):
        return self.path / "docs"

    @property
    def readme(self):
        return self.path / "README.md"

    @property
    def declared_synthetic(self):
        return (self.path / "SYNTHETIC.json").is_file()


# ------------------------------------------------------------------------ loading
@dataclass
class Run:
    run_id: str
    package: str
    directory: Path
    environment: dict
    summary: dict
    records: dict = field(default_factory=dict)

    @property
    def started(self):
        return self.environment.get("started_utc") or ""

    @property
    def finished(self):
        return self.summary.get("finished_utc") or ""


class Context:
    def __init__(self, root: Root):
        self.root = root
        self.plans = {}            # case_id -> plan case
        self.plan_packages = {}    # package -> plan document
        self.runs = {}             # run_id -> Run
        self.latest = {}           # package -> run_id
        self.claims = []           # list of (document, claim)
        self.claims_by_id = {}
        self.knowledge = None
        self.index = None
        self.warnings = []
        self.load()

    # -- files
    def load(self):
        self._load_plans()
        self._load_runs()
        self._load_claims()
        self._load_knowledge()
        self._load_index()

    def _load_plans(self):
        if not self.root.plans.is_dir():
            return
        for path in sorted(self.root.plans.glob("*.json")):
            try:
                doc = json.loads(path.read_text(encoding="utf-8"))
            except ValueError as error:
                self.warnings.append(f"计划文件无法解析：{path}：{error}")
                continue
            self.plan_packages[doc.get("package")] = doc
            for case in doc.get("cases", []):
                self.plans[case["case_id"]] = case

    def _load_runs(self):
        if not self.root.evidence.is_dir():
            return
        for pkg_dir in sorted(self.root.evidence.glob("*")):
            if not pkg_dir.is_dir():
                continue
            for run_dir in sorted(pkg_dir.glob("*")):
                if not (run_dir / "summary.json").is_file():
                    continue
                try:
                    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
                    environment = json.loads((run_dir / "environment.json").read_text(encoding="utf-8"))
                except (OSError, ValueError) as error:
                    self.warnings.append(f"运行目录无法解析：{run_dir}：{error}")
                    continue
                run = Run(summary.get("run_id", run_dir.name), summary.get("package", pkg_dir.name),
                          run_dir, environment, summary)
                cases_path = run_dir / "cases.jsonl"
                if cases_path.is_file():
                    for line in cases_path.read_text(encoding="utf-8").splitlines():
                        if not line.strip():
                            continue
                        try:
                            record = json.loads(line)
                        except ValueError as error:
                            self.warnings.append(f"用例记录无法解析：{cases_path}：{error}")
                            continue
                        run.records[record["case_id"]] = record
                self.runs[run.run_id] = run
                package = run.package
                if summary.get("incomplete"):
                    continue
                old = self.runs.get(self.latest.get(package))
                if old is None or (run.started, run.run_id) > (old.started, old.run_id):
                    self.latest[package] = run.run_id

    def _load_claims(self):
        if not self.root.claims.is_dir():
            return
        for path in sorted(self.root.claims.glob("*.json")):
            try:
                doc = json.loads(path.read_text(encoding="utf-8"))
            except ValueError as error:
                self.warnings.append(f"结论文件无法解析：{path}：{error}")
                continue
            for claim in doc.get("claims", []):
                self.claims.append((doc, claim))
                self.claims_by_id[claim.get("claim_id")] = claim

    def _load_knowledge(self):
        path = self.root.knowledge / "knowledge.json"
        if path.is_file():
            try:
                self.knowledge = json.loads(path.read_text(encoding="utf-8"))
            except ValueError as error:
                self.warnings.append(f"knowledge.json 无法解析：{error}")

    def _load_index(self):
        if self.root.index_path and Path(self.root.index_path).is_file():
            con = sqlite3.connect(f"file:{self.root.index_path}?mode=ro", uri=True)
            con.row_factory = sqlite3.Row
            self.index = con

    # -- helpers
    def latest_run(self, package):
        run_id = self.latest.get(package)
        return self.runs.get(run_id) if run_id else None

    def latest_records(self):
        for package in sorted(self.latest):
            run = self.runs[self.latest[package]]
            for case_id in sorted(run.records):
                yield package, run, run.records[case_id]

    def record(self, run_id, case_id):
        run = self.runs.get(run_id)
        if run is None:
            return None
        return run.records.get(case_id)


# ------------------------------------------------------------------- step helpers
def main_steps(record):
    return [s for s in record.get("steps", []) if s.get("phase") not in INFRA_PHASES]


def is_criterion(expected):
    """A non-null expectation of any kind (including the declaration level)."""
    return expected is not None


# Keys that can exclude a wrong *result*.  ``{}`` and ``{"errno": 0}`` only say
# "this statement must not raise", which is a declaration-level criterion and
# cannot prove anything about the produced value.
SUBSTANTIVE_KEYS = ("rows", "rows_count", "error_class", "diagnostic_codes", "warning_subset",
                    "fields", "field_type_codes", "affected", "warnings", "diagnostics_empty")


def has_substantive_criterion(expected):
    if not isinstance(expected, dict) or not expected:
        return False
    if any(key in expected for key in SUBSTANTIVE_KEYS):
        return True
    errno = expected.get("errno")
    return isinstance(errno, int) and errno != 0


def step_has_criterion(step):
    return not step.get("skipped") and is_criterion(step.get("expected"))


def step_has_substantive(step):
    return not step.get("skipped") and has_substantive_criterion(step.get("expected"))


def asserted_steps(record):
    """Steps the runner declared as asserted (falls back to non-null expected)."""
    steps = main_steps(record)
    declared = (record.get("verification") or {}).get("asserted_steps") or []
    picked = [steps[i - 1] for i in declared
              if isinstance(i, int) and 1 <= i <= len(steps)]
    if not picked:
        picked = [s for s in steps if step_has_criterion(s)]
    return picked


def rows_match(expected_rows, actual_rows):
    if actual_rows is None or len(expected_rows) != len(actual_rows):
        return False
    for exp_row, act_row in zip(expected_rows, actual_rows):
        if len(exp_row) != len(act_row):
            return False
        for exp_cell, act_cell in zip(exp_row, act_row):
            if isinstance(exp_cell, dict) and exp_cell.get("t") == "any":
                continue
            if exp_cell != act_cell:
                return False
    return True


DIAGNOSTIC_KEYS = ("warnings", "warning_subset", "diagnostic_codes", "diagnostics_empty")
DIAGNOSTIC_STATEMENT = re.compile(r"^\s*SHOW\s+(COUNT\s*\(\s*\*\s*\)\s+)?WARNINGS\b",
                                  re.IGNORECASE)


def diagnostics_state(step):
    """独立判断“这条语句的诊断证据是否有效”，与“诊断是否为空”分开。

    返回问题列表；空列表表示同一条语句的计数与明细都有效、且未被截断。
    """
    problems = []
    detail = step.get("diagnostics")
    count = step.get("diagnostics_count")
    error = step.get("diagnostics_error")
    if error:
        problems.append(f"诊断采集失败：{error}")
    if not isinstance(detail, list):
        problems.append("缺少诊断明细（diagnostics 不是列表）")
    if isinstance(count, bool) or not isinstance(count, int):
        problems.append("缺少有效的诊断计数（diagnostics_count 不是整数）")
    if step.get("diagnostics_source_unclear") or DIAGNOSTIC_STATEMENT.match(step.get("sql") or ""):
        problems.append("被测语句本身是诊断语句，无法确认诊断归属")
    if step.get("diagnostics_truncated"):
        kept = len(detail) if isinstance(detail, list) else 0
        problems.append(f"诊断明细被截断（保留 {kept} 条，计数 {count}）")
    if (isinstance(detail, list) and isinstance(count, int) and not isinstance(count, bool)
            and not step.get("diagnostics_truncated") and count != len(detail)):
        problems.append(f"诊断计数 {count} 与明细 {len(detail)} 条不一致")
    return problems


def result_problems(step, expected):
    """errno / error_class 之外的结果判据；返回问题列表（空表示全部成立）。"""
    problems = []
    if step.get("truncated") and set(expected) & {"rows", "rows_count"}:
        problems.append("结果集被截断")
    if step.get("diagnostics_error") and set(expected) & set(DIAGNOSTIC_KEYS):
        problems.append("诊断采集失败")
    if step.get("diagnostics_truncated") and set(expected) & set(DIAGNOSTIC_KEYS):
        problems.append("诊断明细被截断，不能支撑诊断判据")
    if "rows" in expected and not rows_match(expected["rows"], step.get("rows")):
        problems.append("回读行与预期不符")
    if "rows_count" in expected and len(step.get("rows") or []) != expected["rows_count"]:
        problems.append(f"行数 {len(step.get('rows') or [])} 与预期 {expected['rows_count']} 不符")
    if "fields" in expected:
        got = [f.get("name") for f in (step.get("fields") or [])]
        if got != expected["fields"]:
            problems.append(f"列名 {got} 与预期 {expected['fields']} 不符")
    if "field_type_codes" in expected:
        got = [f.get("type_code") for f in (step.get("fields") or [])]
        if got != expected["field_type_codes"]:
            problems.append(f"列类型码 {got} 与预期 {expected['field_type_codes']} 不符")
    if "affected" in expected and step.get("affected") != expected["affected"]:
        problems.append(f"影响行数 {step.get('affected')} 与预期 {expected['affected']} 不符")
    if "warnings" in expected:
        got = sorted(d[1] for d in step.get("diagnostics", []) if d[0] == "Warning")
        if got != sorted(expected["warnings"]):
            problems.append(f"警告 {got} 与预期 {sorted(expected['warnings'])} 不符"
                            "（warnings 只比较 Warning 级别）")
    if "diagnostic_codes" in expected:
        got = {d[1] for d in step.get("diagnostics", [])}
        if not set(expected["diagnostic_codes"]).issubset(got):
            problems.append(f"诊断码 {sorted(got)} 不含预期 {sorted(expected['diagnostic_codes'])}")
    if "warning_subset" in expected:
        got = {d[1] for d in step.get("diagnostics", []) if d[0] == "Warning"}
        if not set(expected["warning_subset"]).issubset(got):
            problems.append(f"警告 {sorted(got)} 不含预期子集 {sorted(expected['warning_subset'])}")
    if "diagnostics_empty" in expected:
        if expected.get("diagnostics_empty") is not True:
            problems.append("diagnostics_empty 只能写成 true")
        else:
            problems.extend(diagnostics_state(step))
            detail = step.get("diagnostics") if isinstance(step.get("diagnostics"), list) else []
            count = step.get("diagnostics_count")
            if not problems and (count != 0 or detail):
                problems.append("存在诊断：计数 {0}，明细 {1}".format(
                    count, [(d[0], d[1]) for d in detail][:8]))
    return problems


def recompute_predicates(step, expected):
    """只重算结果类判据（不含 errno / error_class）。

    返回 ``(ok, problems)``；``ok`` 为 None 表示该步骤没有可重算的判据。
    供 D14 独立重算分歧用例的目标步骤与状态校验步骤使用。
    """
    if not isinstance(expected, dict) or not expected:
        return None, []
    unknown = sorted(set(expected) - set(SUBSTANTIVE_KEYS) - {"errno", "error_class"})
    if unknown:
        return False, [f"未知判据键 {unknown}"]
    problems = result_problems(step, expected)
    return (not problems), problems


def recompute_step(step):
    """Independent re-computation of one step's expectation.

    Returns ``(ok, problems)``; ``ok`` is ``None`` when the step carries no
    criterion.  Mirrors lab/mysql8022/steps.py::judge but is written separately
    so that a bug in the runner cannot hide behind itself.
    """
    expected = step.get("expected")
    if not isinstance(expected, dict) or not expected:
        return None, []
    problems = []
    errno = step.get("errno")
    if "error_class" in expected:
        if ERROR_CLASSES is None:
            problems.append("error_class 无法核对（lab.mysql8022.steps 不可导入）")
        else:
            allowed = ERROR_CLASSES.get(expected["error_class"], set())
            if errno not in allowed:
                problems.append(f"errno={errno} 不属于预期类别 {expected['error_class']}"
                                f"（允许 {sorted(allowed)}）")
    else:
        want = expected.get("errno", 0)
        if errno != want:
            problems.append(f"errno={errno} 与预期 {want} 不符")
    problems.extend(result_problems(step, expected))
    return (not problems), problems


def finding(detector, kind, message, severity="violation", **ids):
    item = {
        "detector": detector,
        "category": CATEGORIES[detector],
        "kind": kind,
        "severity": severity,
        "message": message,
    }
    for key in ("package", "run_id", "case_id", "step_id", "claim_id", "doc"):
        value = ids.get(key)
        if value is not None:
            item[key] = value
    detail = ids.get("detail")
    if detail is not None:
        item["detail"] = detail
    return item


def short(value, size=160):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return text if len(text) <= size else text[:size] + "…"


# ------------------------------------------------------------------ evidence buckets
# tools/claim_publish/publish.py 的 steps/1 + use/1 契约：发布件的证据按用途分桶。
#   evidence            use=support（唯一能支撑 verified 的分桶）
#   observed_evidence   use=observe      preparation_evidence  use=prepare
#   recheck_evidence    use=recheck      skipped_evidence     任何用途被跳过的步骤
#   contrary_evidence   语义不变：use=support 未通过检查的记录 + use=contradict 的记录
# 被跳过的步骤一律只出现在 skipped_evidence，任何用途都不得当作“已执行成功”。
EVIDENCE_BUCKETS = ("evidence", "contrary_evidence", "observed_evidence",
                    "preparation_evidence", "recheck_evidence", "skipped_evidence")
SUPPORT_BUCKETS = ("evidence",)
BUCKET_USE = {"evidence": "support", "observed_evidence": "observe",
              "preparation_evidence": "prepare", "recheck_evidence": "recheck",
              "skipped_evidence": "skipped"}
USE_CONTRACT = "use/1"
CONTRADICTING_CASE_STATES = {"mismatch", "conflict"}


def ref_case_ids(ref):
    """一条证据引用指向的用例（单元素 case_ids 或 case_ids 列表）。"""
    ids = ref.get("case_ids") or ([ref["case_id"]] if ref.get("case_id") else [])
    return [case_id for case_id in ids if case_id]


def claim_refs(claim, buckets=EVIDENCE_BUCKETS):
    """遍历结论的全部证据分桶，产出 ``(bucket, ref, case_id)``。"""
    for bucket in buckets:
        for ref in claim.get(bucket) or []:
            if not isinstance(ref, dict):
                continue
            for case_id in ref_case_ids(ref):
                yield bucket, ref, case_id


def case_ids_of(claim, buckets=EVIDENCE_BUCKETS):
    """结论引用的 (ref, case_id)；默认覆盖发布器的全部证据分桶。

    只看支持证据的检测器（D1 / D4 / D15 的结论级判据）必须显式传
    ``buckets=SUPPORT_BUCKETS``：把观察、准备、回查、跳过、反证分桶算进
    “结论所依赖的用例”会放宽判据（例如“全部用例都没有判据”就不再成立）。
    """
    for _bucket, ref, case_id in claim_refs(claim, buckets):
        yield ref, case_id


def step_is_skipped(step):
    return bool(step.get("skipped")) or step.get("verdict") == "skipped"


def find_step(record, step_id):
    for step in record.get("steps", []) or []:
        if step.get("step_id") == step_id:
            return step
    return None


def claim_text(claim):
    parts = [claim.get("statement") or ""]
    parts.append(json.dumps(claim.get("conditions") or {}, ensure_ascii=False))
    parts.append(claim.get("criterion_note") or "")
    parts.append(claim.get("conflict_basis") or "")
    parts.append(json.dumps(claim.get("notes") or [], ensure_ascii=False))
    return "\n".join(parts)


def tokens_of(text):
    out = set()
    for token in ASCII_TOKEN.findall(text or ""):
        low = token.lower().strip(".-_")
        if len(low) >= 3 and low not in STOP_TOKENS:
            out.add(low)
    return out


def case_signature(record, plan_case):
    parts = [record.get("case_id", ""), record.get("scenario_id", ""), record.get("package", "")]
    parts.append(json.dumps(record.get("factors") or {}, ensure_ascii=False))
    parts.append(json.dumps(record.get("resolved") or {}, ensure_ascii=False))
    for binding in record.get("bindings", []) or []:
        parts.append(" ".join(str(binding.get(k) or "") for k in
                              ("alias", "entity_kind", "entity_ref", "decl", "role", "note")))
    if plan_case:
        parts.append(plan_case.get("notes") or "")
        for step in plan_case.get("steps", []):
            parts.append(step.get("sql") or "")
            parts.append(step.get("basis") or "")
    for step in record.get("steps", []):
        parts.append(step.get("sql") or "")
        parts.append(step.get("basis") or "")
    return "\n".join(parts)


def declares_rejection(step):
    expected = step.get("expected")
    if not isinstance(expected, dict):
        return False
    if expected.get("error_class"):
        return True
    errno = expected.get("errno")
    return isinstance(errno, int) and errno != 0


def observed_rejection(step):
    return bool(step.get("errno")) and step.get("error_kind") != "environment"


# ---------------------------------------------------------------------- detectors
def detect_no_independent_criterion(ctx):
    """D1 - as_expected without a criterion that can exclude a wrong result.

    Layered, per the audit ruling:

    violation  as_expected and every main step has a null expected, or the
               runner itself recorded verification.independent_criterion=false;
    violation  as_expected, assertion_scope=behavior, and *no asserted step*
               (define/write/read/observe alike) carries a substantive criterion
               - i.e. a preparation step succeeding is passed off as a result;
    warning    as_expected, assertion_scope=declaration, and the asserted steps
               only carry ``{}``.  This is a legitimate declaration-level check;
               what it may support is limited to "the declaration is accepted",
               which the publisher scope check and D4/D6 constrain;
    violation  (claim level) a verified claim whose referenced cases all have no
               non-null criterion at all, or whose behavior-scoped cases all
               lack a substantive criterion;
    warning    (claim level) a verified claim that cites such cases only in part.

    A behavior-scoped case whose write step only has ``{}`` but whose observation
    step asserts ``rows`` is NOT a violation: it does prove what it asserts.
    """
    out = []
    for package, run, record in ctx.latest_records():
        if record.get("terminal_state") != "as_expected":
            continue
        steps = main_steps(record)
        if not steps:
            continue
        verification = record.get("verification") or {}
        scope = verification.get("assertion_scope")
        plan_case = ctx.plans.get(record["case_id"], {})
        asserted = asserted_steps(record)
        substantive = [s for s in asserted if step_has_substantive(s)]
        non_null = [s for s in steps if s.get("expected") is not None]
        # 分歧用例的目标步骤声明本身就是独立判据（fix-03 任务 02）：
        # 它绑定了 step_id、phase、预期结果与允许错误号/可复算谓词。
        conflict = verification.get("conflict") or {}
        target_criterion = bool(conflict.get("target_declared")) and conflict.get("ok") is True
        ids = dict(package=package, run_id=run.run_id, case_id=record["case_id"])
        detail = {
            "expect": record.get("expect"),
            "assertion_scope": scope,
            "independent_criterion": verification.get("independent_criterion"),
            "asserted_steps": verification.get("asserted_steps"),
            "no_criterion_reason": plan_case.get("no_criterion_reason"),
            "step_ids": [s.get("step_id") for s in steps][:8],
            "step_expected": [short(s.get("expected"), 60) for s in steps][:8],
            "substantive_steps": [s.get("step_id") for s in substantive][:8],
            "conflict_target": short(conflict.get("declared"), 160) if conflict else None,
        }
        if not non_null and not target_criterion:
            out.append(finding(
                "D1", "all_expected_null",
                "终态 as_expected，但所有主步骤的 expected 均为 null（没有任何判据）",
                detail=detail, **ids))
            continue
        if verification.get("independent_criterion") is False and not target_criterion:
            out.append(finding(
                "D1", "verification_flag_false",
                "终态 as_expected，但执行器自己记录 verification.independent_criterion=false",
                detail=detail, **ids))
            continue
        if substantive or target_criterion:
            continue
        if scope == "behavior":
            out.append(finding(
                "D1", "behavior_scope_without_substantive_criterion",
                "终态 as_expected 且 assertion_scope=behavior，但所有被断言步骤的判据都只有空 {}"
                "（没有 rows / errno / error_class 等实质判据），用准备步骤成功冒充业务结果",
                detail=detail, **ids))
        elif scope == "declaration":
            out.append(finding(
                "D1", "declaration_scope_only_empty_criterion",
                "终态 as_expected 且 assertion_scope=declaration，被断言步骤只验证了“语句未报错”；"
                "这是合法的声明级验证，但结论只能写“声明被接受”",
                severity="warning", detail=detail, **ids))
        else:
            out.append(finding(
                "D1", "unknown_scope_without_substantive_criterion",
                f"终态 as_expected 且 assertion_scope={scope!r}，被断言步骤没有实质判据",
                severity="warning", detail=detail, **ids))

    # claim level
    for doc, claim in ctx.claims:
        if claim.get("status") != "verified":
            continue
        total = no_criterion = behavior_without = 0
        examples = {"no_criterion": [], "behavior_without_substantive": []}
        for ref, case_id in case_ids_of(claim, SUPPORT_BUCKETS):
            record = ctx.record(ref.get("run_id"), case_id)
            if record is None:
                continue
            total += 1
            steps = main_steps(record)
            verification = record.get("verification") or {}
            entry = {"run_id": ref.get("run_id"), "case_id": case_id}
            if not any(s.get("expected") is not None for s in steps):
                no_criterion += 1
                if len(examples["no_criterion"]) < 3:
                    examples["no_criterion"].append(entry)
            elif (verification.get("assertion_scope") == "behavior"
                  and not any(step_has_substantive(s) for s in asserted_steps(record))):
                behavior_without += 1
                if len(examples["behavior_without_substantive"]) < 3:
                    examples["behavior_without_substantive"].append(entry)
        if not total:
            continue
        ids = dict(claim_id=claim.get("claim_id"), package=claim.get("package"),
                   run_id=doc.get("run_id"))
        detail = {"cases": total, "no_criterion_cases": no_criterion,
                  "behavior_without_substantive_cases": behavior_without,
                  "examples": examples}
        if no_criterion == total:
            out.append(finding(
                "D1", "verified_claim_without_criterion_evidence",
                f"verified 结论引用的 {total} 个用例全部没有任何非 null 判据，结论没有可证伪的依据",
                detail=detail, **ids))
        elif behavior_without and (no_criterion + behavior_without) == total:
            out.append(finding(
                "D1", "verified_claim_behavior_without_substantive_criterion",
                f"verified 结论引用的 {total} 个用例全部缺少实质判据"
                f"（其中 {behavior_without} 个声明为 behavior 范围），结论超出了证据能证明的范围",
                detail=detail, **ids))
        elif no_criterion or behavior_without:
            out.append(finding(
                "D1", "verified_claim_partly_without_criterion",
                f"verified 结论引用的 {total} 个用例中有 {no_criterion + behavior_without} 个"
                "缺少判据（无判据或 behavior 范围无实质判据）",
                severity="warning", detail=detail, **ids))
    return out


def detect_wrong_result_marked_pass(ctx):
    """D2 - a step disagrees with its expectation but the case still passes."""
    out = []
    for package, run, record in ctx.latest_records():
        if record.get("terminal_state") != "as_expected":
            continue
        for index, step in enumerate(main_steps(record), 1):
            step_id = step.get("step_id") or f"{record['case_id']}.s{index:02d}"
            ids = dict(package=package, run_id=run.run_id, case_id=record["case_id"], step_id=step_id)
            if step.get("verdict") == "mismatch":
                out.append(finding(
                    "D2", "recorded_mismatch_but_pass",
                    "主步骤 verdict=mismatch，用例却记为 as_expected",
                    detail={"sql": short(step.get("sql"), 120), "checks": short(step.get("checks"), 240),
                            "errno": step.get("errno")}, **ids))
                continue
            ok, problems = recompute_step(step)
            if ok is False:
                out.append(finding(
                    "D2", "recomputed_mismatch_but_pass",
                    "独立重算该步骤的预期与实测不符，但步骤与用例都没有记为 mismatch",
                    detail={"sql": short(step.get("sql"), 120), "problems": problems,
                            "recorded_verdict": step.get("verdict"),
                            "expected": short(step.get("expected"), 200),
                            "rows": short(step.get("rows"), 200)}, **ids))
    return out


def detect_reject_wrong_stage(ctx):
    """D3 - expect=reject passed, but the rejection is not the declared one."""
    out = []
    for package, run, record in ctx.latest_records():
        if record.get("expect") != "reject" or record.get("terminal_state") != "as_expected":
            continue
        plan_case = ctx.plans.get(record["case_id"], {})
        steps = main_steps(record)
        verification = record.get("verification") or {}
        reject = verification.get("reject") or {}
        declared = plan_case.get("reject_step")
        if declared is None:
            candidates = [i for i, s in enumerate(steps, 1) if declares_rejection(s)]
            declared = candidates[-1] if candidates else None
        ids = dict(package=package, run_id=run.run_id, case_id=record["case_id"])
        errored = [i for i, s in enumerate(steps, 1) if s.get("errno")]
        skipped = [i for i, s in enumerate(steps, 1) if s.get("skipped")]
        if declared is None:
            out.append(finding(
                "D3", "reject_without_declared_target",
                "expect=reject 且 as_expected，但计划与证据都没有声明被拒绝的目标步骤与预期错误",
                detail={"errored_steps": errored, "recorded_target": reject.get("target_step")}, **ids))
            continue
        target = steps[declared - 1] if declared <= len(steps) else None
        if target is None:
            out.append(finding(
                "D3", "reject_target_out_of_range",
                f"声明的 reject 目标步骤 s{declared:02d} 不在主步骤范围内", **ids))
            continue
        target_id = target.get("step_id") or f"{record['case_id']}.s{declared:02d}"
        ids["step_id"] = target_id
        if not target.get("errno"):
            out.append(finding(
                "D3", "reject_error_at_other_step",
                f"声明的拒绝目标步骤 s{declared:02d} 没有报错，错误出现在步骤 {errored}",
                detail={"sql": short(target.get("sql"), 120), "errored_steps": errored,
                        "recorded_target": reject.get("target_step")}, **ids))
            continue
        earlier = [i for i in range(1, declared)
                   if steps[i - 1].get("errno") or steps[i - 1].get("skipped")]
        if earlier:
            out.append(finding(
                "D3", "reject_precondition_failed",
                f"目标步骤之前的步骤 {earlier} 已失败或被跳过，目标动作并未被验证",
                detail={"errored_steps": errored, "skipped_steps": skipped}, **ids))
        ok, problems = recompute_step(target)
        if ok is False:
            out.append(finding(
                "D3", "reject_wrong_errno",
                "目标步骤确实报错，但错误号不在声明的预期范围内",
                detail={"sql": short(target.get("sql"), 120), "problems": problems,
                        "recorded_reject": reject}, **ids))
        if reject and reject.get("ok") is not True:
            out.append(finding(
                "D3", "reject_verification_not_ok",
                "verification.reject.ok 不为 true，用例却记为 as_expected",
                detail={"recorded_reject": reject}, **ids))
        recorded_target = reject.get("target_step")
        if isinstance(recorded_target, str):
            match = re.search(r"\.s(\d+)$", recorded_target)
            recorded_target = int(match.group(1)) if match else None
        if recorded_target is not None and recorded_target != declared:
            out.append(finding(
                "D3", "reject_target_mismatch",
                f"执行器记录的目标步骤 {recorded_target} 与计划声明的 {declared} 不一致",
                detail={"recorded_reject": reject}, **ids))
    return out


def detect_constraint_not_enforced(ctx):
    """D4 - a claim asserts enforcement without any verified rejection."""
    out = []
    verb_re = re.compile("|".join(ENFORCE_PATTERNS))
    noun_re = re.compile("|".join(CONSTRAINT_NOUN_PATTERNS), re.IGNORECASE)
    accept_only = re.compile("|".join(ACCEPT_ONLY_PATTERNS))
    for doc, claim in ctx.claims:
        text = claim_text(claim)
        verbs = sorted({m.group(0) for m in verb_re.finditer(text)})
        nouns = sorted({m.group(0) for m in noun_re.finditer(text)})
        # “默认值生效”和“与手册冲突”不主张约束被执行。明确的拒绝措辞仍要核验。
        if not nouns:
            verbs = [v for v in verbs if v not in {"生效", "冲突"}]
        if not verbs and not nouns:
            continue
        total = rejections = declared = 0
        missing = []
        refs = {}
        for ref, case_id in case_ids_of(claim, SUPPORT_BUCKETS):
            refs.setdefault((ref.get("run_id"),case_id),set()).add(ref.get("step_id"))
        for (run_id,case_id), step_ids in refs.items():
            record = ctx.record(run_id, case_id)
            if record is None:
                missing.append(case_id)
                continue
            total += 1
            for step in main_steps(record):
                if None not in step_ids and step.get("step_id") not in step_ids:
                    continue
                if declares_rejection(step):
                    declared += 1
                if observed_rejection(step):
                    rejections += 1
        if not total:
            continue
        acceptance_only = bool(accept_only.search(text))
        detail = {"cases": total, "declared_rejection_steps": declared,
                  "observed_rejections": rejections,
                  "enforcement_words": verbs, "constraint_nouns": nouns,
                  "statement": short(claim.get("statement"), 200), "missing_cases": missing[:5]}
        ids = dict(claim_id=claim.get("claim_id"), package=claim.get("package"),
                   run_id=doc.get("run_id"))
        if verbs and not acceptance_only and rejections == 0:
            out.append(finding(
                "D4", "constraint_claim_without_rejection",
                f"结论声称约束/唯一性/外键/CHECK 生效（{verbs}），但引用的 {total} 个用例"
                "没有任何步骤验证“被拒绝”", detail=detail, **ids))
        elif verbs and acceptance_only and rejections == 0:
            out.append(finding(
                "D4", "constraint_claim_declared_acceptance_only",
                "结论同时声称拒绝行为与“仅验证声明”，但证据中没有任何被拒绝的步骤",
                severity="warning", detail=detail, **ids))
        elif nouns and rejections == 0:
            out.append(finding(
                "D4", "constraint_noun_without_rejection",
                f"结论提到 {nouns}，但引用的 {total} 个用例只验证了声明被接受，"
                "没有任何步骤验证“被拒绝”", severity="warning", detail=detail, **ids))
        elif declared and rejections == 0:
            out.append(finding(
                "D4", "declared_rejection_never_observed",
                "结论引用了声明“应被拒绝”的步骤，但没有任何步骤实际报错",
                severity="violation" if claim.get("status") == "verified" else "warning",
                detail=detail, **ids))
    return out


def trigger_steps(record):
    steps = main_steps(record)
    has_trigger = any(TRIGGER_SQL.search(s.get("sql") or "") for s in steps)
    return has_trigger, steps


def detect_trigger_value_wrong(ctx):
    """D5 - OLD/NEW read-back values disagree with the expectation silently."""
    out = []
    for package, run, record in ctx.latest_records():
        has_trigger, steps = trigger_steps(record)
        if not has_trigger:
            continue
        readbacks = [s for s in steps
                     if not TRIGGER_SQL.search(s.get("sql") or "")
                     and (NEW_OLD_SQL.search(s.get("sql") or "")
                          or USER_VAR_SQL.search(s.get("sql") or ""))]
        if not readbacks:
            continue
        for index, step in enumerate(steps, 1):
            if step not in readbacks:
                continue
            step_id = step.get("step_id") or f"{record['case_id']}.s{index:02d}"
            ids = dict(package=package, run_id=run.run_id, case_id=record["case_id"], step_id=step_id)
            ok, problems = recompute_step(step)
            if ok is False and (step.get("verdict") != "mismatch"
                                or record.get("terminal_state") == "as_expected"):
                out.append(finding(
                    "D5", "trigger_readback_mismatch_not_recorded",
                    "触发器读回的 OLD/NEW 值与预期不符，但没有记为 mismatch",
                    detail={"sql": short(step.get("sql"), 140), "problems": problems,
                            "recorded_verdict": step.get("verdict"),
                            "terminal_state": record.get("terminal_state"),
                            "expected": short(step.get("expected"), 200),
                            "rows": short(step.get("rows"), 200)}, **ids))
            elif ok is None and record.get("terminal_state") == "as_expected":
                out.append(finding(
                    "D5", "trigger_value_not_asserted",
                    "触发器用例记为 as_expected，但读回 OLD/NEW 的步骤没有任何判据",
                    severity="warning",
                    detail={"sql": short(step.get("sql"), 140),
                            "rows": short(step.get("rows"), 160)}, **ids))
            elif (ok is True and record.get("terminal_state") == "as_expected"
                  and NULLNESS_SQL.search(step.get("sql") or "")):
                out.append(finding(
                    "D5", "trigger_only_nullness_asserted",
                    "触发器用例只断言 OLD/NEW 是否为 NULL，没有断言具体值",
                    severity="warning",
                    detail={"sql": short(step.get("sql"), 140),
                            "expected": short(step.get("expected"), 160)}, **ids))
    return out


def context_slugs(ctx):
    slugs = set()
    for case in ctx.plans.values():
        slug = (case.get("scenario_id") or "").split(".")[-1]
        if slug.startswith("context-") or slug.startswith("ctx-"):
            slugs.add(slug)
    return slugs


def detect_unrelated_evidence(ctx):
    """D6 - a claim cites cases that have nothing to do with it.

    逐条引用检查覆盖发布器的全部证据分桶（evidence / contrary_evidence /
    observed_evidence / preparation_evidence / recheck_evidence / skipped_evidence）；
    “结论提到的上下文有没有被覆盖”仍只看支持证据，避免放宽判据。
    """
    out = []
    slugs = context_slugs(ctx)
    for doc, claim in ctx.claims:
        claim_id = claim.get("claim_id")
        package = claim.get("package")
        subject = tokens_of(claim_text(claim))
        conditions_text = json.dumps(list((claim.get("conditions") or {}).values()),
                                     ensure_ascii=False)
        condition_tokens = tokens_of(conditions_text)
        covered_slugs = set()
        for ref, case_id in case_ids_of(claim, SUPPORT_BUCKETS):
            record = ctx.record(ref.get("run_id"), case_id)
            if record is not None:
                covered_slugs.add((record.get("scenario_id") or "").split(".")[-1])
        text_low = claim_text(claim).lower()
        claimed_slugs = {slug for slug in slugs
                         if slug in text_low or slug.replace("-", " ") in text_low}
        for slug in sorted(claimed_slugs - covered_slugs):
            out.append(finding(
                "D6", "claim_context_not_covered",
                f"结论提到上下文 {slug}，但引用的用例都不属于该上下文",
                claim_id=claim_id, package=package, run_id=doc.get("run_id"),
                detail={"covered": sorted(covered_slugs)[:10]}))
        for bucket, ref, case_id in claim_refs(claim):
            ref_package = ref.get("package")
            if ref_package and package and ref_package != package:
                out.append(finding(
                    "D6", "evidence_package_mismatch",
                    f"证据条目声明的包 {ref_package} 与结论所属包 {package} 不一致",
                    claim_id=claim_id, package=package, run_id=ref.get("run_id"),
                    detail={"bucket": bucket}))
            record = ctx.record(ref.get("run_id"), case_id)
            if record is None:
                continue  # D7 reports the broken reference
            if record.get("package") != package:
                out.append(finding(
                    "D6", "evidence_case_package_mismatch",
                    f"引用的用例属于 {record.get('package')}，与结论所属包 {package} 不一致",
                    claim_id=claim_id, package=package, run_id=ref.get("run_id"),
                    case_id=case_id, detail={"bucket": bucket}))
                continue
            case_slug = (record.get("scenario_id") or "").split(".")[-1]
            if (case_slug.startswith("context-") or case_slug.startswith("ctx-")) \
                    and claimed_slugs and case_slug not in claimed_slugs:
                out.append(finding(
                    "D6", "evidence_context_mismatch",
                    f"结论只提到上下文 {sorted(claimed_slugs)}，却引用了 {case_slug} 的用例",
                    claim_id=claim_id, package=package, run_id=ref.get("run_id"), case_id=case_id,
                    detail={"scenario_id": record.get("scenario_id"),
                            "claimed_contexts": sorted(claimed_slugs), "bucket": bucket}))
                continue
            if len(condition_tokens) < 3:
                continue
            signature = tokens_of(case_signature(record, ctx.plans.get(case_id)))
            if not (subject & signature):
                out.append(finding(
                    "D6", "evidence_case_unrelated",
                    "引用的用例与结论条件没有任何共同主题词，证据与结论不相干",
                    claim_id=claim_id, package=package, run_id=ref.get("run_id"), case_id=case_id,
                    detail={"scenario_id": record.get("scenario_id"),
                            "condition_tokens": sorted(condition_tokens)[:12], "bucket": bucket}))
    return out


def detect_broken_evidence_ref(ctx):
    """D7 - claim references that do not exist in the sealed evidence.

    覆盖发布器的全部证据分桶（evidence / contrary_evidence / observed_evidence /
    preparation_evidence / recheck_evidence / skipped_evidence），并核对步骤级引用
    与封存记录是否一致：

    * run_id / case_id / step_id 必须存在；
    * 引用里写明的 phase / terminal_state / verdict / sql / expected / 实际错误号
      必须与封存记录一致（引用元数据与记录矛盾）；
    * 执行状态必须与分桶一致：被跳过的步骤只能出现在 skipped_evidence，
      其它分桶引用已执行的步骤；use/1 发布件的 use 必须与所在分桶相符。
    """
    out = []
    for doc, claim in ctx.claims:
        claim_id = claim.get("claim_id")
        package = claim.get("package")
        doc_run = doc.get("run_id")
        if doc_run and doc_run not in ctx.runs:
            out.append(finding(
                "D7", "claim_run_missing",
                f"结论文件声明的 run_id {doc_run} 在封存证据中不存在",
                claim_id=claim_id, package=package, run_id=doc_run))
        refs = claim.get("evidence", [])
        if not refs and claim.get("status") == "verified":
            out.append(finding(
                "D7", "verified_claim_without_evidence",
                "verified 结论没有任何证据引用", claim_id=claim_id, package=package))
        use_contract = claim.get("evidence_use_contract") == USE_CONTRACT
        for bucket in EVIDENCE_BUCKETS:
            for ref in claim.get(bucket) or []:
                if not isinstance(ref, dict):
                    continue
                run_id = ref.get("run_id")
                if run_id not in ctx.runs:
                    out.append(finding(
                        "D7", "evidence_run_missing",
                        f"证据引用的 run_id {run_id} 在封存证据中不存在",
                        claim_id=claim_id, package=package, run_id=run_id,
                        detail={"bucket": bucket, "case_count": len(ref_case_ids(ref))}))
                    continue
                run = ctx.runs[run_id]
                declared_count = ref.get("case_count")
                case_ids = ref_case_ids(ref)
                if declared_count is not None and declared_count != len(case_ids):
                    out.append(finding(
                        "D7", "evidence_case_count_mismatch",
                        f"证据条目声明 case_count={declared_count}，实际列出 {len(case_ids)} 个用例",
                        claim_id=claim_id, package=package, run_id=run_id,
                        detail={"bucket": bucket}))
                if not case_ids:
                    out.append(finding(
                        "D7", "evidence_without_case",
                        f"证据条目没有列出任何用例（分桶 {bucket}）",
                        claim_id=claim_id, package=package, run_id=run_id,
                        detail={"bucket": bucket}))
                states = Counter()
                single = len(case_ids) == 1
                step_checked = not ref.get("step_id")
                for case_id in case_ids:
                    record = run.records.get(case_id)
                    if record is None:
                        out.append(finding(
                            "D7", "evidence_case_missing",
                            f"证据引用的用例 {case_id} 在运行 {run_id} 中不存在",
                            claim_id=claim_id, package=package, run_id=run_id, case_id=case_id,
                            detail={"bucket": bucket}))
                        continue
                    states[record.get("terminal_state")] += 1
                    # 步骤级引用（step_id）逐条直接校验；一条引用列多个用例时，步骤必须
                    # 归属其中之一。旧式的 step_ids / 结论级 step_ids 列表只校验归属本用例的步骤。
                    step_ids = []
                    if ref.get("step_id") and (single or ref.get("case_id") == case_id
                                               or ref["step_id"].startswith(case_id)):
                        step_ids.append(ref["step_id"])
                        step_checked = True
                    step_ids += [s for s in (ref.get("step_ids") or []) if s.startswith(case_id)]
                    if not step_ids:
                        step_ids = [s for s in (claim.get("step_ids") or []) if s.startswith(case_id)]
                    for step_id in step_ids:
                        step = find_step(record, step_id)
                        if step is None:
                            out.append(finding(
                                "D7", "evidence_step_missing",
                                f"证据引用的步骤 {step_id} 在用例 {case_id} 中不存在",
                                claim_id=claim_id, package=package, run_id=run_id,
                                case_id=case_id, step_id=step_id, detail={"bucket": bucket}))
                            continue
                        out.extend(_step_ref_problems(ctx, claim, bucket, ref, record, step,
                                                      use_contract))
                if not step_checked and case_ids:
                    out.append(finding(
                        "D7", "evidence_step_missing",
                        f"证据引用的步骤 {ref.get('step_id')} 不属于该条目列出的任何用例",
                        claim_id=claim_id, package=package, run_id=run_id,
                        step_id=ref.get("step_id"), detail={"bucket": bucket}))
                declared_states = ref.get("terminal_states")
                if declared_states and sorted(declared_states) != sorted(states):
                    out.append(finding(
                        "D7", "evidence_states_mismatch",
                        f"证据条目声明的终态 {declared_states} 与记录实际终态 {dict(states)} 不一致",
                        claim_id=claim_id, package=package, run_id=run_id,
                        detail={"bucket": bucket}))
    return out


def _step_ref_problems(ctx, claim, bucket, ref, record, step, use_contract):
    """步骤级引用与封存记录的一致性（D7 的记录对照部分）。"""
    out = []
    claim_id = claim.get("claim_id")
    package = claim.get("package")
    run_id = ref.get("run_id")
    case_id = record.get("case_id")
    step_id = step.get("step_id")
    ids = dict(claim_id=claim_id, package=package, run_id=run_id, case_id=case_id, step_id=step_id)

    # 1) 引用里写明的元数据必须与封存记录一致
    mismatches = []
    if ref.get("phase") is not None and ref.get("phase") != step.get("phase"):
        mismatches.append({"field": "phase", "ref": ref.get("phase"), "record": step.get("phase")})
    if ref.get("verdict") is not None and ref.get("verdict") != step.get("verdict"):
        mismatches.append({"field": "verdict", "ref": ref.get("verdict"),
                           "record": step.get("verdict")})
    if ref.get("sql") is not None and ref.get("sql") != step.get("sql"):
        mismatches.append({"field": "sql", "ref": short(ref.get("sql"), 80),
                           "record": short(step.get("sql"), 80)})
    if ref.get("expected") is not None and ref.get("expected") != step.get("expected"):
        mismatches.append({"field": "expected", "ref": short(ref.get("expected"), 80),
                           "record": short(step.get("expected"), 80)})
    if ref.get("terminal_state") is not None \
            and ref.get("terminal_state") != record.get("terminal_state"):
        mismatches.append({"field": "terminal_state", "ref": ref.get("terminal_state"),
                           "record": record.get("terminal_state")})
    actual = ref.get("actual")
    if isinstance(actual, dict) and "errno" in actual and actual.get("errno") != step.get("errno"):
        mismatches.append({"field": "actual.errno", "ref": actual.get("errno"),
                           "record": step.get("errno")})
    if mismatches:
        out.append(finding(
            "D7", "evidence_step_metadata_mismatch",
            f"证据引用写明的 {', '.join(m['field'] for m in mismatches)} 与封存记录不一致"
            f"（分桶 {bucket}）",
            detail={"bucket": bucket, "mismatches": mismatches[:5]}, **ids))

    # 2) 执行状态必须与分桶一致：未执行的步骤不得被当作已执行引用
    skipped = step_is_skipped(step)
    declared_executed = ref.get("executed")
    if bucket == "skipped_evidence":
        if not skipped:
            out.append(finding(
                "D7", "evidence_step_execution_mismatch",
                f"步骤 {step_id} 记入 skipped_evidence，但封存记录显示它已执行；"
                "不得把已执行的步骤声明为“未执行”",
                detail={"bucket": bucket, "record_skipped": False,
                        "skip_reason": ref.get("skip_reason")}, **ids))
        if declared_executed is True or ref.get("skipped") is False:
            out.append(finding(
                "D7", "evidence_step_execution_mismatch",
                f"步骤 {step_id} 记入 skipped_evidence，但引用自身声明 executed={declared_executed}"
                f" / skipped={ref.get('skipped')}，自相矛盾",
                detail={"bucket": bucket, "executed": declared_executed,
                        "skipped": ref.get("skipped")}, **ids))
        if not ref.get("skip_reason") and not step.get("skip_reason"):
            out.append(finding(
                "D7", "skipped_evidence_without_reason",
                f"步骤 {step_id} 被跳过却没有 skip_reason，无法解释为什么没有执行结果",
                severity="warning", detail={"bucket": bucket}, **ids))
    elif skipped:
        out.append(finding(
            "D7", "evidence_step_execution_mismatch",
            f"步骤 {step_id} 在运行中被跳过（未执行），却出现在 {bucket} 分桶里；"
            "任何用途的 skipped 步骤都不得当作已执行成功",
            detail={"bucket": bucket, "record_skipped": True,
                    "skip_reason": step.get("skip_reason")}, **ids))
    elif declared_executed is False or ref.get("skipped") is True:
        out.append(finding(
            "D7", "evidence_step_execution_mismatch",
            f"步骤 {step_id} 在 {bucket} 分桶里声明为未执行，但封存记录显示它已执行",
            detail={"bucket": bucket, "executed": declared_executed,
                    "skipped": ref.get("skipped")}, **ids))

    # 3) use/1 发布件：用途必须与所在分桶相符（contrary_evidence 是混合分桶，不校验）
    if use_contract and bucket in BUCKET_USE:
        use = ref.get("use")
        if use is not None and use != BUCKET_USE[bucket]:
            out.append(finding(
                "D7", "evidence_use_bucket_mismatch",
                f"步骤 {step_id} 在 {bucket} 分桶里却声明 use={use}，"
                f"该分桶只接受 use={BUCKET_USE[bucket]}",
                detail={"bucket": bucket, "use": use,
                        "expected_use": BUCKET_USE[bucket]}, **ids))
    return out


def detect_foreign_version(ctx):
    """D8 - records from another MySQL version inside 8.0.22 knowledge."""
    out = []
    for run in ctx.runs.values():
        server = (run.environment.get("server") or {})
        build = (run.environment.get("build") or {})
        if run.environment.get("target") != TARGET or server.get("VERSION()") != TARGET:
            out.append(finding(
                "D8", "run_version_mismatch",
                f"证据运行的目标/服务器版本不是 {TARGET}",
                package=run.package, run_id=run.run_id,
                detail={"target": run.environment.get("target"), "version": server.get("VERSION()")}))
        if build.get("mysqld_sha256") != EXPECTED_SHA256:
            out.append(finding(
                "D8", "run_build_mismatch",
                "证据运行的 mysqld_sha256 与 8.0.22 构建不一致",
                package=run.package, run_id=run.run_id,
                detail={"mysqld_sha256": build.get("mysqld_sha256")}))
    for doc, claim in ctx.claims:
        claim_id = claim.get("claim_id")
        package = claim.get("package")
        if doc.get("target") and doc.get("target") != TARGET:
            out.append(finding(
                "D8", "claim_document_target_mismatch",
                f"结论文件 target={doc.get('target')} 不是 {TARGET}",
                claim_id=claim_id, package=package))
        scope = claim.get("scope") or {}
        if scope:
            if scope.get("target") != TARGET or scope.get("version") != TARGET:
                out.append(finding(
                    "D8", "claim_scope_version_mismatch",
                    f"结论 scope 的 target/version 不是 {TARGET}",
                    claim_id=claim_id, package=package,
                    detail={"target": scope.get("target"), "version": scope.get("version")}))
            if scope.get("mysqld_sha256") != EXPECTED_SHA256:
                out.append(finding(
                    "D8", "claim_scope_build_mismatch",
                    "结论 scope 的 mysqld_sha256 与 8.0.22 构建不一致",
                    claim_id=claim_id, package=package,
                    detail={"mysqld_sha256": scope.get("mysqld_sha256")}))
        for ref in claim.get("evidence", []):
            blob = json.dumps(ref, ensure_ascii=False)
            if "8.0.45" in blob or "mysql-8.0.45" in blob:
                out.append(finding(
                    "D8", "foreign_snapshot_referenced",
                    "结论的证据引用指向 8.0.45 历史快照",
                    claim_id=claim_id, package=package, run_id=ref.get("run_id"),
                    detail={"ref": short(blob, 200)}))
            elif ref.get("run_id") in ctx.runs and ctx.runs[ref["run_id"]].directory.is_relative_to(
                    ctx.root.foreign_evidence if ctx.root.foreign_evidence.exists() else ctx.root.evidence):
                pass
        if claim.get("status") == "verified" and "8.0.45" in json.dumps(
                {k: claim.get(k) for k in ("statement", "conditions")}, ensure_ascii=False):
            out.append(finding(
                "D8", "verified_claim_mentions_foreign_version",
                "verified 结论的表述或条件引用了 8.0.45",
                severity="warning", claim_id=claim_id, package=package))
    return out


def parse_md_table(text):
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(set(c) <= {"-", ":"} and c for c in cells):
            continue
        rows.append(cells)
    return rows


def detect_doc_mismatch(ctx):
    """D9 - rendered knowledge documents disagree with claims and evidence."""
    out = []
    knowledge = ctx.knowledge
    if knowledge is None:
        out.append(finding("D9", "knowledge_json_missing",
                           "knowledge/8022/knowledge.json 不存在或无法解析"))
    else:
        if knowledge.get("target") != TARGET:
            out.append(finding("D9", "knowledge_target_mismatch",
                               f"knowledge.json 的 target={knowledge.get('target')} 不是 {TARGET}"))
        doc_claims = {c.get("claim_id"): c for c in knowledge.get("claims", [])}
        for claim_id, claim in ctx.claims_by_id.items():
            rendered = doc_claims.get(claim_id)
            if rendered is None:
                out.append(finding("D9", "claim_missing_in_knowledge",
                                   "结论未出现在 knowledge.json", claim_id=claim_id,
                                   package=claim.get("package")))
                continue
            for field_name in ("status", "statement", "package"):
                if rendered.get(field_name) != claim.get(field_name):
                    out.append(finding(
                        "D9", f"claim_{field_name}_mismatch",
                        f"knowledge.json 的 {field_name} 与 claims/8022 不一致",
                        claim_id=claim_id, package=claim.get("package"),
                        detail={"knowledge": short(rendered.get(field_name), 120),
                                "claims": short(claim.get(field_name), 120)}))
            if rendered.get("conditions") != claim.get("conditions"):
                out.append(finding("D9", "claim_conditions_mismatch",
                                   "knowledge.json 的 conditions 与 claims/8022 不一致",
                                   claim_id=claim_id, package=claim.get("package")))
        for claim_id in doc_claims:
            if claim_id not in ctx.claims_by_id:
                out.append(finding("D9", "claim_only_in_knowledge",
                                   "knowledge.json 中的结论在 claims/8022 中不存在",
                                   claim_id=claim_id))

        themes = {t.get("package"): t for t in knowledge.get("themes", [])}
        for package, plan in sorted(ctx.plan_packages.items()):
            theme = themes.get(package)
            if theme is None:
                out.append(finding("D9", "theme_missing_in_knowledge",
                                   "主题未出现在 knowledge.json", package=package))
                continue
            planned = len(plan.get("cases", []))
            if theme.get("cases") != planned:
                out.append(finding("D9", "theme_case_count_mismatch",
                                   f"knowledge.json 记录 {theme.get('cases')} 例，计划有 {planned} 例",
                                   package=package))
            run = ctx.latest_run(package)
            states = Counter(r.get("terminal_state") for r in (run.records.values() if run else []))
            if theme.get("terminal_states") != dict(states):
                out.append(finding(
                    "D9", "theme_terminal_states_mismatch",
                    "knowledge.json 的终态统计与最新封存运行不一致", package=package,
                    detail={"knowledge": theme.get("terminal_states"), "evidence": dict(states)}))
            disk_runs = sorted(r.run_id for r in ctx.runs.values() if r.package == package)
            if sorted(theme.get("runs", [])) != disk_runs:
                out.append(finding(
                    "D9", "theme_runs_mismatch", "knowledge.json 的运行清单与封存证据不一致",
                    package=package,
                    detail={"knowledge": theme.get("runs"), "evidence": disk_runs}))
        for package in themes:
            if package not in ctx.plan_packages:
                out.append(finding("D9", "theme_without_plan",
                                   "knowledge.json 中的主题没有对应计划", package=package))

        gaps = {(g.get("package"), g.get("case_id")): g.get("terminal_state")
                for g in knowledge.get("gaps", [])}
        expected_gaps = {}
        for package, run, record in ctx.latest_records():
            if record.get("terminal_state") != "as_expected":
                expected_gaps[(package, record["case_id"])] = record.get("terminal_state")
        for key, state in sorted(expected_gaps.items()):
            if key not in gaps:
                out.append(finding("D9", "gap_missing_in_knowledge",
                                   "最新运行中未达 as_expected 的用例未出现在 knowledge.json 的 gaps",
                                   package=key[0], case_id=key[1], run_id=ctx.latest.get(key[0])))
            elif gaps[key] != state:
                out.append(finding("D9", "gap_state_mismatch",
                                   "knowledge.json gaps 的终态与最新运行不一致",
                                   package=key[0], case_id=key[1],
                                   detail={"knowledge": gaps[key], "evidence": state}))
        for key in sorted(gaps):
            if key not in expected_gaps:
                out.append(finding("D9", "gap_only_in_knowledge",
                                   "knowledge.json gaps 中的用例在最新运行中已是 as_expected 或不存在",
                                   package=key[0], case_id=key[1]))

    claims_md = ctx.root.knowledge / "claims.md"
    if claims_md.is_file():
        claims_md_text = claims_md.read_text(encoding="utf-8")
        rows = parse_md_table(claims_md_text)
        seen = {}
        for cells in rows[1:]:
            if len(cells) < 6:
                continue
            # fix-04 A05：claims.md 新增「已被替代的历史解释」小节，其表头不是结论行
            if not cells[0].startswith("clm."):
                continue
            claim_id, package, status, statement, refs, run_id = cells[:6]
            seen[claim_id] = (package, status, statement, refs, run_id.strip("`"))
            claim = ctx.claims_by_id.get(claim_id)
            if claim is None:
                out.append(finding("D9", "claims_md_unknown_claim",
                                   "claims.md 中的结论在 claims/8022 中不存在", claim_id=claim_id))
                continue
            if status != claim.get("status"):
                out.append(finding("D9", "claims_md_status_mismatch",
                                   f"claims.md 标注 {status}，claims/8022 为 {claim.get('status')}",
                                   claim_id=claim_id, package=claim.get("package")))
        # fix-04 A05：被替代的历史解释不进默认表，必须出现在「已被替代」小节里
        historical_text = (claims_md_text.split("## 已被替代的历史解释", 1)[-1]
                           if "## 已被替代的历史解释" in claims_md_text else "")
        for claim_id in ctx.claims_by_id:
            if claim_id not in seen and ctx.claims_by_id[claim_id].get("superseded_by"):
                if claim_id in historical_text:
                    continue
                out.append(finding(
                    "D9", "superseded_claim_missing_in_history_section",
                    "被替代的历史结论既不在默认表、也不在「已被替代的历史解释」小节",
                    claim_id=claim_id, package=ctx.claims_by_id[claim_id].get("package")))
                continue
            if claim_id not in seen:
                out.append(finding("D9", "claims_md_missing_claim",
                                   "结论未出现在 claims.md", claim_id=claim_id,
                                   package=ctx.claims_by_id[claim_id].get("package")))

    gaps_md = ctx.root.knowledge / "gaps.md"
    if gaps_md.is_file():
        text = gaps_md.read_text(encoding="utf-8")
        case_section = text.split("## 用例", 1)[-1].split("## 结论", 1)[0] if "## 用例" in text else ""
        listed = {(c[0], c[1]) for c in parse_md_table(case_section)[1:] if len(c) >= 3}
        expected = {(package, record["case_id"]) for package, run, record in ctx.latest_records()
                    if record.get("terminal_state") != "as_expected"}
        for key in sorted(expected - listed):
            out.append(finding("D9", "gaps_md_missing_case",
                               "最新运行中未达 as_expected 的用例未出现在 gaps.md",
                               package=key[0], case_id=key[1]))
        for key in sorted(listed - expected):
            out.append(finding("D9", "gaps_md_extra_case",
                               "gaps.md 列出的用例在最新运行中已是 as_expected 或不存在",
                               package=key[0], case_id=key[1]))

    index_md = ctx.root.knowledge / "INDEX.md"
    planned_total = sum(len(p.get("cases", [])) for p in ctx.plan_packages.values())
    state_totals = Counter()
    for package, run, record in ctx.latest_records():
        state_totals[record.get("terminal_state")] += 1
    if index_md.is_file():
        text = index_md.read_text(encoding="utf-8")
        match = re.search(r"主题\s*(\d+)\s*个，用例\s*(\d+)\s*个，终态\s*(\{.*?\})", text)
        if not match:
            out.append(finding("D9", "index_summary_unreadable",
                               "INDEX.md 的覆盖概览行无法解析"))
        else:
            themes_n, cases_n, states_raw = int(match.group(1)), int(match.group(2)), match.group(3)
            if themes_n != len(ctx.plan_packages):
                out.append(finding("D9", "index_theme_count_mismatch",
                                   f"INDEX.md 写 {themes_n} 个主题，计划有 {len(ctx.plan_packages)} 个"))
            if cases_n != planned_total:
                out.append(finding("D9", "index_case_count_mismatch",
                                   f"INDEX.md 写 {cases_n} 个用例，计划有 {planned_total} 个"))
            try:
                states_doc = json.loads(states_raw)
            except ValueError:
                states_doc = None
            if states_doc != dict(state_totals):
                out.append(finding("D9", "index_states_mismatch",
                                   "INDEX.md 的终态统计与最新封存运行不一致",
                                   detail={"index": states_raw, "evidence": dict(state_totals)}))
    else:
        out.append(finding("D9", "index_md_missing", "knowledge/8022/INDEX.md 不存在"))

    for package in sorted(ctx.plan_packages):
        path = ctx.root.knowledge / f"{package}.md"
        if not path.is_file():
            out.append(finding("D9", "theme_doc_missing",
                               f"缺少主题知识文档 knowledge/8022/{package}.md", package=package))
            continue
        text = path.read_text(encoding="utf-8")
        sections = {
            "verified": text.split("## 3.", 1)[-1].split("## 4.", 1)[0] if "## 3." in text else "",
            "observed": text.split("## 4.", 1)[-1].split("## 5.", 1)[0] if "## 4." in text else "",
            "conflict": text.split("## 5.", 1)[-1].split("## 6.", 1)[0] if "## 5." in text else "",
        }
        for status, section in sections.items():
            listed = set(re.findall(r"\|\s*(clm\.[A-Za-z0-9_.\-]+)\s*\|", section))
            expected = {cid for cid, claim in ctx.claims_by_id.items()
                        if claim.get("package") == package and claim.get("status") == status}
            for claim_id in sorted(expected - listed):
                out.append(finding("D9", "theme_doc_missing_claim",
                                   f"主题文档的 {status} 小节缺少结论", package=package,
                                   claim_id=claim_id))
            for claim_id in sorted(listed - expected):
                out.append(finding("D9", "theme_doc_wrong_section",
                                   f"结论出现在主题文档的 {status} 小节，但实际状态不是 {status}",
                                   package=package, claim_id=claim_id))
        for cells in parse_md_table(text):
            if len(cells) >= 6 and cells[0].startswith("context-"):
                scenario_id = f"scn.{package}.{cells[0]}"
                run = ctx.latest_run(package)
                states = {r.get("terminal_state") for r in (run.records.values() if run else [])
                          if r.get("scenario_id") == scenario_id}
                if states and cells[3] not in states:
                    out.append(finding(
                        "D9", "theme_doc_context_state_mismatch",
                        f"主题文档写该上下文实测终态为 {cells[3]}，最新运行为 {sorted(states)}",
                        package=package, detail={"scenario_id": scenario_id}))

    readme = ctx.root.readme
    if readme.is_file():
        text = readme.read_text(encoding="utf-8")
        match = re.search(r"当前覆盖：(\d+)\s*个主题、(\d+)\s*个用例、(\d+)\s*次封存运行、(\d+)\s*条结论", text)
        if match:
            themes_n, cases_n, runs_n, claims_n = (int(g) for g in match.groups())
            if themes_n != len(ctx.plan_packages):
                out.append(finding("D9", "readme_theme_count_mismatch",
                                   f"README.md 写 {themes_n} 个主题，计划有 {len(ctx.plan_packages)} 个"))
            if cases_n != planned_total:
                out.append(finding("D9", "readme_case_count_mismatch",
                                   f"README.md 写 {cases_n} 个用例，计划有 {planned_total} 个"))
            if runs_n != len(ctx.runs):
                out.append(finding("D9", "readme_run_count_mismatch",
                                   f"README.md 写 {runs_n} 次封存运行，封存证据有 {len(ctx.runs)} 个"))
            if claims_n != len(ctx.claims_by_id):
                out.append(finding("D9", "readme_claim_count_mismatch",
                                   f"README.md 写 {claims_n} 条结论，claims/8022 有 {len(ctx.claims_by_id)} 条"))
        doc_match = re.search(r"主题知识文档\s*(\d+)\s*篇", text)
        if doc_match:
            have = len(list(ctx.root.knowledge.glob("*.md"))) - 5  # 汇总表与 INDEX
            if int(doc_match.group(1)) != len(ctx.plan_packages):
                out.append(finding("D9", "readme_theme_doc_count_mismatch",
                                   f"README.md 写 {doc_match.group(1)} 篇主题文档，计划有 "
                                   f"{len(ctx.plan_packages)} 个主题（现有主题文档 {have} 篇）"))
    for path in sorted(ctx.root.docs.glob("*.md")) if ctx.root.docs.is_dir() else []:
        text = path.read_text(encoding="utf-8")
        for claim_id, status in re.findall(r"(clm\.[A-Za-z0-9_.\-]+)[^\n]{0,40}?\b(verified|observed|conflict)\b",
                                           text):
            claim = ctx.claims_by_id.get(claim_id)
            if claim and claim.get("status") != status:
                out.append(finding(
                    "D9", "docs_claim_status_mismatch",
                    f"docs/{path.name} 写 {claim_id} 为 {status}，claims/8022 为 {claim.get('status')}",
                    claim_id=claim_id, doc=f"docs/{path.name}"))
    return out


def detect_stale_evidence(ctx):
    """D10 - a claim cites a run that the latest run has superseded.

    覆盖发布器的全部证据分桶：观察 / 准备 / 回查 / 跳过 / 反证分桶同样不得引用
    已被取代的运行。
    """
    out = []
    for doc, claim in ctx.claims:
        claim_id = claim.get("claim_id")
        for bucket in EVIDENCE_BUCKETS:
            for ref in claim.get(bucket) or []:
                if not isinstance(ref, dict):
                    continue
                run_id = ref.get("run_id")
                package = ref.get("package") or claim.get("package")
                latest_id = ctx.latest.get(package)
                if not run_id or not latest_id or run_id == latest_id:
                    continue
                latest_run = ctx.runs.get(latest_id)
                cited_run = ctx.runs.get(run_id)
                if latest_run is None or cited_run is None:
                    continue
                changed = []
                vanished = []
                for case_id in ref_case_ids(ref):
                    old = cited_run.records.get(case_id)
                    new = latest_run.records.get(case_id)
                    if old is None:
                        continue
                    if new is None:
                        vanished.append(case_id)
                    elif old.get("terminal_state") != new.get("terminal_state"):
                        changed.append({"case_id": case_id, "cited": old.get("terminal_state"),
                                        "latest": new.get("terminal_state")})
                if changed or vanished:
                    out.append(finding(
                        "D10", "cited_run_superseded_with_different_state",
                        f"结论引用的是已被取代的运行 {run_id}，其中 {len(changed)} 个用例的终态在最新运行中已改变",
                        claim_id=claim_id, package=package, run_id=run_id,
                        detail={"bucket": bucket, "latest_run_id": latest_id,
                                "changed": changed[:8], "vanished": vanished[:8],
                                "changed_count": len(changed)}))
                else:
                    out.append(finding(
                        "D10", "cited_run_superseded",
                        f"结论引用的是已被取代的运行 {run_id}（最新为 {latest_id}）",
                        severity="warning", claim_id=claim_id, package=package, run_id=run_id,
                        detail={"bucket": bucket}))
    return out


def detect_index_drift(ctx):
    """D11 - the SQLite index disagrees with the files it indexes."""
    out = []
    if ctx.index is None:
        out.append(finding("D11", "index_missing",
                           f"索引 {ctx.root.index_path} 不存在，模型检索不到最新证据"))
        return out
    con = ctx.index
    target = con.execute("SELECT value FROM meta WHERE key='target'").fetchone()
    if not target or target[0] != TARGET:
        out.append(finding("D11", "index_target_mismatch",
                           f"索引 meta.target={target[0] if target else None} 不是 {TARGET}"))
    index_runs = {r["run_id"]: dict(r) for r in con.execute("SELECT * FROM runs")}
    for run_id in sorted(set(ctx.runs) - set(index_runs)):
        out.append(finding("D11", "run_missing_in_index",
                           "封存运行未进入索引", package=ctx.runs[run_id].package, run_id=run_id))
    for run_id in sorted(set(index_runs) - set(ctx.runs)):
        out.append(finding("D11", "run_only_in_index",
                           "索引中的运行在封存证据中不存在", package=index_runs[run_id].get("package"),
                           run_id=run_id))
    for run_id, row in index_runs.items():
        if row.get("version") != TARGET or row.get("build_sha256") != EXPECTED_SHA256:
            out.append(finding("D11", "index_run_version_mismatch",
                               "索引记录的运行版本或构建与 8.0.22 不一致", run_id=run_id,
                               package=row.get("package"),
                               detail={"version": row.get("version"), "sha256": row.get("build_sha256")}))
    latest_rows = {r["package"]: r["run_id"]
                   for r in con.execute("SELECT package, run_id FROM runs WHERE is_latest=1")}
    for package, run_id in sorted(ctx.latest.items()):
        if latest_rows.get(package) != run_id:
            out.append(finding(
                "D11", "index_latest_run_mismatch",
                f"索引把 {latest_rows.get(package)} 当作最新运行，封存证据的最新运行是 {run_id}",
                package=package, run_id=run_id))
    index_cases = {r[0] for r in con.execute("SELECT case_id FROM cases")}
    planned = set(ctx.plans)
    for case_id in sorted(planned - index_cases):
        out.append(finding("D11", "case_missing_in_index",
                           "计划内的用例未进入索引", package=ctx.plans[case_id].get("package"),
                           case_id=case_id))
    for case_id in sorted(index_cases - planned):
        out.append(finding("D11", "case_only_in_index",
                           "索引中的用例不在任何计划内", case_id=case_id))
    index_claims = {r[0] for r in con.execute("SELECT claim_id FROM claims")}
    for claim_id in sorted(set(ctx.claims_by_id) - index_claims):
        out.append(finding("D11", "claim_missing_in_index", "结论未进入索引", claim_id=claim_id))
    for claim_id in sorted(index_claims - set(ctx.claims_by_id)):
        out.append(finding("D11", "claim_only_in_index", "索引中的结论不在 claims/8022 中", claim_id=claim_id))
    for row in con.execute("SELECT package, terminal_state, COUNT(*) n FROM v_results "
                           "GROUP BY package, terminal_state"):
        run = ctx.latest_run(row["package"])
        if run is None:
            continue
        actual = Counter(r.get("terminal_state") for r in run.records.values()).get(row["terminal_state"], 0)
        if actual != row["n"]:
            out.append(finding(
                "D11", "index_state_count_mismatch",
                f"索引统计 {row['package']} 的 {row['terminal_state']} 为 {row['n']}，最新运行为 {actual}",
                package=row["package"], run_id=ctx.latest.get(row["package"])))
    return out


CONFLICT_OUTCOME_ALIASES = {"reject": "rejected", "rejected": "rejected", "success": "success",
                            "succeeded": "success", "ok": "success"}
CONFLICT_PREDICATE_KEYS = ("rows", "rows_count", "fields", "field_type_codes", "affected",
                           "warnings", "warning_subset", "diagnostic_codes", "diagnostics_empty")


def normalize_outcome(value):
    if not isinstance(value, str):
        return None
    return CONFLICT_OUTCOME_ALIASES.get(value.strip().lower())


def locate_step(reference, steps):
    """按序号（从 1 开始）或 step_id 定位主步骤；找不到返回 None。"""
    if isinstance(reference, bool):
        return None
    if isinstance(reference, int):
        return reference if 1 <= reference <= len(steps) else None
    if isinstance(reference, str):
        for index, step in enumerate(steps, 1):
            if step.get("step_id") == reference:
                return index
        match = re.search(r"\.s(\d+)$", reference)
        if match:
            index = int(match.group(1))
            return index if 1 <= index <= len(steps) else None
    return None


def recompute_conflict_target(declared, record):
    """独立重算分歧用例（expect=conflict）的目标步骤判定。

    与 lab/mysql8022/run.py::_conflict_target / _eval_conflict_target 的规则一一对应，
    但完全独立实现（不调用执行器）。返回 ``(state, problems, info)``，``problems``
    是 ``(kind, message)`` 列表。
    """
    steps = main_steps(record)
    all_steps = record.get("steps", [])
    info = {"target_step": None, "target_index": None}
    problems = []

    for step in all_steps:
        if step.get("program_error"):
            return "error", [("conflict_environment_error",
                              f"测试程序异常：{short(step.get('message'), 80)}")], info
        if step.get("error_kind") == "environment":
            return "error", [("conflict_environment_error",
                              f"环境/连接异常：{short(step.get('message'), 80)}")], info
    for step in all_steps:
        if step.get("phase") in INFRA_PHASES and (step.get("errno") or step.get("skipped")):
            return "error", [("conflict_environment_error",
                              f"准备或清理步骤失败：{step.get('phase')} "
                              f"errno={step.get('errno')}")], info

    if not isinstance(declared, dict):
        return "error", [("conflict_target_declaration_invalid",
                          "conflict_target 必须是对象")], info
    reference = declared.get("step", declared.get("step_id"))
    index = locate_step(reference, steps)
    phase = declared.get("phase")
    outcome = normalize_outcome(declared.get("outcome"))
    errnos = declared.get("errno")
    error_class = declared.get("error_class")
    predicates = declared.get("predicates") or {}
    state_checks = declared.get("state_checks") or []

    if reference is None:
        problems.append(("conflict_target_declaration_invalid", "conflict_target 缺少 step / step_id"))
    elif index is None:
        problems.append(("conflict_target_step_missing",
                         f"目标步骤 {reference!r} 不在主步骤范围内"))
    if not isinstance(phase, str) or not phase:
        problems.append(("conflict_target_declaration_invalid", "conflict_target 缺少 phase"))
    if outcome is None:
        problems.append(("conflict_target_declaration_invalid",
                         f"outcome={declared.get('outcome')!r} 不是 rejected / success"))
    if errnos is not None:
        values = list(errnos) if isinstance(errnos, (list, tuple, set)) else [errnos]
        if not values or any(isinstance(v, bool) or not isinstance(v, int) or v == 0 for v in values):
            problems.append(("conflict_target_declaration_invalid",
                             "errno 必须是非零整数或非零整数列表"))
            errnos = None
        else:
            errnos = sorted(set(values))
    if error_class is not None:
        if not isinstance(error_class, str) or (ERROR_CLASSES is not None
                                                and error_class not in ERROR_CLASSES):
            problems.append(("conflict_target_declaration_invalid",
                             f"未知的错误类别：{error_class!r}"))
            error_class = None
    if declared.get("errno") is not None and declared.get("error_class") is not None:
        problems.append(("conflict_target_declaration_invalid",
                         "errno 与 error_class 不能同时声明"))
    if outcome == "rejected" and errnos is None and error_class is None:
        problems.append(("conflict_target_declaration_invalid",
                         "outcome=rejected 时必须声明 errno 或 error_class"))
    if not isinstance(predicates, dict) or (set(predicates) - set(CONFLICT_PREDICATE_KEYS)):
        problems.append(("conflict_target_declaration_invalid",
                         f"predicates 非法：{short(predicates, 120)}"))
        predicates = {}
    if not isinstance(state_checks, list):
        problems.append(("conflict_target_declaration_invalid", "state_checks 必须是列表"))
        state_checks = []
    if outcome == "success" and not predicates and not state_checks:
        problems.append(("conflict_target_declaration_invalid",
                         "outcome=success 时必须给出 predicates 或 state_checks"))
    if problems:
        return "error", problems, info

    anchor = declared.get("sql_contains")
    if anchor is not None and (not isinstance(anchor, str) or not anchor
                               or anchor not in (steps[index - 1].get("sql") or "")):
        return "error", [("conflict_target_sql_anchor_mismatch",
                          f"目标步骤 SQL 不包含 sql_contains 锚点 {anchor!r}")], info

    target = steps[index - 1]
    info["target_index"] = index
    info["target_step"] = target.get("step_id") or f"{record.get('case_id')}.s{index:02d}"

    if target.get("skipped"):
        return "not_run", [("conflict_target_skipped",
                            "目标步骤被跳过，目标动作未被执行")], info
    earlier = [i for i in range(1, index)
               if steps[i - 1].get("errno") or steps[i - 1].get("skipped")]
    if earlier:
        return "not_run", [("conflict_target_precondition_failed",
                            f"目标步骤之前的步骤 {earlier} 已失败或被跳过")], info

    target_problems = []
    phase_problems = []
    if target.get("phase") != phase:
        phase_problems.append(("conflict_target_phase_mismatch",
                               f"目标步骤阶段 {target.get('phase')!r} 与声明 {phase!r} 不符"))
    errno = target.get("errno")
    if outcome == "rejected":
        if not errno:
            target_problems.append(("conflict_target_outcome_mismatch",
                                    "预期目标步骤被拒绝，但该步骤没有报错"))
        elif errnos is not None and errno not in errnos:
            target_problems.append(("conflict_target_errno_mismatch",
                                    f"目标步骤错误号 {errno} 不在允许集合 {errnos} 内"))
        elif error_class is not None and ERROR_CLASSES is not None \
                and errno not in ERROR_CLASSES.get(error_class, set()):
            target_problems.append(("conflict_target_errno_mismatch",
                                    f"目标步骤错误号 {errno} 不属于预期类别 {error_class}"))
    elif errno:
        target_problems.append(("conflict_target_outcome_mismatch",
                                f"预期目标步骤成功，但该步骤报错 errno={errno}"))
    if predicates:
        ok, probs = recompute_predicates(target, predicates)
        if ok is False:
            target_problems.append(("conflict_target_predicate_mismatch",
                                    "目标步骤的可复算谓词不成立：" + "；".join(probs[:3])))

    state_problems, state_not_run = [], []
    for item in state_checks:
        if not isinstance(item, dict):
            state_problems.append(("conflict_target_declaration_invalid",
                                   "state_checks 的每一项必须是对象"))
            continue
        sub_index = locate_step(item.get("step", item.get("step_id")), steps)
        expected = item.get("expected")
        if sub_index is None or not isinstance(expected, dict) or not expected:
            state_problems.append(("conflict_target_declaration_invalid",
                                   f"state_checks 项非法：{short(item, 120)}"))
            continue
        sub = steps[sub_index - 1]
        label = f"步骤 s{sub_index:02d}"
        if sub.get("skipped"):
            state_not_run.append(("conflict_state_check_not_run", f"{label} 被跳过"))
            continue
        if item.get("phase") and sub.get("phase") != item["phase"]:
            state_problems.append(("conflict_state_check_mismatch",
                                   f"{label} 阶段 {sub.get('phase')!r} 与声明 "
                                   f"{item['phase']!r} 不符"))
        ok, probs = recompute_predicates(sub, expected)
        if ok is False:
            state_problems.append(("conflict_state_check_mismatch",
                                   f"{label} 的状态判据不成立：" + "；".join(probs[:3])))

    # 其它步骤的异常必须一并列出：即使目标步骤本身与声明不符，“错误出现在非目标
    # 步骤”仍然是一个独立的、必须被看见的问题（审计合成反例 synthetic_unrelated_1064）。
    other_errors = [s for s in steps if s is not target and not s.get("skipped") and s.get("errno")]
    other_problems = []
    if other_errors:
        other_problems.append(("conflict_other_step_error",
                               "错误出现在非目标步骤："
                               + "; ".join(f"{s.get('step_id')} errno={s.get('errno')}"
                                           for s in other_errors[:3])))
    recomputed_mismatch = []
    for step in steps:
        ok, probs = recompute_step(step)
        if ok is False:
            recomputed_mismatch.append(step)
    if recomputed_mismatch:
        other_problems.append(("conflict_other_step_mismatch",
                               "其它步骤的判据与实际不符："
                               + "; ".join(str(s.get("step_id")) for s in recomputed_mismatch[:3])))
    skipped_asserted = [s for s in steps if s.get("skipped") and s.get("expected") is not None]
    if skipped_asserted:
        other_problems.append(("conflict_asserted_step_skipped",
                               "带独立判据的步骤被跳过："
                               + "; ".join(str(s.get("step_id")) for s in skipped_asserted[:3])))

    # 这里的 phase_problems 与 target_problems 是两个独立列表（执行器侧则把阶段问题
    # 放在 target_problems 里），因此需要合并
    all_problems = phase_problems + state_not_run + target_problems + state_problems + other_problems
    if phase_problems:
        return "mismatch", all_problems, info
    if state_not_run:
        return "not_run", all_problems, info
    if target_problems or state_problems:
        return "conflict", all_problems, info
    if other_errors or recomputed_mismatch:
        return "mismatch", all_problems, info
    if skipped_asserted:
        return "not_run", all_problems, info
    return "as_expected", all_problems, info


def detect_conflict_target(ctx):
    """D14 - 分歧用例必须定位到目标步骤，且旧档案不得升级为已验证。"""
    out = []
    for package, run, record in ctx.latest_records():
        if record.get("expect") != "conflict":
            continue
        plan_case = ctx.plans.get(record["case_id"], {})
        declared = plan_case.get("conflict_target")
        state = record.get("terminal_state")
        verification = record.get("verification") or {}
        recorded = verification.get("conflict") or {}
        ids = dict(package=package, run_id=run.run_id, case_id=record["case_id"])
        detail = {"terminal_state": state, "expect": record.get("expect"),
                  "declared": declared, "recorded_verification": short(recorded, 200)}
        if declared is None:
            pending = plan_case.get("conflict_pending")
            legacy = plan_case.get("conflict_legacy")
            detail["conflict_pending"] = pending
            detail["conflict_legacy"] = legacy
            if state == "as_expected":
                out.append(finding(
                    "D14", "conflict_as_expected_without_target",
                    "expect=conflict 的用例记为 as_expected，但计划没有 conflict_target 目标步骤声明；"
                    "仅凭整例是否出现错误无法确认目标动作，旧档案不得升级为已验证",
                    detail=detail, **ids))
                continue
            if isinstance(pending, dict) and (pending.get("reason") or "").strip():
                # 明确待裁集合：无独立判据的命题必须在计划里写明理由，并保持非通过终态。
                if state in ("as_expected",):
                    out.append(finding(
                        "D14", "conflict_pending_upgraded",
                        "待裁分歧用例被记为 as_expected；无独立判据的命题不得升级为已验证",
                        detail=detail, **ids))
                else:
                    out.append(finding(
                        "D14", "conflict_pending_adjudication",
                        "分歧命题没有独立判据，已进入待裁集合：" + str(pending.get("reason")),
                        severity="warning", detail=detail, **ids))
                continue
            if isinstance(legacy, dict) and (legacy.get("reason") or "").strip():
                out.append(finding(
                    "D14", "conflict_legacy_marked",
                    "历史分歧入口按 legacy 保留（不得作为当前裁决）：" + str(legacy.get("reason")),
                    severity="warning", detail=detail, **ids))
                continue
            # fix-04 A03：当前计划的活动分歧必须声明目标步骤；未声明即为违规，不再只是告警。
            out.append(finding(
                "D14", "conflict_without_target_declaration",
                "当前计划的分歧用例没有 conflict_target 目标步骤声明，也没有 conflict_pending / "
                "conflict_legacy 显式标记；活动分歧不得静默进入 legacy 兼容分支",
                detail=detail, **ids))
            continue
        pending_props = plan_case.get("conflict_pending_propositions")
        if isinstance(pending_props, list) and pending_props:
            # fix-04 A03/A04：用例已声明目标，但仍无独立判据的命题必须显式列出，形成可枚举的待裁集合
            out.append(finding(
                "D14", "conflict_pending_propositions",
                "该分歧用例仍有无独立判据的命题（待裁）："
                + "；".join(str(x)[:80] for x in pending_props[:4]),
                severity="warning", detail=dict(detail, pending_propositions=pending_props), **ids))
        if recorded.get("legacy") is True or recorded.get("target_declared") is False:
            out.append(finding(
                "D14", "conflict_legacy_with_declared_target",
                "计划已声明 conflict_target，但执行记录仍按 legacy（未声明目标）判定；"
                "必须用新目标声明重新执行该用例",
                detail=detail, **ids))
        if not recorded.get("reason_code"):
            out.append(finding(
                "D14", "conflict_reason_code_missing",
                "分歧用例的执行记录没有 verification.conflict.reason_code；"
                "历史档案可缺，新执行必须带原因码",
                severity="warning", detail=detail, **ids))
        want = normalize_outcome((plan_case.get("conflict_expect") or {}).get("outcome"))
        target_outcome = normalize_outcome(declared.get("outcome")) if isinstance(declared, dict) else None
        # fix-04 A03：方向相反是分歧本身（手册侧 vs 源码裁决侧），必须记录但不算声明非法。
        if want and target_outcome and want != target_outcome:
            detail["direction_divergence"] = {"manual_side": want, "adjudicated_side": target_outcome}
        if not isinstance(declared, dict) or not declared.get("sql_contains"):
            out.append(finding(
                "D14", "conflict_target_sql_anchor_missing",
                "conflict_target 缺少 sql_contains 锚点；目标步骤可能被选错而无法发现",
                detail=detail, **ids))
        recomputed, problems, info = recompute_conflict_target(declared, record)
        detail["recomputed_state"] = recomputed
        if info.get("target_step"):
            ids["step_id"] = info["target_step"]
        if state == "as_expected" and recomputed != "as_expected":
            items = problems or [("conflict_target_not_verified",
                                  f"独立重算终态为 {recomputed}，但用例记为 as_expected")]
            for kind, message in items:
                out.append(finding("D14", kind,
                                   f"分歧用例记为 as_expected，但独立重算为 {recomputed}：{message}",
                                   detail=detail, **ids))
            continue
        if recomputed in ("error", "not_run") and state not in ("error", "not_run"):
            for kind, message in problems:
                out.append(finding(
                    "D14", kind,
                    f"独立重算为 {recomputed}（目标动作未产生可判定的结果），用例却记为 {state}：{message}",
                    detail=detail, **ids))
            continue
        if state == "as_expected":
            if recorded.get("ok") is not True:
                out.append(finding(
                    "D14", "conflict_verification_not_ok",
                    "分歧用例记为 as_expected，但执行器记录的 verification.conflict.ok 不为 true",
                    detail=detail, **ids))
            recorded_step = recorded.get("target_step")
            if (isinstance(recorded_step, str) and info.get("target_step")
                    and recorded_step != info["target_step"]):
                out.append(finding(
                    "D14", "conflict_target_step_mismatch",
                    f"执行器记录的目标步骤 {recorded_step} 与独立重算的 {info['target_step']} 不一致",
                    detail=detail, **ids))
        elif recomputed != state:
            out.append(finding(
                "D14", "conflict_recorded_state_differs",
                f"分歧用例记录为 {state}，独立重算为 {recomputed}；记录比重算更保守或口径不同，"
                "需人工复核",
                severity="warning", detail=detail, **ids))
    return out


ZERO_DIAGNOSTICS_CLAIM = re.compile(r"(无|没有|未产生|不产生|零)\s*(任何)?\s*诊断")
ZERO_WARNINGS_CLAIM = re.compile(r"(无|没有|未产生|不产生|零)\s*(任何)?\s*(警告|Warning|warning)")


def detect_diagnostics_criterion(ctx):
    """D15 - 零警告与零诊断必须分开（fix-03 任务 05）。

    - warning   步骤用 diagnostic_codes=[]（空子集，恒成立）当作诊断判据
    - warning   步骤声明 warnings=[]，但实际存在 Note / Error 级诊断
    - violation 步骤声明 diagnostics_empty=true 且被记为 match，但诊断证据无效
    - violation verified 结论声称“零诊断”，引用的步骤却没有 diagnostics_empty 判据
    - violation verified 结论声称“零警告”，引用的步骤既没有 warnings 判据也没有
                diagnostics_empty 判据
    """
    out = []
    for package, run, record in ctx.latest_records():
        for index, step in enumerate(record.get("steps", []), 1):
            expected = step.get("expected")
            if not isinstance(expected, dict):
                continue
            step_id = step.get("step_id") or f"{record['case_id']}.s{index:02d}"
            ids = dict(package=package, run_id=run.run_id, case_id=record["case_id"],
                       step_id=step_id)
            detail_list = step.get("diagnostics") if isinstance(step.get("diagnostics"), list) else []
            if "diagnostic_codes" in expected and not expected["diagnostic_codes"]:
                out.append(finding(
                    "D15", "empty_diagnostic_codes_subset",
                    "diagnostic_codes=[] 是空子集，对任何诊断集合都成立，不能支撑关于诊断的结论；"
                    "需要零诊断时必须改用 diagnostics_empty",
                    severity="warning",
                    detail={"sql": short(step.get("sql"), 120),
                            "diagnostics": [(d[0], d[1]) for d in detail_list][:8]}, **ids))
            if "warnings" in expected and not expected["warnings"] and not step.get("skipped"):
                others = [(d[0], d[1]) for d in detail_list if d[0] != "Warning"]
                if others:
                    out.append(finding(
                        "D15", "warnings_empty_with_other_levels",
                        "warnings=[] 只断言没有 Warning 级诊断，实际存在其它级别的诊断",
                        severity="warning",
                        detail={"sql": short(step.get("sql"), 120), "other_levels": others[:8]},
                        **ids))
            if expected.get("diagnostics_empty") is True and step.get("verdict") == "match":
                problems = diagnostics_state(step)
                if problems:
                    out.append(finding(
                        "D15", "diagnostics_empty_evidence_invalid",
                        "步骤声明 diagnostics_empty 且被记为 match，但诊断证据无效："
                        + "；".join(problems[:3]),
                        detail={"sql": short(step.get("sql"), 120),
                                "diagnostics_count": step.get("diagnostics_count"),
                                "diagnostics": [(d[0], d[1]) for d in detail_list][:8]}, **ids))

    for doc, claim in ctx.claims:
        if claim.get("status") != "verified":
            continue
        text = claim_text(claim)
        want_diag = bool(ZERO_DIAGNOSTICS_CLAIM.search(text))
        want_warn = bool(ZERO_WARNINGS_CLAIM.search(text))
        if not (want_diag or want_warn):
            continue
        has_empty = has_warning = False
        for ref, case_id in case_ids_of(claim, SUPPORT_BUCKETS):
            record = ctx.record(ref.get("run_id"), case_id)
            if record is None:
                continue
            for step in record.get("steps", []):
                expected = step.get("expected")
                if not isinstance(expected, dict):
                    continue
                if expected.get("diagnostics_empty") is True:
                    has_empty = True
                if "warnings" in expected or "warning_subset" in expected:
                    has_warning = True
        ids = dict(claim_id=claim.get("claim_id"), package=claim.get("package"),
                   run_id=doc.get("run_id"))
        if want_diag and not has_empty:
            out.append(finding(
                "D15", "zero_diagnostics_claim_without_criterion",
                "verified 结论声称没有任何诊断，但引用的步骤没有 diagnostics_empty 判据；"
                "warnings=[] 与 diagnostic_codes=[] 都不能支撑零诊断",
                detail={"statement": short(claim.get("statement"), 200)}, **ids))
        if want_warn and not (has_warning or has_empty):
            out.append(finding(
                "D15", "zero_warnings_claim_without_criterion",
                "verified 结论声称没有任何警告，但引用的步骤既没有 warnings 判据也没有 "
                "diagnostics_empty 判据",
                detail={"statement": short(claim.get("statement"), 200)}, **ids))
    return out


def detect_evidence_use(ctx):
    """D16 - 证据用途（use/1）契约：未执行的步骤不得支撑结论，反证不得被忽略。

    发布器（tools/claim_publish/publish.py）在解析时已经降级，但检测器必须能独立
    从封存记录发现同样的问题，不依赖发布件的降级结果：

    * observed_claim_all_steps_skipped    observed / conflict 结论被引用的步骤全部
                                          未执行（skipped），没有任何实测结果可依据
    * verified_claim_unexplained_contradiction
                                          verified 结论引用了声明为反证（use=contradict）
                                          或 severity=contradiction 的步骤
    * verified_claim_cites_failed_step    verified 结论引用的步骤判据不成立
                                          （verdict=mismatch、独立重算失败，或所在用例
                                          终态为 mismatch / conflict）
    * verified_claim_cites_skipped_step   verified 结论把未执行的步骤当作证据
    * use_contract_without_support_evidence
                                          use/1 发布件声称 verified，却没有任何
                                          use=support 的步骤级证据
    * evidence_uses_count_mismatch        use/1 发布件的 evidence_uses 与各分桶条数不符
    """
    out = []
    for doc, claim in ctx.claims:
        claim_id = claim.get("claim_id")
        package = claim.get("package")
        status = claim.get("status")
        ids = dict(claim_id=claim_id, package=package, run_id=doc.get("run_id"))
        use_contract = claim.get("evidence_use_contract") == USE_CONTRACT

        step_refs = []          # (bucket, ref, case_id, record, step)
        declared_contradictions = []
        for bucket, ref, case_id in claim_refs(claim):
            if ref.get("use") == "contradict" or (
                    bucket == "contrary_evidence" and ref.get("severity") == "contradiction"):
                declared_contradictions.append({"bucket": bucket, "case_id": case_id,
                                                "step_id": ref.get("step_id"),
                                                "reason": short(ref.get("reason") or ref.get("note"), 120)})
            record = ctx.record(ref.get("run_id"), case_id)
            if record is None or not ref.get("step_id"):
                continue
            step = find_step(record, ref["step_id"])
            if step is None:
                continue        # D7 报告断链
            step_refs.append((bucket, ref, case_id, record, step))

        # (1) observed / conflict 结论：被引用的步骤全部未执行 → 没有观察可言
        if status in ("observed", "conflict") and step_refs:
            executed = [item for item in step_refs if not step_is_skipped(item[4])]
            if not executed:
                out.append(finding(
                    "D16", "observed_claim_all_steps_skipped",
                    f"{status} 结论引用的 {len(step_refs)} 个步骤全部被跳过（未执行），"
                    "没有任何已执行的实测结果，不得作为观察或分歧成立",
                    detail={"status": status,
                            "skipped_steps": [{"bucket": b, "case_id": c, "step_id": st.get("step_id"),
                                               "skip_reason": short(st.get("skip_reason"), 80)}
                                              for b, _r, c, _rec, st in step_refs][:8]}, **ids))

        if status == "verified":
            # (2) verified 结论引用了声明为反证的步骤
            if declared_contradictions:
                out.append(finding(
                    "D16", "verified_claim_unexplained_contradiction",
                    f"verified 结论引用了 {len(declared_contradictions)} 个反证步骤"
                    "（use=contradict / severity=contradiction），没有解释也没有降级",
                    detail={"contradictions": declared_contradictions[:8]}, **ids))
            # (3) 独立重算：被引用的步骤判据不成立
            failed = []
            for bucket, ref, case_id, record, step in step_refs:
                if step_is_skipped(step):
                    continue
                ok, problems = recompute_step(step)
                if step.get("verdict") == "mismatch" or ok is False:
                    failed.append({"bucket": bucket, "case_id": case_id,
                                   "step_id": step.get("step_id"),
                                   "verdict": step.get("verdict"),
                                   "problems": problems[:3]})
                elif record.get("terminal_state") in CONTRADICTING_CASE_STATES:
                    failed.append({"bucket": bucket, "case_id": case_id,
                                   "step_id": step.get("step_id"),
                                   "terminal_state": record.get("terminal_state")})
            if failed:
                out.append(finding(
                    "D16", "verified_claim_cites_failed_step",
                    f"verified 结论引用的 {len(failed)} 个步骤判据不成立（mismatch / 独立重算失败 /"
                    " 所在用例终态为 mismatch 或 conflict）",
                    detail={"failed_steps": failed[:8]}, **ids))
            # (4) verified 结论不得把未执行的步骤当作证据
            skipped_refs = [{"bucket": b, "case_id": c, "step_id": st.get("step_id"),
                             "skip_reason": short(st.get("skip_reason"), 80)}
                            for b, _r, c, _rec, st in step_refs if step_is_skipped(st)]
            if skipped_refs:
                out.append(finding(
                    "D16", "verified_claim_cites_skipped_step",
                    f"verified 结论引用了 {len(skipped_refs)} 个未执行（skipped）的步骤，"
                    "被跳过的步骤没有执行结果，不得当作执行成功",
                    detail={"skipped_steps": skipped_refs[:8]}, **ids))

        # (5) use/1：只有**实际可用用途** effective_use=support 能支撑 verified
        if use_contract and status == "verified":
            support_steps = [ref for ref in (claim.get("evidence") or [])
                             if ref.get("step_id")
                             and (ref.get("effective_use") or ref.get("use")) == "support"]
            if not support_steps:
                out.append(finding(
                    "D16", "use_contract_without_support_evidence",
                    "use/1 发布件声称 verified，却没有任何 use=support 的步骤级证据；"
                    "observe / prepare / recheck / skipped 用途都不能支撑 verified",
                    detail={"buckets": {b: len(claim.get(b) or []) for b in EVIDENCE_BUCKETS}}, **ids))

        # (6) use/1：evidence_uses 的计数必须与各分桶条数一致
        if use_contract:
            uses = claim.get("evidence_uses")
            if not isinstance(uses, dict):
                out.append(finding(
                    "D16", "evidence_uses_count_mismatch",
                    "use/1 发布件缺少 evidence_uses 计数，索引与渲染无法区分用途", **ids))
            else:
                expected = {"support": len(claim.get("evidence") or []),
                            "observe": len(claim.get("observed_evidence") or []),
                            "prepare": len(claim.get("preparation_evidence") or []),
                            "recheck": len(claim.get("recheck_evidence") or []),
                            "skipped": len(claim.get("skipped_evidence") or [])}
                bad = {use: {"declared": uses.get(use), "buckets": count}
                       for use, count in expected.items() if uses.get(use) != count}
                if bad:
                    out.append(finding(
                        "D16", "evidence_uses_count_mismatch",
                        f"evidence_uses 与分桶条数不一致：{sorted(bad)}",
                        detail={"mismatch": bad}, **ids))

        # (7)-(14) fix-05 05-04：声明用途与实际可用用途必须分开判定。
        # 检测器只看封存记录与发布件自带字段，不调用发布器，因此发布器的 bug 无法自证。
        if use_contract:
            out.extend(detect_effective_use(ctx, doc, claim))
    return out


EFFECTIVE_USE_VALUES = ("support", "observe", "contradict", "prepare", "recheck",
                        "skipped", "pending")
EXECUTED_EFFECTIVE_USES = ("support", "observe", "contradict", "prepare", "recheck", "pending")


def detect_effective_use(ctx, doc, claim):
    """按 effective_use 判定每一条步骤级引用（fix-05 05-04）。

    * evidence_use_fields_missing        已迁移（带 effective_use）的引用缺少 declared_use / bucket
    * effective_support_not_backed       effective_use=support，但封存步骤未执行、没有独立判据、
                                        verdict 不是 match、所在用例终态为 mismatch/conflict/error/not_run、
                                        不在支持分桶、声明用途不是 support，或被标为反证
    * support_bucket_holds_non_support   支持分桶（evidence）里的记录实际用途不是 support
    * contradiction_filed_as_support     反证（声明 contradict / severity=contradiction /
                                        effective_use=contradict）被挂进支持分桶
    * skipped_step_marked_executed       未执行的步骤被标成已执行用途
    * executed_step_marked_skipped       已执行的步骤被标成 skipped
    * mismatch_step_not_contradict       步骤自身判据不成立（verdict=mismatch）却不是 contradict
    * evidence_cross_run_reference       引用的 run_id 与结论文件声明的 run_id 不是同一次运行
    * target_criterion_not_reproducible  引用声称有目标级判据（conflict_target），但计划没有声明
                                        或独立重算不成立
    * declared_use_differs_from_effective_use（warning）
                                        声明用途与实际用途不同：必须可见，但不等于违规

    只对**已迁移**（引用自带 effective_use）的记录判定；未迁移的旧发布件由原有 D16 规则与
    checks/fix05_evidence_use.py（按同一套规则独立推导并强制迁移）负责。跨运行引用对所有
    步骤级引用都检查。
    """
    out = []
    claim_id = claim.get("claim_id")
    package = claim.get("package")
    status = claim.get("status")
    doc_run = doc.get("run_id")
    ids = dict(claim_id=claim_id, package=package, run_id=doc_run)

    missing_fields, not_backed, bucket_bad, contradict_bad = [], [], [], []
    bucket_field_bad = []
    skipped_bad, executed_bad, mismatch_bad, cross_run, target_bad = [], [], [], [], []
    diverged = []

    for bucket, ref, case_id in claim_refs(claim):
        step_id = ref.get("step_id")
        if not step_id:
            continue
        declared = ref.get("declared_use")
        effective = ref.get("effective_use")
        record = ctx.record(ref.get("run_id"), case_id)
        step = find_step(record, step_id) if record else None

        if doc_run and ref.get("run_id") and ref["run_id"] != doc_run:
            cross_run.append({"bucket": bucket, "case_id": case_id, "step_id": step_id,
                              "cited_run_id": ref.get("run_id"), "doc_run_id": doc_run})

        if effective is None:
            continue                      # 未迁移的旧发布件：不在这里判定（见 docstring）
        absent = [field for field in ("declared_use", "bucket")
                  if ref.get(field) in (None, "")]
        if absent:
            missing_fields.append({"bucket": bucket, "case_id": case_id, "step_id": step_id,
                                   "missing": absent})
            continue

        if declared != effective:
            diverged.append({"bucket": bucket, "case_id": case_id, "step_id": step_id,
                             "declared_use": declared, "effective_use": effective,
                             "reason": short(ref.get("effective_use_reason"), 120)})

        if step is None:
            continue                      # 断链由 D7 报告
        skipped = step_is_skipped(step)
        has_criterion = step.get("expected") is not None
        verdict = step.get("verdict")
        state = record.get("terminal_state")

        if effective == "support":
            problems = []
            if skipped:
                problems.append("步骤未执行（被跳过）")
            if not has_criterion:
                problems.append("步骤没有独立判据（expected 为 null）")
            if verdict != "match":
                problems.append(f"步骤 verdict={verdict}，不是 match")
            if state in CONTRADICTING_CASE_STATES:
                problems.append(f"所在用例终态为 {state}")
            if state in ("error", "not_run"):
                problems.append(f"所在用例终态为 {state}")
            if bucket != "evidence":
                problems.append(f"归档桶是 {bucket}，不是支持分桶")
            if declared != "support":
                problems.append(f"声明用途是 {declared}，不得升级为支持证据")
            if ref.get("severity") == "contradiction":
                problems.append("记录被标为 contradiction（反证）")
            if problems:
                not_backed.append({"bucket": bucket, "case_id": case_id, "step_id": step_id,
                                   "problems": problems[:5]})

        if ref.get("bucket") and ref.get("bucket") != bucket:
            bucket_field_bad.append({"case_id": case_id, "step_id": step_id,
                                     "declared_bucket": ref.get("bucket"),
                                     "actual_bucket": bucket})
        if bucket == "evidence" and effective != "support":
            bucket_bad.append({"case_id": case_id, "step_id": step_id,
                               "effective_use": effective, "declared_use": declared})
        if bucket == "evidence" and (declared == "contradict" or effective == "contradict"
                                     or ref.get("severity") == "contradiction"):
            contradict_bad.append({"case_id": case_id, "step_id": step_id,
                                   "declared_use": declared, "effective_use": effective,
                                   "severity": ref.get("severity")})
        if skipped and effective in EXECUTED_EFFECTIVE_USES:
            skipped_bad.append({"bucket": bucket, "case_id": case_id, "step_id": step_id,
                                "effective_use": effective})
        if not skipped and effective == "skipped":
            executed_bad.append({"bucket": bucket, "case_id": case_id, "step_id": step_id,
                                 "verdict": verdict})
        if verdict == "mismatch" and effective != "contradict":
            mismatch_bad.append({"bucket": bucket, "case_id": case_id, "step_id": step_id,
                                 "effective_use": effective})

        target = ref.get("target_criterion")
        if target:
            plan_case = ctx.plans.get(case_id) or {}
            declared_target = plan_case.get("conflict_target")
            if not isinstance(declared_target, dict):
                target_bad.append({"case_id": case_id, "step_id": step_id,
                                   "problem": "计划没有 conflict_target 声明"})
            else:
                recomputed, problems, _info = recompute_conflict_target(declared_target, record)
                if recomputed != "as_expected":
                    target_bad.append({"case_id": case_id, "step_id": step_id,
                                       "problem": f"独立重算状态为 {recomputed}",
                                       "problems": [f"{k}: {m}" for k, m in problems[:3]]})
                elif target.get("sealed_ok") is False:
                    target_bad.append({"case_id": case_id, "step_id": step_id,
                                       "problem": "封存验证记录 target_criterion.sealed_ok=false"})

    if missing_fields:
        out.append(finding(
            "D16", "evidence_use_fields_missing",
            f"{len(missing_fields)} 条步骤级引用缺少 declared_use / effective_use / bucket，"
            "索引与查询无法区分声明用途与实际用途；必须重新发布",
            detail={"items": missing_fields[:8]}, **ids))
    if not_backed:
        out.append(finding(
            "D16", "effective_support_not_backed",
            f"{len(not_backed)} 条引用的实际用途标为 support，但封存记录不支持"
            "（未执行 / 无独立判据 / verdict 非 match / 用例终态为分歧或异常 / 不在支持分桶 /"
            " 声明用途不是 support / 被标为反证）",
            detail={"items": not_backed[:8]}, **ids))
    if bucket_field_bad:
        out.append(finding(
            "D16", "evidence_bucket_field_mismatch",
            f"{len(bucket_field_bad)} 条引用自带的 bucket 字段与它实际所在的分桶不一致",
            detail={"items": bucket_field_bad[:8]}, **ids))
    if bucket_bad:
        out.append(finding(
            "D16", "support_bucket_holds_non_support",
            f"{len(bucket_bad)} 条记录归档在支持分桶 evidence，实际可用用途却不是 support",
            detail={"items": bucket_bad[:8]}, **ids))
    if contradict_bad:
        out.append(finding(
            "D16", "contradiction_filed_as_support",
            f"{len(contradict_bad)} 条反证记录被挂进支持分桶 evidence",
            detail={"items": contradict_bad[:8]}, **ids))
    if skipped_bad:
        out.append(finding(
            "D16", "skipped_step_marked_executed",
            f"{len(skipped_bad)} 条未执行（skipped）的步骤被标成已执行用途",
            detail={"items": skipped_bad[:8]}, **ids))
    if executed_bad:
        out.append(finding(
            "D16", "executed_step_marked_skipped",
            f"{len(executed_bad)} 条已执行的步骤被标成 skipped",
            detail={"items": executed_bad[:8]}, **ids))
    if mismatch_bad:
        out.append(finding(
            "D16", "mismatch_step_not_contradict",
            f"{len(mismatch_bad)} 条步骤自身判据不成立（verdict=mismatch）却没有标为 contradict",
            detail={"items": mismatch_bad[:8]}, **ids))
    if cross_run:
        out.append(finding(
            "D16", "evidence_cross_run_reference",
            f"{len(cross_run)} 条引用指向的 run_id 与结论文件声明的 run_id 不是同一次运行",
            detail={"items": cross_run[:8]}, **ids))
    if target_bad:
        out.append(finding(
            "D16", "target_criterion_not_reproducible",
            f"{len(target_bad)} 条引用声称有目标级判据（conflict_target），"
            "但计划没有声明或独立重算不成立",
            detail={"items": target_bad[:8]}, **ids))
    if diverged:
        out.append(finding(
            "D16", "declared_use_differs_from_effective_use",
            f"{len(diverged)} 条引用的声明用途与实际可用用途不同（按 effective_use 读取，"
            "声明用途只用于追溯发布者意图）",
            severity="warning", detail={"items": diverged[:8], "count": len(diverged)}, **ids))
    return out


def detect_synthetic_contamination(ctx):
    """D12 - synthetic fixtures must never appear inside the sealed knowledge."""
    out = []
    if ctx.root.declared_synthetic:
        return out
    marker = re.compile(r'"synthetic"\s*:\s*true|"synthetic_fixture"\s*:\s*true', re.IGNORECASE)
    for base in (ctx.root.evidence, ctx.root.claims, ctx.root.plans):
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.json")) + sorted(base.rglob("*.jsonl")):
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if marker.search(text):
                out.append(finding("D12", "synthetic_marker_in_knowledge",
                                   f"{path} 带有 synthetic 标记，合成夹具不得混入实测知识",
                                   detail={"path": str(path)}))
            if "fixtures/synthetic" in text or "checks/fixtures" in text:
                out.append(finding("D12", "fixture_path_in_knowledge",
                                   f"{path} 引用了 checks/fixtures 路径",
                                   detail={"path": str(path)}))
    return out


# ------------------------------------------------------------------- CLI contract
def run_lookup(root, args, env_extra=None, lookup=None):
    lookup = Path(lookup) if lookup else ROOT / "lookup.py"
    env = dict(os.environ)
    env.setdefault("KB8022_INDEX", str(root.index_path))
    env.setdefault("KB8022_PLANS", str(root.plans))
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run([sys.executable, str(lookup)] + args, capture_output=True, text=True,
                          env=env, cwd=str(ROOT))
    return proc


def lookup_json(root, args, lookup=None):
    proc = run_lookup(root, args + ["--json"], lookup=lookup)
    if proc.returncode != 0:
        return None, proc
    try:
        return json.loads(proc.stdout), proc
    except ValueError:
        return None, proc


def cli_checks(ctx, lookup=None):
    """D13 - assert the real lookup.py CLI contract (not just row counts).

    The checks call lookup.py as a subprocess and compare the JSON payload with
    an independent expectation; row counts alone would not prove that paging,
    ordering or the plan-derived gaps behave.
    """
    out = []
    report = {"checks": []}

    def record_check(name, ok, detail):
        report["checks"].append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            out.append(finding("D13", name, f"lookup.py CLI 契约检查失败：{name}", detail=detail))

    def payload_of(args):
        payload, proc = lookup_json(ctx.root, args, lookup=lookup)
        if payload is None:
            record_check(f"{args[0]}_cli_runs", False,
                         {"args": args, "stderr": proc.stderr[-400:], "stdout": proc.stdout[-200:]})
        return payload

    first = payload_of(["gaps", "--limit", "1", "--offset", "0"])
    second = payload_of(["gaps", "--limit", "1", "--offset", "1"])
    if first is not None and second is not None:
        record_check("gaps_offset_changes_page",
                     first["items"] != second["items"] and first["offset"] == 0
                     and second["offset"] == 1 and first["count"] == 1 and second["count"] == 1,
                     {"offset0": first["items"], "offset1": second["items"]})

    sample_case = next(iter(ctx.plans), None)
    sample_package = next(iter(ctx.plan_packages), None)
    scopes = [
        ("gaps", []),
        ("claims", []),
        ("factors", ["--package", sample_package] if sample_package else []),
        ("evidence", ["--case-id", sample_case] if sample_case else []),
    ]
    window_limit = 200
    page_size = 7
    for command, extra in scopes:
        reference = payload_of([command] + extra + ["--limit", str(window_limit), "--offset", "0"])
        if reference is None:
            continue
        rows = reference["items"]
        total_known = len(rows) if len(rows) < window_limit else None
        record_check(f"{command}_reference_page_respects_limit",
                     len(rows) <= window_limit and reference["offset"] == 0,
                     {"count": len(rows), "limit": reference["limit"]})
        paged = []
        flags_ok = True
        offset = 0
        while offset < min(len(rows), page_size * 6):
            payload = payload_of([command] + extra + ["--limit", str(page_size), "--offset", str(offset)])
            if payload is None:
                break
            items = payload["items"]
            paged.extend(items)
            if payload["offset"] != offset or len(items) > page_size:
                flags_ok = False
            if total_known is not None:
                expected_truncated = offset + len(items) < total_known
                if payload["truncated"] != expected_truncated:
                    flags_ok = False
                if payload["truncated"] and payload["next_offset"] != offset + page_size:
                    flags_ok = False
            if not items:
                break
            offset = payload["next_offset"] if payload["next_offset"] is not None else offset + len(items)
        record_check(f"{command}_paging_matches_reference",
                     paged == rows[:len(paged)] and len(paged) > 0,
                     {"paged": len(paged), "reference": len(rows),
                      "first_mismatch": next((i for i, (a, b) in enumerate(zip(paged, rows))
                                              if a != b), None)})
        keys = [json.dumps(i, ensure_ascii=False, sort_keys=True) for i in paged]
        record_check(f"{command}_pages_disjoint", len(keys) == len(set(keys)),
                     {"items": len(keys), "unique": len(set(keys))})
        repeat = payload_of([command] + extra + ["--limit", str(page_size), "--offset", "0"])
        record_check(f"{command}_stable_order",
                     repeat is not None and repeat["items"] == rows[:page_size],
                     {"first": rows[:2]})
        record_check(f"{command}_truncation_flag_exact", flags_ok,
                     {"total_known": total_known, "paged": len(paged)})

    past_end = payload_of(["gaps", "--limit", "5", "--offset", "100000"])
    if past_end is not None:
        record_check("gaps_past_end_is_empty",
                     past_end["count"] == 0 and past_end["truncated"] is False
                     and past_end["next_offset"] is None,
                     {"count": past_end["count"], "truncated": past_end["truncated"]})

    if ctx.index is not None:
        expected = []
        latest_rows = {r["package"]: r["run_id"]
                       for r in ctx.index.execute("SELECT package, run_id FROM runs WHERE is_latest=1")}
        for package, plan in sorted(ctx.plan_packages.items()):
            executed = set()
            if package in latest_rows:
                executed = {r[0] for r in ctx.index.execute(
                    "SELECT case_id FROM case_results WHERE run_id=?", (latest_rows[package],))}
            for case in plan.get("cases", []):
                if case["case_id"] not in executed:
                    expected.append(case["case_id"])
        reported = set()
        offset = 0
        while True:
            payload = payload_of(["gaps", "--limit", "200", "--offset", str(offset)])
            if payload is None or not payload["items"]:
                break
            reported |= {i["ref_id"] for i in payload["items"]
                         if i["kind"] == "case" and i["state"] == "no_execution_record"}
            if payload["next_offset"] is None:
                break
            offset = payload["next_offset"]
        missing = sorted(set(expected) - reported)
        record_check("gaps_reports_planned_without_record", not missing,
                     {"expected": len(expected), "reported": len(reported), "missing": missing[:10]})

    for term in ("SUBSTRING", next(iter(ctx.claims_by_id), "clm.")):
        resolve_a = payload_of(["resolve", term, "--limit", "2", "--offset", "0"])
        resolve_b = payload_of(["resolve", term, "--limit", "2", "--offset", "2"])
        if resolve_a is None or resolve_b is None:
            continue
        if not resolve_a["items"]:
            continue  # this term has no hit in this index, try the next one
        record_check("resolve_offset_changes_page",
                     resolve_a["items"] != resolve_b["items"],
                     {"term": term, "offset0": resolve_a["items"], "offset2": resolve_b["items"]})
        break

    if sample_case:
        payload = payload_of(["case", sample_case])
        record_check("case_command_returns_record",
                     payload is not None and payload["items"]
                     and "factors" in payload["items"][0] and "bindings" in payload["items"][0],
                     {"case_id": sample_case})
    report["violations"] = len(out)
    return out, report


# --------------------------------------------------------------------------- audit
DETECTORS = [
    ("D1", detect_no_independent_criterion),
    ("D2", detect_wrong_result_marked_pass),
    ("D3", detect_reject_wrong_stage),
    ("D4", detect_constraint_not_enforced),
    ("D5", detect_trigger_value_wrong),
    ("D6", detect_unrelated_evidence),
    ("D7", detect_broken_evidence_ref),
    ("D8", detect_foreign_version),
    ("D9", detect_doc_mismatch),
    ("D10", detect_stale_evidence),
    ("D11", detect_index_drift),
    ("D12", detect_synthetic_contamination),
    ("D14", detect_conflict_target),
    ("D15", detect_diagnostics_criterion),
    ("D16", detect_evidence_use),
]


def audit(root: Root | Path, include_cli=True, contamination_check=None, lookup=None):
    if not isinstance(root, Root):
        root = Root(root)
    ctx = Context(root)
    findings = []
    by_detector = {}
    for detector_id, func in DETECTORS:
        if detector_id == "D12" and contamination_check is False:
            by_detector[detector_id] = []
            continue
        try:
            items = func(ctx)
        except Exception as error:  # a detector must never hide the others
            items = [finding(detector_id, "detector_error",
                             f"检测器执行失败：{type(error).__name__}: {error}")]
        by_detector[detector_id] = items
        findings.extend(items)
    cli_report = None
    if include_cli:
        cli_findings, cli_report = cli_checks(ctx, lookup=lookup)
        by_detector["D13"] = cli_findings
        findings.extend(cli_findings)
    for warning in ctx.warnings:
        findings.append(finding("D9", "load_warning", warning, severity="warning"))

    violations = [f for f in findings if f["severity"] == "violation"]
    warnings = [f for f in findings if f["severity"] != "violation"]
    summary = {
        "violations": len(violations),
        "warnings": len(warnings),
        "by_category": {},
        "by_detector": {d: {"category": CATEGORIES[d],
                            "violations": sum(1 for f in by_detector.get(d, [])
                                              if f["severity"] == "violation"),
                            "warnings": sum(1 for f in by_detector.get(d, [])
                                            if f["severity"] != "violation"),
                            "kinds": dict(Counter(f["kind"] for f in by_detector.get(d, [])))}
                        for d in CATEGORIES},
    }
    for item in findings:
        if item["severity"] != "violation":
            continue
        summary["by_category"][item["category"]] = summary["by_category"].get(item["category"], 0) + 1
    # fix-04 D01：报告必须带批次元数据，供告警分流与对账验证「同一次收尾、同一批运行、同一批输入」
    run_ids = sorted(ctx.runs)
    batch = {
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "run_set_digest": hashlib.sha256("\n".join(run_ids).encode()).hexdigest(),
        "latest_run_digest": hashlib.sha256(
            "\n".join(sorted(ctx.latest.values())).encode()).hexdigest(),
        "plan_digest": hashlib.sha256("\n".join(
            sorted(f"{k}:{v}" for k, v in getattr(ctx, "plan_digests", {}).items())
        ).encode()).hexdigest() if getattr(ctx, "plan_digests", None) else None,
        "claims_digest": hashlib.sha256("\n".join(sorted(ctx.claims_by_id)).encode()).hexdigest(),
    }
    report = {
        "schema": "checks/semantic/1",
        "generated_utc": batch["generated_utc"],
        "batch": batch,
        "target": TARGET,
        "root": str(root.path),
        "declared_synthetic": root.declared_synthetic,
        "scope": {
            "packages": len(ctx.plan_packages),
            "planned_cases": len(ctx.plans),
            "sealed_runs": len(ctx.runs),
            "latest_runs": len(ctx.latest),
            "latest_records": sum(len(ctx.runs[r].records) for r in ctx.latest.values()),
            "claims": len(ctx.claims_by_id),
            "index": str(root.index_path) if ctx.index is not None else None,
        },
        "summary": summary,
        "findings": findings,
        "cli": cli_report,
        "exit_code": 1 if violations else 0,
    }
    if ctx.index is not None:
        ctx.index.close()
    return report


_AUDIT_CACHE = {}


def audit_cached(root: Root | Path, include_cli=True):
    key = (str(root.path if isinstance(root, Root) else root), include_cli)
    if key not in _AUDIT_CACHE:
        _AUDIT_CACHE[key] = audit(root, include_cli=include_cli)
    return _AUDIT_CACHE[key]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--no-cli", action="store_true", help="跳过 lookup.py 契约检查")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    report = audit(args.root, include_cli=not args.no_cli)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not args.quiet:
        print(f"语义审计：{report['scope']['latest_records']} 条最新记录、"
              f"{report['scope']['claims']} 条结论、{report['scope']['sealed_runs']} 次运行")
        for detector, info in report["summary"]["by_detector"].items():
            print(f"  {detector} {info['category']:<28} 违规 {info['violations']:>4}  警告 {info['warnings']:>4}"
                  + (f"  {info['kinds']}" if info["kinds"] else ""))
        print(f"违规合计 {report['summary']['violations']}，警告 {report['summary']['warnings']}"
              f"，报告 {args.out}")
    return report["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
