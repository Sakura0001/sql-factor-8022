# 实施执行计划（用户授权：自行规划并执行，免规划模型独立验收）

- 编制：2026-12-13（Asia/Shanghai），实施模型 Codex
- 授权范围：用户要求按既有合理布局继续建设知识库，并授权在本机部署 MySQL 8.0.22 做真实验证
- 验收口径（用户）：**整个 SQL 知识库 / 因子库本身**——因子是否存在、是否合法、能否被真实数据库验证、能否被模型检索
- 与既有计划的关系：沿用 `plan/` 的任务编号、目录布局与 outputs；**不修改 `plan/source/`、`plan/index.tsv`、`plan/tasks.jsonl`、`plan/dispatch.py`**
- 台账：`plan/progress.json` 由本轮实施者按用户授权维护（reviewer 记为“实施者自检（用户授权免独立复核）”）

## 0. 已完成（上一批）

B01–B05：目标构建契约、历史快照冻结、标识角色术语、函数清单格式、补丁级差异。交付物与交接见 `handoff/B01..B05.json`。

## 1. 本轮范围

### P0 目标实例（B06/B07/B08）
- `lab/mysql8022/instance.py`：从**显式指定的发行版目录**启动一次性实例（socket-only、skip-networking、mysqlx 关闭、临时数据目录），禁止回退 PATH；记录构建指纹；正常退出与中断都只清理本次实例
- `lab/mysql8022/version.py`：连接后、业务 SQL 前的只读版本检查；用**明确标注的夹具**证明不同产品 / 缺来源 / 8.0.45 / 8.0.220 / 无法识别后缀被隔离
- `qualification/target/`：两次真实新建实例的验收记录（构建、会话、引擎、编码、模式、最小建表写读与清理、错版本夹具被拒）

### P1 契约与校验（B09/B10/B11/B12/B14）
- `contracts/factor.schema.json`、`contracts/case.schema.json`、`contracts/evidence.schema.json`、`contracts/runner.md`
- `tools/factor_validate/`：ID 语法（B03）、外键引用、单位、版本、重复标识、覆盖分母、结论来源的机器校验

### P2 执行器（B15/B16/B17/B18）
- `lab/mysql8022/steps.py`（按列位置保留重复列名、原始字节、精度、NULL、错误号、SQLSTATE 可用性、警告）
- `lab/mysql8022/bounds.py`（单连接、分片 ≤32 例、语句与运行超时、Ctrl+C、失败清理、不完整标识）
- `lab/mysql8022/archive.py`（run_id 目录、计划与 SQL 摘要、进度、原子封存、拒绝覆盖）
- `lab/mysql8022/run.py`（插件发现、计划装载、分片执行、断点续跑、终态统计）

### P3 试点包 D/C/E（12 个包，B 批）
`F-str-substring`、`O-gen-index-pilot`、`O-gen-target`、`O-trigger-read-new-gen`、`S-prepare-context`、`T-binary-padding`、`T-binary-varwidth`、`T-binary-width`、`T-charset-alias`、`T-charset-inventory`、`T-charset-pairs`、`T-value-empty`
- D：`catalog/8022/<包>.json`（因子、等级、单位、适用条件、来源、状态=candidate）
- C：`scenarios/8022/<包>/plugin.py` + `plans/8022/<包>.json`（确定性用例、预期依据、分母与分片）
- E：`evidence/mysql-8.0.22/<包>/<run_id>/`（真实 8.0.22 实例逐步证据）

### P4 结论、索引与查询（B21–B27、B29、B35、B36）
- `tools/claim_publish/`：候选 → 已验证的发布分离（未批准、未实测、冲突、缺步骤不得进入已验证视图）
- `tools/factor_index/`：由文件重建只读 SQLite；`tools/queries/*.sql`：resolve / factors / claims / gaps / evidence
- `lookup.py`：模型入口（分页、截断标识、构建回显；保留 `--dir` 历史快照模式）
- `checks/questions/`：验收题集；`docs/model-guide.md`：模型入口说明与回退

### P5 历史映射与覆盖台账（B13/B30/B31）
- `migration/roles.jsonl`（417 例历史角色映射）、`migration/port-matrix.tsv`（迁移对账）、`inventory/scope.tsv`（跨模块覆盖台账）

### P6 完整性检查与汇总
交付物哈希、引用完整性、索引可重建、题集可判定、未覆盖清单。

## 2. 终态与预期口径

| 终态 | 含义 |
|---|---|
| `as_expected` | 有独立判据且实际与预期一致（含预期内的拒绝） |
| `mismatch` | 有独立判据且实际与预期不符 |
| `observed` | 无独立判据，仅记录观察值 |
| `conflict` | 与手册/源码/历史记录存在分歧，需人工复核 |
| `blocked` | 版本检查或环境前置不满足，未执行 |
| `not_run` | 计划内但未执行（分片、超时、中断） |
| `error` | 环境错误（连接、超时、实例异常） |

用例级 `expect`：`success` / `reject` / `either` / `no_criterion`；步骤级 `expected`：`{}`（应成功）、`{"errno": N}`、`{"rows": [...]}`、`{"warnings": [...]}`、`null`（无判据）。

## 3. 明确不做

- 不修改 `plan/source/`、`plan/index.tsv`、`plan/tasks.jsonl`、`plan/dispatch.py`
- 不把 8.0.45 历史记录当作 8.0.22 结论；历史快照只读
- 不使用本机 8.0.45 实例（PATH 中的 mysqld）执行任何目标版本用例
- 不执行破坏性操作；实例数据目录全部位于临时目录并在退出时清理
