"""Validate an immutable core delivery against the local catalog. Never run its code."""
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from functools import lru_cache
from collections import Counter
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_lines(path, key):
    items = {}
    for i, line in enumerate(path.read_text(encoding="utf8").splitlines(), 1):
        value = json.loads(line)
        ident = value[key]
        require(ident and ident not in items, f"{path.name}:{i} duplicate/empty {ident}")
        items[ident] = value
    return items


def reconcile(actual, expected, label):
    require(set(actual) == set(expected),
            f"{label} missing={sorted(set(expected)-set(actual))} extra={sorted(set(actual)-set(expected))}")


@lru_cache(None)
def run_steps(run):
    source = ROOT / "sprint8022" / run
    require((ROOT / "sprint8022/work/evidence") in source.resolve().parents, "invalid evidence path")
    steps = json.loads(source.read_text(encoding="utf8"))["steps"]
    result = {s["seq"]: s for s in steps}
    require(len(result) == len(steps), f"{run} duplicate step")
    return result


def evidence_summary(expected):
    counts = Counter()
    for k, b in expected.items():
        for e in b["evidence"]:
            for seq in e["seq"]:
                require(seq in run_steps(e["run"]), f"{k} missing evidence #{seq}")
        counts[b["citation"]] += 1
        if b["citation"] != "behavior":
            continue
        bound = [run_steps(q["run"])[q["seq"]] for q in b["claim_review"]["criteria_steps"]]
        require(bound, f"{k} missing criteria")
        for s in bound:
            keys = [field for field in ("errno", "rows") if s.get("expect_" + field) is not None]
            require(keys and all(s.get(field + "_ok") is True for field in keys),
                    f"{k} invalid criterion #{s['seq']}")
        if any(s.get("expect_rows") is not None for s in bound):
            counts["with_rows"] += 1
        elif all(s["expect_errno"] == 0 for s in bound):
            counts["success_only"] += 1
        else:
            counts["error_no_rows"] += 1
    return dict(counts)


def validate(batch, work, baseline=False):
    require(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", batch), "invalid batch")
    dispatch = json.loads((HERE / batch / "dispatch.json").read_text(encoding="utf8"))
    require(dispatch["batch"] == batch and dispatch["marker"], "batch/marker mismatch")
    base = dispatch.get("base_batch", re.sub(r"R[0-9]+$", "", batch))
    with (HERE.parent / "core-20261221/topics.csv").open(encoding="utf8") as f:
        ids = {r["ID"] for r in csv.DictReader(f) if r["建议批次"] == base}
    if not ids:
        ids = set(dispatch.get("topic_ids", []))
    require(ids, f"{base} has no topics")
    catalog = load_lines(ROOT / "breadth-8022/data/catalog.jsonl", "id")
    expected = {b["branch_id"]: b for k in ids for b in catalog[k]["branches"]}
    summary = evidence_summary(expected)
    if baseline:
        print(json.dumps(dict(batch=batch, topics=len(ids), branches=len(expected),
                              status="baseline_only", evidence=summary), ensure_ascii=False))
        return []
    directory = work / batch.lower()
    handoff = work / "handoff" / (batch.lower() + ".md")
    require(not directory.is_symlink() and not handoff.is_symlink(), "symlinked delivery")
    require(directory.is_dir() and handoff.is_file(), f"pending delivery or handoff for {batch}")
    require(dispatch["marker"] in handoff.read_text(encoding="utf8"), "handoff marker missing")
    files = [handoff]
    for path in sorted(directory.rglob("*")):
        require(not path.is_symlink(), f"symlink: {path}")
        if path.is_file() and path.name != ".DS_Store":
            require(path.suffix in (".md", ".jsonl") and path.stat().st_size, f"unexpected/empty {path}")
            files.append(path)
    require((directory / "README.md").is_file(), "missing README")
    topics = load_lines(directory / "index.jsonl", "id")
    branches = load_lines(directory / "branches.jsonl", "branch_id")
    reconcile(topics, ids, "topics")
    sections = load_lines(ROOT / "breadth-8022/data/sections.jsonl", "node")
    reconcile(branches, expected, "branches")
    paths = set()
    for k, r in topics.items():
        require(r["version"] == "8.0.22" and r["name"] == catalog[k]["name"], f"{k} version/name")
        require(r["category"] and isinstance(r["aliases"], list) and isinstance(r["gaps"], list),
                f"{k} category/aliases/gaps")
        require(r["risk"] in ("高", "中", "低") and r["status"] in ("document_draft", "document_checked"),
                f"{k} risk/status")
        require(isinstance(r["nodes"], list) and r["nodes"] and
                {n: sections[n]["section"] for n in r["nodes"]} == r["sections"], f"{k} sections")
        p = (directory / r["path"]).resolve()
        require(directory.resolve() in p.parents and p.suffix == ".md" and p not in paths
                and k in p.read_text(encoding="utf8"), f"{k} topic path or ID")
        paths.add(p)
    for k, r in branches.items():
        old = expected[k]
        require(r["citation"] == old["citation"], f"{k} citation drift")
        ref = (old.get("claim_review") or {}).get("criteria_steps", [])
        require(r["criteria_steps"] == ref, f"{k} criteria drift")
        for field in ("scope", "gap", "next_check"):
            require(isinstance(r[field], str) and r[field].strip(), f"{k} empty {field}")
    links = 0
    for path in files:
        if path.suffix != ".md":
            continue
        for raw in re.findall(r'\]\(([^)\n]+)\)', path.read_text(encoding="utf8")):
            url = urlsplit(raw.strip("<>"))
            if url.scheme in ("http", "https"):
                continue
            require(not url.scheme and not url.netloc, f"unexpected URL in {path}")
            target = (path.parent / unquote(url.path)).resolve() if url.path else path.resolve()
            require(ROOT in target.parents and target.exists(), f"{path.name} broken link {raw}")
            links += 1
    print(json.dumps(dict(batch=batch, topics=len(topics), branches=len(branches), links=links,
                          status="structure_only", files=len(files), evidence=summary), ensure_ascii=False))
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--sha256", action="store_true", help="print manifest to stdout, summary to stderr")
    output.add_argument("--baseline", action="store_true", help="inspect source evidence before delivery")
    args = parser.parse_args()
    try:
        from contextlib import redirect_stdout
        with redirect_stdout(sys.stderr if args.sha256 else sys.stdout):
            files = validate(args.batch, ROOT / "breadth-work", args.baseline)
        if args.sha256:
            for p in files:
                print(hashlib.sha256(p.read_bytes()).hexdigest(), " " + str(p.relative_to(ROOT)))
    except (OSError, KeyError, ValueError, TypeError, AttributeError) as exc:
        sys.exit(f"{args.batch}: {exc}")
