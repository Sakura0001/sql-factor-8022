"""Reconcile the original denominator, both replays and endpoint-specific checks."""

import gzip
import json
import re
from collections import Counter, defaultdict

from . import (
    BASE,
    BREADTH,
    BUILDS,
    DDL,
    FUNCTIONS,
    ROOT,
    SIMPLE,
    TARGET,
    VERSIONS,
    digest,
    lines,
)
from .cases import CHANGE, COMMON, NEW
from .probes import check, designs


def require(ok, message):
    if not ok:
        raise ValueError(message)


def keyed(records, field="id"):
    mapping = {r[field]: r for r in records}
    require(len(records) == len(mapping), "Duplicate " + field)
    return mapping


def read_runs(folder, probes):
    seen, envs, runs = set(), {}, {}
    for version in VERSIONS:
        for suite in ("base", "delta"):
            for suffix in "ab":
                key = f"{suite}-{version}-{suffix}.json.gz"
                with gzip.open(folder / key, "rt", encoding="utf8") as stream:
                    data = json.load(stream)
                env = envs[key] = data.pop("env")
                require(
                    env["version"] == version
                    and env["sha256"] == BUILDS[version]
                    and env["clean_shutdown"]
                    and env["skip_networking"] == 1
                    and env["uuid"] not in seen,
                    key,
                )
                seen.add(env["uuid"])
                if suite == "base":
                    if suffix == "a":
                        runs[version] = data
                    else:
                        require(data == runs[version], key + " inconsistent replays")
                else:
                    require(probes.keys() == data["probes"].keys(), key + " probe IDs")
                    for cid, case in probes.items():
                        rec = data["probes"][cid]
                        require(
                            rec["digest"] == digest(case) and len(rec["steps"]) == len(case["steps"]), cid
                        )
                        for s, actual in zip(case["steps"], rec["steps"]):
                            require(check(s["expect"][version], actual), (key, cid, s["sql"], actual))
    return envs, runs


def utf8_delta(cid, baseline, rec):
    """Accept only the canonical metadata spelling and inventory count. Never edit old verdicts."""
    for i, step in enumerate(rec["steps"]):
        for criterion in step["checks"]:
            if criterion["ok"]:
                continue
            require(criterion["check"] == "rows", cid)
            if cid == "cas.T-charset-alias.metadata-query.0009" and "COUNT(*)" in step["sql"]:
                rows = [[{"t": "int", "v": 28}]]
            else:
                rows = [
                    [
                        {**x, "v": re.sub(r"^utf8(?=_|$)", "utf8mb3", x["v"])} if x["t"] == "str" else x
                        for x in row
                    ]
                    for row in baseline["steps"][i]["rows"]
                ]
            require(criterion["actual"] == rows, (cid, criterion))


def deep_audit(runs, probes):
    catalog, levels, bound = {}, {}, defaultdict(set)
    for path in sorted((ROOT / "catalog/8022").glob("*.json")):
        doc = json.loads(path.read_text())
        for f in doc["factors"]:
            fid = f["factor_id"]
            require(fid not in catalog, fid)
            catalog[fid] = f
            for lvl in f["levels"] + f.get("generated_levels", []):
                lid = lvl["level_id"]
                require(lid not in levels, lid)
                levels[lid] = fid
    cases = keyed(
        [c for p in sorted((ROOT / "plans/8022").glob("*.json")) for c in json.loads(p.read_text())["cases"]],
        "case_id",
    )
    sealed = json.loads((ROOT / "knowledge/8022/knowledge.json").read_text())
    gaps = {g["case_id"]: g["terminal_state"] for g in sealed["gaps"]}
    for version in VERSIONS:
        require(runs[version]["deep"].keys() == cases.keys(), version + " deep")
    rows = []
    for cid, case in cases.items():
        for entity in [case, *case["bindings"]]:
            for fid, lid in entity.get("factors", {}).items():
                require(levels.get(lid) == fid, (fid, lid))
                bound[lid].add(cid)
        a, b = [runs[v]["deep"][cid] for v in VERSIONS]
        require(a["digest"] == b["digest"] == digest(case), cid)
        require(a["state"] == gaps.get(cid, "as_expected"), cid)
        disposition = "同判定"
        if a["state"] != b["state"]:
            require(
                a["state"] == "as_expected"
                and b["state"] == "mismatch"
                and case["package"] in ("T-charset-alias", "T-charset-pairs", "T-type-synonyms"),
                cid,
            )
            utf8_delta(cid, a, b)
            disposition = "utf8mb3 元数据差异已核"
        rows.append([cid, a["state"], b["state"], disposition])
    supplements = {ref: c["id"] for c in probes.values() for ref in c["refs"] if ref.startswith("lvl.")}
    require(set(levels) - set(bound) == set(supplements), "Unaccounted levels")
    level_rows = [
        [fid, lid, len(bound.get(lid, ())), supplements.get(lid, "")] for lid, fid in levels.items()
    ]
    return (
        {
            "factors": len(catalog),
            "levels": len(levels),
            "bound_levels": len(bound),
            "supplements": supplements,
            "packages": len(sealed["themes"]),
            "cases": len(cases),
            "states": {v: dict(Counter(c["state"] for c in runs[v]["deep"].values())) for v in VERSIONS},
            "claims": dict(Counter(c["status"] for c in sealed["claims"])),
        },
        rows,
        level_rows,
    )


def simple_audit(runs):
    cases = keyed(lines(SIMPLE), "case_id")
    values = {
        "probe-" + mode + "-" + shape
        for mode in ("on", "off")
        for shape in ("single", "distinct", "duplicate", "nullable")
    } | {"probe-order"}
    results, matrix = {}, {}
    for v, data in runs.items():
        require(set(data["simple"]) == set(cases) | values, v + " simple IDs")
        passed, differences = 0, []
        for cid, c in cases.items():
            rec = data["simple"][cid]
            design = {key: c[key] for key in ("case_id", "target", "conditions", "steps", "cleanup")}
            require(rec["digest"] == c["verification"]["sha256"] == digest(design) and rec["clean"], cid)
            require([s["sql"] for s in rec["cleanup"]] == c["cleanup"], cid)
            steps = rec["steps"]
            require([r["sql"] for r in steps] == [s["sql"] for s in c["steps"][: len(steps)]], cid)
            if rec["complete"] and len(steps) == len(c["steps"]) and not any(r["errors"] for r in steps):
                passed += 1
            else:
                require(v == TARGET and cid == "reg-rare-engine" and steps[-1]["errno"] == 4035, cid)
                differences.append(cid)
        results[v] = {"passed": passed, "differences": differences}
        for cid in sorted(values):
            rec = data["simple"][cid]
            require(rec["clean"] and rec["complete"], cid)
            steps = rec["steps"]
            if cid == "probe-order":
                pairs = zip(steps[::2], steps[1::2])
            else:
                pairs = zip(steps[3:7], steps[7:])
            for i, (left, right) in enumerate(pairs, 1):
                key = cid + "." + str(i)
                if v == BASE:
                    matrix[key] = [key, left["sql"], right["sql"]]
                require(matrix[key][1:3] == [left["sql"], right["sql"]], key)
                matrix[key].append("相同" if left["rows"] == right["rows"] else "不同")
        require(
            len(matrix) == 40 and all(len(r) == (4 if v == BASE else 5) for r in matrix.values()), "VALUES"
        )
        results[v]["values_differences"] = sum(r[-1] == "不同" for r in matrix.values())
    return results, list(matrix.values())


def breadth_audit(entries, docs, probes):
    branches = keyed([b for e in entries.values() for b in e.get("branches", [])], "branch_id")
    statements = {e["id"] for e in entries.values() if e["kind"] == "statement"}
    require(statements == docs.keys(), "SQL index")
    reviewed = {i for i, x in docs.items() if x.get("core_review", {}).get("status") == "document_checked"}
    reviewed_ids = {
        r["branch_id"]
        for path in {docs[i]["core_review"]["branches_path"] for i in reviewed}
        for r in lines(ROOT / path)
    }
    require(reviewed_ids == {bid for bid in branches if bid.split("#")[0] in reviewed}, "branch reviews")
    core = {i for i, x in docs.items() if x["module"] in ("DDL", "DML", "DQL")}
    plans = keyed(lines(ROOT / "reviews/breadth-8022/combination-8022/branch-plans.jsonl"), "branch_id")
    require({b for b in branches if b.split("#")[0] in core} == plans.keys(), "branch plans")
    linked = {ref for c in lines(SIMPLE) for ref in c["topic_ids"]}
    require(core <= linked, "Missing core topics")
    missing = [
        [
            k,
            b["citation"],
            re.sub(r"（8\.0\.\d+(?: 新增|\+)）", "", b["form"]),
            "已设计" if k in plans else "另查原主题",
        ]
        for k, b in branches.items()
        if b["citation"] != "behavior"
    ]
    ddl = {d["id"] for d in lines(DDL) if d["status"] == "version_excluded"}
    refs = {ref for c in probes.values() for ref in c["refs"]}
    require({k for k, e in entries.items() if e["kind"] in ("excluded", "operator")} <= refs, "Exclusions")
    require(
        ddl - refs
        == {
            "15.1-ALTER-TABLE#ndb-copy-check",
            "15.1-ALTER-TABLE#ndb-blob-inline",
            "15.1-CREATE-TABLE#ndb-blob-inline",
        },
        "DDL exclusions",
    )
    return {
        "entries": dict(Counter(e["kind"] for e in entries.values())),
        "branches": len(branches),
        "citation": dict(Counter(b["citation"] for b in branches.values())),
        "reviewed_topics": len(reviewed),
        "reviewed_branches": len(reviewed_ids),
        "statement_branches": sum(k.split("#")[0] in docs for k in branches),
        "excluded_review": sorted(statements - reviewed),
        "core_topics": len(core),
        "core_plans": len(plans),
        "options": sum(len(e.get("options", [])) for e in entries.values()),
        "ddl_excluded": len(ddl),
    }, missing


def reconcile(folder):
    probes = keyed(list(designs()))
    entries = keyed(lines(BREADTH))
    docs = keyed(lines(ROOT / "docs/sql-8022/index.jsonl"))
    env, runs = read_runs(folder, probes)
    summary = {"versions": VERSIONS, "probes": dict(Counter(p["label"] for p in probes.values()))}
    summary["probe_runs"] = {}
    for v in VERSIONS:
        counts = [sum(step["expect"][v] is not None for step in c["steps"]) for c in probes.values()]
        summary["probe_runs"][v] = {"cases_with_steps": sum(bool(n) for n in counts), "steps": sum(counts)}
    summary["deep"], deep, levels = deep_audit(runs, probes)
    summary["simple"], values = simple_audit(runs)
    summary["breadth"], missing = breadth_audit(entries, docs, probes)
    refs = set(entries) | {r["id"] for r in lines(DDL)} | {l[1] for l in levels}
    for cid, item in probes.items():
        require(set(item["refs"]) <= refs and item["label"] in (COMMON, NEW, CHANGE), cid)
    templates = json.loads(FUNCTIONS.read_text())
    for v, data in runs.items():
        require(
            all(sql == [data["functions"][name]["sql"]] for name, sql in templates.items()), "PREPARE inputs"
        )
        require(data["functions"]["ZZ_P2_NO_SUCH_FUNCTION"]["errno"] == 1305, v + " control")
        require(set(data["inventory"]["udf"]) == data["typed"].keys(), v + " UDF")
    tables = {
        "deep.tsv": [["case_id", BASE + " 原判据", TARGET + " 原判据", "复核"], *deep],
        "levels.tsv": [["factor_id", "level_id", "原计划绑定用例数", "独立补测"], *levels],
        "values.tsv": [["对照", "直接形式", "派生表", BASE, TARGET], *values],
        "gaps.tsv": [["branch_id", "原引用等级", "分支", "组合检查设计"], *missing],
    }
    return entries, docs, probes, runs, env, summary, tables
