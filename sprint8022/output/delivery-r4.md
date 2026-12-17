# MySQL 8.0.22 SQL 测试因子知识库 · 首周基础版 R4 交付说明

2026-12-16。本轮按 `reviews/deepseek-loop/R3-b0df7cf4c792/` 复核返工。只修改 `sprint8022/` 并新增 R4 版本化交付包；R1/R2/R3 旧包、历史证据、已登记运行、独立评审目录与 419 份复核基线均未修改。旧 `tools/r3_scenario_runner.py` 未在原树复跑，它仍指向封存的 R3 输出路径。

## 一、最终计数与 R3→R4 变化

| 指标 | R3 | R4 |
|---|---:|---:|
| 条目 | 258 | 258 |
| 语法分支 | 1,618 | **1,646** |
| 分支状态 verified / observed / candidate | 1,448 / 51 / 119 | **1,476 / 51 / 119** |
| 可引用分级 behavior / pending / observed / restricted / candidate | 640 / 69 / 778 / 12 / 119 | **669 / 69 / 777 / 12 / 119** |
| 有可引用行为条目的条目 | 122 | **133** |
| 证据文件 | 603 | **634** |
| 证据步骤 | 26,664 | **27,166** |
| R1/R2/R3/R4 新运行登记 | 108 / 50 / 26 / 0 | **108 / 50 / 26 / 31** |
| 唯一分支步骤引用 | 19,414 | **19,730** |
| behavior 分支引用 | 9,973 | **10,296** |
| behavior 判据引用 | 2,325 | **2,564** |

- R4 新增 28 个分支：DML 13、DDL 10、二进制 5；另有 DROP TRIGGER#B5 由 observed 改为 behavior（新增判据不新增分支）。69 个 pending 未清零、未改级；777 observed、12 restricted、119 candidate 保持原级。
- 419 份基线证据 SHA-256 未变；R4 新运行 31 个（10 个 S1–S10 独立重放、1 个 DROP TRIGGER 19 步对照、5 个 DDL、13 个 DML、2 个二进制事实运行），全部使用核准构建的 MySQL 8.0.22 隔离实例，登记在 [evidence-r4.tsv](evidence-r4.tsv)。

## 二、P0 实错修复与场景

### 1. S1 摘要与回读

- S1 `result_summary` 已改为使用十六进制和长度，不再出现丢尾部空格的 “a、a\\0、a 可共存”：“唯一索引三成员 HEX 61/6100/6120、OCTET_LENGTH 1/2/2 均可共存；重复写入 HEX 61 报 1062。”
- R4 检查对本轮 S1–S10 同时核对：源 SQL 与实测证据 SQL 完全相同、每步 errno/rows 与预期一致、probe 的 `errno_ok/rows_ok` 无 False；S1 摘要必须包含三组 HEX/长度和 1062。负测“SQL 改动但旧预期未变”和“摘要丢失尾空格”均被拒绝，见 [negative-tests.txt](r4/negative-tests.txt)。
- S1–S10 的 R3 场景证据保持原样；R4 另用封存快照 [r3-scenarios-snapshot.json](r4/inputs/r3-scenarios-snapshot.json) 在独立新目录重放 10 个场景、137 步全部匹配，结果见 [replay-results.json](r4/replay-results.json)。R2 场景路径同步为修正后的 R3/R4 生成版本，R2 ZIP 本身保留不改。

### 2. `--proof` 判据标记与紧凑入口

- `_evidence_lines` 现按 `(branch_id, run, seq)` 保持完整上下文，并在每条证据行增加 `is_criterion`、`is_target`；`evidence.branches[]` 给出每个分支的紧凑 `claim_review`（`target_facts/target_steps/criteria_steps/basis/reviewed/source`）。
- `is_criterion=true` 只对 `citation=behavior`、判据在 `criteria_steps` 中、且该步有显式 `expect_errno/expect_rows` 并匹配的行成立；历史失败、前置、对照、pending/candidate 分支不会被当作有效判据。
- 全量集合验收 [r4_proof_flags.py](tools/r4_proof_flags.py)（相对 sprint 根）退出 0：19,730 个唯一引用中 2,564 个判据标记、2,610 个 target 标记与分支集合完全一致；BINARY `--proof --citation behavior` 现在是 26 步/10 判据（R4 新分支后），CREATE TABLE 是 367 步/69 判据；分页、过滤、空结果、run+branch 反查均通过。
- BINARY/VARBINARY 因子表从 32 行拆为 **41 个事实行**，字段拆开为 `branch_citation`、`fact_citation`、`criteria_refs`、`observation_refs` 等；事实级 behavior 只依据同对象/同条件/同读回的显式判据。22 个事实为 behavior、19 个为 observed、0 个 candidate；原 8 个 behavior 因子的旧/新差异见 [binary-factor-differences.tsv](r4/binary-factor-differences.tsv)（B01 零交集、V08 错对象均被拆开并以 R4 新运行补测），5 个原候选 B07/B15/B16/V11/V16 均已实测并追加为 behavior 分支（B16/V16 分别区分 VIRTUAL 与 STORED）。
- 速查表：[output/r4/binary-varbinary-factors.tsv](r4/binary-varbinary-factors.tsv) / [.md](r4/binary-varbinary-factors.md)；R3 同名文件已同步修正，R3 ZIP 中保留历史版本。

### 3. DROP TRIGGER#B5

- 旧 proves 写“a=100 的行仍为 1 行”与旧第 47 步实测 `COUNT(*)=0` 不符；根因是 BEFORE INSERT 触发器把 `NEW.a=100` 改成 7。R4 已更正旧表述并保留旧档案，新增 `work/evidence/R4/drop-trigger/trigger-tx.json`（19 步，`probe-20261216T060755Z-1d3e99`）作为独立判据：无 DDL 事务 ROLLBACK 后表为空；有 DROP TRIGGER 的事务 ROLLBACK 后 `(id=2,a=7)` 保留、触发器消失、随后 `(3,100)` 保留 100。B5 已改为 behavior，并保留并发场景为缺口。

## 三、首周基础语法补强

- **DML 6 个原无 behavior 条目**：SELECT LOCKING READ（2 分支，仅单会话短事务，无并发压测）、DUAL（2）、SET OPERATIONS（2，EXCEPT/INTERSECT 1064 版本排除）、SUBQUERIES（2，引用 R3 子查询同义判据避免重复计数）、QUANTIFIED SUBQUERY（2）、VALUES（3，独立 VALUES 排序观察与明确外层 ORDER BY 保证分开），共 13 个新分支。
- **DDL 5 个原无 behavior 条目**：ALTER PROCEDURE、DROP PROCEDURE、DROP FUNCTION (STORED)、DROP EVENT、DROP DATABASE，各 2 个分支，共 10 个。全部只用一次性隔离实例中本轮创建的临时对象；DROP DATABASE 只删本轮临时库，未碰系统库；DROP EVENT 全程保持调度器关闭；未创建真实可加载函数。
- **仍无 behavior 的 DDL 条目 11 个**及条件（详见 [coverage-gaps.tsv](r4/coverage-gaps.tsv)）：ALTER INSTANCE（keyring/TLS/binlog 加密/redo 风险）、ALTER/CREATE/DROP LOGFILE GROUP（NDB）、ALTER/CREATE/DROP SERVER（FEDERATED 外部连接）、ALTER/CREATE/DROP TABLESPACE（keyring/undo/NDB/文件路径）、DROP FUNCTION (LOADABLE)（无 UDF 共享库）、DROP SPATIAL REFERENCE SYSTEM（系统 SRS 属破坏性）、DROP TABLESPACE（undo 清空/NDB/并发）。
- 模型使用说明见 [model-usage-guide.md](r4/model-usage-guide.md)：包含类型、DDL、DML、版本排除、候选五类查询例子，以及如何读 `is_criterion/is_target`、`evidence.branches`、`fact_citation` 和 `coverage-gaps.tsv`。不要用官方章节链接代替测试结果。
- 覆盖缺口：当前类型 37/37、DML 42/42、DDL 36/47 至少有 1 个 behavior 分支；全部 258 条目中 125 个暂无 behavior，分类为管理 70、复合语句 20、DDL 11、复制 10、事务与锁 8、工具 4、预处理 2。明细见 [coverage-by-entry.tsv](r4/coverage-by-entry.tsv)、[coverage-gaps.tsv](r4/coverage-gaps.tsv)、[coverage-by-category.tsv](r4/coverage-by-category.tsv)。

## 四、档案保护与 R4 重放

- 新工具 [r4_replay.py](tools/r4_replay.py) 只写入 `work/evidence/R4/replay/` 新目录；目标已存在即拒绝覆盖；逐场景校验步数完整、SQL/errno/行预期、`errno_ok/rows_ok`、输出文件确实落盘、服务端版本/构建；首次运行 10 场景/137 步全部匹配后拒绝再次覆盖。负测使用临时副本，覆盖拒绝、缺失步骤、SQL 不同、flag 失败、预期码不同的用例见 [negative-tests.txt](r4/negative-tests.txt)。
- `probe.py` 在预期不符时退出码可能仍为 0，只在 JSON 中写 flags；R4 的 runner/负测/场景校验都显式检查 flags，未把退出码 0 当成通过。
- 419 份基线未变；R1/R2/R3 旧登记未变；R4 运行单独登记；R1/R2/R3 ZIP、历史交接和独立评审目录保留。

## 五、验收命令与退出码

完整命令见 [commands.tsv](r4/commands.tsv)（26 条，全部 exit **0**；其中 `r4_replay.py` 只运行一次并拒绝覆盖，后续为验证命令）。关键结果：

- `python3 -B tools/check.py` → **0**（258 cards、1,646 branches、634 evidence、419 baseline + 215 new R1–R4）
- `python3 -B tools/lint_work.py` → **0**（problems 0，warnings 0）
- `python3 -B tools/r4_proof_flags.py` → **0**
- `python3 -B tools/r4_scenario_checks.py` → **0**
- `python3 -B tools/r4_scenario_negative.py` → **0**
- `python3 -B tools/r4_replay_negative.py` → **0**
- `python3 -B tools/r4_binary_factor_check.py` → **0**（41 行、22 behavior 事实、19 observed、8 个差异行）
- `python3 -B tools/r4_coverage.py` → **0**
- `python3 -B tools/r3_evidence_coverage.py` → **0**（19,730 引用；2,531 个 R2 缺失项仍全部可回）
- `python3 -B tools/r3_scenario_checks.py` / `r3_scenario_negative.py` → **0**
- `python3 -B tools/r2_filter_checks.py` / `r2_classify_negative.py` / `r2_scenario_checks.py` → **0**
- `python3 -B tools/r1_cli_checks.py` / `r1_question_checks.py` / `r1_negative.py` → **0**

## 六、交付包与未完成项

- 新包：`mysql-8022-sprint8022-r4.zip`；R3/R2/R1 包保留不覆盖。
- 未完成/遗留：69 个 pending（事务与锁 48、管理 15、预处理 6，涉及 30 条目）仍未清零；777 observed、12 restricted、119 candidate 保持原级；6 个条目只有候选（ALTER/DROP LOGFILE GROUP、ALTER/DROP SERVER、RESTART、SHUTDOWN）。DDL 11 个无 behavior 条目及管理/复制/复合语句等长尾缺口见覆盖表；空间/子查询/DDL 的旧 observed 分支未批量升级。未扩展白盒、非 root 权限、复制拓扑、实例启停、插件/组件安装或异常回放。
- R3 旧 `r3_scenario_runner.py` 仍指向封存路径，不应重跑；后续复跑请使用 `r4_replay.py` 的独立目录/拒绝覆盖方式或新建版本目录。
- 下一轮优先：按覆盖缺口补管理/复制/复合语句和 DDL 受限条目；清理 DROP TRIGGER 之外仍有旧证据矛盾的 observed 分支；把事实级二进制表继续扩展到类型长度/字符集组合；保持 pending 69 的边界，逐步逐条绑定判据。
