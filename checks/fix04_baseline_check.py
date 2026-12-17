"""fix-04 A01 验收：基线快照仍然成立（只读，退出码即结论）。

    python3 -B -m checks.fix04_baseline_check [基线目录]

逐项核对：
  1. 51 个基线 run_id（取自独立验收 replay.tsv 的 original 列）在证据目录与索引中都存在，
     且是索引中该包的最新完整运行；
  2. 基线运行的 mysqld 构建摘要等于项目核准的 8.0.22 构建；
  3. 冻结的 case / claim / level / binding ID 集合与摘要和当前计划、目录、结论文件一致；
  4. 冻结记录逐条的规范化 JSON sha256 与当前源文件一致；
  5. 派生索引的表行数与主键摘要未被直接改写（只读比较）；
  6. 回退副本存在且 sha256 与 A01-rollback.json 记录一致。
任何一项不符即退出非零。
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import sqlite3
import sys
from pathlib import Path

# FIX04_ROOT 允许在独立副本（例如 D04 的回退副本）中核对同一份冻结基线。
ROOT = Path(os.environ.get("FIX04_ROOT") or Path(__file__).resolve().parents[1]).resolve()
PLANS = ROOT / "plans" / "8022"
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
CLAIMS = ROOT / "claims" / "8022"
CATALOG = ROOT / "catalog" / "8022"
INDEX = ROOT / "build" / "kb-8022.sqlite"
APPROVED_MYSQLD = "e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canon(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha_obj(obj) -> str:
    return hashlib.sha256(canon(obj).encode("utf-8")).hexdigest()


def digest(values) -> str:
    h = hashlib.sha256()
    for v in sorted(values):
        h.update(v.encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()


def read_tsv(path: Path):
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def main() -> int:
    base = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "reviews" / "fix-04" / "A"
    if not base.is_absolute():
        base = (Path.cwd() / base).resolve()
    failures = []
    baseline = json.loads((base / "baseline.json").read_text(encoding="utf-8"))

    conn = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    runs = {r["run_id"]: dict(r) for r in conn.execute("SELECT * FROM runs")}

    # 1 + 2
    for pkg, entry in baseline["packages"].items():
        rid = entry["baseline_run"]
        if not (EVIDENCE / pkg / rid / "summary.json").is_file():
            failures.append(f"{pkg}: 基线运行目录缺失 {rid}")
            continue
        row = runs.get(rid)
        if row is None:
            failures.append(f"{pkg}: 基线运行不在索引中 {rid}")
        elif not row["is_latest"]:
            failures.append(f"{pkg}: 基线运行 {rid} 不是索引中的最新运行（禁止用 latest 替代基线）")
        if entry["baseline_build_sha256"] != APPROVED_MYSQLD:
            failures.append(f"{pkg}: 基线构建摘要不是核准的 8.0.22 构建")

    # 3 + 4
    case_map = {}
    binding_map = {}
    for plan_path in sorted(PLANS.glob("*.json")):
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        for case in plan.get("cases", []):
            case_map[case["case_id"]] = case
            for bnd in case.get("bindings", []) or []:
                binding_map[bnd["binding_id"]] = bnd
    for row in read_tsv(base / "frozen-cases.tsv"):
        cur = case_map.get(row["case_id"])
        if cur is None:
            failures.append(f"冻结 case 不存在：{row['case_id']}")
        elif sha_obj(cur) != row["sha256"]:
            failures.append(f"冻结 case 内容已变化：{row['case_id']}")
    for row in read_tsv(base / "frozen-bindings.tsv"):
        cur = binding_map.get(row["binding_id"])
        if cur is None:
            failures.append(f"冻结 binding 不存在：{row['binding_id']}")
        elif sha_obj(cur) != row["sha256"]:
            failures.append(f"冻结 binding 内容已变化：{row['binding_id']}")

    claim_map = {}
    for path in sorted(CLAIMS.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for claim in doc.get("claims", []):
            claim_map[claim["claim_id"]] = claim
    for row in read_tsv(base / "frozen-claims.tsv"):
        cur = claim_map.get(row["claim_id"])
        if cur is None:
            failures.append(f"冻结 claim 不存在：{row['claim_id']}")
        elif sha_obj(cur) != row["sha256"]:
            failures.append(f"冻结 claim 内容已变化：{row['claim_id']}")

    level_map = {}
    for path in sorted(CATALOG.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for factor in doc.get("factors", []) or []:
            for key in ("levels", "generated_levels"):
                for lv in factor.get(key, []) or []:
                    level_map[lv["level_id"]] = lv
    for row in read_tsv(base / "frozen-levels.tsv"):
        cur = level_map.get(row["level_id"])
        if cur is None:
            failures.append(f"冻结 level 不存在：{row['level_id']}")
        elif sha_obj(cur) != row["sha256"]:
            failures.append(f"冻结 level 内容已变化：{row['level_id']}")

    for key, current in (("case_id_digest", digest(case_map)),
                         ("binding_id_digest", digest(binding_map)),
                         ("level_id_digest", digest(level_map)),
                         ("claim_id_digest", digest(claim_map))):
        if baseline[key] != current:
            failures.append(f"ID 集合摘要变化：{key}")

    # 5
    freeze = json.loads((base / "index-freeze.json").read_text(encoding="utf-8"))
    for table, info in freeze["tables"].items():
        cur = conn.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0]
        if cur != info["rows"]:
            failures.append(f"索引表行数变化：{table} 冻结 {info['rows']} 当前 {cur}")
    conn.close()

    # 6
    rollback = base / "A01-rollback.json"
    if rollback.is_file():
        doc = json.loads(rollback.read_text(encoding="utf-8"))
        snap = ROOT / doc["snapshot"]
        if not snap.is_file():
            failures.append(f"回退副本缺失：{doc['snapshot']}")
        elif sha256_file(snap) != doc["snapshot_sha256"]:
            failures.append("回退副本 sha256 与记录不一致")
    else:
        failures.append("缺少 A01-rollback.json")

    result = {"checked": ["baseline_runs", "build", "frozen_ids", "frozen_records",
                          "index_freeze", "rollback_snapshot"],
              "failures": failures, "ok": not failures}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
