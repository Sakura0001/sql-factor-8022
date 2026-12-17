"""BINARY / VARBINARY 覆盖矩阵（按用例**实际声明类型**与适用角色分类）。

    python3 -m tools.binary_coverage > reviews/binary-coverage-8022.md
    python3 -m tools.binary_coverage --compare reviews/audit-8022-20261215/matrix.tsv
    python3 -m tools.binary_coverage --evidence-root <目录> --no-detail

数据来源：plans/8022/<包>.json（用例、DDL 步骤、绑定与角色）与各包**最新完整封存运行**。

三条硬规则（fix-03 任务 07）：

1. 类型按用例实际声明判定，不按包名。判定顺序：
   用例 define 步骤里的 CREATE TABLE 列定义 → 主体绑定的 decl 类型记号 → 场景名兜底。
   判定来源写入明细表 ``type_source``，便于逐条复核。
2. 多类型联合用例区分**主测类型**（主体绑定列）与**参与类型**（同用例其他
   BINARY/VARBINARY 列）。矩阵与合计只按主测类型计数，参与类型单列且不计入总数。
3. 运行选择统一走 ``lab.mysql8022.integrity.complete_runs``（逐个校验封存清单、
   构建与计划摘要，只保留完整运行），**不**按目录名挑「有 summary 的最后一个」。
   时间更晚的抽样运行（incomplete）一律排除，并在报告里列出。

总数、维度、状态全部由计划与运行记录实时计算，脚本内不写死任何期望总数；
``--compare`` 用审计重算表做逐格比对，不一致时返回非零退出码。
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLANS = ROOT / "plans" / "8022"
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
INDEX = ROOT / "build" / "kb-8022.sqlite"
PACKAGES = ["T-binary-width", "T-binary-varwidth", "T-binary-padding",
            "T-type-binary", "T-type-varbinary"]
DETAIL_DEFAULT = ROOT / "reviews" / "fix-03" / "batch1" / "matrix-detail.tsv"

# 维度归类：场景 slug -> 维度。
# 这两个映射被 reviews/audit-8022-20261215/reconcile.py 直接导入，
# 语义必须与审计重算表保持一致，不得改动。
DIMENSION_OF = {
    "declared-width": "长度与输入", "varwidth-not-null": "长度与输入", "varwidth-nullable": "长度与输入",
    "padding-binary-4": "写入与比较", "padding-varbinary-4": "写入与比较",
    "value-boundary": "写入与比较", "compare": "写入与比较", "declaration": "长度与输入",
    "context-generated-virtual-target": "生成列", "context-generated-stored-target": "生成列",
    "context-generated-source": "生成列",
    "context-trigger-new-old": "触发器",
    "context-index-plain": "索引与约束", "context-index-unique": "索引与约束",
    "context-index-prefix": "索引与约束", "context-primary-key": "索引与约束",
    "context-foreign-key": "索引与约束",
}
DEEP_DIMENSION = {
    "deep-length": "长度与输入", "deep-write": "写入与比较", "deep-gen": "生成列",
    "deep-trigger": "触发器", "deep-index": "索引与约束",
}

TYPES = ("BINARY", "VARBINARY")
STATE_COLUMNS = ("as_expected", "observed", "mismatch", "conflict", "not_run", "未执行")
ROLE_COLUMNS = ("subject", "input", "observer", "context")

CREATE_TABLE_RE = re.compile(
    r"CREATE\s+(?:TEMPORARY\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([`\"\w]+)\s*\((.*)\)"
    r"\s*(?:ENGINE|;|$)", re.IGNORECASE | re.DOTALL)
COLUMN_TYPE_RE = re.compile(
    r"^\s*[`\"]?(\w+)[`\"]?\s+(BINARY|VARBINARY)\s*(?:\(\s*(\d+)\s*\))?", re.IGNORECASE)
TABLE_CLAUSE_RE = re.compile(
    r"^\s*(PRIMARY\s+KEY|UNIQUE\s+(?:KEY|INDEX)?|KEY|INDEX|CONSTRAINT|FOREIGN\s+KEY|CHECK|"
    r"FULLTEXT|SPATIAL)\b", re.IGNORECASE)
DECL_TYPE_RE = re.compile(r"\b(VARBINARY|BINARY)\s*(?:\(\s*(\d+)\s*\))?", re.IGNORECASE)


# --------------------------------------------------------------------- 类型判定
def _split_top_level(body):
    """按顶层逗号切分列定义，括号内的逗号不切。"""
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


def ddl_binary_columns(sql):
    """从一条 CREATE TABLE 语句里取出 {(表, 列): (类型, 长度)}，只保留 BINARY/VARBINARY。"""
    match = CREATE_TABLE_RE.search(sql or "")
    if not match:
        return {}
    table = match.group(1).strip('`"').lower()
    columns = {}
    for item in _split_top_level(match.group(2)):
        if TABLE_CLAUSE_RE.match(item):
            continue
        column = COLUMN_TYPE_RE.match(item)
        if column:
            columns[(table, column.group(1).lower())] = (column.group(2).upper(), column.group(3))
    return columns


def case_binary_columns(case):
    """用例 define 步骤声明的全部 BINARY/VARBINARY 列。"""
    columns = {}
    for step in case.get("steps") or []:
        sql = step.get("sql") or ""
        if sql.lstrip().upper().startswith("CREATE"):
            columns.update(ddl_binary_columns(sql))
    return columns


def primary_binding(case):
    bindings = case.get("bindings") or []
    for binding in bindings:
        if binding.get("primary"):
            return binding
    for binding in bindings:
        if binding.get("entity_kind") == "column":
            return binding
    return {}


def classify_case_type(case):
    """返回 (主测类型, 参与类型列表, 判定来源, 主体引用, 主体声明)。"""
    columns = case_binary_columns(case)
    binding = primary_binding(case)
    ref = (binding.get("entity_ref") or "").strip()
    decl = binding.get("decl") or ""
    key = tuple(part.lower() for part in ref.split(".")) if "." in ref else None
    scenario = (case.get("scenario_id") or case.get("case_id") or "").split(".")[-1]

    if key and key in columns:
        primary, source = columns[key][0], "ddl-step"
    else:
        found = DECL_TYPE_RE.search(decl)
        if found:
            primary, source = found.group(1).upper(), "binding-decl"
        elif "varbinary" in scenario.lower():
            primary, source = "VARBINARY", "scenario-name"
        else:
            primary, source = "BINARY", "scenario-name"

    participating = sorted({kind for name, (kind, _length) in columns.items()
                            if name != key and kind != primary})
    return primary, participating, source, ref, decl


def case_roles(case):
    return sorted({(binding.get("role") or "") for binding in (case.get("bindings") or [])
                   if binding.get("role")})


# --------------------------------------------------------------------- 运行选择
def select_run(pkg, evidence_root=EVIDENCE):
    """返回该包的最新**完整**封存运行及其状态表。

    统一使用 lab.mysql8022.integrity.complete_runs：逐个校验封存清单、构建与计划摘要，
    只保留 ``incomplete=false`` 的运行。抽样运行即使时间更晚也不会被选中。
    """
    from lab.mysql8022.archive import sha256_file
    from lab.mysql8022.integrity import complete_runs

    base = Path(evidence_root) / pkg
    if not base.is_dir():
        raise FileNotFoundError(f"证据目录不存在：{base}")
    runs = complete_runs(base, current=False)
    if not runs:
        raise ValueError(f"{pkg}: 没有完整封存运行")
    run = runs[-1]
    complete_names = {item.name for item in runs}
    excluded = sorted(d.name for d in base.iterdir()
                      if d.is_dir() and d.name not in complete_names
                      and ((d / "summary.json").exists() or (d / "manifest.json").exists()))
    states = {}
    for line in (run / "cases.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            states[record["case_id"]] = record["terminal_state"]
    environment = json.loads((run / "environment.json").read_text(encoding="utf-8"))
    frozen = sha256_file(run / "plan.json")
    current = sha256_file(PLANS / f"{pkg}.json")
    return {
        "package": pkg,
        "run": run,
        "run_id": run.name,
        "started_utc": environment.get("started_utc"),
        "states": states,
        "complete_runs": len(runs),
        "excluded_runs": excluded,
        "plan_drift": frozen != current,
        "plan_sha256_run": frozen,
        "plan_sha256_current": current,
    }


def index_latest_run(pkg):
    """只读索引里的最新完整视图（可选交叉核对，索引缺失时返回 None）。"""
    if not INDEX.is_file():
        return None
    try:
        db = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
        try:
            row = db.execute("SELECT run_id, incomplete FROM runs WHERE package=? AND is_latest=1",
                             (pkg,)).fetchone()
        finally:
            db.close()
    except sqlite3.Error:
        return None
    return row[0] if row else None


# --------------------------------------------------------------------- 统计
def build_rows(evidence_root=EVIDENCE):
    rows, runs = [], []
    for pkg in PACKAGES:
        plan = json.loads((PLANS / f"{pkg}.json").read_text(encoding="utf-8"))
        selected = select_run(pkg, evidence_root)
        runs.append(selected)
        planned_ids = {case["case_id"] for case in plan["cases"]}
        recorded_ids = set(selected["states"])
        for case in plan["cases"]:
            case_id = case["case_id"]
            scenario = case_id.split(".")[-2]
            deep = next((fid.split(".")[-1] for fid in (case.get("factors") or {})
                         if ".deep-" in fid), None)
            dimension = DEEP_DIMENSION.get(deep) or DIMENSION_OF.get(scenario, "其它上下文")
            primary, participating, source, ref, decl = classify_case_type(case)
            rows.append({
                "package": pkg,
                "case_id": case_id,
                "scenario": scenario,
                "dimension": dimension,
                "primary_type": primary,
                "participating_types": ",".join(participating),
                "type_source": source,
                "subject_ref": ref,
                "subject_decl": decl,
                "roles": ",".join(case_roles(case)),
                "expect": case.get("expect"),
                "state": selected["states"].get(case_id, "未执行"),
                "run_id": selected["run_id"],
                "origin": "深度样板" if deep else "既有",
                "deep_factor": deep or "",
                "in_run": case_id in recorded_ids,
            })
        selected["planned_only"] = sorted(planned_ids - recorded_ids)
    return rows, runs


def build_matrix(rows, snapshot_only=False):
    """按主测类型 × 维度 × 终态统计；snapshot_only 只统计最新完整运行记录到的用例。"""
    matrix = defaultdict(Counter)
    for row in rows:
        if snapshot_only and not row["in_run"]:
            continue
        matrix[row["primary_type"]][row["dimension"], row["state"]] += 1
    return matrix


def flatten_matrix(matrix):
    cells = Counter()
    for type_name, counter in matrix.items():
        for (dimension, state), count in counter.items():
            cells[type_name, dimension, state] += count
    return cells


def read_audit_matrix(path):
    cells = Counter()
    with Path(path).open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            cells[row["type"], row["dimension"], row["state"]] = int(row["cases"])
    return cells


def compare_cells(mine, reference):
    diffs = []
    for key in sorted(set(mine) | set(reference)):
        if mine[key] != reference[key]:
            diffs.append((key, mine[key], reference[key]))
    return diffs


# --------------------------------------------------------------------- 输出
def render(rows, runs, detail_path, compare_path, diffs):
    matrix = build_matrix(rows)
    snapshot = build_matrix(rows, snapshot_only=True)
    increments = [row for row in rows if not row["in_run"]]
    dimensions = sorted({row["dimension"] for row in rows})
    out = ["# BINARY / VARBINARY 覆盖矩阵", "",
           f"- 统计范围：{len(PACKAGES)} 个主题包，共 {len(rows)} 个用例（计划内，按主测类型各计一次）。",
           "- 类型按用例实际声明判定（define 步骤 DDL → 主体绑定 decl → 场景名），不按包名。",
           "- 终态取自各包**最新完整封存运行**（`lab.mysql8022.integrity.complete_runs`）；"
           "「未执行」表示计划内但该运行没有记录。", "",
           "## 1. 运行选择", "",
           "| 包 | 最新完整运行 | started_utc | 完整运行数 | 已排除的抽样/未完成运行 | 计划漂移 | 索引最新运行 |",
           "|---|---|---|---:|---|---|---|"]
    for info in runs:
        excluded = "、".join(f"`{name}`" for name in info["excluded_runs"]) or "无"
        drift = "是（当前计划与该运行冻结计划摘要不同）" if info["plan_drift"] else "否"
        indexed = index_latest_run(info["package"]) or "（索引不可用）"
        out.append(f"| {info['package']} | `{info['run_id']}` | {info['started_utc']} | "
                   f"{info['complete_runs']} | {excluded} | {drift} | `{indexed}` |")
    out += ["", "抽样运行（`incomplete=true`）一律不参与统计，即使时间更晚；"
            "完整运行由封存清单、构建与计划摘要逐项校验。", ""]

    out += ["## 2. 维度 × 主测类型 × 终态", "",
            "| 类型 | 维度 | " + " | ".join(STATE_COLUMNS) + " | 合计 |",
            "|---|---|" + "---:|" * (len(STATE_COLUMNS) + 1)]
    totals = Counter()
    for type_name in TYPES:
        for dimension in dimensions:
            counter = matrix[type_name]
            cells = {state: counter[dimension, state] for state in STATE_COLUMNS}
            total = sum(cells.values())
            totals[type_name] += total
            out.append("| {} | {} | {} | {} |".format(
                type_name, dimension, " | ".join(str(cells[state]) for state in STATE_COLUMNS), total))
    snapshot_totals = Counter()
    for type_name in TYPES:
        for (_dimension, _state), count in snapshot[type_name].items():
            snapshot_totals[type_name] += count
    out += ["", f"- 计划内合计：BINARY {totals['BINARY']} 例、VARBINARY {totals['VARBINARY']} 例，"
            f"共 {sum(totals.values())} 例（每例只按主测类型计一次）。",
            f"- 其中最新完整运行已记录（审计快照口径）：BINARY {snapshot_totals['BINARY']} 例、"
            f"VARBINARY {snapshot_totals['VARBINARY']} 例，共 {sum(snapshot_totals.values())} 例。",
            f"- 相对该运行的新增计划用例：{len(increments)} 例（终态「未执行」，见第 3 节）。", ""]

    out += ["## 3. 相对最新完整运行的增量（未执行）", ""]
    if increments:
        out += [f"- 共 {len(increments)} 例计划内用例尚未被最新完整运行记录；"
                "这些用例按真实类型与适用角色计入上面的矩阵，终态记为「未执行」。", "",
                "| 包 | 用例 | 场景 | 维度 | 主测类型 | 参与类型 | 角色 | 类型来源 |",
                "|---|---|---|---|---|---|---|---|"]
        for row in increments:
            out.append("| {} | `{}` | {} | {} | {} | {} | {} | {} |".format(
                row["package"], row["case_id"], row["scenario"], row["dimension"],
                row["primary_type"], row["participating_types"] or "—", row["roles"],
                row["type_source"]))
    else:
        out.append("- 无：当前计划与最新完整运行记录的用例集合一致。")
    out.append("")

    joint = [row for row in rows if row["participating_types"]]
    out += ["## 4. 多类型联合用例（参与类型不计入总数）", "",
            f"- 共 {len(joint)} 例用例同时声明了与主测类型不同的 BINARY/VARBINARY 列；"
            "这些用例只按主测类型计入上面的合计，参与类型仅作记录。", "",
            "| 主测类型 | 参与类型 | 用例数 |", "|---|---|---:|"]
    joint_counter = Counter((row["primary_type"], row["participating_types"]) for row in joint)
    for (primary, participating), count in sorted(joint_counter.items()):
        out.append(f"| {primary} | {participating} | {count} |")
    out += ["", "| 用例 | 主测类型 | 参与类型 | 主体 |", "|---|---|---|---|"]
    for row in joint:
        out.append(f"| `{row['case_id']}` | {row['primary_type']} | {row['participating_types']} | "
                   f"`{row['subject_ref']}` |")
    out.append("")

    out += ["## 5. 主测类型 × 适用角色", "",
            "同一用例可以有多个角色，因此角色格之间不可相加；合计列按用例去重。", "",
            "| 类型 | " + " | ".join(ROLE_COLUMNS) + " | 合计（用例数） |",
            "|---|" + "---:|" * (len(ROLE_COLUMNS) + 1)]
    for type_name in TYPES:
        role_counter = Counter()
        for row in rows:
            if row["primary_type"] != type_name:
                continue
            for role in row["roles"].split(","):
                if role in ROLE_COLUMNS:
                    role_counter[role] += 1
        out.append("| {} | {} | {} |".format(
            type_name, " | ".join(str(role_counter[role]) for role in ROLE_COLUMNS),
            sum(1 for row in rows if row["primary_type"] == type_name)))
    out.append("")

    out += ["## 6. 未覆盖维度", ""]
    for type_name in TYPES:
        missing = [dimension for dimension in dimensions
                   if not any(matrix[type_name][dimension, state] for state in STATE_COLUMNS)]
        out.append(f"- {type_name}：" + ("、".join(missing) if missing else "无"))
    out.append("")

    out += ["## 7. 与审计重算表对照", ""]
    if compare_path:
        out.append("- 对照口径：只统计最新完整运行记录到的用例（审计快照），"
                   "新增计划用例单列在第 3 节，不参与逐格比对。")
        if diffs:
            out.append(f"- 与 `{compare_path}` 不一致，共 {len(diffs)} 格：")
            for (type_name, dimension, state), mine, reference in diffs:
                out.append(f"  - {type_name} / {dimension} / {state}：本脚本 {mine}，重算表 {reference}")
        else:
            out.append(f"- 与 `{compare_path}` 逐格一致（类型 × 维度 × 终态）。")
    else:
        out.append("- 未指定 `--compare`，本次不做对照。")
    out.append("")

    out += ["## 8. 逐用例清单", "",
            "| 包 | 用例 | 场景 | 维度 | 主测类型 | 参与类型 | 类型来源 | 声明预期 | 最新终态 | 来源 |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for row in rows:
        out.append("| {} | `{}` | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            row["package"], row["case_id"], row["scenario"], row["dimension"],
            row["primary_type"], row["participating_types"] or "—", row["type_source"],
            row["expect"], row["state"], row["origin"]))
    out += ["", f"逐例明细（含主体引用、角色与运行编号）见 `{detail_path}`。"]
    return "\n".join(out)


DETAIL_FIELDS = ["package", "case_id", "scenario", "dimension", "primary_type",
                 "participating_types", "type_source", "subject_ref", "subject_decl",
                 "roles", "expect", "state", "run_id", "origin", "deep_factor", "in_run"]


def write_detail(rows, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=DETAIL_FIELDS, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description="BINARY / VARBINARY 覆盖矩阵")
    parser.add_argument("--evidence-root", default=str(EVIDENCE),
                        help="证据根目录（默认 evidence/mysql-8.0.22；回归夹具可覆盖）")
    parser.add_argument("--detail", default=str(DETAIL_DEFAULT), help="逐例明细 TSV 输出路径")
    parser.add_argument("--no-detail", action="store_true", help="不写明细 TSV")
    parser.add_argument("--compare", default=None, help="审计重算表 matrix.tsv，逐格比对")
    args = parser.parse_args(argv)

    rows, runs = build_rows(Path(args.evidence_root))
    detail_path = "（未写出）" if args.no_detail else str(Path(args.detail))
    diffs = []
    if args.compare:
        diffs = compare_cells(flatten_matrix(build_matrix(rows, snapshot_only=True)),
                              read_audit_matrix(args.compare))
    text = render(rows, runs, detail_path, args.compare, diffs)
    if not args.no_detail:
        write_detail(rows, args.detail)
    print(text)

    for info in runs:
        if info["plan_drift"]:
            print(f"[binary_coverage] {info['package']}: 当前计划与最新完整运行的冻结计划摘要不同，"
                  f"计划内未记录用例 {len(info['planned_only'])} 个", file=sys.stderr)
        if info["excluded_runs"]:
            print(f"[binary_coverage] {info['package']}: 已排除抽样/未完成运行 "
                  f"{', '.join(info['excluded_runs'])}", file=sys.stderr)
    if diffs:
        print(f"[binary_coverage] 与 {args.compare} 不一致：{len(diffs)} 格", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
