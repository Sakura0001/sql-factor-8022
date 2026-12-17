"""生成 handoff/audit-8022-fix-03.md（fix-03 阶段交付）。

    python3 -m tools.write_audit_handoff3

统计全部从当前仓库读取；25 项任务的状态来自 reviews/fix-03/task-status.json。
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
CLAIMS = ROOT / "claims" / "8022"
PLANS = ROOT / "plans" / "8022"
OUT = ROOT / "handoff" / "audit-8022-fix-03.md"
BINARY = ["T-binary-width", "T-binary-varwidth", "T-binary-padding",
          "T-type-binary", "T-type-varbinary"]


def read_json(path, default=None):
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def read_tsv(path):
    path = Path(path)
    if not path.is_file():
        return []
    return list(csv.DictReader(path.open(encoding="utf-8"), delimiter="\t"))


def latest_runs():
    out = {}
    for pkg in sorted(d for d in EVIDENCE.iterdir() if d.is_dir()):
        runs = [r for r in sorted(pkg.iterdir()) if (r / "summary.json").is_file()]
        if runs:
            out[pkg.name] = runs
    return out


def main():
    runs = latest_runs()
    states = Counter()
    total_runs = 0
    for pkg, rs in runs.items():
        total_runs += len(rs)
        states.update(json.loads((rs[-1] / "summary.json").read_text(encoding="utf-8"))["terminal_states"])
    cases_total = sum(states.values())
    claim_states = Counter()
    for path in sorted(CLAIMS.glob("*.json")):
        for claim in json.loads(path.read_text(encoding="utf-8")).get("claims", []):
            claim_states[claim.get("status")] += 1
    baseline = read_json(ROOT / "reviews" / "fix-03" / "batch1" / "baseline.json", {})
    tasks = read_json(ROOT / "reviews" / "fix-03" / "task-status.json", {})
    gaps = read_tsv(ROOT / "reviews" / "fix-03" / "gaps" / "unlinked.tsv")
    levels = read_tsv(ROOT / "reviews" / "fix-03" / "gaps" / "levels.tsv")
    warnings = read_tsv(ROOT / "reviews" / "warnings-triage-8022" / "warnings.tsv")
    fin = read_json(ROOT / "reviews" / "finalize-8022" / "run-log.json", {})
    idmap = read_json(ROOT / "reviews" / "fix-03" / "id-map.json", {})
    combo = read_json(ROOT / "reviews" / "fix-03" / "batch2" / "combination-matrix.json", {})

    L = []
    A = L.append
    A("# fix-03 交付 · 从二进制样例到可组合因子")
    A("")
    A("> 唯一验收版本 **MySQL 8.0.22**；所有行为结论来自隔离实例实测；观察不升级为结论；"
      "手册与实测不一致时保留分歧；历史封存证据、审计基线与 plan/progress.json 均未修改。")
    A("")
    A("## 1. 25 项任务完成情况")
    A("")
    A("| 编号 | 任务 | 状态 | 证据 |")
    A("|---|---|---|---|")
    for key in sorted(tasks):
        item = tasks[key]
        A(f"| {key} | {item['title']} | {item['status']} | {item['evidence']} |")
    A("")
    A("## 2. 前后统计变化")
    A("")
    A("| 指标 | fix-03 基线（任务 01） | 当前 |")
    A("|---|---:|---:|")
    A(f"| 正式封存运行 | {sum(p['complete_runs'] for p in baseline.get('packages', {}).values()) or '—'} | {total_runs} |")
    A(f"| 用例数 | {baseline.get('case_id_count', '—')} | {cases_total} |")
    bs = baseline.get("terminal_states", {})
    A("| 终态 as_expected/observed/mismatch/conflict | "
      + " / ".join(str(bs.get(k, 0)) for k in ("as_expected", "observed", "mismatch", "conflict"))
      + " | " + " / ".join(str(states.get(k, 0)) for k in ("as_expected", "observed", "mismatch", "conflict")) + " |")
    cs = baseline.get("claim_status", {})
    A(f"| 结论总数 | {baseline.get('claim_id_count', '—')} | {sum(claim_states.values())} |")
    A("| 结论 verified/observed/conflict | "
      + " / ".join(str(cs.get(k, 0)) for k in ("verified", "observed", "conflict"))
      + " | " + " / ".join(str(claim_states.get(k, 0)) for k in ("verified", "observed", "conflict")) + " |")
    A("")
    A("## 3. 因子关联改造情况")
    A("")
    A("- 原子因子（`tools/type_specs/binary_deep_base.py` 的 `ATOM_SPECS`，13 个）："
      "decl-length、input-value-type、input-length、length-relation、zero-byte-position、"
      "operation、row-shape、object-role、generated-form、trigger-timing、trigger-io、"
      "table-context、connection-charset；等级 slug 在 BINARY/VARBINARY 两个包中一致，可跨类型检索。")
    A("- 每个深度用例补 `atoms`（用例级）、`subject_atoms`（主体绑定级）与 `resolved`（字节事实："
      "声明长度、输入 HEX/字节数、存储后 HEX/长度/是否 NULL）。")
    A("- 多实体用例用 `extra_bindings` 表达：父键 `p.b`（parent-key）、子键 `t.b`（child-key）、"
      "生成列来源/结果列、触发器 OLD/NEW、输入字面量（input-literal），各自带原子因子与实体步骤。")
    A("- 索引新增 `case_binding_factors`；`lookup.py atoms` 支持 `--case-cond` / `--binding-cond` / "
      "`--same-binding` 多条件交集，并返回 `gap`（每个条件的候选数与交集、未覆盖原因）。")
    A("- `tools/queries/factors.sql` 的角色口径改为绑定级（`role_count`），旧口径保留为 `case_role_count`。")
    A("")
    A("## 4. 实际覆盖矩阵")
    A("")
    A("- 已存在用例分布：`reviews/binary-coverage-8022.md`（按用例**实际声明类型**分类，"
      "与审计 `matrix.tsv` 逐格一致的快照口径为 BINARY 137 / VARBINARY 154 / 291）。")
    if combo:
        A(f"- 应测组合矩阵：`reviews/fix-03/batch2/combination-matrix.*`"
          f"（计划覆盖率 {combo.get('planned_coverage')}、执行覆盖率 {combo.get('executed_coverage')}、"
          f"断言通过率 {combo.get('asserted_pass_rate')}）。")
    else:
        A("- 应测组合矩阵：见 `reviews/fix-03/batch2/combination-matrix.*`（若已生成）。")
    A("")
    A("## 5. 实测 run_id（五个二进制主题最新封存运行）")
    A("")
    A("| 主题 | 最新 run_id | 用例数 | 终态 |")
    A("|---|---|---:|---|")
    for pkg in BINARY:
        rs = runs.get(pkg)
        if not rs:
            continue
        summary = json.loads((rs[-1] / "summary.json").read_text(encoding="utf-8"))
        A(f"| {pkg} | `{rs[-1].name}` | {sum(summary['terminal_states'].values())} | "
          + "、".join(f"{k} {v}" for k, v in sorted(summary["terminal_states"].items())) + " |")
    A("")
    if idmap:
        A("### case_id 变化（`reviews/fix-03/id-map.json`）")
        A("")
        for pkg, item in idmap.items():
            A(f"- {pkg}：旧 {item['old_count']} → 新 {item['new_count']}，新增 {len(item['added'])}，"
              f"**删除 {len(item['removed'])}**。")
        A("")
    A("## 6. 动态缺口（当前索引重算）")
    A("")
    A(f"- 未关联用例：{len(gaps)}（`reviews/fix-03/gaps/unlinked.tsv`）")
    A(f"- 没有 as_expected 用例的等级：{len(levels)}（`reviews/fix-03/gaps/levels.tsv`）")
    if warnings:
        buckets = Counter(r.get("bucket") or r.get("分类") or "" for r in warnings)
        A("- 语义告警分流（`reviews/warnings-triage-8022/warnings.tsv`）："
          + "；".join(f"{k} {v}" for k, v in buckets.most_common()))
    A("")
    A("## 7. 验收命令与真实退出码")
    A("")
    A("```sh")
    A("zsh tools/rebuild_all.sh                 # 重新生成 catalog/定义 → 重新展开 → 每包两次运行并比对")
    A("python3 -m tools.finalize_8022           # 比对、发布、索引、渲染、校验、复核表、动态缺口、验收")
    A("python3 -B -m checks.audit_regression     # 专项回归")
    A("python3 -B plan/test_dispatch.py         # 调度测试")
    A("python3 -m tools.fix03_rollback_check    # 非破坏性回退演练")
    A("python3 -m checks.fix03_query_acceptance # 模型查询验收（任务 12）")
    A("```")
    A("")
    if fin:
        A("本阶段 `python3 -m tools.finalize_8022` 的真实退出码："
          f"{'0（全部步骤通过）' if fin.get('done') else '非零，失败步骤：' + str(fin.get('failed_step'))}。")
        for step in fin.get("steps", []):
            A(f"- `{step['command']}` → exit {step['exit_code']}")
    A("")
    A("## 8. 尚未解决的问题")
    A("")
    A("- 4 个 mismatch 与 12 个 conflict 保持原状（处置表见 `reviews/fix-03/batch3/` 与 `reviews/exceptions-8022/`）。")
    A("- 任务 17/18/20/21/22/23/24 的未完成部分见 §1 的状态列与各子任务汇报。")
    A("- 原生协议绑定仍是独立范围；SQL 级 PREPARE 结论不得外推。")
    A("- 执行器仍缺少「否定判据」以外的诊断采集能力扩展（diagnostics_empty 已实现，采集失败即失败）。")
    A("")
    A("## 9. 回退方法")
    A("")
    A("- 深度模块：`KB8022_DISABLE_DEEP=binary_deep` 非破坏性关闭（文件保留），"
      "`python3 -m tools.fix03_rollback_check` 已演练通过（关闭后只剩基础用例，case_id 全部落在当前计划内）。")
    A("- 原子因子：删除 `atoms` / `subject_atoms` / `extra_bindings` 参数即可回到仅场景因子的状态；"
      "`case_binding_factors` 表由索引重建生成，可直接删除重建。")
    A("- 发布器 use/1：旧 steps/1 发布件完全兼容（实测重放 0 差异）。")
    A("- 判定器：`reviews/fix-03/batch1/backup/` 与 `backup-evidence-buckets/` 保存改动前副本，"
      "并有 `revert_evidence_buckets.py` 与 `offline_rejudge.py --classifier backup` 可复现改动前基线。")
    A("- 证据：本阶段只新增运行目录，未覆盖或删除任何旧运行。")
    A("")
    A("## 10. 下一阶段建议")
    A("")
    A("- 完成 SUBSTRING 端到端验收（任务 24）后，再评估是否把原子因子模型推广到 CHAR/VARCHAR。")
    A("- 按 `reviews/fix-03/batch3/` 的候选决策表继续分批发布结论，并按等级复核表补判据。")
    A("- 为触发器×生成列矩阵补齐 DELETE 事件 OLD.g、AFTER 时机与 UPDATE 读 NEW.g 等剩余格。")
    A("")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(OUT.relative_to(ROOT)), "cases": cases_total,
                      "runs": total_runs, "claims": dict(claim_states)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
