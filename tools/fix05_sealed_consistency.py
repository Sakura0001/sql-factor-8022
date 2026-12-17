"""fix-05 05-06：封存内容一致性（索引步骤与结论链接必须与封存证据、正式发布件一致）。

    python3 -B -m tools.fix05_sealed_consistency [--index PATH] [--all]

  1. 索引 steps 的关键字段（phase / sql / errno / verdict / skipped / affected）
     必须与 evidence/<pkg>/<run>/cases.jsonl 逐条一致（默认只查每包最新完整运行，--all 查全部）；
  2. 索引 claim_links / claim_step_evidence 必须与 claims/8022/*.json 的正式发布结果一致
     （引用存在、用途一致、run/case/step 三元组一致），防止「错误关联 claim」。

本检查**只读**，不会重建被测样本；被篡改的索引副本必须在这里失败，而不是被重建掩盖。
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
CLAIMS = ROOT / "claims" / "8022"
INDEX = ROOT / "build" / "kb-8022.sqlite"
STEP_FIELDS = ("phase", "sql", "errno", "verdict", "skipped", "affected")


def complete_runs(pkg):
    out = []
    for run_dir in sorted((EVIDENCE / pkg).glob("*")):
        summary = run_dir / "summary.json"
        if not summary.is_file():
            continue
        if json.loads(summary.read_text(encoding="utf-8")).get("incomplete"):
            continue
        out.append(run_dir)
    return out


def norm(value):
    if isinstance(value, bool):
        return int(value)
    return value


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--index", type=Path, default=INDEX)
    parser.add_argument("--all", action="store_true", help="核对全部完整运行（默认只查最新）")
    parser.add_argument("--max-problems", type=int, default=40)
    args = parser.parse_args(argv)

    problems = []
    checked_runs = checked_steps = 0
    con = sqlite3.connect(f"file:{args.index}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row

    for pkg_dir in sorted(EVIDENCE.glob("*")):
        if not pkg_dir.is_dir():
            continue
        pkg = pkg_dir.name
        runs = complete_runs(pkg)
        if not runs:
            continue
        selected = runs if args.all else [runs[-1]]
        for run_dir in selected:
            summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
            run_id = summary.get("run_id", run_dir.name)
            rows = con.execute(
                "SELECT case_id, seq, phase, sql, errno, verdict, skipped, affected "
                "FROM steps WHERE run_id=?", (run_id,)).fetchall()
            index_map = {(r["case_id"], r["seq"]): dict(r) for r in rows}
            checked_runs += 1
            for line in (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                cid = rec["case_id"]
                for seq, step in enumerate(rec.get("steps", []), 1):
                    checked_steps += 1
                    row = index_map.get((cid, seq))
                    if row is None:
                        problems.append(f"{run_id} {cid} s{seq:02d}: 索引缺少该步骤")
                        continue
                    for field in STEP_FIELDS:
                        want = norm(step.get(field))
                        got = norm(row[field])
                        if field == "skipped":
                            want = 1 if (step.get("skipped") or step.get("verdict") == "skipped") else 0
                        if want != got:
                            problems.append(
                                f"{run_id} {cid} s{seq:02d}: 字段 {field} 封存={want!r} 索引={got!r}")

    # 2. claim_links 与正式发布件一致
    checked_refs = 0
    for path in sorted(CLAIMS.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for claim in doc.get("claims", []):
            cid = claim["claim_id"]
            want = set()
            # 与 tools/factor_index/build.py 的 claim_links 口径一致：
            #   步骤级引用 → 按桶的 use；无 step_id 的整例引用 → use='case'（仅 legacy-case-level/1）。
            legacy = claim.get("evidence_contract") == "legacy-case-level/1"
            for bucket, use in (("evidence", "support"), ("observed_evidence", "observe"),
                                ("preparation_evidence", "prepare"), ("recheck_evidence", "recheck"),
                                ("skipped_evidence", "skipped")):
                for ref in claim.get(bucket) or []:
                    for case in ref.get("case_ids") or [ref.get("case_id")]:
                        if not case:
                            continue
                        step_id = ref.get("step_id")
                        if step_id is None and legacy:
                            want.add((ref.get("run_id"), case, None, "case"))
                        else:
                            want.add((ref.get("run_id"), case, step_id, use))
            for ref in claim.get("contrary_evidence") or []:
                for case in ref.get("case_ids") or [ref.get("case_id")]:
                    if not case:
                        continue
                    # 反证一律进 claim_contrary → claim_links.use = ref.use 或 contradict
                    # （即使没有 step_id 也不改写成 'case'，与 build.py 的 UNION 一致）
                    want.add((ref.get("run_id"), case, ref.get("step_id"),
                              ref.get("use") or "contradict"))
            got = {(r["run_id"], r["case_id"], r["step_id"], r["use"]) for r in con.execute(
                "SELECT run_id, case_id, step_id, use FROM claim_links WHERE claim_id=?", (cid,))}
            checked_refs += len(want)
            for ref in sorted(want - got, key=lambda x: tuple(str(i) for i in x)):
                problems.append(f"{cid}: 发布件引用在索引 claim_links 中缺失 {ref}")
            for ref in sorted(got - want, key=lambda x: tuple(str(i) for i in x)):
                problems.append(f"{cid}: 索引 claim_links 存在发布件没有的引用 {ref}")
    con.close()

    print(json.dumps({"index": str(args.index), "runs": checked_runs, "steps": checked_steps,
                      "claim_refs": checked_refs,
                      "problems": problems[:args.max_problems],
                      "problem_count": len(problems), "ok": not problems},
                     ensure_ascii=False, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
