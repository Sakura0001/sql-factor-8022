"""Run a bounded suite against a fresh private server, retaining each SQL observation."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time

import pymysql

from cases import CATALOG, MODES, cases
from instance import isolated_mysql


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)


def query(cur, sql):
    cur.execute(sql)
    fields = [field[0] for field in cur.description]
    return [dict(zip(fields, row)) for row in cur.fetchall()]


def execute(cur, sql, expected):
    record = {"sql": sql, "expected": expected, "errno": 0}
    start = time.monotonic()
    try:
        cur.execute(sql)
        if cur.description:
            record["rows"] = [list(row) for row in cur.fetchall()]
        else:
            record["affected"] = cur.rowcount
    except pymysql.MySQLError as error:
        if not isinstance(error.args[0], int) or 2000 <= error.args[0] < 3000:
            raise
        record.update(errno=error.args[0], message=str(error.args[1]))
    record["ms"] = round((time.monotonic() - start) * 1000, 3)
    cur.execute("SHOW WARNINGS")
    record["diagnostics"] = [list(row) for row in cur.fetchall()]
    if expected is None:
        record["verdict"] = "review"
    else:
        ok = record["errno"] == expected.get("errno", 0)
        if not record["errno"]:
            warnings = [code for level, code, _ in record["diagnostics"] if level == "Warning"]
            if "allowed_warning_codes" in expected:
                ok &= set(warnings) <= set(expected["allowed_warning_codes"])
            else:
                ok &= warnings == expected.get("warnings", [])
        if "rows" in expected:
            ok &= record.get("rows") == expected["rows"]
        if "prefix" in expected:
            rows = record.get("rows", [])
            ok &= len(rows) == 1 and rows[0][:len(expected["prefix"])] == expected["prefix"]
        record["verdict"] = "match" if ok else "mismatch"
    return record


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    started = datetime.now(timezone.utc).isoformat()
    deadline = time.monotonic() + 300
    source = [CATALOG, *sorted(Path(__file__).parent.glob("*.py"))]
    hashes = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in source}
    with isolated_mysql() as cur, (out / "cases.jsonl").open("w", encoding="utf8") as log:
        env = query(cur, """SELECT VERSION() AS version, @@version_comment AS build,
              @@version_compile_os AS os, @@version_compile_machine AS machine,
              @@innodb_page_size AS page_size, @@innodb_strict_mode AS innodb_strict,
              @@character_set_client AS client_cs, @@collation_connection AS connection_collation,
              @@collation_database AS db_collation, @@skip_networking AS skip_networking,
              @@sql_mode AS initial_sql_mode""")[0]
        env.update(start_utc=started, source_sha256=hashes, modes=MODES)
        charsets = query(cur, """SELECT CHARACTER_SET_NAME AS charset,
            DEFAULT_COLLATE_NAME AS default_collation, MAXLEN AS maxlen
            FROM information_schema.CHARACTER_SETS ORDER BY CHARACTER_SET_NAME""")
        collations = query(cur, """SELECT CHARACTER_SET_NAME AS charset, COLLATION_NAME AS collation,
            ID AS id, PAD_ATTRIBUTE AS pad_attribute, IS_COMPILED AS compiled
            FROM information_schema.COLLATIONS ORDER BY ID""")
        assert charsets and {r["charset"] for r in charsets} == {r["charset"] for r in collations}
        for row in collations:
            if not all(re.fullmatch("[a-zA-Z0-9_]+", row[k]) for k in ("charset", "collation")):
                raise ValueError(row)
        for name, data in [("environment", env), ("charsets", charsets), ("collations", collations)]:
            (out / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n")
        counts = {}
        seen = set()
        for family, factors, steps in cases(collations):
            if time.monotonic() > deadline or len(seen) >= 2000:
                raise TimeoutError("运行超过 300 秒或 2000 例，保留部分记录")
            factors.setdefault("mode", "strict")
            key = family + "-" + hashlib.sha256(dump(factors).encode()).hexdigest()[:12]
            if key in seen:
                raise ValueError(key)
            seen.add(key)
            results = []
            mode = MODES[factors["mode"]]
            for sql, expected in [(f"SET SESSION sql_mode='{mode}'", {})] + steps:
                step = execute(cur, sql, expected)
                results.append(step)
                if step["verdict"] == "mismatch" or (step["errno"] and expected is None):
                    break
            if len(results) != len(steps) + 1 and results[-1]["verdict"] == "match":
                raise RuntimeError(f"{key}: 未执行完所有计划步骤")
            cur.execute("DROP TABLE IF EXISTS t")
            verdicts = {r["verdict"] for r in results}
            status = next(x for x in ["mismatch", "review", "match"] if x in verdicts)
            counts.setdefault(family, Counter())[status] += 1
            log.write(dump(dict(id=key, family=family, factors=factors, status=status,
                                steps=results))+"\n")
            if len(seen) % 100 == 0:
                log.flush()
                print(len(seen), "cases", flush=True)
        summary = dict(total=len(seen), charsets=len(charsets), collations=len(collations),
                       families=counts, finished_utc=datetime.now(timezone.utc).isoformat())
    print(dump(summary))
    (out / "summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    return int(any(c["mismatch"] for c in counts.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    directory = args.out or Path("runs") / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    print(directory, flush=True)
    raise SystemExit(run(directory))
