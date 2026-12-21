# W02C · MySQL 8.0.22 SELECT 与子查询知识文档

按 [docs-first.md](../../reviews/breadth-8022/docs-first.md) 与 [W02B 简评](../../reviews/breadth-8022/W02B/assessment.md) 执行：第 30 轮只补 SELECT／子查询专题与 DML 子查询/物化交叉页。**文档优先、验证后置**；未运行 SQL、未做全量验证/打包、未改初稿、未复制官方正文；旧版/初稿/reviews/计划/R6/exports/证据只读。

## 入口

- **W02C 目录**：本 README；26 篇分主题文档 `dml/<ID>.md`（25 个既有稳定 ID + 1 个交叉页 `W02C-DML-SUBQUERIES`）；[index.jsonl](index.jsonl)（26 行：稳定 ID/别名/版本/来源/路径）。
- **DDL**：[SQL 知识文档总目录](../../docs/sql-8022/README.md)（47 DDL）；[W02AR2 交接](../../breadth-work/handoff/w02ar2.md)。
- **DML 初稿**：[docs/sql-8022/dml/](../../docs/sql-8022/dml/)（只读）；**W02B 增补**：[W02B 目录](../../breadth-work/w02b/README.md)。每篇 W02C 顶部按文件所在目录计算相对链接：初稿 `../../../docs/...`、W02B `../../w02b/...`、索引 `../index.jsonl`。
- 后续：W02D（事务与锁）、W02E（DDL 专题）、W02F（其余语句）不在本批。

## 覆盖范围（按专题）

- **投影与输出**：`15.2-SELECT`（投影项/别名/`*` 与 `t.*`/DISTINCT/查询提示/子句顺序）、`15.2-SELECT-INTO`（OUTFILE/DUMPFILE/变量、格式/位置/安全目录）。
- **表源与连接**：`15.2-JOIN`（ON/USING/NATURAL、INNER/LEFT/RIGHT/CROSS/STRAIGHT、外连接 ON vs WHERE、分区表源）、`15.2-DUAL`。
- **谓词与三值逻辑**：`15.2-SELECT-WHERE`（TRUE/UNKNOWN、NULL 比较、AND/OR/NOT、IN/NOT IN、EXISTS、空集）、`15.2-IN-SUBQUERY`、`15.2-EXISTS-SUBQUERY`、`15.2-QUANTIFIED-SUBQUERY`。
- **分组与 HAVING**：`15.2-SELECT-GROUP-BY`（WHERE vs HAVING、GROUP BY 别名/序号、WITH ROLLUP、ONLY_FULL_GROUP_BY、函数依赖）。
- **窗口与帧**：`15.2-SELECT-WINDOW`（PARTITION/ORDER、ROWS vs RANGE、帧边界、命名窗口、HAVING/ORDER 位置、窗口不可放 WHERE）。
- **排序/分页**：`15.2-SELECT-ORDER-BY-LIMIT`（别名/序号、LIMIT 两种写法、无 ORDER BY 无序、参数限制）。
- **锁定读**：`15.2-SELECT-LOCKING-READ`（FOR UPDATE/SHARE、OF、NOWAIT/SKIP LOCKED、旧式 LOCK IN SHARE MODE、事务/隔离前置留 W02D）。
- **集合**：`15.2-SET-OPERATIONS`、`15.2-UNION`、`15.2-TABLE`、`15.2-VALUES`、`15.2-PARENTHESIZED-QUERY-EXPRESSIONS`（去重/ALL、分支/整体 ORDER/LIMIT、类型/列名、TABLE/VALUES 8.0.19+、VALUES LIMIT 8.0.21+、INTERSECT/EXCEPT 8.0.31+ 排除）。
- **CTE 与递归**：`15.2-WITH`（单 WITH/前向引用/作用域/CTE 与派生表/执行次数不保证）、`15.2-WITH-RECURSIVE`（锚点/递归成员/UNION ALL|DISTINCT/限制/LIMIT 8.0.19+）。
- **子查询**：`15.2-SUBQUERIES` 总览；`15.2-SCALAR-SUBQUERY`（单值/空集 NULL/多行错误/位置）；`15.2-ROW-SUBQUERY`（行构造、列数、行= vs 逐列 AND、行 IN）；`15.2-IN-SUBQUERY`（多行 IN、NOT IN/NULL、空集）；`15.2-QUANTIFIED-SUBQUERY`（ANY/SOME/ALL、单列、空集/NULL）；`15.2-EXISTS-SUBQUERY`（行存在、NULL 行、多列多行）；`15.2-CORRELATED-SUBQUERY`（列作用域、逻辑相关 vs 执行次数、相关标量 vs JOIN 计数 0/NULL）；`15.2-DERIVED-TABLE`（别名/列数、合并/物化、聚合后再筛）；`15.2-LATERAL-DERIVED-TABLE`（8.0.14+、引用前表、与普通派生表/相关标量对比）。
- **DML 子查询与物化交叉页** `W02C-DML-SUBQUERIES`：普通表同表 `INSERT ... SELECT`（目标可读、子查询不得读目标、内部临时表）、TEMPORARY 表同表 INSERT SELECT 限制、UPDATE 单表同表子查询 1093 与派生表 `NO_MERGE` 绕行、DELETE 同表子查询/多表派生表、CTE 读取目标表合法性/物化待核实、多表 UPDATE/DELETE 分区引用与 ORDER/LIMIT 边界、逻辑相关与实际执行次数区分。

## 26 篇文档

| 主题 | 稳定 ID | 别名/检索词 | 类型 |
|---|---|---|---|
| [SELECT](dml/15.2-SELECT.md) | `15.2-SELECT` | SELECT ALL、SELECT DISTINCT、DISTINCTROW | 专题 |
| [SELECT INTO](dml/15.2-SELECT-INTO.md) | `15.2-SELECT-INTO` | INTO OUTFILE、INTO DUMPFILE | 专题 |
| [JOIN](dml/15.2-JOIN.md) | `15.2-JOIN` | INNER JOIN、LEFT JOIN、RIGHT JOIN、CROSS JOIN、NATURAL JOIN、STRAIGHT_JOIN、LEFT OUTER JOIN、RIGHT OUTER JOIN | 专题 |
| [SELECT WHERE](dml/15.2-SELECT-WHERE.md) | `15.2-SELECT-WHERE` | WHERE | 专题 |
| [SELECT GROUP BY](dml/15.2-SELECT-GROUP-BY.md) | `15.2-SELECT-GROUP-BY` | GROUP BY、HAVING、WITH ROLLUP | 专题 |
| [SELECT WINDOW](dml/15.2-SELECT-WINDOW.md) | `15.2-SELECT-WINDOW` | WINDOW、OVER、窗口子句 | 专题 |
| [SELECT ORDER BY LIMIT](dml/15.2-SELECT-ORDER-BY-LIMIT.md) | `15.2-SELECT-ORDER-BY-LIMIT` | ORDER BY、LIMIT、OFFSET | 专题 |
| [SELECT LOCKING READ](dml/15.2-SELECT-LOCKING-READ.md) | `15.2-SELECT-LOCKING-READ` | FOR UPDATE、FOR SHARE、LOCK IN SHARE MODE | 专题 |
| [DUAL](dml/15.2-DUAL.md) | `15.2-DUAL` | FROM DUAL | 专题 |
| [SET OPERATIONS](dml/15.2-SET-OPERATIONS.md) | `15.2-SET-OPERATIONS` | — | 专题 |
| [UNION](dml/15.2-UNION.md) | `15.2-UNION` | UNION ALL、UNION DISTINCT | 专题 |
| [TABLE](dml/15.2-TABLE.md) | `15.2-TABLE` | — | 专题 |
| [VALUES](dml/15.2-VALUES.md) | `15.2-VALUES` | VALUES ROW、TABLE VALUE CONSTRUCTOR | 专题 |
| [PARENTHESIZED QUERY EXPRESSIONS](dml/15.2-PARENTHESIZED-QUERY-EXPRESSIONS.md) | `15.2-PARENTHESIZED-QUERY-EXPRESSIONS` | PARENTHESIZED QUERY | 专题 |
| [WITH](dml/15.2-WITH.md) | `15.2-WITH` | CTE、COMMON TABLE EXPRESSION、公共表表达式 | 专题 |
| [WITH RECURSIVE](dml/15.2-WITH-RECURSIVE.md) | `15.2-WITH-RECURSIVE` | RECURSIVE CTE、CTE RECURSIVE | 专题 |
| [SUBQUERIES](dml/15.2-SUBQUERIES.md) | `15.2-SUBQUERIES` | SUBQUERY、子查询 | 专题 |
| [SCALAR SUBQUERY](dml/15.2-SCALAR-SUBQUERY.md) | `15.2-SCALAR-SUBQUERY` | — | 专题 |
| [ROW SUBQUERY](dml/15.2-ROW-SUBQUERY.md) | `15.2-ROW-SUBQUERY` | ROW CONSTRUCTOR | 专题 |
| [IN SUBQUERY](dml/15.2-IN-SUBQUERY.md) | `15.2-IN-SUBQUERY` | IN、NOT IN | 专题 |
| [QUANTIFIED SUBQUERY](dml/15.2-QUANTIFIED-SUBQUERY.md) | `15.2-QUANTIFIED-SUBQUERY` | ANY、SOME、ALL | 专题 |
| [EXISTS SUBQUERY](dml/15.2-EXISTS-SUBQUERY.md) | `15.2-EXISTS-SUBQUERY` | EXISTS、NOT EXISTS | 专题 |
| [CORRELATED SUBQUERY](dml/15.2-CORRELATED-SUBQUERY.md) | `15.2-CORRELATED-SUBQUERY` | — | 专题 |
| [DERIVED TABLE](dml/15.2-DERIVED-TABLE.md) | `15.2-DERIVED-TABLE` | DERIVED TABLES | 专题 |
| [LATERAL DERIVED TABLE](dml/15.2-LATERAL-DERIVED-TABLE.md) | `15.2-LATERAL-DERIVED-TABLE` | LATERAL | 专题 |
| [DML 子查询与物化交叉页](dml/W02C-DML-SUBQUERIES.md) | `W02C-DML-SUBQUERIES` | DML 子查询、同表 INSERT SELECT、目标表子查询、物化 | 交叉页 |

## 写作约定

1. **语法骨架与示例分离**：`## 语法骨架` 只给自写语法示意（可能含占位符/中文说明，不是可执行完整 SQL）；`## 对照 SQL` 给 A/B 两写法 + 准备前提 + 观察点；不把骨架当完整语句，不把候选当合法/实测。
2. **避免套话**：每组对照指定对象/数据前提、A/B 差异与观察点；逻辑结果、错误码、执行计划、锁等待、affected 行数均未被本批实测，写“观察/待核实”。
3. **来源与版本**：每篇列 HELP/章节/nodes、版本差异、后版本排除与未知项；8.0.22 目标，8.0.14+ LATERAL、8.0.19+ TABLE/VALUES ROW/递归 LIMIT、8.0.20+ INTO 推荐位置/VALUES() 弃用、8.0.21+ VALUES LIMIT、8.0.23+ 不可见列、8.0.31+ INTERSECT/EXCEPT 等按目标区分；手册 8.0.46 覆盖内容不直接当 8.0.22 行为。
4. **证据分层**：全部 W02C 为 `document_increment`（文档级）；初稿/W00/R6 既有 `behavior`/`observed` 入口仍按原条件回查；不升级、不引用不匹配证据。
5. **相对链接**：每篇文件位于 `breadth-work/w02c/dml/`，初稿链接为 `../../../docs/sql-8022/dml/...`，W02B 为 `../../w02b/dml/...`，索引为 `../index.jsonl`；README 位于 `breadth-work/w02c/`，初稿目录为 `../../docs/sql-8022/`，W02B 为 `../w02b/`。本批已按文件所在目录检查链接与索引路径（见交接）。
6. **不覆盖初稿**：W02B/W02C 均为独立增补；初稿保持不变。阅读版若合并示例，由审查方按文档优先流程处理。

## 缺口/待核实

1. **执行/优化层**：执行次数、物化/合并决策、半连接/反连接、索引/统计、EXPLAIN/优化器提示、锁等待、事务隔离、触发器、affected 行数、错误码具体值——本批只给观察点与文档规则，待后续 W02D/实测复核。
2. **CTE 读取 UPDATE/DELETE 目标表**：8.0.22 手册未给统一结论；合法性与物化路径需目标版本实测/EXPLAIN（交叉页已列待核实）。
3. **UPDATE/DELETE 派生表绕行**：NO_MERGE/derived_merge=off、非 IN/EXISTS 改写、多表派生表/分区引用组合未逐项验证；不把文档示例当目标版必然成功。
4. **子查询边界**：行比较含 NULL、NOT IN 空集/NULL、ANY/ALL 空集、标量多行/多列错误码、派生表列数/类型、别名作用域冲突、LATERAL 作用域/物化——给对照与逻辑区分，错误码/结果未实测。
5. **窗口/分组**：逐函数默认帧、RANGE/ROWS 对 NULL/并列、ONLY_FULL_GROUP_BY 函数依赖、ROLLUP 与 DISTINCT/ORDER BY、HAVING 别名解析等留 W02C 后续/实测。
6. **集合/CTE**：类型合并、排序/去重、INTERSECT/EXCEPT（8.0.31+ 排除）、递归深度/循环/性能、CTE 合并/物化、CTE 多次引用执行次数等未验证。
7. **锁定读**：NOWAIT/SKIP LOCKED、FOR SHARE/OF、旧式 LOCK IN SHARE MODE 与事务/隔离/索引的行为留 W02D；本批只给语法/观察点，不填等待结果。
8. **未覆盖/委托**：完整数据类型/函数/字符集、SQL mode 全表、权限矩阵、复制/备份/NDB/FEDERATED、优化器/执行计划、W02D/W02E/W02F 专题；引用初稿/W00/后续批次。

## 结构自检（非全量验证）

本批只做入口/相对链接/索引路径的只读检查（见交接“实际命令与退出码”）；不运行数据库、不跑既有校验器、不重建初稿、不打包。
