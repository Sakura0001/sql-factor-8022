# MySQL 8.0.22 SQL 测试因子知识库 · 首周深化版 R1 交付说明

2026-12-16。本轮按 `reviews/sprint8022-20261216/` 独立复核返工，只修改 `sprint8022/` 并新增版本化交付包；旧 ZIP、旧证据、独立评审目录、旧知识库与进度台账均未修改。

## 一、最终计数与审计前后

| 指标 | R1 前（独立复核快照） | R1 后 |
|---|---:|---:|
| 条目 | 258 | 258 |
| 语法分支 | 1,527 | 1,598 |
| 分支状态 verified / observed / candidate | 1,356 / 52 / 119 | 1,428 / 51 / 119 |
| 可引用分级 behavior / observed / restricted / candidate | 未分级 | 689 / 778 / 12 / 119 |
| 有深化证据的条目 | 252 | 252 |
| 有可引用行为的条目 | — | 125 |
| 仅有执行观察的条目 | — | 127 |
| 仅文档候选的条目 | 6 | 6 |
| 基础样例条目（旧 93 条） | 93 | 93 |
| 无基础样例但有深化证据 | 159 | 159 |
| 证据文件 | 419 | 527 |
| 证据步骤 | 20,496 | 25,100 |
| 全库预期不符步骤 | 141 | 141 |
| 无显式判据的 verified 分支 | 1,025 | 725 |
| 任务状态（含可引用行为 / 仅观察 / 仅候选） | 全部“待补齐和复核” | 125 / 127 / 6 |

- 527 个证据文件 = 独立复核的 419 个只读基线 + 108 个 R1 新运行；419 个基线文件的 SHA-256 已按 `output/evidence-baseline.tsv` 校验保持字节不变，新运行在 `output/evidence-r1.tsv` 独立登记。
- `verified` 只表示执行过；只有 `citation=behavior`（689 个分支）有显式 expect_rows/expect_errno 且无未决矛盾，才可作为行为结论引用。详细差异见 `output/r1/audit-before-after.json`。

## 二、A 先修实错（13-BINARY 与 VARBINARY）

- 修正 `13-BINARY` 分支 1 的 proves/observe/variations/card：BINARY(4) 的 HEX=61000000 对 `'a\0\0'`（3 字节）比较为 **0**，对 `'a\0\0\0'`（4 字节）比较为 **1**；NULL 行比较为 NULL，不能概括为 0。原始第 12 步与独立复测一致，旧错误说明已更正。
- 独立复测：`work/evidence/R1/A/binary-varbinary-formal.json`（显式断言全部通过），复核 VARBINARY(4) 不补齐：HEX=6100 对 `'a\0'` 为 1、对 `'a\0\0'` 为 0，NULL 比较为 NULL。VARBINARY 结论不从 BINARY 外推。
- 旧证据 `work/evidence/A/binary.json` 未改，旧判据保留在原始步骤中。

## 三、B 分支分级与预期不符处置

- 全库 141 条预期不符已分流，见 `output/r1/disagreement-triage.tsv`：
  - 88 条未被任何分支 evidence 引用，标记 `unreferenced_raw_record`，只保留原始档案，不作为可引用证据；
  - 53 个被引用步骤、56 条分支引用：`expected_errno_corrected` 36、`expected_rows_corrected` 7、`branch_claim_corrected` 1、`representation_only` 9；无 `unresolved` 引用记录。
- 35 个 verified 分支引用的 49 个不同失败步骤已逐项复核（另有 3 个 observed 分支引用 4 个步骤）；逐分支、逐步骤的 role/expected/actual/disposition/basis/recheck 见 `output/delivery-mismatch-review.tsv`、`output/r1/mismatch-refs-r1.tsv` 和 `output/r1/mismatch-steps.tsv`。
- 新增 R1 证据对这些分支做带显式判据的独立复测；旧 evidence 与旧 expected 均未覆盖。发现并修正的分支派生说明包括 15.2-CORRELATED-SUBQUERY 分支 2 的 DELETE 后剩余行（应剩 column1=5、7，而非 9）与 15.2-DERIVED-TABLE 分支 2 的 action 分组列。
- 1,025 个无显式判据的 verified 分支不再自动算行为验证；R1 后仍有无显式判据的 verified 分支 725 个，但只有经复核/新显式断言的分支才升级为 behavior。正确负例（错误码本身写错但实际仍为拒绝）按新判据保留，未误杀。

## 四、C 模型取证命令

`lookup.py` 扩展（兼容原有 `--branches`、`--proof`、`--search`、`--category`）：

```sh
python3 -B lookup.py 15.1-ALTER-TABLE-PARTITION --branches --proof --step-limit 50
python3 -B lookup.py --branch 13-BINARY#B1 --proof --step-limit 200
python3 -B lookup.py --run probe-20261216T034325Z-0ae4a7 --seq 9
python3 -B lookup.py --run work/evidence/A/binary.json --seq 12
python3 -B lookup.py SET --category 数据类型
python3 -B lookup.py SET --category 管理
```

- `sample_steps` 保留旧 93 个基础样例并单独标注；`evidence.steps` 返回深化实测的原始 SQL、conn、errno、message、warnings、rows、columns、affected、expect_*、errno_ok/rows_ok、proves、review 处置与 role。
- 支持条目 ID、稳定分支 ID（`ID#B序号`）、run_id 或路径、seq 单值/列表/区间；`--status`、`--citation` 过滤；`--step-limit`/`--step-offset` 分页。
- `tools/r1_cli_checks.py` 全量遍历 252 个有执行证据条目、159 个无基础样例但有深化证据的条目、6 个纯候选条目，并检查 ALTER TABLE PARTITION、SET 两种身份、BINARY NULL/比较、运行查询、分支查询和分页。结果：PASS（exit 0）。ALTER TABLE PARTITION 现返回 11 个分支（原 9 个 + R1 新增 2 个）且证据非空。

## 五、D 交付修正与完整性

- 网页统计、分类筛选和 jobs.jsonl 状态已同步：基础样例、深化实测、可引用行为分开统计；页面筛选增加“有基础样例/有深化实测/含可引用行为/仅文档候选”。
- 交付表拆开：`delivery-branch-verified.tsv`、`delivery-branch-observed.tsv`、`delivery-branch-candidate.tsv`；另有 citation 级 `delivery-citation-behavior.tsv`、`delivery-citation-observed.tsv`、`delivery-citation-restricted.tsv`、`delivery-citation-candidate.tsv`。`delivery-branch-unverified.tsv` 保留为候选分支兼容入口，不再混入 observed。
- 稳定性缺陷线索只在 `delivery-defects.tsv` 归档，不纳入自动回放；本轮未启动/停止实例、未做复制集群、组件安装或特殊权限变更。
- 副本注入测试 `tools/r1_negative.py`：clean check exit 0；单改基线 evidence rows -> check exit 1；把分支证据改绑到另一个已存在 seq -> check exit 1；删除 work 条目 -> check exit 1。均拒绝。详见 `output/r1/negative-tests.txt` 与 `output/r1/commands.tsv`。

## 六、E 内容补强与检索验收

- 内容补强覆盖 37 类型、47 DDL、42 DML 中高频条目：分支由 1,527 增至 1,598（+71 个新分支），behavior 由 328 增至 689（+361），新运行 108 个。类型重点包括 INT/DECIMAL/FLOAT/DOUBLE/CHAR/VARCHAR/日期时间/JSON/BIT/TEXT/BLOB；DDL 重点包括 CREATE TABLE、ALTER TABLE、ALTER TABLE PARTITION、DROP/RENAME/TRUNCATE、索引/视图/约束/生成列；DML 重点包括 INSERT/UPDATE/DELETE/REPLACE/LOAD DATA/LOAD XML/CALL/DO/HANDLER/UNION/WITH/SELECT WHERE/JOIN。
- 177(现 182) 条 action 与引用 SQL 不逐字相同的 verified 分支已分类：template 96、multi_statement 55、annotated 29、misbound 2。结果见 `output/r1/action-not-literal-review.tsv`、`output/r1/branch-step-roles.tsv`、`output/r1/action-not-literal-summary.json`。2 条明显错挂分支均已降为仅观察（15.2-SELECT#B4、15.7-SET-NAMES#B4；另 15.7-FLUSH#B4 也无 target 步骤，同样只作观察）。
- 10 个来自真实使用的中文检索问题及命令见 `output/r1/retrieval-questions.tsv`；可执行检查 `tools/r1_question_checks.py` 为 PASS 10/10，覆盖 INT 越界、CHAR 尾空格、ALTER TABLE 组合、ODKU affected、NOWAIT 锁、递归 CTE 深度、SET NAMES/SET CHARACTER SET、BINARY 反例、EXCEPT 版本排除和 NDB 纯候选未知。

## 七、F 复跑、打包与剩余项

- 复跑命令与退出码：`output/r1/commands.tsv`（13 条工具命令全部 exit 0）。新包 `mysql-8022-sprint8022-r1.zip` 已生成；解压后 `tools/check.py`、`tools/lint_work.py`、`tools/r1_cli_checks.py`、`tools/r1_question_checks.py` 均 exit 0，见 `output/r1/zip-verify.txt`。
- 仍未验证：119 个 candidate 分支（集中在 NDB/FEDERATED、复制/组复制、启停、组件/插件、特殊权限和崩溃恢复）、12 个 restricted 分支（连接异常/服务异常线索）、778 个仅观察分支；6 个条目仍只有候选分支（ALTER/DROP LOGFILE GROUP、ALTER/DROP SERVER、RESTART、SHUTDOWN）。
- 下一轮优先：非 root 权限矩阵、binlog/GTID 实例上的复制语句、一次性实例的 RESTART/SHUTDOWN、真实插件/组件安装、JSON 多值索引与多值上限重跑、并发锁/隔离级别组合。详见 `output/delivery-next.tsv`。
- 独立评审目录 `reviews/sprint8022-20261216/` 仅作为只读输入复制到 `output/r1/inputs/`，未被修改；旧包 `mysql-8022-sprint8022-full.zip` 保留不覆盖。
