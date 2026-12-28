"""Read existing 8.0.22 evidence only. Default mode checks the saved audit."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MODULES = ("DDL", "DML", "DQL")


def records(path):
    return list(map(json.loads, (ROOT / path).read_text(encoding="utf8").splitlines()))


@lru_cache(None)
def indexed(path, key="id"):
    rows = records(path)
    result = {x[key]: x for x in rows}
    assert len(rows) == len(result), path
    return result


def read_runs():
    steps = {}
    for path in sorted((ROOT / "sprint8022/work/evidence").rglob("*.json")):
        run = str(path.relative_to(ROOT / "sprint8022"))
        for step in json.loads(path.read_text(encoding="utf8")).get("steps", []):
            ref = (run, step["seq"])
            assert ref not in steps, ref
            steps[ref] = step
    return steps


def pointers(refs):
    return [f"{run}#{n}" for run, n in sorted(refs)]


def check_branch(b, reviewed, steps):
    key = b["branch_id"]
    level = b["citation"]
    claim = b.get("claim_review") or {}
    assert reviewed["citation"] == level and reviewed["criteria_steps"] == claim.get("criteria_steps", []), key
    assert "next_check" in reviewed and reviewed["gap"], key
    refs = {(e["run"], n) for e in b["evidence"] for n in e["seq"]}
    criteria = {(e["run"], e["seq"]) for e in reviewed["criteria_steps"]}
    assert refs <= steps.keys() and criteria <= refs, key
    for ref in criteria:
        step = steps[ref]
        fields = [f for f in ("rows", "errno") if step.get("expect_" + f) is not None]
        assert fields and all(step.get(f + "_ok") is True for f in fields), ref
    kind = level
    if level == "behavior":
        assert criteria and not claim.get("invalidated"), key
        if any(steps[p].get("expect_rows") is not None for p in criteria):
            kind = "rows"
        elif all(steps[p].get("expect_errno") == 0 for p in criteria):
            kind = "ok"
        else:
            kind = "error"
    adjacent = {p for p in refs - criteria if steps[p].get("expect_rows") is not None and steps[p].get("rows_ok") is True}
    immediate = {(run, n+1) for run, n in criteria
                 if kind == "ok" and (run, n+1) in adjacent
                 and steps[run,n].get("conn") and steps[run,n]["conn"] == steps[run,n+1].get("conn")
                 and re.match(r"\s*(SELECT|SHOW)\b", steps[run,n+1].get("sql") or "", re.I)}
    result = dict(branch_id=key, citation=level, bucket=kind, criteria=pointers(criteria),
                  invalidated=claim.get("invalidated"), referenced_steps=len(refs),
                  extra_rows_to_review=pointers(adjacent) if kind in ("ok", "error") else [],
                  immediate_read_candidates=pointers(immediate),
                  gap=reviewed["gap"], next_check=reviewed["next_check"])
    return result, refs, criteria


def scan(sources):
    """Literal SQL spellings only. No inference from absence or from an unbound hit."""
    terms = ['use_invisible_indexes', 'derived_condition_pushdown', 'prefer_ordering_index',
             'IN BOOLEAN MODE', 'WITH QUERY EXPANSION', 'MEMBER OF', 'JSON_CONTAINS',
             'JSON_OVERLAPS', 'JSON_SET', 'JSON_REPLACE', 'JSON_REMOVE', 'JSON_TABLE',
             'FOR ORDINALITY', 'NESTED PATH', 'PARTITION BY KEY', 'GROUP_CONCAT',
             'PERCENT_RANK', 'CUME_DIST', 'LAST_VALUE', 'IS UNKNOWN', 'NOT BETWEEN',
             'IS NOT TRUE', 'IS NOT FALSE', 'SKIP LOCKED', 'ST_Within', 'MBRContains']
    lines = ["写法\t主题正文数\t主动作分支数\t后续设计分支数\t三类引用步骤数\t三类behavior判据步骤数\tR6全库SQL步骤数\tR6样例位置"]
    for term in terms:
        regex = re.compile(r"(?<![A-Za-z0-9_])" + r"\s+".join(term.split()) + r"(?![A-Za-z0-9_])", re.I)
        found = [[k for k, text in data.items() if regex.search(text)] for data in sources]
        lines.append("\t".join([term, *(str(len(f)) for f in found), ", ".join(pointers(found[-1])[:3])]))
    return "\n".join(lines) + "\n"


def audit():
    docs = indexed("docs/sql-8022/index.jsonl")
    catalog = indexed("breadth-8022/data/catalog.jsonl")
    steps = read_runs()
    topics = [i for m in MODULES for i in docs.values() if i["module"] == m]
    assert {i["id"] for i in topics} == {k for k, d in catalog.items() if d["kind"] == "statement" and d["category"] in ("DDL", "DML")}
    counts = defaultdict(Counter)
    branches, texts, actions, designs = [], {}, {}, {}
    used, bound, nodes = set(), set(), set()
    table = ["模块\t主题\t分支\t有行预期\t仅成功码\t含错误无行预期\t观察\t候选\t受限\t仅成功码中另有行判据可审\t其中下一步同连接回读\t概览状态\t核心批次\t核心路径\t分支路径"]
    for i in topics:
        sid, m, r = i["id"], i["module"], i["core_review"]
        item = catalog[sid]
        assert r["status"] == "document_checked" and i["target"] == item["target"] == "8.0.22"
        assert (ROOT / r["review_path"]).is_file()
        texts[sid] = "\n".join((ROOT / p).read_text(encoding="utf8") for p in ["docs/sql-8022/" + i["path"], r["topic_path"]])
        nodes.update(item["manual_nodes"])
        review = indexed(r["branches_path"], "branch_id")
        counter = Counter(topics=1, overview_checked=int(i["status"] == "document_checked"))
        for b in item["branches"]:
            key = b["branch_id"]
            assert key not in actions and key.split("#")[0] == sid
            row, refs, criteria = check_branch(b, review[key], steps)
            actions[key], designs[key] = str(b["action"]), str(row["next_check"])
            branches.append(dict(module=m, **row))
            used.update(refs)
            if b["citation"] == "behavior":
                bound.update(criteria)
            kind = row["bucket"]
            counter[kind] += 1
            counter["branches"] += 1
            if row["extra_rows_to_review"]:
                counter[kind + "_extra"] += 1
            counter["immediate"] += int(bool(row["immediate_read_candidates"]))
            counter["no_ref"] += int(not refs)
            counter["no_design"] += int(row["next_check"] is None)
            counter["invalidated"] += int(bool(row["invalidated"]))
        counts[m].update(counter)
        table.append("\t".join([m, i["name"], *(str(counter[k]) for k in "branches rows ok error observed candidate restricted ok_extra immediate".split()),
                              i["status"], r["batch"], r["topic_path"], r["branches_path"]]))
    exclusions = {s["section"] for s in records("sprint8022/output/excluded.jsonl")}
    sections = [s for s in records("breadth-8022/data/sections.jsonl") if s["section"].startswith(("15.1.", "15.2."))]
    unmatched = [s["section"] for s in sections if s["node"] not in nodes and s["section"] not in exclusions]
    sql = {p: s["sql"] for p, s in steps.items() if s.get("sql")}
    print("sections", len(sections), "excluded", len([s for s in sections if s["section"] in exclusions]), "unmatched", unmatched)
    print("steps", len(steps), "SQL", len(sql), "referenced", len(used), "behavior", len(bound))
    for m, c in counts.items():
        print(m, dict(c))
    print("behavior expectation fields", sorted({k for p in bound for k, v in steps[p].items() if k.startswith("expect_") and v is not None}))
    assert not unmatched and len(topics) == 89 and len(branches) == 709
    queue = ["模块\t分支\t历史文件\t成功步骤\t回读步骤\t回读类型\t预期行数"]
    for row in branches:
        for pointer in row["immediate_read_candidates"]:
            run, seq = pointer.rsplit("#", 1)
            n = int(seq)
            step = steps[run, n]
            verb = step["sql"].split()[0].upper()
            queue.append("\t".join([row["module"], row["branch_id"], "sprint8022/" + run, str(n - 1),
                                    seq, verb, str(len(step["expect_rows"]))]))
    return {"review.tsv": "\n".join(queue) + "\n",
            "topics.tsv": "\n".join(table) + "\n",
            "branches.jsonl": "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in branches),
            "terms.tsv": scan([texts, actions, designs, {p: sql.get(p, "") for p in used}, {p: sql.get(p, "") for p in bound}, sql])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="refresh only the four generated audit files")
    args = parser.parse_args()
    for name, data in audit().items():
        if args.write:
            (HERE / name).write_text(data, encoding="utf8")
        elif (HERE / name).read_text(encoding="utf8") != data:
            raise SystemExit("snapshot differs: " + name)
    print("wrote snapshot" if args.write else "PASS")
