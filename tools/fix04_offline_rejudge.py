"""fix-04 A03：公共执行器改动后的离线重判（只读，不写回 evidence）。

    python3 -B -m tools.fix04_offline_rejudge [--out reviews/fix-04/A] [--all]

对每个主题的**最新完整运行**（--all 时为全部完整运行）逐用例重判，输出三列结果：

  recorded        封存记录里的 terminal_state
  archive         新执行器 + mode="archive" + 该次运行自己封存的 plan.json
                  （历史兼容语义；用于证明公共执行器改动没有改变历史判定）
  strict_current  新执行器 + mode="strict" + 当前 plans/8022/<pkg>.json
                  （当前计划语义；未声明目标的活动分歧会显示为计划缺陷）

差异逐 ID 给出解释；本脚本不连接数据库、不执行任何 SQL。
--require-stable 时，只要 archive 列与 recorded 不一致就退出非零。
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lab.mysql8022.run import classify_case  # noqa: E402

EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
PLANS = ROOT / "plans" / "8022"


def load_runs():
    runs = []
    for pkg_dir in sorted(EVIDENCE.glob("*")):
        if not pkg_dir.is_dir():
            continue
        for run_dir in sorted(pkg_dir.glob("*")):
            summary_path = run_dir / "summary.json"
            if not summary_path.is_file():
                continue
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            if summary.get("incomplete"):
                continue
            env_path = run_dir / "environment.json"
            env = json.loads(env_path.read_text(encoding="utf-8")) if env_path.is_file() else {}
            runs.append({"package": summary.get("package", pkg_dir.name),
                         "run_id": summary.get("run_id", run_dir.name),
                         "dir": run_dir, "summary": summary,
                         "started": env.get("started_utc") or ""})
    return runs


def latest_runs(runs):
    latest = {}
    for run in runs:
        key = (run["started"], run["run_id"])
        old = latest.get(run["package"])
        if old is None or key > (old["started"], old["run_id"]):
            latest[run["package"]] = run
    return [latest[p] for p in sorted(latest)]


def plan_cases(plan, by_id):
    return [by_id[c["case_id"]] for c in plan.get("cases", []) if c["case_id"] in by_id]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default=str(ROOT / "reviews" / "fix-04" / "A"))
    parser.add_argument("--all", action="store_true", help="重判全部完整运行（默认只判最新）")
    parser.add_argument("--require-stable", action="store_true",
                        help="archive 重判与封存记录不一致时退出非零")
    args = parser.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    runs = load_runs()
    selected = runs if args.all else latest_runs(runs)
    rows = []
    diff_archive = Counter()
    diff_strict = Counter()
    by_id_changes = []
    for run in selected:
        pkg = run["package"]
        sealed = json.loads((run["dir"] / "plan.json").read_text(encoding="utf-8"))
        sealed_by_id = {c["case_id"]: c for c in sealed.get("cases", [])}
        current_path = PLANS / f"{pkg}.json"
        current_by_id = {}
        if current_path.is_file():
            current = json.loads(current_path.read_text(encoding="utf-8"))
            current_by_id = {c["case_id"]: c for c in current.get("cases", [])}
        for line in (run["dir"] / "cases.jsonl").read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            cid = rec["case_id"]
            recorded = rec.get("terminal_state")
            sealed_case = sealed_by_id.get(cid)
            archive_state = archive_code = None
            if sealed_case is not None:
                archive_state, _, _, verif, _ = classify_case(sealed_case, rec["steps"], mode="archive")
                archive_code = (verif.get("conflict") or {}).get("reason_code") or verif.get("reason_code")
            strict_state = strict_code = None
            current_case = current_by_id.get(cid)
            if current_case is not None:
                strict_state, _, _, verif2, _ = classify_case(current_case, rec["steps"], mode="strict")
                strict_code = (verif2.get("conflict") or {}).get("reason_code") or verif2.get("reason_code")
            rows.append([pkg, run["run_id"], cid, recorded, archive_state, archive_code,
                         strict_state, strict_code])
            if archive_state != recorded:
                diff_archive[(recorded, archive_state)] += 1
                by_id_changes.append([pkg, run["run_id"], cid, recorded, archive_state,
                                      archive_code, strict_state, strict_code, "archive_diff"])
            if strict_state != recorded:
                diff_strict[(recorded, strict_state)] += 1

    with open(out / "offline-rejudge.tsv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["package", "run_id", "case_id", "recorded", "archive", "archive_reason_code",
                    "strict_current", "strict_reason_code"])
        w.writerows(rows)
    with open(out / "offline-rejudge-archive-diff.tsv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["package", "run_id", "case_id", "recorded", "archive", "archive_reason_code",
                    "strict_current", "strict_reason_code", "kind"])
        w.writerows(by_id_changes)

    summary = {
        "runs": len(selected),
        "cases": len(rows),
        "archive_diff": {f"{a}->{b}": n for (a, b), n in diff_archive.items()},
        "strict_diff": {f"{a}->{b}": n for (a, b), n in diff_strict.items()},
        "archive_diff_ids": len(by_id_changes),
    }
    (out / "offline-rejudge.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.require_stable and by_id_changes:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
