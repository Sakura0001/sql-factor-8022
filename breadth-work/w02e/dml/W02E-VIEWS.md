# 视图专题：创建替换、修改删除、算法、权限、可更新性与检查选项

[W02E 目录](../README.md) · [索引](../index.jsonl) · [W02AR2 目录](../../w02ar2/README.md) · MySQL 8.0.22 · DDL 专题 · ` W02E-VIEWS `

**稳定 ID**　`W02E-VIEWS`　**别名/检索词**　视图、VIEW、MERGE、TEMPTABLE、WITH CHECK OPTION、DEFINER、INVOKER、可更新视图　**HELP**　—

> W02E 文档增补：自写规则、独立初态对照 SQL、限制与观察点；**未运行 SQL，不声明结果/执行计划/错误码/锁行为**。初稿/W02AR2 保留既有 W00 用例与证据入口；本页不替代。写法 A/B 各自使用独立初态，不共享前一步骤；不把手册规则当实测。

## 语法骨架

```sql
视图入口：CREATE [OR REPLACE] [ALGORITHM = {UNDEFINED|MERGE|TEMPTABLE}] [DEFINER = user] [SQL SECURITY {DEFINER|INVOKER}] VIEW v [(cols)] AS select_statement [WITH [CASCADED|LOCAL] CHECK OPTION]；ALTER VIEW（已存在时修改）；DROP VIEW [IF EXISTS] v [,v...] [RESTRICT|CASCADE]。
```

## 规则与限制

- 算法：UNDEFINED 由优化器选 MERGE/TEMPTABLE；MERGE 可合并则合并；TEMPTABLE 物化；含聚合/DISTINCT/GROUP BY/HAVING/UNION/子查询/某些 LIMIT 等结构可能不可合并，实际选择需按 27.5.2/EXPLAIN 核对；当前 MERGE 常量投影例子不能证明使用了 MERGE。
- 可更新性：视图可更新需满足基表/列/连接/聚合/集合/派生表等限制（27.9）；多表视图/聚合/UNION/派生表等通常不可更新；生成列在视图中可更新但只能赋 DEFAULT（按生成列规则）。
- 检查选项：WITH CASCADED CHECK OPTION（默认，级联到底层视图）/ WITH LOCAL CHECK OPTION（仅本视图条件）对 INSERT/UPDATE 可见行约束；不带 CHECK OPTION 不检查；视图条件对写入的影响按可更新性。
- 权限/DEFINER：SQL SECURITY DEFINER（默认）用定义者权限；INVOKER 用调用者权限；DEFINER 需权限/存在；ALTER VIEW 可改算法/DEFINER/SECURITY/列/查询/检查选项；CREATE OR REPLACE 替换（权限/依赖限制）。
- 删除/依赖：DROP VIEW 可多视图，RESTRICT/CASCADE 兼容解析；依赖视图/表删除限制（被引用视图/基表）；SHOW CREATE VIEW/INFORMATION_SCHEMA.VIEWS；视图元数据锁；视图与临时表/CTE/生成列/权限交互按文档。

- 视图算法选择/合并条件、可更新性/检查选项/连接/UNION/派生表/子查询/窗口/CTE 限制、DEFINER/INVOKER 权限与安全、视图与临时表/生成列/触发器/外键交互、依赖删除限制/元数据锁未穷举；按 27.5.2/27.9/15.1.23/15.1.11/15.1.35 回查。
- 不预填算法、可更新性、错误码；SHOW CREATE VIEW 输出格式非语法。

## 独立初态对照 SQL

### 对照 1：MERGE 可合并 vs 聚合不可合并

**独立初态**：独立初态：普通表 t(id INT PRIMARY KEY, v INT) 初值 (1,10),(2,20)；每写法独立创建视图。

```sql
-- 写法 A
CREATE ALGORITHM=MERGE VIEW v_merge AS SELECT id, v FROM t WHERE v > 0;

-- 写法 B
CREATE ALGORITHM=MERGE VIEW v_agg AS SELECT id, SUM(v) AS s FROM t GROUP BY id;
```

**观察点（待验证；不预填结果）**：可合并视图（单纯投影/过滤）可尝试 MERGE；含聚合/GROUP BY 等不可合并，需按 27.5.2 核对算法选择/回退（可能 TEMPTABLE 或错误）；观察 SHOW CREATE VIEW/EXPLAIN；不预填算法结果。

### 对照 2：CASCADED vs LOCAL CHECK OPTION

**独立初态**：独立初态：基表 t(id INT PRIMARY KEY, v INT) 初值 (1,10),(2,20)；创建嵌套视图 v1→v2，分别在 v2 上 WITH CASCADED/LOCAL CHECK OPTION。

```sql
-- 写法 A
CREATE VIEW v1 AS SELECT * FROM t WHERE id < 10; CREATE VIEW v2 AS SELECT * FROM v1 WHERE v > 5 WITH CASCADED CHECK OPTION; INSERT INTO v2 (id,v) VALUES (12,6);

-- 写法 B
CREATE VIEW v1 AS SELECT * FROM t WHERE id < 10; CREATE VIEW v2 AS SELECT * FROM v1 WHERE v > 5 WITH LOCAL CHECK OPTION; INSERT INTO v2 (id,v) VALUES (12,6);
```

**观察点（待验证；不预填结果）**：CASCADED 检查本视图及底层视图条件（v1.id<10），LOCAL 只检查 v2 条件（v>5）；插入 id=12 在 CASCADED 应被拒、LOCAL 可能允许（若可更新）；观察错误/行是否写入；不预设。

### 对照 3：CREATE OR REPLACE vs ALTER

**独立初态**：独立初态：视图 v 已存在（v=SELECT id FROM t），基表 t 存在；两副本各自准备。

```sql
-- 写法 A
CREATE OR REPLACE VIEW v AS SELECT id, v FROM t;

-- 写法 B
ALTER VIEW v AS SELECT id, v FROM t;
```

**观察点（待验证；不预填结果）**：两者均可替换定义；CREATE OR REPLACE 可创建/替换、ALTER 要求已存在；权限/列/算法等检查按语句；观察定义/权限/依赖；不预设等价。

### 对照 4：可更新单表视图 vs 聚合视图

**独立初态**：独立初态：t(id PK,v) 初值 (1,10),(2,20)；两副本分别建视图并尝试 UPDATE。

```sql
-- 写法 A
CREATE VIEW v_up AS SELECT id, v FROM t WHERE v > 0; UPDATE v_up SET v=11 WHERE id=1;

-- 写法 B
CREATE VIEW v_agg AS SELECT id, SUM(v) AS s FROM t GROUP BY id; UPDATE v_agg SET s=0 WHERE id=1;
```

**观察点（待验证；不预填结果）**：单表简单投影/过滤视图通常可更新（受 27.9 限制）；聚合/分组视图通常不可更新；观察错误/行变化；不预填可更新性判定。

## 版本、后版本排除与待核实

**版本/排除**：8.0.22；视图 8.0；WITH CHECK OPTION/CASCADED/LOCAL 8.0；不可见列 8.0.23+ 与视图 * 隐藏语义排除；GIPK 8.0.30+ 排除；8.0.31+ 集合运算排除（视图查询中亦不可用）。

**未确认/待核实**：
- MERGE/TEMPTABLE 实际算法、不可合并查询清单、可更新性/检查选项行为、DEFINER/INVOKER 权限、依赖/元数据锁、视图中的生成列/临时表、错误码留实测/后续。
- W02AR2 已指出当前 MERGE 示例不能推断实际使用合并算法；本页用基表+不可合并查询给对照，仍不预填结果。

- 证据状态：`document_increment`；仅文档级；初稿/W00/R6 的 `behavior`/`observed` 入口按原条件回查，本页不升级。

## 来源定位

- 15.1.23（create-view）；15.1.11（alter-view）；15.1.35（drop-view）；27.5.2（view-algorithms）；27.9（view-restrictions）；15.1.20.8（generated columns）；nodes create-view,alter-view,drop-view,view-algorithms,view-restrictions,create-table-generated-columns
- 本机参考：`breadth-8022/official/help-8.0.22.json`（HELP 无独立 HELP）、`breadth-8022/official/mysql-8.0.info.gz`、`breadth-8022/official/news-8-0-22.html`；章节号由 `breadth-8022/data/sections.jsonl` 的节点反查；节点（数组）：create-view, alter-view, drop-view, view-algorithms, view-restrictions, create-table-generated-columns。
- 初稿：无独立初稿（W02E 交叉页，关联 15.1 对应语句与 W02AR2）；W02AR2：`breadth-work/w02ar2/`。
