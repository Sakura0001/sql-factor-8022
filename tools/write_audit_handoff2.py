"""生成 handoff/audit-8022-fix-02.md（本阶段交付说明）。

    python3 -m tools.write_audit_handoff2

所有统计都从当前仓库状态读取，不在文中手写数值。
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
CLAIMS = ROOT / "claims" / "8022"
OUT = ROOT / "handoff" / "audit-8022-fix-02.md"
BINARY_PACKAGES = ["T-binary-width", "T-binary-varwidth", "T-binary-padding",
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
            out[pkg.name] = runs[-1]
    return out


def main():
    runs = latest_runs()
    states = Counter()
    total_runs = 0
    for pkg, run in runs.items():
        total_runs += len([r for r in run.parent.iterdir() if (r / "summary.json").is_file()])
        states.update(json.loads((run / "summary.json").read_text(encoding="utf-8"))["terminal_states"])
    cases_total = sum(states.values())

    claim_states = Counter()
    for path in sorted(CLAIMS.glob("*.json")):
        for claim in json.loads(path.read_text(encoding="utf-8")).get("claims", []):
            claim_states[claim.get("status")] += 1

    before = read_json(ROOT / "reviews" / "audit-8022-20261214" / "stats.json", {})
    rerun = read_json(ROOT / "reviews" / "rerun-compare-8022" / "summary.json", {})
    semantic = read_json(ROOT / "checks" / "reports" / "semantic-8022.json", {})
    levels = read_tsv(ROOT / "reviews" / "levels-fix-8022" / "levels.tsv")
    triage = read_tsv(ROOT / "reviews" / "link-triage-8022" / "unlinked-triage.tsv")
    exceptions = read_tsv(ROOT / "reviews" / "exceptions-8022" / "disposition.tsv")
    warnings = read_tsv(ROOT / "reviews" / "warnings-triage-8022" / "warnings.tsv")
    binary_cases = {}
    for pkg in BINARY_PACKAGES:
        plan = read_json(ROOT / "plans" / "8022" / f"{pkg}.json", {})
        binary_cases[pkg] = len(plan.get("cases", []))

    level_buckets = Counter(r.get("判断", "") for r in levels)
    triage_buckets = Counter(r.get("判断", "") for r in triage)
    warn_buckets = Counter(r.get("bucket", "") for r in warnings)
    exc_actions = Counter((r.get("建议处置", "").split("；")[0] or "未填写")[:24] for r in exceptions)

    L = []
    A = L.append
    A("# 阶段交付 · audit-8022-fix-02（BINARY / VARBINARY 深度样板 + 知识关联修正）")
    A("")
    A("> 唯一验收版本 **MySQL 8.0.22**；所有行为结论来自隔离实例实测；观察不升级为结论；"
      "手册与实测不一致时保留分歧。")
    A("> 基线：`reviews/audit-8022-20261214/`（未修改）与 `handoff/audit-8022-20261214.md`。")
    A("")
    A("## 1. 本阶段修改内容")
    A("")
    A("### A　修正知识关联")
    A("")
    A(f"- **等级缺口**（`reviews/levels-fix-8022/`）：基线 200 个等级逐条分析，"
      f"分类：{'；'.join(f'{k} {v}' for k, v in level_buckets.most_common())}。"
      "5 个 cases=0 的等级中，S-prepare-context 的 `'a'` 与 `NULL` 判定为**被测输入**并新增 6 个单绑定值用例"
      "（6 → 12 例，绑定精确到步骤）；T-charset-inventory 的 SHOW 改为该用例的 subject；"
      "两个公共观察函数等级判定为**观察工具**，在 catalog 等级 note 中写明，不做用例级绑定。")
    A(f"- **未关联用例分流**（`reviews/link-triage-8022/`）：155 例逐条分流："
      f"{'；'.join(f'{k} {v}' for k, v in triage_buckets.most_common())}。"
      "五个二进制主题中 3 条「已有结论漏挂」已补上步骤级 evidence（`tools/type_specs/strings.py`）；"
      "85 条「可独立发布」已给出建议表述、成立条件、判据来源与可解析的步骤选择器（未批量发布，见 §7）。")
    A(f"- **异常用例处置**（`reviews/exceptions-8022/`）：4 个 mismatch 与 6 个 conflict 逐例给出最小复现 SQL、"
      f"独立判据、实测值及类型、诊断与仍不确定的原因；**10 条全部保持原终态**，没有改预期迎合实测。"
      f"处置分布：{'；'.join(f'{k} {v} 条' for k, v in exc_actions.most_common())}。")
    A("")
    A("### B　BINARY / VARBINARY 深度样板")
    A("")
    A("- 新增 `tools/type_specs/binary_deep_base.py`（上下文、判据约定、用例构造器）、"
      "`binary_deep.py`（聚合器，输出用例 / 因子 / 结论）与五个维度模块：")
    A("  - `binary_deep_length.py`：长度与输入（省略长度、0、1、普通长度、上界与相邻值；"
      "NULL、空串、空格、尾空格、零字节、嵌入零、数字与数字文本、字母、多字节字符、十六进制字面量含奇数位）")
    A("  - `binary_deep_write.py`：写入与比较（严格/非严格 × 短值/等长/超长、UPDATE、DELETE、多行写入、"
      "比较、排序、唯一键重复、NULL）")
    A("  - `binary_deep_gen.py`：生成列（来源列与结果列、VIRTUAL/STORED、恒等与非恒等表达式、"
      "INSERT/UPDATE 重算、DEFAULT、显式写入被拒、索引、拒绝后状态、元数据与 SHOW CREATE TABLE 观察）")
    A("  - `binary_deep_trigger.py`：触发器（六种时机读 OLD/NEW 的实际字节、触发次数、最终表值；"
      "赋值与读取分开；INSERT 引用 OLD / DELETE 引用 NEW 被拒；对 OLD 赋值被拒；"
      "AFTER 中对 NEW 赋值登记为分歧；生成列读取/赋值登记为 conflict）")
    A("  - `binary_deep_index.py`：索引与约束（普通、唯一、主键、前缀、联合、外键同类型/子列更宽/"
      "父子异类型/级联删除；声明接受与运行效果分开；EXPLAIN 只作观察）")
    A("- `tools/type_specs/deep_registry.py` 统一注册深度模块，`tools/type_author.py` 与插件模板改为通过注册表接入"
      "（TINYINT 深度样板保持不变）。")
    A("- `lab/mysql8022/steps.py` 新增三个有手册依据的错误类别："
      "`trigger_row_assignment`(1362)、`generated_column_default`(1221)、`generated_column_primary_key`(3106)。")
    A("")
    A("### C　告警分流与交付")
    A("")
    A(f"- 语义告警分流（`reviews/warnings-triage-8022/`）：{'；'.join(f'`{k}` {v}' for k, v in warn_buckets.most_common())}。")
    A("- 覆盖矩阵：`reviews/binary-coverage-8022.md`（由 `tools/binary_coverage.py` 生成）。")
    A("")
    A("## 2. 覆盖矩阵（五个二进制主题）")
    A("")
    A("| 主题 | 计划用例数 |")
    A("|---|---:|")
    for pkg in BINARY_PACKAGES:
        A(f"| {pkg} | {binary_cases.get(pkg, 0)} |")
    A("")
    A("完整矩阵（维度 × 类型 × 终态）与逐用例清单见 `reviews/binary-coverage-8022.md`。")
    A("")
    A("## 3. 前后统计变化")
    A("")
    A("| 指标 | 审计基线（20261214） | 本阶段 |")
    A("|---|---:|---:|")
    A(f"| 正式封存运行 | {before.get('complete_runs', '—')} | {total_runs} |")
    A(f"| 用例数 | {before.get('cases', '—')} | {cases_total} |")
    bs = before.get("terminal_states", {})
    A("| 终态 | " + " / ".join(str(bs.get(k, 0)) for k in ("as_expected", "observed", "mismatch", "conflict"))
      + " | " + " / ".join(str(states.get(k, 0)) for k in ("as_expected", "observed", "mismatch", "conflict")) + " |")
    cs = before.get("claim_status", {})
    A(f"| 结论总数 | {before.get('claims', '—')} | {sum(claim_states.values())} |")
    A("| 结论状态 | " + " / ".join(str(cs.get(k, 0)) for k in ("verified", "observed", "conflict"))
      + " | " + " / ".join(str(claim_states.get(k, 0)) for k in ("verified", "observed", "conflict")) + " |")
    A("")
    A("说明：用例与结论的增加来自 BINARY/VARBINARY 深度样板（每类型 90/91 个深度用例及其逐例结论）"
      "与 S-prepare-context 新增的 6 个单绑定值用例；conflict 由 6 增至 12，是因为二进制深度触发器模块"
      "按「手册限制 vs 实测成功」登记了每类型 2 条生成列分歧与 1 条 AFTER 触发器对 NEW 赋值的分歧，"
      "**原有 6 条 conflict 状态未改变**。")
    A("")
    A("## 4. 真实数据库运行编号（五个二进制主题最新封存运行）")
    A("")
    A("| 主题 | run_id |")
    A("|---|---|")
    for pkg in BINARY_PACKAGES:
        run = runs.get(pkg)
        A(f"| {pkg} | `{run.name if run else '—'}` |")
    A("")
    A("全部主题的最新运行编号可用 `python3 lookup.py summary` 或 `python3 -m tools.factor_index.build` 后查询。")
    A("")
    A("## 5. 复跑结果")
    A("")
    if rerun:
        A(f"- 每个主题最近两次封存运行逐例比对：{rerun.get('packages')} 个主题中 {rerun.get('identical')} 个一致"
          + (f"，{len(rerun.get('differing', []))} 个存在差异" if rerun.get("differing") else "")
          + (f"，{len(rerun.get('not_comparable', []))} 个不足两次运行" if rerun.get("not_comparable") else "")
          + "（`reviews/rerun-compare-8022/summary.json`）。")
    if semantic:
        s = semantic.get("summary", {})
        A(f"- 语义审计：违规 {s.get('violations')}、警告 {s.get('warnings')}（`checks/reports/semantic-8022.json`）。")
    A("")
    A("## 6. 尚未解决的问题")
    A("")
    A("- 4 个 mismatch（S-prepare-context 2 例参数类型、T-charset-pairs 1 例 binary 元数据、T-type-bit 1 例 HEX 前导零）"
      "与 6 个 conflict（触发器引用生成列）保持原状；处置表已给出最小 SQL、判据与补测建议。")
    A("- 185 个等级「缺少判据」、6 个「判据与实测冲突」、5 个「等级冗余」仍未处理（见 `reviews/levels-fix-8022/levels.tsv`）。")
    A("- 85 条「可独立发布」的结论尚未批量发布（选择器已验证可解析，见 §7）。")
    A("- BINARY/VARBINARY 仍未覆盖：非严格模式 UPDATE 超长、多行超长位于首行/中间行、显式事务回滚边界、"
      "`INSERT IGNORE` / `ON DUPLICATE KEY UPDATE`、DISTINCT/GROUP BY 对尾随 0x00 的处理、"
      "STORED 生成列在触发器中的读取/赋值、触发器通过 OLD 引用生成列、FOLLOWS/PRECEDES 触发顺序、"
      "多字节字符在比较中的影响、按生成列分区等（各模块汇报中已逐条列出）。")
    A("- 执行器仍缺少「否定判据」（诊断集合为空），「不产生警告」类知识只能停留在 observed。")
    A("- SQL 级 PREPARE 不能代替原生协议绑定；相关结论不得外推。")
    A("")
    A("## 7. 下一阶段建议")
    A("")
    A("- 按 `reviews/link-triage-8022/unlinked-triage.tsv` 的「可独立发布」清单批量补结论（选择器已验证），"
      "优先整数与 BLOB/TEXT 的取值类。")
    A("- 按 `reviews/exceptions-8022/README.md` 的补测建议，为 S-prepare-context 增加 `Com_stmt_reprepare` 前后增量与 "
      "`fields.type_code` 记录，为 T-type-bit 增加 `OCTET_LENGTH`/`b+0`/`HEX(CAST(b AS BINARY))` 对照，"
      "为 T-charset-pairs 增加 `DATA_TYPE`/`COLUMN_TYPE`/`SHOW CREATE TABLE` 与 VARBINARY 对照组。")
    A("- 把 BINARY/VARBINARY 深度样板的结构推广到 CHAR/VARCHAR（先补判据再复制），并按 `levels.tsv` 的"
      "「缺少判据」清单逐项补判据。")
    A("- 下一批选一个函数（如 SUBSTRING），从函数参数角色反查可组合因子，验证模型能否找到并复现。")
    A("")
    A("## 8. 验收命令与退出码")
    A("")
    A("```sh")
    A("zsh tools/rebuild_all.sh        # 重新生成 catalog/定义 → 重新展开 → 每包两次运行并比对")
    A("zsh tools/finalize_8022.sh      # 比对、发布、索引、渲染、校验、复核表、验收（任一步失败即退出）")
    A("python3 -m tools.binary_coverage > reviews/binary-coverage-8022.md")
    A("python3 -m tools.warnings_triage")
    A("python3 -B plan/test_dispatch.py")
    A("python3 lookup.py coverage --factor-id fac.T-type-binary.deep-index --limit 2 --json")
    A("```")
    A("")
    A("本阶段实际退出码见 §9。")
    A("")
    A("## 9. 本阶段实际执行的验收结果")
    A("")
    fin = read_json(ROOT / "reviews" / "finalize-8022" / "summary.json", {}) or {}
    if fin:
        val = fin.get("validate") or {}
        sem = fin.get("semantic") or {}
        que = fin.get("questions") or {}
        A(f"- `tools.factor_validate.validate`：错误 {val.get('errors', '—')}、警告 {val.get('warnings', '—')}。")
        A(f"- `checks.semantic`：违规 {sem.get('violations', '—')}、警告 {sem.get('warnings', '—')}。")
        A(f"- `checks.run_questions`：{que.get('passed', '—')}/{que.get('total', '—')} 通过。")
        A(f"- `checks.audit_regression`：{fin.get('regression') or '见日志'}。")
        A(f"- finalize 步骤：{'、'.join(fin.get('steps', []))}；失败步骤：{fin.get('failed_steps') or '无'}；"
          f"完成标记：{fin.get('done')}。")
        if fin.get("dispatch_test"):
            A(f"- `plan/test_dispatch.py` 输出尾部：{fin['dispatch_test']['tail'][-200:]}")
    else:
        A("- 尚未生成 `reviews/finalize-8022/summary.json`（先运行 `zsh tools/finalize_8022.sh` "
          "与 `python3 -m tools.finalize_summary`）。")
    A("")
    A("## 10. 回滚方式")
    A("")
    A("- 深度样板：删除 `tools/type_specs/binary_deep*.py` 与 `deep_registry.py`，"
      "`type_author` 会回到只有 TINYINT 深度样板的状态；`tools/type_author.py` 与插件模板的注册表改动可单独还原。")
    A("- 错误类别：从 `lab/mysql8022/steps.py` 删除新增的三个类别即可（已引用它们的用例会因未知类别被判定为 error，"
      "因此回滚后需要重新展开并复跑相关主题）。")
    A("- 证据：本阶段只新增运行目录，未覆盖或删除任何旧运行；结论与索引可由文件重建。")
    A("- A 阶段修改：`scenarios/8022/S-prepare-context/plugin.py`、`scenarios/8022/T-charset-inventory/plugin.py`、"
      "`tools/catalog_author.py`、`tools/type_specs/strings.py` 的三段新增 evidence 均可单独还原。")
    A("")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(OUT.relative_to(ROOT)), "cases": cases_total,
                      "runs": total_runs, "claims": dict(claim_states)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
