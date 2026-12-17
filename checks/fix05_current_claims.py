"""fix-05 05-05 验收：历史结论与当前有效结论分离（只读 CLI + 只读索引）。

    python3 -B checks/fix05_current_claims.py                 # 正测：正常数据必须全部通过
    python3 -B checks/fix05_current_claims.py --negative NAME # 负测：在一次性副本注入错误，必须非零退出
    python3 -B checks/fix05_current_claims.py --run-negatives # 负测驱动：逐个注入并要求检查真的失败

口径（fix-05 05-05）：
- 当前有效结论 = claim_meta.historical=0 且 superseded_by_json='[]'；
- 历史结论     = historical=1 或 superseded_by_json 非空（两者必须一致，且必须能反查到真实替代结论）；
- 默认入口（claims 列表 / atoms / coverage / gaps / summary / resolve / 组合矩阵 / 关联深度统计）
  只采用当前有效结论；历史结论必须显式（--include-superseded 或 --claim-id）才能取回，
  且取回时必须带 historical / applicable_version / superseded_by / adjudication。

本脚本只读 build/kb-8022.sqlite；负测在临时目录的一次性副本上执行，绝不修改正式索引。
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = Path(os.environ.get("KB8022_INDEX") or ROOT / "build" / "kb-8022.sqlite")

# 独立审计（reviews/audit-8022-fix-04-independent/README.md）确认的两条历史解释及其现行裁决
HISTORICAL = [
    {
        "package": "T-type-binary",
        "historical_claim": "clm.T-type-binary.deep-trg-after-assign-new-conflict",
        "replacement_claim": "clm.T-type-binary.deep-trg-assign-new-after-rejected",
        "old_case": "cas.T-type-binary.trg-after-assign-new-conflict.1076",
        "current_case": "cas.T-type-binary.trg-assign-new-after-rejected.1902",
        "cell": "C-BINARY-E6-0010",
    },
    {
        "package": "T-type-varbinary",
        "historical_claim": "clm.T-type-varbinary.deep-trg-after-assign-new-conflict",
        "replacement_claim": "clm.T-type-varbinary.deep-trg-assign-new-after-rejected",
        "old_case": "cas.T-type-varbinary.trg-after-assign-new-conflict.1077",
        "current_case": "cas.T-type-varbinary.trg-assign-new-after-rejected.1902",
        "cell": "C-VARBINARY-E6-0010",
    },
]

NEGATIVES = {
    # 默认入口混入被替代结论：抹掉 BINARY 历史结论的替代关系
    "drop-supersession-binary": {
        "sql": ["UPDATE claim_meta SET historical=0, superseded_by_json='[]' "
                "WHERE claim_id='clm.T-type-binary.deep-trg-after-assign-new-conflict'"],
        "expect_groups": ["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G10", "G11"],
    },
    # 矩阵把旧 AFTER 用例计入当前覆盖：抹掉 VARBINARY 历史结论的替代关系
    "drop-supersession-varbinary": {
        "sql": ["UPDATE claim_meta SET historical=0, superseded_by_json='[]' "
                "WHERE claim_id='clm.T-type-varbinary.deep-trg-after-assign-new-conflict'"],
        "expect_groups": ["G10", "G11"],
    },
    # 历史入口反查不到替代关系：替代结论指向不存在的 ID
    "broken-replacement": {
        "sql": ["UPDATE claim_meta SET superseded_by_json="
                "'[\"clm.T-type-binary.deep-trg-assign-new-after-DOES-NOT-EXIST\"]' "
                "WHERE claim_id='clm.T-type-binary.deep-trg-after-assign-new-conflict'"],
        "expect_groups": ["G1", "G11"],
    },
    # 把现行裁决错标成历史：历史标记没有替代关系（不可追溯）
    "untraced-historical": {
        "sql": ["UPDATE claim_meta SET historical=1 "
                "WHERE claim_id='clm.T-type-binary.deep-trg-assign-new-after-rejected'"],
        "expect_groups": ["G9", "G10", "G11"],
    },
}


# --------------------------------------------------------------------------- 工具
def cli(args, index=None):
    env = dict(os.environ)
    env["KB8022_INDEX"] = str(index or INDEX)
    proc = subprocess.run([sys.executable, "-B", "lookup.py", *args, "--json"],
                          cwd=str(ROOT), env=env, capture_output=True, text=True)
    payload = {}
    if proc.stdout.strip():
        try:
            payload = json.loads(proc.stdout)
        except ValueError:
            payload = {"_parse_error": proc.stdout[:200]}
    return proc.returncode, payload, proc.stderr


def db(index=None):
    con = sqlite3.connect(f"file:{index or INDEX}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def matrix_cells(index=None):
    sys.path.insert(0, str(ROOT))
    from tools import fix03_combination_matrix as M
    M.INDEX = Path(index or INDEX)
    rows, _dims, _dropped, _ne, _np, _pc = M.build()
    return {r["组合ID"]: r for r in rows}


def gaps_tool(index, out_dir):
    env = dict(os.environ)
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "tools.fix03_gaps", "--index", str(index),
         "--out", str(out_dir)],
        cwd=str(ROOT), env=env, capture_output=True, text=True)
    payload = {}
    if proc.stdout.strip():
        last = proc.stdout.strip().splitlines()[-1]
        try:
            payload = json.loads(last)
        except ValueError:
            try:
                payload = ast.literal_eval(last)  # tools.fix03_gaps 打印的是 Python dict
            except (ValueError, SyntaxError):
                payload = {"_raw": proc.stdout[-400:]}
    return proc.returncode, payload, proc.stderr


# --------------------------------------------------------------------------- 环境预检
def env_note(err):
    """把「索引结构与打包查询不匹配」识别为环境问题，与数据问题分开报告。"""
    if err and "no such column" in err:
        m = re.search(r"no such column: ([\w.]+)", err)
        return ("环境/索引结构：索引缺少列 "
                + (m.group(1) if m else "?")
                + "（fix-05 05-04 新增列；必须先发布并重建索引 "
                  "`python3 -m tools.factor_index.build`，否则本检查不能给出通过结论）")
    return None


def preflight(index=None):
    problems = []
    for args in (["claims", "--limit", "1"], ["evidence", "--limit", "1"],
                 ["atoms", "--limit", "1", "--with-claims"], ["coverage", "--limit", "1"],
                 ["gaps", "--limit", "1"], ["summary"], ["resolve", "SUBSTRING", "--limit", "1"]):
        rc, _payload, err = cli(args, index)
        if rc != 0:
            problems.append({"command": " ".join(args),
                             "problem": env_note(err) or f"CLI 退出码 {rc}：{err[:200]}"})
    return problems


# fix-05 05-04 重建索引后 claim_links / claim_step_evidence / claim_contrary 会新增的列；
# 仅用于在**一次性副本**上验证本检查（模拟重建后的结构），不得当作正式索引。
SIM_SCHEMA_SQL = [
    "ALTER TABLE claim_links ADD COLUMN declared_use TEXT",
    "ALTER TABLE claim_links ADD COLUMN effective_use TEXT",
    "ALTER TABLE claim_links ADD COLUMN bucket TEXT",
    "ALTER TABLE claim_links ADD COLUMN independent_criterion INTEGER",
    "ALTER TABLE claim_links ADD COLUMN criterion_level TEXT",
    "ALTER TABLE claim_links ADD COLUMN effective_use_reason TEXT",
    "ALTER TABLE claim_links ADD COLUMN target_criterion_json TEXT",
    "UPDATE claim_links SET declared_use = use, effective_use = use",
    "ALTER TABLE claim_step_evidence ADD COLUMN declared_use TEXT",
    "ALTER TABLE claim_step_evidence ADD COLUMN effective_use TEXT",
    "ALTER TABLE claim_step_evidence ADD COLUMN effective_use_reason TEXT",
    "ALTER TABLE claim_step_evidence ADD COLUMN effective_use_source TEXT",
    "ALTER TABLE claim_step_evidence ADD COLUMN bucket TEXT",
    "ALTER TABLE claim_step_evidence ADD COLUMN independent_criterion INTEGER",
    "ALTER TABLE claim_step_evidence ADD COLUMN criterion_level TEXT",
    "ALTER TABLE claim_step_evidence ADD COLUMN target_criterion_json TEXT",
    "UPDATE claim_step_evidence SET declared_use = use, effective_use = use",
    "ALTER TABLE claim_contrary ADD COLUMN declared_use TEXT",
    "ALTER TABLE claim_contrary ADD COLUMN effective_use TEXT",
    "ALTER TABLE claim_contrary ADD COLUMN effective_use_reason TEXT",
    "ALTER TABLE claim_contrary ADD COLUMN effective_use_source TEXT",
    "ALTER TABLE claim_contrary ADD COLUMN bucket TEXT",
    "ALTER TABLE claim_contrary ADD COLUMN independent_criterion INTEGER",
    "ALTER TABLE claim_contrary ADD COLUMN criterion_level TEXT",
    "ALTER TABLE claim_contrary ADD COLUMN target_criterion_json TEXT",
    "UPDATE claim_contrary SET declared_use = use, effective_use = use",
]


def simulate_0504_schema(index_copy):
    con = sqlite3.connect(str(index_copy))
    for sql in SIM_SCHEMA_SQL:
        con.execute(sql)
    con.commit()
    con.close()


# --------------------------------------------------------------------------- 检查组
def g1_claims_command(ctx):
    """claims：默认列表只含当前有效；显式/--include-superseded 可追溯历史。"""
    fails = []
    for h in HISTORICAL:
        pkg, old, new = h["package"], h["historical_claim"], h["replacement_claim"]
        rc, payload, err = cli(["claims", "--package", pkg, "--status", "conflict", "--limit", "200"],
                               ctx["index"])
        ids = {i["claim_id"] for i in payload.get("items", [])}
        if rc != 0:
            fails.append(f"{pkg}: claims 默认列表退出码 {rc} {err[:120]}")
        if old in ids:
            fails.append(f"{pkg}: 默认结论列表仍含已被替代的历史结论 {old}")
        rc, payload, _ = cli(["claims", "--package", pkg, "--status", "conflict",
                              "--include-superseded", "--limit", "200"], ctx["index"])
        if old not in {i["claim_id"] for i in payload.get("items", [])}:
            fails.append(f"{pkg}: --include-superseded 时历史结论未出现")
        # 显式历史入口：必须带 historical / applicable_version / superseded_by / adjudication
        rc, payload, err = cli(["claims", "--claim-id", old], ctx["index"])
        items = payload.get("items", [])
        if rc != 0 or not items:
            fails.append(f"{pkg}: 显式查询历史结论失败 exit={rc} {err[:120]}")
            continue
        item = items[0]
        if not item.get("historical"):
            fails.append(f"{pkg}: 历史结论 historical 标记丢失")
        if not item.get("applicable_version"):
            fails.append(f"{pkg}: 历史结论缺少 applicable_version")
        if new not in (item.get("superseded_by") or []):
            fails.append(f"{pkg}: 历史结论 superseded_by 未指向现行裁决 {new}：{item.get('superseded_by')}")
        if not item.get("adjudication"):
            fails.append(f"{pkg}: 历史结论缺少 adjudication（裁决依据）")
        if not item.get("note"):
            fails.append(f"{pkg}: 历史结论缺少「已被替代」提示 note")
        # 现行裁决必须真实存在且为 verified
        rc, payload, _ = cli(["claims", "--claim-id", new], ctx["index"])
        items = payload.get("items", [])
        if not items or items[0].get("status") != "verified":
            fails.append(f"{pkg}: 替代结论 {new} 不存在或状态不是 verified")
        elif old not in (items[0].get("supersedes") or []):
            fails.append(f"{pkg}: 替代结论未反向登记 supersedes")
    return fails


def g2_atoms_claim_ids(ctx):
    """atoms：claim_ids 默认只含当前有效；历史单列并标注状态与替代关系。"""
    fails = []
    for h in HISTORICAL:
        pkg, old, new = h["package"], h["historical_claim"], h["replacement_claim"]
        case_cond = (f"fac.{pkg}.deep-trigger=lvl.{pkg}.deep-trigger."
                     "trg-after-assign-new-conflict")
        rc, payload, err = cli(["atoms", "--case-cond", case_cond, "--with-claims",
                                "--limit", "10"], ctx["index"])
        items = payload.get("items", [])
        if rc != 0 or not items:
            fails.append(f"{pkg}: atoms 未命中 {h['old_case']} exit={rc} {err[:120]}")
            continue
        item = items[0]
        if item["case_id"] != h["old_case"]:
            fails.append(f"{pkg}: atoms 命中用例不是 {h['old_case']}：{item['case_id']}")
        if old in (item.get("claim_ids") or []):
            fails.append(f"{pkg}: atoms 默认 claim_ids 仍含历史结论 {old}")
        if old not in (item.get("historical_claim_ids") or []):
            fails.append(f"{pkg}: atoms 未单列 historical_claim_ids")
        if item.get("claim_ids_current") != item.get("claim_ids"):
            fails.append(f"{pkg}: claim_ids_current 与默认 claim_ids 不一致")
        status = (item.get("claim_id_status") or {}).get(old)
        if not status or status.get("state") != "superseded":
            fails.append(f"{pkg}: claim_id_status 未把 {old} 标为 superseded：{status}")
        elif new not in (status.get("superseded_by") or []):
            fails.append(f"{pkg}: claim_id_status 未给出替代关系：{status}")
        if item.get("matched_claim_ids") != []:
            fails.append(f"{pkg}: matched_claim_ids 应为空（唯一链接是历史结论）")
        if not any(o.get("claim_id") == old and o.get("reason") == "superseded"
                   for o in (item.get("other_claims") or [])):
            fails.append(f"{pkg}: other_claims 未标注 superseded 原因")
        if not item.get("claim_ids_note"):
            fails.append(f"{pkg}: 缺少 claim_ids_note（防止模型误用历史结论）")
        # --include-superseded 时历史结论重新进入 claim_ids 与 claims 详情
        rc, payload, _ = cli(["atoms", "--case-cond", case_cond, "--with-claims",
                              "--include-superseded", "--limit", "10"], ctx["index"])
        item = (payload.get("items") or [{}])[0]
        if old not in (item.get("claim_ids") or []):
            fails.append(f"{pkg}: --include-superseded 时 claim_ids 未含历史结论")
        if old not in {c["claim_id"] for c in item.get("claims", [])}:
            fails.append(f"{pkg}: --include-superseded 时 claims 详情未含历史结论")
        if not item.get("claim_ids_include_superseded"):
            fails.append(f"{pkg}: --include-superseded 时缺少 claim_ids_include_superseded 标记")
    return fails


def g3_claim_status_filter(ctx):
    """atoms --claim-status：不得仅因被替代结论命中用例（默认入口混入历史）。"""
    fails = []
    for h in HISTORICAL:
        pkg, old = h["package"], h["historical_claim"]
        rc, payload, err = cli(["atoms", "--package", pkg, "--claim-status", "conflict",
                                "--limit", "200"], ctx["index"])
        ids = {i["case_id"] for i in payload.get("items", [])}
        if rc != 0:
            fails.append(f"{pkg}: atoms --claim-status 退出码 {rc} {err[:120]}")
        if h["old_case"] in ids:
            fails.append(f"{pkg}: --claim-status conflict 仍凭历史结论命中 {h['old_case']}")
        stats = [f for f in (payload.get("gap", {}).get("filters") or [])
                 if f.get("filter") == "claim_status"]
        if not stats:
            fails.append(f"{pkg}: gap.filters 缺少 claim_status 统计")
        elif not stats[0].get("superseded_excluded_cases"):
            fails.append(f"{pkg}: gap.filters 未记录因被替代结论排除的用例（不得静默）")
        rc, payload, _ = cli(["atoms", "--package", pkg, "--claim-status", "conflict",
                              "--include-superseded", "--limit", "200"], ctx["index"])
        if h["old_case"] not in {i["case_id"] for i in payload.get("items", [])}:
            fails.append(f"{pkg}: --include-superseded 时 {h['old_case']} 未出现")
    return fails


def g4_coverage(ctx):
    """coverage：默认 claim_ids 只含当前有效，历史单列并给出替代关系。"""
    fails = []
    for h in HISTORICAL:
        old, new = h["historical_claim"], h["replacement_claim"]
        rc, payload, err = cli(["coverage", "--case-id", h["old_case"]], ctx["index"])
        items = payload.get("items", [])
        if rc != 0 or not items:
            fails.append(f"{h['package']}: coverage 未命中 {h['old_case']} exit={rc}")
            continue
        item = items[0]
        if old in (item.get("claim_ids") or "").split(","):
            fails.append(f"{h['package']}: coverage 默认 claim_ids 仍含历史结论")
        if old not in (item.get("historical_claim_ids") or "").split(","):
            fails.append(f"{h['package']}: coverage 未单列 historical_claim_ids")
        if new not in (item.get("historical_claim_replacements") or ""):
            fails.append(f"{h['package']}: coverage 未给出历史结论的替代关系")
        if not payload.get("claim_ids_semantics"):
            fails.append(f"{h['package']}: coverage 缺少 claim_ids_semantics 说明")
        rc, payload, _ = cli(["coverage", "--case-id", h["old_case"], "--include-superseded"],
                             ctx["index"])
        if old not in ((payload.get("items") or [{}])[0].get("claim_ids") or "").split(","):
            fails.append(f"{h['package']}: coverage --include-superseded 未含历史结论")
        # 现行裁决用例的默认 claim_ids 必须保留
        rc, payload, _ = cli(["coverage", "--case-id", h["current_case"]], ctx["index"])
        if new not in ((payload.get("items") or [{}])[0].get("claim_ids") or "").split(","):
            fails.append(f"{h['package']}: coverage 默认丢失现行裁决 {new}")
    return fails


def g5_gaps(ctx):
    """gaps：默认不把被替代结论列为当前缺口；显式历史入口仍可追溯。"""
    fails = []
    for h in HISTORICAL:
        old = h["historical_claim"]
        rc, payload, err = cli(["gaps", "--package", h["package"], "--limit", "500"], ctx["index"])
        refs = {i["ref_id"] for i in payload.get("items", []) if i.get("kind") == "claim"}
        if rc != 0:
            fails.append(f"{h['package']}: gaps 退出码 {rc} {err[:120]}")
        if old in refs:
            fails.append(f"{h['package']}: 默认 gaps 仍把历史结论 {old} 列为当前缺口")
        if not payload.get("superseded_excluded"):
            fails.append(f"{h['package']}: gaps 未回显被排除的历史结论（不得静默）")
        rc, payload, _ = cli(["gaps", "--package", h["package"], "--limit", "500",
                              "--include-superseded"], ctx["index"])
        rows = [i for i in payload.get("items", [])
                if i.get("kind") == "claim" and i.get("ref_id") == old]
        if not rows:
            fails.append(f"{h['package']}: gaps --include-superseded 未列出历史结论")
        elif "已被替代" not in (rows[0].get("detail") or ""):
            fails.append(f"{h['package']}: gaps 历史结论条目未标注已被替代：{rows[0].get('detail')}")
    return fails


def g6_summary(ctx):
    """summary：默认聚合只算当前有效，并给出 总/历史/当前 与 conflict 28/2/26。"""
    fails = []
    rc, payload, err = cli(["summary"], ctx["index"])
    items = payload.get("items", [])
    if rc != 0 or not items:
        return [f"summary 失败 exit={rc} {err[:120]}"]
    block = items[0]
    totals = block.get("claim_totals") or {}
    for key in ("total", "current", "historical", "conflict_total",
                "conflict_current", "conflict_historical"):
        if key not in totals:
            fails.append(f"summary.claim_totals 缺少 {key}")
    if fails:
        return fails
    if totals["total"] != totals["current"] + totals["historical"]:
        fails.append(f"summary 总数不等于当前+历史：{totals}")
    if totals["conflict_total"] != totals["conflict_current"] + totals["conflict_historical"]:
        fails.append(f"summary conflict 总数不等于当前+历史：{totals}")
    con = db(ctx["index"])
    real_total = con.execute("SELECT COUNT(*) FROM claims").fetchone()[0]
    real_conflict = con.execute("SELECT COUNT(*) FROM claims WHERE status='conflict'").fetchone()[0]
    real_hist = con.execute(
        "SELECT COUNT(*) FROM claims c JOIN claim_meta m USING(claim_id) "
        "WHERE coalesce(m.historical,0)=1 OR coalesce(m.superseded_by_json,'[]')<>'[]'").fetchone()[0]
    real_hist_conflict = con.execute(
        "SELECT COUNT(*) FROM claims c JOIN claim_meta m USING(claim_id) "
        "WHERE c.status='conflict' AND (coalesce(m.historical,0)=1 "
        "OR coalesce(m.superseded_by_json,'[]')<>'[]')").fetchone()[0]
    con.close()
    if totals["total"] != real_total:
        fails.append(f"summary total={totals['total']} 与索引 {real_total} 不一致")
    if totals["historical"] != real_hist:
        fails.append(f"summary historical={totals['historical']} 与索引 {real_hist} 不一致")
    if totals["conflict_total"] != real_conflict:
        fails.append(f"summary conflict_total={totals['conflict_total']} 与索引 {real_conflict} 不一致")
    if totals["conflict_historical"] != real_hist_conflict:
        fails.append(f"summary conflict_historical={totals['conflict_historical']} "
                     f"与索引 {real_hist_conflict} 不一致")
    if totals["conflict_current"] != real_conflict - real_hist_conflict:
        fails.append("summary conflict_current 与索引不一致")
    # 默认 claims 聚合不得含历史结论
    for row in block.get("claims", []):
        pass
    hist_pkg = {}
    con = db(ctx["index"])
    for r in con.execute(
            "SELECT c.package, COUNT(*) n FROM claims c JOIN claim_meta m USING(claim_id) "
            "WHERE coalesce(m.historical,0)=1 OR coalesce(m.superseded_by_json,'[]')<>'[]' "
            "GROUP BY c.package"):
        hist_pkg[r["package"]] = r["n"]
    con.close()
    default_sum = {}
    for row in block.get("claims", []):
        default_sum[row["package"]] = default_sum.get(row["package"], 0) + row["n"]
    all_sum = {}
    for row in block.get("claims_all", []):
        all_sum[row["package"]] = all_sum.get(row["package"], 0) + row["n"]
    for pkg, n in hist_pkg.items():
        if default_sum.get(pkg, 0) + n != all_sum.get(pkg, 0):
            fails.append(f"summary {pkg}: claims(当前)+历史 != claims_all")
        if not any(r["package"] == pkg for r in block.get("claims_historical", [])):
            fails.append(f"summary {pkg}: claims_historical 未列出历史结论")
    if not block.get("claim_totals_note"):
        fails.append("summary 缺少 claim_totals_note（口径说明）")
    # 独立审计确认的两条历史解释必须仍被算作历史（防止默认聚合把它们混入当前）
    excluded = set(block.get("superseded_excluded") or [])
    for h in HISTORICAL:
        if h["historical_claim"] not in excluded:
            fails.append(f"summary.superseded_excluded 未包含独立审计确认的历史结论 "
                         f"{h['historical_claim']}")
    if totals["historical"] < len(HISTORICAL):
        fails.append(f"summary historical={totals['historical']} 少于独立审计确认的 "
                     f"{len(HISTORICAL)} 条历史解释")
    if totals["conflict_historical"] < len(HISTORICAL):
        fails.append(f"summary conflict_historical={totals['conflict_historical']} 少于 "
                     f"{len(HISTORICAL)} 条历史 conflict 解释")
    return fails


def g7_resolve(ctx):
    """resolve：默认不返回被替代结论；显式历史入口返回并标注。"""
    fails = []
    rc, payload, err = cli(["resolve", "deep-trg-after-assign-new-conflict", "--limit", "50"],
                           ctx["index"])
    refs = {(i.get("kind"), i.get("ref_id")) for i in payload.get("items", [])}
    if rc != 0:
        fails.append(f"resolve 退出码 {rc} {err[:120]}")
    for h in HISTORICAL:
        if ("claim", h["historical_claim"]) in refs:
            fails.append(f"resolve 默认仍返回历史结论 {h['historical_claim']}")
    if not payload.get("superseded_excluded"):
        fails.append("resolve 未回显被排除的历史结论")
    rc, payload, _ = cli(["resolve", "deep-trg-after-assign-new-conflict", "--limit", "50",
                          "--include-superseded"], ctx["index"])
    rows = [i for i in payload.get("items", []) if i.get("ref_id") == HISTORICAL[0]["historical_claim"]]
    if not rows:
        fails.append("resolve --include-superseded 未返回历史结论")
    elif rows[0].get("claim_state") != "superseded":
        fails.append(f"resolve 历史条目未标注 claim_state：{rows[0]}")
    return fails


def g8_evidence_history(ctx):
    """evidence --claim-id <历史结论>：历史入口仍能完整取回步骤与裁决依据。"""
    fails = []
    for h in HISTORICAL:
        old, new = h["historical_claim"], h["replacement_claim"]
        rc, payload, err = cli(["evidence", "--claim-id", old, "--limit", "50"], ctx["index"])
        items = payload.get("items", [])
        if rc != 0 or not items:
            fails.append(f"{h['package']}: 历史结论证据取回失败 exit={rc} {err[:120]}")
            continue
        if not all(i.get("step_id") for i in items):
            fails.append(f"{h['package']}: 历史结论证据缺少 step_id")
        rel = payload.get("claim_relation") or {}
        if rel.get("state") != "superseded" or new not in (rel.get("superseded_by") or []):
            fails.append(f"{h['package']}: evidence 未回显历史结论的替代关系：{rel}")
        if not rel.get("adjudication"):
            fails.append(f"{h['package']}: evidence 未回显裁决依据 adjudication")
        if "历史" not in err:
            fails.append(f"{h['package']}: evidence 未在 stderr 提示这是已被替代的历史结论")
    return fails


def g9_link_depth(ctx):
    """关联深度 / 未关联统计：默认按当前有效结论，历史单列，不得为消除缺口补造结论。"""
    fails = []
    out_dir = Path(ctx["tmp"]) / "gaps"
    rc, payload, err = gaps_tool(ctx["index"] or INDEX, out_dir)
    if rc != 0:
        return [f"tools.fix03_gaps 退出码 {rc}：{err[:200]}"]
    for key in ("unlinked", "unlinked_all_links", "historical_only", "link_depth_current",
                "link_depth_all", "conflict_claims_total", "conflict_claims_current",
                "conflict_claims_historical"):
        if key not in payload:
            fails.append(f"fix03_gaps 输出缺少 {key}")
    if fails:
        return fails
    if payload["unlinked"] != payload["unlinked_all_links"] + payload["historical_only"]:
        fails.append(f"未关联口径不自洽：{payload}")
    if payload["historical_only"] != len(HISTORICAL):
        fails.append(f"historical_only={payload['historical_only']}，应为 {len(HISTORICAL)}")
    if payload["conflict_claims_total"] != payload["conflict_claims_current"] + \
            payload["conflict_claims_historical"]:
        fails.append(f"conflict 结论口径不自洽：{payload}")
    hist_file = out_dir / "historical-only.tsv"
    if not hist_file.is_file():
        fails.append("缺少 historical-only.tsv")
    else:
        rows = [l.split("\t") for l in hist_file.read_text(encoding="utf-8").splitlines()[1:]]
        got = {r[1] for r in rows if len(r) > 1}
        want = {h["old_case"] for h in HISTORICAL}
        if got != want:
            fails.append(f"historical-only.tsv 用例集合不符：{got} != {want}")
    depth_file = out_dir / "link-depth.tsv"
    if not depth_file.is_file():
        fails.append("缺少 link-depth.tsv")
    else:
        lines = depth_file.read_text(encoding="utf-8").splitlines()
        header = lines[0].split("\t")
        for col in ("all_depth", "current_depth", "verified_support_current"):
            if col not in header:
                fails.append(f"link-depth.tsv 缺少列 {col}")
        if not fails:
            idx = {c: i for i, c in enumerate(header)}
            by_case = {l.split("\t")[idx["case_id"]]: l.split("\t") for l in lines[1:]}
            for h in HISTORICAL:
                row = by_case.get(h["old_case"])
                if row is None:
                    fails.append(f"link-depth.tsv 缺少 {h['old_case']}")
                    continue
                if row[idx["current_depth"]] != "none":
                    fails.append(f"{h['old_case']} 当前有效关联深度应为 none：{row[idx['current_depth']]}")
                if row[idx["all_depth"]] == "none":
                    fails.append(f"{h['old_case']} 含历史链接的深度不应为 none")
            cur = by_case.get(HISTORICAL[0]["current_case"])
            if cur is None or cur[idx["current_depth"]] != "step":
                fails.append(f"{HISTORICAL[0]['current_case']} 当前有效关联深度应为 step")
    # 当前口径的未关联用例不得因为历史链接被算作已关联
    unlinked_file = out_dir / "unlinked.tsv"
    if unlinked_file.is_file():
        ids = {l.split("\t")[1] for l in unlinked_file.read_text(encoding="utf-8").splitlines()[1:]
               if l.strip()}
        for h in HISTORICAL:
            if h["old_case"] not in ids:
                fails.append(f"unlinked.tsv（当前口径）未包含只有历史链接的 {h['old_case']}")
    return fails


def g10_matrix(ctx):
    """组合矩阵：只有现行裁决计入当前覆盖，旧 AFTER 用例单列。"""
    fails = []
    cells = ctx.get("_cells")
    if cells is None:
        cells = matrix_cells(ctx["index"])
        ctx["_cells"] = cells
    for h in HISTORICAL:
        cell = cells.get(h["cell"])
        if cell is None:
            fails.append(f"矩阵缺少 {h['cell']}")
            continue
        matched = (cell.get("匹配用例") or "")
        if h["old_case"] in matched:
            fails.append(f"{h['cell']}: 旧用例 {h['old_case']} 仍被计入当前覆盖：{matched}")
        if h["current_case"] not in matched:
            fails.append(f"{h['cell']}: 现行裁决用例 {h['current_case']} 未计入当前覆盖")
        steps = cell.get("关联步骤") or ""
        if h["old_case"] in steps:
            fails.append(f"{h['cell']}: 关联步骤仍引用旧用例步骤")
        if h["old_case"] not in (cell.get("历史用例") or ""):
            fails.append(f"{h['cell']}: 旧用例未单列到「历史用例」列")
        if "历史" not in (cell.get("历史说明") or ""):
            fails.append(f"{h['cell']}: 缺少历史说明（为何旧用例不计入当前覆盖）")
        if cell.get("状态") not in ("断言通过", "冲突", "部分执行", "仅观察", "预期不符"):
            fails.append(f"{h['cell']}: 状态异常 {cell.get('状态')}")
    return fails


def g11_relation_consistency(ctx):
    """关系一致性：historical ⇔ superseded_by；替代结论真实存在；claim_relations 与 claim_meta 一致。"""
    fails = []
    con = db(ctx["index"])
    rows = con.execute(
        "SELECT c.claim_id, c.status, coalesce(m.historical,0) AS historical, "
        "coalesce(m.superseded_by_json,'[]') AS by_json, "
        "coalesce(m.supersedes_json,'[]') AS sup_json, m.applicable_version "
        "FROM claims c LEFT JOIN claim_meta m USING(claim_id)").fetchall()
    known = {r["claim_id"] for r in rows}
    superseded = set()
    for r in rows:
        by = json.loads(r["by_json"] or "[]")
        sup = json.loads(r["sup_json"] or "[]")
        if bool(r["historical"]) != bool(by):
            fails.append(f"{r['claim_id']}: historical={r['historical']} 与 superseded_by={by} 不一致")
        if r["historical"] and not by:
            fails.append(f"{r['claim_id']}: 标记为历史但没有替代结论（不可追溯）")
        if by:
            superseded.add(r["claim_id"])
            for target in by:
                if target not in known:
                    fails.append(f"{r['claim_id']}: 替代结论 {target} 不存在")
        for target in sup:
            if target not in known:
                fails.append(f"{r['claim_id']}: supersedes 指向不存在的 {target}")
        if r["historical"] and not r["applicable_version"]:
            fails.append(f"{r['claim_id']}: 历史结论缺少 applicable_version")
    rel = {(r["claim_id"], r["related_claim_id"], r["relation"])
           for r in con.execute("SELECT claim_id, related_claim_id, relation FROM claim_relations")}
    for r in rows:
        by = json.loads(r["by_json"] or "[]")
        for target in by:
            if (r["claim_id"], target, "superseded_by") not in rel:
                fails.append(f"{r['claim_id']}: claim_relations 缺少 superseded_by -> {target}")
            if (target, r["claim_id"], "supersedes") not in rel:
                fails.append(f"{target}: claim_relations 缺少 supersedes -> {r['claim_id']}")
    con.close()
    if superseded != {h["historical_claim"] for h in HISTORICAL}:
        fails.append(f"被替代结论集合与独立审计确认的两条不符：{sorted(superseded)}")
    return fails


GROUPS = [
    ("G1", "claims 默认/历史入口", g1_claims_command),
    ("G2", "atoms claim_ids 语义", g2_atoms_claim_ids),
    ("G3", "atoms --claim-status 过滤", g3_claim_status_filter),
    ("G4", "coverage 当前/历史分栏", g4_coverage),
    ("G5", "gaps 默认聚合", g5_gaps),
    ("G6", "summary 统计口径", g6_summary),
    ("G7", "resolve 默认入口", g7_resolve),
    ("G8", "evidence 历史入口", g8_evidence_history),
    ("G9", "关联深度/未关联统计", g9_link_depth),
    ("G10", "组合矩阵当前覆盖", g10_matrix),
    ("G11", "替代关系一致性", g11_relation_consistency),
]


def run_all(index=None, tmp=None, only=None):
    ctx = {"index": index, "tmp": tmp or tempfile.mkdtemp(prefix="fix05-0505-")}
    report = {"index": str(index or INDEX), "groups": {}}
    environment = preflight(index)
    report["environment"] = environment
    report["environment_blocked"] = bool(environment)
    failed_groups = []
    for gid, title, fn in GROUPS:
        if only and gid not in only:
            continue
        try:
            fails = fn(ctx)
        except Exception as exc:  # 检查程序异常必须与数据问题分开
            fails = [f"检查程序异常：{type(exc).__name__}: {exc}"]
        report["groups"][gid] = {"title": title, "ok": not fails, "failures": fails}
        if fails:
            failed_groups.append(gid)
    report["failed_groups"] = failed_groups
    report["ok"] = not failed_groups and not environment
    shutil.rmtree(ctx["tmp"], ignore_errors=True)
    return report


def apply_mutation(index_copy, sql_list):
    con = sqlite3.connect(str(index_copy))
    for sql in sql_list:
        con.execute(sql)
    con.commit()
    con.close()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--negative", choices=sorted(NEGATIVES), help="在一次性副本注入错误后运行全部检查")
    ap.add_argument("--run-negatives", action="store_true", help="逐个负测并要求检查真的失败")
    ap.add_argument("--index", default=str(INDEX))
    ap.add_argument("--out", default=None, help="把报告写入该路径")
    ap.add_argument("--simulate-0504-schema", action="store_true",
                    help="在一次性副本上补齐 fix-05 05-04 新增列（declared_use 等）后再检查；"
                         "仅用于在重建索引之前验证本检查，不代表正式索引")
    args = ap.parse_args(argv)

    if args.simulate_0504_schema and not (args.run_negatives or args.negative):
        tmp = Path(tempfile.mkdtemp(prefix="fix05-0505-sim0504-"))
        copy = tmp / "kb-8022.sqlite"
        shutil.copy2(args.index, copy)
        simulate_0504_schema(copy)
        report = run_all(index=copy, tmp=str(tmp))
        report["simulated_0504_schema"] = True
        report["simulated_note"] = ("索引副本已补齐 05-04 新增列（declared_use/effective_use 回填为 use）；"
                                    "正式验收必须在发布并重建索引后重新运行本检查")
        shutil.rmtree(tmp, ignore_errors=True)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1

    if args.run_negatives:
        results = []
        ok = True
        for name, spec in NEGATIVES.items():
            tmp = Path(tempfile.mkdtemp(prefix=f"fix05-0505-neg-{name}-"))
            copy = tmp / "kb-8022.sqlite"
            shutil.copy2(args.index, copy)
            if args.simulate_0504_schema:
                simulate_0504_schema(copy)
            apply_mutation(copy, spec["sql"])
            report = run_all(index=copy, tmp=str(tmp))
            missing = [g for g in spec["expect_groups"] if g not in report["failed_groups"]]
            entry = {"mutation": name, "exit_code": 0 if report["ok"] else 1,
                     "simulated_0504_schema": bool(args.simulate_0504_schema),
                     "failed_groups": report["failed_groups"],
                     "expected_groups": spec["expect_groups"],
                     "expected_groups_not_failed": missing}
            if report["ok"] or missing:
                ok = False
            results.append(entry)
            shutil.rmtree(tmp, ignore_errors=True)
        payload = {"negatives": results, "ok": ok,
                   "note": "每个负测都在一次性副本上执行；ok=true 表示检查确实拒绝了错误输入"}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if ok else 1

    if args.negative:
        spec = NEGATIVES[args.negative]
        tmp = Path(tempfile.mkdtemp(prefix=f"fix05-0505-neg-{args.negative}-"))
        copy = tmp / "kb-8022.sqlite"
        shutil.copy2(args.index, copy)
        if args.simulate_0504_schema:
            simulate_0504_schema(copy)
        apply_mutation(copy, spec["sql"])
        report = run_all(index=copy, tmp=str(tmp))
        report["mutation"] = args.negative
        report["expected_groups"] = spec["expect_groups"]
        shutil.rmtree(tmp, ignore_errors=True)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1

    report = run_all(index=Path(args.index) if args.index != str(INDEX) else None)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                  encoding="utf-8")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
