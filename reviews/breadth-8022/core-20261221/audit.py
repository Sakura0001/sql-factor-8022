"""只读统计 MySQL 8.0.22 分支和它们实际绑定的判据。CSV 输出到标准输出。"""
import csv
import json
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DOC = ROOT / "docs/sql-8022"


def read(path):
    return [json.loads(s) for s in (ROOT / path).read_text(encoding="utf8").splitlines()]


DQL = {r["id"] for r in read("breadth-work/w02c/index.jsonl") if r["kind"] == "topic"}
BATCHES = {
    "D01a": "CREATE-TABLE ALTER-TABLE CREATE-INDEX DROP-INDEX GENERATED-COLUMN CHECK AUTO-INCREMENT",
    "D01b": "FOREIGN-KEY ALTER-TABLE-PARTITION CREATE-VIEW ALTER-VIEW DROP-VIEW CREATE-TRIGGER DROP-TRIGGER",
    "D01c": "CREATE-DATABASE ALTER-DATABASE DROP-DATABASE CREATE-TEMPORARY-TABLE CREATE-TABLE-LIKE CREATE-TABLE-SELECT DROP-TABLE RENAME-TABLE TRUNCATE-TABLE ATOMIC-DDL",
    "D02a": "INSERT INSERT-IGNORE INSERT-SET INSERT-SELECT INSERT-ON-DUPLICATE-KEY-UPDATE REPLACE",
    "D02b": "UPDATE UPDATE-MULTI-TABLE DELETE DELETE-MULTI-TABLE LOAD-DATA",
    "D03a": "SELECT SELECT-WHERE JOIN SELECT-GROUP-BY SELECT-WINDOW SELECT-ORDER-BY-LIMIT SELECT-LOCKING-READ",
    "D03b": "SUBQUERIES SCALAR-SUBQUERY ROW-SUBQUERY IN-SUBQUERY QUANTIFIED-SUBQUERY EXISTS-SUBQUERY CORRELATED-SUBQUERY DERIVED-TABLE LATERAL-DERIVED-TABLE WITH WITH-RECURSIVE UNION",
    "D03c": "SELECT-INTO DUAL PARENTHESIZED-QUERY-EXPRESSIONS SET-OPERATIONS TABLE VALUES",
    "M1": "START-TRANSACTION SET-TRANSACTION COMMIT ROLLBACK SAVEPOINT ROLLBACK-TO-SAVEPOINT RELEASE-SAVEPOINT LOCK-TABLES UNLOCK-TABLES",
    "M2": "SET SET-NAMES SHOW-CREATE-TABLE SHOW-INDEX SHOW-WARNINGS SHOW-ERRORS EXPLAIN PREPARE EXECUTE DEALLOCATE-PREPARE",
}
QUEUE = {k: batch for batch, keys in BATCHES.items() for k in keys.split()}


@lru_cache(None)
def steps(run):
    data = json.loads((ROOT / "sprint8022" / run).read_text(encoding="utf8"))
    rows = {s["seq"]: s for s in data["steps"]}
    if len(rows) != len(data["steps"]):
        raise ValueError(run)
    return rows


def check_criterion(branch_id, ref):
    step = steps(ref["run"])[ref["seq"]]
    expected = [k for k in ("errno", "rows") if step.get("expect_" + k) is not None]
    if not expected or not all(step.get(k + "_ok") is True for k in expected):
        raise ValueError((branch_id, ref))
    return step


def classify(branch):
    cited = [steps(e["run"])[seq] for e in branch["evidence"] for seq in e["seq"]]
    if branch["citation"] != "behavior":
        if not cited:
            return "无引用"
        if branch["citation"] == "observed" and not any(
            s.get("expect_rows") is not None or s.get("expect_errno") is not None for s in cited
        ):
            return "观察无显式预期"
        return ""
    bound = [check_criterion(branch["branch_id"], q)
             for q in branch["claim_review"]["criteria_steps"]]
    if not bound:
        raise ValueError(branch["branch_id"])
    if any(s.get("expect_rows") is not None for s in bound):
        return "含预期行"
    return "仅成功码" if all(s["expect_errno"] == 0 for s in bound) else "含错误码无预期行"


def main():
    catalog = [r for r in read("breadth-8022/data/catalog.jsonl") if r["kind"] == "statement"]
    index = read(DOC / "index.jsonl")
    pages = {i["id"]: i for i in index}
    tasks = [t["entry_id"] for t in read("reviews/breadth-8022/tasks.jsonl") if t["batch"] == "W02"]
    if (Counter(tasks) != Counter(r["id"] for r in catalog) or len(set(tasks)) != len(tasks)
            or Counter(tasks) != Counter(i["id"] for i in index)
            or DQL != {i["id"] for i in index if i.get("query_pair")}):
        raise ValueError("任务、卡片、阅读索引或查询主题集合不一致")
    rows = []
    totals = defaultdict(Counter)
    flags = Counter()
    for r in catalog:
        sid = r["id"]
        page = pages[sid]
        if not (DOC / page["path"]).is_file() or r["target"] != "8.0.22":
            raise ValueError(sid)
        mod = "DQL" if sid in DQL else r["category"]
        counts = Counter(b["citation"] for b in r["branches"])
        labels = sum("实测" in opt["range"] for opt in r["options"])
        flags["选项含实测"] += labels
        flags["含该措辞且无behavior的主题"] += int(labels > 0 and not counts["behavior"])
        batch = QUEUE.get(sid.split("-", 1)[1], "后置")
        if mod not in ("DDL", "DML", "DQL"):
            if batch not in ("M1", "M2"):
                continue
            mod = batch
        buckets = defaultdict(list)
        for b in r["branches"]:
            buckets[classify(b)].append(b["branch_id"].split("#")[-1])
        numbers = {"分支": len(r["branches"]), **{k: counts[k] for k in
                   ("behavior", "observed", "pending", "candidate", "restricted")},
                   **{k: len(buckets[k]) for k in
                      ("含预期行", "仅成功码", "含错误码无预期行", "观察无显式预期", "无引用")}}
        totals[mod].update(主题=1, **numbers)
        rows.append({"建议批次": batch, "模块": mod, "ID": sid, "主题": r["name"], **numbers,
                     "仅成功码分支": " ".join(buckets["仅成功码"]),
                     "观察无显式预期分支": " ".join(buckets["观察无显式预期"]),
                     "阅读页": "docs/sql-8022/" + page["path"]})
    print(len(index), dict(flags), file=sys.stderr)
    for mod, result in totals.items():
        print(mod, dict(result), file=sys.stderr)
    out = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys(), lineterminator="\n")
    out.writeheader()
    out.writerows(sorted(rows, key=lambda r: (r["建议批次"], r["ID"])))


if __name__ == "__main__":
    main()
