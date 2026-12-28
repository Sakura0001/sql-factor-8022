# MySQL 8.0.22 核心因子 D01c：库表生命周期与原子 DDL

**任务标记**　`SQL8022-CORE-D01c-c001560f8cea`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [逐主题 CSV](../../reviews/breadth-8022/core-20261221/topics.csv) · [D01c 验收准备](../../reviews/breadth-8022/core-loop/D01c/precheck.md) · [本批交接](../handoff/d01c.md)

本批按 `reviews/breadth-8022/core-loop/PLAN.md` 的“DeepSeek 每批交付约定”执行 **D01c 十项**：`ALTER DATABASE`、`ATOMIC DDL`、`CREATE DATABASE`、`CREATE TABLE LIKE`、`CREATE TABLE SELECT`、`CREATE TEMPORARY TABLE`、`DROP DATABASE`、`DROP TABLE`、`RENAME TABLE`、`TRUNCATE TABLE`。**只做静态审查和文档，未运行 SQL/数据库、未执行页内示例、未改旧稿/证据/审查/调度、不复制手册正文、不提交推送。**

## 交付文件（仅 `breadth-work/d01c/`）

- `README.md`
- 10 篇主题：`topics/15.1-ALTER-DATABASE.md`、`15.1-ATOMIC-DDL.md`、`15.1-CREATE-DATABASE.md`、`15.1-CREATE-TABLE-LIKE.md`、`15.1-CREATE-TABLE-SELECT.md`、`15.1-CREATE-TEMPORARY-TABLE.md`、`15.1-DROP-DATABASE.md`、`15.1-DROP-TABLE.md`、`15.1-RENAME-TABLE.md`、`15.1-TRUNCATE-TABLE.md`
- `index.jsonl`（10 行）、`branches.jsonl`（**78 行**）
- 交接：`breadth-work/handoff/d01c.md`

## 计数与证据分类

| 主题 | 稳定 ID | 原分支 | 仅成功码 |
|---|---|---:|---:|
| [ALTER DATABASE](topics/15.1-ALTER-DATABASE.md) | `15.1-ALTER-DATABASE` | 6 | 0 |
| [ATOMIC DDL](topics/15.1-ATOMIC-DDL.md) | `15.1-ATOMIC-DDL` | 9 | 0 |
| [CREATE DATABASE](topics/15.1-CREATE-DATABASE.md) | `15.1-CREATE-DATABASE` | 8 | 0 |
| [CREATE TABLE LIKE](topics/15.1-CREATE-TABLE-LIKE.md) | `15.1-CREATE-TABLE-LIKE` | 8 | 2 |
| [CREATE TABLE SELECT](topics/15.1-CREATE-TABLE-SELECT.md) | `15.1-CREATE-TABLE-SELECT` | 8 | 2 |
| [CREATE TEMPORARY TABLE](topics/15.1-CREATE-TEMPORARY-TABLE.md) | `15.1-CREATE-TEMPORARY-TABLE` | 7 | 1 |
| [DROP DATABASE](topics/15.1-DROP-DATABASE.md) | `15.1-DROP-DATABASE` | 8 | 0 |
| [DROP TABLE](topics/15.1-DROP-TABLE.md) | `15.1-DROP-TABLE` | 9 | 5 |
| [RENAME TABLE](topics/15.1-RENAME-TABLE.md) | `15.1-RENAME-TABLE` | 8 | 6 |
| [TRUNCATE TABLE](topics/15.1-TRUNCATE-TABLE.md) | `15.1-TRUNCATE-TABLE` | 7 | 5 |
| **合计** |  | **78** | **21** |

- 56 behavior：14 个含预期行、**21 个仅成功码**、21 个含错误码但无行集。
- 16 observed：ALTER DATABASE B1–B4/B6；ATOMIC DDL B2/B5/B9；CREATE DATABASE B6–B8；DROP DATABASE B1–B4/B6。
- 4 candidate：ATOMIC DDL B8、CREATE DATABASE B5、DROP DATABASE B5、DROP TABLE B8。
- 2 restricted：CREATE TABLE SELECT B6、TRUNCATE TABLE B5。
- 25 个仅成功码分支：CREATE TABLE LIKE B1/B7；CREATE TABLE SELECT B7/B8；CREATE TEMPORARY TABLE B7；DROP TABLE B1/B4/B5/B6/B9；RENAME TABLE B1/B2/B3/B4/B6/B7；TRUNCATE TABLE B1/B2/B4/B6/B7。全部在 `scope` 标“仅绑定成功码”，`gap` 说明不外推，`next_check` 给出对象/行/副作用补证；主题页各有专项设计。
- 风险：ALTER DATABASE、ATOMIC DDL、CREATE TABLE SELECT、CREATE TEMPORARY TABLE、DROP DATABASE、DROP TABLE、RENAME TABLE、TRUNCATE TABLE 高；CREATE DATABASE、CREATE TABLE LIKE 中。全部 `document_checked`（静态核对，非行为验收）。

## 针对 D01c 验收准备的重点核对

1. **ALTER DATABASE**：B5 仅 3503（不存在库）；A1 用 `d1(c VARCHAR(10))` 先建已有列，再 `ALTER DATABASE d1 CHARACTER SET utf8mb4`，分别查 `SCHEMATA` 默认值、已有列 c 是否保持 latin1、新建列 c2 继承 utf8mb4；不能只见 `SHOW CREATE DATABASE`。B1–B4/B6 observed：默认/排序、READ ONLY=1（写普通表/DDL 3989，临时表仍可建）、冲突/恢复、加密（无 keyring 3185）、只读写矩阵，仅作观察。
2. **ATOMIC DDL**：B1 同引擎 `DROP TABLE t1,t3`（t3 不存在）1051 后逐对象查 t1/t2/t3 表/行/定义；**B4 另立混合 MEMORY/InnoDB 初态**（m1,t1,m3），1051 后分别查 m1/t1 是否保留，不能以同一 1051 断定两引擎都保留；B3（视图 1051）、B6（RENAME 1050 后 ra/rb/t2 原名）、B7（CREATE USER 1396 后仅 ua）逐对象核；B5/B9 observed（隐式提交/临时表）；B8 candidate 仅引用（不设计崩溃复现）。
3. **CREATE DATABASE**：B1/B2 先记录 `@@character_set_server/@@collation_server/@@default_table_encryption/@@lower_case_table_names`，B1 只代表当前环境默认；B2 四组 SCHEMATA 行；B3 1253 建 d4 失败且 SCHEMATA 无 d4；B4 `ENCRYPTION=Y` 库建表 3185 且表计数 0（仅无 keyring），ENCRYPTION=N 库 d3 表继承 latin1；B5 candidate；B6–B8 observed。
4. **CREATE TABLE LIKE**：B1 仅成功 → L1 核列/索引/生成列/表选项/空数据/源表行；B2 → 源表 `chk_c`、`fk_src`、`PRIMARY`、`uq_c` 对 new1 的 `new1_chk_1`、`PRIMARY`、`uq_c`（FK 不复制、KEY_COLUMN_USAGE 0）、3819 与插入成功；B3 空表 0 行/源表 2 行，自增起点另证（不能由空表推断）；B4 1347/B5 1050/B6 1067/B7 TABLESPACE/1478/B8 1050/1064/1146 与列表。
5. **CREATE TABLE SELECT**：B1 行集 2 行 + 列属性/索引/空结果；**B2 1364 不证明正常列序**，另设显式列+SELECT 路径；**B3 1062 不证明冲突处理**，另测 IGNORE 得 `(1,'a'),(2,'c')`、REPLACE 得 `(1,'b'),(2,'c')`；B4 VALUES/TABLE 列名/行/1241；B5 1064/1746/3979/1366 分列；B7/B8 仅成功码；B6 restricted 仅引用 `M/ctas-fk-crash-min.json#8`、`variant#5`，不写复现。
6. **CREATE TEMPORARY TABLE**：B3 绑定 base=3、tt_tx=0；M2 用独立初态复现并区分对象存续/行回滚；M1 双会话：会话 1 可见（2 行）、会话 2 不可见/自带同名，普通 base 3 行被临时表遮蔽为 0，DROP 临时表后恢复 3 行；B4 3500/1562/1478/B6 1478；B5 LIKE/SELECT/LIMIT 0/跨库临时表/LOCK TABLES；B7 IF NOT EXISTS/MEMORY/CTAS；会话结束自动删除按手册未直接观察。
7. **DROP DATABASE**：B7 先确认有表库 2 表/空库存在，再 DROP 有表库→SCHEMATA/TABLES 0、DROP 空库→SCHEMATA 0；含表/视图/例程/事件库 (2,1,1,1)→(0,0,0,0)；DROP SCHEMA；B8 1008 vs IF EXISTS 1008 Note/成功/对象计数；B1–B4/B6 observed（当前库临时表、事务隐式提交、视图依赖、表数回报）；B5 candidate 仅引用。
8. **DROP TABLE**：**B2 同引擎 1051**（ma 保留、行/定义）与 **B7 混合引擎 1051**（m1 MEMORY/i1 InnoDB/m2 MEMORY 逐表查保留）分列，不能互替；B3 3730 父子保留、再 DROP c,p；B4 成功码后查 TRIGGERS 清理/同名普通表重建；B5 DROP TEMPORARY 与普通表留存、第二连接未测；B6 分区表 DROP 后 PARTITIONS 0；B9 IF EXISTS/对象类型/不存在库；B8 candidate 仅引用。
9. **RENAME TABLE**：B1 基本改名行/索引/自增；B2 可区分种子 p1 `(1),(2)`/p2 `(10),(20)` 交换并逐行核对；B3 跨库 d.b→d2.b；B4 FK 自动更新 `REFERENCES par2`、CHECK 自动名 `ck_chk_1`→`ck2_chk_1`、冲突 1050；B5 RENAME 临时表 1146、ALTER 路径；B6 READ 1099/WRITE 成功；B7 事务隐式提交后 tx2 含新旧行；B8 IF EXISTS/ALGORITHM/LOCK 1064、65 字符 1059、1050/1146。
10. **TRUNCATE TABLE**：B3 两个 1701 分别还原前置——外部父表 par 被 chi 引用 1701（par/chi 行/约束保留），TRUNCATE chi 后 par 仍 1701；自引用 sf 可 TRUNCATE；B1 行 0/索引保留/自增重置（te 显式 100 后下一 id=1）；B2 事务 t 空、t2 仍 1（隐式提交）；B4 TRUNCATE 不激活 DELETE 触发器、日志仍 1、触发器保留；B6 临时表行 0/对象存续；B7 对象错误；B5 restricted 仅引用锁/HANDLER/并发范围，不设计复现。

## 证据与判据规则

- `branch_id`、`citation`、`criteria_steps` 逐行照录 W00；78 行无增删/重复；`scope` 区分仅成功码/错误码/行集/observed/candidate/restricted；`gap` 记 unknown 与限制；`next_check` 给出独立初态、动作、断言、观察与失败残留。
- 本批未运行数据库；历史证据不是新实测；页内 SQL 是待验证设计；补充用例均标独立预期/未验，不升级证据。
- 版本 8.0.22；不把 8.0.46 手册或后续版本当 8.0.22；`CREATE OR REPLACE TABLE`/`IF NOT EXISTS`/`START TRANSACTION` 表选项等边界按分支说明。