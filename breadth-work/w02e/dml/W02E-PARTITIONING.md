# 分区专题：定义、子分区、维护、交换、显式选择与引擎限制

[W02E 目录](../README.md) · [索引](../index.jsonl) · [W02AR2 目录](../../w02ar2/README.md) · MySQL 8.0.22 · DDL 专题 · ` W02E-PARTITIONING `

**稳定 ID**　`W02E-PARTITIONING`　**别名/检索词**　分区、PARTITION、SUBPARTITION、RANGE、LIST、HASH、KEY、EXCHANGE PARTITION、分区维护　**HELP**　—

> W02E 文档增补：自写规则、独立初态对照 SQL、限制与观察点；**未运行 SQL，不声明结果/执行计划/错误码/锁行为**。初稿/W02AR2 保留既有 W00 用例与证据入口；本页不替代。写法 A/B 各自使用独立初态，不共享前一步骤；不把手册规则当实测。

## 语法骨架

```sql
分区入口：CREATE TABLE ... PARTITION BY {[LINEAR] HASH|KEY|RANGE|LIST|RANGE COLUMNS|LIST COLUMNS} ... [SUBPARTITION BY ...] (partition_definition...); ALTER TABLE ... ADD/DROP/REORGANIZE/COALESCE/EXCHANGE/TRUNCATE/ANALYZE/CHECK/OPTIMIZE/REBUILD/REPAIR PARTITION; ALTER TABLE ... PARTITION BY ... / REMOVE PARTITIONING；显式选择 SELECT/INSERT/UPDATE/DELETE ... PARTITION (p,...)。
```

## 规则与限制

- 定义：HASH/KEY（[LINEAR]、KEY ALGORITHM=1|2）、RANGE/LIST（含 COLUMNS）；可 PARTITIONS n、SUBPARTITION BY [LINEAR] HASH|KEY、SUBPARTITIONS n；PARTITION_DEFINITION 支持 VALUES LESS THAN/IN/MAXVALUE、ENGINE/COMMENT/DATA DIRECTORY/MAX_ROWS/TABLESPACE 等。
- 维护：ADD/DROP/REORGANIZE/COALESCE（HASH/KEY 减分区）、EXCHANGE、TRUNCATE、ANALYZE/CHECK/OPTIMIZE/REBUILD/REPAIR；ALTER TABLE 的 PARTITION BY 与 REMOVE PARTITIONING；分区操作属于 alter_option，独立 PARTITION BY 位于 alter_options 之后且不加逗号。
- 交换：EXCHANGE PARTITION p WITH TABLE nt [WITH|WITHOUT VALIDATION]，两侧结构/字符集/行格式等需满足限制；默认 WITH VALIDATION；WITHOUT VALIDATION 跳过逐行校验；子分区也可交换；一次一个分区/表。
- 显式选择：SELECT ... PARTITION (p,...)、INSERT ... PARTITION、UPDATE/DELETE ... PARTITION 可限定分区；不匹配行/无匹配分区/未知分区行为按语句；多表 UPDATE/DELETE 的表引用可带分区引用。
- 引擎/限制：InnoDB 分区表；MyISAM/MEMORY 等限制；NDB 仅 KEY/LINEAR KEY 等；TEMPORARY 表不可分区（8.0.22 不支持）；分区表的外键/唯一键/全文/空间/临时表/存储过程等限制按 26.6；分区裁剪/执行计划非语法。
- 版本：8.0.22 支持的分区类型/选项；`AUTOEXTEND_SIZE`/不可见列等非分区后版本项另见 DDL；分区子句/子分区/交换需目标版本手册核对。

- 引擎限制/分区键/唯一键/外键/全文/空间/临时表/存储程序限制、子分区规则、最大分区数、分区裁剪与执行计划、交换的完整前提、维护的锁/算法、分区表 ALTER 限制未穷举；按 26.6/26.3/17.12.1 回查。
- 分区表与 XA/复制/备份/并行查询等交互不属本页；不预填。

## 独立初态对照 SQL

### 对照 1：RANGE 定义 vs 维护

**独立初态**：独立初态：普通表 t(id INT, v INT) 已存在；两副本各自准备表/数据（不共享后续步骤）。

```sql
-- 写法 A
CREATE TABLE t (id INT, v INT) PARTITION BY RANGE (id) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN MAXVALUE);

-- 写法 B
CREATE TABLE t (id INT, v INT) PARTITION BY RANGE (id) (PARTITION p0 VALUES LESS THAN (10)); ALTER TABLE t ADD PARTITION (PARTITION p1 VALUES LESS THAN MAXVALUE);
```

**观察点（待验证；不预填结果）**：两路径得到相同分区结构；RANGE 定义需最后 MAXVALUE 或覆盖；维护 ADD/DROP/REORGANIZE 需满足分区类型/数据条件；观察 information_schema.PARTITIONS/ SHOW CREATE TABLE；不预设数据迁移代价。

### 对照 2：HASH vs KEY 分区

**独立初态**：独立初态：t(id INT, v INT)；两副本独立。

```sql
-- 写法 A
CREATE TABLE t (id INT, v INT) PARTITION BY HASH(id) PARTITIONS 4;

-- 写法 B
CREATE TABLE t (id INT, v INT) PARTITION BY KEY(id) PARTITIONS 4;
```

**观察点（待验证；不预填结果）**：HASH 用表达式/整数列；KEY 用列清单且可 [LINEAR]、ALGORITHM=1|2（迁移兼容）；分区数/引擎限制按文档；观察分区分布/定义；不预设裁剪。

### 对照 3：子分区 vs 无子分区

**独立初态**：独立初态：t(id INT, d INT)；两副本独立。

```sql
-- 写法 A
CREATE TABLE t (id INT, d INT) PARTITION BY RANGE (id) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN MAXVALUE);

-- 写法 B
CREATE TABLE t (id INT, d INT) PARTITION BY RANGE (id) SUBPARTITION BY HASH(d) SUBPARTITIONS 2 (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN MAXVALUE);
```

**观察点（待验证；不预填结果）**：子分区在主分区下再分；SUBPARTITION BY 仅 HASH/KEY；观察分区/子分区数量与定义；子分区对维护/交换/唯一键限制需核对。

### 对照 4：EXCHANGE 默认校验 vs WITHOUT VALIDATION

**独立初态**：独立初态：分区表 pt(id INT, v INT) PARTITION BY RANGE(id) (p0<10,p1<MAXVALUE)，普通表 nt(id INT, v INT)；nt/ p0 独立初态。

```sql
-- 写法 A
ALTER TABLE pt EXCHANGE PARTITION p0 WITH TABLE nt;

-- 写法 B
ALTER TABLE pt EXCHANGE PARTITION p0 WITH TABLE nt WITHOUT VALIDATION;
```

**观察点（待验证；不预填结果）**：默认 WITH VALIDATION 逐行检查范围；WITHOUT VALIDATION 跳过范围检查（仍受结构/字符集/行格式/引擎等条件）；一次一个分区/表；观察交换前后行/结构/错误；不预设成功。

### 对照 5：分区表 vs TEMPORARY 表

**独立初态**：独立初态：普通表 t 与临时表 tmp 分别在各会话独立创建，分别尝试分区。

```sql
-- 写法 A
CREATE TABLE t (id INT) PARTITION BY HASH(id) PARTITIONS 2;

-- 写法 B
CREATE TEMPORARY TABLE tmp (id INT) PARTITION BY HASH(id) PARTITIONS 2;
```

**观察点（待验证；不预填结果）**：临时表不能分区（partitioning-limitations；W02AR2 标 unsupported）；普通表可分区；观察 8.0.22 错误/限制；不把临时表分区当合法。

## 版本、后版本排除与待核实

**版本/排除**：8.0.22；分区 8.0 支持；TEMPORARY 不可分区；AUTOEXTEND_SIZE 8.0.23+ 排除（表/表空间）；不可见列 8.0.23+ 排除；8.0.31+ INTERSECT/EXCEPT 与分区无关；分区引擎限制以目标版手册为准。

**未确认/待核实**：
- 具体分区裁剪/执行计划/锁/ALTER 算法、子分区交换、COMPOSITE 限制、KEY ALGORITHM=1/2 行为、MAXVALUE 边界、分区表与 FK/全文/空间索引的限制留实测/后续。
- W02AR2 已标临时表分区 unsupported；本页不重新判定其 8.0.22 行为。

- 证据状态：`document_increment`；仅文档级；初稿/W00/R6 的 `behavior`/`observed` 入口按原条件回查，本页不升级。

## 来源定位

- 26.1（partitioning-overview）；26.2（partitioning-types）；26.3.3（partitioning-management-exchange）；26.3.4（partitioning-maintenance）；26.6（partitioning-limitations）；26.6.2（partitioning-limitations-storage-engines）；15.1.9.1（alter-table-partition-operations）；15.1.20（create-table）；nodes create-table,alter-table,alter-table-partition-operations,partitioning-overview,partitioning-types,partitioning-management-exchange,partitioning-maintenance,partitioning-limitations,partitioning-limitations-storage-engines
- 本机参考：`breadth-8022/official/help-8.0.22.json`（HELP 无独立 HELP）、`breadth-8022/official/mysql-8.0.info.gz`、`breadth-8022/official/news-8-0-22.html`；章节号由 `breadth-8022/data/sections.jsonl` 的节点反查；节点（数组）：create-table, alter-table, alter-table-partition-operations, partitioning-overview, partitioning-types, partitioning-management-exchange, partitioning-maintenance, partitioning-limitations, partitioning-limitations-storage-engines。
- 初稿：无独立初稿（W02E 交叉页，关联 15.1 对应语句与 W02AR2）；W02AR2：`breadth-work/w02ar2/`。
