# 索引专题：CREATE TABLE / CREATE INDEX / DROP INDEX / ALTER TABLE 串联

[本批 README](README.md) · [索引](index.jsonl) · [CREATE TABLE](topics/15.1-CREATE-TABLE.md) · [ALTER TABLE](topics/15.1-ALTER-TABLE.md) · [CREATE INDEX](topics/15.1-CREATE-INDEX.md) · [DROP INDEX](topics/15.1-DROP-INDEX.md) · [阅读版 DDL 专题](../../docs/sql-8022/ddl-scenarios.md)

**专题 ID**　`D01a-INDEXES`（交叉专题，不计入 7 个 statement ID / 不新增 index 行）　**类别**　DDL 专题　**版本**　8.0.22　**风险**　中　**证据等级**　文档核对 + 历史绑定/观察；本批未运行 SQL

> 本页把建表内联索引、`CREATE INDEX`、`DROP INDEX`、`ALTER TABLE` 的索引动作串成可对照路径；未运行 SQL。`CREATE INDEX#B1` 的成功建索引与重名 1061 负例在本页分开；成功码不证明索引列序、可见性、键长或失败残留。

## 1. 四条入口与等价/差异

| 入口 | 用途 | 不能做/注意 | 对应主题 |
|---|---|---|---|
| `CREATE TABLE ... KEY/INDEX/UNIQUE/PRIMARY/FULLTEXT/SPATIAL` | 建表时内联索引 | 索引随表创建；失败可能整表不建 | CREATE TABLE B4/B10 |
| `CREATE INDEX ... ON t` | 已有表加二级/唯一/全文/空间索引 | 不能建 PRIMARY（B7 1064）；8.0.22 无 IF NOT EXISTS（B10 1064） | CREATE INDEX B1–B10 |
| `DROP INDEX idx ON t` | 删除索引 | 主键必须写 `` `PRIMARY` ``；不支持 IF EXISTS；ALGORITHM 不含 INSTANT（1845） | DROP INDEX B1–B7 |
| `ALTER TABLE ... ADD/DROP/RENAME INDEX` | 与 CREATE/DROP INDEX 等价，并可 RENAME/可见性 | 与其它 alter_option 逗号并列；`ADD INDEX ... ALGORITHM=INSTANT` 被拒 1845（历史观察） | ALTER TABLE B5/B22 等 |

**B1 拆分**：`CREATE INDEX#B1` 的唯一绑定判据是 `B/create-index.json#83` 的重名 **1061**；`#8` 的成功建索引、`#9` 的 `STATISTICS`、`#10` 的 `SHOW CREATE` 是历史观察。成功路径（索引计数/列序/可见性/行数不变）与重名负例（1061 后无重复残留）必须分开验收；详见 [CREATE INDEX 的 B1 复核与 I1/I2 案例](topics/15.1-CREATE-INDEX.md)。

## 2. 覆盖面（只做 8.0.22 可用/排除）

- **常规/唯一/复合**：PRIMARY（每表一个、NOT NULL）、UNIQUE（重复 1062；NULL 语义按引擎/唯一规则）、普通 KEY；复合键按 `SEQ_IN_INDEX` 核对列序。
- **前缀**：字符串列可 `col(N)`；BLOB/TEXT 必须前缀；InnoDB DYNAMIC utf8mb4 前缀 768 字符（3072 字节）成功、769 报 1071（B8 仅成功码，需查 `STATISTICS.SUB_PART` 与 `SHOW CREATE`）；MyISAM 上 `b(250)` 成功、`b(251)` 报 1071（B6 有行/错误码）；COMPACT/REDUNDANT/NDB 上限未测。
- **表达式/函数式**：`((expr))`（8.0.13+）；隐藏虚拟生成列不显示在 `COLUMNS`/`SHOW EXTENDED COLUMNS`（B9 有行绑定）；多值索引 `CAST(json AS ... ARRAY)`（8.0.17+，一个索引仅一个多值键项），不能 ASC/DESC、不能覆盖/主键/外键。
- **降序**：`col DESC` → `STATISTICS.COLLATION='D'`（B3/B6 观察）；ASC 为 `A`。
- **可见性**：索引级 `INVISIBLE/VISIBLE` 在 8.0.22 可用（`STATISTICS.IS_VISIBLE`/`SHOW INDEX Visible`）；**不可见列是 8.0.23+，8.0.22 不可用**（CREATE INDEX B4 的 exclusions；不可混同）。
- **FULLTEXT/SPATIAL**：FULLTEXT 仅 CHAR/VARCHAR/TEXT，忽略前缀，`INDEX_TYPE='FULLTEXT'`；SPATIAL 列 NOT NULL、单列、InnoDB/MyISAM，`SRID` 属性；SPATIAL 索引不能 ASC/DESC、`LOCK=NONE` 被拒 1846（历史观察）。
- **生成列索引**：虚拟/存储生成列可建二级索引；虚拟列不能 PK；索引键长/物化边界见 GENERATED 页。
- **版本排除**：不可见列 8.0.23+、GIPK 8.0.30+、8.0.31+ 集合运算等不纳入；`CREATE INDEX ... IF NOT EXISTS` 在 8.0.22 报 1064（B10）。

## 3. 独立初态对照 SQL（全部未执行）

### X1（路径等价）：内联 vs CREATE INDEX vs ALTER ADD INDEX

**初态**：三个独立空库 `d01a_idx_a`、`d01a_idx_b`、`d01a_idx_c`，**均为空**；分别只需建表一次并插入同样数据（不得在初态预建 `t` 后再执行建表路径；A 路径从空库建表，B/C 路径从空库建无索引表后加索引）。
**动作**：
```sql
-- A 路径（d01a_idx_a）：内联建索引
CREATE TABLE t(id INT PRIMARY KEY, a INT, v VARCHAR(20), KEY idx_a(a));
INSERT INTO t VALUES (1,10,'x'),(2,20,'y');

-- B 路径（d01a_idx_b）：先建无索引表，再 CREATE INDEX
CREATE TABLE t(id INT PRIMARY KEY, a INT, v VARCHAR(20));
INSERT INTO t VALUES (1,10,'x'),(2,20,'y');
CREATE INDEX idx_a ON t(a);

-- C 路径（d01a_idx_c）：先建无索引表，再 ALTER ADD INDEX
CREATE TABLE t(id INT PRIMARY KEY, a INT, v VARCHAR(20));
INSERT INTO t VALUES (1,10,'x'),(2,20,'y');
ALTER TABLE t ADD INDEX idx_a(a);
```
**独立预期**：三条路径最终 `t` 的列 `(id INT, a INT, v VARCHAR(20))`、两行 `(1,10,'x'),(2,20,'y')` 相同；各自 `STATISTICS` 有 `PRIMARY(id)` 与 `idx_a(SEQ=1,COLUMN_NAME=a,NON_UNIQUE=1,INDEX_TYPE=BTREE,IS_VISIBLE=YES)`；`SHOW CREATE` 有 ``KEY `idx_a` (`a`)``。**观察**：`STATISTICS`、`SHOW CREATE`、行数、`EXPLAIN SELECT * FROM t WHERE a=10`（仅观察，不预设使用索引）。**清理**：三个库分别 `DROP DATABASE`。
**依据**：CREATE TABLE B4/B5、CREATE INDEX B1/I1、ALTER TABLE B5（B5 仅成功码，需查 STATISTICS）。

### X2（B1 拆分）：成功建索引 vs 重名 1061

**初态**：独立空库 `d01a_idx_dup`；建 `t(id INT PRIMARY KEY,a INT)`。
**动作**：
```sql
CREATE INDEX i_a ON t(a);
CREATE INDEX i_a ON t(a);
SELECT COUNT(*) AS n FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA='d01a_idx_dup' AND TABLE_NAME='t' AND INDEX_NAME='i_a';
```
**独立预期**：第一条成功、i_a 计数 1；第二条 1061；失败后计数仍 1、`SHOW CREATE` 仅一行 i_a、行/列不变。**说明**：B1 的绑定判据只覆盖第二条（1061）；第一条成功需独立预期，不能被 1061 覆盖。**清理**：`DROP DATABASE d01a_idx_dup`。

### X3（键项）：前缀/唯一前缀/表达式/降序

**初态**：独立空库 `d01a_idx_key`；`CREATE TABLE t(id INT PRIMARY KEY, b VARCHAR(20), c TEXT, n INT);`
**动作**：
```sql
CREATE UNIQUE INDEX u_b4 ON t(b(4));
INSERT INTO t(id,b) VALUES (1,'abcdXXXX');
INSERT INTO t(id,b) VALUES (2,'abcdYYYY');
CREATE INDEX i_expr ON t((n+1));
CREATE INDEX i_desc ON t(n DESC);
SELECT INDEX_NAME, SEQ_IN_INDEX, COLUMN_NAME, SUB_PART, COLLATION, EXPRESSION
FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA='d01a_idx_key' AND TABLE_NAME='t' ORDER BY INDEX_NAME, SEQ_IN_INDEX;
```
**独立预期**：u_b4 `SUB_PART=4`；第二条插入因前缀重复 1062，仅 id=1；i_expr `COLUMN_NAME=NULL, EXPRESSION=(`n` + 1)`；i_desc `COLLATION='D'`；`SELECT` 行数=1。**失败残留**：1062 后查 id=2 不存在、唯一索引仍在；清理 `DROP DATABASE d01a_idx_key`。
**依据**：CREATE INDEX B3 绑定（10 步，含前缀重复/表达式/多值）；B6 观察。

### X4（可见性/选项/失败残留）

**初态**：独立空库 `d01a_idx_opt`；`CREATE TABLE t(id INT PRIMARY KEY,a INT,b VARCHAR(20));`
**动作**：
```sql
CREATE INDEX i_inv ON t(a) INVISIBLE;
CREATE INDEX i_h ON t(a) USING HASH;
CREATE INDEX i_bad ON t(a) ALGORITHM=FAST;
SELECT INDEX_NAME, INDEX_TYPE, IS_VISIBLE FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA='d01a_idx_opt' AND TABLE_NAME='t' ORDER BY INDEX_NAME;
```
**独立预期**：i_inv `IS_VISIBLE='NO'`；i_h 在 InnoDB 被接受但 `INDEX_TYPE='BTREE'`（warning）；i_bad 报 1800 且无 i_bad 行；失败后 i_inv/i_h 保持，行/列不变。**清理**：`DROP DATABASE d01a_idx_opt`。
**依据**：CREATE INDEX B4 绑定 13 步；B5 绑定 6 步。

### X5（删除/主键/外键依赖/失败残留）

**初态**：独立空库 `d01a_idx_drop`；`CREATE TABLE p(id INT PRIMARY KEY); CREATE TABLE c(id INT PRIMARY KEY,pid INT, KEY idx_pid(pid), CONSTRAINT fk_pid FOREIGN KEY(pid) REFERENCES p(id));` 插父子匹配行；另 `CREATE TABLE t(id INT PRIMARY KEY, a INT, KEY idx_a(a))` 插 2 行。
**动作**：
```sql
DROP INDEX idx_pid ON c;
SELECT COUNT(*) FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA='d01a_idx_drop' AND TABLE_NAME='c' AND INDEX_NAME='idx_pid';
DROP INDEX idx_a ON t;
DROP INDEX idx_a ON t;
DROP INDEX PRIMARY ON t;
DROP INDEX `PRIMARY` ON t;
SELECT IS_NULLABLE FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA='d01a_idx_drop' AND TABLE_NAME='t' AND COLUMN_NAME='id';
```
**独立预期**：被外键依赖的 `idx_pid` 删除预期 1553，索引/外键/行不变；`DROP INDEX idx_a` 成功且计数 0，第二次 1091；未加引号 PRIMARY 1064，`` `PRIMARY` `` 成功且 `id` 仍 NOT NULL；失败后约束/索引/行无新增残留。**清理**：`DROP DATABASE d01a_idx_drop`。
**依据**：DROP INDEX B6（索引计数/行/错误码绑定）；B3/B4 为 observed（1553/3750 需独立复验）。

## 4. 失败残留检查（统一清单）

对任何失败案例，紧接查：`information_schema.TABLES`（目标表计数）、`COLUMNS`（列数/列名/类型，特别确认没有隐藏 `#sql` 表或生成列）、`STATISTICS`（目标索引名/计数/SEQ/列/SUB_PART/IS_VISIBLE）、`TABLE_CONSTRAINTS`/`CHECK_CONSTRAINTS`/`REFERENTIAL_CONSTRAINTS`、`SHOW CREATE TABLE`、`SELECT COUNT(*)`+关键行；最后 `DROP DATABASE`。索引创建/删除最易“看似成功但留下重复/半成品”，不得只看 SQL 返回码。

## 5. 缺口

- B8 仅成功码；768/769/`SUB_PART`/键长需独立；B1 成功路径与 1061 已拆开但需分别复验；B10 的 65 字符/重名/缺列/缺表需独立预期。
- 并发 DDL 的 ALGORITHM/LOCK 实际等待/超时/元数据锁未测；多值索引在线创建、覆盖索引/EXPLAIN、FULLTEXT 分词、SPATIAL SRID 计划影响、COMPACT/NDB 键长、分区表索引均未测。
- CREATE INDEX 不能建主键（B7 绑定 1064）；DROP INDEX 被外键依赖 1553、`sql_require_primary_key` 3750、`ALGORITHM=INSTANT` 1845 需在独立初态确认；`PRIMARY` 反引号/大小写按手册与证据。
- 本专题不新增 statement ID；各案例仅文档设计，未运行，不能作为新实测或自动进入回归。
