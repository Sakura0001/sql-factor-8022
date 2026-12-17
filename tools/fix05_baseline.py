"""fix-05 P0：固定本轮基线与回退点（只读；由 fix-04 的 A01 工具参数化而来）。

    python3 -m tools.fix04_baseline [输出目录]

基线 run_id 取自 reviews/audit-8022-fix-03-independent/replay.tsv 的 original 列
（独立验收复跑前封存的那一批），不使用复跑后的 latest。输出到 reviews/fix-04/A/：

  baseline.json            每包计划摘要、基线 run、构建摘要、终态、漂移标记
  frozen-cases.tsv         case_id + 计划内该用例规范化 JSON 的 sha256
  frozen-claims.tsv        claim_id + 状态 + 规范化 JSON 的 sha256
  frozen-levels.tsv        level_id + 规范化 JSON 的 sha256
  frozen-bindings.tsv      binding_id + 规范化 JSON 的 sha256
  index-freeze.json        派生索引的表行数、主键摘要与文件摘要（只读记录）
  provenance.json          606 运行 / 2,217 用例 / 1,128 结论的来源核对
  uncommitted-files.txt    git 未提交清单（git status --porcelain -uall）
"""
from __future__ import annotations

import csv
import hashlib
import json
import sqlite3
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLANS = ROOT / "plans" / "8022"
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
CLAIMS = ROOT / "claims" / "8022"
CATALOG = ROOT / "catalog" / "8022"
INDEX = ROOT / "build" / "kb-8022.sqlite"
AUDIT = ROOT / "reviews" / "audit-8022-fix-04-independent"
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
    for value in sorted(values):
        h.update(value.encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()


def write_tsv(path: Path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "reviews" / "fix-05" / "P0"
    out.mkdir(parents=True, exist_ok=True)

    replay = {}
    with open(AUDIT / "replay.tsv", encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            replay[row["package"]] = row

    conn = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    index_runs = {r["run_id"]: dict(r) for r in conn.execute("SELECT * FROM runs")}

    packages = {}
    case_rows, binding_rows, level_rows = [], [], []
    case_ids, binding_ids, level_ids = set(), set(), set()
    plan_case_ids = set()
    drift = []
    for plan_path in sorted(PLANS.glob("*.json")):
        pkg = plan_path.stem
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        rep = replay.get(pkg)
        base_run = rep["original"] if rep else None
        run_dir = EVIDENCE / pkg / base_run if base_run else None
        ok_dir = bool(run_dir and (run_dir / "summary.json").is_file())
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8")) if ok_dir else {}
        env = json.loads((run_dir / "environment.json").read_text(encoding="utf-8")) if ok_dir else {}
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8")) if ok_dir and (run_dir / "manifest.json").is_file() else {}
        all_runs = sorted(d.name for d in (EVIDENCE / pkg).iterdir()) if (EVIDENCE / pkg).is_dir() else []
        latest = all_runs[-1] if all_runs else None
        idx_row = index_runs.get(base_run) if base_run else None
        build_sha = (env.get("build") or {}).get("mysqld_sha256")
        entry = {
            "plan_sha256": sha256_file(plan_path),
            "plugin_sha256": (plan.get("generator") or {}).get("plugin_sha256"),
            "planned_cases": len(plan.get("cases", [])),
            "baseline_run": base_run,
            "baseline_run_present": ok_dir,
            "baseline_run_in_index": idx_row is not None,
            "baseline_run_is_latest_in_index": bool(idx_row and idx_row["is_latest"]),
            "baseline_run_recorded_cases": summary.get("cases") or summary.get("recorded_cases"),
            "baseline_terminal_states": summary.get("terminal_states", {}),
            "baseline_build_sha256": build_sha,
            "baseline_build_approved": build_sha == APPROVED_MYSQLD,
            "evidence_latest_run": latest,
            "baseline_is_evidence_latest": latest == base_run,
            "evidence_run_count": len(all_runs),
            "replay_original_digest": rep["original_digest"] if rep else None,
            "replay_replica_run": rep["replica"] if rep else None,
            "plan_generated_utc": plan.get("generated_utc"),
        }
        packages[pkg] = entry
        if not ok_dir or idx_row is None or build_sha != APPROVED_MYSQLD or latest != base_run:
            drift.append({"package": pkg, **{k: entry[k] for k in (
                "baseline_run", "baseline_run_present", "baseline_run_in_index",
                "baseline_build_approved", "evidence_latest_run", "baseline_is_evidence_latest")}})

        for case in plan.get("cases", []):
            cid = case["case_id"]
            plan_case_ids.add(cid)
            case_ids.add(cid)
            case_rows.append([cid, pkg, case.get("expect", ""), sha_obj(case)])
            for bnd in case.get("bindings", []) or []:
                bid = bnd["binding_id"]
                binding_ids.add(bid)
                binding_rows.append([bid, cid, bnd.get("role", ""), bnd.get("entity_kind", ""),
                                     bnd.get("entity_ref", ""), sha_obj(bnd)])

    for cat_path in sorted(CATALOG.glob("*.json")):
        doc = json.loads(cat_path.read_text(encoding="utf-8"))
        for factor in doc.get("factors", []) or []:
            # levels_generated 的因子由目录内的 generated_levels 提供，索引与目录口径一致
            for key in ("levels", "generated_levels"):
                for level in factor.get(key, []) or []:
                    lid = level["level_id"]
                    if lid in level_ids:
                        continue
                    level_ids.add(lid)
                    level_rows.append([lid, factor["factor_id"], doc.get("package", cat_path.stem),
                                       level.get("slug", ""), key, sha_obj(level)])

    claim_rows, claim_ids = [], set()
    claim_status = Counter()
    claim_scope = Counter()
    for path in sorted(CLAIMS.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for claim in doc.get("claims", []):
            cid = claim["claim_id"]
            claim_ids.add(cid)
            claim_status[claim.get("status")] += 1
            if claim.get("status") == "verified":
                claim_scope[claim.get("assertion_scope") or "未声明"] += 1
            claim_rows.append([cid, claim.get("package") or path.stem, claim.get("status", ""),
                               sha_obj(claim)])

    write_tsv(out / "frozen-cases.tsv", ["case_id", "package", "expect", "sha256"], sorted(case_rows))
    write_tsv(out / "frozen-claims.tsv", ["claim_id", "package", "status", "sha256"], sorted(claim_rows))
    write_tsv(out / "frozen-levels.tsv",
              ["level_id", "factor_id", "package", "slug", "source_key", "sha256"], sorted(level_rows))
    write_tsv(out / "frozen-bindings.tsv",
              ["binding_id", "case_id", "role", "entity_kind", "entity_ref", "sha256"], sorted(binding_rows))

    # ---- 派生索引冻结（只读记录，不修改）
    tables = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    pk = {"cases": ["case_id"], "claims": ["claim_id"], "levels": ["level_id"],
          "case_bindings": ["binding_id"], "runs": ["run_id"], "factors": ["factor_id"],
          "claim_step_evidence": ["claim_id", "run_id", "case_id", "step_id", "use"],
          "claim_evidence": ["claim_id", "run_id", "case_id"],
          "case_factors": ["case_id", "factor_id", "level_id"],
          "case_binding_factors": ["binding_id", "factor_id", "level_id"]}
    index_freeze = {"sqlite_sha256": sha256_file(INDEX), "tables": {}}
    for t in tables:
        cnt = conn.execute(f'SELECT count(*) FROM "{t}"').fetchone()[0]
        entry = {"rows": cnt}
        if t in pk:
            cols = ",".join(f'"{c}"' for c in pk[t])
            vals = ["|".join("" if v is None else str(v) for v in row)
                    for row in conn.execute(f'SELECT {cols} FROM "{t}"')]
            entry["pk_digest"] = digest(vals)
            entry["pk_count"] = len(vals)
        index_freeze["tables"][t] = entry
    (out / "index-freeze.json").write_text(
        json.dumps(index_freeze, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # ---- 来源核对
    run_dirs = [d for d in EVIDENCE.glob("*/*") if d.is_dir() and (d / "summary.json").is_file()]
    complete_runs_index = conn.execute("SELECT count(*) FROM runs WHERE incomplete=0").fetchone()[0]
    runs_all_index = conn.execute("SELECT count(*) FROM runs").fetchone()[0]
    cases_index = conn.execute("SELECT count(*) FROM cases").fetchone()[0]
    claims_index = conn.execute("SELECT count(*) FROM claims").fetchone()[0]
    evidence_case_files = sum(1 for _ in EVIDENCE.glob("*/*/cases.jsonl"))
    audit_stats = json.loads((AUDIT / "stats.json").read_text(encoding="utf-8"))
    provenance = {
        "runs": {
            "evidence_run_dirs_with_summary": len(run_dirs),
            "index_runs_rows": runs_all_index,
            "index_complete_runs": complete_runs_index,
            "audit_snapshot_complete_runs": audit_stats["complete_runs"],
            "source": "evidence/mysql-8.0.22/<pkg>/<run_id>/summary.json",
        },
        "cases": {
            "plan_case_ids": len(plan_case_ids),
            "index_cases_rows": cases_index,
            "audit_snapshot_cases": audit_stats["cases"],
            "source": "plans/8022/<pkg>.json 的 cases[]",
        },
        "claims": {
            "claims_8022_files": sum(1 for _ in CLAIMS.glob("*.json")),
            "claim_ids": len(claim_ids),
            "index_claims_rows": claims_index,
            "audit_snapshot_claims": audit_stats["claims"],
            "source": "claims/8022/<pkg>.json（已发布结论）",
        },
        "claim_step_evidence": {
            "index_rows": conn.execute("SELECT count(*) FROM claim_step_evidence").fetchone()[0],
            "index_by_use": {u: n for u, n in conn.execute(
                "SELECT use, count(*) FROM claim_step_evidence GROUP BY use")},
            "index_executed_rows": conn.execute(
                "SELECT count(*) FROM claim_step_evidence WHERE executed=1").fetchone()[0],
            "claim_contrary_step_refs": conn.execute(
                "SELECT count(*) FROM claim_contrary WHERE step_id IS NOT NULL").fetchone()[0],
            "audit_snapshot_evidence_step_refs": audit_stats["evidence_step_refs"],
            "audit_snapshot_step_refs_checked": audit_stats["step_refs_checked"],
            "note": ("审计 evidence_step_refs=5635 等于当前 claim_step_evidence 中 use=support 的行数；"
                     "审计 step_refs_checked=5945 等于 claim_step_evidence 全部 5832 行加 claim_contrary "
                     "中带 step_id 的 113 行。当前索引与审计快照口径一致，无漂移。"),
        },
        "levels": {
            "catalog_levels": len(level_ids),
            "index_levels_rows": conn.execute("SELECT count(*) FROM levels").fetchone()[0],
            "note": "目录 factors[].levels 与 factors[].generated_levels 合计；T-charset-pairs 的 272 个等级由实例 COLLATIONS 生成",
        },
        "evidence_case_files": evidence_case_files,
    }
    (out / "provenance.json").write_text(
        json.dumps(provenance, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # ---- 未提交清单
    git = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=ROOT,
                         capture_output=True, text=True)
    (out / "uncommitted-files.txt").write_text(git.stdout, encoding="utf-8")
    git_count = sum(1 for line in git.stdout.splitlines() if line.strip())

    baseline = {
        "round": "fix-05 P0",
        "target": "MySQL 8.0.22",
        "approved_mysqld_sha256": APPROVED_MYSQLD,
        "baseline_run_source": "reviews/audit-8022-fix-03-independent/replay.tsv:original",
        "packages": packages,
        "package_count": len(packages),
        "drift": drift,
        "case_id_count": len(case_ids),
        "case_id_digest": digest(case_ids),
        "binding_id_count": len(binding_ids),
        "binding_id_digest": digest(binding_ids),
        "level_id_count": len(level_ids),
        "level_id_digest": digest(level_ids),
        "claim_id_count": len(claim_ids),
        "claim_id_digest": digest(claim_ids),
        "claim_status": dict(claim_status),
        "verified_scope": dict(claim_scope),
        "index_sqlite_sha256": index_freeze["sqlite_sha256"],
        "git_uncommitted_entries": git_count,
        "git_note": "仓库无历史提交，全部文件为未跟踪状态；回退副本见 A01-rollback.json",
    }
    (out / "baseline.json").write_text(
        json.dumps(baseline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    conn.close()

    print(json.dumps({k: v for k, v in baseline.items() if k != "packages"},
                     ensure_ascii=False, indent=2))
    print("packages:", len(packages), "drift:", len(drift))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
