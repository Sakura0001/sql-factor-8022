# fix-04 交付 · 判定、证据与检索精度的质量整改

> 唯一验收版本 **MySQL 8.0.22**（`mysqld` sha256 `e4d95450…487a8c`）。所有数据库行为结论来自隔离实例实测；
> 观察不升级为结论；手册与实测不一致时保留分歧；历史封存证据、审计基线与 `plan/progress.json` 均未修改。

## 1. 30 项任务状态

| 编号 | 任务 | 状态 | 关键证据 |
|---|---|---|---|
| A01 | 固定基线和回退点 | **完成** | `reviews/fix-04/A/baseline.json`（51 包基线 run 取自 `replay.tsv:original`，drift 为空）、frozen-*.tsv、index-freeze.json、provenance.json、rollback 副本；`checks.fix04_baseline_check` 退出码 0，副本内负测退出码 1 |
| A02 | 分歧逐例工作表 | **完成** | `reviews/fix-04/A/A02/`（4 份工作表 + notes + summary，26 例 / 164 步逐命题拆分）与 `A02-basis.md`（源码 S1–S5、HDR 错误号、手册 M1–M4、补充 KB1a–KB4） |
| A03 | 判定器识别当前计划 | **完成** | strict/archive 模式、原因码、pending/legacy 标记、`plan_conflict_defects` 门禁、`sql_contains` 锚点、方向分歧；离线重判 2,219 例 archive 模式 0 差异；selftest 42 项通过 |
| A04 | 迁移真实工作负载 | **完成** | 26 条全部声明目标；5 个包重新展开 + **双实例**完整执行并比对（`identical: true`）；26 条终态 `as_expected` + `direction_divergence`，知识状态仍 conflict |
| A05 | 处理旧 AFTER 解释 | **完成** | 两条历史结论标记 historical/superseded_by/adjudication；默认查询、矩阵、发布、渲染排除；`checks.fix04_superseded_acceptance` 退出码 0；q09 改用仍真实未决的 `.1903` |
| A06 | 完整保存诊断观测 | **完成** | 索引 `steps` 新增诊断列与 `diagnostics_state`；正式计划新增 2 个 `diagnostics_empty` 正例/对照用例并双实例复跑 |
| A07 | 查询否定条件 | **完成** | `checks.fix04_diagnostics_check` 退出码 0：跳过 write + `diagnostics=empty` 由 9 条降为 **0**；未执行步骤不再凭缺字段命中否定判据 |
| A08 | 核对证据角色 | **完成** | `checks.fix04_evidence_roles` 退出码 0（真实索引 0 问题 + 6 类合成负例全部被抓到；.1908 专项） |
| B01 | 因子挂载层级词典 | **完成** | `reviews/fix-04/B/B01-*`（15 轴 / 46 行轴、506 个 resolved 键全部归类、99 键 null 多义登记、零字节多标签、跨包语义映射 923 键） |
| B02 | 清理 157 个候选 | **未开始** | 依赖 B01 词典；本轮只产出词典与 backlog 映射，未改生成器/计划 |
| B03 | 规范实体和表上下文 | **部分完成** | `reviews/fix-04/B/B03-*`：复核出 6 个用例表结构口径错误、22 个绑定步骤过宽、135 处 `context/table/t` 指错表、5 个反例实跑；**未改计划**（需重新展开 + 双跑） |
| B04 | 同一次操作检索 | **完成** | `lookup.py --step-mode operation`；`checks/fix04_same_operation.py` 56/56（负测 31/48 退出码 1）；`.1976` s05 成功与 s06 1406 已分离 |
| B05 | 步骤与结论筛选 | **完成** | `["all"]` 展开、`matched` 不再静默退回全例、`matched_claim_ids`；`checks/fix04_step_filters.py` 80/80（负测退出码 1）；F-str-substring `context:column:^t[.]b$`+read = 291 例 |
| B06 | 更新消费题和自动断言 | **部分完成** | q09 已改；q03 的 operation 模式对照题未补（`checks/questions/fix03/q03-*.json` 待加） |
| B07 | 修正等级统计 | **完成** | `tools/fix04_levels.py` + `tools/fix03_gaps.py` 改写；`checks.fix04_levels_check` 33,823 项 0 失败，两个注入缺陷分别检出 541 / 355 项；旧快照 322/85/237 复现，修后并集 210 |
| B08 | 重做组合判定 | **未开始** | 依赖 B03/B04/B07 的计划侧改动（未执行） |
| B09 | 重算并解释差异 | **未开始** | 同上 |
| B10 | 验证成对组合 | **未开始** | 52 个 Pairwise 组合仍未设计（需真实执行） |
| C01 | 原触发器输入复核 | **未开始** | 需补 `.0026` 同条件 BEFORE 对照并复跑 |
| C02 | 补生成列对照 | **未开始** | 需新增用例并复跑 |
| C03 | 处理 130 条未关联 | **完成** | 新增 17 条收窄结论并已发布（F-str-substring 7、S-prepare-context 5、T-type-bit 5，全部 verified 无降级）；未关联用例 132 → **68**；`reviews/fix-04/C/sc1_verify_claims.py` 退出码 0 |
| C04 | 复核等级与异常 | **未开始** | — |
| C05 | 迁移剩余整例证据 | **部分完成** | 53 条全部复核并给出方案（`legacy-proposals.json`）；已落地 F-str-substring / S-prepare-context / T-type-bit 的定义侧迁移，**51 条 owner 在 tools/type_specs 的迁移未落地**；发现 37 条 `context-observed` 被错标 prepare、9 条整例 select 过宽（收窄后 13 个用例失去唯一链接） |
| C06 | 审核边界声明 | **完成** | `reviews/fix-04/C/boundary-disposition.tsv`（51 条）、`c06_spotcheck.py` 12 用例 / 24 独立断言全 match；5 条定义需改（未改） |
| C07 | 函数消费复验 | **完成** | `reviews/fix-04/C/function-consumption.json`、`c07_consumer.py` 291/291 与独立模型一致、291/291 复现封存；`independent_model: false` |
| D01 | 调整收尾顺序 | **完成** | 语义审计先于告警分流；`tools/fix04_warnings_reconcile.py`、`tools/fix04_index_freshness.py`；`tools/fix04_finalize_simulations.py` 四类变异全部符合预期 |
| D02 | 真实差分 | **完成** | `tools/fix03_id_map.py` 重写；fix-03 回放复现 **161 增 / 0 删 / 758 变**、120→161、121→169；`checks.fix04_id_map_check` 退出码 0 |
| D03 | 同批次报告 | **部分完成** | 分流/审计批次元数据与对账已就位；`reviews/fix-04/D/` 已产出两份差分与本报告；`review-runs.tsv` 390 行的最新引用映射未生成 |
| D04 | 非破坏性回退 | **完成** | 回退副本 `reviews/fix-04/A/rollback/fix03-state.tar.gz`；副本内基线核对退出码 0、旧索引可查（跳过 write 9 条、`.1076` 终态 conflict）、可重建索引并重跑语义审计（0 违规 / 373 警告） |
| D05 | 最终验收 | **部分完成** | 见第 5 节；B02/B06/B08–B10/C01–C05 未完成项已如实标注 |

## 2. 修改的文件（主要）

- 执行器与判定：`lab/mysql8022/run.py`（strict/archive、原因码、pending/legacy、方向分歧、`sql_contains`、`plan_conflict_defects`、运行前门禁）
- 计划展开：`tools/plan_expand/expand.py`（分歧声明门禁）
- 语义审计：`checks/semantic.py`（D14 违规化、原因码/锚点/待裁/legacy 检查、D9 被替代结论、batch 元数据）
- 自检与夹具：`checks/semantic_selftest.py`、`checks/fixtures/synthetic/generate.py`
- 索引与检索：`tools/factor_index/build.py`（诊断列、`diagnostics_state`、claim_meta 关系列、`claim_relations`、`case_results` 原因码/分歧）、`lookup.py`（否定判据、诊断状态、被替代默认排除、`--step-mode operation`、`["all"]` 展开、matched 语义、`evidence --use` 崩溃修复）、`tools/queries/claims.sql`、`tools/queries/coverage.sql`
- 发布与渲染：`tools/claim_publish/publish.py`（被替代字段）、`tools/render_knowledge.py`（历史小节、knowledge.json 关系）、`tools/type_author.py`、`tools/type_specs/binary_deep.py`（SUPERSEDED_CLAIMS）
- 生成器（计划内容）：`scenarios/8022/O-trigger-read-new-gen/plugin.py`、`scenarios/8022/T-binary-varwidth/plugin.py`、`tools/type_specs/tinyint_deep.py`、`tools/type_specs/binary_deep_trigger.py`
- 工具与检查（新增）：`tools/fix04_baseline.py`、`tools/fix04_offline_rejudge.py`、`tools/fix04_warnings_reconcile.py`、`tools/fix04_index_freshness.py`、`tools/fix04_finalize_simulations.py`、`tools/fix04_levels.py`、`tools/fix03_id_map.py`（重写）、`tools/fix03_gaps.py`（改写）、`checks/fix04_*.py`（8 个）、`checks/fix04_same_operation.py`、`checks/fix04_step_filters.py`
- 题目：`checks/questions/fix03/q09-*.json`、`checks/questions/q10-gaps.json`
- 文档：`README.md`（统计由 `tools/write_readme` 重写）、`knowledge/8022/**`（重新渲染）

## 3. 实测 run_id（fix-04 新增，均为全新隔离实例）

| 主题 | 最新 run_id | 用例 | 终态 |
|---|---|---:|---|
| O-trigger-read-new-gen | `run.O-trigger-read-new-gen.20261215T050755Z.5fc0` | 8 | 8 as_expected |
| T-type-tinyint | `run.T-type-tinyint.20261215T051100Z.5f02` | 92 | 82 as_expected、10 observed |
| T-type-binary | `run.T-type-binary.20261215T051112Z.faa2` | 161 | 153 as_expected、8 observed |
| T-type-varbinary | `run.T-type-varbinary.20261215T051125Z.7ae4` | 169 | 155 as_expected、14 observed |
| T-binary-varwidth | `run.T-binary-varwidth.20261215T050841Z.501b` | 26 | 12 as_expected、14 observed |

（每个包都另有一轮同计划的前一次完整运行，`tools.compare_runs --package <pkg>` 判定 `identical: true`；
各包 `evidence/mysql-8.0.22/<pkg>/` 保留全部运行目录与 `compare_runs` 结果。）

## 4. 前后统计变化

| 指标 | fix-03 验收快照 | fix-04 当前 |
|---|---:|---:|
| 封存运行 | 606 | 627 |
| 用例 | 2,217 | 2,219 |
| 终态 as_expected / observed / mismatch / conflict | 1,977 / 210 / 4 / 26 | **2,005 / 210 / 4 / 0** |
| 结论（verified / observed / conflict） | 1,015 / 85 / 28 | **1,032 / 85 / 28（共 1,145）** |
| 被替代结论 | 0 | 2 |
| 因子 / 等级 | 243 / 2,146 | 244 / 2,150 |
| 语义审计 | 0 违规 / 373 警告 | **0 违规 / 362 警告** |
| 未关联用例 | 130 | **68**（C03 发布后；口径未改） |
| 无 as_expected 用例的等级（旧口径） | 322 | 291；**并集口径 210** |

26 条 conflict 用例终态变为 `as_expected` 是「目标步骤按 8.0.22 源码裁决并被确认」，**知识状态仍是 conflict**：
用例带 `expect=conflict`、`reason_code=conflict_target_confirmed` 与 `direction_divergence`，结论状态保持 conflict。

## 5. 真实验收命令与退出码

```sh
python3 -B -m checks.semantic                       # 0  （0 违规 / 362 警告）
python3 -B -m checks.semantic_selftest              # 0  （42 项，含 15 项执行器回归）
python3 -B -m checks.audit_regression               # 0  （8/8）
python3 -B -m checks.run_questions                  # 0  （35/35）
python3 -B -m checks.fix03_query_acceptance --no-write       # 0 （10/10）
python3 -B -m checks.fix03_substring_acceptance --no-write  # 0 （10/10）
python3 -B -m checks.fix04_diagnostics_check        # 0
python3 -B -m checks.fix04_superseded_acceptance    # 0
python3 -B -m checks.fix04_evidence_roles           # 0
python3 -B -m checks.fix04_id_map_check             # 0
python3 -B -m checks.fix04_levels_check             # 0
python3 -B checks/fix04_same_operation.py           # 0  （负测 --legacy-operation → 1）
python3 -B checks/fix04_step_filters.py             # 0  （负测 --legacy-fallback → 1）
python3 -B -m tools.fix04_offline_rejudge           # 0  （archive 模式 2,219 例 0 差异）
python3 -B -m tools.fix04_finalize_simulations      # 0  （S1/S2 重建或拒绝、S3/S4 非零）
python3 -B -m tools.fix04_index_freshness           # 0
python3 -B -m tools.fix03_rollback_check            # 0
```

## 6. 失败反例（证明检查能真实失败）

- 删除计划中任一必填目标（`conflict_target` / `outcome` / `phase` / `errno` / `sql_contains` / `state_checks.expected`）→ 门禁与 selftest 失败；
- 把 `diagnostics=empty` 用在被跳过步骤上 → 修复前命中 9 条，修复后 0 条；
- 目标一致但无关步骤报错、目标被跳过、前置失败、错错误号、错阶段 → 各自不同原因码；
- 告警分流删一行 / 用少一条 D14 的旧报告 → 对账非零；
- 被改写的索引 → 新鲜度非零；
- `["all"]` 绑定 + matched → 修复前静默退回全例（291 例），修复后 0 例并给出缺口原因；
- 等级统计注入 legacy / double-count 缺陷 → 分别检出 541 / 355 项。

## 7. 尚未解决的问题与缺口

1. **B02 / B06 / B08 / B09 / B10 / C01 / C02 / C04 未完成**（见状态表）。52 个 Pairwise 组合仍未设计。
2. **B03 的计划侧修复未执行**：6 个用例表结构口径、22 个过宽绑定、135 处 `context/table/t` 指错表、`.1903` 缺 input 绑定、
   `.1912–.1914` 缺 `child-table`——需要改生成器并重新展开 + 双实例复跑。
3. **C05 的 51 条整例→步骤迁移未落地**（owner 在 `tools/type_specs/*.py` 与 `T-charset-pairs.json`，方案见
   `reviews/fix-04/C/legacy-proposals.json`）；其中 13 个用例会因收窄而失去唯一链接，需要决定处置。
   C03 的 17 条新结论已发布并重建索引；`c07_consumer.py` / `c06_c07_check.py` 需在发布后重跑确认。
4. **C06 处置表中的 5 条定义未改**（`T-binary-varwidth` 两条 use→observe、`.1981` 拆分、`T-type-varbinary.comparison` 收窄、
   `F-str-substring` unit-model 依据分层）。
5. **62 条「有 claim_links 无 claim_step_evidence」的结论**（证据角色错位）需统一复核是否改 `use=observe`。
6. **30 条结论文本提到「被拒/报错」但所有引用步骤都没有错误号**（`checks.fix04_evidence_roles` 的 `review_notes`），需人工确认是否为否定式措辞。
7. **JSON null 多义（99 键 / 877 用例）**与「输入 → 目标列」是否新增因子/角色，需规划模型裁决。
8. **检索精度**：实体引用只含表达式不含列类型/输入；SUBSTRING 长度具体值只到 -1/0/1/省略；C07 发现 26 个真实缺口组合未补测。
9. **D03 未生成** `review-runs.tsv` 390 行的最新引用映射。
10. 旧运行的 173,329 个步骤没有 `diagnostics_count`，索引记为 `unknown`（按 A06「允许旧档未知」保留）。

## 8. 回退方法

- 整轮回退：`reviews/fix-04/A/rollback/fix03-state.tar.gz`（sha256 `eeec4cca…44c0b`）解到**独立目录**即可恢复 fix-03 已验收状态；
  已在副本中验证：基线核对退出码 0、旧索引与旧证据可查、可重建索引并重跑语义审计。**不得**在主目录解包覆盖。
- 单点回退：`reviews/fix-04/A/A04/binary_deep_trigger.py.before-group2`（触发器声明）、
  `reviews/fix-04/B/lookup.py.before-b04-b05`（检索语义）；`KB8022_LEGACY_OPERATION` / `KB8022_LEGACY_MATCHED_FALLBACK`
  环境开关可临时恢复旧检索口径（仅作子检查）。

## 9. 下一阶段建议

1. 落地 C05 的 51 条迁移（先把 `reviews/fix-04/C/bit_deep_claims_patch.py` 的做法推广到其余 owner 文件），再全量复验。
   注意：`tools/type_specs/bit_deep.py::deep_claims` 已改为从 `reviews/fix-04/C/sc1_bit_claims.py` 读取 5 条 BIT 结论，
   使 `tools.type_author` 重新生成 definitions 时不会被冲掉（已验证 definitions 与生成结果一致）。
2. 执行 B03 的计划侧修复（135 处表上下文绑定缺陷是模型误读实体的主要来源），随后做 B08/B09 组合矩阵重判与 B10 Pairwise。
3. B02 清理 157 个候选因子（已有 B01 词典可直接落地），并把 `atom-source-zero` 因子补进 BINARY/VARBINARY。
4. 补 C01/C02 的触发器输入与生成列对照（需要新增用例 + 双实例复跑）。
5. 对 62 条证据角色错位与 30 条「被拒但无错误号引用」做一次统一处置。
