"""fix-03/fix-04 动态缺口：从当前索引重算「未关联用例」与「没有 as_expected 用例的等级」。

    python3 -m tools.fix03_gaps [--out reviews/fix-03/gaps] [--index build/kb-8022.sqlite]

输出 <out>/unlinked.tsv 与 <out>/levels.tsv。

口径（fix-04 B07 修正，详见 tools/fix04_levels.py；fix-05 05-05 追加当前/历史分离）：
- 未关联（默认，unlinked.tsv）= 没有任何**当前有效结论**引用该用例；
  已替代的历史解释不算关联（否则会把只有历史链接的用例误读成已覆盖）。
- unlinked-all-links.tsv = 含历史链接的旧口径（任何结论引用即算关联），仅供对照；
- historical-only.tsv = 只有历史链接、没有当前有效链接的用例：它们是真实缺口，
  **不得为了消除缺口补造结论**，必须回到裁决记录处理；
- link-depth.tsv = 每个用例的关联深度（all_depth 含历史 / current_depth 当前有效）与
  verified_support_current（当前有效 verified 结论的 support 步骤）；
- 等级缺口 = 该等级在 **case 级与 binding 级去重并集** 上都没有 as_expected 用例。
- 等级缺口 = 该等级在 **case 级与 binding 级去重并集** 上都没有 as_expected 用例。
  旧实现只看 `case_factors`，把 85 个「其实有 as_expected 绑定」的等级误判为缺口
  （独立审计 `reviews/audit-8022-fix-03-independent/level-recount.tsv`：旧 322 → 并集 237）。
- levels.tsv 现在分列：case / binding / 并集关联数、角色分类、对应步骤执行、
  目标判据成功、结论状态与缺口原因；`cases` / `matched` 两列保留旧语义（仅 case 级），
  以免旧读者静默改变含义。缺口判定以 `union_as_expected` 为准。
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from collections import defaultdict
from pathlib import Path

from tools import fix04_levels as levels_mod

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "build" / "kb-8022.sqlite"
OUT = ROOT / "reviews" / "fix-03" / "gaps"

UNLINKED_COLUMNS = ["package", "case_id", "terminal_state", "run_id", "notes"]
HISTORICAL_ONLY_COLUMNS = ["package", "case_id", "run_id", "terminal_state",
                           "historical_claims", "replacements"]
LINK_DEPTH_COLUMNS = ["package", "case_id", "run_id", "state", "all_depth", "current_depth",
                      "verified_support_current", "historical_claims"]


def superseded_map(con):
    """{claim_id: [替代它的结论]}（historical=1 或 superseded_by_json 非空）。"""
    out = {}
    for row in con.execute(
            "SELECT claim_id, superseded_by_json FROM claim_meta "
            "WHERE coalesce(historical, 0) = 1 OR coalesce(superseded_by_json, '[]') <> '[]'"):
        try:
            by = json.loads(row["superseded_by_json"] or "[]")
        except ValueError:
            by = []
        out[row["claim_id"]] = by
    return out


def link_depth(con):
    """逐用例关联深度：all_depth（含历史）与 current_depth（当前有效）分开统计。

    口径与独立审计 reviews/audit-8022-fix-04-independent/link-depth.tsv 一致：
    只看该用例最新运行（v_results.run_id）上的 claim_links。
    """
    superseded = superseded_map(con)
    per = {}
    for row in con.execute(
            "SELECT c.package, c.case_id, v.run_id, v.terminal_state, l.claim_id, l.step_id, "
            "l.use, coalesce(l.effective_use, l.use) AS effective_use, "
            "k.status AS claim_status "
            "FROM cases c JOIN v_results v ON v.case_id = c.case_id "
            "LEFT JOIN claim_links l ON l.case_id = c.case_id AND l.run_id = v.run_id "
            "LEFT JOIN claims k ON k.claim_id = l.claim_id "
            "ORDER BY c.package, c.case_id"):
        entry = per.setdefault(row["case_id"], {
            "package": row["package"], "case_id": row["case_id"], "run_id": row["run_id"],
            "state": row["terminal_state"], "all_links": [], "current_links": [],
            "historical": set(), "verified_support_current": 0})
        if row["claim_id"] is None:
            continue
        link = {"claim_id": row["claim_id"], "step_id": row["step_id"], "use": row["use"],
                "effective_use": row["effective_use"], "status": row["claim_status"]}
        entry["all_links"].append(link)
        if row["claim_id"] in superseded:
            entry["historical"].add(row["claim_id"])
        else:
            entry["current_links"].append(link)
            # fix-05 05-04：按**实际可用用途** effective_use 判定支持证据，
            # 不再按发布者声明用途 use（声明为 support 但实测为 observed 的引用不算支持）。
            if (row["claim_status"] == "verified" and row["step_id"] is not None
                    and row["effective_use"] == "support"):
                entry["verified_support_current"] = 1

    def depth(links):
        if not links:
            return "none"
        return "step" if any(l["step_id"] for l in links) else "case_only"

    rows = []
    for case_id in sorted(per):
        entry = per[case_id]
        rows.append({
            "package": entry["package"], "case_id": case_id, "run_id": entry["run_id"],
            "state": entry["state"],
            "all_depth": depth(entry["all_links"]),
            "current_depth": depth(entry["current_links"]),
            "verified_support_current": entry["verified_support_current"],
            "historical_claims": ",".join(sorted(entry["historical"])),
        })
    return rows, superseded


def unlinked_all_links(con):
    """旧口径（含历史链接）：任何结论引用即算关联，供对照。"""
    return [dict(r) for r in con.execute(
        "SELECT c.package, c.case_id, cr.terminal_state, cr.run_id, c.notes "
        "FROM cases c JOIN v_results cr ON cr.case_id = c.case_id "
        "WHERE NOT EXISTS (SELECT 1 FROM claim_links cl WHERE cl.case_id = c.case_id) "
        "ORDER BY c.package, c.case_id")]


def split_unlinked(depth_rows, superseded):
    """按当前有效口径拆出「完全未关联」与「只有历史链接」两类。

    默认缺口（unlinked.tsv）= 两类之和：只要没有当前有效结论引用，就是未关联。
    """
    unlinked, historical_only = [], []
    for row in depth_rows:
        if row["current_depth"] != "none":
            continue
        entry = {"package": row["package"], "case_id": row["case_id"], "run_id": row["run_id"],
                 "terminal_state": row["state"]}
        if row["all_depth"] == "none":
            unlinked.append(entry)
        else:
            claims = [c for c in row["historical_claims"].split(",") if c]
            entry["historical_claims"] = ",".join(claims)
            entry["replacements"] = ";".join(
                f"{c}=>{'|'.join(superseded.get(c, [])) or '（未登记替代结论）'}"
                for c in claims)
            historical_only.append(entry)
    return unlinked, historical_only


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default=str(INDEX))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--detail", action="store_true",
                    help="额外写出全部等级的 levels-detail.tsv")
    args = ap.parse_args(argv)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    con = levels_mod.connect(args.index)

    depth_rows, superseded = link_depth(con)
    unlinked_pure, historical_only = split_unlinked(depth_rows, superseded)
    unlinked_all = unlinked_all_links(con)
    unlinked_current = unlinked_pure + historical_only
    rows = levels_mod.compute_levels(con)
    conflict_total = con.execute(
        "SELECT COUNT(*) FROM claims WHERE status='conflict'").fetchone()[0]
    conflict_hist = con.execute(
        "SELECT COUNT(*) FROM claims c JOIN claim_meta m USING(claim_id) "
        "WHERE c.status='conflict' AND (coalesce(m.historical,0)=1 "
        "OR coalesce(m.superseded_by_json,'[]')<>'[]')").fetchone()[0]
    con.close()

    gaps = [r for r in rows if r["is_gap"]]
    legacy = [r for r in rows if r["case_as_expected"] == 0]

    # 默认口径：unlinked.tsv 只含「没有任何当前有效结论」的用例（含只有历史链接的用例）
    notes_by_case = {r["case_id"]: (r.get("notes") or "")
                     for r in unlinked_all}
    hist_ids = {r["case_id"] for r in historical_only}
    levels_mod.write_tsv(out / "unlinked.tsv", UNLINKED_COLUMNS, [
        {"package": r["package"], "case_id": r["case_id"], "terminal_state": r["terminal_state"],
         "run_id": r["run_id"],
         "notes": ("只有已被替代的历史结论链接；现行裁决见 historical-only.tsv"
                   if r["case_id"] in hist_ids else notes_by_case.get(r["case_id"], ""))}
        for r in sorted(unlinked_current, key=lambda x: (x["package"], x["case_id"]))])
    levels_mod.write_tsv(out / "unlinked-all-links.tsv", UNLINKED_COLUMNS, unlinked_all)
    levels_mod.write_tsv(out / "historical-only.tsv", HISTORICAL_ONLY_COLUMNS, historical_only)
    levels_mod.write_tsv(out / "link-depth.tsv", LINK_DEPTH_COLUMNS, depth_rows)
    levels_mod.write_tsv(out / "levels.tsv", levels_mod.COLUMNS, gaps)
    if args.detail:
        levels_mod.write_tsv(out / "levels-detail.tsv", levels_mod.COLUMNS, rows)

    def depth_counts(key):
        return {kind: sum(1 for r in depth_rows if r[key] == kind)
                for kind in ("step", "case_only", "none")}

    print({
        "unlinked": len(unlinked_current),
        "unlinked_all_links": len(unlinked_all),
        "historical_only": len(historical_only),
        "link_depth_current": depth_counts("current_depth"),
        "link_depth_all": depth_counts("all_depth"),
        "verified_support_current_cases": sum(r["verified_support_current"] for r in depth_rows),
        "conflict_claims_total": conflict_total,
        "conflict_claims_current": conflict_total - conflict_hist,
        "conflict_claims_historical": conflict_hist,
        "superseded_claims": sorted(superseded),
        "levels_without_as_expected": len(gaps),
        "levels_without_as_expected_legacy_case_only": len(legacy),
        "levels_rescued_by_binding": len(legacy) - len(gaps),
        "levels_total": len(rows),
        "levels_claim_columns_note": (
            "levels.tsv 的 claims_* 列由 tools/fix04_levels.py 计算，仍含历史链接；"
            "等级缺口判定 is_gap 只看 as_expected 用例，不受历史结论影响。"),
        "out": str(out),
    })
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
