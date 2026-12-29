"""Replay original designs on private sockets. Write only to a new directory."""

import argparse
import gzip
import json
import os
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import pymysql

from lab.mysql8022 import instance, run
from lab.mysql8022.bounds import Bounds

from . import BASE, BUILDS, FUNCTIONS, ROOT, SIMPLE, VERSIONS, digest, lines

# These two legacy scripts import adjacent modules by filename.
sys.path.insert(0, str(ROOT / "breadth-8022/tools"))
sys.path.insert(0, str(ROOT / "reviews/breadth-8022/combination-8022"))
import values_probe
from run_simple import run_case


@contextmanager
def private(version):
    path = (
        instance.resolve_basedir()
        if version == BASE
        else Path(os.environ.get("MYSQL8045_BASEDIR", "/opt/homebrew/opt/mysql@8.0")).resolve()
    )
    if instance.sha256_file(path / "bin/mysqld") != BUILDS[version]:
        raise ValueError(f"Unexpected binary for {version}")
    server = instance.isolated_instance(path, extra_args=["--secure-file-priv=NULL"])
    with server as inst, inst.connect() as db, db.cursor() as cur:
        cur.execute(
            "SELECT VERSION(), @@server_uuid, @@version_comment, @@version_compile_machine, "
            "@@sql_mode, @@transaction_isolation, @@skip_networking, @@secure_file_priv, "
            "@@socket, @@datadir, @@time_zone, @@character_set_connection"
        )
        v, uuid, build, cpu, mode, isolation, private_net, files, sock, data, tz, charset = cur.fetchone()
        if (
            v != version
            or private_net != 1
            or files not in (None, "NULL")
            or Path(sock) != inst.socket
            or Path(data).resolve() != inst.datadir.resolve()
            or inst.fingerprint["mysqld_sha256"] != BUILDS[version]
        ):
            raise RuntimeError("Instance check failed")
        env = {
            "version": v,
            "uuid": uuid,
            "build": build,
            "machine": cpu,
            "sql_mode": mode,
            "isolation": isolation,
            "time_zone": tz,
            "charset": charset,
            "sha256": BUILDS[v],
            "started": inst.started_utc,
            "skip_networking": private_net,
        }
        proc = inst.proc
        yield inst, cur, env
    if proc.returncode or inst.root.exists():
        raise RuntimeError("Instance cleanup failed")
    env["clean_shutdown"] = True


def names(cur, sql):
    cur.execute(sql)
    return [r[0] for r in cur.fetchall()]


def inventory(cur):
    cur.execute(
        "SELECT ID, COLLATION_NAME, CHARACTER_SET_NAME, IS_DEFAULT, SORTLEN, PAD_ATTRIBUTE "
        "FROM information_schema.COLLATIONS ORDER BY ID"
    )
    result = {"collations": cur.fetchall()}
    cur.execute("SELECT WORD, RESERVED FROM information_schema.KEYWORDS ORDER BY WORD")
    result["keywords"] = dict(cur.fetchall())
    for key, sql in {
        "variables": "SELECT LOWER(VARIABLE_NAME) FROM performance_schema.global_variables",
        "status": "SELECT LOWER(VARIABLE_NAME) FROM performance_schema.global_status",
        "tables": "SELECT LOWER(CONCAT(TABLE_SCHEMA,'.',TABLE_NAME)) FROM information_schema.tables "
        "WHERE TABLE_SCHEMA IN ('information_schema','performance_schema')",
        "help": "SELECT name FROM mysql.help_topic",
        "udf": "SELECT UPPER(UDF_NAME) FROM performance_schema.user_defined_functions",
    }.items():
        result[key] = sorted(names(cur, sql))
    cur.execute("SELECT @@optimizer_switch")
    result["optimizer"] = dict(pair.split("=") for pair in cur.fetchone()[0].split(","))
    return result


def prepare(cur, sql):
    try:
        cur.execute("PREPARE fn_check FROM %s", (sql,))
    except pymysql.MySQLError as exc:
        if exc.args[0] in range(2000, 3000):
            raise
        return {"sql": sql, "errno": exc.args[0]}
    cur.execute("SHOW WARNINGS")
    warnings = [row[1] for row in cur.fetchall()]
    cur.execute("DEALLOCATE PREPARE fn_check")
    return {"sql": sql, "errno": 0, "warnings": warnings}


def functions(cur, inv):
    cur.execute("CREATE DATABASE func_check")
    cur.execute("USE func_check")
    cur.execute("CREATE TABLE t(i INT DEFAULT 1,s VARCHAR(80),FULLTEXT(s))")
    inputs = json.loads(FUNCTIONS.read_text())
    # Additional default UDFs seen in the target distribution. Do not EXECUTE them.
    for name in (
        "INNODB_REDO_LOG_CONSUMER_ADVANCE",
        "INNODB_REDO_LOG_CONSUMER_REGISTER",
        "INNODB_REDO_LOG_CONSUMER_UNREGISTER",
        "INNODB_REDO_LOG_SHARP_CHECKPOINT",
        "INNODB_SET_OPEN_FILES_LIMIT",
    ):
        args = "NULL" if name.endswith(("ADVANCE", "LIMIT")) else ""
        inputs[name] = [f"SELECT {name}({args})"]
    if set(inv["udf"]) - inputs.keys():
        raise ValueError("Unmapped UDF")
    checks = {}
    for name, (sql,) in inputs.items():
        if not sql.startswith(("SELECT ", "INSERT INTO t ")) or ";" in sql:
            raise ValueError(sql)
        checks[name] = prepare(cur, sql)
    cur.execute("DROP DATABASE func_check")
    return checks


UUID = "'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'"
UDF_ARGS = {
    "ASYNCHRONOUS_CONNECTION_FAILOVER_ADD_MANAGED": f"'pair','GroupReplication',{UUID},'example.invalid',3310,'',80,60",
    "ASYNCHRONOUS_CONNECTION_FAILOVER_DELETE_MANAGED": f"'pair',{UUID}",
    "ASYNCHRONOUS_CONNECTION_FAILOVER_ADD_SOURCE": "'pair','example.invalid',3310,'',80",
    "ASYNCHRONOUS_CONNECTION_FAILOVER_DELETE_SOURCE": "'pair','example.invalid',3310,''",
    "ASYNCHRONOUS_CONNECTION_FAILOVER_RESET": "",
    "INNODB_REDO_LOG_ARCHIVE_START": "'pair'",
    "INNODB_REDO_LOG_ARCHIVE_STOP": "",
    "INNODB_REDO_LOG_ARCHIVE_FLUSH": "",
    "INNODB_REDO_LOG_SHARP_CHECKPOINT": "",
    "INNODB_REDO_LOG_CONSUMER_REGISTER": "",
    "INNODB_REDO_LOG_CONSUMER_UNREGISTER": "",
    "INNODB_REDO_LOG_CONSUMER_ADVANCE": "1000",
    "INNODB_SET_OPEN_FILES_LIMIT": "1000",
    "GROUP_REPLICATION_DISABLE_MEMBER_ACTION": "'mysql_disable_super_read_only_if_primary','AFTER_PRIMARY_ELECTION'",
    "GROUP_REPLICATION_ENABLE_MEMBER_ACTION": "'mysql_disable_super_read_only_if_primary','AFTER_PRIMARY_ELECTION'",
    "GROUP_REPLICATION_RESET_MEMBER_ACTIONS": "",
    "GROUP_REPLICATION_GET_COMMUNICATION_PROTOCOL": "",
    "GROUP_REPLICATION_GET_WRITE_CONCURRENCY": "",
    "GROUP_REPLICATION_SET_AS_PRIMARY": UUID,
    "GROUP_REPLICATION_SET_COMMUNICATION_PROTOCOL": "'8.0.22'",
    "GROUP_REPLICATION_SET_WRITE_CONCURRENCY": "10",
    "GROUP_REPLICATION_SWITCH_TO_MULTI_PRIMARY_MODE": "",
    "GROUP_REPLICATION_SWITCH_TO_SINGLE_PRIMARY_MODE": "",
}


def typed(cur, names):
    return {name: prepare(cur, f"SELECT {name}({UDF_ARGS[name]})") for name in names}


def replication_functions(cur):
    # Only register the plugin in this disposable instance. Never start a group.
    cur.execute("INSTALL PLUGIN group_replication SONAME 'group_replication.so'")
    active = names(cur, "SELECT MEMBER_STATE FROM performance_schema.replication_group_members")
    if any(s != "OFFLINE" for s in active):
        raise ValueError(active)
    udf = names(
        cur,
        "SELECT UPPER(UDF_NAME) FROM performance_schema.user_defined_functions "
        "WHERE UDF_NAME LIKE 'group_replication%' ORDER BY 1",
    )
    cur.execute("USE mysql")
    return typed(cur, udf)


def replay(inst, cur):
    cases = lines(SIMPLE)
    values = [*values_probe.designs(), values_probe.order_case()]
    output = {}
    deadline = time.monotonic() + 600
    for i, case in enumerate(cases + values):
        cid = case["case_id"]
        schema = (
            "sc_case_home"
            if cid == "reg-database"
            else "sc_mt_home"
            if cid.startswith("reg-mt-")
            else f"simple_case_{i}"
        )
        rec = run_case(inst, cur, case, schema, deadline)
        for step in rec["steps"] + rec["cleanup"]:
            step.pop("elapsed_ms")
        output[cid] = rec
    return output


def deep(inst, cur):
    bounds = Bounds()
    output = {}
    for file in sorted(run.PLANS.glob("*.json")):
        plan, _ = run.load_plan(file.stem)
        cur.execute("CREATE DATABASE kb_run CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
        for case in plan["cases"]:
            records, _ = run.execute_case(lambda: inst.connect(**bounds.connect_kwargs()), case, bounds)
            if any(
                r.get("error_kind") in ("environment", "program")
                or r.get("diagnostics_error")
                or (r["phase"] in ("reset", "session", "cleanup") and r.get("errno"))
                for r in records
            ):
                raise RuntimeError(case["case_id"], [r["sql"] for r in records if r.get("errno")])
            state, outcome, reason, _, _ = run.classify_case(case, records)
            for r in records:
                r.pop("ms", None)
            output[case["case_id"]] = {
                "state": state,
                "outcome": outcome,
                "reason": reason,
                "digest": digest(case),
                "steps": records,
            }
        cur.execute("DROP DATABASE kb_run")
    return output


def collect(version, suite):
    with private(version) as (inst, cur, env):
        data = {"env": env}
        if suite == "base":
            data["inventory"] = inventory(cur)
            data["functions"] = functions(cur, data["inventory"])
            cur.execute("USE mysql")
            data["typed"] = typed(cur, data["inventory"]["udf"])
            data["simple"] = replay(inst, cur)
            data["deep"] = deep(inst, cur)
            data["plugin"] = replication_functions(cur)
        else:
            from .probes import measure

            data["probes"] = measure(inst, cur, version)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=("base", "delta"))
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    for version in VERSIONS:
        for suffix in "ab":
            name = f"{args.suite}-{version}-{suffix}.json.gz"
            print(name, flush=True)
            result = collect(version, args.suite)
            with gzip.open(args.out / name, "xt", encoding="utf8") as f:
                json.dump(result, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
