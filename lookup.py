"""MySQL SQL factors. The sealed index remains scoped to 8.0.22.

Endpoint catalogs and paired tests (offline)

    python3 lookup.py versions --summary
    python3 lookup.py versions --version 8.0.22 --kind function
    python3 lookup.py versions --new --kind case --module DDL
    python3 lookup.py versions --kind case pair.invisible --full

History supplement (offline, MySQL 8.0.22–8.0.41)

    python3 lookup.py history --help
    python3 lookup.py history --kind issue --version 8.0.41
    python3 lookup.py history --diff R01

New index mode (default), reads build/kb-8022.sqlite:

    python3 lookup.py resolve SUBSTRING
    python3 lookup.py factors --package F-str-substring --role subject
    python3 lookup.py claims --status verified --limit 5
    python3 lookup.py gaps --package T-charset-pairs
    python3 lookup.py evidence --case-id cas.T-value-empty.single-value.0001
    python3 lookup.py evidence --claim-id clm.T-type-binary.deep-trg-after-assign-new-conflict
    python3 lookup.py evidence --claim-id <ID> --full          # 完整上下文（含准备/清理步骤）
    python3 lookup.py evidence --claim-id <ID> --use observe,recheck
    python3 lookup.py case cas.T-value-empty.single-value.0001
    python3 lookup.py summary

Legacy snapshot mode (MySQL 8.0.45 history, read only), unchanged behaviour:

    python3 lookup.py function=SUBSTRING position=-1
    python3 lookup.py --dir evidence/mysql-8.0.45 family=width --jsonl
    python3 lookup.py --compare runs/20250101-000000

Every index response echoes the target build, the run ids and whether the
result was truncated; the default page size is 10.

Paging contract (all index sub-commands):
- ``--offset`` is honoured by every paginated command, including ``gaps``;
- results are ordered by a stable, total key so that pages never overlap and
  never drop rows (``gaps``: kind, package, ref_id; ``claims``: package,
  claim_id; ``factors``: package, factor_id; ``evidence``: run_id, case_id, seq;
  ``resolve``: kind rank, ref_id, name, package, detail);
- one extra row is fetched to decide whether a next page exists, so
  ``truncated``/``next_offset`` are exact and paging past the end returns an
  empty page with exit code 0.

``atoms`` 多条件交集（fix-03 任务 12；缺省参数时与旧调用完全一致）：

    python3 lookup.py atoms --case-cond FACTOR=LEVEL --binding-cond ROLE:FACTOR=LEVEL --same-binding
    python3 lookup.py atoms --not-case-cond FACTOR=LEVEL --not-binding-cond ROLE:FACTOR=LEVEL
    python3 lookup.py atoms --entity-group child:ROLE:FACTOR=LEVEL --entity-group parent:ROLE:FACTOR=LEVEL
    python3 lookup.py atoms --entity-cond 'subject:function_call:^MID\(b, -1\)$'
    python3 lookup.py atoms --step-anchor errno=1406 --step-cond pre:phase=read --step-cond post:phase=read
    python3 lookup.py atoms --step-anchor 'sql~^UPDATE' --step-mode anchor --step-cond errno=none
    python3 lookup.py atoms --claim-status conflict --terminal-state conflict --with-steps --with-claims
    python3 lookup.py atoms --binding-cond input:F=L --step-anchor 'sql~^UPDATE' --step-mode operation \
        --step-cond errno=1406 --step-cond affected=none --step-cond post:phase=read

语义：
- ``--case-cond`` / ``--binding-cond``：用例级 / 实体级条件，交集；
  ``--same-binding`` 要求所有实体级条件落在**同一个绑定**（同一实体）上；
- ``--entity-group GROUP:ROLE:FACTOR=LEVEL``：组内条件必须落在同一个绑定上，
  不同组必须由**两两不同的绑定**满足（跨对象关系，如外键父列 / 子列）；
- ``--entity-cond ROLE[:KIND[:REF_REGEX]]``：按绑定实体本身检索（没有因子等级的实体，
  例如函数调用参数角色）；
- ``--not-case-cond`` / ``--not-binding-cond``：排除条件；
- ``--step-anchor`` / ``--step-cond``：步骤级判据。``pre:`` / ``post:`` 相对锚点步骤的 seq；
  ``--step-mode same``（默认）要求不带前后缀的判据落在同一个步骤（同一操作），
  ``any`` 允许跨步骤，``anchor`` 要求判据落在锚点步骤本身；
  ``--step-scope`` 选择候选步骤（noninfra / case / matched）；
- ``--claim-status`` / ``--terminal-state``：按结论状态与用例终态过滤（已验证与冲突分开返回）；
- ``--with-steps`` / ``--with-claims``：附带步骤证据（SQL、预期、实测、诊断）与结论引用
  （状态、run_id、版本、被引用步骤）。

fix-04 B04「同一次操作」严格模式（``--step-mode operation``）：

- 必须给出 ``--step-anchor``（目标操作）与至少一个实体级条件（``--binding-cond`` /
  ``--entity-cond``）；不能与 ``--entity-group`` 同用；实体级条件强制按「同一个绑定」求交；
- 目标操作 = 同时满足锚点判据、全部不带前后缀的步骤判据（动作、errno、受影响行数、诊断）
  **并且**属于「同时满足全部实体级条件的那个绑定」所声明步骤的那一个步骤；
- 声明为 ``["all"]`` 的绑定无法证明「输入属于这一次操作」，严格模式不据此命中，并记入
  ``gap.step_conditions.operation.all_steps_rejected``；
- ``pre:`` / ``post:`` 前后读回在独立范围（``--step-scope``，默认非基础步骤）内选取，
  不受输入绑定步骤限制，并标注与目标操作的依赖关系（``requires`` / ``depends_on_operation``）；
- 整例共现查询（``--step-mode same|any|anchor``）保持不变。

fix-04 B05 步骤与结论筛选：

- 绑定 ``steps`` 里的 ``["all"]`` 展开为该用例内实际存在的全部步骤
  （contracts/terms.md §3.3：``steps`` 必须是该用例内存在的步骤 ID 列表，或 ``"all"``）；
- ``--step-scope matched`` 区分 ``no_binding_selected``（没有选择绑定）、
  ``binding_no_steps``（绑定无步骤）、``binding_all_steps``（绑定声明全部步骤）、
  ``binding_explicit_steps``；**matched 不得静默退回全例**；
- 实体分组要求不同组由**真实不同的对象**（entity_kind + entity_ref）满足，
  同一对象的两个绑定（例如同一列的 subject 与 context）不算两个对象；
- ``matched_claim_ids`` 与返回的 ``claims`` 详情一致；``context_claim_ids`` 与
  ``other_claims`` 另列全部上下文（被状态过滤或被替代的结论）。

仅用于复现审计反例 / 回退验证的环境开关（默认关闭，正式查询不得设置）：
``KB8022_LEGACY_OPERATION=1`` 把 operation 模式降级为修复前的整例共现；
``KB8022_LEGACY_MATCHED_FALLBACK=1`` 恢复「matched 静默退回全例 / all 不展开」。

fix-05 05-05「历史结论与当前有效结论分离」：

- 当前有效结论 = ``claim_meta.historical=0`` 且 ``superseded_by_json='[]'``；
  历史结论 = ``historical=1`` 或 ``superseded_by_json`` 非空（两者必须一致，且必须能反查到真实替代结论）；
- 默认入口只采用当前有效结论：``claims`` 列表、``atoms``（``claim_ids`` / ``claim_ids_current``、
  ``--claim-status`` 过滤）、``coverage``（``claim_ids``）、``gaps``、``summary``（``claims`` /
  ``claim_totals.current``）、``resolve``；组合矩阵与关联深度统计同样只算当前有效结论；
- 历史结论单列且必须能追溯：``atoms.historical_claim_ids`` / ``claim_id_status`` /
  ``superseded_claims``、``coverage.historical_claim_ids`` / ``historical_claim_replacements``、
  ``summary.claims_historical`` / ``claim_totals.historical``、``gaps.superseded_excluded``；
- 显式历史入口：``--include-superseded``（任何子命令）或 ``claims --claim-id`` /
  ``evidence --claim-id``；取回时必须带 ``historical`` / ``applicable_version`` /
  ``superseded_by`` / ``adjudication``，历史结论不得用于当前裁决、覆盖统计或组合矩阵；
- ``matched_claim_ids`` 仍与返回的 ``claims`` 详情一致（默认已排除历史结论）；
  ``context_claim_ids`` / ``other_claims`` 另列全部上下文，被替代的结论标注 ``reason=superseded``。

``gap`` 始终说明每个条件的候选数、各阶段剩余用例数与 ``empty_reason``；
未覆盖的组合返回空结果与明确缺口，不以相似用例冒充命中。

``evidence --claim-id`` returns **only the steps the claim cites**; each row carries
``declared_use`` (what the publisher declared) and ``use`` / ``effective_use`` (what the
sealed run actually allows: support / observe / contradict / prepare / recheck / skipped /
pending), plus ``bucket`` (which published bucket it was filed in), ``independent_criterion``
and ``criterion_level`` (step / target / none).  ``--use`` filters by **effective** use, so
``--use support`` never returns a step that was declared support but is only an observation.
``--full`` adds the whole case context (``use='context'``).  Claims that still carry legacy whole-case references come back with
``use='case'``.  A step with ``executed=0`` was skipped in the run: it has no result and
must never be read as a successful execution.

``gaps`` also reads the frozen plans (``plans/8022/<package>.json``) and reports
planned cases that have no execution record in the latest run of their package
(kind ``case``, state ``no_execution_record``).

The index and plan locations can be overridden for isolated self-tests with the
``KB8022_INDEX`` and ``KB8022_PLANS`` environment variables.
"""
import argparse
import json
import os
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INDEX = Path(os.environ.get("KB8022_INDEX") or ROOT / "build" / "kb-8022.sqlite")
PLANS = Path(os.environ.get("KB8022_PLANS") or ROOT / "plans" / "8022")
QUERIES = ROOT / "tools" / "queries"
SNAPSHOT = ROOT / "evidence" / "mysql-8.0.45"
DEFAULT_LIMIT = 10
MAX_LIMIT = 200
# 证据用途：声明用途（declared_use）与实际可用用途（effective_use）共用同一词表，
# 另加 pending（待审：既不能判支持也不能判反证，只能由发布器从封存实测推导）。
# --use 过滤的是**实际可用用途**（effective_use），声明用途只用于追溯发布者意图。
EVIDENCE_USES = ("support", "observe", "contradict", "prepare", "recheck", "skipped", "pending")
DECLARED_USES = ("support", "observe", "contradict", "prepare", "recheck", "skipped")
TARGET_VERSION = "8.0.22"


# ----------------------------------------------------------------- legacy mode
def load(path):
    def read(name):
        return json.loads((path / f"{name}.json").read_text(encoding="utf8"))
    env, summary = read("environment"), read("summary")
    rows = [json.loads(line) for line in (path / "cases.jsonl").read_text(encoding="utf8").splitlines()]
    keyed = {r["id"]: r for r in rows}
    actual = {}
    for row in rows:
        actual.setdefault(row["family"], Counter())[row["status"]] += 1
    inventory = {(r["charset"], r["collation"]) for r in read("collations")}
    tested = {(r["factors"]["charset"], r["factors"]["collation"]) for r in rows
              if r["family"] == "charset"}
    if not (len(keyed) == len(rows) == summary["total"] and actual == summary["families"]
            and inventory == tested and len(inventory) == summary["collations"]
            and {cs for cs, _ in inventory} == {c["charset"] for c in read("charsets")}
            and len(read("charsets")) == summary["charsets"]):
        raise ValueError(f"{path} 的清单、用例和汇总不一致")
    return env, keyed


def matches(row, filters):
    fields = {**row, **row["factors"]}
    for k, v in filters:
        if k == "errno":
            values = [s["errno"] for s in row["steps"]]
        elif k == "warning":
            values = [w[1] for s in row["steps"] for w in s["diagnostics"] if w[0] == "Warning"]
        elif k in fields:
            values = [fields[k]]
        else:
            return False
        if not any(("null" if value is None else str(value).lower()) == v.lower() for value in values):
            return False
    return True


def stable(row):
    if row is None:
        return None
    return dict(row, steps=[{k: v for k, v in s.items() if k != "ms"} for s in row["steps"]])


def legacy_main(args):
    env, keyed = load(args.dir)
    if args.compare:
        other_env, other = load(args.compare)
        delta = [key for key in sorted(set(keyed) | set(other))
                 if stable(keyed.get(key)) != stable(other.get(key))]
        fields = sorted(k for k in set(env) | set(other_env)
                        if k != "start_utc" and env.get(k) != other_env.get(k))
        print(f"比较 {len(keyed)} / {len(other)} 例，环境或源文件差异 {fields}，用例差异 {len(delta)}")
        for key in delta:
            print(key)
        return int(bool(delta or fields))
    if any("=" not in term for term in args.filters):
        raise SystemExit("筛选格式为 key=value")
    filters = [term.split("=", 1) for term in args.filters]
    found = [row for row in keyed.values() if matches(row, filters)]
    if not args.jsonl:
        print(f"MySQL {env['version']}  {env['build']}  {len(found)} 例（历史快照，非目标版本证据）")
    for row in found:
        if args.jsonl:
            print(json.dumps(row, ensure_ascii=False))
            continue
        print("\n", row["id"], row["status"], row["factors"])
        for step in row["steps"]:
            print("  ", step["sql"])
            if "rows" in step:
                print("    =>", step["rows"])
            if step["errno"]:
                print("    =>", step["errno"], step["message"])
            for level, code, message in step["diagnostics"]:
                if level != "Error":
                    print("    =>", level, code, message)
    return int(not found)


# ------------------------------------------------------------------- index mode
def connect():
    if not INDEX.is_file():
        raise SystemExit(f"缺少索引 {INDEX}；先运行 python3 -m tools.factor_index.build")
    con = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def build_echo(con, items):
    ids = sorted({i["run_id"] for i in items if i.get("run_id")})
    pkgs = sorted({i["package"] for i in items if i.get("package")})
    where, args = "is_latest=1", []
    if ids:
        where, args = "run_id IN (" + ",".join("?" for _ in ids) + ")", ids
    elif pkgs:
        where += " AND package IN (" + ",".join("?" for _ in pkgs) + ")"
        args = pkgs
    runs = con.execute("SELECT run_id,version,version_comment,build_sha256,host_platform "
                       "FROM runs WHERE " + where + " ORDER BY package",args).fetchall()
    echo = {"target": con.execute("SELECT value FROM meta WHERE key='target'").fetchone()[0],
            "runs": [r["run_id"] for r in runs] if ids or pkgs else [],
            "run_count": len(runs)}
    for key in ("version","version_comment","build_sha256","host_platform"):
        values = {r[key] for r in runs}
        echo[key] = values.pop() if len(values)==1 else None
    return echo


def run_query(con, name, params):
    sql = (QUERIES / f"{name}.sql").read_text(encoding="utf-8")
    return [dict(r) for r in con.execute(sql, params).fetchall()]


USE_COLUMNS = ("declared_use", "effective_use", "bucket")


def index_has_use_columns(con):
    """索引是否已按 fix-05 05-04 重建（claim_links 带声明用途 / 实际用途 / 归档桶）。"""
    try:
        cols = {row[1] for row in con.execute("PRAGMA table_info(claim_links)")}
    except sqlite3.Error:
        return False
    return set(USE_COLUMNS) <= cols


def query_name_for(con, name):
    """没有新列的旧索引 / 一次性合成索引退回 *_legacy 查询，并明确提示。"""
    if name in ("evidence", "claims") and not index_has_use_columns(con):
        print(f"注意：索引的 claim_links 没有 {', '.join(USE_COLUMNS)} 列，"
              "尚未按 fix-05 05-04 重建；本次按旧口径（只有声明用途）返回，"
              "不能区分声明用途与实际可用用途", file=sys.stderr)
        return f"{name}_legacy"
    return name


def query_without_limit(name):
    """Read a packaged query and drop its trailing LIMIT clause.

    The packaged gaps query is ordered by (kind, package, ref_id) but has no
    OFFSET; lookup.py needs the full ordered set so that it can add the
    plan-derived rows and page over a single stable sequence.
    """
    sql = (QUERIES / f"{name}.sql").read_text(encoding="utf-8")
    # 只去掉**最后一行**的 LIMIT 子句；不能跨行匹配，否则会命中注释里的 ":limit" 参数说明。
    lines = sql.splitlines()
    for index in range(len(lines) - 1, -1, -1):
        line = lines[index]
        if not line.strip():
            continue
        if re.match(r"^\s*LIMIT\b", line, flags=re.IGNORECASE):
            lines[index] = line.split(";")[0].split("LIMIT")[0].rstrip() + ";" \
                if ";" not in line else re.sub(r"LIMIT\s+[^;]*;", ";", line, flags=re.IGNORECASE)
        break
    return "\n".join(lines)


def gaps_from_index(con, package, include_superseded=False):
    """Rows that the packaged gaps query already knows about (no paging).

    fix-05 05-05：默认不把已被替代的历史结论列为当前缺口；include_superseded=True 时
    历史结论重新出现并在 detail 标注「已被替代」。
    """
    sql = query_without_limit("gaps")
    rows = [dict(r) for r in con.execute(
        sql, {"package": package, "limit": None,
              "include_superseded": 1 if include_superseded else 0}).fetchall()]
    return rows


def planned_without_record(con, package):
    """Planned cases that have no execution record in the latest run.

    The denominator is the frozen plan (plans/8022/<package>.json), not the
    evidence directory: a package that was never run, or a case that a later
    plan added, must still show up as a gap.
    """
    rows = []
    if not PLANS.is_dir():
        return rows
    latest = {r["package"]: r["run_id"]
              for r in con.execute("SELECT package, run_id FROM runs WHERE is_latest = 1")}
    for path in sorted(PLANS.glob("*.json")):
        try:
            plan = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        pkg = plan.get("package")
        if package and pkg != package:
            continue
        run_id = latest.get(pkg)
        executed = set()
        if run_id:
            executed = {r[0] for r in con.execute(
                "SELECT case_id FROM case_results WHERE run_id = ?", (run_id,))}
        for case in plan.get("cases", []):
            case_id = case.get("case_id")
            if case_id and case_id not in executed:
                rows.append({
                    "kind": "case",
                    "package": pkg,
                    "ref_id": case_id,
                    "state": "no_execution_record",
                    "detail": ("计划内但最新运行没有执行记录"
                               + (f"（最新 run_id={run_id}）" if run_id else "（该包没有任何运行记录）")),
                })
    return rows


def gaps_items(con, package, include_superseded=False):
    rows = gaps_from_index(con, package, include_superseded) + planned_without_record(con, package)
    rows.sort(key=lambda r: (r["kind"], r["package"] or "", r["ref_id"]))
    return rows


def resolve_items(con, text, include_superseded=False):
    """All resolve hits in a total order (the packaged query has no OFFSET).

    fix-05 05-05：默认不返回已被替代的历史结论；include_superseded=True 时返回并标注
    claim_state / superseded_by，历史入口仍可反查。
    """
    rows = run_query(con, "resolve", {"name": text, "limit": -1})
    superseded = superseded_claims(con)
    out = []
    for row in rows:
        if row.get("kind") == "claim" and row.get("ref_id") in superseded:
            if not include_superseded:
                continue
            row["claim_state"] = "superseded"
            row["superseded_by"] = superseded[row["ref_id"]]
        elif row.get("kind") == "claim":
            row["claim_state"] = "current"
        out.append(row)
    rows = out
    rank = {"factor": 1, "level": 2, "claim": 3}
    rows.sort(key=lambda r: (rank.get(r["kind"], 4), r["ref_id"] or "", r["name"] or "",
                             r["package"] or "", r["detail"] or ""))
    return rows


STEP_NONINFRA_PHASES = ("reset", "cleanup")
STEP_PRED_VALUES = {
    "phase": None, "verdict": None, "errno": None, "executed": ("0", "1"),
    "warnings": ("none", "any"), "notes": ("none", "any"), "errors": ("none", "any"),
    # fix-04 A06/A07：diagnostics=empty 只在「已执行且采集可靠、总数为 0」时成立；
    # 未执行 / 采集失败 / 旧档缺计数 / 明细被截断时一律不成立。
    "diagnostics": ("empty", "any"),
    "diagnostics-state": ("empty", "nonempty", "unknown", "not_executed"),
    "diag-level": ("Note", "Warning", "Error"),
    "diag-code": None, "diag-count": None, "diag-truncated": ("0", "1"),
    "rows": ("empty", "any"), "sql~": None, "skip-reason~": None,
    # fix-04 B04：受影响行数必须与 errno / 诊断落在同一次操作上
    "affected": None,
}
STEP_SCOPES = ("noninfra", "case", "matched")
STEP_MODES = ("same", "any", "anchor", "operation")
# 仅用于复现审计反例与回退验证（默认关闭）
LEGACY_OPERATION = os.environ.get("KB8022_LEGACY_OPERATION") == "1"
LEGACY_MATCHED_FALLBACK = os.environ.get("KB8022_LEGACY_MATCHED_FALLBACK") == "1"


def parse_step_pred(raw):
    """``KEY=VALUE`` 步骤判据；``pre:`` / ``post:`` 前缀表示相对锚点步骤的先后。"""
    order = None
    text = raw
    for prefix in ("pre:", "post:"):
        if text.startswith(prefix):
            order, text = prefix[:-1], text[len(prefix):]
            break
    for regex_key in ("sql~", "skip-reason~"):
        if text.startswith(regex_key):
            # 正则判据写成 ``sql~REGEX``（也接受 ``sql~=REGEX``），避免正则里的 = 被误切。
            key, value = regex_key, text[len(regex_key):]
            value = value[1:] if value.startswith("=") else value
            if not value:
                raise ValueError(f"步骤判据 {regex_key} 需要非空正则：{raw}")
            return {"order": order, "key": key, "value": value, "raw": raw}
    if "=" not in text:
        raise ValueError(f"步骤判据需要 KEY=VALUE：{raw}")
    key, value = text.split("=", 1)
    key = key.strip()
    if key not in STEP_PRED_VALUES:
        raise ValueError(f"未知步骤判据键 {key}；允许：{', '.join(sorted(STEP_PRED_VALUES))}")
    allowed = STEP_PRED_VALUES[key]
    if allowed is not None and value not in allowed:
        raise ValueError(f"步骤判据 {key} 只接受 {allowed}：{raw}")
    if key in ("errno", "diag-code", "diag-count", "affected") and value not in ("none",) \
            and not (value.lstrip("-").isdigit()):
        raise ValueError(f"步骤判据 {key} 需要整数或 none：{raw}")
    return {"order": order, "key": key, "value": value, "raw": raw}


def step_pred_ok(step, key, value):
    """单步是否满足一个判据（判据只读该步骤自己的执行结果）。

    fix-04 A06/A07：否定判据（none / empty）必须落在**已执行且采集可靠**的步骤上；
    未执行步骤、采集失败、来源不可靠、旧档缺计数、明细被截断时一律不成立，
    避免「缺字段」被当成「没有诊断 / 没有错误 / 结果为空」。
    """
    diags = step["diagnostics"]
    executed = bool(step.get("executed"))
    state = step.get("diagnostics_state") or "unknown"
    truncated = bool(step.get("diagnostics_truncated"))

    def has(level):
        return any(d["level"] == level for d in diags)

    def reliable():
        """否定判据可用：已执行、诊断状态明确（empty/nonempty）、明细未截断。"""
        return executed and state in ("empty", "nonempty") and not truncated

    if key == "phase":
        return step["phase"] == value
    if key == "verdict":
        return step["verdict"] == value
    if key == "executed":
        return str(step["executed"]) == value
    if key == "errno":
        if value == "none":
            return executed and not step["errno"]
        return executed and step["errno"] == int(value)
    if key == "warnings":
        return has("Warning") if value == "any" else (reliable() and not has("Warning"))
    if key == "notes":
        return has("Note") if value == "any" else (reliable() and not has("Note"))
    if key == "errors":
        return has("Error") if value == "any" else (reliable() and not has("Error"))
    if key == "diagnostics":
        if value == "any":
            return state == "nonempty"
        return state == "empty"
    if key == "diagnostics-state":
        return state == value
    if key == "diag-level":
        return state == "nonempty" and has(value)
    if key == "diag-code":
        return state == "nonempty" and any(d["code"] == int(value) for d in diags)
    if key == "diag-count":
        count = step.get("diagnostics_count")
        if value == "none":
            return count is None
        return count is not None and count == int(value)
    if key == "diag-truncated":
        return str(1 if truncated else 0) == value
    if key == "affected":
        if value == "none":
            return executed and step.get("affected") is None
        return executed and step.get("affected") == int(value)
    if key == "rows":
        rows = step.get("rows")
        if value == "any":
            return executed and rows is not None and bool(rows)
        # empty 只表示「已执行且结果集为空」；rows 为 null（未执行或语句报错）不算空
        return executed and rows is not None and not rows
    if key == "sql~":
        return bool(re.search(value, step["sql"] or ""))
    if key == "skip-reason~":
        return bool(re.search(value, step.get("skip_reason") or ""))
    raise ValueError(f"未知步骤判据键 {key}")


def load_steps(con, case_ids):
    """最新运行中这些用例的步骤（含诊断），按 (case_id, seq) 排序。"""
    out = {cid: [] for cid in case_ids}
    ids = sorted(case_ids)
    for start in range(0, len(ids), 400):
        chunk = ids[start:start + 400]
        marks = ",".join("?" for _ in chunk)
        rows = con.execute(
            "SELECT s.run_id, s.case_id, s.step_id, s.seq, s.phase, s.sql, s.expected_json, "
            "s.errno, s.message, s.sqlstate, s.affected, s.rows_json, s.verdict, s.skipped, "
            "s.skip_reason, s.diagnostics_count, s.diagnostics_truncated, "
            "s.diagnostics_max_retained, s.diagnostics_detail_limit, s.diagnostics_error, "
            "s.diagnostics_source_unclear, s.diagnostics_method, s.diagnostics_state "
            "FROM steps s JOIN runs r ON r.run_id = s.run_id AND r.is_latest = 1 "
            f"WHERE s.case_id IN ({marks}) ORDER BY s.case_id, s.seq", chunk).fetchall()
        diags = {}
        for row in con.execute(
                "SELECT d.run_id, d.case_id, d.step_id, d.level, d.code, d.message FROM diagnostics d "
                "JOIN runs r ON r.run_id = d.run_id AND r.is_latest = 1 "
                f"WHERE d.case_id IN ({marks}) ORDER BY d.step_id, d.level, d.code", chunk):
            diags.setdefault((row["run_id"], row["case_id"], row["step_id"]), []).append(
                {"level": row["level"], "code": row["code"], "message": row["message"]})
        for row in rows:
            step = {
                "run_id": row["run_id"], "case_id": row["case_id"], "step_id": row["step_id"],
                "seq": row["seq"], "phase": row["phase"], "sql": row["sql"],
                "expected": json.loads(row["expected_json"] or "null"),
                "errno": row["errno"], "message": row["message"], "sqlstate": row["sqlstate"],
                "affected": row["affected"], "rows": json.loads(row["rows_json"] or "null"),
                "verdict": row["verdict"],
                "executed": 0 if (row["skipped"] == 1 or row["verdict"] == "skipped") else 1,
                "skip_reason": row["skip_reason"],
                "diagnostics": diags.get((row["run_id"], row["case_id"], row["step_id"]), []),
                # fix-04 A06：诊断观测完整贯通到查询端
                "diagnostics_count": row["diagnostics_count"],
                "diagnostics_truncated": bool(row["diagnostics_truncated"]),
                "diagnostics_max_retained": row["diagnostics_max_retained"],
                "diagnostics_detail_limit": row["diagnostics_detail_limit"],
                "diagnostics_error": row["diagnostics_error"],
                "diagnostics_source_unclear": bool(row["diagnostics_source_unclear"]),
                "diagnostics_method": row["diagnostics_method"],
                "diagnostics_state": row["diagnostics_state"],
            }
            out.setdefault(row["case_id"], []).append(step)
    return out


def step_candidates(steps, scope, matched_step_ids=None):
    """按 --step-scope 选出候选步骤（旧接口，保留给历史调用方）。"""
    if scope == "case":
        return list(steps)
    if scope == "matched" and matched_step_ids:
        return [s for s in steps if s["step_id"] in matched_step_ids]
    return [s for s in steps if s["phase"] not in STEP_NONINFRA_PHASES]


def binding_declarations(con, binding_ids):
    """命中的绑定及其声明的步骤列表：[(binding_id, declared_steps)]。"""
    out = []
    for binding_id in binding_ids:
        row = con.execute("SELECT steps_json FROM case_bindings WHERE binding_id=?",
                          (binding_id,)).fetchone()
        if row is None:
            continue
        try:
            declared = json.loads(row[0] or "[]")
        except ValueError:
            declared = []
        if isinstance(declared, str):
            declared = [declared]
        out.append((binding_id, declared))
    return out


def expand_binding_steps(declared, case_steps):
    """把绑定声明的步骤展开成该用例内实际存在的步骤。

    合同（contracts/terms.md §3.3）：``steps`` 必须是该用例内存在的步骤 ID 列表，或 ``"all"``。
    返回 ``(step_ids, source, missing)``：
    - 声明含 ``"all"`` → 该用例内**全部**步骤（source="all"）；
    - 显式列表       → 只保留该用例内存在的步骤（source="explicit"），不存在的记入 missing；
    - 空列表         → 空集合（source="none"，即「绑定无步骤」）。
    """
    present = {s["step_id"] for s in case_steps}
    declared = list(declared or [])
    if "all" in declared:
        return set(present), "all", []
    missing = [d for d in declared if d not in present]
    return {d for d in declared if d in present}, ("explicit" if declared else "none"), missing


def matched_scope(case_steps, declarations):
    """--step-scope matched 的候选步骤（fix-04 B05）。

    declarations 只包含被实体级条件命中的绑定。返回 (候选步骤, info)，info["state"]：
      no_binding_selected      没有选择任何绑定 —— 不得退回全例；
      binding_no_steps         选中的绑定都没有声明步骤；
      binding_steps_not_found  绑定声明了步骤，但这些步骤在该用例中不存在；
      binding_all_steps        至少一个绑定声明 ["all"]；
      binding_explicit_steps   全部为显式步骤列表。
    """
    if not declarations:
        return [], {"state": "no_binding_selected", "bindings": [], "missing": []}
    ids, sources, missing, per_binding = set(), [], [], []
    for binding_id, declared in declarations:
        step_ids, source, miss = expand_binding_steps(declared, case_steps)
        ids |= step_ids
        sources.append(source)
        missing += [{"binding_id": binding_id, "step_id": m} for m in miss]
        per_binding.append({"binding_id": binding_id, "source": source,
                            "declared": list(declared), "expanded_count": len(step_ids)})
    if not ids:
        state = ("binding_steps_not_found" if "explicit" in sources else "binding_no_steps")
    elif "all" in sources:
        state = "binding_all_steps"
    else:
        state = "binding_explicit_steps"
    return ([s for s in case_steps if s["step_id"] in ids],
            {"state": state, "bindings": per_binding, "missing": missing})


def scope_candidates(case_steps, declarations, scope):
    """步骤候选范围；matched 范围不再静默退回全例。"""
    if scope == "case":
        return list(case_steps), {"state": "case", "bindings": [], "missing": []}
    noninfra = [s for s in case_steps if s["phase"] not in STEP_NONINFRA_PHASES]
    if scope == "noninfra":
        return noninfra, {"state": "noninfra", "bindings": [], "missing": []}
    if LEGACY_MATCHED_FALLBACK:
        # 仅用于复现 fix-03 审计反例：["all"] 不展开、没有绑定时退回全部非基础步骤
        declared = {d for _, steps in declarations for d in (steps or [])}
        if declared:
            return ([s for s in case_steps if s["step_id"] in declared],
                    {"state": "legacy_matched", "bindings": [], "missing": []})
        return noninfra, {"state": "legacy_fallback", "bindings": [], "missing": []}
    return matched_scope(case_steps, declarations)


def match_operation(case_steps, declarations, anchor, conds, scope):
    """fix-04 B04：同一次操作严格模式。

    目标操作必须同时满足：
      (a) 锚点判据（动作）；
      (b) 全部不带前后缀的步骤判据（errno、受影响行数、诊断……）；
      (c) 属于「同时满足全部实体级条件的那个绑定」所声明的步骤。
    声明为 ["all"] 的绑定无法证明输入属于这一次操作，不参与命中。
    前后判据（pre:/post:）在独立范围内选取，不受输入绑定步骤限制。
    返回 (是否命中, 命中记录, 统计)。
    """
    picked = {}
    extra = Counter()
    plain = [c for c in conds if c["order"] is None]
    ordered = [c for c in conds if c["order"] is not None]
    precise, all_declared = [], []
    for binding_id, declared in declarations:
        step_ids, source, _missing = expand_binding_steps(declared, case_steps)
        if source == "all":
            all_declared.append(binding_id)
        elif step_ids:
            precise.append((binding_id, step_ids, source))
    extra["all_steps_rejected"] = len(all_declared)
    if not precise:
        extra["no_precise_binding"] = 1
        return False, picked, extra
    hits = []
    for step in case_steps:
        if not step_pred_ok(step, anchor["key"], anchor["value"]):
            continue
        if not all(step_pred_ok(step, c["key"], c["value"]) for c in plain):
            continue
        owners = [b for b, ids, _src in precise if step["step_id"] in ids]
        if owners:
            hits.append((step, owners))
    if not hits:
        extra["binding_steps_not_covering_operation"] = 1
        return False, picked, extra
    range_steps = (case_steps if scope == "case"
                   else [s for s in case_steps if s["phase"] not in STEP_NONINFRA_PHASES])
    operations = []
    for step, owners in hits:
        ref = step["seq"]
        record = {
            "step_id": step["step_id"], "seq": ref, "phase": step["phase"], "sql": step["sql"],
            "errno": step["errno"], "affected": step["affected"], "executed": step["executed"],
            "verdict": step["verdict"], "diagnostics_state": step.get("diagnostics_state"),
            "diagnostics_count": step.get("diagnostics_count"),
            "binding_ids": owners, "input_scope_precise": True, "ordered_picks": {},
        }
        local, ok = {}, True
        for c in ordered:
            if c["order"] == "pre":
                found = [x for x in range_steps if x["seq"] < ref
                         and step_pred_ok(x, c["key"], c["value"])]
            else:
                found = [x for x in range_steps if x["seq"] > ref
                         and step_pred_ok(x, c["key"], c["value"])]
            if not found:
                ok = False
                break
            local[c["raw"]] = [x["step_id"] for x in found]
        if ok:
            record["ordered_picks"] = local
            operations.append(record)
    if not operations:
        extra["pre_post_not_satisfied"] = 1
        return False, picked, extra
    picked["anchor"] = [o["step_id"] for o in operations]
    picked["same_step"] = [o["step_id"] for o in operations]
    picked["operation"] = operations
    for record in operations:
        for key, value in record["ordered_picks"].items():
            picked[key] = sorted(set(picked.get(key, []) + value))
    return True, picked, extra


_PLAN_DEPS = {}


def plan_dependencies(package):
    """冻结计划里的步骤依赖：{case_id: {step_id: {"requires": [...], "independent": bool}}}。

    计划里的 ``requires`` 用计划内步骤序号（从 1 开始），执行器把第 n 个计划步骤记为
    ``<case_id>.sNN``（lab/mysql8022/run.py），这里按同一规则换算。
    """
    if package in _PLAN_DEPS:
        return _PLAN_DEPS[package]
    out = {}
    path = PLANS / f"{package}.json"
    if path.is_file():
        try:
            plan = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            plan = {}
        for case in plan.get("cases", []):
            case_id = case.get("case_id")
            steps = case.get("steps") or []
            ids = [step.get("step_id") or f"{case_id}.s{i:02d}"
                   for i, step in enumerate(steps, start=1)]
            mapping = {}
            for index, step in enumerate(steps):
                requires = []
                for ref in (step.get("requires") or []):
                    if isinstance(ref, int) and 1 <= ref <= len(ids):
                        requires.append(ids[ref - 1])
                    elif isinstance(ref, str):
                        requires.append(ref)
                mapping[ids[index]] = {"requires": requires,
                                       "independent": bool(step.get("independent"))}
            out[case_id] = mapping
    _PLAN_DEPS[package] = out
    return out


def annotate_operation_steps(steps, operation_step_ids, dependencies):
    """给 operation 模式返回的步骤补上与目标操作的依赖关系。"""
    ops = set(operation_step_ids or [])
    if not ops:
        return steps

    def closure(start):
        seen, stack = set(), list(dependencies.get(start, {}).get("requires", []))
        while stack:
            current = stack.pop()
            if current in seen:
                continue
            seen.add(current)
            stack += dependencies.get(current, {}).get("requires", [])
        return seen

    out = []
    for step in steps:
        step = dict(step)
        info = dependencies.get(step["step_id"], {})
        step["requires"] = info.get("requires", [])
        step["declared_independent"] = info.get("independent", False)
        if step["step_id"] in ops:
            step["relation_to_operation"] = "operation"
            step["depends_on_operation"] = True
        else:
            step["relation_to_operation"] = (
                "before" if step["seq"] < min(s["seq"] for s in steps
                                              if s["step_id"] in ops) else "after")
            step["depends_on_operation"] = bool(closure(step["step_id"]) & ops)
        out.append(step)
    return out


def match_step_conds(steps, anchor, conds, mode):
    """返回 (是否满足, 命中的步骤 id 记录)。

    anchor 为 None 或一个判据；``pre:``/``post:`` 判据相对锚点步骤的 seq 比较。
    ``mode='same'``：不带前后缀的判据必须**同时落在同一个步骤**（同一操作）；
    ``mode='any'``：每个判据可以由不同步骤满足（跨步骤）。
    """
    picked = {}
    anchor_steps = []
    if anchor is not None:
        anchor_steps = [s for s in steps if step_pred_ok(s, anchor["key"], anchor["value"])]
        if not anchor_steps:
            return False, picked
        anchor_steps.sort(key=lambda s: s["seq"])
        picked["anchor"] = [s["step_id"] for s in anchor_steps]
    plain = [c for c in conds if c["order"] is None]
    ordered = [c for c in conds if c["order"] is not None]
    if plain and mode == "anchor":
        # 判据必须落在锚点步骤本身（锚点 + 判据 = 同一个被测操作）
        if not anchor_steps:
            return False, picked
        hits = [s for s in anchor_steps if all(step_pred_ok(s, c["key"], c["value"]) for c in plain)]
        if not hits:
            return False, picked
        picked["anchor_step"] = [s["step_id"] for s in hits]
        plain = []
    if plain:
        if mode == "same":
            hits = [s for s in steps if all(step_pred_ok(s, c["key"], c["value"]) for c in plain)]
            if not hits:
                return False, picked
            picked["same_step"] = [s["step_id"] for s in hits]
        else:
            for c in plain:
                hits = [s for s in steps if step_pred_ok(s, c["key"], c["value"])]
                if not hits:
                    return False, picked
                picked[f"any:{c['raw']}"] = [s["step_id"] for s in hits]
    for c in ordered:
        if not anchor_steps:
            return False, picked
        ref = anchor_steps[0]["seq"]
        hits = []
        for s in steps:
            if c["order"] == "pre" and not s["seq"] < ref:
                continue
            if c["order"] == "post" and not s["seq"] > ref:
                continue
            if step_pred_ok(s, c["key"], c["value"]):
                hits.append(s)
        if not hits:
            return False, picked
        # raw 已经带 pre:/post: 前缀，直接用它做键（修复前被重复拼成 "pre:pre:..."）
        picked[c["raw"]] = [s["step_id"] for s in hits]
    return True, picked


def distinct_assignment(group_bindings, identity=None):
    """每组一个绑定，且不同组必须落在**真实不同的对象**上；返回 {组名: binding_id} 或 None。

    fix-04 B05：同一对象的两个绑定（例如同一列 t.b 的 subject 与 context）不算两个对象，
    ``identity(binding_id)`` 返回 (entity_kind, entity_ref)。
    """
    names = sorted(group_bindings, key=lambda n: len(group_bindings[n]))
    used, used_objects = set(), set()
    identity = identity or (lambda binding_id: binding_id)

    def rec(index):
        if index == len(names):
            return {}
        name = names[index]
        for binding_id in sorted(group_bindings[name]):
            obj = identity(binding_id)
            if binding_id in used or obj in used_objects:
                continue
            used.add(binding_id)
            used_objects.add(obj)
            rest = rec(index + 1)
            if rest is not None:
                return {name: binding_id, **rest}
            used.discard(binding_id)
            used_objects.discard(obj)
        return None

    return rec(0)


_RELATION_CACHE = {"con": None, "relations": {}, "superseded": {}, "untraced": []}


def _load_relations(con):
    if _RELATION_CACHE["con"] is con:
        return _RELATION_CACHE
    relations = {}
    for row in con.execute(
            "SELECT claim_id, historical, applicable_version, adjudication_json, "
            "superseded_by_json, supersedes_json FROM claim_meta "
            "WHERE coalesce(historical, 0) = 1 "
            "   OR coalesce(superseded_by_json, '[]') <> '[]' "
            "   OR coalesce(supersedes_json, '[]') <> '[]'"):
        def load(value, default):
            try:
                return json.loads(value) if value else default
            except ValueError:
                return default
        relations[row["claim_id"]] = {
            "historical": bool(row["historical"]),
            "applicable_version": row["applicable_version"],
            "adjudication": load(row["adjudication_json"], None),
            "superseded_by": load(row["superseded_by_json"], []),
            "supersedes": load(row["supersedes_json"], []),
        }
    # fix-05 05-05：historical=1 或 superseded_by 非空都算「已被替代」；
    # 两者不一致、或标记为历史却没有替代结论，由 checks/fix05_current_claims.py 报错。
    superseded = {cid: rel["superseded_by"] for cid, rel in relations.items()
                  if rel["historical"] or rel["superseded_by"]}
    untraced = sorted(cid for cid, by in superseded.items() if not by)
    _RELATION_CACHE.update({"con": con, "relations": relations,
                            "superseded": superseded, "untraced": untraced})
    return _RELATION_CACHE


def claim_relations_map(con):
    """带替代关系的结论：{claim_id: {historical, applicable_version, adjudication,
    superseded_by, supersedes}}（同一连接只扫描一次 claim_meta）。"""
    return _load_relations(con)["relations"]


def superseded_claims(con):
    """已被替代的结论（fix-04 A05 / fix-05 05-05）：返回 {claim_id: [替代它的结论]}。

    默认入口（claims 列表、atoms、coverage、gaps、summary、resolve、组合矩阵、关联深度统计）
    一律不采用这些结论；只有显式历史入口（--include-superseded 或 --claim-id）才取回。
    """
    return _load_relations(con)["superseded"]


def superseded_untraced(con):
    """被标记为历史/已被替代、却没有登记替代结论的 ID（不可追溯，必须由检查报错）。"""
    return _load_relations(con)["untraced"]


def claim_state_entry(con, claim_id):
    """单个结论的当前/历史状态与替代关系（供 atoms / resolve / evidence 回显）。"""
    rel = claim_relations_map(con).get(claim_id)
    superseded = superseded_claims(con)
    return {
        "state": "superseded" if claim_id in superseded else "current",
        "historical": bool(rel["historical"]) if rel else False,
        "applicable_version": rel["applicable_version"] if rel else None,
        "superseded_by": rel["superseded_by"] if rel else [],
        "supersedes": rel["supersedes"] if rel else [],
        "adjudication": rel["adjudication"] if rel else None,
    }


CLAIM_IDS_SEMANTICS = (
    "claim_ids / claim_ids_current 只含当前有效结论（historical=0 且未被替代）；"
    "已被替代的历史解释单列在 historical_claim_ids，并给出替代关系；"
    "需要历史解释时显式加 --include-superseded 或按 --claim-id 查询，"
    "历史结论不得用于当前裁决、覆盖统计或组合矩阵。"
)


def claim_relation_fields(row):
    """把被替代关系整理成查询输出字段。"""
    def load(value, default):
        try:
            return json.loads(value) if value else default
        except ValueError:
            return default
    return {
        "historical": bool(row.get("historical")),
        "applicable_version": row.get("applicable_version"),
        "adjudication": load(row.get("adjudication_json"), None),
        "superseded_by": load(row.get("superseded_by_json"), []),
        "supersedes": load(row.get("supersedes_json"), []),
    }


def filter_superseded(items, superseded, include, key="claim_id"):
    """默认剔除已被替代的结论；include=True 或显式按 claim_id 查询时保留。"""
    if include:
        return items
    return [i for i in items if i.get(key) not in superseded]


def superseded_for_case(con, case_id):
    """该用例关联的、已被替代的结论（fix-04 A05）：默认不参与裁决，但必须能追溯到替代结论。"""
    rows = con.execute(
        "SELECT DISTINCT c.claim_id, m.superseded_by_json, m.applicable_version "
        "FROM claims c JOIN claim_links l ON l.claim_id = c.claim_id "
        "JOIN claim_meta m ON m.claim_id = c.claim_id "
        "JOIN runs r ON r.run_id = l.run_id AND r.is_latest = 1 "
        "WHERE l.case_id = ? AND coalesce(m.superseded_by_json, '[]') <> '[]' "
        "ORDER BY c.claim_id", (case_id,)).fetchall()
    out = []
    for row in rows:
        try:
            by = json.loads(row["superseded_by_json"] or "[]")
        except ValueError:
            by = []
        out.append({"claim_id": row["claim_id"], "superseded_by": by,
                    "applicable_version": row["applicable_version"]})
    return out


def claim_details(con, case_id, statuses=None, include_superseded=False):
    """用例关联的结论（最新运行），带版本与被引用步骤，便于引用时定位。

    fix-04 A05：默认不返回已被替代的历史解释；include_superseded=True 时可追溯。
    """
    rows = con.execute(
        "SELECT DISTINCT c.claim_id, c.status, c.statement, c.run_id, r.version, "
        "r.version_comment, r.build_sha256 FROM claims c "
        "JOIN claim_links l ON l.claim_id = c.claim_id "
        "JOIN runs r ON r.run_id = l.run_id AND r.is_latest = 1 "
        "WHERE l.case_id = ? ORDER BY c.claim_id", (case_id,)).fetchall()
    out = []
    superseded = superseded_claims(con)
    for row in rows:
        if statuses and row["status"] not in statuses:
            continue
        if not include_superseded and row["claim_id"] in superseded:
            continue
        has_use = index_has_use_columns(con)
        steps = [dict(s) for s in con.execute(
            ("SELECT l.step_id, coalesce(l.effective_use, l.use) AS use, "
             "  l.declared_use, l.effective_use, l.bucket, "
             "  l.independent_criterion, l.criterion_level, l.effective_use_reason, "
             if has_use else
             "SELECT l.step_id, l.use AS use, NULL AS declared_use, NULL AS effective_use, "
             "  NULL AS bucket, NULL AS independent_criterion, NULL AS criterion_level, "
             "  NULL AS effective_use_reason, ")
            + "  coalesce(e.phase, s.phase) AS phase, "
            "  coalesce(e.verdict, s.verdict) AS verdict, "
            "  coalesce(e.executed, CASE WHEN s.skipped = 1 OR s.verdict = 'skipped' THEN 0 ELSE 1 END) "
            "    AS executed, "
            "  coalesce(e.sql, s.sql) AS sql "
            "FROM claim_links l "
            "LEFT JOIN claim_step_evidence e "
            "  ON e.claim_id = l.claim_id AND e.run_id = l.run_id "
            " AND e.case_id = l.case_id AND e.step_id = l.step_id "
            "LEFT JOIN steps s ON s.run_id = l.run_id AND s.case_id = l.case_id "
            " AND s.step_id = l.step_id "
            "WHERE l.claim_id = ? AND l.run_id = ? AND l.case_id = ? AND l.step_id IS NOT NULL "
            "ORDER BY l.step_id", (row["claim_id"], row["run_id"], case_id))]
        out.append({
            "claim_id": row["claim_id"], "status": row["status"], "statement": row["statement"],
            "run_id": row["run_id"], "version": row["version"],
            "version_comment": row["version_comment"], "build_sha256": row["build_sha256"],
            "steps": steps,
        })
    return out


def atoms_items(con, case_conds, binding_conds, same_binding, package,
                not_case_conds=(), not_binding_conds=(), entity_conds=(), entity_groups=None,
                step_anchor=None, step_conds=(), step_scope="noninfra", step_mode="same",
                claim_status=(), terminal_state=(), with_steps=False, with_claims=False,
                include_superseded=False):
    """多条件交集检索（原子因子）。

    case_conds   : [(factor_id, level_id), ...]  用例级条件，必须同时成立于同一用例
    binding_conds: [(role, factor_id, level_id), ...]  实体级条件
    same_binding : True 时所有实体级条件必须落在**同一个绑定**（同一实体）上；
                   False 时允许落在同一用例的不同绑定上（跨对象关系）
    返回 (items, gap)：gap 给出每个条件的候选数与最终交集，用于说明「未覆盖」而不是用相似用例冒充。

    fix-03 任务 12 的扩展（缺省参数时行为与旧调用完全一致）：
    not_case_conds / not_binding_conds : 排除条件（用例不得带该用例级因子等级 /
                                         不得存在满足该角色+因子等级的绑定）
    entity_conds : [(role, kind, ref_regex), ...]  按绑定实体本身（角色/实体类型/实体引用正则）检索，
                    不依赖因子等级；用于「函数参数角色」这类没有原子因子等级的实体
    entity_groups: {组名: [(role, factor_id, level_id), ...]}  组内条件必须落在同一个绑定上，
                    不同组必须由**两两不同的绑定**满足（跨对象关系，如外键父列/子列）
    step_anchor / step_conds / step_scope / step_mode : 步骤级判据（同一操作 / 跨步骤 / 相对锚点）
    claim_status / terminal_state : 按结论状态与用例终态过滤（已验证与冲突分开返回）
    with_steps / with_claims : 附带步骤证据（SQL、预期、实测、诊断）与结论引用（版本、步骤）
    """
    entity_groups = entity_groups or {}
    cond_stats = []
    case_sets = []
    for fid, lid in case_conds:
        rows = con.execute("SELECT case_id FROM case_factors WHERE factor_id=? AND level_id=?",
                           (fid, lid)).fetchall()
        ids = {r[0] for r in rows}
        case_sets.append(ids)
        cond_stats.append({"scope": "case", "factor_id": fid, "level_id": lid,
                           "candidates": len(ids)})
    binding_maps = []
    for role, fid, lid in binding_conds:
        rows = con.execute(
            "SELECT binding_id, case_id FROM case_binding_factors "
            "WHERE role=? AND factor_id=? AND level_id=?", (role, fid, lid)).fetchall()
        mapping = {r[0]: r[1] for r in rows}
        binding_maps.append(mapping)
        cond_stats.append({"scope": "binding", "role": role, "factor_id": fid, "level_id": lid,
                           "candidates": len(mapping), "cases": len(set(mapping.values()))})
    entity_stats = []
    entity_maps = []
    for role, kind, ref_regex in entity_conds:
        rows = con.execute("SELECT binding_id, case_id, entity_kind, entity_ref FROM case_bindings "
                           "WHERE role=?", (role,)).fetchall()
        mapping = {}
        for row in rows:
            if kind and row["entity_kind"] != kind:
                continue
            if ref_regex and not re.search(ref_regex, row["entity_ref"] or ""):
                continue
            mapping[row["binding_id"]] = row["case_id"]
        entity_maps.append(mapping)
        entity_stats.append({"scope": "entity", "role": role, "entity_kind": kind,
                             "entity_ref": ref_regex, "candidates": len(mapping),
                             "cases": len(set(mapping.values()))})
    group_stats = []
    group_maps = {}
    for name in sorted(entity_groups):
        conds = entity_groups[name]
        common = None
        for role, fid, lid in conds:
            rows = con.execute(
                "SELECT binding_id, case_id FROM case_binding_factors "
                "WHERE role=? AND factor_id=? AND level_id=?", (role, fid, lid)).fetchall()
            mapping = {r[0]: r[1] for r in rows}
            common = mapping if common is None else {b: c for b, c in common.items() if b in mapping}
        common = common or {}
        group_maps[name] = common
        group_stats.append({"group": name, "conditions": [
            {"role": r, "factor_id": f, "level_id": l} for r, f, l in conds],
            "candidates": len(common), "cases": len(set(common.values()))})
    pool = binding_maps + entity_maps
    result = None
    for ids in case_sets:
        result = ids if result is None else (result & ids)
    if result is None:
        # 旧口径：完全没有条件时返回空并说明「没有给出任何条件」。
        # 只有在使用扩展条件（实体分组 / 排除 / 步骤 / 状态过滤）时，才从全部用例起步。
        if (pool or entity_groups or not_case_conds or not_binding_conds
                or step_anchor is not None or step_conds or claim_status or terminal_state):
            result = {r[0] for r in con.execute("SELECT case_id FROM cases")}
        else:
            result = set()
    result = result or set()
    matched_bindings = {}
    if pool:
        if same_binding:
            common = set(pool[0])
            for mapping in pool[1:]:
                common &= set(mapping)
            cases = {pool[0][b] for b in common}
            for b in common:
                matched_bindings.setdefault(pool[0][b], []).append(b)
        else:
            cases = None
            for mapping in pool:
                ids = set(mapping.values())
                cases = ids if cases is None else (cases & ids)
            cases = cases or set()
            for mapping in pool:
                for b, cid in mapping.items():
                    if cid in cases:
                        matched_bindings.setdefault(cid, []).append(b)
        result = result & cases if case_conds else cases
    stages = [("factors", len(result))]
    group_object_conflicts = 0
    if entity_groups:
        identity = {}
        candidate_bindings = sorted({b for mapping in group_maps.values() for b in mapping})
        for start in range(0, len(candidate_bindings), 400):
            chunk = candidate_bindings[start:start + 400]
            marks = ",".join("?" for _ in chunk)
            for row in con.execute(
                    "SELECT binding_id, entity_kind, entity_ref FROM case_bindings "
                    f"WHERE binding_id IN ({marks})", chunk):
                identity[row[0]] = (row[1], row[2])
        for stat in group_stats:
            stat["objects"] = len({identity.get(b, b) for b in group_maps[stat["group"]]})
        keep = set()
        for cid in result:
            groups = {name: {b for b, c in group_maps[name].items() if c == cid}
                      for name in group_maps}
            if any(not groups[name] for name in groups):
                continue
            assignment = distinct_assignment(groups, identity.get)
            if assignment is None:
                # 各组单独都有候选绑定，但落不到两两不同的真实对象上
                group_object_conflicts += 1
                continue
            keep.add(cid)
            for name, binding_id in assignment.items():
                matched_bindings.setdefault(cid, []).append(binding_id)
        result = keep
        stages.append(("entity_groups", len(result)))
    exclusion_stats = []
    for fid, lid in not_case_conds:
        ids = {r[0] for r in con.execute(
            "SELECT case_id FROM case_factors WHERE factor_id=? AND level_id=?",
            (fid, lid)).fetchall()}
        removed = len(result & ids)
        result = result - ids
        exclusion_stats.append({"scope": "not-case", "factor_id": fid, "level_id": lid,
                                "cases": len(ids), "removed": removed})
    for role, fid, lid in not_binding_conds:
        ids = {r[0] for r in con.execute(
            "SELECT case_id FROM case_binding_factors WHERE role=? AND factor_id=? AND level_id=?",
            (role, fid, lid)).fetchall()}
        removed = len(result & ids)
        result = result - ids
        exclusion_stats.append({"scope": "not-binding", "role": role, "factor_id": fid,
                                "level_id": lid, "cases": len(ids), "removed": removed})
    if exclusion_stats:
        stages.append(("exclusions", len(result)))
    step_stats = None
    step_picks = {}
    scope_info = {}
    steps_by_case = None
    decl_cache = {}

    def declarations_for(cid):
        if cid not in decl_cache:
            decl_cache[cid] = binding_declarations(con, matched_bindings.get(cid, []))
        return decl_cache[cid]

    if step_anchor is not None or step_conds:
        steps_by_case = load_steps(con, result)
        kept = set()
        step_stats = {"scope": step_scope, "mode": step_mode, "anchor": step_anchor,
                      "conditions": list(step_conds), "cases_with_steps": 0, "matched": 0}
        binding_states = Counter()
        operation_stats = Counter()
        for cid in result:
            steps = steps_by_case.get(cid) or []
            if not steps:
                continue
            step_stats["cases_with_steps"] += 1
            declarations = declarations_for(cid)
            candidates, info = scope_candidates(steps, declarations, step_scope)
            if step_mode == "operation" and not LEGACY_OPERATION:
                ok, picked, extra = match_operation(steps, declarations, step_anchor,
                                                    step_conds, step_scope)
                operation_stats.update(extra)
            else:
                mode = "anchor" if step_mode == "operation" else step_mode
                ok, picked = match_step_conds(candidates, step_anchor, step_conds, mode)
            binding_states[info.get("state", "unknown")] += 1
            scope_info[cid] = info
            if ok:
                kept.add(cid)
                step_picks[cid] = picked
        step_stats["matched"] = len(kept)
        step_stats["binding_states"] = dict(binding_states)
        # 绑定声明了、但该用例里不存在的步骤必须看得见（不能悄悄变成「无步骤」）
        missing = sorted({(cid, m["binding_id"], m["step_id"])
                          for cid, info in scope_info.items() for m in info.get("missing", [])})
        step_stats["declared_steps_missing"] = {
            "count": len(missing), "truncated": len(missing) > 50,
            "items": [{"case_id": c, "binding_id": b, "step_id": s} for c, b, s in missing[:50]],
        }
        if step_mode == "operation":
            step_stats["operation"] = dict(operation_stats)
            step_stats["same_binding_forced"] = True
            step_stats["legacy_fallback"] = bool(LEGACY_OPERATION)
        result = kept
        stages.append(("steps", len(result)))
    filter_stats = []
    if terminal_state:
        allowed = {r[0] for r in con.execute(
            "SELECT case_id FROM v_results WHERE terminal_state IN (%s)"
            % ",".join("?" for _ in terminal_state), tuple(terminal_state)).fetchall()}
        removed = len(result - allowed)
        result = result & allowed
        filter_stats.append({"filter": "terminal_state", "values": list(terminal_state),
                             "cases": len(allowed), "removed": removed})
    if claim_status:
        allowed = set()
        # fix-05 05-05：被替代的历史结论不得让用例进入默认结果（否则默认入口混入历史解释）
        superseded_map = superseded_claims(con)
        superseded_only = set()
        for row in con.execute(
                "SELECT DISTINCT l.case_id, c.claim_id, c.status FROM claims c "
                "JOIN claim_links l ON l.claim_id = c.claim_id "
                "JOIN runs r ON r.run_id = l.run_id AND r.is_latest = 1"):
            if row["status"] not in claim_status:
                continue
            if row["claim_id"] in superseded_map and not include_superseded:
                superseded_only.add(row["case_id"])
                continue
            allowed.add(row["case_id"])
        dropped = sorted(superseded_only - allowed)
        removed = len(result - allowed)
        result = result & allowed
        filter_stats.append({"filter": "claim_status", "values": list(claim_status),
                             "cases": len(allowed), "removed": removed,
                             "superseded_excluded_cases": dropped})
    if filter_stats:
        stages.append(("filters", len(result)))
    if package:
        allowed = {r[0] for r in con.execute("SELECT case_id FROM cases WHERE package=?",
                                             (package,)).fetchall()}
        result = result & allowed
        stages.append(("package", len(result)))
    if with_steps and steps_by_case is None:
        steps_by_case = load_steps(con, result)
    items = []
    for cid in sorted(result):
        row = con.execute("SELECT case_id, package, scenario_id, expect, notes FROM cases "
                          "WHERE case_id=?", (cid,)).fetchone()
        if row is None:
            continue
        res = con.execute("SELECT terminal_state, outcome, run_id, reason_code, divergence_json "
                          "FROM v_results WHERE case_id=?", (cid,)).fetchone()
        factors = [dict(r) for r in con.execute(
            "SELECT factor_id, level_id FROM case_factors WHERE case_id=? ORDER BY factor_id",
            (cid,))]
        bindings = []
        for b in matched_bindings.get(cid, []):
            bnd = con.execute("SELECT binding_id, role, entity_kind, entity_ref, decl, steps_json "
                              "FROM case_bindings WHERE binding_id=?", (b,)).fetchone()
            if bnd is None:
                continue
            item = dict(bnd)
            declared = json.loads(item.pop("steps_json") or "[]")
            item["steps"] = declared
            case_steps = (steps_by_case or {}).get(cid)
            if case_steps is not None:
                # fix-04 B05：["all"] 展开为用例内实际步骤；声明了不存在的步骤要看得见
                expanded, source, missing = expand_binding_steps(declared, case_steps)
                item["steps_source"] = source
                item["steps_expanded"] = sorted(expanded)
                item["steps_expanded_count"] = len(expanded)
                item["steps_missing"] = missing
            item["factors"] = [dict(r) for r in con.execute(
                "SELECT factor_id, level_id FROM case_binding_factors WHERE binding_id=? "
                "ORDER BY factor_id", (b,))]
            bindings.append(item)
        # fix-05 05-05：默认只取当前有效结论；历史结论单列并标注状态与替代关系
        linked_claims = [r[0] for r in con.execute(
            "SELECT DISTINCT l.claim_id FROM claim_links l "
            "JOIN runs r ON r.run_id = l.run_id AND r.is_latest = 1 "
            "WHERE l.case_id = ? ORDER BY l.claim_id", (cid,))]
        sup_here = superseded_claims(con)
        current_claims = [c for c in linked_claims if c not in sup_here]
        historical_claims_here = [c for c in linked_claims if c in sup_here]
        claims = linked_claims if include_superseded else current_claims
        entry = {
            "case_id": cid,
            "package": row["package"],
            "scenario_id": row["scenario_id"],
            "expect": row["expect"],
            "terminal_state": res["terminal_state"] if res else None,
            "outcome": res["outcome"] if res else None,
            "run_id": res["run_id"] if res else None,
            # fix-04 A05：分歧用例即使终态为 as_expected，也必须能看到判定原因码与方向分歧
            "reason_code": res["reason_code"] if res else None,
            "direction_divergence": (json.loads(res["divergence_json"])
                                     if res and res["divergence_json"] else None),
            "case_factors": factors,
            "matched_bindings": bindings,
            # fix-05 05-05：claim_ids 默认只含当前有效结论（兼容字段，语义已收紧）
            "claim_ids": claims,
            "claim_ids_current": current_claims,
            "historical_claim_ids": historical_claims_here,
            "claim_ids_include_superseded": bool(include_superseded),
            "claim_id_status": {c: claim_state_entry(con, c) for c in linked_claims},
            "claim_ids_note": CLAIM_IDS_SEMANTICS,
        }
        if with_steps or step_anchor is not None or step_conds:
            steps = (steps_by_case or {}).get(cid, [])
            declarations = declarations_for(cid)
            candidates, info = scope_candidates(steps, declarations, step_scope)
            if step_mode == "operation" and not LEGACY_OPERATION and cid in step_picks:
                op_ids = [o["step_id"] for o in step_picks[cid].get("operation", [])]
                candidates = annotate_operation_steps(
                    candidates, op_ids, plan_dependencies(row["package"]).get(cid, {}))
            if with_steps:
                entry["steps"] = candidates
                entry["steps_scope"] = dict(info, scope=step_scope)
            if cid in step_picks:
                entry["step_matches"] = step_picks[cid]
        superseded_here = superseded_for_case(con, cid)
        if superseded_here:
            entry["superseded_claims"] = superseded_here
        # fix-04 B05：matched_claim_ids 必须与返回的结论详情一致，全部上下文另列
        details = claim_details(con, cid, set(claim_status) or None,
                                include_superseded=include_superseded)
        matched_claim_ids = [c["claim_id"] for c in details]
        context_claim_ids = linked_claims
        superseded_map = superseded_claims(con)
        other_claims = []
        for other in context_claim_ids:
            if other in matched_claim_ids:
                continue
            status_row = con.execute("SELECT status FROM claims WHERE claim_id=?",
                                     (other,)).fetchone()
            if other in superseded_map and not include_superseded:
                reason = "superseded"
            elif claim_status and (status_row and status_row[0] not in claim_status):
                reason = "status_not_selected"
            else:
                reason = "not_returned"
            other_claims.append({"claim_id": other,
                                 "status": status_row[0] if status_row else None,
                                 "reason": reason})
        entry["matched_claim_ids"] = matched_claim_ids
        entry["context_claim_ids"] = context_claim_ids
        entry["other_claims"] = other_claims
        if with_claims:
            entry["claims"] = details
        items.append(entry)
    gap = {"conditions": cond_stats, "intersection": len(result),
           "same_binding": bool(same_binding),
           "empty_reason": None}
    if entity_stats:
        gap["entity_conditions"] = entity_stats
    if group_stats:
        gap["entity_groups"] = group_stats
        gap["entity_group_object_conflicts"] = group_object_conflicts
    if exclusion_stats:
        gap["exclusions"] = exclusion_stats
    if step_stats is not None:
        gap["step_conditions"] = step_stats
    if filter_stats:
        gap["filters"] = filter_stats
    extended = bool(entity_stats or group_stats or exclusion_stats
                    or step_stats is not None or filter_stats)
    if extended:
        gap["stages"] = [{"stage": name, "cases": count} for name, count in stages]
    if not result:
        all_stats = cond_stats + entity_stats + group_stats
        if not cond_stats and not extended:
            gap["empty_reason"] = "没有给出任何条件"
        else:
            zero = [c for c in all_stats if c["candidates"] == 0]
            if zero:
                gap["empty_reason"] = ("以下条件没有任何用例/绑定：" + "；".join(
                    f"{c.get('scope', 'group')}:{c.get('role', '') or c.get('group', '')}:"
                    f"{c.get('factor_id', '')}={c.get('level_id', '')}" for c in zero))
            elif extended:
                reasons = []
                for name, count in stages:
                    if count == 0 and name != "factors":
                        reasons.append({"entity_groups": "实体分组（跨对象）无满足的绑定组合",
                                        "exclusions": "排除条件把候选全部排除",
                                        "steps": "没有步骤满足步骤判据",
                                        "filters": "结论状态/终态过滤后为空",
                                        "package": "限定包内没有候选"}.get(name, name))
                if step_stats is not None:
                    states = step_stats.get("binding_states") or {}
                    if states.get("no_binding_selected"):
                        reasons.append("--step-scope matched 但没有选择绑定（不得退回全例）")
                    if states.get("binding_no_steps"):
                        reasons.append("命中的绑定没有声明任何步骤（绑定无步骤）")
                    if states.get("binding_steps_not_found"):
                        reasons.append("绑定声明的步骤在该用例中不存在（声明步骤缺失）")
                    if (step_stats.get("operation") or {}).get("no_precise_binding"):
                        reasons.append("同一次操作严格模式：命中的绑定没有可定位的步骤声明")
                    if (step_stats.get("operation") or {}).get("all_steps_rejected"):
                        reasons.append("同一次操作严格模式：绑定声明为全部步骤，无法证明输入属于该操作")
                    if (step_stats.get("operation") or {}).get(
                            "binding_steps_not_covering_operation"):
                        reasons.append("同一次操作严格模式：绑定声明的步骤不覆盖目标操作")
                gap["empty_reason"] = ("；".join(reasons) if reasons
                                       else "各条件单独有候选，但交集为空（组合未覆盖）")
            else:
                gap["empty_reason"] = "各条件单独有候选，但交集为空（组合未覆盖）"
    return items, gap


def page(items, limit, offset):
    """Return (page_items, has_more) using the fetch-one-extra rule."""
    window = items[offset:offset + limit + 1]
    return window[:limit], len(window) > limit


def emit(con, items, limit, offset, as_json, title, has_more, extra=None):
    echo = build_echo(con, items)
    truncated = bool(has_more)
    payload = {"query": title, "build": echo, "count": len(items), "limit": limit, "offset": offset,
               "truncated": truncated, "next_offset": offset + limit if truncated else None,
               "items": items}
    if extra:
        payload.update(extra)
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
        return 0
    print(f"[{echo['target']} / {echo['version']} / {echo['version_comment']}] {title}")
    print(f"命中 {len(items)} 条，limit={limit} offset={offset}"
          + ("，已截断（下一页 offset=%d）" % (offset + limit) if truncated else ""))
    for item in items:
        print(json.dumps(item, ensure_ascii=False))
    return 0


def index_main(argv):
    parser = argparse.ArgumentParser(prog="lookup.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("resolve", "factors", "claims", "gaps", "coverage", "evidence", "case", "summary",
                 "atoms"):
        p = sub.add_parser(name)
        p.add_argument("--json", action="store_true")
        p.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
        p.add_argument("--offset", type=int, default=0)
        # fix-04 A05：默认排除已被替代的结论；需要追溯历史解释时显式打开
        p.add_argument("--include-superseded", action="store_true",
                       help="包含已被替代的历史结论（默认排除）")
        if name == "resolve":
            p.add_argument("text")
        if name in ("factors", "claims", "gaps"):
            p.add_argument("--package")
        if name == "factors":
            p.add_argument("--factor-id")
            p.add_argument("--role")
        if name == "claims":
            p.add_argument("--status")
            p.add_argument("--claim-id")
        if name == "coverage":
            p.add_argument("--package")
            p.add_argument("--factor-id")
            p.add_argument("--level-id")
            p.add_argument("--case-id")
            p.add_argument("--binding-role", help="只匹配绑定级因子（原子因子），按角色过滤")
        if name == "evidence":
            p.add_argument("--claim-id")
            p.add_argument("--step-id")
            p.add_argument("--case-id")
            p.add_argument("--run-id")
            p.add_argument("--full", action="store_true",
                           help="返回被引用用例的完整上下文（默认只返回被引用的步骤）")
            p.add_argument("--use",
                           help="逗号分隔的**实际可用用途**（effective_use）："
                                "support,observe,contradict,prepare,recheck,skipped,pending；"
                                "声明用途（declared_use）只随行返回，不参与过滤")
        if name == "case":
            p.add_argument("case_id")
        if name == "atoms":
            p.add_argument("--package")
            p.add_argument("--case-cond", action="append", default=[],
                           metavar="FACTOR_ID=LEVEL_ID", help="用例级条件，可重复")
            p.add_argument("--binding-cond", action="append", default=[],
                           metavar="ROLE:FACTOR_ID=LEVEL_ID", help="实体级条件，可重复")
            p.add_argument("--same-binding", action="store_true",
                           help="所有实体级条件必须落在同一个绑定（同一实体）上")
            p.add_argument("--not-case-cond", action="append", default=[],
                           metavar="FACTOR_ID=LEVEL_ID",
                           help="排除条件：用例不得带该用例级因子等级，可重复")
            p.add_argument("--not-binding-cond", action="append", default=[],
                           metavar="ROLE:FACTOR_ID=LEVEL_ID",
                           help="排除条件：用例不得存在满足该角色+因子等级的绑定，可重复")
            p.add_argument("--entity-cond", action="append", default=[],
                           metavar="ROLE[:KIND[:REF_REGEX]]",
                           help="按绑定实体本身检索（角色/实体类型/实体引用正则），可重复；"
                                "与 --binding-cond 一起受 --same-binding 约束")
            p.add_argument("--entity-group", action="append", default=[],
                           metavar="GROUP:ROLE:FACTOR_ID=LEVEL_ID",
                           help="实体分组：同组条件必须落在同一个绑定上，不同组必须由两两不同的绑定满足"
                                "（跨对象关系，如外键父列/子列），可重复")
            p.add_argument("--step-cond", action="append", default=[],
                           metavar="[pre:|post:]KEY=VALUE",
                           help="步骤判据，可重复；KEY 取 "
                                + ",".join(sorted(STEP_PRED_VALUES))
                                + "；pre:/post: 相对 --step-anchor 的步骤先后")
            p.add_argument("--step-anchor", metavar="KEY=VALUE",
                           help="锚点步骤判据（pre:/post: 判据以它的 seq 为界）")
            p.add_argument("--step-scope", default="noninfra", choices=STEP_SCOPES,
                           help="步骤判据与 --with-steps 的候选范围：noninfra（默认，排除 reset/cleanup）、"
                                "case（全部步骤）、matched（命中绑定引用的步骤）")
            p.add_argument("--step-mode", default="same", choices=STEP_MODES,
                           help="same（默认）：不带前后缀的步骤判据必须落在同一个步骤（同一操作）；"
                                "any：各判据可由不同步骤满足（跨步骤）；"
                                "anchor：不带前后缀的判据必须落在 --step-anchor 命中的步骤本身；"
                                "operation（fix-04 B04）：目标操作必须同时满足锚点、全部无前后缀判据，"
                                "且属于满足全部实体级条件的那个绑定声明的步骤")
            p.add_argument("--claim-status", action="append", default=[],
                           metavar="STATUS", help="只保留至少有一条该状态结论的用例，可重复")
            p.add_argument("--terminal-state", action="append", default=[],
                           metavar="STATE", help="只保留该终态的用例，可重复")
            p.add_argument("--with-steps", action="store_true",
                           help="附带命中范围内的步骤证据（SQL、预期、实测、诊断）")
            p.add_argument("--with-claims", action="store_true",
                           help="附带结论引用（状态、run_id、版本与被引用步骤）")
    args = parser.parse_args(argv)
    if args.offset < 0:
        parser.error("--offset 不能为负")
    limit = max(1, min(args.limit, MAX_LIMIT))
    con = connect()
    if args.command == "resolve":
        include_sup = bool(getattr(args, "include_superseded", False))
        items, has_more = page(resolve_items(con, args.text, include_sup), limit, args.offset)
        superseded = superseded_claims(con)
        return emit(con, items, limit, args.offset, args.json, f"resolve {args.text!r}", has_more,
                    extra={"superseded_excluded": sorted(superseded) if not include_sup else [],
                           "claim_ids_semantics": CLAIM_IDS_SEMANTICS})
    if args.command == "factors":
        rows = run_query(con, "factors", {"package": args.package, "factor_id": args.factor_id,
                                          "role": args.role, "limit": limit + 1, "offset": args.offset})
        items, has_more = page(rows, limit, 0)
        return emit(con, items, limit, args.offset, args.json, "factors", has_more)
    if args.command == "claims":
        rows = run_query(con, query_name_for(con, "claims"),
                         {"package": args.package, "status": args.status,
                          "claim_id": args.claim_id, "limit": limit + 1,
                          "offset": args.offset})
        superseded = superseded_claims(con)
        include = bool(getattr(args, "include_superseded", False)) or bool(args.claim_id)
        rows = filter_superseded(rows, superseded, include)
        untraced = set(superseded_untraced(con))
        for row in rows:
            row.update(claim_relation_fields(row))
            row["claim_state"] = "superseded" if row["claim_id"] in superseded else "current"
            if row["claim_id"] in superseded:
                if row["claim_id"] in untraced:
                    row["note"] = ("该结论被标记为历史解释但没有登记替代结论（不可追溯）："
                                   "默认不参与裁决，必须先补齐替代关系")
                else:
                    row["note"] = ("该结论已被替代：" + "、".join(superseded[row["claim_id"]])
                                   + "；默认不参与裁决，显式查询仍可追溯")
        items, has_more = page(rows, limit, 0)
        return emit(con, items, limit, args.offset, args.json, "claims", has_more,
                    extra={"superseded_excluded": sorted(superseded) if not include else [],
                           "superseded_untraced": sorted(untraced),
                           "claim_ids_semantics": CLAIM_IDS_SEMANTICS})
    if args.command == "gaps":
        include_sup = bool(getattr(args, "include_superseded", False))
        items, has_more = page(gaps_items(con, args.package, include_sup), limit, args.offset)
        superseded = superseded_claims(con)
        return emit(con, items, limit, args.offset, args.json, "gaps", has_more,
                    extra={"superseded_excluded": sorted(superseded) if not include_sup else [],
                           "claim_ids_semantics": CLAIM_IDS_SEMANTICS})
    if args.command == "coverage":
        rows = run_query(con, "coverage", dict(vars(args), limit=limit + 1))
        items, has_more = page(rows, limit, 0)
        return emit(con, items, limit, args.offset, args.json, "coverage", has_more,
                    extra={"claim_ids_semantics": CLAIM_IDS_SEMANTICS})
    if args.command == "evidence":
        uses = None
        if args.use:
            uses = [u.strip() for u in args.use.split(",") if u.strip()]
            unknown = sorted(set(uses) - set(EVIDENCE_USES))
            if unknown:
                parser.error(f"--use 含未知用途 {unknown}；允许：{', '.join(EVIDENCE_USES)}")
            uses = ",".join(uses)
        rows = run_query(con, query_name_for(con, "evidence"),
                         {"case_id": args.case_id, "run_id": args.run_id,
                          "claim_id": args.claim_id, "step_id": args.step_id,
                          "use": uses, "full": 1 if args.full else 0,
                          "limit": limit + 1, "offset": args.offset})
        items, has_more = page(rows, limit, 0)
        skipped = [i for i in items if i.get("executed") == 0]
        if skipped:
            print(f"注意：{len(skipped)} 个步骤在运行中被跳过（executed=0），没有执行结果，"
                  "不得当作执行成功", file=sys.stderr)
        diverged = [i for i in items
                    if i.get("declared_use") and i.get("effective_use")
                    and i["declared_use"] != i["effective_use"]]
        if diverged:
            print(f"注意：{len(diverged)} 个被引用步骤的声明用途与实际可用用途不同"
                  "（declared_use ≠ effective_use），引用时必须按 effective_use 读取；"
                  "声明为 support 但实际不是的步骤不得当作支持证据", file=sys.stderr)
        if args.claim_id and not args.full and any(i.get("use") == "case" for i in items):
            print("注意：该结论仍是整例引用（legacy-case-level/1），尚未迁移到步骤级证据",
                  file=sys.stderr)
        extra = None
        if args.claim_id:
            relation = claim_state_entry(con, args.claim_id)
            extra = {"claim_relation": relation}
            if relation["state"] == "superseded":
                print("注意：该结论是已被替代的历史解释（适用版本："
                      + str(relation["applicable_version"] or "未登记")
                      + "），不得用于当前裁决；现行裁决："
                      + "、".join(relation["superseded_by"] or ["未登记（不可追溯）"]),
                      file=sys.stderr)
        return emit(con, items, limit, args.offset, args.json, "evidence", has_more, extra=extra)
    if args.command == "case":
        row = con.execute("SELECT * FROM cases WHERE case_id=?", (args.case_id,)).fetchone()
        if row is None:
            print(f"未找到用例 {args.case_id}")
            return 1
        case = dict(row)
        case["factors"] = json.loads(case.pop("factors_json"))
        case["resolved"] = json.loads(case.pop("resolved_json"))
        case["series"] = json.loads(case.pop("series_json"))
        case["bindings"] = [dict(b) for b in con.execute(
            "SELECT * FROM case_bindings WHERE case_id=?", (args.case_id,))]
        case["results"] = [dict(r) for r in con.execute(
            "SELECT * FROM v_results WHERE case_id=?", (args.case_id,))]
        return emit(con, [case], 1, 0, args.json, f"case {args.case_id}", False)
    if args.command == "atoms":
        case_conds, binding_conds = [], []
        for raw in args.case_cond:
            if "=" not in raw:
                parser.error(f"--case-cond 需要 FACTOR_ID=LEVEL_ID：{raw}")
            fid, lid = raw.split("=", 1)
            case_conds.append((fid, lid))
        for raw in args.binding_cond:
            if ":" not in raw or "=" not in raw:
                parser.error(f"--binding-cond 需要 ROLE:FACTOR_ID=LEVEL_ID：{raw}")
            role, rest = raw.split(":", 1)
            fid, lid = rest.split("=", 1)
            binding_conds.append((role, fid, lid))
        not_case_conds, not_binding_conds, entity_conds = [], [], []
        for raw in args.not_case_cond:
            if "=" not in raw:
                parser.error(f"--not-case-cond 需要 FACTOR_ID=LEVEL_ID：{raw}")
            fid, lid = raw.split("=", 1)
            not_case_conds.append((fid, lid))
        for raw in args.not_binding_cond:
            if ":" not in raw or "=" not in raw:
                parser.error(f"--not-binding-cond 需要 ROLE:FACTOR_ID=LEVEL_ID：{raw}")
            role, rest = raw.split(":", 1)
            fid, lid = rest.split("=", 1)
            not_binding_conds.append((role, fid, lid))
        for raw in args.entity_cond:
            parts = raw.split(":", 2)
            if not parts or not parts[0]:
                parser.error(f"--entity-cond 需要 ROLE[:KIND[:REF_REGEX]]：{raw}")
            entity_conds.append((parts[0], parts[1] if len(parts) > 1 and parts[1] else None,
                                 parts[2] if len(parts) > 2 and parts[2] else None))
        entity_groups = {}
        for raw in args.entity_group:
            if raw.count(":") < 2 or "=" not in raw:
                parser.error(f"--entity-group 需要 GROUP:ROLE:FACTOR_ID=LEVEL_ID：{raw}")
            group, rest = raw.split(":", 1)
            role, rest = rest.split(":", 1)
            fid, lid = rest.split("=", 1)
            if not group or not role:
                parser.error(f"--entity-group 需要非空组名与角色：{raw}")
            entity_groups.setdefault(group, []).append((role, fid, lid))
        try:
            step_anchor = parse_step_pred(args.step_anchor) if args.step_anchor else None
            step_conds = [parse_step_pred(raw) for raw in args.step_cond]
        except ValueError as exc:
            parser.error(str(exc))
        if any(c["order"] for c in step_conds) and step_anchor is None:
            parser.error("pre:/post: 步骤判据需要同时给出 --step-anchor")
        same_binding = bool(args.same_binding)
        if args.step_mode == "operation":
            # fix-04 B04：同一次操作严格模式的前置约束（缺一不可，避免静默降级）
            if step_anchor is None:
                parser.error("--step-mode operation 需要 --step-anchor 指明被测的那一次操作")
            if not binding_conds and not entity_conds:
                parser.error("--step-mode operation 需要至少一个实体级条件"
                             "（--binding-cond / --entity-cond）指明输入绑定")
            if entity_groups:
                parser.error("--step-mode operation 不能与 --entity-group 同用："
                             "跨对象关系不是同一次操作的输入")
            same_binding = True
        if step_anchor is not None and step_anchor["order"] is not None:
            parser.error("--step-anchor 不能带 pre:/post: 前缀")
        items, gap = atoms_items(
            con, case_conds, binding_conds, same_binding, args.package,
            not_case_conds=not_case_conds, not_binding_conds=not_binding_conds,
            entity_conds=entity_conds, entity_groups=entity_groups,
            step_anchor=step_anchor, step_conds=step_conds, step_scope=args.step_scope,
            step_mode=args.step_mode, claim_status=tuple(args.claim_status),
            terminal_state=tuple(args.terminal_state), with_steps=args.with_steps,
            with_claims=args.with_claims,
            include_superseded=bool(getattr(args, "include_superseded", False)))
        window, has_more = page(items, limit, args.offset)
        title = "atoms " + " ".join(args.case_cond + args.binding_cond + args.not_case_cond
                                    + args.not_binding_cond + args.entity_cond
                                    + args.entity_group + args.step_cond
                                    + ([f"anchor:{args.step_anchor}"] if args.step_anchor else [])
                                    + args.claim_status + args.terminal_state)
        return emit(con, window, limit, args.offset, args.json, title, has_more, extra={"gap": gap})
    if args.command == "summary":
        themes = [dict(r) for r in con.execute("SELECT * FROM themes ORDER BY package")]
        states = [dict(r) for r in con.execute(
            "SELECT package, terminal_state, COUNT(*) AS n FROM v_results "
            "GROUP BY package, terminal_state ORDER BY package, terminal_state")]
        # fix-05 05-05：默认聚合只算当前有效结论；历史结论单列（claims_all 为含历史全量）
        superseded = superseded_claims(con)
        claims_all = [dict(r) for r in con.execute(
            "SELECT package, status, COUNT(*) AS n FROM claims GROUP BY package, status "
            "ORDER BY package, status")]
        claims_current, claims_historical = [], []
        for row in con.execute(
                "SELECT c.package, c.status, c.claim_id FROM claims c "
                "ORDER BY c.package, c.status, c.claim_id"):
            bucket = claims_historical if row["claim_id"] in superseded else claims_current
            if bucket and bucket[-1]["package"] == row["package"] and bucket[-1]["status"] == row["status"]:
                bucket[-1]["n"] += 1
            else:
                bucket.append({"package": row["package"], "status": row["status"], "n": 1})
        conflict_total = sum(r["n"] for r in claims_all if r["status"] == "conflict")
        conflict_hist = sum(r["n"] for r in claims_historical if r["status"] == "conflict")
        totals = {
            "total": sum(r["n"] for r in claims_all),
            "current": sum(r["n"] for r in claims_current),
            "historical": sum(r["n"] for r in claims_historical),
            "conflict_total": conflict_total,
            "conflict_current": conflict_total - conflict_hist,
            "conflict_historical": conflict_hist,
        }
        items = [{
            "themes": themes,
            "terminal_states": states,
            "claims": claims_current,
            "claims_all": claims_all,
            "claims_historical": claims_historical,
            "claim_totals": totals,
            "claim_totals_note": (
                "claims / claim_totals.current 只统计当前有效结论（historical=0 且未被替代）；"
                "claims_all 为含历史结论的全量，claims_historical 为已被替代的历史解释；"
                "conflict 结论按 总数 = 当前 + 历史 分列，历史解释不参与当前裁决与覆盖统计。"),
            "superseded_excluded": sorted(superseded),
            "superseded_untraced": superseded_untraced(con),
        }]
        return emit(con, items, 1, 0, args.json, "summary", False)
    return 1


def main():
    import sys
    argv = sys.argv[1:]
    if argv[:1] == ["versions"]:
        from tools.sql_versions.lookup import main as versions_main
        return versions_main(argv[1:])
    if argv[:1] == ["history"]:
        import runpy
        module = Path(__file__).resolve().parent / "knowledge/mysql-history/history.py"
        return runpy.run_path(str(module))["search"](argv[1:])
    legacy = bool(argv and "=" in argv[0] and not argv[0].startswith("-")) or \
        any(a in ("--dir", "--compare", "--jsonl") for a in argv)
    if legacy:
        parser = argparse.ArgumentParser(description="历史快照检索（MySQL 8.0.45，只读）")
        parser.add_argument("filters", metavar="key=value", nargs="*")
        parser.add_argument("--dir", type=Path, default=SNAPSHOT)
        parser.add_argument("--compare", type=Path)
        parser.add_argument("--jsonl", action="store_true")
        args = parser.parse_args(argv)
        return legacy_main(args)
    return index_main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
