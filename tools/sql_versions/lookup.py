"""按端点查 SQL 因子。默认查 8.0.45 目录，--kind case 查独立补测。"""

import argparse
import csv
import json

from . import BASE, OUT, ROOT, TARGET, VERSIONS, lines
from .cases import CHANGE, NEW


def search(args):
    if args.summary:
        return json.loads((OUT / "summary.json").read_text())
    version = args.version
    rows = lines(OUT / (version + ".jsonl"))
    cases = {c["id"]: c for c in lines(OUT / "cases.jsonl")}
    delta = {f["factor_id"]: f for f in lines(OUT / "factors.jsonl")}
    if args.kind == "case":
        rows = [
            dict(c, kind="case", version=version)
            for c in cases.values()
            if version == TARGET
            or (c["label"] != NEW and any(s["expect"][BASE] is not None for s in c["steps"]))
        ]
    elif args.kind in ("inventory", "option"):
        file = "options.tsv" if args.kind == "option" else "inventory.tsv"
        with (OUT / file).open(encoding="utf8") as f:
            records = list(csv.reader(f, delimiter="\t"))[1:]
        if args.kind == "inventory":
            rows = [
                {
                    "id": k + "." + n,
                    "name": n,
                    "kind": "inventory",
                    "module": k,
                    "label": label,
                    "endpoints": {BASE: old, TARGET: new},
                }
                for k, n, old, new, label in records
                if (old if version == BASE else new) != "—"
            ]
        else:
            modules = {r["id"]: r["module"] for r in rows}
            rows = [
                {
                    "id": k,
                    "name": n,
                    "kind": "option",
                    "module": modules[k.split("#")[0]],
                    "label": label,
                    "note": note,
                    "probes": note.split() if note.startswith("pair.") else [],
                }
                for k, n, label, note in records
                if version == TARGET or label != NEW
            ]
    items = []
    term = " ".join(args.name).casefold()
    for row in rows:
        if args.kind and row["kind"] != args.kind:
            continue
        if args.module and row["module"].casefold() != args.module.casefold():
            continue
        if (args.new and not row["label"].startswith(NEW)) or (args.changed and row["label"] != CHANGE):
            continue
        fields = [
            row["name"],
            row["id"],
            row.get("source_id") or "",
            *row.get("aliases", []),
            *row.get("refs", []),
        ]
        if row["id"] in delta:
            factor = delta[row["id"]]
            fields.extend(level["value"] for level in factor["levels"])
            fields.extend(level["level_id"] for level in factor["levels"])
            fields.append(factor["applicable_when"])
        if args.search:
            fields += [row.get("focus", ""), row.get("note", ""), *(s["sql"] for s in row.get("steps", []))]
        if term and not any((term in s.casefold() if args.search else term == s.casefold()) for s in fields):
            continue
        if args.full:
            if row["id"] in delta:
                row["definition"] = delta[row["id"]]
            elif row["kind"] == "factor":
                catalog = json.loads((ROOT / row["path"]).read_text())
                row["baseline_definition"] = next(
                    f for f in catalog["factors"] if f["factor_id"] == row["id"]
                )
            if "probes" in row:
                row["paired_cases"] = [cases[k] for k in row["probes"]]
        else:
            row = {k: v for k, v in row.items() if k not in ("prepare", "steps", "aliases", "simple_cases")}
        items.append(row)
    return {
        "version": version,
        "count": len(items),
        "items": items,
        "scope": "新增相对 8.0.22。基线分支等级仅适用于原构建。双端判据中 null 表示该步未执行。",
    }


def main(argv):
    p = argparse.ArgumentParser(prog="lookup.py versions", description=__doc__)
    p.add_argument("name", nargs="*", help="名称、ID 或原始引用")
    p.add_argument("--version", choices=VERSIONS, default=TARGET)
    p.add_argument(
        "--kind",
        choices=(
            "statement",
            "type",
            "function",
            "loadable",
            "syntax_alias",
            "operator",
            "collation",
            "charset",
            "factor",
            "case",
            "option",
            "inventory",
        ),
    )
    p.add_argument("--module", help="例如 DDL、DML、DQL、事务与锁")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--new", action="store_true", help="只查 8.0.45 新增")
    group.add_argument("--changed", action="store_true", help="只查变化")
    group.add_argument("--summary", action="store_true", help="两端覆盖与复跑统计")
    p.add_argument("--full", action="store_true", help="附 SQL、判据、回归 ID 或深度因子原定义")
    p.add_argument("--search", action="store_true", help="子串检索，含补测 SQL")
    args = p.parse_args(argv)
    if args.new and args.version == BASE:
        p.error("--new 只适用于 8.0.45")
    print(json.dumps(search(args), ensure_ascii=False, indent=2))
    return 0
