"""把 finalize_8022.sh 的真实输出整理成 reviews/finalize-8022/summary.json。

    python3 -m tools.finalize_summary [--log /tmp/finalize_8022.log]

只做解析与汇总，不重新执行任何步骤。
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reviews" / "finalize-8022" / "summary.json"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", default="/tmp/finalize_8022.log")
    parser.add_argument("--dispatch-log", default="/tmp/dispatch_test.log")
    args = parser.parse_args()
    log = Path(args.log)
    text = log.read_text(encoding="utf-8") if log.is_file() else ""
    steps = re.findall(r"^=== (\S+)\s*$", text, flags=re.M)
    failed = re.findall(r"^STEP_FAILED (.*)$", text, flags=re.M)
    summary = {
        "log": str(log),
        "steps": steps,
        "failed_steps": failed,
        "done": "FINALIZE_DONE" in text,
        "validate": None,
        "semantic": None,
        "questions": None,
        "regression": None,
    }
    m = re.search(r'"errors":\s*(\d+),\s*\n?\s*"warnings":\s*(\d+)', text)
    if m:
        summary["validate"] = {"errors": int(m.group(1)), "warnings": int(m.group(2))}
    sem = re.search(r"违规合计\s*(\d+)，警告\s*(\d+)", text)
    if sem:
        summary["semantic"] = {"violations": int(sem.group(1)), "warnings": int(sem.group(2))}
    else:
        sem = re.search(r'"violations":\s*(\d+),\s*"warnings":\s*(\d+)', text)
        if sem:
            summary["semantic"] = {"violations": int(sem.group(1)), "warnings": int(sem.group(2))}
    q = re.search(r'"total":\s*(\d+),\s*\n?\s*"passed":\s*(\d+)', text)
    if q:
        summary["questions"] = {"total": int(q.group(1)), "passed": int(q.group(2))}
    reg = re.search(r"Ran (\d+) tests? in [\d.]+s\s*\n\s*\n?(OK|FAILED[^\n]*)", text)
    if reg:
        summary["regression"] = {"tests": int(reg.group(1)), "result": reg.group(2).strip()}
    st = re.search(r'"ok":\s*(true|false)', text)
    if st:
        summary["selftest_ok"] = st.group(1) == "true"
    dispatch = Path(args.dispatch_log)
    if dispatch.is_file():
        summary["dispatch_test"] = {"log": str(dispatch),
                                    "tail": dispatch.read_text(encoding="utf-8")[-400:]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2)[:1200])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
