"""fix-04 D01：告警分流与语义审计报告对账（退出码即结论）。

    python3 -B -m tools.fix04_warnings_reconcile [--report R] [--triage-dir D]

验证「分流确实来自同一次收尾的同一份语义报告」，并按 detector / kind / package
及出现次数逐项对账。任一不符即非零退出。
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "checks" / "reports" / "semantic-8022.json"
TRIAGE = ROOT / "reviews" / "warnings-triage-8022"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=REPORT)
    parser.add_argument("--triage-dir", type=Path, default=TRIAGE)
    args = parser.parse_args(argv)
    problems = []

    if not args.report.is_file():
        print(json.dumps({"ok": False, "problems": [f"缺少语义报告 {args.report}"]},
                         ensure_ascii=False, indent=2))
        return 2
    raw = args.report.read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    report_sha = hashlib.sha256(raw).hexdigest()
    warnings = [f for f in doc.get("findings", []) if f.get("severity") == "warning"]

    meta_path = args.triage_dir / "triage-meta.json"
    if not meta_path.is_file():
        print(json.dumps({"ok": False, "problems": [f"缺少分流元数据 {meta_path}"]},
                         ensure_ascii=False, indent=2))
        return 2
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if meta.get("report_sha256") != report_sha:
        problems.append("分流使用的语义报告摘要与当前报告不一致（分流可能来自上一次收尾）")
    if meta.get("batch") != doc.get("batch"):
        problems.append("分流批次与当前语义报告批次不一致")
    if meta.get("report_generated_utc") != doc.get("generated_utc"):
        problems.append("分流记录的报告时间与当前报告不一致")

    rows = []
    tsv = args.triage_dir / "warnings.tsv"
    if not tsv.is_file():
        problems.append(f"缺少 {tsv}")
    else:
        with open(tsv, encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh, delimiter="\t"))

    # fix-05 05-06：对账键必须包含 reference 与出现次数；只换 reference、条数不变也必须被发现。
    # 同一条 warning 可能指向同一用例的多条步骤，必要时用 step_id 区分（分流表没有 step_id 时退回 reference）。
    def report_key(f):
        # 与 tools/warnings_triage.py 的 reference 口径一致：case_id 优先，其次 claim_id
        ref = f.get("case_id") or f.get("claim_id") or ""
        return (f.get("detector"), f.get("kind"), f.get("package"), ref, f.get("step_id") or "")

    def triage_key(r):
        return (r.get("detector"), r.get("kind"), r.get("package"), r.get("reference") or "",
                r.get("step_id") or "")

    want = Counter(report_key(f) for f in warnings)
    got = Counter(triage_key(r) for r in rows)
    for key in sorted(set(want) | set(got), key=lambda k: tuple(str(x) for x in k)):
        if want[key] != got[key]:
            problems.append(
                f"detector/kind/package/reference/step {key}：报告 {want[key]} 条，分流 {got[key]} 条")
    # reference 集合必须逐一对应（防止只换 reference 而条数不变）
    want_refs = Counter((f.get("detector"), f.get("kind"), f.get("package"),
                         f.get("case_id") or f.get("claim_id") or "") for f in warnings)
    got_refs = Counter((r.get("detector"), r.get("kind"), r.get("package"),
                        r.get("reference") or "") for r in rows)
    for key in sorted(set(want_refs) | set(got_refs), key=lambda k: tuple(str(x) for x in k)):
        if want_refs[key] != got_refs[key]:
            problems.append(f"reference 对账 {key}：报告 {want_refs[key]} 条，分流 {got_refs[key]} 条")
    if len(rows) != len(warnings):
        problems.append(f"分流行数 {len(rows)} 与报告警告数 {len(warnings)} 不一致")
    if meta.get("rows") != len(rows):
        problems.append(f"triage-meta.rows={meta.get('rows')} 与实际行数 {len(rows)} 不一致")

    print(json.dumps({
        "report": str(args.report), "report_sha256": report_sha,
        "batch": doc.get("batch"), "warnings": len(warnings), "triage_rows": len(rows),
        "problems": problems, "ok": not problems,
    }, ensure_ascii=False, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
