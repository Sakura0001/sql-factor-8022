"""Compare two sealed runs of the same package (复跑核对).

    python3 -m tools.compare_runs --package F-str-substring

Differences in per-statement timing and timestamps are ignored; SQL, errno,
rows, fields, diagnostics, verdicts and terminal states must match.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"


def load(run_dir):
    from lab.mysql8022.integrity import inspect_run
    _, _, summary = inspect_run(run_dir)
    if summary["incomplete"]:
        raise ValueError("抽样运行不能用于完整复跑比对")
    records = {}
    for line in (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            rec = json.loads(line)
            records[rec["case_id"]] = rec
    env = json.loads((run_dir / "environment.json").read_text(encoding="utf-8"))
    return records, env


def stable_step(step):
    return {k: v for k, v in step.items() if k not in ("ms",)}


def stable_case(rec):
    if rec is None:
        return None
    return {
        "terminal_state": rec["terminal_state"],
        "outcome": rec.get("outcome"),
        "steps": [stable_step(s) for s in rec.get("steps", [])],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", required=True)
    parser.add_argument("--run-a", default=None)
    parser.add_argument("--run-b", default=None)
    args = parser.parse_args(argv)
    from lab.mysql8022.integrity import complete_runs
    runs = complete_runs(EVIDENCE / args.package)
    if len(runs) < 2 and not (args.run_a and args.run_b):
        print(json.dumps({"package": args.package, "comparable": False,
                          "reason": "少于两次已封存运行", "runs": [r.name for r in runs]},
                         ensure_ascii=False))
        return 2
    a = Path(args.run_a) if args.run_a else runs[-2]
    b = Path(args.run_b) if args.run_b else runs[-1]
    if a.resolve() == b.resolve() or any(r.parent.name != args.package for r in (a, b)):
        parser.error("需要同主题的两个不同运行")
    ra, ea = load(a)
    rb, eb = load(b)
    delta = sorted(k for k in set(ra) | set(rb) if stable_case(ra.get(k)) != stable_case(rb.get(k)))
    env_fields = sorted(k for k in set(ea["server"]) | set(eb["server"])
                        if ea["server"].get(k) != eb["server"].get(k))
    for section, key in (("build", "mysqld_sha256"), ("plan", "sha256")):
        if ea[section][key] != eb[section][key]:
            env_fields.append(f"{section}.{key}")
    result = {
        "package": args.package,
        "comparable": True,
        "run_a": a.name,
        "run_b": b.name,
        "cases_a": len(ra),
        "cases_b": len(rb),
        "case_differences": delta,
        "server_field_differences": env_fields,
        "identical": not delta and not env_fields and len(ra) == len(rb),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["identical"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
