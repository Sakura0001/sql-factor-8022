# W02B · MySQL 8.0.22 DML 知识文档

用户已明确**文档优先、验证后置**（见 [docs-first.md](../../reviews/breadth-8022/docs-first.md)）。W02B 只增补 42 个 DML 主题；DDL 专题（47 主题、431 写法/限制）沿用 W02AR2 文档与初稿，不在本批返修、不复制其正文。本批未跑数据库、未做全量校验、未做行为实测、未打包、未修改初稿/W00/R6/reviews/计划/exports/证据。

## 入口

- **DDL 入口**：[SQL 知识文档总目录](../../docs/sql-8022/README.md)（含 47 个 DDL 主题与 W02AR2 工作稿引用）；[W02AR2 交接](../../breadth-work/handoff/w02ar2.md)；[DDL 索引行](index.jsonl)（`category=DDL` 的 47 行只指向初稿，`has_increment=false`）。
- **DML 入口**：本目录 42 篇 `dml/<ID>.md` + [index.jsonl](index.jsonl)（42 条 DML 增补 + 47 条 DDL 指针，共 89 行）。
- **初稿（只读）**：[docs/sql-8022/dml/](../../docs/sql-8022/dml/)；W02B 每篇顶部链接对应初稿，保留其 W00 用例与证据入口；冲突/细节以初稿与本机 HELP/手册回查，本批不覆盖初稿。
- **专题**：[W02C] SELECT/子查询专题（投影、连接、谓词、分组、HAVING、窗口、排序、分页、输出、锁定读、集合、CTE/递归、子查询形态与位置）留待下一批；W02D 事务与锁、W02E DDL 专题、W02F 其余语句不在本批。

## 增补范围与写法

每篇包含：稳定 ID/别名/HELP、语法骨架、选项互斥与条件、限制与变换、自写例子、版本差异/待核实、来源章节与节点。`status=document_increment`，仅文档级；不引用/升级 R6 行为。重点覆盖：

- **INSERT 家族**：INSERT 各来源（VALUES/VALUE、SET、SELECT、TABLE、VALUES ROW）、IGNORE、ON DUPLICATE KEY UPDATE（含 8.0.19+ 行别名与 VALUES() 弃用）、INSERT SET/SELECT/IGNORE/DELAYED。
- **REPLACE**：VALUES/SET/SELECT/TABLE 来源、删除+插入语义与 ODKU 区分、触发器/外键/计数待核实。
- **UPDATE/DELETE**：单表 WHERE/ORDER BY/LIMIT/PARTITION；多表 JOIN/USING；IGNORE、LOW_PRIORITY、生成列 DEFAULT、同表子查询限制。
- **LOAD**：LOAD DATA 字段/行/转义/字符集/IGNORE/REPLACE/列映射/SET；LOAD XML 的 ROWS IDENTIFIED BY 与映射差异。
- **CALL / DO / HANDLER / IMPORT TABLE**：参数模式与变量、DO 无结果集、HANDLER 索引读/游标、IMPORT TABLE .sdi 路径限制。
- **SELECT/子查询基本写法**：SELECT 子句顺序；JOIN 的 ON/USING/NATURAL；WHERE/GROUP BY/HAVING/WINDOW/ORDER BY/LIMIT；DUAL；锁定读；集合运算/UNION；TABLE/VALUES；WITH/WITH RECURSIVE；子查询标量/行/IN/ANY/ALL/EXISTS/相关/派生表/LATERAL 的基本写法与关联；细目交 W02C。
- **版本差异**：8.0.19+ ROW 别名/VALUES ROW/TABLE；8.0.20+ VALUES() 弃用；8.0.21+ VALUES LIMIT；8.0.14+ LATERAL；8.0.31+ INTERSECT/EXCEPT 明确排除；DELAYED 8.0 忽略。均标在对应文档。

## 42 个 DML 主题

| 主题 | 稳定 ID | 别名/检索词 |
|---|---|---|
| [CALL](dml/15.2-CALL.md) | `15.2-CALL` | — |
| [DELETE](dml/15.2-DELETE.md) | `15.2-DELETE` | — |
| [DELETE MULTI TABLE](dml/15.2-DELETE-MULTI-TABLE.md) | `15.2-DELETE-MULTI-TABLE` | DELETE USING、DELETE JOIN |
| [DO](dml/15.2-DO.md) | `15.2-DO` | — |
| [HANDLER](dml/15.2-HANDLER.md) | `15.2-HANDLER` | HANDLER OPEN、HANDLER READ、HANDLER CLOSE |
| [IMPORT TABLE](dml/15.2-IMPORT-TABLE.md) | `15.2-IMPORT-TABLE` | — |
| [INSERT](dml/15.2-INSERT.md) | `15.2-INSERT` | INSERT INTO、INSERT VALUES、INSERT VALUE |
| [INSERT SET](dml/15.2-INSERT-SET.md) | `15.2-INSERT-SET` | — |
| [INSERT IGNORE](dml/15.2-INSERT-IGNORE.md) | `15.2-INSERT-IGNORE` | — |
| [INSERT SELECT](dml/15.2-INSERT-SELECT.md) | `15.2-INSERT-SELECT` | INSERT INTO SELECT、INSERT TABLE |
| [INSERT ON DUPLICATE KEY UPDATE](dml/15.2-INSERT-ON-DUPLICATE-KEY-UPDATE.md) | `15.2-INSERT-ON-DUPLICATE-KEY-UPDATE` | ON DUPLICATE KEY UPDATE、UPSERT、ODKU |
| [INSERT DELAYED](dml/15.2-INSERT-DELAYED.md) | `15.2-INSERT-DELAYED` | — |
| [LOAD DATA](dml/15.2-LOAD-DATA.md) | `15.2-LOAD-DATA` | LOAD DATA INFILE、LOAD DATA LOCAL INFILE |
| [LOAD XML](dml/15.2-LOAD-XML.md) | `15.2-LOAD-XML` | LOAD XML INFILE、LOAD XML LOCAL INFILE |
| [PARENTHESIZED QUERY EXPRESSIONS](dml/15.2-PARENTHESIZED-QUERY-EXPRESSIONS.md) | `15.2-PARENTHESIZED-QUERY-EXPRESSIONS` | PARENTHESIZED QUERY |
| [REPLACE](dml/15.2-REPLACE.md) | `15.2-REPLACE` | REPLACE INTO、REPLACE SELECT、REPLACE SET |
| [SELECT](dml/15.2-SELECT.md) | `15.2-SELECT` | SELECT ALL、SELECT DISTINCT、DISTINCTROW |
| [SELECT INTO](dml/15.2-SELECT-INTO.md) | `15.2-SELECT-INTO` | INTO OUTFILE、INTO DUMPFILE |
| [JOIN](dml/15.2-JOIN.md) | `15.2-JOIN` | INNER JOIN、LEFT JOIN、RIGHT JOIN、CROSS JOIN、NATURAL JOIN、STRAIGHT_JOIN、LEFT OUTER JOIN、RIGHT OUTER JOIN |
| [SELECT WHERE](dml/15.2-SELECT-WHERE.md) | `15.2-SELECT-WHERE` | WHERE |
| [SELECT GROUP BY](dml/15.2-SELECT-GROUP-BY.md) | `15.2-SELECT-GROUP-BY` | GROUP BY、HAVING、WITH ROLLUP |
| [SELECT WINDOW](dml/15.2-SELECT-WINDOW.md) | `15.2-SELECT-WINDOW` | WINDOW、OVER、窗口子句 |
| [SELECT ORDER BY LIMIT](dml/15.2-SELECT-ORDER-BY-LIMIT.md) | `15.2-SELECT-ORDER-BY-LIMIT` | ORDER BY、LIMIT、OFFSET |
| [SELECT LOCKING READ](dml/15.2-SELECT-LOCKING-READ.md) | `15.2-SELECT-LOCKING-READ` | FOR UPDATE、FOR SHARE、LOCK IN SHARE MODE |
| [DUAL](dml/15.2-DUAL.md) | `15.2-DUAL` | FROM DUAL |
| [SET OPERATIONS](dml/15.2-SET-OPERATIONS.md) | `15.2-SET-OPERATIONS` | — |
| [SUBQUERIES](dml/15.2-SUBQUERIES.md) | `15.2-SUBQUERIES` | SUBQUERY、子查询 |
| [SCALAR SUBQUERY](dml/15.2-SCALAR-SUBQUERY.md) | `15.2-SCALAR-SUBQUERY` | — |
| [ROW SUBQUERY](dml/15.2-ROW-SUBQUERY.md) | `15.2-ROW-SUBQUERY` | ROW CONSTRUCTOR |
| [IN SUBQUERY](dml/15.2-IN-SUBQUERY.md) | `15.2-IN-SUBQUERY` | IN、NOT IN |
| [QUANTIFIED SUBQUERY](dml/15.2-QUANTIFIED-SUBQUERY.md) | `15.2-QUANTIFIED-SUBQUERY` | ANY、SOME、ALL |
| [EXISTS SUBQUERY](dml/15.2-EXISTS-SUBQUERY.md) | `15.2-EXISTS-SUBQUERY` | EXISTS、NOT EXISTS |
| [CORRELATED SUBQUERY](dml/15.2-CORRELATED-SUBQUERY.md) | `15.2-CORRELATED-SUBQUERY` | — |
| [DERIVED TABLE](dml/15.2-DERIVED-TABLE.md) | `15.2-DERIVED-TABLE` | DERIVED TABLES |
| [LATERAL DERIVED TABLE](dml/15.2-LATERAL-DERIVED-TABLE.md) | `15.2-LATERAL-DERIVED-TABLE` | LATERAL |
| [TABLE](dml/15.2-TABLE.md) | `15.2-TABLE` | — |
| [UPDATE](dml/15.2-UPDATE.md) | `15.2-UPDATE` | UPDATE SET |
| [UPDATE MULTI TABLE](dml/15.2-UPDATE-MULTI-TABLE.md) | `15.2-UPDATE-MULTI-TABLE` | UPDATE JOIN |
| [UNION](dml/15.2-UNION.md) | `15.2-UNION` | UNION ALL、UNION DISTINCT |
| [VALUES](dml/15.2-VALUES.md) | `15.2-VALUES` | VALUES ROW、TABLE VALUE CONSTRUCTOR |
| [WITH](dml/15.2-WITH.md) | `15.2-WITH` | CTE、COMMON TABLE EXPRESSION、公共表表达式 |
| [WITH RECURSIVE](dml/15.2-WITH-RECURSIVE.md) | `15.2-WITH-RECURSIVE` | RECURSIVE CTE、CTE RECURSIVE |

## 缺口与待核实

1. **SELECT/子查询专题细目**（W02C）：投影/表达式、全部 JOIN 语义、谓词与三值逻辑、GROUP BY/ONLY_FULL_GROUP_BY/ROLLUP、窗口函数逐函数与帧、排序/分页优化、锁定读隔离级别、集合运算类型与优化、CTE/递归作用域与限制、子查询位置/空集/NULL/多行/别名作用域。本批只补基本写法与关联，不冒称专题完成。
2. **事务与锁**（W02D）：autocommit、隔离级别、锁模式、NOWAIT/SKIP LOCKED、外键/触发器交互；本批仅文档级提示，不预填实测。
3. **DDL 专题**（W02E）：索引/分区/外键/视图/生成列/CHECK/触发器/临时表/表空间；沿用 W02AR2 初稿与工作稿，不在本批重写。
4. **行为/实测**：全部 W02B 内容为 `documented_manual` 增补，未执行 SQL；初稿中的 W00 候选/证据入口按原等级回查；不把枚举、预编译、样例、文档推断写成实测。
5. **待核实**：如 LOAD 触发器/约束/复制安全性、REPLACE 触发器/外键/affected 行计数、ODKU 多唯一键与 affected 计数、HANDLER 与事务/DDL 交互、CALL OUT/INOUT 边界、IMPORT TABLE 文件/表空间组合、VALUES ORDER BY 8.0.22 行为、外键/触发器/锁交互等已逐篇标待核实，后续实测/复核。
6. **未覆盖/委托**：数据类型的完整目录、SQL mode 全表、字符集/排序规则、函数语义、优化器/执行计划、权限矩阵、复制/备份/NDB/FEDERATED 等引擎实现；本批不展开，引用初稿/W00/W03 等既有入口。

## 来源与核对边界

- 本机只读参考：`breadth-8022/official/help-8.0.22.json`（目标版 HELP 主题/语法）、`mysql-8.0.info.gz`（手册 8.0 系列，覆盖到 8.0.46）、`news-8-0-22.html`（目标版发行说明）、`reviews/breadth-8022/tasks.jsonl`、W00 自编目录与 `docs/sql-8022/` 初稿；未把 HELP/手册正文复制进交付物。
- 目标 8.0.22；手册晚于目标的小版本差异只在文档中标注/排除，不当作 8.0.22 行为。未知/待核实显式保留；没有“全量校验/全部覆盖/行为已验证”的声明。
- 初稿、W00、W01/W01R1/W01R2、W02A/W02AR1/W02AR2、R6、reviews、计划、exports、证据均只读；本批只新增 `breadth-work/w02b/` 与 `breadth-work/handoff/w02b.md`。

## 结构自检（非全量校验）

本批仅做可读性/入口是否存在的人工与只读结构抽查；不运行全量校验器、不重建初稿、不改索引路径。
