"""收尾流程（结构化日志版）：比对 → 发布 → 索引 → 渲染 → 校验 → 复核表 → 动态缺口 → 验收。

    python3 -m tools.finalize_8022

任一步失败立即返回非零；每步记录命令、起止时间、实际退出码、输出尾部与产物文件，
写入 reviews/finalize-8022/run-log.json（不再只保留 /tmp 日志路径）。
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reviews" / "finalize-8022"
LOG = OUT / "run-log.json"

# (名称, 命令, 产物文件列表)
STEPS = [
    ("rerun_compare", ["python3", "-m", "tools.collect_rerun_compare"],
     ["reviews/rerun-compare-8022/summary.json"]),
    ("publish", ["python3", "-m", "tools.claim_publish.publish"], ["claims/8022"]),
    ("build_index", ["python3", "-m", "tools.factor_index.build"], ["build/kb-8022.sqlite"]),
    ("render", ["python3", "-m", "tools.render_knowledge"], ["knowledge/8022"]),
    ("validate", ["python3", "-m", "tools.factor_validate.validate"], []),
    ("either_review", ["python3", "-m", "tools.either_review"],
     ["reviews/either-review-8022/summary.json"]),
    ("diagnostics", ["python3", "-m", "tools.diagnostic_status"], []),
    ("claims_review", ["python3", "-m", "tools.claims_audit_review"],
     ["reviews/claims-fix-8022/final-status.tsv"]),
    ("tinyint_cov", ["python3", "-m", "tools.tinyint_coverage"],
     ["reviews/tinyint-coverage-8022.md"]),
    ("binary_cov", ["python3", "-m", "tools.binary_coverage"],
     ["reviews/binary-coverage-8022.md"]),
    # fix-05 05-03：BIT 结论的正式来源必须存在且能独立生成（缺源显式失败）
    ("bit_claims", ["python3", "-m", "checks.fix05_bit_claims"], []),
    # fix-04 D01：索引新鲜度必须在渲染/审计之前确认
    ("index_freshness", ["python3", "-m", "tools.fix04_index_freshness"], []),
    # fix-05 05-06：封存内容一致性（索引步骤与结论链接 vs 封存证据与正式发布件）
    ("sealed_consistency", ["python3", "-m", "tools.fix05_sealed_consistency"], []),
    ("id_map", ["python3", "-m", "tools.fix03_id_map"], ["reviews/fix-03/id-map.json"]),
    ("gaps", ["python3", "-m", "tools.fix03_gaps"],
     ["reviews/fix-03/gaps/unlinked.tsv", "reviews/fix-03/gaps/levels.tsv"]),
    ("lookup_smoke", ["python3", "-m", "tools.fix03_lookup_smoke"],
     ["reviews/fix-03/lookup-smoke.json"]),
    ("combination_matrix", ["python3", "-m", "tools.fix03_combination_matrix"],
     ["reviews/fix-03/batch2/q13-combination-matrix.tsv",
      "reviews/fix-03/batch2/q13-combination-matrix.md",
      "reviews/fix-03/batch2/q13-combination-matrix.json",
      "reviews/fix-03/batch2/combination-matrix.tsv",
      "reviews/fix-03/batch2/combination-matrix.md"]),
    ("query_acceptance", ["python3", "-m", "checks.fix03_query_acceptance"],
     ["reviews/fix-03/batch2/q12-acceptance.json"]),
    ("substring_acceptance", ["python3", "-m", "checks.fix03_substring_acceptance"],
     ["reviews/fix-03/batch3/s24-acceptance.json"]),
    # fix-05 05-02：SUBSTRING 发布后消费复验 + 验收（必须基于发布后的当前索引与真实知识状态）
    ("substring_consumption", ["python3", "-m", "checks.fix05_substring_consumption"],
     ["reviews/fix-05/P0/function-consumption.json",
      "reviews/fix-05/P0/substring-sql-repro.md"]),
    ("substring_consumption_check", ["python3", "-m", "checks.fix05_substring_check"], []),
    ("write_readme", ["python3", "-m", "tools.write_readme"], ["README.md"]),
    ("regression", ["python3", "-m", "checks.audit_regression"], []),
    ("semantic", ["python3", "-m", "checks.semantic"], ["checks/reports/semantic-8022.json"]),
    # fix-04 D01：告警分流必须在本轮语义审计之后生成，并对账同一份报告
    ("warnings_triage", ["python3", "-m", "tools.warnings_triage"],
     ["reviews/warnings-triage-8022/warnings.tsv",
      "reviews/warnings-triage-8022/triage-meta.json"]),
    ("warnings_reconcile", ["python3", "-m", "tools.fix04_warnings_reconcile"], []),
    # fix-05 05-06：告警与封存内容门禁的错误注入负例（一次性副本内执行）
    ("consistency_gates", ["python3", "-m", "checks.fix05_consistency_gates"], []),
    # fix-05 05-04：声明用途与实际用途分离（发布件 / 语义 / 索引 / 查询四层）
    ("evidence_use", ["python3", "checks/fix05_evidence_use.py"], []),
    # fix-05 05-05：默认入口只取当前有效结论，历史入口仍可追溯
    ("current_claims", ["python3", "checks/fix05_current_claims.py"], []),
    ("selftest", ["python3", "-m", "checks.semantic_selftest"], []),
    ("questions", ["python3", "-m", "checks.run_questions"], []),
    ("write_reviews", ["python3", "-m", "tools.write_reviews"], ["reviews/8022"]),
    ("write_scope", ["python3", "-m", "tools.write_scope"], ["inventory/scope.tsv"]),
]


def validate_baseline(path: Path):
    """fix-05 05-01：冻结基线必须在任何步骤执行**之前**校验。

    缺基线或基线不可用时直接报错退出，不得先覆盖已发布文件。
    返回 (ok, problems, packages)。
    """
    problems = []
    if not path.is_file():
        return False, [f"缺少冻结基线文件：{path}"], {}
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return False, [f"冻结基线无法解析：{exc}"], {}
    packages = doc.get("packages") or {}
    if not packages:
        problems.append("冻结基线没有 packages")
    evidence = ROOT / "evidence" / "mysql-8.0.22"
    for pkg, entry in sorted(packages.items()):
        run_id = (entry or {}).get("baseline_run") or (entry or {}).get("latest_run")
        if not run_id:
            problems.append(f"{pkg}: 基线没有 baseline_run / latest_run")
            continue
        run_dir = evidence / pkg / run_id
        if not (run_dir / "summary.json").is_file():
            problems.append(f"{pkg}: 基线运行目录不存在或未封存：{run_id}")
        elif not (run_dir / "plan.json").is_file():
            problems.append(f"{pkg}: 基线运行缺少 plan.json：{run_id}")
    return not problems, problems, packages


def main(argv=None):
    import argparse

    global OUT, LOG
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--baseline", required=True,
                        help="本轮冻结基线 JSON（旧端）；缺省不提供时直接报错，不覆盖任何产物")
    parser.add_argument("--out-dir", default=str(OUT),
                        help="本轮收尾产物目录（run-log.json 与 id-map.json 写入这里）")
    args = parser.parse_args(argv)

    baseline_path = Path(args.baseline)
    if not baseline_path.is_absolute():
        baseline_path = (ROOT / baseline_path).resolve()
    ok, problems, packages = validate_baseline(baseline_path)
    if not ok:
        print(json.dumps({"blocked": True, "reason": "invalid_baseline",
                          "baseline": str(baseline_path), "problems": problems[:40]},
                         ensure_ascii=False, indent=2))
        return 2

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = (ROOT / out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    OUT = out_dir
    LOG = out_dir / "run-log.json"
    id_map_out = out_dir / "id-map.json"

    steps = []
    for name, command, outputs in STEPS:
        if name == "id_map":
            command = ["python3", "-m", "tools.fix03_id_map",
                       "--old-from", str(baseline_path), "--out", str(id_map_out)]
            # 旧端结论集合必须与冻结基线同批：优先用基线目录里的 frozen-claims.tsv
            frozen_claims = baseline_path.parent / "frozen-claims.tsv"
            if frozen_claims.is_file():
                command += ["--old-claims", str(frozen_claims)]
            outputs = [str(id_map_out.relative_to(ROOT))]
        steps.append((name, command, outputs))

    records = []
    failed = None
    for name, command, outputs in steps:
        started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        proc = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True)
        finished = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        redirect = None
        if name == "tinyint_cov":
            redirect = ROOT / "reviews" / "tinyint-coverage-8022.md"
        elif name == "binary_cov":
            redirect = ROOT / "reviews" / "binary-coverage-8022.md"
        if redirect is not None and proc.stdout:
            redirect.write_text(proc.stdout, encoding="utf-8")
        record = {
            "step": name,
            "command": " ".join(command),
            "started_utc": started,
            "finished_utc": finished,
            "exit_code": proc.returncode,
            "outputs": outputs,
            "stdout_tail": proc.stdout[-600:],
            "stderr_tail": proc.stderr[-400:],
        }
        records.append(record)
        print(f"[finalize] {name}: exit={proc.returncode}", flush=True)
        if proc.returncode != 0:
            failed = name
            break
    summary = {
        "steps": records,
        "failed_step": failed,
        "done": failed is None,
        "baseline": str(baseline_path),
        "baseline_packages": len(packages),
        "out_dir": str(out_dir),
        "id_map": str(id_map_out),
    }
    LOG.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if failed:
        print(f"验收失败：{failed}（详见 {LOG}）", file=sys.stderr)
        return 1
    print("FINALIZE_DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
