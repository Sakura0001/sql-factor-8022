"""把语义告警分流为三类后续队列，并为每条告警给出**逐项**替代证据或「无替代证据」。

    python3 -m tools.warnings_triage

输入：
  checks/reports/semantic-8022.json   当前语义审计报告（只读；本脚本不重跑 checks.semantic）
  plans/8022/*.json                    用例定义（DDL、绑定、角色）
  evidence/mysql-8.0.22/**             各包**最新完整封存运行**（lab.mysql8022.integrity.complete_runs）
  claims/8022/*.json                   结论文本与引用（只读）

输出：
  reviews/warnings-triage-8022/warnings.tsv   每行含分类、覆盖处置与替代证据列
  reviews/warnings-triage-8022/README.md     分类口径与统计
  reviews/fix-03/batch1/warnings-recheck.md  原 36 个自动覆盖项的逐项处置表

分类（只描述「需要做什么」，不要求清零告警）：
  declaration_ok      仅声明合理：结论范围已限定为声明级，或告警要求的行为证据
                      已由**逐项**替代证据提供，无需新增断言。
  strengthen_behavior 应补行为：告警要求的行为证据在当前语料中不存在，需要补测。
  false_positive_tbd  误报待核：检测器触发词与该命题不对应（元数据列名、否定语境、
                      交叉引用句、手册引用段，或约束不在主体列上），需人工确认口径。

覆盖处置（与分类正交）：
  已覆盖      存在同类型、同对象、且实际观察到告警所要求证据的替代用例。
  待测        该对象在语料中只有声明、没有任何行为断言，必须补测。
  无替代证据  该对象有行为断言，但缺少告警要求的那一类证据，且没有合格的替代用例。

硬规则：无映射不得标记已覆盖；分区键与 context-trigger-new-old.0026 保留待测。
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from checks.semantic import SUBSTANTIVE_KEYS, claim_text  # noqa: E402
from lab.mysql8022.integrity import complete_runs  # noqa: E402

REPORT = ROOT / "checks" / "reports" / "semantic-8022.json"
CLAIMS = ROOT / "claims" / "8022"
PLANS = ROOT / "plans" / "8022"
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
OUT = ROOT / "reviews" / "warnings-triage-8022"
RECHECK = ROOT / "reviews" / "fix-03" / "batch1" / "warnings-recheck.md"
LEGACY_RECHECK = ROOT / "reviews" / "audit-8022-20261215" / "recheck-warnings.tsv"

BINARY_PACKAGES = {"T-type-binary", "T-type-varbinary", "T-binary-width",
                   "T-binary-varwidth", "T-binary-padding"}
# 修复前的自动覆盖规则（用于重算「原 36 项」，与审计重核表交叉核对）
LEGACY_BEHAVIOR_CONTEXTS = ("context-foreign-key", "context-index-unique", "context-primary-key",
                            "context-auto-increment", "context-trigger-new-old",
                            "context-generated-virtual-target", "context-generated-stored-target",
                            "context-generated-source", "context-partition-key")

INFRA_PHASES = ("reset", "session", "cleanup")
NULLNESS_SQL = re.compile(r"IS\s+(NOT\s+)?NULL", re.IGNORECASE)
CREATE_TABLE_RE = re.compile(
    r"CREATE\s+(?:TEMPORARY\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([`\"\w]+)\s*\((.*)\)"
    r"\s*(?:ENGINE|PARTITION|;|$)", re.IGNORECASE | re.DOTALL)
TRIGGER_RE = re.compile(r"CREATE\s+TRIGGER\b", re.IGNORECASE)
PARTITION_RE = re.compile(r"\bPARTITION\s+BY\b", re.IGNORECASE)
COLUMN_DEF_RE = re.compile(r"^\s*[`\"]?(\w+)[`\"]?\s+(\w+)")
TABLE_CLAUSE_RE = re.compile(
    r"^\s*(PRIMARY\s+KEY|UNIQUE\s+(?:KEY|INDEX)?|KEY|INDEX|CONSTRAINT|FOREIGN\s+KEY|CHECK|"
    r"FULLTEXT|SPATIAL)\b", re.IGNORECASE)
SEGMENT_SPLIT = re.compile(r"[。\n；]")

BEHAVIOR_OBJECT_KINDS = {"primary_key", "unique", "unique_prefix", "index", "prefix_index",
                         "foreign_key", "generated", "trigger", "partition", "auto_increment"}
CONSTRAINT_OBJECT_KINDS = {"primary_key", "unique", "unique_prefix", "index", "prefix_index",
                           "foreign_key"}
NEGATION_RE = re.compile(r"(无显式|无非|无|非|不|未)\s*$")
CROSS_REFERENCE_RE = re.compile(r"见各自")
MANUAL_RE = re.compile(r"^\s*手册")

BUCKETS = ("declaration_ok", "strengthen_behavior", "false_positive_tbd", "out_of_scope")
BUCKET_LABELS = {
    "declaration_ok": "仅声明合理",
    "strengthen_behavior": "应补行为",
    "false_positive_tbd": "误报待核",
    "out_of_scope": "本轮范围外（未建模的检测器）",
}
# 本脚本建模的检测器种类；其余种类如实单列，不塞进三类统计
MODELLED_KINDS = ("declaration_scope_only_empty_criterion",
                  "constraint_noun_without_rejection", "constraint_claim_without_rejection",
                  "constraint_claim_declared_acceptance_only",
                  "trigger_only_nullness_asserted", "trigger_value_not_asserted")
AUDIT_WARNINGS = ROOT / "reviews" / "audit-8022-20261215" / "warnings.tsv"
COVERAGE_LABELS = {"covered": "已覆盖", "pending": "待测", "none": "无替代证据"}
NO_EVIDENCE = "无替代证据"


# --------------------------------------------------------------------- 载入
SOURCE_META = {}


def load_report():
    raw = REPORT.read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    # fix-04 D01：记录来源报告摘要与批次，供对账确认「同一次收尾、同一批运行」
    SOURCE_META.update({
        "report_path": str(REPORT),
        "report_sha256": hashlib.sha256(raw).hexdigest(),
        "report_generated_utc": doc.get("generated_utc"),
        "batch": doc.get("batch"),
        "warning_count": sum(1 for f in doc.get("findings", []) if f.get("severity") == "warning"),
    })
    findings = [f for f in doc.get("findings", []) if f.get("severity") == "warning"]
    for finding in findings:
        finding["_report_generated_utc"] = doc.get("generated_utc")
    return findings


def load_claims():
    claims, cited = {}, defaultdict(set)
    for path in sorted(CLAIMS.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for claim in doc.get("claims", []):
            claim_id = claim["claim_id"]
            claims[claim_id] = claim
            for ref in claim.get("evidence", []):
                for case_id in ref.get("case_ids", []):
                    cited[case_id].add(claim_id)
    return claims, cited


def load_plans():
    plans, cases = {}, {}
    for path in sorted(PLANS.glob("*.json")):
        plan = json.loads(path.read_text(encoding="utf-8"))
        plans[plan["package"]] = plan
        for case in plan["cases"]:
            cases[case["case_id"]] = case
    return plans, cases


def load_runs():
    """各包最新完整封存运行；抽样/未完成运行一律排除。"""
    records, runs = {}, {}
    for package in sorted(PLANS.glob("*.json")):
        name = package.stem
        base = EVIDENCE / name
        if not base.is_dir():
            continue
        complete = complete_runs(base, current=False)
        if not complete:
            continue
        run = complete[-1]
        runs[name] = run
        for line in (run / "cases.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                record["_run_id"] = run.name
                records[record["case_id"]] = record
    return records, runs


# --------------------------------------------------------------------- 对象签名
def case_steps(case):
    return case.get("steps") or []


def _split_top_level(body):
    items, depth, current = [], 0, []
    for char in body:
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        if char == "," and depth == 0:
            items.append("".join(current))
            current = []
        else:
            current.append(char)
    if current:
        items.append("".join(current))
    return items


def _index_columns(text):
    """解析 (b) / (a, b) / (b(2)) 形式的索引列，返回 (列名元组, 前缀长度或 None)。"""
    match = re.search(r"\(([^)]*)\)", text)
    if not match:
        return (), None
    columns, prefix = [], None
    for item in _split_top_level(match.group(1)):
        item = item.strip().strip('`"')
        if not item:
            continue
        inner = re.match(r"^(\w+)\s*\(\s*(\d+)\s*\)$", item)
        if inner:
            columns.append(inner.group(1).lower())
            prefix = int(inner.group(2))
        else:
            columns.append(item.lower())
    return tuple(columns), prefix


def _column_def(item):
    """列定义 -> (列名, 声明类型如 BINARY(4))；不是列定义返回 None。"""
    match = COLUMN_DEF_RE.match(item)
    if not match:
        return None
    name, typeword = match.group(1).lower(), match.group(2).upper()
    length = re.match(r"\s*\(\s*([\d,\s]+?)\s*\)", item[match.end(2):])
    typestr = f"{typeword}({length.group(1).replace(' ', '')})" if length else typeword
    return name, typestr


def case_objects(case):
    """用例声明的全部对象签名（约束、索引、外键、生成列、触发器、分区等）。

    签名包含列的**声明类型**，因此 BINARY(4) 与 VARBINARY(4)、子列 BINARY(4) 与
    BINARY(8) 不会互相匹配；外键签名包含父表、父列类型与 ON DELETE / ON UPDATE 动作。
    """
    columns, statements, objects, triggers = {}, [], set(), []
    for step in case_steps(case):
        sql = step.get("sql") or ""
        if TRIGGER_RE.search(sql):
            triggers.append(re.sub(r"\s+", " ", sql).strip())
        match = CREATE_TABLE_RE.search(sql)
        if not match:
            continue
        table = match.group(1).strip('`"').lower()
        statements.append((table, match.group(2), re.sub(r"\s+", " ", sql).strip()))
        for item in _split_top_level(match.group(2)):
            text = item.strip()
            if TABLE_CLAUSE_RE.match(text):
                continue
            defined = _column_def(text)
            if defined:
                columns[(table, defined[0])] = defined[1]
    # 触发器对象 = 触发器语句 + 其所在表的建表语句：表定义不同就不是同一个对象
    table_ddl = {table: ddl for table, _body, ddl in statements}
    for sql in triggers:
        match = re.search(r"\bON\s+[`\"]?(\w+)[`\"]?", sql, re.IGNORECASE)
        objects.add(("trigger", sql, table_ddl.get(match.group(1).lower(), "") if match else ""))

    def typed(table, names):
        return tuple((name, columns.get((table, name), "")) for name in names)

    for table, body, sql in statements:
        for item in _split_top_level(body):
            text = item.strip()
            upper = text.upper()
            if upper.startswith("PRIMARY KEY"):
                names, _ = _index_columns(text)
                objects.add(("primary_key", table, typed(table, names)))
            elif upper.startswith("UNIQUE"):
                names, prefix = _index_columns(text)
                objects.add(("unique_prefix", table, typed(table, names), prefix) if prefix
                            else ("unique", table, typed(table, names)))
            elif upper.startswith(("KEY ", "INDEX ")):
                names, prefix = _index_columns(text)
                objects.add(("prefix_index", table, typed(table, names), prefix) if prefix
                            else ("index", table, typed(table, names)))
            elif upper.startswith(("CONSTRAINT", "FOREIGN KEY")):
                child = re.search(r"FOREIGN\s+KEY\s*\(([^)]*)\)", text, re.IGNORECASE)
                parent = re.search(r"REFERENCES\s+[`\"]?(\w+)[`\"]?\s*\(([^)]*)\)", text, re.IGNORECASE)
                if child and parent:
                    on_delete = re.search(r"ON\s+DELETE\s+(CASCADE|RESTRICT|SET\s+NULL|NO\s+ACTION)",
                                          text, re.IGNORECASE)
                    on_update = re.search(r"ON\s+UPDATE\s+(CASCADE|RESTRICT|SET\s+NULL|NO\s+ACTION)",
                                          text, re.IGNORECASE)
                    parent_table = parent.group(1).lower()
                    objects.add(("foreign_key", table,
                                 typed(table, tuple(c.strip().lower() for c in child.group(1).split(","))),
                                 parent_table,
                                 typed(parent_table, tuple(c.strip().lower() for c in parent.group(2).split(","))),
                                 (on_delete.group(1).upper().replace("  ", " ") if on_delete else "RESTRICT"),
                                 (on_update.group(1).upper().replace("  ", " ") if on_update else "RESTRICT")))
            else:
                defined = _column_def(text)
                if not defined:
                    continue
                name, typestr = defined
                if re.search(r"\bPRIMARY\s+KEY\b", upper):
                    objects.add(("primary_key", table, ((name, typestr),)))
                if re.search(r"\bUNIQUE\b", upper):
                    objects.add(("unique", table, ((name, typestr),)))
                if "AUTO_INCREMENT" in upper:
                    objects.add(("auto_increment", table, name, typestr))
                if re.search(r"\bDEFAULT\b", upper):
                    objects.add(("default", table, name, typestr))
                generated = re.search(r"GENERATED\s+ALWAYS\s+AS\s*\(.*\)\s*(VIRTUAL|STORED)",
                                      text, re.IGNORECASE | re.DOTALL)
                if generated:
                    objects.add(("generated", table, name, typestr, generated.group(1).upper()))
        if PARTITION_RE.search(sql):
            objects.add(("partition", table))
    return objects


def object_table(signature):
    """对象签名所属的表名（用于要求证据步骤确实作用在该表上）。"""
    kind = signature[0]
    if kind == "trigger":
        match = re.search(r"\bON\s+[`\"]?(\w+)[`\"]?", signature[1], re.IGNORECASE)
        return match.group(1).lower() if match else ""
    return signature[1] if len(signature) > 1 and isinstance(signature[1], str) else ""


def object_refs(signature):
    """证据步骤必须涉及的表名集合与变量集合。"""
    if signature[0] == "trigger":
        sql = signature[1]
        tables = set(re.findall(r"\b(?:ON|INTO|FROM)\s+[`\"]?(\w+)[`\"]?", sql, re.IGNORECASE))
        targets = tuple(sorted({"@" + name for name in
                                re.findall(r"SET\s+@(\w+)\s*=", sql, re.IGNORECASE)}))
        return {name.lower() for name in tables}, targets
    tables = {object_table(signature)} if object_table(signature) else set()
    if signature[0] == "foreign_key":
        tables.add(signature[3])
    return {name for name in tables if name}, ()


def signature_text(signature):
    kind = signature[0]
    if kind == "trigger":
        return f"触发器 {signature[1][:80]}（表定义 {signature[2][:80]}）"
    if kind == "foreign_key":
        child = ", ".join(f"{name} {typ}" for name, typ in signature[2])
        parent = ", ".join(f"{name} {typ}" for name, typ in signature[4])
        return (f"外键 {signature[1]}({child}) → {signature[3]}({parent})"
                f"（ON DELETE {signature[5]}，ON UPDATE {signature[6]}）")
    if kind == "partition":
        return f"分区 {signature[1]}"
    if kind == "generated":
        return f"{signature[4]} 生成列 {signature[1]}.{signature[2]} {signature[3]}"
    if kind == "auto_increment":
        return f"自增列 {signature[1]}.{signature[2]} {signature[3]}"
    if kind == "default":
        return f"DEFAULT（{signature[1]}.{signature[2]} {signature[3]}）"
    if kind in ("prefix_index", "unique_prefix"):
        cols = ", ".join(f"{name} {typ}" for name, typ in signature[2])
        return f"{kind} {signature[1]}({cols}) 前缀 {signature[3]}"
    cols = ", ".join(f"{name} {typ}" for name, typ in signature[2])
    return f"{kind} {signature[1]}({cols})"


def subject_info(case):
    """主体列的 (类型名, 引用, 声明)。"""
    binding = next((b for b in (case.get("bindings") or []) if b.get("primary")), None)
    if binding is None:
        binding = next((b for b in (case.get("bindings") or []) if b.get("entity_kind") == "column"), {})
    ref = (binding.get("entity_ref") or "").strip()
    decl = binding.get("decl") or ""
    key = tuple(part.lower() for part in ref.split(".")) if "." in ref else None
    for step in case_steps(case):
        match = CREATE_TABLE_RE.search(step.get("sql") or "")
        if not match or not key:
            continue
        table = match.group(1).strip('`"').lower()
        for item in _split_top_level(match.group(2)):
            defined = _column_def(item.strip())
            if defined and (table, defined[0]) == key:
                return defined[1].split("(")[0], ref, decl
    found = re.search(r"\b([A-Za-z][A-Za-z0-9_]*)", decl)
    return (found.group(1).upper() if found else ""), ref, decl


def case_ddl_text(case):
    return " / ".join((step.get("sql") or "").strip() for step in case_steps(case)
                      if step.get("phase") == "define")


def case_write_text(case):
    return " / ".join((step.get("sql") or "").strip() for step in case_steps(case)
                      if step.get("phase") == "write")


# --------------------------------------------------------------------- 证据
def substantive(step):
    expected = step.get("expected")
    if not isinstance(expected, dict) or not expected:
        return False
    if any(key in expected for key in SUBSTANTIVE_KEYS):
        return True
    errno = expected.get("errno")
    return isinstance(errno, int) and errno != 0


def usable(step):
    return not step.get("skipped") and step.get("verdict") != "skipped"


def main_steps(record):
    return [s for s in (record.get("steps") or []) if s.get("phase") not in INFRA_PHASES]


# 证据必须作用在对象所属表上，且不能是 DDL 声明步骤本身：
# 声明被接受或被拒绝都不是「约束被执行 / 触发器读回值」的证据。
EVIDENCE_PHASES = {
    "behavior": {"write", "read", "observe"},
    "rejection": {"write"},
    "value": {"read", "observe"},
}


def evidence_step(record, demand, tables=(), tokens=()):
    """返回满足告警所要求证据类型的步骤；没有则返回 None。

    步骤必须作用在该对象的表（或触发器写入的表 / 赋值的用户变量）上，
    且不能是 DDL 声明步骤本身。
    """
    for step in main_steps(record):
        if not usable(step) or step.get("phase") not in EVIDENCE_PHASES[demand]:
            continue
        sql = step.get("sql") or ""
        if tables and not any(re.search(rf"\b{re.escape(name)}\b", sql, re.IGNORECASE)
                              for name in tables):
            if not any(token in sql for token in tokens):
                continue
        if demand == "rejection":
            if (step.get("errno") and step.get("error_kind") != "environment"
                    and step.get("verdict") == "match" and substantive(step)):
                return step
        elif demand == "value":
            if substantive(step) and not NULLNESS_SQL.search(sql):
                return step
        else:
            if substantive(step):
                return step
    return None


def demand_of(kind):
    if kind.startswith("constraint_"):
        return "rejection"
    if kind.startswith("trigger_"):
        return "value"
    return "behavior"


def describe_step(step):
    sql = re.sub(r"\s+", " ", (step.get("sql") or "")).strip()
    if step.get("errno"):
        expected = step.get("expected") or {}
        return (f"{sql} 被拒绝（errno={step.get('errno')}，"
                f"error_class={expected.get('error_class', '未声明')}）")
    expected = step.get("expected") or {}
    keys = [key for key in expected if key in SUBSTANTIVE_KEYS]
    return f"{sql} 的判据 {', '.join(keys) or '非空判据'}"


NOUN_OBJECT_KINDS = {
    "主键": {"primary_key"},
    "唯一索引": {"unique", "unique_prefix"},
    "唯一键": {"unique", "unique_prefix"},
    "唯一约束": {"unique", "unique_prefix"},
    "UNIQUE": {"unique", "unique_prefix"},
    "外键": {"foreign_key"},
    "FOREIGN KEY": {"foreign_key"},
    "约束": {"primary_key", "unique", "unique_prefix", "index", "prefix_index", "foreign_key"},
    "CHECK": set(),
    "CHECK 约束": set(),
}


def target_kinds(finding):
    """这条告警指向的对象种类：按检测器触发词收窄，避免拿无关对象当替代。"""
    kind = finding.get("kind") or ""
    if kind.startswith("trigger_"):
        return {"trigger"}
    if kind.startswith("constraint_"):
        nouns = (finding.get("detail") or {}).get("constraint_nouns") or []
        kinds = set()
        for noun in nouns:
            kinds |= NOUN_OBJECT_KINDS.get(noun.upper() if noun.isascii() else noun,
                                           CONSTRAINT_OBJECT_KINDS)
        return kinds or CONSTRAINT_OBJECT_KINDS
    return BEHAVIOR_OBJECT_KINDS


# --------------------------------------------------------------------- 触发词语境
def occurrence_context(text, token, start):
    before = text[max(0, start - 6):start]
    if token.upper() == "UNIQUE" and re.search(r"NON_\s*$", text[:start], re.IGNORECASE):
        return "metadata_column"
    if NEGATION_RE.search(before):
        return "negated"
    segment_start = max((text.rfind(sep, 0, start) for sep in "。\n；"), default=-1) + 1
    segment_end = min((pos for pos in (text.find(sep, start) for sep in "。\n；") if pos != -1),
                      default=len(text))
    segment = text[segment_start:segment_end]
    if CROSS_REFERENCE_RE.search(segment):
        return "cross_reference"
    if MANUAL_RE.match(segment):
        return "manual_citation"
    return "asserted"


def token_contexts(text, token):
    contexts = []
    for match in re.finditer(re.escape(token), text):
        contexts.append(occurrence_context(text, token, match.start()))
    return contexts or ["asserted"]


def trigger_tokens(finding):
    """检测器触发本条告警的词：动词类看 enforcement_words，名词类看 constraint_nouns。"""
    detail = finding.get("detail") or {}
    kind = finding.get("kind") or ""
    if kind == "constraint_noun_without_rejection":
        return list(detail.get("constraint_nouns") or [])
    return list(detail.get("enforcement_words") or [])


def non_asserting_reason(finding, claim, item_cases, subject_columns):
    """若检测器触发词全部落在非主张语境，返回 (原因, 命中规则)；否则返回 None。"""
    tokens = trigger_tokens(finding)
    if not tokens:
        return None
    text = claim_text(claim) if claim else ""
    rules = []
    for token in tokens:
        contexts = token_contexts(text, token) if text else ["asserted"]
        if all(context != "asserted" for context in contexts):
            rules.append(f"{token}→{'/'.join(sorted(set(contexts)))}")
    if rules and len(rules) == len(tokens):
        return "；".join(rules), "token_context"
    if finding.get("kind") == "constraint_noun_without_rejection":
        on_subject = any(signature[0] in CONSTRAINT_OBJECT_KINDS
                         and any(name in subject_columns for name, _type in signature[2])
                         for case in item_cases for signature in case_objects(case))
        if not on_subject:
            return (f"{'/'.join(tokens)} 指向的约束不在主体列上（主体列没有约束对象）",
                    "not_on_subject_column")
    return None


SET_VAR_RE = re.compile(r"^\s*SET\s+@(\w+)\s*=", re.IGNORECASE)


def d5_setup_step_reason(finding, record):
    """检测器把「初始化用户变量」的步骤当成触发器读回步骤时，属检测器口径问题。"""
    if record is None or not (finding.get("kind") or "").startswith("trigger_"):
        return None
    step_id = finding.get("step_id")
    step = next((s for s in main_steps(record) if s.get("step_id") == step_id), None)
    if step is None:
        return None
    match = SET_VAR_RE.match(step.get("sql") or "")
    if not match:
        return None
    var = "@" + match.group(1)
    for other in main_steps(record):
        if other is step or not usable(other):
            continue
        sql = other.get("sql") or ""
        if var in sql and substantive(other) and not NULLNESS_SQL.search(sql):
            setup_sql = re.sub(r"\s+", " ", step.get("sql") or "").strip()
            return (f"检测器把初始化步骤 `{setup_sql}` 当作读回步骤；"
                    f"同用例的 {other.get('step_id')} 已用实质判据断言 {var} 的值"
                    f"（规则 setup_step_not_readback），需人工确认口径")
    return None


# --------------------------------------------------------------------- 替代证据
class SubstituteFinder:
    """按「同类型 + 同对象定义 + 实际观察到所需证据」查找替代用例。"""

    def __init__(self, plan_cases, records):
        self.plan_cases = plan_cases
        self.records = records
        self.index = defaultdict(list)
        self.subjects = {}
        self.deep = set()
        for case_id, case in plan_cases.items():
            self.subjects[case_id] = subject_info(case)
            if any(".deep-" in fid for fid in (case.get("factors") or {})):
                self.deep.add(case_id)
            for signature in case_objects(case):
                self.index[signature].append(case_id)

    def _candidates(self, signatures, subject_type, item_case_ids, demand):
        for signature in sorted(signatures, key=lambda item: (item[0], str(item[1:]))):
            tables, tokens = object_refs(signature)
            for case_id in sorted(self.index.get(signature, [])):
                if case_id in item_case_ids:
                    continue
                record = self.records.get(case_id)
                if record is None or record.get("terminal_state") != "as_expected":
                    continue
                type_name = self.subjects.get(case_id, ("", "", ""))[0]
                if subject_type and type_name and type_name != subject_type:
                    continue
                step = evidence_step(record, demand, tables, tokens)
                if step is None:
                    continue
                yield case_id, self.plan_cases[case_id], record, step, signature

    def find(self, item_case_ids, subject_type, signatures, demand):
        """返回 (case_id, case, record, step, signature) 或 None；优先深度样板用例。"""
        for deep_only in (True, False):
            for candidate in self._candidates(signatures, subject_type, item_case_ids, demand):
                if deep_only and candidate[0] not in self.deep:
                    continue
                return candidate
        return None

    def any_behavior_on_object(self, signatures, subject_type):
        """该对象在语料中是否存在任何行为断言（含本项自身用例）。"""
        for signature in signatures:
            tables, tokens = object_refs(signature)
            demand = "value" if signature[0] == "trigger" else "behavior"
            for case_id in self.index.get(signature, []):
                record = self.records.get(case_id)
                if record is None:
                    continue
                type_name = self.subjects.get(case_id, ("", "", ""))[0]
                if subject_type and type_name and type_name != subject_type:
                    continue
                if evidence_step(record, demand, tables, tokens) is not None:
                    return True
        return False


def item_case_ids(finding, claims, plan_cases):
    if finding.get("case_id"):
        return [finding["case_id"]]
    claim = claims.get(finding.get("claim_id") or "")
    if not claim:
        return []
    ids = []
    for ref in claim.get("evidence", []):
        for case_id in ref.get("case_ids", []):
            if case_id not in ids:
                ids.append(case_id)
    return ids


def legacy_covered(finding):
    """修复前的自动覆盖规则（包名 + 关键词），用于重算原 36 项。"""
    kind = finding.get("kind")
    package = finding.get("package") or ""
    ref = finding.get("case_id") or finding.get("claim_id") or ""
    scenario = ref.split(".")[-2] if ref.count(".") >= 2 else ""
    if package not in BINARY_PACKAGES:
        return False
    if kind == "declaration_scope_only_empty_criterion":
        return any(scenario.startswith(context) for context in LEGACY_BEHAVIOR_CONTEXTS)
    if kind in ("constraint_noun_without_rejection", "constraint_claim_without_rejection",
                "constraint_claim_declared_acceptance_only"):
        return True
    return kind in ("trigger_only_nullness_asserted", "trigger_value_not_asserted")


def classify(finding, item_cases, substitute, pending, false_positive):
    kind = finding.get("kind") or ""
    if kind not in MODELLED_KINDS:
        return ("out_of_scope",
                f"本轮未建模的检测器种类（{finding.get('detector')} / {kind}），"
                "不计入三类统计，需另行建立口径")
    if false_positive:
        return "false_positive_tbd", false_positive
    if kind == "declaration_scope_only_empty_criterion":
        if substitute is not None:
            return "declaration_ok", "告警要求的行为断言已由逐项替代证据提供，本用例保留声明级断言"
        if pending:
            return "strengthen_behavior", "该上下文的行为断言在语料中不存在，需要补测"
        return "declaration_ok", "声明级验证，引用它的结论已限定为「声明被接受」，无需行为断言"
    if kind.startswith("constraint_"):
        if substitute is not None:
            return "declaration_ok", "告警要求的拒绝证据已由同对象替代用例提供，无需新增断言"
        return "strengthen_behavior", "结论提到约束术语但没有拒绝证据，且语料中没有同对象替代用例"
    if kind.startswith("trigger_"):
        if substitute is not None:
            return "declaration_ok", "同一触发器对象的值断言已由替代用例提供"
        return "strengthen_behavior", "触发器只断言是否为空或读回步骤没有判据，需要补实际值与触发次数断言"
    return ("out_of_scope",
            f"本轮未建模的检测器种类（{finding.get('detector')} / {kind}），"
            "不计入三类统计，需另行建立口径")  # 兜底：MODELLED_KINDS 之外的种类


def main():
    import argparse
    global REPORT, OUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=REPORT,
                        help="语义审计报告（默认 checks/reports/semantic-8022.json）")
    parser.add_argument("--out", type=Path, default=OUT, help="输出目录")
    args = parser.parse_args()
    REPORT, OUT = args.report, args.out
    findings = load_report()
    claims, _cited = load_claims()
    _plans, plan_cases = load_plans()
    records, _runs = load_runs()
    finder = SubstituteFinder(plan_cases, records)

    rows = []
    for finding in findings:
        claim = claims.get(finding.get("claim_id") or "")
        ids = item_case_ids(finding, claims, plan_cases)
        item_cases = [plan_cases[cid] for cid in ids if cid in plan_cases]
        subject_type, subject_columns = "", set()
        for case in item_cases:
            type_name, ref, _decl = subject_info(case)
            subject_type = subject_type or type_name
            if "." in ref:
                subject_columns.add(ref.split(".")[-1].lower())
        demand = demand_of(finding.get("kind") or "")
        kinds = target_kinds(finding)
        item_signatures = {signature for case in item_cases
                           for signature in case_objects(case) if signature[0] in kinds}

        false_positive = None
        if (finding.get("kind") or "").startswith("constraint_"):
            result = non_asserting_reason(finding, claim, item_cases, subject_columns)
            if result:
                false_positive = (f"检测器触发词与命题不对应：{result[0]}（规则 {result[1]}），需人工确认口径")
        if false_positive is None and (finding.get("kind") or "").startswith("trigger_"):
            false_positive = d5_setup_step_reason(finding, records.get(finding.get("case_id") or ""))

        # 误报待核的项不申请深度覆盖：不查替代证据，避免把「口径问题」伪装成「已覆盖」。
        substitute = None if false_positive else finder.find(ids, subject_type, item_signatures, demand)
        behavior_signatures = {s for s in item_signatures if s[0] in BEHAVIOR_OBJECT_KINDS}
        pending = False
        if substitute is None and behavior_signatures and not false_positive:
            pending = not finder.any_behavior_on_object(behavior_signatures, subject_type)

        bucket, reason = classify(finding, item_cases, substitute, pending, false_positive)
        if bucket == "out_of_scope":
            substitute, pending = None, False
        coverage = "covered" if substitute is not None else ("pending" if pending else "none")

        row = {
            "detector": finding.get("detector"),
            "kind": finding.get("kind"),
            "package": finding.get("package", ""),
            "reference": finding.get("case_id") or finding.get("claim_id") or "",
            # fix-05 05-06：保留告警自身的 step_id，供对账区分同一条 reference 的多条告警
            "step_id": finding.get("step_id") or "",
            "bucket": bucket,
            "reason": reason,
            "message": (finding.get("message") or "")[:160],
            "coverage": coverage,
            "substitute_case_id": NO_EVIDENCE,
            "substitute_step_id": NO_EVIDENCE,
            "substitute_run_id": NO_EVIDENCE,
            "substitute_proposition": NO_EVIDENCE,
            "condition_diff": NO_EVIDENCE,
            "coverage_reason": NO_EVIDENCE,
        }
        if substitute is not None:
            case_id, case, record, step, signature = substitute
            item_ddl = " / ".join(case_ddl_text(c) for c in item_cases)
            item_write = " / ".join(case_write_text(c) for c in item_cases)
            row.update({
                "substitute_case_id": case_id,
                "substitute_step_id": step.get("step_id") or NO_EVIDENCE,
                "substitute_run_id": record.get("_run_id", ""),
                "substitute_proposition": describe_step(step),
                "condition_diff": (f"同一对象定义：{signature_text(signature)}；"
                                   f"原项 DDL：{item_ddl[:180]}；替代 DDL：{case_ddl_text(case)[:180]}；"
                                   f"原项写入：{item_write[:120] or '（无写入步骤）'}；"
                                   f"替代写入：{case_write_text(case)[:120] or '（无写入步骤）'}"),
                "coverage_reason": (
                    f"同一 {subject_type} 主体列上存在完全相同的对象定义；替代用例终态 as_expected，"
                    f"在上述步骤实际观察到告警要求的"
                    f"{ {'rejection': '拒绝', 'value': '值断言', 'behavior': '行为判据'}[demand] }证据。"
                    "替代证据只覆盖该对象定义与该步骤的条件，不证明原命题之外的条件。"),
            })
        elif false_positive is not None:
            row["coverage_reason"] = "触发词与命题不对应，本项不申请深度覆盖；不得标记已覆盖"
        else:
            row["coverage_reason"] = ("该对象在语料中只有声明、没有任何行为断言，必须补测"
                                      if pending else
                                      "没有找到同类型、同对象定义且实际观察到所需证据的替代用例")
        rows.append(row)

    write_outputs(rows, findings)
    print(json.dumps({
        "warnings": len(rows),
        "buckets": dict(Counter(r["bucket"] for r in rows)),
        "coverage": dict(Counter(r["coverage"] for r in rows)),
    }, ensure_ascii=False))
    return 0


def write_outputs(rows, findings):
    OUT.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys())
    with (OUT / "warnings.tsv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: str(value).replace("\t", " ").replace("\n", " ")
                             for key, value in row.items()})

    buckets = Counter(r["bucket"] for r in rows)
    coverage = Counter(r["coverage"] for r in rows)
    by_kind = Counter((r["detector"], r["kind"]) for r in rows)
    generated = findings[0].get("_report_generated_utc") if findings else ""
    lines = ["# 语义告警分流（fix-03 任务 08）", "",
             "- 来源：`checks/reports/semantic-8022.json`（当前语义审计报告，只读）。",
             f"- 报告生成时间：{generated}（报告被重新生成时，本表随之变化）。",
             f"- 告警总数：{len(rows)}（检测命中数，不是缺陷数；不要求清零）。", "",
             "## 分类统计", ""]
    for bucket in BUCKETS:
        lines.append(f"- `{bucket}`（{BUCKET_LABELS[bucket]}）：{buckets.get(bucket, 0)}")
    if buckets.get("out_of_scope"):
        lines.append(f"- `out_of_scope`（{BUCKET_LABELS['out_of_scope']}）：{buckets['out_of_scope']}"
                     "——不计入上面三类，详见 `reviews/fix-03/batch1/warnings-recheck.md` 的报告漂移一节")
    lines += ["", "## 覆盖处置统计", ""]
    for key, label in COVERAGE_LABELS.items():
        lines.append(f"- {label}（`{key}`）：{coverage.get(key, 0)}")
    lines += ["", "## 按检测器", ""]
    for (detector, kind), count in by_kind.most_common():
        lines.append(f"- {detector} / {kind}：{count}")
    lines += ["", "## 分类口径", "",
              "- `declaration_ok`（仅声明合理）：结论范围已限定为声明级，或告警要求的行为证据"
              "已由**逐项**替代证据提供，无需新增断言。",
              "- `strengthen_behavior`（应补行为）：告警要求的行为证据在当前语料中不存在，需要补测。",
              "- `false_positive_tbd`（误报待核）：检测器触发词与该命题不对应（元数据列名、否定语境、"
              "交叉引用句、手册引用段，或约束不在主体列上），需人工确认检测器口径。", "",
              "## 覆盖处置口径", "",
              "- `covered`（已覆盖）：存在同类型、同对象、且实际观察到告警所要求证据的替代用例；"
              "逐项给出 case_id、step_id、run_id、命题、条件差异与覆盖理由。",
              "- `pending`（待测）：该对象在语料中只有声明、没有任何行为断言，必须补测。",
              "- `none`（无替代证据）：该对象有行为断言，但缺少告警要求的那一类证据，"
              "且没有合格的替代用例；**不得标记已覆盖**。", "",
              "逐条明细见 `warnings.tsv`；原 36 个自动覆盖项的逐项处置见 "
              "`reviews/fix-03/batch1/warnings-recheck.md`。"]
    (OUT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # fix-04 D01：对账用的来源元数据（报告摘要、批次、按 detector/kind/package 的条数）
    from collections import Counter as _C
    meta = dict(SOURCE_META)
    meta["rows"] = len(rows)
    counter = _C((row.get("detector"), row.get("kind"), row.get("package")) for row in rows)
    meta["by_detector_kind_package"] = {
        f"{det}|{kind}|{pkg}": n for (det, kind, pkg), n in counter.items()}
    (OUT / "triage-meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf-8")

    write_recheck(rows, findings)


def write_recheck(rows, findings):
    by_reference = {r["reference"]: r for r in rows}
    legacy = [r for r, f in zip(rows, findings) if legacy_covered(f)]
    audit_refs = []
    if LEGACY_RECHECK.is_file():
        with LEGACY_RECHECK.open(encoding="utf-8") as handle:
            audit_refs = [row["reference"] for row in csv.DictReader(handle, delimiter="\t")]
    legacy_refs = [r["reference"] for r in legacy]
    same = sorted(legacy_refs) == sorted(audit_refs)

    coverage = Counter(r["coverage"] for r in legacy)
    generated = findings[0].get("_report_generated_utc") if findings else ""
    lines = ["# 原 36 个自动覆盖项逐项处置（fix-03 任务 08）", "",
             f"- 来源：`{REPORT}`（当前语义审计报告，只读）。",
             f"- 报告生成时间：{generated}。",
             f"- 复核对象：修复前 `tools/warnings_triage.py` 自动判为 `covered_by_deep` 的 "
             f"{len(legacy)} 项。",
             f"- 与 `{LEGACY_RECHECK.relative_to(ROOT)}` 的交叉核对："
             f"{'引用集合完全一致' if same else '引用集合不一致（见文末）'}。",
             "- 处置口径：已覆盖（逐项替代证据）／待测（必须补测）／无替代证据（不得标记已覆盖）。", "",
             "## 1. 处置汇总", ""]
    for key, label in COVERAGE_LABELS.items():
        lines.append(f"- {label}：{coverage.get(key, 0)}")
    lines += ["", "## 2. 逐项处置表", "",
              "| 引用 | detector / kind | 分类 | 处置 | 替代 case_id | 替代 step_id | 替代 run_id |",
              "|---|---|---|---|---|---|---|"]
    for row in legacy:
        lines.append("| `{}` | {} / {} | {} | {} | `{}` | `{}` | `{}` |".format(
            row["reference"], row["detector"], row["kind"], BUCKET_LABELS[row["bucket"]],
            COVERAGE_LABELS[row["coverage"]], row["substitute_case_id"],
            row["substitute_step_id"], row["substitute_run_id"]))
    lines += ["", "## 3. 命题、条件差异与覆盖理由", ""]
    for row in legacy:
        lines += [f"### `{row['reference']}`", "",
                  f"- 分类：{BUCKET_LABELS[row['bucket']]}（`{row['bucket']}`）——{row['reason']}",
                  f"- 处置：{COVERAGE_LABELS[row['coverage']]}",
                  f"- 替代命题：{row['substitute_proposition']}",
                  f"- 条件差异：{row['condition_diff']}",
                  f"- 覆盖理由：{row['coverage_reason']}", ""]

    partition = [r for r in legacy if "partition-key" in r["reference"]]
    trigger = [r for r in legacy if "trigger-new-old" in r["reference"]]
    lines += ["## 4. 专项说明", "",
              "### 分区键（context-partition-key）", ""]
    for row in partition:
        lines.append(f"- `{row['reference']}`：处置 {COVERAGE_LABELS[row['coverage']]}。"
                     "五个二进制主题的深度模块中没有任何 `PARTITION BY` 用例，"
                     "没有分区行为证据，**不得标记已覆盖**；需要补测分区键的写入与行归属。")
    lines += ["", "### 触发器 context-trigger-new-old.0026", ""]
    for row in trigger:
        lines.append(f"- `{row['reference']}`：处置 {COVERAGE_LABELS[row['coverage']]}。"
                     "该用例的触发器是 `BEFORE INSERT ... SET @seen = NEW.b`，插入值是原输入 `'A'`"
                     "（1 字节短值），当前只断言 `SELECT @seen IS NULL`。"
                     "按原输入 `'A'` 直接断言 HEX、长度、触发次数与最终行值属于**补测项**；"
                     "新增的等长样例（如 `X'41424344'`）不能替代原短值条件，"
                     "深度触发器模块使用 log 表与其它输入值，对象与条件均不同，不构成替代证据。")
    lines += ["", "## 5. 报告漂移（相对 2026-12-15 审计基线）", ""]
    baseline = set()
    if AUDIT_WARNINGS.is_file():
        with AUDIT_WARNINGS.open(encoding="utf-8") as handle:
            baseline = {(row["detector"], row["kind"], row["reference"])
                        for row in csv.DictReader(handle, delimiter="\t")}
    current = {(row["detector"], row["kind"], row["reference"]) for row in rows}
    added = sorted(current - baseline)
    removed = sorted(baseline - current)
    lines.append(f"- 审计基线告警：{len(baseline)} 条；当前报告告警：{len(current)} 条。")
    lines.append(f"- 当前报告新增：{len(added)} 条；基线中已消失：{len(removed)} 条。")
    for detector, kind, reference in added[:20]:
        lines.append(f"  - 新增 {detector} / {kind}：`{reference}`")
    for detector, kind, reference in removed[:20]:
        lines.append(f"  - 消失 {detector} / {kind}：`{reference}`")
    lines.append("- 新增种类若不属于本脚本建模范围，归入 `out_of_scope`，不计入三类统计。")
    lines += ["", "## 6. 未解决问题", ""]
    if not same:
        lines.append(f"- 重算的自动覆盖引用集合与 `{LEGACY_RECHECK.name}` 不一致："
                     f"仅本脚本 {sorted(set(legacy_refs) - set(audit_refs))}；"
                     f"仅审计表 {sorted(set(audit_refs) - set(legacy_refs))}。")
    lines.append("- 误报待核项需要人工确认检测器口径（元数据列名、否定语境、手册引用段、"
                 "约束不在主体列上），本轮不修改 checks/semantic.py。")
    lines.append("- 待测项（分区键行为、触发器原短值断言）需要新增用例并重新展开、重跑，"
                 "本轮不执行数据库运行。")
    lines.append("- 覆盖处置只说明「告警要求的证据是否在语料中存在」，不构成对结论的独立验证。")
    RECHECK.parent.mkdir(parents=True, exist_ok=True)
    RECHECK.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
