# MySQL 8.0.22 因子库审查与下一步计划

2026-12-21 · 本地工作区 · [逐主题清单](topics.csv) · [统计脚本](audit.py) · [原计划](../plan-ddl-dml-dql.md)

**第一轮先纠正会生成错误 SQL 或错误预期的条目，再做表、索引和约束 7 个主题。** DML 优先核对写入后的真实状态。DQL 先补结果集断言。事务、锁和诊断跟着这三类一起做。权限只保留运行前提。

## 1. 直接影响测试正确性的缺陷

| 优先级 | 位置与问题 | 修正和验收办法 |
|---|---|---|
| P0 | [CREATE TABLE](../../../docs/sql-8022/ddl/15.1-CREATE-TABLE.md) 第 17、41、87、103 行将分区上限写为 1024，第 104 行只给出 4096 列通用上限 | [8.0.22 源码](https://github.com/mysql/mysql-server/blob/mysql-8.0.22/sql/sql_const.h#L101-L102)与[分区限制](https://dev.mysql.com/doc/refman/8.0/en/partitioning-limitations.html)给出的非 NDB 单表分区上限为 8192，含子分区。[列数限制](https://dev.mysql.com/doc/refman/8.0/en/column-count-limit.html)区分服务器 4096 与 InnoDB 1017，另受行大小等限制。更新所有引用和生成边界，超大对象只做静态候选，不能把资源不足误报为语法上限。 |
| P0 | [UPDATE](../../../docs/sql-8022/dml/15.2-UPDATE.md) 第 14 行和[多表 UPDATE](../../../docs/sql-8022/dml/15.2-UPDATE-MULTI-TABLE.md) 第 12 行都把别名写在 PARTITION 前，后者第 54 行又将该顺序列为负例 | 正例统一为 `t PARTITION (p0) AS a`。核对 [R1 步骤 43、45、47](../../../sprint8022/work/evidence/R1/E-dml/r1-update-multi.json) 和 [E2 步骤 74](../../../sprint8022/work/evidence/E2/update-delete-extra.json)。正序单表和多表均成功，逆序均有 1064 记录。单表 DELETE 单独核对，不套用此修正。 |
| P0 | [窗口查询](../../../docs/sql-8022/dml/15.2-SELECT-WINDOW.md) 第 24 行把默认帧写为一条规则，第 105 行 B2 将正例展示为 behavior | 按[窗口帧规则](https://dev.mysql.com/doc/refman/8.0/en/window-functions-frames.html)区分窗口内无排序时的整分区和有排序时截至当前同值组的默认帧。固定重复值和 NULL，对比整分区、默认帧、显式 ROWS 和 RANGE。B2 只绑定[未定义窗口名 3579 的负例第 6 步](../../../sprint8022/work/evidence/R1/B-query/window-unknown-name.json)，命名窗口和内联窗口结果等价须另设断言。 |
| P0 | [创建索引 B1](../../../docs/sql-8022/ddl/15.1-CREATE-INDEX.md) 展示成功建索引，唯一绑定判据为[重名错误 1061 第 83 步](../../../sprint8022/work/evidence/B/create-index.json)。[冲突更新 B1](../../../docs/sql-8022/dml/15.2-INSERT-ON-DUPLICATE-KEY-UPDATE.md) 只绑定[第 18 步成功码](../../../sprint8022/work/evidence/R1/E-dml/r1-insert-odku.json) | 把成功、失败、元数据、行值、影响行数按事实拆开。复用相邻步骤前确认同一初态和结果有独立预期。无判据时显示观察，不能从一个分支标签推断全部结论。 |
| P1 | [IN 子查询](../../../docs/sql-8022/dml/15.2-IN-SUBQUERY.md) 第 15、58、59 行把过滤行数、表达式真值、标量与行构造混写 | 将“含 NULL 时 NOT IN 恒为空集”限定到标量 WHERE、固定右集等适用范围。分别检查匹配、未匹配、左值 NULL、右集空和含 NULL，投影真值与过滤后的主键分开断言。行构造另列。参考 [ALL 与 NOT IN](https://dev.mysql.com/doc/refman/8.0/en/all-subqueries.html)。 |
| P1 | 待补项与已有材料重叠。[外键](../../../docs/sql-8022/ddl/15.1-FOREIGN-KEY.md) 第 265 行称无证据，B9 已有两份受限记录。窗口 B8 已有 DISTINCT 观察，第 124 行仍写未展开。[锁定读](../../../docs/sql-8022/dml/15.2-SELECT-LOCKING-READ.md) 第 128、129 行重复 | 按事实、条件和证据阶段去重。区分未执行、已有观察、缺独立断言、环境受限。保留 restricted 级别，排除出普通回归。 |

## 2. 实际覆盖与证据质量

[W02 任务表](../tasks.jsonl)、[W00 目录](../../../breadth-8022/data/catalog.jsonl)和[阅读索引](../../../docs/sql-8022/index.jsonl)的 221 个语句主题 ID 一致。以 W02C 的 25 个查询 ID 从 DML 中划出 DQL，锁定读只计一次。下表按现有分支统计，分母没有包含尚未设计的组合。

| 模块 | 主题 | 分支 | behavior | 绑定预期行 | 只绑定成功码 | 含错误码且无预期行 | observed 中引用步骤均无显式预期 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DDL | 47 | 346 | 200 | 73 | 74 | 53 | 95 / 112 |
| DML 写 | 17 | 188 | 177 | 75 | 67 | 35 | 7 / 8 |
| DQL 读 | 25 | 175 | 87 | 64 | 1 | 22 | 84 / 88 |
| 常用事务和锁 M1 | 9 | 49 | 9 | 2 | 0 | 7 | 3 / 4 |
| 会话、诊断、预处理 M2 | 10 | 65 | 2 | 2 | 0 | 0 | 48 / 49 |

按 [R6 引用规则](../../../sprint8022/output/r6/model-usage-guide.md)，前三种判据列互斥，合计为 behavior。只看 `claim_review.criteria_steps` 绑定的 `expect_rows` 和 `expect_errno`，没有把其他位置的结果自动升级为判据。错误码可以充分证明负例。只有成功码也可能足以证明语法接受，但不足以证明行集、结构或并发效果。最后一列检查 observed 的所有 evidence 引用步骤。CSV 的“无引用”指 evidence 未列步骤，不能据此断言其他库没有运行记录。

- **DDL** 有 431 条手册增补，全部为 documented_manual，behavior_refs 均为空，不能加进 R6 分支数。ALTER TABLE 的 19 个 behavior 中 16 个只绑定成功码。DROP INDEX 为 2/7，CREATE TRIGGER 为 3/7。
- **DML** 多表 UPDATE 9/9、多表 DELETE 10/10，但两者各有 5 个只绑定成功码的分支。UPDATE B11、DELETE B9/B13 已有并发观察，可先审现存步骤。冲突更新和 UPDATE 的 CLIENT_FOUND_ROWS 对照仍缺。
- **DQL** 88 个 observed 都有可定位步骤。窗口 1/8、分组 3/7，这两个主题均没有绑定预期行的 behavior。排序分页 2/7、锁定读 2/9。优先补独立预期，避免只重复采集输出。
- **事务与锁** 排除 XA 和实例备份锁，保留完整保存点与解锁流程。33 个 pending 中应先核 COMMIT、ROLLBACK（各 0/5 behavior）。[事务示例](../../../docs/sql-8022/tx-scenarios.md)可提供初态、两会话顺序、超时和清理步骤。锁定读的并发观察与单会话判据要分开。

## 3. 下一步执行顺序

下表为建议拆分，沿用现有稳定 ID。D01 的[派工记录](../D01/dispatch.json)仍为 prepared，本次未派工。先做 24 个高频 DDL、11 个写入、25 个查询；其余 23 个 DDL 和 6 个 DML 保留在 CSV 的“后置”组。M1、M2 随使用它们的模块同步验收。

| 顺序 | 范围 | 完成条件 |
|---|---|---|
| 0 | 修正上表 P0，保留原始卡片及历史证据 | 在可重建的阅读层统一修正，索引与正文一致。增加读写分类、核实状态、证据指针和剩余缺口。按判据显示结论，禁止把负例用于证明正例。 |
| D01a · 7 | 建表、改表、增删索引、生成列、CHECK、自增 | 逐项审查 86 个分支，先核 28 个只绑定成功码的分支。成功后核列定义、索引列序、约束、存量行与后续写入。失败后核结构和数据是否保持。ALTER 配合实际并发写入观察锁等待。 |
| D01b/c · 17 | 外键、分区、视图、触发器及表生命周期 | 外键保证命中父子行，视图检查多层写入，分区核目标行，触发器核副作用。区分 LIKE、CTAS、临时表、重命名、截断与隐式提交。 |
| D02a/b · 11 | INSERT 各常用形式、冲突更新、REPLACE、单多表 UPDATE/DELETE、LOAD DATA | 以重复键、NULL、严格模式、IGNORE、分区、外键和触发器做单因素对照。核行值、affected、警告、回滚残留、另一会话可见性。 |
| D03a · 7 | SELECT、WHERE、JOIN、分组、窗口、排序分页、锁定读 | 固定种子数据，给出可手算的预期行集。无序结果保留重复次数，分页加唯一排序键。并列窗口保留同值组，最终展示另排序。锁定读使用第二连接验证等待、NOWAIT、SKIP LOCKED 和释放。 |
| D03b/c · 18 | 子查询、派生表、CTE、UNION、VALUES 等 | 覆盖空集、NULL、重复、多行错误、相关性、物化、递归终止、集合去重。对照写法标明等价前提和预期差异。 |
| M1/M2 · 19 | 事务、保存点、隔离、表锁，SET、字符集、SHOW、EXPLAIN、SQL 预处理 | 双会话核提交前后、回滚、快照与锁释放。记录 sql_mode、字符集和排序规则。区分执行计划与查询结果，核参数绑定与 DDL 后重准备。 |

每个高频主题至少给出常规、边界、负例或明确不适用理由。每条结论应能定位初态、前提、动作、预期、实际结果、清理及证据步骤。已有证据先复核，缺少独立预期时先设计判据，再在后续隔离验证阶段复测。权限、账户、角色、资源组和低频运维暂不扩写。函数和类型按上述场景需要补入，暂缓全量展开。

## 4. 发布一致性和复查

- 221 项全部为 document_draft，顶层没有 risk、gaps 或单独的读写分类。全库 209 条选项的 range 含“实测”，涉及的主题中有 76 个没有 behavior 分支。该统计用于筛查措辞，不能直接判定 209 条均错误。
- [W02F 旧摘要](../W02F/source-1955.sha256)与当前 118 个文件全部不符。临时副本重建发现 114 个页面及 index.jsonl 有变化，索引差异均在 statement_context.example，未波及核心 89 页。[示例导入器](../../../docs/sql-8022/statement_notes.py)取第二段 SQL，未导入新增结果章节。先处理 EXPLAIN、PREPARE、SHOW 等常用入口，保留来源和阻塞说明。当前 docs/sql-8022、breadth-work 与本次审查材料在 Git 中未跟踪，交付需要另核可重建范围。
- 本次只做静态审查和临时副本重建，没有运行数据库或修改知识库。W00 校验通过，界面测试替身通过，冻结基线 1394/1394 未变。以下命令在项目根执行，最后一行无差异即复现清单。回退本次审查只需移除新增的 core-20261221 目录。

```sh
python3 -B breadth-8022/verify.py
node breadth-8022/tools/test-ui.js
python3 -B reviews/phase2-8022/check_frozen.py
review=reviews/breadth-8022/core-20261221
python3 -B "$review/audit.py" | diff -u "$review/topics.csv" -
```
