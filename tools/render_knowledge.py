"""Render the knowledge base as Markdown documents (knowledge/8022/).

    python3 -m tools.render_knowledge

Sources: catalog/8022, plans/8022, evidence/mysql-8.0.22, claims/8022, plan/tasks.jsonl.
The rendered documents are the knowledge base; this script is only a renderer.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "build" / "kb-8022.sqlite"
OUT = ROOT / "knowledge" / "8022"


# 证据用途标签（与 tools/claim_publish/publish.py 的 use/1 契约一致）
# fix-05 05-04：渲染一律按**实际可用用途**（effective_use）汇总与展示；
# 声明用途（declared_use）单独列出，两者不同必须同时可见，
# 不得把「声明支持但实际只能观察」的步骤写成支持证据。
USE_LABEL = {"support": "支持", "observe": "观察", "contradict": "反证",
             "prepare": "准备", "recheck": "回查", "skipped": "跳过（未执行）",
             "pending": "待审", "case": "整例（未迁移）", "context": "上下文"}


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join("---" for _ in headers) + "|"]
    for row in rows:
        out.append("| " + " | ".join(str(c).replace("\n", " ") for c in row) + " |")
    return "\n".join(out)


def card_info(package):
    for line in (ROOT / "plan" / "tasks.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["id"] == f"{package}-D":
            return r
    return {}


def main():
    con = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    OUT.mkdir(parents=True, exist_ok=True)
    packages = [r["package"] for r in con.execute(
        "SELECT package FROM themes WHERE package <> 'shared' ORDER BY package")]
    build = dict(con.execute("SELECT version, version_comment, build_sha256, host_platform "
                             "FROM runs ORDER BY started_utc DESC LIMIT 1").fetchone())
    index_rows = []
    bundle = {"target": "8.0.22", "build": build, "themes": [], "claims": [], "gaps": []}
    rerun_path = ROOT / "reviews" / "rerun-compare-8022" / "summary.json"
    if rerun_path.is_file():
        rerun = json.loads(rerun_path.read_text(encoding="utf-8"))
        rerun_line = (f"{rerun['packages']} 个主题中 {rerun['identical']} 个最近两次封存运行逐例一致"
                      + (f"，{len(rerun['differing'])} 个存在差异（见 reviews/rerun-compare-8022/summary.json）"
                         if rerun.get("differing") else "")
                      + (f"，{len(rerun['not_comparable'])} 个不足两次运行"
                         if rerun.get("not_comparable") else ""))
    else:
        rerun_line = "尚未生成复跑比对汇总（python3 -m tools.collect_rerun_compare）"

    for package in packages:
        card = card_info(package)
        theme = dict(con.execute("SELECT * FROM themes WHERE package=?", (package,)).fetchone())
        states = {r["terminal_state"]: r["n"] for r in con.execute(
            "SELECT terminal_state, COUNT(*) n FROM v_results WHERE package=? GROUP BY terminal_state",
            (package,))}
        claims = [dict(r) for r in con.execute(
            "SELECT * FROM claims WHERE package=? ORDER BY status, claim_id", (package,))]
        # fix-04 A05：默认裁决不包含已被替代的历史解释；被替代结论单列，供显式追溯
        # fix-05 05-05：判定与 lookup.py 一致（historical=1 或 superseded_by_json 非空）
        superseded_map = {r["claim_id"]: r["superseded_by_json"] for r in con.execute(
            "SELECT claim_id, superseded_by_json FROM claim_meta "
            "WHERE coalesce(historical, 0) = 1 "
            "   OR coalesce(superseded_by_json, '[]') <> '[]'")}
        historical_claims = [c for c in claims if c["claim_id"] in superseded_map]
        claims = [c for c in claims if c["claim_id"] not in superseded_map]
        factors = [dict(r) for r in con.execute(
            "SELECT * FROM factors WHERE package=? ORDER BY factor_id", (package,))]
        non_expected = [dict(r) for r in con.execute(
            "SELECT case_id, terminal_state, outcome, reason FROM v_results "
            "WHERE package=? AND terminal_state <> 'as_expected' ORDER BY case_id", (package,))]
        runs = [dict(r) for r in con.execute(
            "SELECT run_id, started_utc, finished_utc, recorded_cases FROM runs "
            "WHERE package=? ORDER BY started_utc", (package,))]

        catalog_path = ROOT / "catalog" / "8022" / f"{package}.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8")) if catalog_path.is_file() else {}
        type_spec = catalog.get("type")
        title = card.get("title", "").split(" · ")[0] or (
            f"{type_spec['name']}（{type_spec.get('category', '')}）" if type_spec else "")
        lines = [f"# {package} · {title}", "",
                 f"> 目标版本 **MySQL 8.0.22**（{build['version']} / {build['version_comment']}）；"
                 f"mysqld SHA256 `{build['build_sha256'][:16]}…`；宿主 `{build['host_platform']}`。",
                 f"> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。", ""]
        lines += ["## 1. 问题与范围", ""]
        if card:
            lines += [f"- **固定项**：{card.get('baseline', '')}",
                      f"- **对照**：{card.get('contrasts', '')}",
                      f"- **观察**：{card.get('observe', '')}",
                      f"- **排除**：{card.get('exclude', '')}", ""]
        if type_spec:
            lines += ["### 类型概览", ""]
            lines += [f"- **类型名**：{type_spec.get('name')}",
                      f"- **别名/同义词**：{'、'.join(type_spec.get('aliases', []))}",
                      f"- **存储**：{json.dumps(type_spec.get('storage_bytes', {}), ensure_ascii=False)}",
                      f"- **取值范围**：{json.dumps(type_spec.get('range', {}), ensure_ascii=False)}",
                      f"- **参数**：{json.dumps(type_spec.get('parameters', []), ensure_ascii=False)}",
                      f"- **修饰符**：{'、'.join(type_spec.get('modifiers', []))}",
                      f"- **字符集适用**：{type_spec.get('charset_applicable')}",
                      f"- **回读表达式**：`{type_spec.get('readback_expr', 'b')}`"]
            for note in type_spec.get("notes", []):
                lines.append(f"- **备注**：{note}")
            for src in type_spec.get("sources", []):
                lines.append(f"- **来源**：{src.get('url', '')}（{src.get('note', '')}）")
            lines.append("")
            if catalog.get("declarations"):
                lines += ["### 声明形式（计划中的声明与预期）", "",
                          md_table(["声明", "预期", "归一化/元数据", "依据"],
                                   [[d["sql"], d.get("outcome", "accept"),
                                     json.dumps(d.get("metadata", {}), ensure_ascii=False)
                                     if d.get("metadata") else (d.get("normalized") or "—"),
                                     d.get("basis", "")]
                                    for d in catalog["declarations"]]), ""]
            if catalog.get("contexts"):
                lines += ["### 对象上下文适用性（计划中的上下文与实测终态）", "",
                          md_table(["上下文", "说明", "预期", "实测终态", "实测结果", "依据"],
                                   [[c["slug"], c.get("description", ""), c.get("outcome", ""),
                                     (lambda row: row["terminal_state"] if row else "—")(
                                         con.execute(
                                             "SELECT cr.terminal_state FROM v_results cr JOIN cases cs "
                                             "ON cs.case_id = cr.case_id WHERE cs.scenario_id = ?",
                                             (f"scn.{package}.context-{c['slug']}",)).fetchone()),
                                     (lambda row: row["outcome"] if row else "—")(
                                         con.execute(
                                             "SELECT cr.outcome FROM v_results cr JOIN cases cs "
                                             "ON cs.case_id = cr.case_id WHERE cs.scenario_id = ?",
                                             (f"scn.{package}.context-{c['slug']}",)).fetchone()),
                                     c.get("basis", "")]
                                    for c in catalog["contexts"]]), ""]
            if catalog.get("value_samples"):
                lines += ["### 取值样本（计划中的输入与预期）", "",
                          md_table(["样本", "字面量", "模式", "预期结果", "预期回读", "依据"],
                                   [[v["slug"], v["literal"], v.get("mode", "strict"),
                                     v["outcome"] + (f"（errno {v['errno']}）" if v.get("errno") else ""),
                                     json.dumps(v.get("readback"), ensure_ascii=False)
                                     if v.get("readback") is not None else "—",
                                     v.get("basis", "")]
                                    for v in catalog["value_samples"]]), ""]
        lines += ["## 2. 因子与取值", ""]
        rows = []
        for f in factors:
            levels = [dict(l) for l in con.execute(
                "SELECT level_id, slug, value_json, class, boundary FROM levels WHERE factor_id=? "
                "ORDER BY level_id", (f["factor_id"],))]
            shown = ", ".join(f"`{l['slug']}`" + ("*" if l["boundary"] else "") for l in levels[:12])
            if len(levels) > 12:
                shown += f" … 共 {len(levels)} 个"
            rows.append([f["factor_id"], f["name"], f["unit"], len(levels), shown,
                         f["applicable_when"]])
        lines += [md_table(["因子 ID", "名称", "单位", "等级数", "等级（* 为边界）", "适用条件"], rows), ""]
        shared = [dict(r) for r in con.execute(
            "SELECT DISTINCT f.* FROM factors f JOIN case_factors cf ON cf.factor_id = f.factor_id "
            "JOIN cases c ON c.case_id = cf.case_id WHERE c.package = ? AND f.package = 'shared' "
            "ORDER BY f.factor_id", (package,))]
        if shared:
            lines += ["### 公共因子（本主题引用）", ""]
            srows = []
            for f in shared:
                levels = [dict(l) for l in con.execute(
                    "SELECT slug, boundary FROM levels WHERE factor_id=? ORDER BY level_id",
                    (f["factor_id"],))]
                used = [dict(r) for r in con.execute(
                    "SELECT DISTINCT cf.level_id, l.slug FROM case_factors cf JOIN cases c "
                    "ON c.case_id = cf.case_id JOIN levels l ON l.level_id = cf.level_id "
                    "WHERE c.package=? AND cf.factor_id=? ORDER BY l.slug", (package, f["factor_id"]))]
                srows.append([f["factor_id"], f["name"], f["unit"], len(levels),
                              ", ".join(f"`{u['slug']}`" for u in used), f["applicable_when"]])
            lines += [md_table(["因子 ID", "名称", "单位", "等级数", "本主题用到的等级", "适用条件"], srows), ""]

        def use_summary(claim_id):
            rows = con.execute(
                "SELECT effective_use AS use, COUNT(*) n FROM claim_links WHERE claim_id=? "
                "GROUP BY effective_use", (claim_id,))
            parts = [f"{USE_LABEL.get(r['use'], r['use'])} {r['n']}" for r in rows]
            diverged = con.execute(
                "SELECT COUNT(*) FROM claim_links WHERE claim_id=? AND step_id IS NOT NULL "
                "AND declared_use IS NOT NULL AND declared_use <> effective_use", (claim_id,)).fetchone()[0]
            if diverged:
                parts.append(f"声明用途≠实际用途 {diverged}")
            return "、".join(parts) or "—"

        def claim_rows(status):
            out = []
            for c in claims:
                if c["status"] != status:
                    continue
                steps = con.execute("SELECT COUNT(step_id) FROM claim_links WHERE claim_id=?",
                                    (c["claim_id"],)).fetchone()[0]
                refs = con.execute("SELECT COUNT(DISTINCT case_id) FROM claim_links WHERE claim_id=?",
                                   (c["claim_id"],)).fetchone()[0]
                sample = [r["step_id"] for r in con.execute(
                    "SELECT step_id FROM claim_links WHERE step_id IS NOT NULL AND claim_id=? "
                    "ORDER BY case_id, step_id LIMIT 3", (c["claim_id"],))]
                cond = json.loads(c["conditions_json"])
                out.append([c["claim_id"], c["statement"],
                            "；".join(f"{k}={v}" for k, v in cond.items()),
                            f"`{c['run_id']}`", refs, steps, use_summary(c["claim_id"]),
                            ", ".join(f"`{s}`" for s in sample) or "—"])
            return out

        def role_evidence(claim_id):
            """按用途分组的步骤级证据；被跳过的步骤单独列出并标明未执行。

            fix-05 05-04：同时给出声明用途、归档桶、实际可用用途与判据层级。
            """
            return [dict(r) for r in con.execute(
                "SELECT e.case_id, e.step_id, e.phase, e.sql, e.expected_json, e.actual_json, "
                "       e.verdict, e.use, e.executed, e.skip_reason, "
                "       u.declared_use, u.effective_use, u.effective_use_reason, "
                "       u.bucket, u.independent_criterion, u.criterion_level, "
                "       u.target_criterion_json "
                "  FROM claim_step_evidence e "
                "  LEFT JOIN claim_step_use u ON u.claim_id=e.claim_id AND u.run_id=e.run_id "
                "       AND u.case_id=e.case_id AND u.step_id=e.step_id "
                "       AND u.bucket = CASE e.use WHEN 'support' THEN 'evidence' "
                "            WHEN 'observe' THEN 'observed_evidence' "
                "            WHEN 'prepare' THEN 'preparation_evidence' "
                "            WHEN 'recheck' THEN 'recheck_evidence' "
                "            WHEN 'skipped' THEN 'skipped_evidence' ELSE NULL END "
                " WHERE e.claim_id=? ORDER BY e.case_id, e.step_id", (claim_id,))]

        for status, title in (("verified", "3. 已验证结论（verified）"),
                              ("observed", "4. 观察（observed，无独立判据）"),
                              ("conflict", "5. 分歧（conflict，需人工复核）")):
            lines += [f"## {title}", ""]
            rows = claim_rows(status)
            if rows:
                lines += [md_table(["结论 ID", "结论", "条件", "run_id", "证据用例数",
                                    "证据步骤数", "证据用途", "步骤示例"], rows), ""]
                for c in claims:
                    if c["status"] == status and c["conflict_basis"]:
                        lines += [f"- `{c['claim_id']}` 分歧依据：{c['conflict_basis']}", ""]
                if status == "verified":
                    lines += ["### verified 结论的步骤级证据", "",
                              "每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。", ""]
                    for c in claims:
                        if c["status"] != "verified":
                            continue
                        ev = role_evidence(c["claim_id"])
                        if not ev:
                            continue
                        lines += [f"#### `{c['claim_id']}`", ""]
                        lines += [md_table(["用例", "步骤", "阶段", "SQL", "独立判据", "实际返回",
                                            "判定", "实际用途"],
                                           [[f"`{e['case_id']}`", f"`{e['step_id']}`", e["phase"],
                                             (e["sql"] or "")[:120],
                                             e["expected_json"][:160],
                                             e["actual_json"][:200], e["verdict"],
                                             USE_LABEL.get(e["effective_use"] or e["use"],
                                                           e["effective_use"] or e["use"])]
                                            for e in ev]), ""]
                else:
                    lines += ["### 观察 / 分歧结论的步骤级证据（按用途分开）", "",
                              "支持、观察、反证、准备、跳过与回查步骤分开列出；"
                              "用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。", ""]
                    for c in claims:
                        if c["status"] != status:
                            continue
                        ev = role_evidence(c["claim_id"])
                        if not ev:
                            legacy = con.execute(
                                "SELECT COUNT(*) FROM claim_links WHERE claim_id=? AND use='case'",
                                (c["claim_id"],)).fetchone()[0]
                            if legacy:
                                lines += [f"- `{c['claim_id']}` 仍是整例引用（legacy-case-level/1），"
                                          "尚未迁移到步骤级证据", ""]
                            continue
                        lines += [f"#### `{c['claim_id']}`", ""]
                        lines += [md_table(["实际用途", "声明用途", "归档桶", "用例", "步骤", "阶段",
                                            "SQL", "实际返回", "判定", "独立判据", "是否已执行"],
                                           [[USE_LABEL.get(e["effective_use"] or e["use"],
                                                           e["effective_use"] or e["use"]),
                                             USE_LABEL.get(e["declared_use"], e["declared_use"]),
                                             e["bucket"] or "—",
                                             f"`{e['case_id']}`", f"`{e['step_id']}`", e["phase"],
                                             (e["sql"] or "")[:110],
                                             (e["actual_json"] or "")[:180], e["verdict"],
                                             {"step": "步骤级", "target": "目标级（conflict_target）",
                                              "none": "无"}.get(e["criterion_level"],
                                                                e["criterion_level"] or "无"),
                                             "是" if e["executed"] else
                                             f"否（{e['skip_reason'] or '无原因记录'}）"]
                                            for e in ev]), ""]
            else:
                lines += ["- 无", ""]

        if historical_claims:
            # fix-04 A05：被替代的历史解释单列，默认裁决与默认检索均不包含；
            # 小节放在 ## 6 之前，保证它落在 conflict 段内且显式可追溯。
            lines += ["## 5.1 已被替代的历史解释（不参与默认裁决）", "",
                      "下列结论记录了已被 8.0.22 源码裁决替代的历史解释；默认查询、组合矩阵与"
                      "默认结论列表均不包含它们，显式按结论 ID 查询仍可追溯。", ""]
            rows = []
            for c in historical_claims:
                rel = con.execute(
                    "SELECT applicable_version, adjudication_json, superseded_by_json "
                    "FROM claim_meta WHERE claim_id=?", (c["claim_id"],)).fetchone()
                rows.append([c["claim_id"], c["status"], c["statement"][:160],
                             (rel["applicable_version"] or "—"),
                             (rel["superseded_by_json"] or "[]")])
            lines += [md_table(["结论 ID", "状态", "历史解释", "适用版本", "被替代为"], rows), ""]

        lines += ["## 6. 缺口与未覆盖", ""]
        if non_expected:
            lines += [md_table(["用例", "终态", "结果", "原因"],
                               [[r["case_id"], r["terminal_state"], r["outcome"],
                                 (r["reason"] or "")[:100]] for r in non_expected]), ""]
        else:
            lines += ["- 计划内用例全部 as_expected", ""]
        lines += ["- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。", ""]

        lines += ["## 7. 复现与取证", ""]
        lines += [f"```sh\npython3 -m tools.plan_expand.expand --package {package}\n"
                  f"python3 -m lab.mysql8022.run --package {package}\n"
                  f"python3 -m tools.compare_runs --package {package}\n"
                  f"python3 lookup.py evidence --case-id <用例 ID>\n"
                  f"python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤\n"
                  f"python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文\n"
                  f"python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck\n```",
                  "", "证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；"
                  "`executed=0` 的步骤在运行中被跳过，没有执行结果。", ""]
        lines += [md_table(["run_id", "开始", "结束", "用例数"],
                           [[r["run_id"], r["started_utc"], r["finished_utc"], r["recorded_cases"]]
                            for r in runs]), ""]
        (OUT / f"{package}.md").write_text("\n".join(lines), encoding="utf-8")

        index_rows.append([f"[{package}]({package}.md)", card.get("title", "").split(" · ")[0],
                           theme["factor_count"], theme["level_count"], theme["case_count"],
                           states.get("as_expected", 0),
                           sum(v for k, v in states.items() if k != "as_expected"),
                           "、".join(f"{c['status']} {sum(1 for x in claims if x['status'] == c['status'])}"
                                     for c in {x["status"]: x for x in claims}.values())])
        bundle["themes"].append({"package": package, "title": card.get("title", ""),
                                 "factors": len(factors), "cases": theme["case_count"],
                                 "terminal_states": states, "runs": [r["run_id"] for r in runs]})
        for c in claims + historical_claims:
            rel = con.execute(
                "SELECT historical, applicable_version, superseded_by_json, supersedes_json "
                "FROM claim_meta WHERE claim_id=?", (c["claim_id"],)).fetchone()
            bundle["claims"].append({"claim_id": c["claim_id"], "package": package,
                                     "historical": bool(rel["historical"]) if rel else False,
                                     "superseded_by": json.loads(rel["superseded_by_json"] or "[]") if rel else [],
                                     "applicable_version": rel["applicable_version"] if rel else None,
                                     "status": c["status"], "statement": c["statement"],
                                     "conditions": json.loads(c["conditions_json"]),
                                     "run_id": c["run_id"]})
        bundle["gaps"].extend([{"package": package, "case_id": r["case_id"],
                                "terminal_state": r["terminal_state"]} for r in non_expected])

    # 因子总表
    rows = []
    for f in con.execute("SELECT * FROM factors ORDER BY package, factor_id"):
        levels = con.execute("SELECT COUNT(*) FROM levels WHERE factor_id=?", (f["factor_id"],)).fetchone()[0]
        cases = con.execute("SELECT COUNT(*) FROM case_factors WHERE factor_id=?", (f["factor_id"],)).fetchone()[0]
        rows.append([f["factor_id"], f["package"], f["name"], f["unit"], levels, cases,
                     f["applicable_when"]])
    (OUT / "factors.md").write_text(
        "# 因子总表（8.0.22）\n\n" + md_table(
            ["因子 ID", "主题", "名称", "单位", "等级数", "用例数", "适用条件"], rows) + "\n",
        encoding="utf-8")

    # 结论总表
    rows = []
    superseded_ids = {r[0] for r in con.execute(
        "SELECT claim_id FROM claim_meta "
        "WHERE coalesce(historical, 0) = 1 OR coalesce(superseded_by_json, '[]') <> '[]'")}
    # fix-05 05-05：明确列出 总数 / 当前有效 / 历史解释（conflict 同样分列）
    claims_total = con.execute("SELECT COUNT(*) FROM claims").fetchone()[0]
    conflict_total = con.execute(
        "SELECT COUNT(*) FROM claims WHERE status='conflict'").fetchone()[0]
    conflict_hist = con.execute(
        "SELECT COUNT(*) FROM claims c JOIN claim_meta m USING(claim_id) "
        "WHERE c.status='conflict' AND (coalesce(m.historical,0)=1 "
        "OR coalesce(m.superseded_by_json,'[]')<>'[]')").fetchone()[0]
    totals_line = (
        f"结论总数 {claims_total} 条 = 当前有效 {claims_total - len(superseded_ids)} 条"
        f" + 已被替代的历史解释 {len(superseded_ids)} 条；"
        f"conflict 结论 {conflict_total} 条 = 当前 {conflict_total - conflict_hist} 条"
        f" + 历史 {conflict_hist} 条。默认检索、知识渲染、统计与组合矩阵只采用当前有效结论。")
    for c in con.execute("SELECT * FROM claims ORDER BY status, package, claim_id"):
        if c["claim_id"] in superseded_ids:
            continue
        refs = con.execute("SELECT COUNT(DISTINCT case_id) FROM claim_links WHERE claim_id=?", (c["claim_id"],)).fetchone()[0]
        uses = con.execute("SELECT effective_use AS use, COUNT(*) n FROM claim_links "
                           "WHERE claim_id=? GROUP BY effective_use", (c["claim_id"],)).fetchall()
        use_text = "、".join(f"{USE_LABEL.get(r['use'], r['use'])} {r['n']}" for r in uses) or "—"
        diverged = con.execute(
            "SELECT COUNT(*) FROM claim_links WHERE claim_id=? AND step_id IS NOT NULL "
            "AND declared_use IS NOT NULL AND declared_use <> effective_use",
            (c["claim_id"],)).fetchone()[0]
        if diverged:
            use_text += f"（其中 {diverged} 条声明用途与实际用途不同）"
        rows.append([c["claim_id"], c["package"], c["status"], c["statement"], refs, use_text, c["run_id"]])
    # fix-04 A05：被替代的历史解释不进默认表，单独成表（仍可追溯）
    hist_rows = []
    for c in con.execute("SELECT * FROM claims ORDER BY package, claim_id"):
        if c["claim_id"] not in superseded_ids:
            continue
        rel = con.execute(
            "SELECT applicable_version, superseded_by_json FROM claim_meta WHERE claim_id=?",
            (c["claim_id"],)).fetchone()
        hist_rows.append([c["claim_id"], c["package"], c["status"], c["statement"][:160],
                          (rel["applicable_version"] or "—"), (rel["superseded_by_json"] or "[]")])
    (OUT / "claims.md").write_text(
        "# 结论总表（8.0.22）\n\n" + totals_line + "\n\n" + md_table(
            ["结论 ID", "主题", "状态", "结论", "证据用例数", "证据用途", "run_id"], rows) +
        ("\n\n## 已被替代的历史解释（不参与默认裁决）\n\n" +
         md_table(["结论 ID", "主题", "状态", "历史解释", "适用版本", "被替代为"], hist_rows)
         if hist_rows else "") + "\n",
        encoding="utf-8")

    # 缺口
    rows = [[g["package"], g["case_id"], g["terminal_state"]] for g in bundle["gaps"]]
    claim_gaps = [[c["package"], c["claim_id"], c["status"]]
                  for c in con.execute("SELECT package, claim_id, status FROM claims "
                                       "WHERE status <> 'verified' ORDER BY package, claim_id")]
    (OUT / "gaps.md").write_text(
        "# 缺口清单（8.0.22）\n\n## 用例\n\n" + md_table(["主题", "用例", "终态"], rows) +
        "\n\n## 结论\n\n" + md_table(["主题", "结论", "状态"], claim_gaps) + "\n", encoding="utf-8")

    # 证据索引
    rows = []
    for r in con.execute("SELECT run_id, package, started_utc, recorded_cases FROM runs "
                         "WHERE is_latest=1 ORDER BY package"):
        states = con.execute("SELECT terminal_state, COUNT(*) FROM v_results WHERE run_id=? "
                             "GROUP BY terminal_state", (r["run_id"],)).fetchall()
        rows.append([r["run_id"], r["package"], r["started_utc"], r["recorded_cases"],
                     "、".join(f"{s}={n}" for s, n in states)])
    diag = con.execute("SELECT code, COUNT(*) n FROM diagnostics d JOIN runs r ON r.run_id=d.run_id "
                       "WHERE r.is_latest=1 GROUP BY code ORDER BY n DESC").fetchall()
    (OUT / "evidence.md").write_text(
        "# 证据索引（8.0.22）\n\n## 最新运行\n\n" + md_table(
            ["run_id", "主题", "开始", "用例数", "终态"], rows) +
        "\n\n## 诊断码统计（最新运行）\n\n" + md_table(["错误/警告号", "出现次数"], diag) + "\n",
        encoding="utf-8")

    # 总目录
    total_cases = sum(r["cases"] for r in bundle["themes"])
    states_all = {}
    for t in bundle["themes"]:
        for k, v in t["terminal_states"].items():
            states_all[k] = states_all.get(k, 0) + v
    claim_states = {}
    for c in bundle["claims"]:
        claim_states[c["status"]] = claim_states.get(c["status"], 0) + 1
    idx = ["# MySQL 8.0.22 测试因子知识库 · 总目录", "",
           f"> 目标版本 **MySQL 8.0.22**（{build['version']} / {build['version_comment']}）；"
           f"mysqld SHA256 `{build['build_sha256'][:16]}…`；宿主 `{build['host_platform']}`。",
           "> 全部结论均来自目标实例实测；历史 8.0.45 快照不作为结论来源。", "",
           "## 覆盖概览", "",
           f"- 主题 {len(bundle['themes'])} 个，用例 {total_cases} 个，"
           f"终态 {json.dumps(states_all, ensure_ascii=False)}",
           f"- 结论 {len(bundle['claims'])} 条：{json.dumps(claim_states, ensure_ascii=False)}",
           f"- 复跑核对：{rerun_line}", "",
           "## 主题", "",
           md_table(["主题", "问题", "因子", "等级", "用例", "as_expected", "其他终态", "结论"],
                    index_rows), "",
           "## 文档", "",
           "- [因子总表](factors.md) · [结论总表](claims.md) · [缺口清单](gaps.md) · [证据索引](evidence.md)",
           "- 机器可读汇总：[knowledge.json](knowledge.json)", "",
           "## 怎么读", "",
           "1. 先看主题文档第 1 节（问题与范围）与第 3 节（已验证结论）；",
           "2. 结论必须连同条件、`run_id` 与用例引用一起引用；",
           "3. `observed` 只能作为观察，`conflict` 必须人工复核，两者都不能当作事实；",
           "4. 证据按用途分开：支持 / 观察 / 反证 / 准备 / 跳过 / 回查；",
           "标注“跳过（未执行）”的步骤没有执行结果，不得当作执行成功；",
           "5. 未覆盖范围以主题文档第 1 节“排除”与第 6 节为准。", "",
           "## 分区", "",
           "- **知识区**（本目录 `knowledge/`、`catalog/`、`plans/`、`evidence/`、`claims/`、`reviews/`）：知识本身",
           "- **工具区**（`lab/`、`tools/`、`build/`）：用于生成、验证与检索知识的程序，可重建，不承载知识", ""]
    (OUT / "INDEX.md").write_text("\n".join(idx), encoding="utf-8")
    (OUT / "knowledge.json").write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
    print(json.dumps({"rendered": sorted(p.name for p in OUT.glob('*'))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
