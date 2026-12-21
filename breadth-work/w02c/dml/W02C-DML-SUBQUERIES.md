# DML 子查询与物化交叉页（W02C）

[W02C 目录](../README.md) · [索引](../index.jsonl) · MySQL 8.0.22 · SELECT/子查询 · ` W02C-DML-SUBQUERIES `

**稳定 ID**　`W02C-DML-SUBQUERIES`　**别名/检索词**　DML 子查询、同表 INSERT SELECT、目标表子查询、物化　**HELP**　—

> W02C 文档增补：自写规则概括、对照 SQL 与观察点；**未运行 SQL，不声明结果/执行次数/执行计划**。初稿与 W02B 保留既有 W00 用例/证据入口；本页不替代它们。语法骨架与示例分离；具体前提需按表结构/会话/版本准备。

## 语法骨架

```sql
交叉专题（非新 SQL 语句）：普通表同表 INSERT ... SELECT、临时表限制、UPDATE/DELETE 读取目标表、CTE/派生表与物化；关联 ID 15.2-INSERT-SELECT、15.2-UPDATE、15.2-DELETE、15.2-DERIVED-TABLE、15.2-WITH。
```

## 规则与边界

- **INSERT ... SELECT 同表**：目标表可出现在 SELECT 的 FROM（或 TABLE 目标）；但**不能在子查询中同时 SELECT 目标表**；同表时服务器使用内部临时表装载 SELECT 行；目标/来源同表需用唯一别名避免歧义。
- **临时表**：`INSERT INTO t ... SELECT ... FROM t` 或 `INSERT INTO t ... TABLE t` 在 t 为 TEMPORARY 表时不允许（临时表在同一语句不能被引用两次）；普通表允许。
- **UPDATE 单表**：不能直接在子查询中 SELECT 目标表（1093 类）；文档绕行：多表 UPDATE + 派生表别名（需物化：NO_MERGE 或 derived_merge=off，或改写为不含 IN/EXISTS 的派生表），或多表直接 JOIN 派生表。
- **DELETE**：不能删除目标表同时在同一子查询中 SELECT 它；多表 DELETE 的派生表/CTE 绕行需按语法与物化核对；不要假设 CTE 自动物化或自动合法。
- **CTE 物化**：WITH 允许出现在 UPDATE/DELETE 前；CTE 可被合并/物化，文档未保证只执行一次；W02B 阅读版指出 CTE 读取目标表的合法性/物化需 W02C 展开；本页给对照与观察点，不判定实测结果。
- **多表 UPDATE/DELETE**：table_references 可含派生表、JOIN、别名，且可带分区引用；ORDER BY/LIMIT 不适用于多表形式；不要因此把 PARTITION 与 ORDER/LIMIT 一并视为禁止。
- **执行次数**：逻辑相关 ≠ 每行执行一次；派生表合并/物化、半连接、CTE 物化由优化器决定；需 EXPLAIN/状态观察，不能由 SQL 文本断言。

## 对照 SQL

### 对照 1：普通表同表 INSERT SELECT

**前提**：普通表 t（非 TEMPORARY）；id 主键；先记录行数；同一会话。

```sql
-- A
INSERT INTO t (id, v) SELECT id, v+1 FROM t;

-- B
INSERT INTO t (id, v) SELECT id, v+1 FROM t WHERE id < 10;
```

**观察点**：A 目标表作为 FROM 源，文档称使用内部临时表；B 加 WHERE 限制来源；观察复制后的行数/自增/重复键；不要在同语句子查询中再读 t。

### 对照 2：临时表同表 INSERT SELECT

**前提**：临时表 tt；两式均同一会话；8.0.22。

```sql
-- A
CREATE TEMPORARY TABLE tt (id INT PRIMARY KEY, v INT); INSERT INTO tt VALUES (1,10); INSERT INTO tt (id, v) SELECT id, v+1 FROM tt;

-- B
CREATE TEMPORARY TABLE tt (id INT PRIMARY KEY, v INT); INSERT INTO tt VALUES (1,10); INSERT INTO tt (id, v) SELECT id, v+1 FROM tt AS src;
```

**观察点**：文档明确：TEMPORARY 表不能被同语句引用两次，A/B 预期受限；对照可改为普通表或分两步/临时中转表（如 tt2）。观察错误与限制，不把 B 当合法。

### 对照 3：UPDATE 同表子查询与派生表

**前提**：items 普通表（非分区/临时）；先记录 retail；更新前备份/事务；同会话。

```sql
-- A
UPDATE items SET retail=retail*0.9 WHERE id IN (SELECT id FROM items WHERE retail/wholesale>=1.3 AND quantity<100);

-- B
UPDATE /*+ NO_MERGE(discounted) */ items, (SELECT id FROM items WHERE retail/wholesale>=1.3 AND quantity<100) AS discounted SET items.retail=items.retail*0.9 WHERE items.id=discounted.id;
```

**观察点**：A 文档示例为 1093 类同表子查询；B 多表 UPDATE+派生表+NO_MERGE 为文档绕行；观察执行错误/行数/derived_merge 设置；不预填成功。

### 对照 4：UPDATE 同表 CTE 与物化

**前提**：items 普通表；同会话；8.0.22 支持 WITH UPDATE；先记录目标行。

```sql
-- A
WITH c AS (SELECT id FROM items WHERE retail/wholesale>=1.3 AND quantity<100) UPDATE items SET retail=retail*0.9 WHERE id IN (SELECT id FROM c);

-- B
UPDATE items SET retail=retail*0.9 WHERE retail/wholesale>=1.3 AND quantity<100;
```

**观察点**：A 用 CTE 读取目标表；是否触发 1093 取决于优化器是否物化/合并（文档未保证）；B 直接条件；观察错误/执行计划/行数，标待核实。

### 对照 5：DELETE 同表子查询

**前提**：items 普通表（非临时）；先记录行数；8.0.22。

```sql
-- A
DELETE FROM items WHERE id IN (SELECT id FROM items WHERE retail/wholesale>=1.3);

-- B
DELETE items FROM items JOIN (SELECT id FROM items WHERE retail/wholesale>=1.3) AS d ON items.id=d.id;
```

**观察点**：A 文档明确不能删除同时子查询同表；B 多表 DELETE+派生表绕行；观察 1093/结果；派生表物化/合并影响需核对。

### 对照 6：CTE 与多次引用/执行次数

**前提**：t 普通表；记录行数；无写操作。

```sql
-- A
WITH c AS (SELECT id FROM t WHERE v>0) SELECT COUNT(*) FROM c;

-- B
WITH c AS (SELECT id FROM t WHERE v>0) SELECT COUNT(*) FROM c JOIN c AS c2 ON c.id=c2.id;
```

**观察点**：两次引用同一 CTE 的逻辑结果/执行次数由优化器决定；观察 EXPLAIN/行数，不假定只执行一次；与临时表物化区别。

## 版本、排除与待核实

**版本/排除**：8.0.22；INSERT SELECT 同表/临时表限制见 15.2.7.1；UPDATE 1093 绕行见 15.2.17；WITH 8.0；CTE/派生表物化受 optimizer_switch/derived_merge/hint 影响；NO_MERGE 8.0 可用。

**未确认/待核实**：
- CTE 在 UPDATE/DELETE 读取目标表是否允许/是否物化：手册未给统一结论，必须标待核实并以目标版本实测/EXPLAIN 复核。
- DELETE 的派生表/CTE 绕行、多表 UPDATE/DELETE 引用分区时的限制、临时表与 CTE 组合、半连接/物化/执行次数、affected 行计数均不预填结果。
- 本页不是新 SQL 语句，不新增 W00 ID；稳定 ID `W02C-DML-SUBQUERIES` 为 W02C 交叉页，关联 `15.2-INSERT-SELECT`、`15.2-UPDATE`、`15.2-DELETE`、`15.2-DERIVED-TABLE`、`15.2-WITH` 与 DDL `15.1-CREATE-TEMPORARY-TABLE`。

- 证据状态：`document_increment`；仅文档级；初稿/W00/R6 的 `behavior`/`observed` 入口仍按原条件回查，本页不引用/升级为实测。

## 来源定位

- 15.2.7.1 INSERT ... SELECT（target table/temporary table 限制）；15.2.17 UPDATE（1093 与派生表/NO_MERGE 绕行）；15.2.2 DELETE（同表子查询限制）；15.2.15.8 Derived Tables；15.2.20 WITH；nodes insert,insert-select,update,delete,derived-tables,subquery-restrictions,derived-table-optimization,with,create-temporary-table
- 本机参考：`breadth-8022/official/help-8.0.22.json`（HELP 无独立 HELP）、`breadth-8022/official/mysql-8.0.info.gz`、`breadth-8022/official/news-8-0-22.html`；节点：insert, insert-select, update, delete, derived-tables, subquery-restrictions, derived-table-optimization, with, create-temporary-table。
- 初稿：无独立初稿（W02C 交叉页，关联 15.2-INSERT-SELECT / 15.2-UPDATE / 15.2-DELETE / 15.2-DERIVED-TABLE / 15.2-WITH）；W02B：无同名 W02B 页。
