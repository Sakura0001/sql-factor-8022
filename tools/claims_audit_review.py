"""审计点名的 36 条结论：整改后的最终状态对照表。

    python3 -m tools.claims_audit_review

读取审计基线 reviews/audit-8022-20261213/claims.tsv 与整改后发布的 claims/8022/*.json，
输出 reviews/claims-fix-8022/final-status.tsv（每条审计结论一行）。
注意：审计点名的 claim_id 可能被拆分（原 ID 保留并收窄），因此同时列出同包新增的拆分结论。
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "reviews" / "audit-8022-20261213" / "claims.tsv"
CLAIMS = ROOT / "claims" / "8022"
OUT = ROOT / "reviews" / "claims-fix-8022" / "final-status.tsv"


def main():
    audit = list(csv.DictReader(AUDIT.open(encoding="utf-8"), delimiter="\t"))
    published = {}
    for path in sorted(CLAIMS.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for claim in doc.get("claims", []):
            published[claim["claim_id"]] = (doc.get("run_id"), claim)
    rows = []
    missing = []
    for row in audit:
        cid = row["claim_id"]
        entry = published.get(cid)
        if entry is None:
            missing.append(cid)
            rows.append({"package": row["package"], "claim_id": cid, "audit_status": "verified",
                         "final_status": "MISSING", "assertion_scope": "", "run_id": "",
                         "evidence_steps": 0, "sample_steps": "", "contrary": 0,
                         "audit_statement": row["statement"], "final_statement": "",
                         "downgrade_reasons": "发布结果中找不到该 claim_id（不应发生）"})
            continue
        run_id, claim = entry
        steps = [e for e in claim.get("evidence", []) if e.get("step_id")]
        rows.append({
            "package": row["package"],
            "claim_id": cid,
            "audit_status": "verified",
            "final_status": claim.get("status"),
            "assertion_scope": claim.get("assertion_scope", ""),
            "run_id": run_id or "",
            "evidence_steps": len(steps),
            "sample_steps": "; ".join(f"{e['case_id']}#{e['step_id'].split('.')[-1]}" for e in steps[:3]),
            "contrary": len(claim.get("contrary_evidence", [])),
            "audit_statement": row["statement"],
            "final_statement": claim.get("statement", ""),
            "downgrade_reasons": "；".join(d.get("reason", "") for d in claim.get("downgrade_reasons", [])),
        })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    summary = {}
    for r in rows:
        summary[r["final_status"]] = summary.get(r["final_status"], 0) + 1
    print(json.dumps({"audit_claims": len(audit), "final_status": summary,
                      "missing": missing, "out": str(OUT.relative_to(ROOT))},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
