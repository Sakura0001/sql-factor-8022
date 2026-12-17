# fix-03 交付 · 从二进制样例到可组合因子

> 唯一验收版本 **MySQL 8.0.22**；所有行为结论来自隔离实例实测；观察不升级为结论；手册与实测不一致时保留分歧；历史封存证据、审计基线与 plan/progress.json 均未修改。

## 1. 25 项任务完成情况

| 编号 | 任务 | 状态 | 证据 |
|---|---|---|---|
| 01 | 固定基线 | 完成 | reviews/fix-03/batch1/baseline.json（51 包计划摘要、最近两次 run_id、构建摘要、case/claim 集合摘要、四类用例数、结论状态与断言范围）；基线检查 validate/semantic/selftest/questions/dispatch 全部 exit 0 |
| 02 | 分歧必须定位到目标步骤 | 完成 | lab/mysql8022/run.py conflict_target；checks/semantic.py D14；7 类合成验收全部符合（reviews/fix-03/batch1/task02-05-disposition.md） |
| 03 | 重新裁决 AFTER 对 NEW 赋值 | 完成 | tools/type_specs/binary_deep_trigger.py 新增 BEFORE 正对照/AFTER 负对照（1901/1902）；reviews/fix-03/batch1/task03-after-assign-new.md、id-map-03-04.md |
| 04 | 生成列分歧单独保留 | 完成 | reviews/fix-03/batch1/generated-column-disposition.md；新增 1903–1907 补格与普通列对照；10 条既有分歧全部保留 |
| 05 | 区分零警告与零诊断 | 完成 | lab/mysql8022/steps.py diagnostics_empty + collect_diagnostics；checks/semantic.py D15；6 个诊断回归样例 |
| 06 | 补足步骤引用 | 完成 | tools/claim_publish/publish.py use/1 分桶；21 条 legacy 迁移 + 53 条队列；reviews/fix-03/batch1/legacy-evidence-migration.md、legacy21-resolution.tsv、legacy53-queue.tsv |
| 07 | 修订二进制矩阵 | 完成 | tools/binary_coverage.py 按实际声明类型分类；与审计 matrix.tsv 逐格一致（137/154/291）；抽样运行回归夹具 |
| 08 | 修订告警分流 | 完成 | tools/warnings_triage.py 删除自动 covered_by_deep；36 项逐项处置（15 已覆盖/4 待测/17 无替代证据）；三类告警 125/168/40 |
| 09 | 防止静默丢包并改进交付 | 完成 | tools/type_specs/deep_registry.py 显式失败 + KB8022_DISABLE_DEEP 非破坏性回退；tools/fix03_id_map.py；tools/fix03_gaps.py；tools/fix03_lookup_smoke.py；tools/finalize_8022.py 结构化日志；tools/fix03_rollback_check.py 回退演练 |
| 10 | 设计可重复使用的因子 | 完成 | tools/type_specs/binary_deep_base.py ATOM_SPECS（13 个原子因子）；length/write/gen/trigger/index 全部深度用例补 atoms/subject_atoms/resolved；reviews/fix-03/batch2/*mapping*.tsv |
| 11 | 修复绑定与查询语义 | 完成 | 12 个外键用例父/子键分别绑定（reviews/fix-03/batch2/binding-diff-batch2.json）；生成列来源/结果列角色绑定；tools/queries/factors.sql 角色口径改为绑定级并保留 case_role_count 兼容 |
| 12 | 模型查询验收先行 | 完成 | lookup.py atoms 扩展（--not-case-cond/--not-binding-cond/--entity-group/--entity-cond/--step-anchor/--step-cond/--claim-status/--terminal-state/--with-steps/--with-claims）；checks/fix03_query_acceptance.py 10/10 通过（退出码 0）；reviews/fix-03/batch2/q12-acceptance.{json,md}、q12-cli/；集成后因触发器原子因子落地，q03/q08 的应命中与缺口示例已按新索引更新（保留「不得命中/必须报缺口」语义） |
| 13 | 设计组合覆盖矩阵 | 完成 | tools/fix03_combination_matrix.py + reviews/fix-03/batch2/q13-combination-matrix.{tsv,md,json}（342 行、应测组合 264、计划/执行/断言通过率 22.73%，种子 20261215）；已接入 tools/finalize_8022.py |
| 14 | 零字节位置四组输入 | 完成 | 新增 input-leading-zero/embedded-zero-real/trailing-zero-three/no-zero-three（1951–1954）；原 X'4100' 改标尾零 |
| 15 | 同值不同输入类型对照 | 完成 | 新增 1955–1957（123 vs '123'、0 vs '0'、多字节 vs 等价字节），结论收窄到 utf8mb4 与该样本 |
| 16 | VARBINARY 行长边界与相邻值 | 完成 | 新增 1958–1964（DDL 可建/被拒、写满、越界写入分开记录；可空边界记为观察） |
| 17 | 严格/非严格 UPDATE 超长与批量异常行位置 | 完成 | binary_deep_write.py 新增 1971–1978（严格/非严格 UPDATE 超长、三行批量首/中/末行超长、显式事务语句失败 vs 回滚）；reviews/fix-03/batch2/w18-* |
| 18 | DISTINCT/GROUP BY/ORDER BY/相等与 NULL 安全比较 | 完成 | binary_deep_write.py 新增 1979–1983（DISTINCT/GROUP BY/完整排序键 ORDER BY/普通相等与 NULL 安全比较，同前缀不同尾零+空串+NULL）；VARBINARY 跨长度排序保持观察 |
| 19 | 跨宽度或类型的外键案例 | 完成 | 新增 idx-fk-child-wider-bytes/idx-fk-cross-type-bytes（1908/1909），含无外键同定义列对照；既有 4 例收窄因果措辞 |
| 20 | 触发器短值、STORED、OLD、NEW、分区键 | 完成 | binary_deep_trigger.py 新增 1991–1996（短值 AFTER INSERT / BEFORE UPDATE OLD-NEW、STORED 生成列三格分歧、分区键行级归属）；STORED 生成列索引与外键由 1910–1915 覆盖 |
| 21 | 158 个未关联案例 | 完成 | reviews/fix-03/batch3/u21-triage.tsv（158 行分流：可独立发布 86 / 已有结论漏挂 6 / 观察 49 / 冗余对照 10 / 待补测 7）；92 条已补步骤级 evidence；u21-verify.py 退出码 0 |
| 22 | 85 个候选分批发布 | 完成 | reviews/fix-03/batch3/c22-decisions.tsv（85 条分 12 批：接受 51 / 收窄 28 / 合并 6）；16 条 BLOB/TEXT 只查 OCTET_LENGTH 的候选全部收窄为只发布长度；c22-verify.py 退出码 0 |
| 23 | 218 个等级与 16 个异常 | 完成 | reviews/fix-03/batch3/l23-levels.tsv（218 行：缺少判据 196 / 判据与实测冲突 11 / 等级冗余 5 / 已覆盖 4 / 观察工具 2）、e23-exceptions.tsv（16 条全部保持原终态）；新增 PREPARE 2001-2006、BIT 2001-2007、binary 元数据 2001-2008（BIT 用例已迁入 tools/type_specs/bit_deep.py 以免被 type_author 覆盖） |
| 24 | SUBSTRING 端到端函数验收 | 完成 | scenarios/8022/F-str-substring/plugin.py 新增 9 个函数参数原子因子与 3 个 function_param 绑定/例、新增 2100–2150 共 51 例；checks/fix03_substring_acceptance.py 10/10 通过（仅 CLI 的独立消费测试，标注 independent_model=false）；reviews/fix-03/batch3/s24-*；集成后 q09/q10 的缺口负例改为仍然未覆盖的组合（同绑定内嵌零+多字节；参数槽位因子的用例级零候选） |
| 25 | 集成、复验和交接 | 完成 | 全量重建（zsh tools/rebuild_all.sh，51 包各两次运行、逐例一致）+ python3 -m tools.finalize_8022 全流程 FINALIZE_DONE；plan/test_dispatch.py 5/5；本文件即交付物 |

## 2. 前后统计变化

| 指标 | fix-03 基线（任务 01） | 当前 |
|---|---:|---:|
| 正式封存运行 | 498 | 606 |
| 用例数 | 2056 | 2217 |
| 终态 as_expected/observed/mismatch/conflict | 1828 / 212 / 4 / 12 | 1977 / 210 / 4 / 26 |
| 结论总数 | 980 | 1128 |
| 结论 verified/observed/conflict | 884 / 82 / 14 | 1015 / 85 / 28 |

## 3. 因子关联改造情况

- 原子因子（`tools/type_specs/binary_deep_base.py` 的 `ATOM_SPECS`，13 个）：decl-length、input-value-type、input-length、length-relation、zero-byte-position、operation、row-shape、object-role、generated-form、trigger-timing、trigger-io、table-context、connection-charset；等级 slug 在 BINARY/VARBINARY 两个包中一致，可跨类型检索。
- 每个深度用例补 `atoms`（用例级）、`subject_atoms`（主体绑定级）与 `resolved`（字节事实：声明长度、输入 HEX/字节数、存储后 HEX/长度/是否 NULL）。
- 多实体用例用 `extra_bindings` 表达：父键 `p.b`（parent-key）、子键 `t.b`（child-key）、生成列来源/结果列、触发器 OLD/NEW、输入字面量（input-literal），各自带原子因子与实体步骤。
- 索引新增 `case_binding_factors`；`lookup.py atoms` 支持 `--case-cond` / `--binding-cond` / `--same-binding` 多条件交集，并返回 `gap`（每个条件的候选数与交集、未覆盖原因）。
- `tools/queries/factors.sql` 的角色口径改为绑定级（`role_count`），旧口径保留为 `case_role_count`。

## 4. 实际覆盖矩阵

- 已存在用例分布：`reviews/binary-coverage-8022.md`（按用例**实际声明类型**分类，与审计 `matrix.tsv` 逐格一致的快照口径为 BINARY 137 / VARBINARY 154 / 291）。
- 应测组合矩阵：见 `reviews/fix-03/batch2/combination-matrix.*`（若已生成）。

## 5. 实测 run_id（五个二进制主题最新封存运行）

| 主题 | 最新 run_id | 用例数 | 终态 |
|---|---|---:|---|
| T-binary-width | `run.T-binary-width.20261215T024116Z.3105` | 8 | as_expected 7、observed 1 |
| T-binary-varwidth | `run.T-binary-varwidth.20261215T024106Z.79db` | 24 | as_expected 10、observed 14 |
| T-binary-padding | `run.T-binary-padding.20261215T024056Z.1fdc` | 18 | as_expected 18 |
| T-type-binary | `run.T-type-binary.20261215T024210Z.5bf2` | 161 | as_expected 143、conflict 10、observed 8 |
| T-type-varbinary | `run.T-type-varbinary.20261215T024811Z.1ecd` | 169 | as_expected 145、conflict 10、observed 14 |

### case_id 变化（`reviews/fix-03/id-map.json`）

- T-type-binary：旧 161 → 新 161，新增 0，**删除 0**。
- T-type-varbinary：旧 169 → 新 169，新增 0，**删除 0**。
- T-type-tinyint：旧 92 → 新 92，新增 0，**删除 0**。

## 6. 动态缺口（当前索引重算）

- 未关联用例：130（`reviews/fix-03/gaps/unlinked.tsv`）
- 没有 as_expected 用例的等级：322（`reviews/fix-03/gaps/levels.tsv`）
- 语义告警分流（`reviews/warnings-triage-8022/warnings.tsv`）：strengthen_behavior 172；declaration_ok 129；false_positive_tbd 46；out_of_scope 26

## 7. 验收命令与真实退出码

```sh
zsh tools/rebuild_all.sh                 # 重新生成 catalog/定义 → 重新展开 → 每包两次运行并比对
python3 -m tools.finalize_8022           # 比对、发布、索引、渲染、校验、复核表、动态缺口、验收
python3 -B -m checks.audit_regression     # 专项回归
python3 -B plan/test_dispatch.py         # 调度测试
python3 -m tools.fix03_rollback_check    # 非破坏性回退演练
python3 -m checks.fix03_query_acceptance # 模型查询验收（任务 12）
```

本阶段 `python3 -m tools.finalize_8022` 的真实退出码：0（全部步骤通过）。
- `python3 -m tools.collect_rerun_compare` → exit 0
- `python3 -m tools.claim_publish.publish` → exit 0
- `python3 -m tools.factor_index.build` → exit 0
- `python3 -m tools.render_knowledge` → exit 0
- `python3 -m tools.factor_validate.validate` → exit 0
- `python3 -m tools.either_review` → exit 0
- `python3 -m tools.diagnostic_status` → exit 0
- `python3 -m tools.claims_audit_review` → exit 0
- `python3 -m tools.tinyint_coverage` → exit 0
- `python3 -m tools.binary_coverage` → exit 0
- `python3 -m tools.warnings_triage` → exit 0
- `python3 -m tools.fix03_id_map` → exit 0
- `python3 -m tools.fix03_gaps` → exit 0
- `python3 -m tools.fix03_lookup_smoke` → exit 0
- `python3 -m tools.fix03_combination_matrix` → exit 0
- `python3 -m checks.fix03_query_acceptance` → exit 0
- `python3 -m checks.fix03_substring_acceptance` → exit 0
- `python3 -m tools.write_readme` → exit 0
- `python3 -m checks.audit_regression` → exit 0
- `python3 -m checks.semantic` → exit 0
- `python3 -m checks.semantic_selftest` → exit 0
- `python3 -m checks.run_questions` → exit 0
- `python3 -m tools.write_reviews` → exit 0
- `python3 -m tools.write_scope` → exit 0

## 8. 尚未解决的问题

- 4 个 mismatch 与 12 个 conflict 保持原状（处置表见 `reviews/fix-03/batch3/` 与 `reviews/exceptions-8022/`）。
- 任务 17/18/20/21/22/23/24 的未完成部分见 §1 的状态列与各子任务汇报。
- 原生协议绑定仍是独立范围；SQL 级 PREPARE 结论不得外推。
- 执行器仍缺少「否定判据」以外的诊断采集能力扩展（diagnostics_empty 已实现，采集失败即失败）。

## 9. 回退方法

- 深度模块：`KB8022_DISABLE_DEEP=binary_deep` 非破坏性关闭（文件保留），`python3 -m tools.fix03_rollback_check` 已演练通过（关闭后只剩基础用例，case_id 全部落在当前计划内）。
- 原子因子：删除 `atoms` / `subject_atoms` / `extra_bindings` 参数即可回到仅场景因子的状态；`case_binding_factors` 表由索引重建生成，可直接删除重建。
- 发布器 use/1：旧 steps/1 发布件完全兼容（实测重放 0 差异）。
- 判定器：`reviews/fix-03/batch1/backup/` 与 `backup-evidence-buckets/` 保存改动前副本，并有 `revert_evidence_buckets.py` 与 `offline_rejudge.py --classifier backup` 可复现改动前基线。
- 证据：本阶段只新增运行目录，未覆盖或删除任何旧运行。

## 10. 下一阶段建议

- 完成 SUBSTRING 端到端验收（任务 24）后，再评估是否把原子因子模型推广到 CHAR/VARCHAR。
- 按 `reviews/fix-03/batch3/` 的候选决策表继续分批发布结论，并按等级复核表补判据。
- 为触发器×生成列矩阵补齐 DELETE 事件 OLD.g、AFTER 时机与 UPDATE 读 NEW.g 等剩余格。

