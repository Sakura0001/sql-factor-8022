# MySQL 8.0.22 SQL 测试因子知识库 · 首周深化版 R2 交付说明

2026-12-16。本轮按 `reviews/deepseek-loop/R1-637338b2b823/` 复核返工。只修改 `sprint8022/` 并新增 R2 版本化交付包；R1 包、旧 ZIP、旧证据、独立评审目录与既有 419 份基线均未修改。

## 一、最终计数与前后对照

| 指标 | R1 | R2 |
|---|---:|---:|
| 条目 | 258 | 258 |
| 语法分支 | 1,598 | 1,598 |
| 分支状态 verified / observed / candidate | 1,428 / 51 / 119 | 1,428 / 51 / 119 |
| 可引用分级 behavior / pending / observed / restricted / candidate | 689 / 0 / 778 / 12 / 119 | 620 / 69 / 778 / 12 / 119 |
| 有可引用行为条目的条目 | 125 | 112 |
| 含待核分支的条目 | — | 30 |
| 有深化证据的条目 | 252 | 252 |
| 证据文件 | 527 | 577 |
| 证据步骤 | 25,100 | 26,231 |
| R1 基线文件（只读） | 419 | 419，SHA-256 全部保持不变 |
| 新运行登记 | 108（R1） | 108（R1）+ 50（R2） |

- R2 没有把任何 R1 的 observed/restricted/candidate 分支自动升级为 behavior；全部 778 observed、12 restricted、119 candidate 保持原级。R1 的 689 个 behavior 中，620 个在 R2 重新确认，69 个改为 pending（待核）。
- 手工/专项复核 293 个分支：高/中频类型 55、其余类型 62、DDL 21、高频 DML 20、其余 DML 61、读回判据专项 35、旧矛盾分支 35（按复核分组统计含 39 个分支）。其余 330 个 behavior 由“目标步骤有显式 expect_errno/expect_rows 且匹配”的 R2 规则确认。
- 69 个 pending 全部来自事务与锁（48）、管理（15）、预处理（6）；类型、DDL、DML 的 pending 已全部复核完成。pending 不计入 behavior，查询时必须使用 `--citation pending` 或 `--status` 明确取用。
- 分支级 claim 复核明细见 [claim-review.tsv](r2/claim-review.tsv)、[pending-review.tsv](r2/pending-review.tsv)、[highfreq-review.tsv](r2/highfreq-review.tsv)、[old-conflict-review.tsv](r2/old-conflict-review.tsv)。

## 二、筛选口径修复（任务 1）

`lookup.py` 的 `--citation`、`--status`、`--branch`、`--run` 现在同时作用于条目命中、`detail.branches`、条目分页、证据步骤与 `referenced_by`；无匹配时返回明确的 `count=0`、空 `items`、空 `evidence` 和 `filter`/`note`。无过滤时保留全量上下文。

实测（`python3 -B tools/r2_filter_checks.py`，exit 0）：

| 查询 | R1 问题 | R2 结果 |
|---|---|---|
| `BINARY --branches --proof --citation behavior` | detail 混入 6 个 observed | count 1，detail.branches 仅 1 个 behavior，证据 10 步全部 behavior |
| `BINARY --branches --proof --citation observed` | — | count 1，detail.branches 6 个 observed，证据 33 步 |
| `BINARY --branches --proof --citation pending` | — | count 0、空证据、明确 note |
| `SHUTDOWN --citation behavior` | 返回 4 个 candidate | count 0、空 items、空证据 |
| `SHUTDOWN --citation candidate` | — | count 1，detail.branches 4 个 candidate，证据 0 |
| `ALTER TABLE PARTITION --citation behavior` | — | count 1，10 个 behavior，证据 128 步；`--citation observed` 为 1 个 observed、4 步 |
| `SET` 两种身份 | — | `SET` 命中 2；数据类型 1、管理 1，不串 |

同一脚本还覆盖 status/citation 组合、分支正反例、run_id 与路径的 seq 过滤、step 分页和条目分页；正反例均通过。

## 三、目标事实与独立判据（任务 2）

- 每个 behavior 分支都有 `claim_review`：`verdict=behavior`、`target_facts`、`target_steps`、`criteria_steps`、`basis`、`reviewed_by`；`check.py` 会校验 criteria 步骤确为已引用步骤、有显式 expect_* 且 errno_ok/rows_ok 未失败。仅有对照步骤判据、目标判据缺失、旧 citation=behavior 残留都不会继续保留 behavior。
- `13-TINYINT#B3`（写 5/127、ZEROFILL 读回/metadata/函数行为）已按目标判据拆分：旧 A/tinyint 只有一个对照负例判据，不能支撑整个分支；现为 **pending**，说明写入/读回/元数据需独立判据。类似旧标签不作数的分支共 69 个，统一进入 pending。
- 35 个涉及原分歧的分支全部复核；35 个分支的替换判据、目标步骤、依据见 `old-conflict-review.tsv` 与 `claim-review.tsv`。BINARY/VARBINARY 已恢复 behavior 并要求 R1 独立复测的显式行判据；VARBINARY 唯一索引另补 R2 最小复测。
- 读回判据专项复核 35 个分支：剔除了“CREATE TABLE t_col 却读 t_key3”等无关读回；对有对应对象的新读回（如 t_col 列属性、t_idx 索引、t1 生成列、tt_like 临时表、e_def 事件、f_min/f_chr 例程、AUTO_INCREMENT 会话、CREATE DATABASE 属性等）绑定到正确目标并补了 13 个 R2 读回运行。
- 新增 R2 证据 50 个（types 5、types-rest 6、dml 4、dml-rest 15、ddl 7、readback 13），全部为 MySQL 8.0.22 隔离实例（构建哈希一致）并独立登记在 [evidence-r2.tsv](evidence-r2.tsv)。新增 spec 源文件移到 `work/specs/R2/`，不混入证据目录。
- R2 分类负向测试见 [negative-tests.txt](r2/negative-tests.txt)：只给对照步骤判据、撤掉目标判据、旧标签仍存在三种副本改动后，目标分支均不再保留 behavior（exit 0）。

## 四、内容与用户视角检索（任务 3）

- 类型、DDL、DML 内容继续补强：R2 新增 50 个证据运行，主要覆盖整数/小数/字符/日期时间/JSON/空间/大对象边界、CREATE/ALTER TABLE、索引、生成列、外键/CHECK、INSERT/UPDATE/DELETE/REPLACE/LOAD/CALL/UNION/WITH/SELECT/WHERE/JOIN。所有新增运行只做隔离实例的常规安全 SQL，未做实例启停、复制拓扑、插件/组件安装、特殊权限或异常退出回放。
- 提供 12 个用户视角检索场景：[retrieval-scenarios.md](r2/retrieval-scenarios.md) 与 [retrieval-scenarios.tsv](r2/retrieval-scenarios.tsv)，覆盖 BINARY/VARBINARY、INT、DECIMAL、CHAR/VARCHAR、CREATE TABLE、ALTER TABLE、生成列/索引、INSERT/ODKU、UPDATE/DELETE、SELECT WHERE/JOIN、EXCEPT/INTERSECT 版本排除、NDB 环境未知。每行给出变化方向、候选 SQL、适用条件、可引用结果、证据路径和缺口。
- `tools/r2_scenario_checks.py` 校验 12 个场景（10 个分支型场景 + 版本排除 + 环境受限场景）通过；场景中的可引用分支均为 behavior，证据步骤均有显式判据。
- 复核读回时发现并记录两处旧观察需按 8.0.22 实测解释：`13-SET#B1` 非严格模式写 `'a, b'` 实际落 `'a'` 并告警 1265；`13-SMALLINT#B4` 的 `SHOW CREATE` 显示宽度归一化。相应表述已进入 claim target_facts/unknown。

## 五、验收命令与退出码

最终命令与退出码见 [commands.tsv](r2/commands.tsv)。关键结果：

- `python3 -B tools/check.py` → **0**（258 cards、1,598 branches、577 evidence、419 baseline + 158 new R1/R2）
- `python3 -B tools/lint_work.py` → **0**（problems 0，warnings 0）
- `python3 -B tools/r2_filter_checks.py` → **0**
- `python3 -B tools/r2_classify_negative.py` → **0**
- `python3 -B tools/r2_scenario_checks.py` → **0**
- `python3 -B tools/r1_cli_checks.py` → **0**（252 执行条目、159 缺口条目、6 纯候选）
- `python3 -B tools/r1_question_checks.py` → **0**（10/10）
- `python3 -B tools/r1_negative.py` → **0**（rows/错绑 seq/删除条目三副本检查内部均 exit 1）
- R2 新包解压后 check、lint、筛选、场景、R1 CLI、问题检查均通过，记录见 [zip-verify.txt](r2/zip-verify.txt)。

## 六、交付包与未完成项

- 新版本包：`mysql-8022-sprint8022-r2.zip`；R1 包 `mysql-8022-sprint8022-r1.zip` 与更早的完整包保留不覆盖。
- 未完成/遗留：
  - 69 个 pending 分支（事务与锁 48、管理 15、预处理 6；涉及 30 个条目）仍待核，不作为行为结论；需要下一轮逐条绑定目标判据或补测。
  - 778 个 observed 分支、12 个 restricted 分支、119 个 candidate 分支保持原状态；6 个条目只有候选（ALTER/DROP LOGFILE GROUP、ALTER/DROP SERVER、RESTART、SHUTDOWN）。
  - 尚未做的环境类：非 root 权限矩阵、binlog/GTID 复制实例、真实 NDB/FEDERATED、实例启停、插件/组件安装、异常退出线索的自动回放；这些不影响本轮常规 SQL 场景。
  - 内容类缺口：JSON 多值索引/大对象聚合、空间成员数与 SRS 度量、LOAD DATA 超大包/字符集组合、复杂相关子查询优化、并发隔离级别与锁等待，详见各条目 unknown 与 `output/delivery-next.tsv`。
- 旧包、旧证据、R1/R2 独立登记、419 份基线摘要与审查目录均保留；R2 未修改旧封存证据。
