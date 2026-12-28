"""Offline, read-only reconciliation of the 79 core topics against installed pages and evidence."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DOCS = ROOT / "docs/sql-8022"


def inside(parent, rel):
    path = (parent / rel).resolve()
    assert parent in path.parents and path.is_file(), rel
    return path


def table(path, key):
    rows = list(map(json.loads, path.read_text().splitlines()))
    data = {x[key]: x for x in rows}
    assert len(rows) == len(data), path
    return data


@lru_cache(None)
def steps(run):
    path = inside(ROOT / "sprint8022", run)
    assert ROOT / "sprint8022/work/evidence" in path.parents
    data = json.loads(path.read_text())["steps"]
    seq = {s["seq"]: s for s in data}
    assert len(seq) == len(data)
    return seq


def main():
    queue = table(HERE / "queue.jsonl", "batch")
    catalog = table(ROOT / "breadth-8022/data/catalog.jsonl", "id")
    index = table(DOCS / "index.jsonl", "id")
    assert {k for k,v in catalog.items() if v["kind"] == "statement"} == index.keys() and len(index) == 221
    planned = [i for b in queue.values() for i in b["topic_ids"]]
    assert len(planned) == len(set(planned)) == 79
    assert sum(x["branches"] for x in queue.values()) == 645
    total = Counter()
    levels = Counter()
    distinct = set()
    missing = []
    for name, batch in queue.items():
        ids = batch["topic_ids"]
        specs = {b["branch_id"]: b for i in ids for b in catalog[i]["branches"]}
        assert len(specs) == batch["branches"]
        if not any(index[i].get("core_review") for i in ids):
            missing.append(name)
            continue
        refs = [index[i]["core_review"] for i in ids]
        assert len({r["batch"] for r in refs}) == 1
        assert len({r["branches_path"] for r in refs}) == 1
        actual = refs[0]["batch"]
        dispatch = json.loads(inside(HERE, actual + "/dispatch.json").read_text())
        assert dispatch.get("base_batch", actual.split("R")[0]) == name, actual
        assert dispatch["review_status"].startswith("accepted"), actual
        for sid, ref in zip(ids, refs):
            page = inside(DOCS, index[sid]["path"]).read_text()
            assert index[sid]["target"] == "8.0.22" and ref["status"] == "document_checked"
            for key in ("topic_path", "branches_path", "review_path"):
                target = inside(ROOT, ref[key])
                assert ref[key] in page, (sid, key)
                if key == "topic_path":
                    assert sid in target.read_text(), sid
        items = table(inside(ROOT, refs[0]["branches_path"]), "branch_id")
        assert specs.keys() == items.keys(), actual
        for k, src in specs.items():
            row = items[k]
            assert row["citation"] == src["citation"], k
            levels[row["citation"]] += 1
            criteria = (src.get("claim_review") or {}).get("criteria_steps", [])
            assert row["criteria_steps"] == criteria, k
            for ref in criteria:
                run, n = ref["run"], ref["seq"]
                step = steps(run)[n]
                checks = [key for key in ("rows", "errno") if step.get("expect_" + key) is not None]
                assert checks and all(step[field + "_ok"] is True for field in checks), (k, run, n)
                distinct.add((run, n))
                total["criterion_refs"] += 1
        total.update(topics=len(ids), branches=len(items))
        print(actual, len(ids), len(items))
    status = f"{total['topics']}/79", f"{total['branches']}/645"
    page = (DOCS / "README.md").read_text()
    assert all(count in page for count in status), status
    print(json.dumps(dict(totals=total, levels=levels, distinct_steps=len(distinct),
                          runs=steps.cache_info().currsize, pending_batches=missing), sort_keys=True))


if __name__ == "__main__":
    main()
