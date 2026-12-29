"""Run paired designs and retain actual results, including expected rejections."""

import datetime
from contextlib import ExitStack
from decimal import Decimal

from . import cases, digest


def designs():
    yield from cases.baseline()
    yield from cases.ddl()
    yield from cases.queries()
    yield from cases.functions()
    yield from cases.management()
    yield from cases.collations()
    yield from cases.other_options()


def value(v):
    if isinstance(v, Decimal):
        return int(v) if v == v.to_integral_value() else str(v)
    if isinstance(v, (datetime.date, datetime.timedelta)):
        return str(v)
    if isinstance(v, bytes):
        return v.decode("utf8")
    return v


def execute(cur, sql):
    import pymysql

    result = {"errno": 0, "diagnostics": []}
    try:
        result["affected"] = cur.execute(sql)
        if cur.description:
            result["types"] = [d[1] for d in cur.description]
            result["rows"] = [[value(v) for v in row] for row in cur.fetchall()]
    except pymysql.MySQLError as exc:
        if 2000 <= exc.args[0] < 3000:
            raise
        result.update(errno=exc.args[0], message=str(exc.args[1]))
    if cur.warning_count or result["errno"]:
        cur.execute("SHOW WARNINGS")
        result["diagnostics"] = [[kind, code] for kind, code, _ in cur.fetchall()]
    return result


def check(expect, result):
    if expect is None:
        return result is None
    if not result:
        return False
    if isinstance(expect, list):
        expect = {"rows": expect}
    elif isinstance(expect, int):
        expect = {"errno": expect}
    for k, v in {"errno": 0, **expect}.items():
        if k == "contains":
            if not all(term in str(result.get("rows", "")) for term in v):
                return False
        elif result.get(k) != v:
            return False
    return True


def measure(inst, cur, version):
    output = {}
    failed = set()
    for i, case in enumerate(designs()):
        key = case["id"]
        if key in output:
            raise ValueError(key)
        schema = f"paired_{i}"
        cur.execute(f"CREATE DATABASE {schema} CHARACTER SET utf8mb4")
        steps = []
        with ExitStack() as stack:
            sessions = {}
            for s in case["steps"]:
                expected = s["expect"][version]
                if expected is None:
                    steps.append(None)
                    continue
                if s["conn"] not in sessions:
                    db = stack.enter_context(inst.connect(database=schema, read_timeout=12))
                    c = stack.enter_context(db.cursor())
                    c.execute(
                        "SET SESSION max_execution_time=5000,innodb_lock_wait_timeout=2,lock_wait_timeout=3"
                    )
                    sessions[s["conn"]] = c
                r = execute(sessions[s["conn"]], s["sql"])
                if not check(expected, r):
                    failed.add(key)
                    print(version, key, str(s["sql"])[:85], str(expected)[:100], str(r)[:330], flush=True)
                steps.append(r)
        cur.execute(f"DROP DATABASE {schema}")
        output[key] = {"digest": digest(case), "steps": steps}
    if failed:
        raise ValueError(f"{version} unexpected results in {sorted(failed)}")
    return output
