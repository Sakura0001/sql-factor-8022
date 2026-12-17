"""fix-03 任务 01：固定基线快照（只读）。

    python3 -m tools.fix03_baseline [输出目录]

记录：每个包的计划摘要、最近两次完整 run_id、构建摘要、case_id / claim_id 集合摘要、
四类用例数、结论状态与断言范围、工作区文件清单摘要。输出到 reviews/fix-03/batch1/。
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLANS = ROOT / "plans" / "8022"
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
CLAIMS = ROOT / "claims" / "8022"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def digest(values):
    h = hashlib.sha256()
    for value in sorted(values):
        h.update(value.encode())
        h.update(b"\n")
    return h.hexdigest()


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "reviews" / "fix-03" / "batch1"
    out.mkdir(parents=True, exist_ok=True)
    packages = {}
    case_ids, claim_ids = set(), set()
    states = Counter()
    claim_status = Counter()
    claim_scope = Counter()
    for plan_path in sorted(PLANS.glob("*.json")):
        pkg = plan_path.stem
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        runs = [d for d in sorted((EVIDENCE / pkg).iterdir())
                if (d / "summary.json").is_file()] if (EVIDENCE / pkg).is_dir() else []
        latest = runs[-1] if runs else None
        env = json.loads((latest / "environment.json").read_text(encoding="utf-8")) if latest else {}
        summary = json.loads((latest / "summary.json").read_text(encoding="utf-8")) if latest else {}
        packages[pkg] = {
            "plan_sha256": sha256_file(plan_path),
            "planned_cases": len(plan.get("cases", [])),
            "latest_run": latest.name if latest else None,
            "previous_run": runs[-2].name if len(runs) > 1 else None,
            "complete_runs": len(runs),
            "build_sha256": env.get("build", {}).get("mysqld_sha256"),
            "terminal_states": summary.get("terminal_states", {}),
        }
        for case in plan.get("cases", []):
            case_ids.add(case["case_id"])
        states.update(summary.get("terminal_states", {}))
    for path in sorted(CLAIMS.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for claim in doc.get("claims", []):
            claim_ids.add(claim["claim_id"])
            claim_status[claim.get("status")] += 1
            if claim.get("status") == "verified":
                claim_scope[claim.get("assertion_scope") or "未声明"] += 1
    files = []
    for path in sorted(ROOT.rglob("*")):
        if path.is_file() and ".git" not in path.parts and "evidence" not in path.parts:
            files.append(f"{path.relative_to(ROOT)}:{path.stat().st_size}")
    baseline = {
        "packages": packages,
        "case_id_count": len(case_ids),
        "case_id_digest": digest(case_ids),
        "claim_id_count": len(claim_ids),
        "claim_id_digest": digest(claim_ids),
        "terminal_states": dict(states),
        "claim_status": dict(claim_status),
        "verified_scope": dict(claim_scope),
        "workspace_file_digest": digest(files),
        "workspace_file_count": len(files),
        "git": "该目录不是 Git 仓库；本快照的 workspace_file_digest 与计划/证据摘要用于后续差异定位",
    }
    (out / "baseline.json").write_text(json.dumps(baseline, ensure_ascii=False, indent=2) + "\n",
                                       encoding="utf-8")
    print(json.dumps({k: v for k, v in baseline.items() if k != "packages"},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
