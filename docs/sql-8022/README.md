# MySQL 8.0.22 SQL 知识文档

先按语句查基本写法和选项，再按专题找关联语句。每篇包含限制、变换、测试因子、用例入口、来源和待补项。

**[补充用例](simple-cases/README.md)**　247 组独立 SQL 设计，247 组在目标构建两轮实测通过。按 `simple_cases` 关联[完整索引](simple-cases/index.jsonl)。原始分支和函数预编译状态保持不变。

[组合复测与差异](../../reviews/breadth-8022/combination-8022/README.md) · [89 个主题与实测入口](../../reviews/breadth-8022/combination-8022/topics.tsv) · [709 分支检查设计](../../reviews/breadth-8022/combination-8022/branch-plans.jsonl) · [VALUES 查询差异](../../reviews/breadth-8022/combination-8022/values.tsv)

**核心用例**　[首批 7 个 DDL 主题](../../breadth-work/d01ar1/README.md)的用例与 86 个原分支已完成文档复核。读取索引的 `core_review` 时先看 `conditions` 和 `gaps`。[审查说明](../../reviews/breadth-8022/core-loop/D01aR1/assessment.md)列出了引用范围，新增用例尚未执行。

**核心进度**　79/79 个主题已完成文档复核，涉及 645/645 个原分支。可查[分区、外键、视图和触发器](core/d01br1/README.md)及[库表生命周期和原子 DDL](core/d01cr1/README.md)。详见[库表审查记录](../../reviews/breadth-8022/core-loop/D01cR1/assessment.md)。[INSERT 与 REPLACE](core/d02ar1/README.md)新增 6 个主题、70 个分支，见[写入审查记录](../../reviews/breadth-8022/core-loop/D02aR1/assessment.md)。[UPDATE、DELETE 与 LOAD DATA](core/d02br1/README.md)新增 5 个主题、63 个分支，见[审查记录](../../reviews/breadth-8022/core-loop/D02bR1/assessment.md)。[SELECT 与查询](core/d03ar1/README.md)新增 7 个主题、55 个分支，见[查询审查记录](../../reviews/breadth-8022/core-loop/D03aR1/assessment.md)。[子查询、派生表、UNION 与 CTE](core/d03br1/README.md)新增 12 个主题、79 个分支，见[审查记录](../../reviews/breadth-8022/core-loop/D03bR1/assessment.md)。[查询表达式与集合](core/d03cr1/README.md)新增 6 个主题、41 个分支，见[审查记录](../../reviews/breadth-8022/core-loop/D03cR1/assessment.md)。[事务、保存点与表锁](core/m1r1/README.md)新增 9 个主题、49 个分支，见[审查记录](../../reviews/breadth-8022/core-loop/M1R1/assessment.md)。[会话、诊断、预处理和计划](core/m2r1/README.md)新增 10 个主题、65 个分支，见[审查记录](../../reviews/breadth-8022/core-loop/M2R1/assessment.md)。上述进度仅指核心文档，未覆盖的语句、组合及实机验证另计。

**语句复核进度**　207/221 个主题，1295/1381 个原分支。排除用户、角色和权限管理 14 个主题、86 个分支后，范围内已全部完成文档复核。[新增 69 个主题逐支审查](core/combinations/README.md)。核心之外已补[存储例程与 CALL](core/e01r1/README.md)，见[审查记录](../../reviews/breadth-8022/core-loop/E01R1/assessment.md)。[DO、HANDLER、INSERT DELAYED](core/e02r1/README.md) 已完成[文档复核](../../reviews/breadth-8022/core-loop/E02R1/assessment.md)。[IMPORT TABLE 与 LOAD XML](core/e03r1/README.md) 完成[文档复核](../../reviews/breadth-8022/core-loop/E03R1/assessment.md)，目录内 DML 共 42/42 主题、363/363 分支。[事件 DDL](core/e04r1/README.md) 已复核 3 主题、21 分支，见[审查记录](../../reviews/breadth-8022/core-loop/E04R1/assessment.md)。[空间参考系 DDL](core/e05r1/README.md) 已复核 2 主题、11 分支，见[审查记录](../../reviews/breadth-8022/core-loop/E05R1/assessment.md)。[表空间 DDL](core/e06r1/README.md) 已复核 3 主题、16 分支，见[审查记录](../../reviews/breadth-8022/core-loop/E06R1/assessment.md)。[日志文件组 DDL](core/e07r1/README.md) 已复核 3 主题、12 分支，见[审查记录](../../reviews/breadth-8022/core-loop/E07R1/assessment.md)。[SERVER 定义](core/e08r1/README.md) 已复核 3 主题、12 分支，见[审查记录](../../reviews/breadth-8022/core-loop/E08R1/assessment.md)。[可加载函数定义](core/e09r1/README.md) 已复核 2 主题、8 分支，见[审查记录](../../reviews/breadth-8022/core-loop/E09R1/assessment.md)。[实例管理](core/e10/README.md) 已复核 1 主题、5 分支。目录内 DDL 47 个主题及 DML、查询 42 个主题均已复核，共 709 个分支。见[审查记录](../../reviews/breadth-8022/core-loop/E10/assessment.md)。[备份锁与解锁](core/e11r1/README.md) 已复核 2 主题、10 分支。见[审查记录](../../reviews/breadth-8022/core-loop/E11R1/assessment.md)。[XA START 与 XA END](core/e12r1/README.md) 已复核 2 主题、10 分支。见[审查记录](../../reviews/breadth-8022/core-loop/E12R1/assessment.md)。[XA PREPARE 与 XA RECOVER](core/e13r1/README.md) 已复核 2 主题、11 分支。见[审查记录](../../reviews/breadth-8022/core-loop/E13R1/assessment.md)。[XA COMMIT 与 XA ROLLBACK](core/e14r1/README.md) 已复核 2 主题、10 分支。见[审查记录](../../reviews/breadth-8022/core-loop/E14R1/assessment.md)。[字符集设置与两个 SHOW](core/e15r1/README.md) 已复核 3 主题、15 分支。[41 个字符集与 272 个排序规则 JSON](core/e15r1/inventory.json) · [审查记录](../../reviews/breadth-8022/core-loop/E15R1/assessment.md)。[表与列元数据](core/e16r1/README.md) 已复核 2 主题、12 分支。[审查记录](../../reviews/breadth-8022/core-loop/E16R1/assessment.md)。[表状态与缓存](core/e17r1/README.md) 已复核 1 主题、5 分支。[审查记录](../../reviews/breadth-8022/core-loop/E17R1/assessment.md)。[库和视图定义](core/e18r1/README.md) 已复核 2 主题、8 分支。[审查记录](../../reviews/breadth-8022/core-loop/E18R1/assessment.md)。[触发器定义与列表](core/e19r1/README.md) 已复核 2 主题、13 分支。[审查记录](../../reviews/breadth-8022/core-loop/E19R1/assessment.md)。[事件定义与列表](core/e20r1/README.md) 已复核 2 主题、8 分支。[审查记录](../../reviews/breadth-8022/core-loop/E20R1/assessment.md)。[存储函数与过程定义](core/e21r1/README.md) 已复核 2 主题、7 分支。[审查记录](../../reviews/breadth-8022/core-loop/E21R1/assessment.md)。[存储函数与过程状态](core/e22r1/README.md) 已复核 2 主题、9 分支。[审查记录](../../reviews/breadth-8022/core-loop/E22R1/assessment.md)。[库名与打开表](core/e23r1/README.md) 已复核 2 主题、9 分支。[审查记录](../../reviews/breadth-8022/core-loop/E23R1/assessment.md)。[状态量与系统变量](core/e24r1/README.md) 已复核 2 主题、13 分支。[审查记录](../../reviews/breadth-8022/core-loop/E24R1/assessment.md)。[引擎状态与清单](core/e25r2/README.md) 已复核 2 主题、7 分支。[审查记录](../../reviews/breadth-8022/core-loop/E25R2/assessment.md)。文档复核不代表已跑库。

**优先检索**　按 `module` 选择 DDL（47）、DML 写路径（17）或 DQL 读路径（25）。原 `category` 和路径保持兼容。核对 `risk`、`permission_precheck`、`gaps` 与 `branch_notes`。风险按示例影响分级，权限只列前提。

**文档状态**　`document_checked` 只表示 `checked_scope` 列出的内容已抽查，`document_draft` 为初稿。两者均不保证执行结果。选项中的 W00 记录未重跑。后置主题沿用原示例，W02F 环境阻塞数仅为交接自报。

**函数名称速查**　[按名称排序的 386 个目录项](function-names.jsonl)可直接按 name 或 category 提取。仅列 W00 已有预编译记录，未确认全部调用形式或运行结果。search_terms 用于检索，括号不表示参数可省略。函数签名与别名另行整理。

**语句目录**　共 221 个主题。W02F 补入 115 个复制、预处理、复合语句、管理和工具主题。模型可读取 `statement_context` 的示例、使用条件和节点到章节的映射。参见[审阅记录](../../reviews/breadth-8022/W02F/assessment.md)。主题齐备不代表已穷举所有选项或完成实测。

**DDL 专题**　[索引、分区、外键、视图与五类关联对象](ddl-scenarios.md)覆盖 20 个语句入口。按 `ddl_context` 数组中的专题 ID 去重，读取路径、观察点和出处。详见[文档简评](../../reviews/breadth-8022/W02E/assessment.md)。

**事务与锁**　17 个主题关联[五组双会话对照](tx-scenarios.md)，包含初态、顺序、观察点及结束步骤。模型读取 `tx_context`。详见[审查记录](../../reviews/breadth-8022/W02D/assessment.md)。

**SELECT 与子查询**　25 个主题各有一组 SQL 对照，文档内查找「专题对照」。另见[同表写入与物化](dml-subqueries.md)及[审查记录](../../reviews/breadth-8022/W02C/assessment.md)。模型可直接读取索引中的 `query_pair` 和 `crosscut_path`。

**DML 增补**　42 个主题已加入 W02B 的写法对照，沿用初稿的来源和证据入口。已知差异见[文档简评](../../reviews/breadth-8022/W02B/assessment.md)。例子仅作测试候选。

**DDL 增补**　另收录 [W02AR2 工作稿](../../breadth-work/w02ar2/data/branches.jsonl) 的 431 条写法与限制。含后版本、被忽略及不支持的写法。原始条目和增补分节展示，冲突处待核实。来源 SHA-256 为 `` 60c6a6e7b038cd59af8a280a741f4ab00b44c20c0b9f993bfac9f219837b5cff ``。

**初稿范围**　整理自 [W00 的项目自编内容](../../breadth-8022/README.md)。主题数包括子句和概念。文档未重新执行 SQL。手册覆盖多个 8.0 小版本，版本不明时保留待核实。

## 专题速查

- **SELECT 与连接**　[SELECT](dml/15.2-SELECT.md) · [SELECT INTO](dml/15.2-SELECT-INTO.md) · [JOIN](dml/15.2-JOIN.md) · [SELECT WHERE](dml/15.2-SELECT-WHERE.md) · [SELECT GROUP BY](dml/15.2-SELECT-GROUP-BY.md) · [SELECT WINDOW](dml/15.2-SELECT-WINDOW.md) · [SELECT ORDER BY LIMIT](dml/15.2-SELECT-ORDER-BY-LIMIT.md) · [SELECT LOCKING READ](dml/15.2-SELECT-LOCKING-READ.md) · [DUAL](dml/15.2-DUAL.md) · [PARENTHESIZED QUERY EXPRESSIONS](dml/15.2-PARENTHESIZED-QUERY-EXPRESSIONS.md) · [SET OPERATIONS](dml/15.2-SET-OPERATIONS.md) · [UNION](dml/15.2-UNION.md) · [TABLE](dml/15.2-TABLE.md) · [VALUES](dml/15.2-VALUES.md) · [WITH](dml/15.2-WITH.md) · [WITH RECURSIVE](dml/15.2-WITH-RECURSIVE.md)

- **子查询**　[SUBQUERIES](dml/15.2-SUBQUERIES.md) · [SCALAR SUBQUERY](dml/15.2-SCALAR-SUBQUERY.md) · [ROW SUBQUERY](dml/15.2-ROW-SUBQUERY.md) · [IN SUBQUERY](dml/15.2-IN-SUBQUERY.md) · [QUANTIFIED SUBQUERY](dml/15.2-QUANTIFIED-SUBQUERY.md) · [EXISTS SUBQUERY](dml/15.2-EXISTS-SUBQUERY.md) · [CORRELATED SUBQUERY](dml/15.2-CORRELATED-SUBQUERY.md) · [DERIVED TABLE](dml/15.2-DERIVED-TABLE.md) · [LATERAL DERIVED TABLE](dml/15.2-LATERAL-DERIVED-TABLE.md) · [INSERT SELECT](dml/15.2-INSERT-SELECT.md)

- **事务与锁**　[START TRANSACTION](tx/15.3-START-TRANSACTION.md) · [SET TRANSACTION](tx/15.3-SET-TRANSACTION.md) · [COMMIT](tx/15.3-COMMIT.md) · [ROLLBACK](tx/15.3-ROLLBACK.md) · [SAVEPOINT](tx/15.3-SAVEPOINT.md) · [SELECT LOCKING READ](dml/15.2-SELECT-LOCKING-READ.md) · [LOCK TABLES](tx/15.3-LOCK-TABLES.md) · [XA START](tx/15.3-XA-START.md) · [ATOMIC DDL](ddl/15.1-ATOMIC-DDL.md)

- **索引**　[CREATE INDEX](ddl/15.1-CREATE-INDEX.md) · [DROP INDEX](ddl/15.1-DROP-INDEX.md) · [CREATE TABLE](ddl/15.1-CREATE-TABLE.md) · [ALTER TABLE](ddl/15.1-ALTER-TABLE.md) · [GENERATED COLUMN](ddl/15.1-GENERATED-COLUMN.md)

- **分区**　[ALTER TABLE PARTITION](ddl/15.1-ALTER-TABLE-PARTITION.md) · [CREATE TABLE](ddl/15.1-CREATE-TABLE.md) · [ALTER TABLE](ddl/15.1-ALTER-TABLE.md) · [INSERT](dml/15.2-INSERT.md) · [UPDATE](dml/15.2-UPDATE.md) · [DELETE](dml/15.2-DELETE.md)

- **外键**　[FOREIGN KEY](ddl/15.1-FOREIGN-KEY.md) · [CREATE TABLE](ddl/15.1-CREATE-TABLE.md) · [ALTER TABLE](ddl/15.1-ALTER-TABLE.md) · [CREATE INDEX](ddl/15.1-CREATE-INDEX.md) · [TRUNCATE TABLE](ddl/15.1-TRUNCATE-TABLE.md)

- **视图**　[CREATE VIEW](ddl/15.1-CREATE-VIEW.md) · [ALTER VIEW](ddl/15.1-ALTER-VIEW.md) · [DROP VIEW](ddl/15.1-DROP-VIEW.md) · [SELECT](dml/15.2-SELECT.md)

- **相关对象**　[CHECK](ddl/15.1-CHECK.md) · [GENERATED COLUMN](ddl/15.1-GENERATED-COLUMN.md) · [CREATE TEMPORARY TABLE](ddl/15.1-CREATE-TEMPORARY-TABLE.md) · [CREATE TRIGGER](ddl/15.1-CREATE-TRIGGER.md) · [DROP TRIGGER](ddl/15.1-DROP-TRIGGER.md) · [CREATE TABLESPACE](ddl/15.1-CREATE-TABLESPACE.md)

- **复制与通道**　[CHANGE MASTER TO](replication/15.4-CHANGE-MASTER-TO.md) · [START REPLICA](replication/15.4-START-REPLICA.md) · [STOP REPLICA](replication/15.4-STOP-REPLICA.md) · [RESET REPLICA](replication/15.4-RESET-REPLICA.md) · [SHOW REPLICA STATUS](admin/15.7-SHOW-REPLICA-STATUS.md) · [SHOW REPLICAS](admin/15.7-SHOW-REPLICAS.md)

- **预处理**　[PREPARE](prepare/15.5-PREPARE.md) · [EXECUTE](prepare/15.5-EXECUTE.md) · [DEALLOCATE PREPARE](prepare/15.5-DEALLOCATE-PREPARE.md)

- **程序与诊断**　[BEGIN END](compound/15.6-BEGIN-END.md) · [DECLARE CURSOR](compound/15.6-DECLARE-CURSOR.md) · [DECLARE HANDLER](compound/15.6-DECLARE-HANDLER.md) · [SIGNAL](compound/15.6-SIGNAL.md) · [RESIGNAL](compound/15.6-RESIGNAL.md) · [GET DIAGNOSTICS](compound/15.6-GET-DIAGNOSTICS.md) · [RETURN](compound/15.6-RETURN.md)

- **管理与工具**　[SET](admin/15.7-SET.md) · [SET NAMES](admin/15.7-SET-NAMES.md) · [SHOW](admin/15.7-SHOW.md) · [SHOW WARNINGS](admin/15.7-SHOW-WARNINGS.md) · [EXPLAIN](tools/15.8-EXPLAIN.md) · [DESCRIBE](tools/15.8-DESCRIBE.md) · [HELP](tools/15.8-HELP.md) · [USE](tools/15.8-USE.md)

## 给模型的读取方法

先读 [index.jsonl](index.jsonl)，按类别、名称、别名或 ID 匹配，读取对应 path。专题允许交叉，同名函数和语句按类别分开。缺少条目不能据此推断不支持。

用例入口保留原始引用等级。仅当原分支为 `behavior` 且条件与 `proof_scope` 一致时引用对应证据。其余观察、限制、待验和候选都不能升级为实测结论。每篇文末提供查询示例。

从 [专题场景与变换](scenarios.md) 进入跨语句示例。每组给出对照写法和要观察的差异。

在项目根执行 `python3 -B docs/sql-8022/build.py` 可从 W00 重建初稿，按本机已有的 W02AR2、W02B、W02C、W02D、W02E、W02F 资料重建各类语句增补。新增内容独立保存，避免覆盖。

## DDL · 47 个主题

| 主题 | 别名与检索词 | 选项条数 | 用例入口数 |
|---|---|---:|---:|
| [ATOMIC DDL](ddl/15.1-ATOMIC-DDL.md) | 原子 DDL | 5 | 9 |
| [ALTER DATABASE](ddl/15.1-ALTER-DATABASE.md) | ALTER SCHEMA | 5 | 6 |
| [ALTER EVENT](ddl/15.1-ALTER-EVENT.md) | — | 7 | 7 |
| [ALTER FUNCTION](ddl/15.1-ALTER-FUNCTION.md) | — | 4 | 5 |
| [ALTER INSTANCE](ddl/15.1-ALTER-INSTANCE.md) | — | 5 | 5 |
| [ALTER LOGFILE GROUP](ddl/15.1-ALTER-LOGFILE-GROUP.md) | — | 5 | 3 |
| [ALTER PROCEDURE](ddl/15.1-ALTER-PROCEDURE.md) | — | 4 | 7 |
| [ALTER SERVER](ddl/15.1-ALTER-SERVER.md) | — | 7 | 4 |
| [ALTER TABLE](ddl/15.1-ALTER-TABLE.md) | 修改表 | 22 | 24 |
| [ALTER TABLE PARTITION](ddl/15.1-ALTER-TABLE-PARTITION.md) | 分区 | 9 | 11 |
| [ALTER TABLESPACE](ddl/15.1-ALTER-TABLESPACE.md) | — | 8 | 6 |
| [ALTER VIEW](ddl/15.1-ALTER-VIEW.md) | — | 6 | 7 |
| [CREATE DATABASE](ddl/15.1-CREATE-DATABASE.md) | CREATE SCHEMA | 5 | 8 |
| [CREATE EVENT](ddl/15.1-CREATE-EVENT.md) | — | 9 | 8 |
| [CREATE FUNCTION (LOADABLE)](ddl/15.1-CREATE-FUNCTION-LOADABLE.md) | CREATE FUNCTION | 4 | 5 |
| [CREATE INDEX](ddl/15.1-CREATE-INDEX.md) | 索引 | 15 | 10 |
| [CREATE LOGFILE GROUP](ddl/15.1-CREATE-LOGFILE-GROUP.md) | — | 8 | 6 |
| [CREATE PROCEDURE](ddl/15.1-CREATE-PROCEDURE.md) | — | 10 | 7 |
| [CREATE FUNCTION (STORED)](ddl/15.1-CREATE-FUNCTION-STORED.md) | CREATE FUNCTION | 6 | 7 |
| [CREATE SERVER](ddl/15.1-CREATE-SERVER.md) | — | 8 | 5 |
| [CREATE SPATIAL REFERENCE SYSTEM](ddl/15.1-CREATE-SPATIAL-REFERENCE-SYSTEM.md) | — | 6 | 7 |
| [CREATE TABLE](ddl/15.1-CREATE-TABLE.md) | 建表 | 22 | 19 |
| [AUTO_INCREMENT](ddl/15.1-AUTO-INCREMENT.md) | 自增列 | 6 | 7 |
| [CREATE TEMPORARY TABLE](ddl/15.1-CREATE-TEMPORARY-TABLE.md) | 临时表 | 6 | 7 |
| [CREATE TABLE LIKE](ddl/15.1-CREATE-TABLE-LIKE.md) | — | 4 | 8 |
| [CREATE TABLE SELECT](ddl/15.1-CREATE-TABLE-SELECT.md) | CTAS、CREATE TABLE AS SELECT | 6 | 8 |
| [FOREIGN KEY](ddl/15.1-FOREIGN-KEY.md) | 外键 | 6 | 12 |
| [CHECK](ddl/15.1-CHECK.md) | CHECK CONSTRAINT、检查约束 | 4 | 10 |
| [GENERATED COLUMN](ddl/15.1-GENERATED-COLUMN.md) | 生成列、VIRTUAL、STORED、虚拟列、GENERATED ALWAYS | 6 | 9 |
| [CREATE TABLESPACE](ddl/15.1-CREATE-TABLESPACE.md) | — | 8 | 6 |
| [CREATE TRIGGER](ddl/15.1-CREATE-TRIGGER.md) | 触发器 | 6 | 7 |
| [CREATE VIEW](ddl/15.1-CREATE-VIEW.md) | — | 6 | 9 |
| [DROP DATABASE](ddl/15.1-DROP-DATABASE.md) | DROP SCHEMA | 3 | 8 |
| [DROP EVENT](ddl/15.1-DROP-EVENT.md) | — | 2 | 6 |
| [DROP FUNCTION (LOADABLE)](ddl/15.1-DROP-FUNCTION-LOADABLE.md) | DROP FUNCTION | 2 | 3 |
| [DROP INDEX](ddl/15.1-DROP-INDEX.md) | — | 4 | 7 |
| [DROP LOGFILE GROUP](ddl/15.1-DROP-LOGFILE-GROUP.md) | — | 3 | 3 |
| [DROP PROCEDURE](ddl/15.1-DROP-PROCEDURE.md) | — | 2 | 6 |
| [DROP FUNCTION (STORED)](ddl/15.1-DROP-FUNCTION-STORED.md) | DROP FUNCTION | 2 | 6 |
| [DROP SERVER](ddl/15.1-DROP-SERVER.md) | — | 2 | 3 |
| [DROP SPATIAL REFERENCE SYSTEM](ddl/15.1-DROP-SPATIAL-REFERENCE-SYSTEM.md) | — | 3 | 4 |
| [DROP TABLE](ddl/15.1-DROP-TABLE.md) | — | 7 | 9 |
| [DROP TABLESPACE](ddl/15.1-DROP-TABLESPACE.md) | — | 3 | 4 |
| [DROP TRIGGER](ddl/15.1-DROP-TRIGGER.md) | — | 3 | 8 |
| [DROP VIEW](ddl/15.1-DROP-VIEW.md) | — | 3 | 5 |
| [RENAME TABLE](ddl/15.1-RENAME-TABLE.md) | — | 3 | 8 |
| [TRUNCATE TABLE](ddl/15.1-TRUNCATE-TABLE.md) | TRUNCATE | 2 | 7 |

## DML · 42 个主题

| 主题 | 别名与检索词 | 选项条数 | 用例入口数 |
|---|---|---:|---:|
| [CALL](dml/15.2-CALL.md) | — | 5 | 11 |
| [DELETE](dml/15.2-DELETE.md) | — | 9 | 15 |
| [DELETE MULTI TABLE](dml/15.2-DELETE-MULTI-TABLE.md) | DELETE USING、DELETE JOIN | 6 | 10 |
| [DO](dml/15.2-DO.md) | — | 3 | 9 |
| [HANDLER](dml/15.2-HANDLER.md) | HANDLER OPEN、HANDLER READ、HANDLER CLOSE | 6 | 12 |
| [IMPORT TABLE](dml/15.2-IMPORT-TABLE.md) | — | 3 | 6 |
| [INSERT](dml/15.2-INSERT.md) | INSERT INTO、INSERT VALUES、INSERT VALUE | 13 | 13 |
| [INSERT SET](dml/15.2-INSERT-SET.md) | — | 5 | 9 |
| [INSERT IGNORE](dml/15.2-INSERT-IGNORE.md) | — | 2 | 9 |
| [INSERT SELECT](dml/15.2-INSERT-SELECT.md) | INSERT INTO SELECT、INSERT TABLE | 7 | 12 |
| [INSERT ON DUPLICATE KEY UPDATE](dml/15.2-INSERT-ON-DUPLICATE-KEY-UPDATE.md) | ON DUPLICATE KEY UPDATE、UPSERT、ODKU | 6 | 14 |
| [INSERT DELAYED](dml/15.2-INSERT-DELAYED.md) | — | 2 | 8 |
| [LOAD DATA](dml/15.2-LOAD-DATA.md) | LOAD DATA INFILE、LOAD DATA LOCAL INFILE | 10 | 15 |
| [LOAD XML](dml/15.2-LOAD-XML.md) | LOAD XML INFILE、LOAD XML LOCAL INFILE | 8 | 9 |
| [PARENTHESIZED QUERY EXPRESSIONS](dml/15.2-PARENTHESIZED-QUERY-EXPRESSIONS.md) | PARENTHESIZED QUERY | 5 | 6 |
| [REPLACE](dml/15.2-REPLACE.md) | REPLACE INTO、REPLACE SELECT、REPLACE SET | 7 | 13 |
| [SELECT](dml/15.2-SELECT.md) | SELECT ALL、SELECT DISTINCT、DISTINCTROW | 11 | 7 |
| [SELECT INTO](dml/15.2-SELECT-INTO.md) | INTO OUTFILE、INTO DUMPFILE | 6 | 6 |
| [JOIN](dml/15.2-JOIN.md) | INNER JOIN、LEFT JOIN、RIGHT JOIN、CROSS JOIN、NATURAL JOIN、STRAIGHT_JOIN、LEFT OUTER JOIN、RIGHT OUTER JOIN | 11 | 9 |
| [SELECT WHERE](dml/15.2-SELECT-WHERE.md) | WHERE | 5 | 8 |
| [SELECT GROUP BY](dml/15.2-SELECT-GROUP-BY.md) | GROUP BY、HAVING、WITH ROLLUP | 5 | 7 |
| [SELECT WINDOW](dml/15.2-SELECT-WINDOW.md) | WINDOW、OVER、窗口子句 | 6 | 8 |
| [SELECT ORDER BY LIMIT](dml/15.2-SELECT-ORDER-BY-LIMIT.md) | ORDER BY、LIMIT、OFFSET | 8 | 7 |
| [SELECT LOCKING READ](dml/15.2-SELECT-LOCKING-READ.md) | FOR UPDATE、FOR SHARE、LOCK IN SHARE MODE | 6 | 9 |
| [DUAL](dml/15.2-DUAL.md) | FROM DUAL | 5 | 7 |
| [SET OPERATIONS](dml/15.2-SET-OPERATIONS.md) | — | 7 | 8 |
| [SUBQUERIES](dml/15.2-SUBQUERIES.md) | SUBQUERY、子查询 | 6 | 7 |
| [SCALAR SUBQUERY](dml/15.2-SCALAR-SUBQUERY.md) | — | 5 | 7 |
| [ROW SUBQUERY](dml/15.2-ROW-SUBQUERY.md) | ROW CONSTRUCTOR | 5 | 7 |
| [IN SUBQUERY](dml/15.2-IN-SUBQUERY.md) | IN、NOT IN | 4 | 7 |
| [QUANTIFIED SUBQUERY](dml/15.2-QUANTIFIED-SUBQUERY.md) | ANY、SOME、ALL | 5 | 6 |
| [EXISTS SUBQUERY](dml/15.2-EXISTS-SUBQUERY.md) | EXISTS、NOT EXISTS | 5 | 7 |
| [CORRELATED SUBQUERY](dml/15.2-CORRELATED-SUBQUERY.md) | — | 6 | 5 |
| [DERIVED TABLE](dml/15.2-DERIVED-TABLE.md) | DERIVED TABLES | 5 | 5 |
| [LATERAL DERIVED TABLE](dml/15.2-LATERAL-DERIVED-TABLE.md) | LATERAL | 6 | 5 |
| [TABLE](dml/15.2-TABLE.md) | — | 5 | 6 |
| [UPDATE](dml/15.2-UPDATE.md) | UPDATE SET | 7 | 14 |
| [UPDATE MULTI TABLE](dml/15.2-UPDATE-MULTI-TABLE.md) | UPDATE JOIN | 5 | 9 |
| [UNION](dml/15.2-UNION.md) | UNION ALL、UNION DISTINCT | 8 | 7 |
| [VALUES](dml/15.2-VALUES.md) | VALUES ROW、TABLE VALUE CONSTRUCTOR | 5 | 8 |
| [WITH](dml/15.2-WITH.md) | CTE、COMMON TABLE EXPRESSION、公共表表达式 | 7 | 6 |
| [WITH RECURSIVE](dml/15.2-WITH-RECURSIVE.md) | RECURSIVE CTE、CTE RECURSIVE | 8 | 10 |

## 事务与锁 · 17 个主题

| 主题 | 别名与检索词 | 选项条数 | 用例入口数 |
|---|---|---:|---:|
| [START TRANSACTION](tx/15.3-START-TRANSACTION.md) | BEGIN、BEGIN WORK、事务 | 5 | 5 |
| [COMMIT](tx/15.3-COMMIT.md) | — | 6 | 5 |
| [ROLLBACK](tx/15.3-ROLLBACK.md) | — | 7 | 5 |
| [SAVEPOINT](tx/15.3-SAVEPOINT.md) | — | 2 | 5 |
| [ROLLBACK TO SAVEPOINT](tx/15.3-ROLLBACK-TO-SAVEPOINT.md) | ROLLBACK TO | 3 | 5 |
| [RELEASE SAVEPOINT](tx/15.3-RELEASE-SAVEPOINT.md) | — | 1 | 6 |
| [LOCK INSTANCE FOR BACKUP](tx/15.3-LOCK-INSTANCE-FOR-BACKUP.md) | — | 4 | 5 |
| [UNLOCK INSTANCE](tx/15.3-UNLOCK-INSTANCE.md) | — | 2 | 5 |
| [LOCK TABLES](tx/15.3-LOCK-TABLES.md) | LOCK TABLE | 7 | 7 |
| [UNLOCK TABLES](tx/15.3-UNLOCK-TABLES.md) | UNLOCK TABLE | 2 | 5 |
| [SET TRANSACTION](tx/15.3-SET-TRANSACTION.md) | — | 6 | 6 |
| [XA START](tx/15.3-XA-START.md) | XA BEGIN | 6 | 5 |
| [XA END](tx/15.3-XA-END.md) | — | 3 | 5 |
| [XA PREPARE](tx/15.3-XA-PREPARE.md) | — | 1 | 6 |
| [XA RECOVER](tx/15.3-XA-RECOVER.md) | — | 2 | 5 |
| [XA COMMIT](tx/15.3-XA-COMMIT.md) | — | 2 | 5 |
| [XA ROLLBACK](tx/15.3-XA-ROLLBACK.md) | — | 1 | 5 |

## 复制 · 10 个主题

| 主题 | 别名与检索词 | 选项条数 | 用例入口数 |
|---|---|---:|---:|
| [PURGE BINARY LOGS](replication/15.4-PURGE-BINARY-LOGS.md) | PURGE MASTER LOGS | 6 | 4 |
| [RESET MASTER](replication/15.4-RESET-MASTER.md) | — | 4 | 5 |
| [SET SQL_LOG_BIN](replication/15.4-SET-SQL-LOG-BIN.md) | — | 4 | 6 |
| [CHANGE MASTER TO](replication/15.4-CHANGE-MASTER-TO.md) | — | 20 | 9 |
| [CHANGE REPLICATION FILTER](replication/15.4-CHANGE-REPLICATION-FILTER.md) | — | 8 | 6 |
| [RESET REPLICA](replication/15.4-RESET-REPLICA.md) | RESET SLAVE | 5 | 5 |
| [START REPLICA](replication/15.4-START-REPLICA.md) | START SLAVE | 11 | 7 |
| [STOP REPLICA](replication/15.4-STOP-REPLICA.md) | STOP SLAVE | 7 | 4 |
| [START GROUP_REPLICATION](replication/15.4-START-GROUP-REPLICATION.md) | — | 6 | 4 |
| [STOP GROUP_REPLICATION](replication/15.4-STOP-GROUP-REPLICATION.md) | — | 5 | 3 |

## 预处理 · 3 个主题

| 主题 | 别名与检索词 | 选项条数 | 用例入口数 |
|---|---|---:|---:|
| [PREPARE](prepare/15.5-PREPARE.md) | — | 5 | 8 |
| [EXECUTE](prepare/15.5-EXECUTE.md) | — | 3 | 8 |
| [DEALLOCATE PREPARE](prepare/15.5-DEALLOCATE-PREPARE.md) | DROP PREPARE | 2 | 5 |

## 复合语句 · 20 个主题

| 主题 | 别名与检索词 | 选项条数 | 用例入口数 |
|---|---|---:|---:|
| [BEGIN END](compound/15.6-BEGIN-END.md) | — | 3 | 6 |
| [LABELS](compound/15.6-LABELS.md) | — | 3 | 5 |
| [DECLARE VARIABLE](compound/15.6-DECLARE-VARIABLE.md) | DECLARE | 3 | 5 |
| [CASE](compound/15.6-CASE.md) | CASE STATEMENT | 3 | 4 |
| [IF](compound/15.6-IF.md) | IF STATEMENT | 3 | 4 |
| [ITERATE](compound/15.6-ITERATE.md) | — | 1 | 3 |
| [LEAVE](compound/15.6-LEAVE.md) | — | 1 | 4 |
| [LOOP](compound/15.6-LOOP.md) | — | 2 | 4 |
| [REPEAT](compound/15.6-REPEAT.md) | REPEAT LOOP | 3 | 3 |
| [RETURN](compound/15.6-RETURN.md) | — | 1 | 3 |
| [WHILE](compound/15.6-WHILE.md) | — | 4 | 3 |
| [CLOSE](compound/15.6-CLOSE.md) | — | 1 | 3 |
| [DECLARE CURSOR](compound/15.6-DECLARE-CURSOR.md) | — | 2 | 3 |
| [FETCH](compound/15.6-FETCH.md) | — | 3 | 3 |
| [OPEN](compound/15.6-OPEN.md) | — | 1 | 3 |
| [DECLARE CONDITION](compound/15.6-DECLARE-CONDITION.md) | — | 5 | 6 |
| [DECLARE HANDLER](compound/15.6-DECLARE-HANDLER.md) | — | 7 | 7 |
| [GET DIAGNOSTICS](compound/15.6-GET-DIAGNOSTICS.md) | — | 8 | 7 |
| [RESIGNAL](compound/15.6-RESIGNAL.md) | — | 6 | 6 |
| [SIGNAL](compound/15.6-SIGNAL.md) | — | 8 | 5 |

## 管理 · 78 个主题

| 主题 | 别名与检索词 | 选项条数 | 用例入口数 |
|---|---|---:|---:|
| [ALTER USER](admin/15.7-ALTER-USER.md) | — | 14 | 9 |
| [CREATE ROLE](admin/15.7-CREATE-ROLE.md) | — | 4 | 6 |
| [CREATE USER](admin/15.7-CREATE-USER.md) | — | 11 | 8 |
| [DROP ROLE](admin/15.7-DROP-ROLE.md) | — | 3 | 7 |
| [DROP USER](admin/15.7-DROP-USER.md) | — | 3 | 7 |
| [GRANT](admin/15.7-GRANT.md) | — | 9 | 8 |
| [RENAME USER](admin/15.7-RENAME-USER.md) | — | 3 | 6 |
| [REVOKE](admin/15.7-REVOKE.md) | — | 6 | 6 |
| [SET DEFAULT ROLE](admin/15.7-SET-DEFAULT-ROLE.md) | — | 4 | 5 |
| [SET PASSWORD](admin/15.7-SET-PASSWORD.md) | — | 5 | 6 |
| [SET ROLE](admin/15.7-SET-ROLE.md) | — | 5 | 5 |
| [ALTER RESOURCE GROUP](admin/15.7-ALTER-RESOURCE-GROUP.md) | — | 7 | 4 |
| [CREATE RESOURCE GROUP](admin/15.7-CREATE-RESOURCE-GROUP.md) | — | 7 | 5 |
| [DROP RESOURCE GROUP](admin/15.7-DROP-RESOURCE-GROUP.md) | — | 3 | 3 |
| [SET RESOURCE GROUP](admin/15.7-SET-RESOURCE-GROUP.md) | — | 4 | 4 |
| [ANALYZE TABLE](admin/15.7-ANALYZE-TABLE.md) | — | 7 | 9 |
| [CHECK TABLE](admin/15.7-CHECK-TABLE.md) | — | 7 | 9 |
| [CHECKSUM TABLE](admin/15.7-CHECKSUM-TABLE.md) | — | 4 | 6 |
| [OPTIMIZE TABLE](admin/15.7-OPTIMIZE-TABLE.md) | — | 2 | 6 |
| [REPAIR TABLE](admin/15.7-REPAIR-TABLE.md) | — | 4 | 5 |
| [INSTALL COMPONENT](admin/15.7-INSTALL-COMPONENT.md) | — | 3 | 4 |
| [INSTALL PLUGIN](admin/15.7-INSTALL-PLUGIN.md) | — | 3 | 4 |
| [UNINSTALL COMPONENT](admin/15.7-UNINSTALL-COMPONENT.md) | — | 2 | 3 |
| [UNINSTALL PLUGIN](admin/15.7-UNINSTALL-PLUGIN.md) | — | 1 | 3 |
| [CLONE](admin/15.7-CLONE.md) | — | 4 | 4 |
| [SET](admin/15.7-SET.md) | — | 9 | 7 |
| [SET CHARACTER SET](admin/15.7-SET-CHARACTER-SET.md) | SET CHARSET | 4 | 5 |
| [SET NAMES](admin/15.7-SET-NAMES.md) | — | 3 | 5 |
| [SHOW](admin/15.7-SHOW.md) | — | 7 | 7 |
| [SHOW BINARY LOGS](admin/15.7-SHOW-BINARY-LOGS.md) | SHOW MASTER LOGS | 2 | 3 |
| [SHOW BINLOG EVENTS](admin/15.7-SHOW-BINLOG-EVENTS.md) | — | 3 | 3 |
| [SHOW CHARACTER SET](admin/15.7-SHOW-CHARACTER-SET.md) | SHOW CHARSET | 4 | 5 |
| [SHOW COLLATION](admin/15.7-SHOW-COLLATION.md) | — | 4 | 5 |
| [SHOW COLUMNS](admin/15.7-SHOW-COLUMNS.md) | SHOW FIELDS | 7 | 5 |
| [SHOW CREATE DATABASE](admin/15.7-SHOW-CREATE-DATABASE.md) | SHOW CREATE SCHEMA | 5 | 4 |
| [SHOW CREATE EVENT](admin/15.7-SHOW-CREATE-EVENT.md) | — | 4 | 4 |
| [SHOW CREATE FUNCTION](admin/15.7-SHOW-CREATE-FUNCTION.md) | — | 3 | 3 |
| [SHOW CREATE PROCEDURE](admin/15.7-SHOW-CREATE-PROCEDURE.md) | — | 4 | 4 |
| [SHOW CREATE TABLE](admin/15.7-SHOW-CREATE-TABLE.md) | — | 3 | 6 |
| [SHOW CREATE TRIGGER](admin/15.7-SHOW-CREATE-TRIGGER.md) | — | 4 | 5 |
| [SHOW CREATE USER](admin/15.7-SHOW-CREATE-USER.md) | — | 3 | 4 |
| [SHOW CREATE VIEW](admin/15.7-SHOW-CREATE-VIEW.md) | — | 3 | 4 |
| [SHOW DATABASES](admin/15.7-SHOW-DATABASES.md) | SHOW SCHEMAS | 3 | 3 |
| [SHOW ENGINE](admin/15.7-SHOW-ENGINE.md) | — | 3 | 4 |
| [SHOW ENGINES](admin/15.7-SHOW-ENGINES.md) | SHOW STORAGE ENGINES | 2 | 3 |
| [SHOW ERRORS](admin/15.7-SHOW-ERRORS.md) | — | 3 | 5 |
| [SHOW EVENTS](admin/15.7-SHOW-EVENTS.md) | — | 4 | 4 |
| [SHOW FUNCTION CODE](admin/15.7-SHOW-FUNCTION-CODE.md) | — | 2 | 4 |
| [SHOW FUNCTION STATUS](admin/15.7-SHOW-FUNCTION-STATUS.md) | — | 2 | 5 |
| [SHOW GRANTS](admin/15.7-SHOW-GRANTS.md) | — | 2 | 6 |
| [SHOW INDEX](admin/15.7-SHOW-INDEX.md) | SHOW KEYS、SHOW INDEXES | 5 | 5 |
| [SHOW MASTER STATUS](admin/15.7-SHOW-MASTER-STATUS.md) | — | 1 | 4 |
| [SHOW OPEN TABLES](admin/15.7-SHOW-OPEN-TABLES.md) | — | 3 | 6 |
| [SHOW PLUGINS](admin/15.7-SHOW-PLUGINS.md) | — | 1 | 5 |
| [SHOW PRIVILEGES](admin/15.7-SHOW-PRIVILEGES.md) | — | 1 | 3 |
| [SHOW PROCEDURE CODE](admin/15.7-SHOW-PROCEDURE-CODE.md) | — | 2 | 4 |
| [SHOW PROCEDURE STATUS](admin/15.7-SHOW-PROCEDURE-STATUS.md) | — | 2 | 4 |
| [SHOW PROCESSLIST](admin/15.7-SHOW-PROCESSLIST.md) | — | 2 | 5 |
| [SHOW PROFILE](admin/15.7-SHOW-PROFILE.md) | — | 3 | 4 |
| [SHOW PROFILES](admin/15.7-SHOW-PROFILES.md) | — | 1 | 3 |
| [SHOW RELAYLOG EVENTS](admin/15.7-SHOW-RELAYLOG-EVENTS.md) | — | 4 | 4 |
| [SHOW REPLICAS](admin/15.7-SHOW-REPLICAS.md) | SHOW SLAVE HOSTS | 1 | 3 |
| [SHOW REPLICA STATUS](admin/15.7-SHOW-REPLICA-STATUS.md) | SHOW SLAVE STATUS | 1 | 3 |
| [SHOW STATUS](admin/15.7-SHOW-STATUS.md) | SHOW LOCAL STATUS | 3 | 5 |
| [SHOW TABLE STATUS](admin/15.7-SHOW-TABLE-STATUS.md) | — | 3 | 5 |
| [SHOW TABLES](admin/15.7-SHOW-TABLES.md) | — | 6 | 7 |
| [SHOW TRIGGERS](admin/15.7-SHOW-TRIGGERS.md) | — | 5 | 8 |
| [SHOW VARIABLES](admin/15.7-SHOW-VARIABLES.md) | — | 5 | 8 |
| [SHOW WARNINGS](admin/15.7-SHOW-WARNINGS.md) | — | 5 | 9 |
| [BINLOG](admin/15.7-BINLOG.md) | — | 5 | 5 |
| [CACHE INDEX](admin/15.7-CACHE-INDEX.md) | — | 5 | 8 |
| [FLUSH](admin/15.7-FLUSH.md) | — | 7 | 7 |
| [KILL](admin/15.7-KILL.md) | — | 3 | 6 |
| [LOAD INDEX INTO CACHE](admin/15.7-LOAD-INDEX-INTO-CACHE.md) | LOAD INDEX | 5 | 6 |
| [RESET](admin/15.7-RESET.md) | — | 4 | 4 |
| [RESET PERSIST](admin/15.7-RESET-PERSIST.md) | — | 5 | 5 |
| [RESTART](admin/15.7-RESTART.md) | — | 3 | 4 |
| [SHUTDOWN](admin/15.7-SHUTDOWN.md) | — | 3 | 4 |

## 工具 · 4 个主题

| 主题 | 别名与检索词 | 选项条数 | 用例入口数 |
|---|---|---:|---:|
| [DESCRIBE](tools/15.8-DESCRIBE.md) | DESC、EXPLAIN | 4 | 5 |
| [EXPLAIN](tools/15.8-EXPLAIN.md) | DESCRIBE、DESC | 7 | 7 |
| [HELP](tools/15.8-HELP.md) | — | 5 | 5 |
| [USE](tools/15.8-USE.md) | — | 3 | 5 |
