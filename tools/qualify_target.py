"""Qualify the real 8.0.22 entry point (B08).

Two fresh instances are started; for each we record build, session, engine,
charset and mode, then run a minimal isolated create/write/read/cleanup.
Negative version fixtures are evaluated separately and are never evidence.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from lab.mysql8022 import instance as I
from lab.mysql8022 import version as V

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "qualification" / "target"


def probe(inst):
    conn = inst.connect()
    try:
        check = V.check_connection(conn, source_ok=True)
        with conn.cursor() as cur:
            cur.execute("""SELECT VERSION(), @@version_comment, @@version_compile_os,
                                  @@version_compile_machine, @@sql_mode, @@character_set_client,
                                  @@collation_connection, @@character_set_database,
                                  @@collation_database, @@innodb_page_size, @@innodb_strict_mode,
                                  @@lower_case_table_names, @@skip_networking, @@port,
                                  @@default_storage_engine, @@time_zone""")
            names = [d[0] for d in cur.description]
            server = dict(zip(names, cur.fetchone()))
            cur.execute("CREATE DATABASE IF NOT EXISTS kb_qualify CHARACTER SET utf8mb4 "
                        "COLLATE utf8mb4_0900_ai_ci")
            cur.execute("USE kb_qualify")
            cur.execute("DROP TABLE IF EXISTS q")
            cur.execute("CREATE TABLE q (id INT PRIMARY KEY, b VARBINARY(8), g BINARY(4) "
                        "GENERATED ALWAYS AS (b) VIRTUAL, KEY i(g)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC")
            cur.execute("INSERT INTO q(id, b) VALUES (1, _utf8mb4'A中')")
            cur.execute("SELECT id, HEX(b), HEX(g), OCTET_LENGTH(b), OCTET_LENGTH(g) FROM q ORDER BY id")
            rows = [list(r) for r in cur.fetchall()]
            cur.execute("SELECT INDEX_NAME, COLUMN_NAME, NON_UNIQUE FROM information_schema.STATISTICS "
                        "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'q' ORDER BY INDEX_NAME")
            index_rows = [list(r) for r in cur.fetchall()]
            cur.execute("SELECT ENGINE, ROW_FORMAT FROM information_schema.TABLES "
                        "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'q'")
            table_meta = [list(r) for r in cur.fetchall()]
            cur.execute("DROP TABLE q")
            cur.execute("DROP DATABASE kb_qualify")
        return {"version_check": check, "server": server, "minimal_case": {
            "rows": rows, "index": index_rows, "table_meta": table_meta},
            "cleanup": "DROP TABLE q; DROP DATABASE kb_qualify"}
    finally:
        conn.close()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    runs = []
    for attempt in (1, 2):
        inst = I.Instance()
        started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        try:
            inst.initialize()
            inst.start()
            record = probe(inst)
            record["attempt"] = attempt
            record["started_utc"] = started
            record["build"] = inst.fingerprint
            record["socket_only"] = True
            runs.append(record)
        finally:
            inst.cleanup()
    fixtures = V.run_fixtures()
    doc = {
        "schema": "qualification/target/1",
        "target": "8.0.22",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runs": runs,
        "negative_fixtures": {
            "note": "夹具只证明分类器拒绝错误目标，不能充当数据库行为证据",
            "total": len(fixtures),
            "all_as_expected": all(f["ok"] for f in fixtures),
            "results": fixtures,
        },
        "acceptance": {
            "two_fresh_instances": len(runs) == 2,
            "both_target": all(r["version_check"]["verdict"] == "target" for r in runs),
            "minimal_case_ok": all(r["minimal_case"]["rows"] == [[1, "41E4B8AD", "41E4B8AD", 4, 4]]
                                   for r in runs),
            "fixtures_reject": all(f["ok"] for f in fixtures),
        },
    }
    path = OUT / "qualification.json"
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(doc["acceptance"], ensure_ascii=False, indent=2))
    return 0 if all(doc["acceptance"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
