"""Rebuild or check the offline views without connecting to a server."""

import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from . import BASE, DDL, OUT, ROOT, SIMPLE, TARGET, VERSIONS, lines
from .audit import keyed, reconcile, require
from .cases import CHANGE, COMMON, NEW
from .factors import factors

EXCLUDED = {
    "EXCEPT": ("15.2-EXCEPT", "DQL"),
    "INTERSECT": ("15.2-INTERSECT", "DQL"),
    "CHANGE REPLICATION SOURCE TO": ("15.4-CHANGE-REPLICATION-SOURCE-TO", "复制"),
    "INVISIBLE COLUMNS": ("15.1-INVISIBLE-COLUMNS", "DDL"),
    "GENERATED INVISIBLE PRIMARY KEYS": ("15.1-GENERATED-INVISIBLE-PRIMARY-KEYS", "DDL"),
}
MODULES = {
    "function": "函数",
    "loadable": "可加载函数",
    "syntax_alias": "词法别名",
    "operator": "运算符",
    "type": "类型",
    "charset": "字符集",
    "collation": "排序规则",
}
NDB = {
    "15.1-ALTER-TABLE#ndb-copy-check": "NDB 表 COPY 期间与并发写对照，核拒绝、提交行和索引。",
    "15.1-CREATE-TABLE#ndb-blob-inline": "NDB 建表时设 BLOB_INLINE_SIZE，核建表定义和跨边界读写。",
    "15.1-ALTER-TABLE#ndb-blob-inline": "NDB 已有 BLOB 数据，修改内联长度后核原值和新增值。",
}


def inventory(a, b):
    rows = [["类别", "名称", BASE, TARGET, "标注"]]
    for field in ("variables", "status", "tables", "keywords", "optimizer", "help"):

        def values(snap, field=field):
            vals = snap["inventory"][field]
            if isinstance(vals, dict):
                return {k: str(v) for k, v in vals.items()}
            return dict.fromkeys(vals, "有")

        old, new = values(a), values(b)
        for name in sorted(old.keys() | new.keys()):
            if old.get(name) == new.get(name):
                continue
            label = "仅旧端库存" if name not in new else NEW + "（库存）" if name not in old else CHANGE
            rows.append([field, name, old.get(name, "—"), new.get(name, "—"), label])
    return rows


def catalog(entries, docs, probes, a, b):
    """Normalize names per endpoint, linking back to the unchanged source IDs."""
    links, simple = defaultdict(list), defaultdict(list)
    for c in probes.values():
        for ref in c["refs"]:
            links[ref].append(c["id"])
    original = lines(SIMPLE)
    for c in original:
        for ref in c["topic_ids"]:
            simple[ref].append(c["case_id"])
    origin = {
        e["name"]: e["id"]
        for e in entries.values()
        if e["kind"] in ("function", "loadable", "syntax_alias", "unresolved")
    }
    oldcols = {r[0]: r[1] for r in a["inventory"]["collations"]}
    function_rows = [["名称", "类别", "标注", BASE + " PREPARE", TARGET + " PREPARE", "复核 SQL", "原 ID"]]
    out = {}
    for version, data in zip(VERSIONS, (a, b)):
        rows = []

        def add(key, name, kind, source, label, proof, *, version=version, rows=rows, **kwargs):
            row = dict(
                id=key,
                name=name,
                kind=kind,
                version=version,
                label=label,
                source_id=source,
                verification=proof,
                probes=[
                    cid
                    for cid in links.get(source or key, [])
                    if version == TARGET or probes[cid]["label"] != NEW
                ],
                **kwargs,
            )
            if "module" not in row:
                row["module"] = MODULES[kind]
            if source and entries[source]["aliases"]:
                row["aliases"] = entries[source]["aliases"]
            if source in simple:
                ids = simple[source]
                if version == TARGET and "reg-rare-engine" in ids:
                    ids = [s for s in ids if s != "reg-rare-engine"]
                    if "pair.keyring" not in row["probes"]:
                        row["probes"].append("pair.keyring")
                row["simple_cases"] = ids
            rows.append(row)

        for key, e in entries.items():
            kind, name = e["kind"], e["name"]
            if kind in ("statement", "type"):
                counts = {k: len(e[k]) for k in ("branches", "options", "axes", "variants", "factors")}
                module = docs[key]["module"] if kind == "statement" else MODULES[kind]
                add(
                    key,
                    name,
                    kind,
                    key,
                    "基线目录",
                    "仅按关联用例引用",
                    module=module,
                    baseline_counts=counts,
                )
            elif kind == "excluded" and version == TARGET:
                new_id, module = EXCLUDED[name]
                add(new_id, name, "statement", key, NEW, "见双端用例", module=module)
            elif kind == "operator":
                add(key, name, kind, key, COMMON, "代表输入已执行")
        for name, result in sorted(data["functions"].items()):
            if name == "ZZ_P2_NO_SUCH_FUNCTION":
                continue
            source = origin.get(name)
            section = "functions"
            if name in data["typed"]:
                kind, section = "loadable", "typed"
            elif name in data["plugin"]:
                kind, section = "loadable", "plugin"
            elif result["errno"] == 1305:
                require(version == BASE, name)
                continue
            else:
                kind = "syntax_alias" if source and entries[source]["kind"] == "syntax_alias" else "function"
                require(result["errno"] == 0, name)
            rec = data[section][name]
            old = a[section].get(name)
            label = NEW if not old or old["errno"] == 1305 else COMMON
            key = ("fn" if kind == "function" else kind) + "." + name
            proof = "PREPARE 通过" if not rec["errno"] else "已注册，PREPARE 返回 " + str(rec["errno"])
            add(key, name, kind, source, label, proof, prepare=rec, environment=section)
            if version == TARGET:
                function_rows.append(
                    [
                        name,
                        section,
                        label,
                        old["errno"] if old else "未注册",
                        rec["errno"],
                        rec["sql"],
                        source or "—",
                    ]
                )
        for name in sorted({r[2] for r in data["inventory"]["collations"]}):
            key = "charset." + name
            source = "charset.utf8" if name == "utf8mb3" else key
            add(key, name, "charset", source, CHANGE if key != source else COMMON, "库存实测")
        for num, name, cs, default, sortlen, pad in data["inventory"]["collations"]:
            source = "collation." + oldcols[num] if num in oldcols else None
            label = NEW if not source else CHANGE if oldcols[num] != name else COMMON
            key = "collation." + name
            add(key, name, "collation", source, label, "库存实测", number=num, charset=cs, pad=pad)
            if not source:
                rows[-1]["probes"] = ["pair." + name]
        for path in sorted((ROOT / "catalog/8022").glob("*.json")):
            for f in json.loads(path.read_text())["factors"]:
                lid = [l["level_id"] for l in f["levels"] + f.get("generated_levels", [])]
                rows.append(
                    {
                        "id": f["factor_id"],
                        "name": f["name"],
                        "kind": "factor",
                        "module": path.stem,
                        "version": version,
                        "label": "基线计划",
                        "verification": "见逐例复跑判定",
                        "path": str(path.relative_to(ROOT)),
                        "levels": len(lid),
                        "probes": [cid for l in lid for cid in links[l]],
                    }
                )
        require(all(not r.get("source_id") or r["source_id"] in entries for r in rows), "Orphan source")
        require(all(pid in probes for r in rows for pid in r["probes"]), "Orphan probe")
        out[version] = keyed(rows)
        by_source = {r["source_id"]: r for r in rows if r.get("source_id")}
        for case in original:
            for ref in case["topic_ids"]:
                if version == TARGET and case["case_id"] == "reg-rare-engine":
                    require("pair.keyring" in by_source[ref]["probes"], ref)
                else:
                    require(case["case_id"] in by_source[ref]["simple_cases"], ref)
    require(set(entries) == {r.get("source_id") for r in out[TARGET].values()} - {None}, "Unmapped baseline")
    return out, function_rows


# The baseline contains mixed-version options. Preserve their original ordinals.
OPTION_REFS = {
    "13-CHAR": "pair.CHARASCII pair.CHARUNICODE",
    "13-VARCHAR": "pair.VARCHARASCII pair.VARCHARUNICODE",
    "15.1-ALTER-INSTANCE": "pair.keyring",
    "15.1-ALTER-TABLE:4": "pair.visibility",
    "15.1-ALTER-TABLE:18": "pair.autoextend-change",
    "15.1-ALTER-TABLESPACE": "pair.autoextend-alter",
    "15.1-CREATE-FUNCTION-LOADABLE": "pair.if-udf",
    "15.1-CREATE-PROCEDURE": "pair.if-procedure",
    "15.1-CREATE-FUNCTION-STORED": "pair.if-function",
    "15.1-CREATE-TRIGGER": "pair.if-trigger",
    "15.1-CREATE-TABLE": "pair.autoextend-table",
    "15.1-CREATE-TABLESPACE": "pair.autoextend-create",
    "15.2-CORRELATED-SUBQUERY": "pair.correlated",
    "15.4-CHANGE-MASTER-TO": "pair.source pair.gtid",
    "15.7-ANALYZE-TABLE": "pair.histogram",
    "15.7-INSTALL-COMPONENT": "pair.component",
    "15.7-RESET-PERSIST": "pair.reset",
    "15.8-EXPLAIN": "pair.explain",
}
OTHER_OPTIONS = {
    "15.2-VALUES": (COMMON, "见 values.tsv，直接排序与派生表差异仍在"),
    "15.4-PURGE-BINARY-LOGS": (CHANGE, "备份锁期间禁止清理日志。临时实例未启用 binlog，待验"),
    "15.4-START-REPLICA": (NEW, "skip_slave_start 变量，见 inventory.tsv。未启动复制"),
    "15.4-STOP-REPLICA": (NEW, "rpl_stop_replica_timeout 变量，见 inventory.tsv。未验证停止过程"),
    "15.4-STOP-GROUP-REPLICATION": (CHANGE, "组件超时默认值调整，待验"),
    "15.7-ALTER-USER": (NEW, "多因素注册，账户管理范围外，未执行"),
    "15.7-CREATE-USER": (NEW, "多因素认证，账户管理范围外，未执行"),
    "15.7-REVOKE": (NEW, "IF EXISTS / IGNORE UNKNOWN USER，权限管理范围外，未执行"),
}


def options(entries, probes):
    rows = [["基线 ID", "因子", "标注", "双端用例或边界"]]
    for key, e in entries.items():
        for i, o in enumerate(e.get("options", []), 1):
            if not re.search(r"8\.0\.(?:2[3-9]|3\d|4[0-5])\b", str(o)):
                continue
            if key in OTHER_OPTIONS:
                label, note = OTHER_OPTIONS[key]
            else:
                note = OPTION_REFS.get(f"{key}:{i}") or OPTION_REFS[key]
                label = " / ".join(sorted({probes[p]["label"] for p in note.split()}))
            name = {
                "pair.autoextend-change": "表选项中的 AUTOEXTEND_SIZE",
                "pair.autoextend-table": "表选项中的 AUTOEXTEND_SIZE",
                "pair.correlated": "相关标量子查询转换（开关两版已有）",
                "pair.source pair.gtid": "新来源语法和 GTID_ONLY",
            }.get(note, o["item"])
            rows.append([f"{key}#O{i}", name, label, note])
    for d in lines(DDL):
        if d["status"] == "version_excluded":
            key = d["id"]
            ids = [c["id"] for c in probes.values() if key in c["refs"]]
            note = " ".join(ids) if ids else "仅文档，未执行。" + NDB[key]
            rows.append(
                [
                    key,
                    re.sub(
                        r"（8\.0\.23 起实际效果）| 8\.0\.30\+", "", d["name"].replace("NDB/InnoDB", "InnoDB")
                    ),
                    NEW,
                    note,
                ]
            )
    return rows


def md(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def report(probes, catalog, delta):
    buf = [
        "# 8.0.45 相对 8.0.22 的 SQL 测试因子",
        "",
        "新增按两个端点比较。多行可对应同一能力。负例只证明拒绝阶段，单端检查已写明范围。",
        "按用例 ID 在 [逐步 SQL](cases.jsonl) 读取两个版本各自的判据。另见 [原选项映射](options.tsv)、[函数清单](functions.tsv) 和 [环境库存差异](inventory.tsv)。",
        "",
    ]
    buf += [
        "## 按因子选取值",
        "",
        "每行对应 [因子表](factors.jsonl) 的一个 ID。可执行取值用 case_id 关联下方用例。",
        "",
        "| 标注 | 模块 | 因子 ID | 因子 | 取值数 | 测试范围 | 证据 |",
        "|---|---|---|---|---:|---|---|",
    ]
    for row in sorted(delta.values(), key=lambda r: (r["label"] != NEW, r["module"])):
        buf.append(
            f"| {row['label']} | {row['module']} | `{row['factor_id']}` | {row['name']} | {len(row['levels'])} | {row['applicable_when']} | {row['verification']} |"
        )
    buf.append("")
    for label in (NEW, CHANGE, COMMON):
        items = [c for c in probes.values() if c["label"] == label]
        buf.extend(
            [f"## {label} · {len(items)} 组", "", "| 模块 | 用例 | 因子 | 对照和判据 |", "|---|---|---|---|"]
        )
        for c in sorted(items, key=lambda c: c["module"]):
            buf.append(
                f"| {c['module']} | {md(c['id'])} | [{md(c['name'])}]({c['source']}) | {md(c['condition'] + '。' if c['condition'] else '')}{md(c['focus'])} |"
            )
        buf.append("")
    buf += [
        "## 8.0.45 新增的可加载函数名",
        "",
        "只做注册检查和预编译。复核 SQL 见 [函数清单](functions.tsv)。",
        "",
    ]
    for r in catalog[TARGET].values():
        if r["kind"] == "loadable" and r["label"] == NEW:
            context = "加载组复制插件" if r["environment"] == "plugin" else "默认实例"
            buf.append(f"- {context} · `{r['name']}`")
    return "\n".join(buf) + "\n"


def render(folder):
    entries, docs, probes, runs, env, summary, tables = reconcile(folder)
    a, b = [runs[v] for v in VERSIONS]
    catalogs, tables["functions.tsv"] = catalog(entries, docs, probes, a, b)
    delta = keyed(list(factors(probes, catalogs[TARGET], NDB)), "factor_id")
    summary["factor_delta"] = dict(Counter(f["label"] for f in delta.values()))
    for fid, f in delta.items():
        require(fid not in catalogs[TARGET], fid)
        catalogs[TARGET][fid] = {
            "id": fid,
            "kind": "factor",
            "version": TARGET,
            "name": f["name"],
            "module": f["module"],
            "label": f["label"],
            "verification": f["verification"],
            "levels": len(f["levels"]),
            "probes": [l["case_id"] for l in f["levels"] if "case_id" in l],
        }
    tables["inventory.tsv"] = inventory(a, b)
    tables["options.tsv"] = options(entries, probes)
    summary["catalog"] = {v: dict(Counter(r["kind"] for r in rows.values())) for v, rows in catalogs.items()}
    summary["inventory_delta"] = dict(Counter(row[0] for row in tables["inventory.tsv"][1:]))
    for name, meta in env.items():
        meta["file_sha256"] = hashlib.sha256((folder / name).read_bytes()).hexdigest()
    files = {"changes.md": report(probes, catalogs, delta)}
    for name, data in tables.items():
        stream = io.StringIO()
        csv.writer(stream, delimiter="\t", lineterminator="\n").writerows(data)
        files[name] = stream.getvalue()
    for name, data in (("summary", summary), ("builds", env)):
        files[name + ".json"] = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    for name, items in [("cases", probes), ("factors", delta), *catalogs.items()]:
        files[name + ".jsonl"] = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items.values())
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="重建派生文件，默认只读校验")
    parser.add_argument("--evidence", type=Path, default=OUT / "evidence")
    args = parser.parse_args()
    if args.write and args.evidence.resolve() != (OUT / "evidence").resolve():
        parser.error("发布时只允许使用双版本库随附的证据目录")
    files = render(args.evidence)
    for name, content in files.items():
        path = OUT / name
        if args.write:
            path.write_text(content, encoding="utf8")
        elif name != "builds.json" or args.evidence.resolve() == (OUT / "evidence").resolve():
            require(path.read_text(encoding="utf8") == content, name + " stale")
    print("PASS", len(files), "files", json.loads(files["summary.json"])["probes"])


if __name__ == "__main__":
    main()
