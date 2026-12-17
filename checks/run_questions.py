"""Run the acceptance question set against the index (B29).

    python3 -m checks.run_questions

Question files live in checks/questions/*.json.  Three check types exist:

``sql``       (q01-q19, unchanged) run ``check.sql`` against the read-only index
              and compare the rows with ``check.expect``;
``semantic``  (q20+) run the semantic audit (checks.semantic) and assert on
              invariants such as "this detector reports zero violations";
``cli``       (q20+) call the real lookup.py CLI and assert on its JSON payload
              (paging, ordering, plan-derived gaps) instead of on row counts;
``selftest``  (q20+) run the synthetic-fixture self-test of the detectors.

Semantic questions state invariants ("违规行数 = 0"), never a snapshot total,
so they keep their meaning after a re-run.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "build" / "kb-8022.sqlite"
QUESTIONS = ROOT / "checks" / "questions"


def run_sql_check(check):
    import sqlite3
    con = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
    try:
        rows = [list(r) for r in con.execute(check["sql"]).fetchall()]
    finally:
        con.close()
    return rows == check["expect"], rows, check["expect"]


def run_semantic_check(check):
    from checks import semantic

    report = semantic.audit_cached(ROOT, include_cli=bool(check.get("cli", False)))
    findings = report["findings"]
    if check.get("detector"):
        findings = [f for f in findings if f["detector"] == check["detector"]]
    if check.get("category"):
        findings = [f for f in findings if f["category"] == check["category"]]
    violations = [f for f in findings if f["severity"] == "violation"]
    warnings = [f for f in findings if f["severity"] != "violation"]
    actual = {
        "violations": len(violations),
        "warnings": len(warnings),
        "kinds": sorted({f["kind"] for f in violations}),
    }
    expect = check["expect"]
    ok = True
    for key, value in expect.items():
        if key == "kinds":
            ok = ok and sorted(value) == actual["kinds"]
        elif key == "kinds_include":
            ok = ok and set(value) <= set(actual["kinds"])
        else:
            ok = ok and actual.get(key) == value
    detail = [{"detector": f["detector"], "kind": f["kind"], "severity": f["severity"],
               "case_id": f.get("case_id"), "run_id": f.get("run_id"),
               "claim_id": f.get("claim_id"), "step_id": f.get("step_id"),
               "message": f["message"]} for f in findings[:20]]
    return ok, {**actual, "examples": detail}, expect


def run_cli_check(check):
    from checks import semantic

    root = semantic.Root(ROOT)
    assertion = check["assertion"]
    command = check.get("command", "gaps")
    extra = list(check.get("args", []))

    def payload(args):
        data, proc = semantic.lookup_json(root, [command] + extra + args)
        return data, proc

    if assertion == "offset_pages_differ":
        offsets = check.get("offsets", [0, 1])
        limit = str(check.get("limit", 1))
        pages = [payload(["--limit", limit, "--offset", str(o)]) for o in offsets]
        if any(p[0] is None for p in pages):
            return False, {"error": pages[0][1].stderr[-300:]}, check.get("expect")
        items = [p[0]["items"] for p in pages]
        echoed = [p[0]["offset"] for p in pages]
        ok = all(len(i) <= int(limit) for i in items) and echoed == offsets \
            and all(items[i] != items[i + 1] for i in range(len(items) - 1))
        return ok, {"offsets": echoed, "items": items}, check.get("expect")

    if assertion == "paging_matches_reference":
        page_size = int(check.get("page_size", 7))
        window = int(check.get("window", 35))
        reference, proc = payload(["--limit", "200", "--offset", "0"])
        if reference is None:
            return False, {"error": proc.stderr[-300:]}, check.get("expect")
        rows = reference["items"]
        paged, offset, flags_ok = [], 0, True
        while offset < min(len(rows), window):
            data, proc = payload(["--limit", str(page_size), "--offset", str(offset)])
            if data is None:
                return False, {"error": proc.stderr[-300:]}, check.get("expect")
            paged.extend(data["items"])
            if data["offset"] != offset or len(data["items"]) > page_size:
                flags_ok = False
            if len(rows) < 200 and data["truncated"] != (offset + len(data["items"]) < len(rows)):
                flags_ok = False
            if not data["items"]:
                break
            offset = data["next_offset"] if data["next_offset"] is not None \
                else offset + len(data["items"])
        ok = paged == rows[:len(paged)] and len(paged) > 0 and flags_ok
        return ok, {"paged": len(paged), "reference": len(rows), "flags_ok": flags_ok,
                    "first_mismatch": next((i for i, (a, b) in enumerate(zip(paged, rows)) if a != b),
                                           None)}, check.get("expect")

    if assertion == "past_end_empty":
        data, proc = payload(["--limit", "5", "--offset", str(check.get("offset", 100000))])
        ok = data is not None and data["count"] == 0 and data["truncated"] is False \
            and proc.returncode == 0
        return ok, {"count": data["count"] if data else None,
                    "truncated": data["truncated"] if data else None,
                    "returncode": proc.returncode}, check.get("expect")

    if assertion == "planned_without_record":
        import sqlite3
        con = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        try:
            latest = {r["package"]: r["run_id"]
                      for r in con.execute("SELECT package, run_id FROM runs WHERE is_latest=1")}
            expected = []
            for path in sorted((ROOT / "plans" / "8022").glob("*.json")):
                plan = json.loads(path.read_text(encoding="utf-8"))
                executed = set()
                if plan["package"] in latest:
                    executed = {r[0] for r in con.execute(
                        "SELECT case_id FROM case_results WHERE run_id=?", (latest[plan["package"]],))}
                expected += [c["case_id"] for c in plan["cases"] if c["case_id"] not in executed]
        finally:
            con.close()
        reported, offset = set(), 0
        while True:
            data, proc = payload(["--limit", "200", "--offset", str(offset)])
            if data is None or not data["items"]:
                break
            reported |= {i["ref_id"] for i in data["items"]
                         if i["kind"] == "case" and i["state"] == "no_execution_record"}
            if data["next_offset"] is None:
                break
            offset = data["next_offset"]
        missing = sorted(set(expected) - reported)
        ok = not missing
        return ok, {"planned_without_record": len(expected), "reported": len(reported),
                    "missing": missing[:10]}, check.get("expect")

    return False, {"error": f"未知 CLI 断言 {assertion}"}, check.get("expect")


def run_selftest_check(check):
    proc = subprocess.run([sys.executable, "-m", "checks.semantic_selftest"], cwd=str(ROOT),
                          capture_output=True, text=True)
    try:
        payload = json.loads(proc.stdout)
    except ValueError:
        payload = {"ok": False, "failures": [proc.stderr[-300:]]}
    return proc.returncode == 0 and payload.get("ok"), \
        {"exit_code": proc.returncode, "failures": payload.get("failures"),
         "pos_violations": payload.get("pos_violations"),
         "neg_violations": payload.get("neg_violations")}, check.get("expect")


CHECKS = {"sql": run_sql_check, "semantic": run_semantic_check, "cli": run_cli_check,
          "selftest": run_selftest_check}


def main():
    results = []
    for path in sorted(QUESTIONS.glob("*.json")):
        q = json.loads(path.read_text(encoding="utf-8"))
        check = q["check"]
        runner = CHECKS.get(check.get("type", "sql"))
        if runner is None:
            results.append({"id": q["id"], "ok": False, "actual": None, "expect": None,
                            "question": q["question"], "expected_answer": q["expected_answer"],
                            "error": f"未知检查类型 {check.get('type')}"})
            continue
        ok, actual, expect = runner(check)
        results.append({"id": q["id"], "ok": ok, "actual": actual, "expect": expect,
                        "question": q["question"], "expected_answer": q["expected_answer"]})
    passed = sum(1 for r in results if r["ok"])
    print(json.dumps({"total": len(results), "passed": passed,
                      "failed": [r["id"] for r in results if not r["ok"]],
                      "results": results}, ensure_ascii=False, indent=2))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
