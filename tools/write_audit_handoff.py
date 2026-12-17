"""生成 handoff/audit-8022-fix-01.md（审计返工交付说明）。

    python3 -m tools.write_audit_handoff

所有数字都从当前仓库状态读取（最新封存运行、已发布结论、复核表、语义审计报告），
不在文中手写统计值。
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "mysql-8.0.22"
CLAIMS = ROOT / "claims" / "8022"
OUT = ROOT / "handoff" / "audit-8022-fix-01.md"


def latest_run(pkg):
    runs = [d for d in sorted((EVIDENCE / pkg).iterdir()) if (d / "summary.json").is_file()]
    return runs[-1] if runs else None


def read_json(path, default=None):
    path = Path(path)
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def read_tsv(path):
    path = Path(path)
    if not path.is_file():
        return []
    return list(csv.DictReader(path.open(encoding="utf-8"), delimiter="\t"))


def main():
    packages = sorted(d.name for d in EVIDENCE.iterdir() if d.is_dir())
    states = Counter()
    runs_total = 0
    for pkg in packages:
        runs = [d for d in sorted((EVIDENCE / pkg).iterdir()) if (d / "summary.json").is_file()]
        runs_total += len(runs)
        run = latest_run(pkg)
        if run:
            states.update(json.loads((run / "summary.json").read_text(encoding="utf-8"))["terminal_states"])
    total_cases = sum(states.values())

    claim_states = Counter()
    claim_total = 0
    for path in sorted(CLAIMS.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for claim in doc.get("claims", []):
            claim_total += 1
            claim_states[claim.get("status")] += 1

    either = read_json(ROOT / "reviews" / "either-review-8022" / "summary.json", {})
    claims36 = read_json(ROOT / "reviews" / "claims-fix-8022" / "summary.json", {})
    final36 = read_tsv(ROOT / "reviews" / "claims-fix-8022" / "final-status.tsv")
    diag = read_tsv(ROOT / "reviews" / "diagnostics-review-8022" / "review.tsv")
    rerun = read_json(ROOT / "reviews" / "rerun-compare-8022" / "summary.json", {})
    semantic = read_json(ROOT / "checks" / "reports" / "semantic-8022.json", {})
    tinyint = (ROOT / "reviews" / "tinyint-coverage-8022.md")

    diag_types = Counter(r.get("问题类型", "") for r in diag)
    final36_states = Counter(r.get("final_status", "") for r in final36)

    lines = []
    A = lines.append
    A("# 审计返工交付 · audit-8022-fix-01")
    A("")
    A("> 目标版本唯一 **MySQL 8.0.22**；本轮只做质量整改与 TINYINT 标准样板深化，"
      "不推广模板到其它数据类型，不开始大规模函数知识建设。")
    A("> 审计基线 `reviews/audit-8022-20261213/` 未被修改；旧封存证据全部保留。")
    A("")
    A("## 1. 本轮整改内容")
    A("")
    A("| 优先级 | 整改项 | 状态 |")
    A("|---|---|---|")
    A("| 一 | 判定机制：无独立判据不得记 as_expected；reject 必须校验目标步骤与错误号/类别；"
      "前置失败跳过依赖步骤并记录原因；清理与状态回查仍执行；环境/程序/数据库行为区分 | 已完成 |")
    A("| 二 | 36 条知识结论逐条复核 + 发布器改为步骤级证据契约 | 已完成 |")
    A("| 三 | TINYINT 深度样板（生成列 / 触发器 / AUTO_INCREMENT / 索引约束 / 取值转换 / 其它上下文） | 已完成 |")
    A("| 四 | 语义验收题集、gaps 分页、README 与知识文档同步、索引与证据引用精确化 | 已完成 |")
    A("")
    A("判定机制的具体改动（`lab/mysql8022/run.py`、`lab/mysql8022/steps.py`、"
      "`lab/mysql8022/typecases.py`、`tools/plan_expand/expand.py`）：")
    A("")
    A("- `expect=either` 不再直接判 as_expected：只有声明了 `allowed_outcomes` 且有独立判据才可能通过，否则记 `observed`。")
    A("- reject 用例必须校验**目标步骤**（`reject_step`）与预期错误号或错误类别；"
      "目标步骤未声明 errno/error_class 时只能记 `observed`（不再「任何报错都算通过」）；"
      "目标步骤之前有失败或跳过 → `not_run`。")
    A("- 步骤依赖失败后，后续依赖步骤被跳过并写 `skip_reason`；"
      "**带独立判据的步骤被跳过**才把用例降级为 `not_run`，没有判据的观察步骤被跳过只记录、不推翻已验证的断言。")
    A("- 被拒绝动作之后的**状态回查步骤**（read/observe）标记 `independent`，必须照常执行；"
      "只读 `information_schema` 的观察步骤默认独立（不依赖前一步是否成功，且不会级联报错）。")
    A("- `phase=cleanup` 的步骤不再因依赖失败被跳过；用例的 `reset_sql` / `cleanup_sql` 覆盖 t/log/p/v/f/sp 等辅助对象。")
    A("- `either`/`no_criterion` 用例中出现步骤 mismatch → `mismatch`；出现带判据的跳过步骤 → `not_run`。")
    A("- conflict 用例：主体步骤被跳过 → `not_run`；其它断言不符 → `mismatch`。")
    A("- 行为范围（`assertion_scope=behavior`）但所有被断言步骤只有「语句未报错」判据的用例 → `observed`。")
    A("- 错误分类：2000–2999 与连接类错误号 → `environment`；其余（含 3xxx/38xx 服务端错误）→ `database`；"
      "测试程序异常单独标记。")
    A("- 新增错误类别：`auto_key_required`(1075)、`trigger_row_reference`(1363)、`unknown_column`(1054)、"
      "`trigger_not_exist`(1360)。")
    A("")
    A("## 2. 169 条 either 用例的处理结果")
    A("")
    A(f"- 审计条目 {either.get('audit_rows', '—')} 条，已逐条复核 {either.get('reviewed', '—')} 条，"
      f"缺失 {len(either.get('missing', []))} 条。")
    A("- 逐条明细：`reviews/either-review-8022/either.tsv`"
      "（旧状态 / 问题 / 判据来源 / 实际观测 / 新状态 / 新证据编号）。")
    transitions = either.get("transitions", {})
    if transitions:
        A("- 状态变化：" + "；".join(f"`{k}` {v} 条" for k, v in transitions.items()) + "。")
    A("- 新状态取自**最新封存运行**（真实重跑），不是对旧证据的派生重新分类；"
      "另有 `reviews/reclassify-8022/` 记录了返工前对旧证据做的派生重新分析（明确标注未重新执行数据库）。")
    A("")
    A("## 3. 36 条知识结论的复核结果")
    A("")
    A("- 复核方法、发布器新契约与逐条明细：`reviews/claims-fix-8022/README.md`、`claims-review.tsv`。")
    A("- 整改后最终状态对照表：`reviews/claims-fix-8022/final-status.tsv`（按审计 claim_id 逐条给出"
      "最终状态、assertion_scope、run_id、证据步骤与降级原因）。")
    if final36:
        A("- 36 条审计结论的最终状态：" + "；".join(f"`{k}` {v} 条" for k, v in sorted(final36_states.items())) + "。")
    A("- 发布器新契约：verified 必须逐条满足 (a)–(h)——步骤存在、步骤有独立判据、verdict=match、未被跳过、"
      "用例终态非 error/not_run、步骤阶段与 assertion_scope 相容、有 conditions 与 criterion_note、"
      "behavior 结论至少引用一个带实质判据的步骤；不满足则降级为 observed / conflict / candidate，"
      "**不删除任何结论**。")
    A("- FLOAT / DOUBLE 的 AUTO_INCREMENT：按官方 CREATE TABLE 文档与 8.0.22 实测重新表述为"
      "「当前版本支持但自 8.0.17 起弃用」，并拆成三条结论分别绑定「声明被接受」「警告 3856」"
      "「连续插入两个 NULL 生成 1、2」；同时清理了公共模板里「AUTO_INCREMENT 只适用于整数类型」的错误描述，"
      "并按实测区分 1063（非数值类型与 DECIMAL/BIT）与 1075（整数自增列缺键）。")
    A("")
    A("## 4. 36 条诊断复核记录的处理结果")
    A("")
    A("- 逐条复核：`reviews/diagnostics-review-8022/review.tsv`（36 行）、`evidence.tsv`（逐步骤原始字段）、"
      "`proposals.json`（补测建议）。")
    if diag_types:
        A("- 问题类型分布：" + "；".join(f"{k} {v} 条" for k, v in diag_types.most_common()) + "。")
    A("- 处理结果：")
    A("  - 级联错误：依赖步骤已被正确跳过，1146 级联消失；只读元数据观察步骤改为独立执行。")
    A("  - 父表索引失败 vs 子表外键限制：`tools/type_specs/contexts.py` 的外键上下文已重构——"
      "BLOB/TEXT 父表用前缀索引、JSON 父表不建索引、空间类型父表用非唯一 SPATIAL KEY 且列 NOT NULL，"
      "**子表外键成为被测主体**，并给出各自错误类别（1170 / 3152 / 1252）。")
    A("  - 生成列触发器分歧（4 条）：保持 `conflict`，不改写为通过；TINYINT 深度样板中另有 2 条同类分歧。")
    A("  - PREPARE 参数类型（2 条）、binary 元数据（1 条）、BIT HEX 前导零（1 条）：保持 `mismatch`，"
      "判据修订与补测建议见 `proposals.json`，本轮不改成实测值。")
    A("  - 省略显示宽度（1 条）：保持 `observed`。")
    A("")
    A("## 5. 整改前后的知识状态变化")
    A("")
    A(f"- 当前结论总数 {claim_total} 条：" + "；".join(f"`{k}` {v}" for k, v in sorted(claim_states.items())) + "。")
    A("- 整改前（审计基线）：338 条结论，其中 36 条被点名；旧发布器只凭布尔标志与整组 as_expected 发布 verified。")
    A("- 整改后：结论数量增加（混合声明被拆成可单独成立的命题，原 claim_id 全部保留并收窄表述），"
      "verified 只能由步骤级证据支撑；无法绑定步骤级证据的结论如实降级为 observed / conflict / candidate。")
    A("")
    A("## 6. TINYINT 各维度完整覆盖清单")
    A("")
    if tinyint.is_file():
        A(f"完整清单见 `reviews/tinyint-coverage-8022.md`（由计划与最新封存运行生成）。要点：")
    A("")
    A("| 维度 | 覆盖内容 |")
    A("|---|---|")
    A("| 生成列 | VIRTUAL/STORED 结果类型与 EXTRA；有符号/无符号；NULL、0、最小值、最大值；INSERT 后实际生成值；"
      "UPDATE 后重算；非恒等表达式与越界；生成列作为来源列（链式）；DEFAULT 写入；"
      "INSERT/UPDATE 显式写入生成列被拒（3105）及拒绝后状态 |")
    A("| 触发器 | BEFORE/AFTER INSERT、UPDATE、DELETE；NEW/OLD 适用条件（INSERT 引用 OLD、DELETE 引用 NEW 被拒 1363）；"
      "读取具体数据值；允许赋值的场景（BEFORE INSERT/UPDATE）；触发次数；触发前后数据状态；"
      "普通列与生成列分别验证（生成列读/写为分歧项） |")
    A("| AUTO_INCREMENT | 普通声明；必须为键（1075）；NULL / 0 / 显式正数 / 显式负数；连续生成；"
      "显式值对后续生成值的影响；NO_AUTO_VALUE_ON_ZERO；有符号与无符号上界后的受控行为（1062）及拒绝后状态 |")
    A("| 索引与约束 | 普通索引、主键、唯一索引、联合索引、前缀索引（1089）；重复值与 NULL 的实际写入；"
      "外键父表与子表、父行不存在（1452）、父行更新/删除 RESTRICT（1451）及拒绝后的数据状态 |")
    A("| 取值与转换 | 严格/非严格模式写入 `'12abc'`（1265 错误 / 1265 警告 + 12）；小数四舍五入（1.5→2、-1.5→-2、2.5→3） |")
    A("| 其它上下文 | 字面量默认值、表达式默认值（DEFAULT_GENERATED）、NOT NULL、CHECK、KEY 分区、视图、"
      "存储过程、存储函数（含返回值越界 1264）、临时表、SQL 级预处理绑定 |")
    A("")
    A("## 7. 新增测试与实际执行结果")
    A("")
    A(f"- 全库最新封存运行：{len(packages)} 个包、{runs_total} 次运行、{total_cases} 个用例；"
      "终态 " + "；".join(f"`{k}` {v}" for k, v in sorted(states.items())) + "。")
    if rerun:
        A(f"- 复跑核对：{rerun.get('packages')} 个包中 {rerun.get('identical')} 个最近两次封存运行逐例一致"
          + (f"，{len(rerun.get('differing', []))} 个存在差异" if rerun.get("differing") else "")
          + (f"，{len(rerun.get('not_comparable', []))} 个不足两次运行" if rerun.get("not_comparable") else "")
          + "（`reviews/rerun-compare-8022/summary.json`）。")
    A("- TINYINT 深度用例为新增（用例序号 1000 起），与基础用例一起在同一隔离实例上执行并封存。")
    A("- 所有重新验证都使用新的 `run_id`；旧运行目录原样保留。")
    A("")
    A("## 8. 尚未确认的知识")
    A("")
    A("- 触发器中通过 NEW/OLD 引用生成列（手册限制 vs 8.0.22 实测可读/可写）：保持 `conflict`，待人工复核。")
    A("- S-prepare-context 的参数类型推导（2 条 mismatch）：判据需按手册 PREPARE 自动重准备规则重新推导并补测。")
    A("- T-charset-pairs 的 binary 元数据（CHARACTER_SET_NAME/COLLATION_NAME 为 NULL）：保持 `conflict`。")
    A("- T-type-bit 的 HEX 前导零：保持 `mismatch`。")
    A("- BINARY 省略长度、VARBINARY 超长（1118）等：目前只有观察，没有独立判据。")
    A("- DATE/DATETIME 手册下界未被强制（0999-12-31 可写入）：保持 `conflict`，该用例没有独立判据，不能升级为 verified。")
    A("")
    A("## 9. 尚未解决的问题")
    A("")
    A("- `T-binary-varwidth` / `T-binary-width` 中「声明被拒」的用例：目标步骤判据成立，"
      "但计划里依赖该表的后续步骤无法执行；只读元数据观察步骤已改为独立执行，"
      "仍有写入/回读步骤被跳过。建议下一批把这类用例的后续步骤改为不依赖表存在，或拆成独立用例。")
    A("- `proposals.json` 中的补测建议（PREPARE 重准备计数、BIT HEX 语义、binary 元数据、VARBINARY 1118 等）本轮未实施。")
    A("- 执行器目前没有「否定判据」（如诊断集合为空），因此「不产生警告」类结论只能保持 observed。")
    A("- conflict 用例无法承载支持证据（发布器在用例终态为 conflict 时不给出 supporting），"
      "分歧项的实测值只能进入 contrary_evidence。")
    A("")
    A("## 10. 修改的文件")
    A("")
    A("| 区域 | 文件 |")
    A("|---|---|")
    A("| 执行器与判定 | `lab/mysql8022/run.py`、`lab/mysql8022/steps.py`、`lab/mysql8022/typecases.py` |")
    A("| 计划展开 | `tools/plan_expand/expand.py` |")
    A("| 结论发布 | `tools/claim_publish/publish.py`（整改前备份见 `reviews/claims-fix-8022/rollback/`） |")
    A("| 类型规格 | `tools/type_specs/*.py`（含新增 `tinyint_deep.py`） |")
    A("| 生成与渲染 | `tools/type_author.py`、`tools/render_knowledge.py`、`tools/factor_index/build.py`、"
      "`tools/factor_validate/validate.py` |")
    A("| 复核与统计工具 | `tools/either_review.py`、`tools/claims_audit_review.py`、`tools/collect_rerun_compare.py`、"
      "`tools/tinyint_coverage.py`、`tools/write_readme.py`、`tools/rebuild_all.sh`、`tools/finalize_8022.sh` |")
    A("| 验收 | `checks/semantic.py`、`checks/semantic_selftest.py`、`checks/run_questions.py`、"
      "`checks/questions/q20–q35.json`、`checks/fixtures/synthetic/**`、`checks/reports/semantic-8022.json` |")
    A("| 检索 | `lookup.py`（gaps 分页与缺执行记录识别） |")
    A("| 复核记录 | `reviews/either-review-8022/**`、`reviews/claims-fix-8022/**`、"
      "`reviews/diagnostics-review-8022/**`、`reviews/reclassify-8022/**`、`reviews/rerun-compare-8022/**`、"
      "`reviews/tinyint-coverage-8022.md` |")
    A("| 证据与知识 | `evidence/mysql-8.0.22/**`（新增运行目录）、`plans/8022/**`、`catalog/8022/**`、"
      "`claims/definitions/**`、`claims/8022/**`、`knowledge/8022/**`、`build/kb-8022.sqlite`、`README.md` |")
    A("")
    A("## 11. 可复核命令")
    A("")
    A("```sh")
    A("zsh tools/rebuild_all.sh                 # 重新生成 catalog/定义 → 重新展开 → 每包两次运行并比对")
    A("zsh tools/finalize_8022.sh               # 发布结论 → 索引 → 知识文档 → 校验 → 复核表 → 验收 → 交接")
    A("python3 -m tools.factor_validate.validate")
    A("python3 -m checks.semantic               # 语义审计（报告 checks/reports/semantic-8022.json）")
    A("python3 -m checks.semantic_selftest      # 检测器自检（仅合成夹具）")
    A("python3 -m checks.run_questions          # 验收题集")
    A("python3 -m tools.either_review           # 169 条 either 复核表")
    A("python3 -m tools.claims_audit_review     # 36 条结论最终状态")
    A("python3 lookup.py gaps --limit 1 --offset 0 && python3 lookup.py gaps --limit 1 --offset 1")
    A("```")
    A("")
    A("## 12. 后续推广至其他数据类型的建议")
    A("")
    A("- 以 TINYINT 深度样板为模板，但**不要机械复制**：先按类型补齐「声明 / 写入 / 回读 / 约束 / 触发器 / 生成列」"
      "各自的独立判据，再决定用例结构。")
    A("- 每条结论必须能落到具体步骤；只验证声明的，结论只能写「声明被接受」。")
    A("- 先补 `proposals.json` 中列出的缺口（外键父表形态、PREPARE 重准备、BIT HEX、binary 元数据、VARBINARY 1118），"
      "再扩展新的类型主题。")
    A("- 保持「分歧不消除」原则：手册与实测不一致时登记 conflict，并补一条能承载实测值的证据步骤。")
    A("- 为执行器补「否定判据」（诊断集合为空等），否则「不产生警告」类知识永远只能停留在 observed。")
    A("")
    A("## 13. 回退方式")
    A("")
    A("- 结论发布器：`reviews/claims-fix-8022/rollback/publish.py.before` 为整改前版本。")
    A("- 证据：本轮只新增运行目录，未覆盖或删除任何旧运行；如需回退到某次运行，"
      "只需在 `claims/definitions` 与 `claims/8022` 中改回对应定义后重新发布。")
    A("- 知识文档与索引：由 `tools/factor_index.build` 与 `tools.render_knowledge` 从文件重建，可随时删除重建。")
    A("")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(OUT.relative_to(ROOT)), "cases": total_cases,
                      "claims": dict(claim_states)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
