# 临时表专题：创建/LIKE/AS SELECT、会话生命周期、分区与同语句引用限制

[W02E 目录](../README.md) · [索引](../index.jsonl) · [W02AR2 目录](../../w02ar2/README.md) · MySQL 8.0.22 · DDL 专题 · ` W02E-TEMPORARY-TABLES `

**稳定 ID**　`W02E-TEMPORARY-TABLES`　**别名/检索词**　临时表、TEMPORARY TABLE、会话临时表、LIKE、AS SELECT　**HELP**　—

> W02E 文档增补：自写规则、独立初态对照 SQL、限制与观察点；**未运行 SQL，不声明结果/执行计划/错误码/锁行为**。初稿/W02AR2 保留既有 W00 用例与证据入口；本页不替代。写法 A/B 各自使用独立初态，不共享前一步骤；不把手册规则当实测。

## 语法骨架

```sql
临时表入口：CREATE TEMPORARY TABLE [IF NOT EXISTS] t (...) | LIKE old | (LIKE old) | [IGNORE|REPLACE] [AS] query; DROP [TEMPORARY] TABLE [IF EXISTS] t; ALTER TABLE ...；临时表为会话级、与永久表同名时临时表优先；TEMPORARY 表不能分区；同一语句不能引用临时表两次（如 INSERT INTO tt SELECT ... FROM tt）。
```

## 规则与限制

- 生命周期：会话内可见；会话结束自动删除；不同会话可有同名临时表且互不可见；CREATE TEMPORARY 需 CREATE TEMPORARY TABLES 权限；同会话同名临时表与永久表并存，临时表遮蔽永久表；DROP TEMPORARY 只删当前会话临时表。
- 形态：列定义、LIKE/(LIKE)、AS SELECT/TABLE/VALUES、IGNORE/REPLACE、IF NOT EXISTS；只复制结构不复制数据（LIKE）；AS 查询会插入数据；PARTITION BY 在 8.0.22 不支持（W02AR2 标 unsupported）。
- 限制：不能分区；临时表不能在同一语句被引用两次（INSERT INTO tt SELECT ... FROM tt / TABLE tt）；触发器不能建在临时表上；临时表不参与普通崩溃恢复/部分复制/外键限制；临时表 DDL 通常不隐式提交（15.3.3 清单）。
- 变换/DDL：RENAME TABLE 不适用于临时表（用 ALTER TABLE ... RENAME）；DROP TEMPORARY 与普通 DROP 区分；临时表可与普通表同名遮蔽；会话断开清理；查询时优先临时表。

- 临时表与事务/回滚/崩溃恢复/复制/外键/触发器/存储程序、临时表 DDL 隐式提交边界、LIKE/AS SELECT 的属性复制差异、同名遮蔽、RENAME/ALTER 临时表、临时表引用两次限制、内部临时表溢出等未穷举；按 15.1.20.2/15.1.20.3/15.1.20.4/15.3.3/10.4.4 回查。
- 不预填行为/错误码；不把临时表当普通表实测。

## 独立初态对照 SQL

### 对照 1：CREATE TEMPORARY TABLE vs 普通 CREATE TABLE

**独立初态**：独立初态：无同名表；两会话 A/B 各自独立；A 建临时表并插入，B 查同名。

```sql
-- 写法 A
CREATE TEMPORARY TABLE t_tmp (id INT PRIMARY KEY, v INT); INSERT INTO t_tmp VALUES (1,10); SELECT * FROM t_tmp;

-- 写法 B
CREATE TABLE t_tmp (id INT PRIMARY KEY, v INT); INSERT INTO t_tmp VALUES (1,10); SELECT * FROM t_tmp; -- B 会话也可查
```

**观察点（待验证；不预填结果）**：临时表仅 A 会话可见/会话结束自动删；普通表全局可见/需显式 DROP；临时表 DDL 不隐式提交（按 15.3.3）；观察 B 会话可见性/会话断开后；不预设。

### 对照 2：LIKE vs AS SELECT

**独立初态**：独立初态：基表 t(id INT PRIMARY KEY, v INT) 初值 (1,10),(2,20)；两副本分别建临时表。

```sql
-- 写法 A
CREATE TEMPORARY TABLE tt LIKE t; SELECT COUNT(*) FROM tt;

-- 写法 B
CREATE TEMPORARY TABLE tt AS SELECT id, v FROM t; SELECT COUNT(*) FROM tt;
```

**观察点（待验证；不预填结果）**：LIKE 只复制结构（不复制数据/部分属性按文档）；AS SELECT 复制查询结果数据但不保留全部索引/约束；观察行数/索引/列；不预设全部属性差异。

### 对照 3：临时表同表 INSERT SELECT vs 普通表

**独立初态**：独立初态：普通表 t(id PK,v) 初值 (1,10)；临时表 tt(id PK,v) 初值 (1,10)；两副本独立。

```sql
-- 写法 A
CREATE TEMPORARY TABLE tt (id INT PRIMARY KEY, v INT); INSERT INTO tt VALUES (1,10); INSERT INTO tt (id,v) SELECT id, v+1 FROM tt;

-- 写法 B
CREATE TABLE t (id INT PRIMARY KEY, v INT); INSERT INTO t VALUES (1,10); INSERT INTO t (id,v) SELECT id, v+1 FROM t;
```

**观察点（待验证；不预填结果）**：临时表在同一语句被引用两次不允许（文档）；普通表可作为目标+FROM 源（内部临时表）；观察错误/行；不预设错误码。

### 对照 4：临时表分区 vs 普通表分区

**独立初态**：独立初态：tmp 与 t 分别独立创建（每写法独立）。

```sql
-- 写法 A
CREATE TEMPORARY TABLE tmp (id INT) PARTITION BY HASH(id) PARTITIONS 2;

-- 写法 B
CREATE TABLE t (id INT) PARTITION BY HASH(id) PARTITIONS 2;
```

**观察点（待验证；不预填结果）**：8.0.22 临时表不能分区（partitioning-limitations；W02AR2 标 unsupported）；普通表可；观察错误/表是否存在；不把临时表分区当合法。

## 版本、后版本排除与待核实

**版本/排除**：8.0.22；临时表 8.0；临时表不能分区；不可见列/GIPK 后版本排除；无 8.0.23+ 专属临时表语法。

**未确认/待核实**：
- 临时表事务/崩溃/复制/外键/触发器/DDL 隐式提交、LIKE/AS SELECT 属性保留、同名遮蔽/会话清理、同语句引用两次限制、错误码留实测/后续；不预填。

- 证据状态：`document_increment`；仅文档级；初稿/W00/R6 的 `behavior`/`observed` 入口按原条件回查，本页不升级。

## 来源定位

- 15.1.20.2（create-temporary-table）；15.1.20.3（create-table-like）；15.1.20.4（create-table-select）；15.1.32（drop-table）；15.3.3（implicit-commit）；10.4.4（internal-temporary-tables）；26.6（partitioning-limitations）；nodes create-temporary-table,create-table-like,create-table-select,drop-table,implicit-commit,internal-temporary-tables,partitioning-limitations
- 本机参考：`breadth-8022/official/help-8.0.22.json`（HELP 无独立 HELP）、`breadth-8022/official/mysql-8.0.info.gz`、`breadth-8022/official/news-8-0-22.html`；章节号由 `breadth-8022/data/sections.jsonl` 的节点反查；节点（数组）：create-temporary-table, create-table-like, create-table-select, drop-table, implicit-commit, internal-temporary-tables, partitioning-limitations。
- 初稿：无独立初稿（W02E 交叉页，关联 15.1 对应语句与 W02AR2）；W02AR2：`breadth-work/w02ar2/`。
