# SQL 因子手册 · MySQL 8.0.22

2026-12-16 首周基础版 R6（按 deepseek-loop R5 复核修复检索）。用 [index.html](index.html) 离线查看，打开即用。大模型直接使用 [JSONL](output/catalog.jsonl)、[branches.jsonl](output/branches.jsonl) 或 lookup.py；取用方法见 [模型使用说明](output/r6/model-usage-guide.md)。此目录独立于既有深度库，未修改其发布流程。旧项目的 P0 补验与白盒源码映射不作为本周交付前置。

## 现在能拿到什么

- 37 个规范类型，35 个别名或映射测试。REAL 等映射限定在记录的模式下。SERIAL 除底层类型外还有列属性。SET 类型与 SET 语句分开。
- DDL 共 47 条，主目录 15.1.2 至 15.1.37 的 36 节都有基本条目，另拆函数、原子 DDL、外键、生成列等。DML 共 42 条，覆盖 15.2 的 18 个适用小节，含子查询、JOIN、WITH、窗口和写入变化。
- 其他 132 条覆盖事务与锁、复制、预处理、复合语句、管理、工具六类。与前两项合计 258 条，含派生主题和子句。条目数量不能用作独立 SQL 命令总数。
- [统计](output/stats.json) 中 1,320 个维度、5,395 个候选值、1,254 个变化方向按条目内出现次数统计。258 个条目的 [work/](work/) 明细合计 1,646 个语法分支：状态 verified 1,476、observed 51、candidate 119；可引用分级 behavior 669、pending 69（待核）、observed 777、restricted 12、candidate 119。252 个条目有真实实例执行证据，133 个条目至少有一个可引用行为分支，6 个条目只有文档候选。`verified` 只表示执行过；只有 `citation=behavior` 且 `claim_review` 的目标步骤有显式判据的分支可作为行为结论。`--proof` 的 evidence 行提供 `is_criterion`/`is_target`，`evidence.branches` 提供紧凑 claim_review。
- [手册对照](output/manual-check.tsv) 对照 [官方类型目录](https://dev.mysql.com/doc/refman/8.0/en/data-types.html) 和 [SQL 语句目录](https://dev.mysql.com/doc/refman/8.0/en/sql-statements.html) 及选取的子页。293 个目录项中 260 个被直接引用，28 个仅关联父子主题，5 个显式排除。对照表的“直接引用”只表示有链接。[实例 HELP 对照](output/help-check.tsv) 中选取的 228 个类型与语句相关名称均有检索映射，内置 HELP 并非完整语法规范。
- [排除表](output/excluded.jsonl) 单列 EXCEPT、INTERSECT、CHANGE REPLICATION SOURCE TO、不可见列和自动生成不可见主键。其他版本限制见各条目的 limits。当前手册的完整用法需结合版本判断，名称命中不证明 8.0.22 支持。

## 取证和阅读

```sh
python3 -B lookup.py BINARY --branches --proof --citation behavior
python3 -B lookup.py BINARY --branches --proof --citation observed
python3 -B lookup.py BINARY --branches --proof --citation pending
python3 -B lookup.py "ALTER TABLE PARTITION" --branches --proof --step-limit 50
python3 -B lookup.py --branch 13-BINARY#B1 --proof --step-limit 200
python3 -B lookup.py --run probe-20261216T034325Z-0ae4a7 --seq 9
python3 -B lookup.py --run work/evidence/A/binary.json --seq 12 --citation behavior
python3 -B lookup.py --branch 13-BINARY#B1 --citation behavior --proof
python3 -B lookup.py SET --category 数据类型
python3 -B lookup.py SET --category 管理
python3 -B lookup.py "CREATE TABLE"
python3 -B lookup.py "INSERT" --search --category DML
python3 -B lookup.py EXCEPT --proof
python3 -B lookup.py --category DDL --limit 10 --offset 0
python3 -B tools/lint_work.py
python3 -B tools/check.py
python3 -B tools/r1_cli_checks.py
python3 -B tools/r1_negative.py
python3 -B tools/r2_filter_checks.py
python3 -B tools/r2_scenario_checks.py
python3 -B tools/r2_classify_negative.py
python3 -B tools/r3_evidence_coverage.py
python3 -B tools/r3_scenario_checks.py
python3 -B tools/r3_scenario_negative.py
python3 -B tools/r3_binary_factor_check.py
python3 -B tools/r4_proof_flags.py
python3 -B tools/r4_scenario_checks.py
python3 -B tools/r4_scenario_negative.py
python3 -B tools/r4_binary_factor_check.py
python3 -B tools/r4_replay_negative.py
python3 -B tools/r5_charset_inventory.py
python3 -B tools/r5_charset_check.py
python3 -B tools/r5_factor_check.py
python3 -B tools/r5_ambiguous_report.py
python3 -B tools/register_evidence_r5.py
python3 -B tools/r6_run_reverse.py
python3 -B tools/r6_cli_checks.py
```

- 仅用 Python 标准库即可离线查询。默认精确查名称、ID 或别名，用 --search 查因子和中文关键词。`--proof` 同时返回旧的 `sample_steps`（93 个基础样例）和新的 `evidence.steps`（深化实测原始 SQL、会话、错误、警告、结果、判据与 review 处置），两者分开标注。`--branches` 附加分支明细；`--branch ID#B序号` 按稳定分支 ID 定位；`--run` 接受 run_id 或证据路径；`--seq` 支持 `12`、`8,9,12-14`；`--status`/`--citation` 过滤，`--step-limit`/`--step-offset` 分页。未命中保留未知。
- [运行一](samples/smoke-20261215T093450Z-039b3e/steps.json) 和 [运行二](samples/smoke-20261215T093454Z-4f5c39/steps.json) 均为全新本机私有 socket 实例，禁用网络。每次 373 步，结果逐步一致。93 个条目附样例，165 个本批未附样例。附样例只表示执行过所列 SQL。每步对比错误码，63 步预置了结果行断言，其余返回行作为观察值。两次相同不等于通过独立的语义验证。深化分支另有 [work/evidence/](work/evidence/) 下 636 个真实 MySQL 8.0.22 隔离实例证据文件：419 个独立复核基线保持字节不变，108 个 R1、50 个 R2、26 个 R3、31 个 R4、2 个 R5 新运行分别在 [evidence-r1.tsv](output/evidence-r1.tsv)、[evidence-r2.tsv](output/evidence-r2.tsv)、[evidence-r3.tsv](output/evidence-r3.tsv)、[evidence-r4.tsv](output/evidence-r4.tsv)、[evidence-r5.tsv](output/evidence-r5.tsv) 独立登记，526 个被分支引用；19,730 个唯一分支步骤引用和 2,595 个 behavior 判据可按标记回查。
- 37 种类型均实际测试一组非空值与 NULL 的写入、计数和读取，另有 35 个映射的建表与元数据查询；深化阶段又扩展到声明边界、隐式转换、严格/非严格模式、字符集与排序规则、空间与 JSON 限制。部分语句需特定引擎、权限、文件或集群，本批只做文档整理并标记 candidate。不在此处宣布任何类型全边界已验证。
- R1–R6 修正：13-BINARY 分支 1 的比较结论按原始第 12 步和独立复测改为“61000000 对 'a\\0\\0' 为 0、对 'a\\0\\0\\0' 为 1，NULL 比较为 NULL”，VARBINARY 另测不外推；35 个 verified 分支引用的 49 个失败步骤共 53 个不同步骤全部处置，141 个全库不符已分流（88 个未被分支引用）；177/182 条 action 非字面分支已分类。R2 把 behavior 绑定到目标步骤与显式判据（claim_review）；69 个分支仍为待核（事务/锁、管理、预处理）。R3 修正 `_evidence_lines` 跨运行同序号去重；13-TINYINT#B3 实际为 behavior，R2 交接误写 pending 已在 R3 勘误。R4 修正 S1 摘要并用 HEX/长度展示唯一键三值；`--proof` 增加 `is_criterion`/`is_target` 与紧凑 claim_review；BINARY/VARBINARY 因子表改为事实级 `branch_citation`/`fact_citation`/`criteria_refs`，补测 5 个候选；DROP TRIGGER#B5 旧说明更正并新增 19 步独立对照；补 6 个 DML 与 5 个 DDL 的基础/变化分支。R5 同步 13-VARBINARY#B4 的尾空格口径，修正 BINARY/VARBINARY omissions 与模型指南，逐项复核 25 个同 SQL 多返回码分支；按名检索 41 字符集与 272 排序规则并逐字符集实测；41 个二进制事实可按 factor_id 查询；11 个 DDL 缺口报告收口。R6 修正 `--run --seq` 的按步分支引用/`factor_refs`，`--factor` 按 `fact_citation` 过滤并显式报告不支持组合，精确条目名优先并支持字符集/排序规则 ID 与分类回查。
- 完整项目重跑用 `tools/smoke.py`（要求项目 lab、PyMySQL 及核准发行版）。本目录可独立离线检索、检查和重建；`tools/build.py` 重建派生文件，`tools/report.py` 生成交付清单，`tools/check.py` 与 `tools/lint_work.py` 做验收；R1–R6 另用 `tools/r1_cli_checks.py`、`tools/r1_question_checks.py`、`tools/r1_negative.py`、`tools/r2_filter_checks.py`、`tools/r2_classify_negative.py`、`tools/r2_scenario_checks.py`、`tools/r3_evidence_coverage.py`、`tools/r4_proof_flags.py`、`tools/r4_scenario_checks.py`、`tools/r4_scenario_negative.py`、`tools/r4_replay.py`、`tools/r4_replay_negative.py`、`tools/r4_binary_factor_check.py`、`tools/r4_coverage.py`、`tools/r4_audit.py`、`tools/r5_charset_inventory.py`、`tools/r5_charset_check.py`、`tools/r5_factor_check.py`、`tools/r5_ambiguous_report.py`、`tools/register_evidence_r5.py`、`tools/r6_run_reverse.py`、`tools/r6_cli_checks.py`、`tools/r6_audit.py`、`tools/seal_bindings.py`。

## 本轮交付清单（R6）

- [R6 交付说明](output/delivery-r6.md)、[R5 交付说明](output/delivery-r5.md)、[R4 交付说明](output/delivery-r4.md)、[R3 交付说明](output/delivery-r3.md)、[R2 交付说明](output/delivery-r2.md)、[R1 交付说明](output/delivery-r1.md)、[交付总览](output/delivery.md)、[任务完成清单](output/delivery-tasks.tsv)
- [已验证清单（条目级）](output/delivery-verified.tsv)、[已验证分支](output/delivery-branch-verified.tsv)、[观察到分支](output/delivery-branch-observed.tsv)、[候选分支](output/delivery-branch-candidate.tsv)
- [可引用行为分支](output/delivery-citation-behavior.tsv)、[待核分支](output/delivery-citation-pending.tsv)、[仅观察分支](output/delivery-citation-observed.tsv)、[受限分支](output/delivery-citation-restricted.tsv)、[仅候选分支](output/delivery-citation-candidate.tsv)
- [未验证清单（条目级）](output/delivery-unverified.tsv)、[待实测候选分支](output/delivery-branch-unverified.tsv)
- [版本排除清单](output/delivery-exclusions.tsv)、[全局排除表](output/excluded.jsonl)
- [手册与实测分歧](output/delivery-divergences.tsv)、[下一轮补充建议](output/delivery-next.tsv)、[集成备注](output/delivery-integrator-notes.tsv)
- [141 条预期不符分流](output/r1/disagreement-triage.tsv)、[逐分支处置](output/delivery-mismatch-review.tsv)、[10 个中文检索问题](output/r1/retrieval-questions.tsv)、[R1 审计前后差异](output/r1/audit-before-after.json)
- [R3 12 个用户检索场景](output/r3/retrieval-scenarios.md)、[R3 场景结构化来源](output/r3/scenarios.json)、[R3 待核清单](output/r3/pending-review.tsv)、[R3 前后对照](output/r3/audit-before-after.json)、[R3 增量分支](output/r3/new-branches.tsv)
- [R6 模型使用说明](output/r6/model-usage-guide.md)、[R5 模型使用说明](output/r5/model-usage-guide.md)、[R4 模型使用说明](output/r4/model-usage-guide.md)、[R5 字符集/排序规则库存](output/r5/charset-collation-inventory.json)、[R5 字符集表](output/r5/charsets.tsv)、[R5 排序规则表](output/r5/collations.tsv)、[R5 字符集边界](output/r5/charset-boundaries.tsv)
- [R5 因子回查](output/r5/factor-check.txt)、[R5 25 项多返回码复核](output/r5/ambiguous-review.tsv)、[R5 11 个 DDL 缺口](output/r5/ddl-gaps.tsv)、[R5 覆盖缺口](output/r5/coverage-gaps.tsv)、[R5 分类覆盖](output/r5/coverage-by-category.tsv)
- [R4 事实级 BINARY/VARBINARY 因子表](output/r4/binary-varbinary-factors.tsv)、[R4 二进制差异报告](output/r4/binary-factor-differences.tsv)、[R4 覆盖缺口](output/r4/coverage-gaps.tsv)、[R4 分类覆盖](output/r4/coverage-by-category.tsv)、[R4 前后对照](output/r4/audit-before-after.json)
- [R4 场景快照重放](output/r4/replay-results.json)、[R4 场景检查](output/r4/scenario-checks.txt)、[R4 负测](output/r4/negative-tests.txt)
- [R3 勘误：13-TINYINT#B3](output/r3/tinyint-b3-erratum.md)、[R2 claim 复核表](output/r2/claim-review.tsv)、[R2 待核清单](output/r2/pending-review.tsv)
- 版本化交付包：`mysql-8022-sprint8022-r6.zip`；R5/R4/R3/R2/R1 包保留不覆盖。验收日志见 [R6 commands.tsv](output/r6/commands.tsv)、[R6 zip-verify.txt](output/r6/zip-verify.txt)、[R6 负测](output/r6/negative-tests.txt)。

## 一周安排

| 日期 | 交付重点 | 验收方法 |
|---|---|---|
|12 月 15 日|已生成 258 张基础卡、离线页、检索、模板和两轮样例|运行 tools/check.py|
|12 月 16 日|37 种类型的细项核对|补别名及参数边界，逐类列出待测组合|
|12 月 17 日|DDL 的 47 项|先拆 CREATE TABLE、ALTER TABLE、索引和约束，再核对各对象生命周期|
|12 月 18 日|DML 的 42 项|检查单表、多表、查询来源、可选子句及失败后状态|
|12 月 19 日|其余 132 项分组并行|补 36 个仅间接引用的目录项，逐条标注环境要求及未测原因|
|12 月 20 日|复核与补测|先补常用 SQL，按场景核验结果。受限项保留文档状态|
|12 月 21 日|第一周交付|所有任务标明已核或缺口，抽查模型问答可定位实测、候选和版本限制|

以上是排期，后续批次需要由实施模型继续执行。派工使用 [任务表](output/dispatch.tsv)、[机器任务包](output/jobs.jsonl)、[模板](TEMPLATE.md) 和 [子模型交接](WORKER.md)。优先并行补内容，暂不新增知识库平台。
