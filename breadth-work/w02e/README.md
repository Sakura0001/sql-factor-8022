# W02E · MySQL 8.0.22 索引、分区、外键、视图等 DDL 专题

按 [docs-first.md](../../reviews/breadth-8022/docs-first.md)、[W02D 简评](../../reviews/breadth-8022/W02D/assessment.md) 与 [W02AR2 简评](../../reviews/breadth-8022/W02AR2/assessment.md) 执行：第 32 轮只补 DDL 专题。**文档优先、验证后置**；未运行数据库、未做全量验证/打包、未改初稿、未复制官方正文；旧版/初稿/reviews/计划/R6/exports/证据只读；W02D 遗留由审查方处理。

## 入口

- **W02E 目录**：本 README；27 篇文档 `dml/<ID>.md`（**9 个交叉专题** + **18 个 W02AR2 既有主题**）；[index.jsonl](index.jsonl)。
- **DDL 总入口**：[SQL 知识文档总目录](../../docs/sql-8022/README.md)（47 DDL）；[W02AR2 交接](../../breadth-work/handoff/w02ar2.md)；[W02AR2 目录](../../breadth-work/w02ar2/README.md)。
- **DML/查询/事务**：W02B [目录](../../breadth-work/w02b/README.md)、W02C [目录](../../breadth-work/w02c/README.md)、W02D [目录](../../breadth-work/w02d/README.md)（W02D 遗留由审查方处理）。
- 后续：W02F（其余语句）不在本批。

## 27 篇文档

| 主题 | 稳定 ID | 别名/检索词 | 类型 |
|---|---|---|---|
| [索引专题：建表内联、CREATE/DROP、ALTER 串联](dml/W02E-INDEXES.md) | `W02E-INDEXES` | 索引、INDEX、PRIMARY KEY、UNIQUE、FULLTEXT、SPATIAL、表达式索引、不可见索引 | 交叉页 |
| [分区专题：定义、子分区、维护、交换、显式选择与引擎限制](dml/W02E-PARTITIONING.md) | `W02E-PARTITIONING` | 分区、PARTITION、SUBPARTITION、RANGE、LIST、HASH、KEY、EXCHANGE PARTITION、分区维护 | 交叉页 |
| [外键专题：父子列/索引、动作、检查开关、增删与引擎差异](dml/W02E-FOREIGN-KEYS.md) | `W02E-FOREIGN-KEYS` | 外键、FOREIGN KEY、CASCADE、SET NULL、RESTRICT、NO ACTION、SET DEFAULT、MATCH、foreign_key_checks | 交叉页 |
| [视图专题：创建替换、修改删除、算法、权限、可更新性与检查选项](dml/W02E-VIEWS.md) | `W02E-VIEWS` | 视图、VIEW、MERGE、TEMPTABLE、WITH CHECK OPTION、DEFINER、INVOKER、可更新视图 | 交叉页 |
| [生成列专题：VIRTUAL/STORED、索引、限制与 ALTER VALIDATION](dml/W02E-GENERATED-COLUMNS.md) | `W02E-GENERATED-COLUMNS` | 生成列、GENERATED COLUMN、VIRTUAL、STORED、WITH VALIDATION、WITHOUT VALIDATION | 交叉页 |
| [CHECK 专题：表级/列级、ENFORCED/NOT ENFORCED、ALTER 与限制](dml/W02E-CHECK-CONSTRAINTS.md) | `W02E-CHECK-CONSTRAINTS` | CHECK、CHECK CONSTRAINT、ENFORCED、NOT ENFORCED、检查约束 | 交叉页 |
| [触发器专题：时机/事件、顺序、OLD/NEW、体、删除与限制](dml/W02E-TRIGGERS.md) | `W02E-TRIGGERS` | 触发器、TRIGGER、BEFORE、AFTER、FOLLOWS、PRECEDES、OLD、NEW | 交叉页 |
| [临时表专题：创建/LIKE/AS SELECT、会话生命周期、分区与同语句引用限制](dml/W02E-TEMPORARY-TABLES.md) | `W02E-TEMPORARY-TABLES` | 临时表、TEMPORARY TABLE、会话临时表、LIKE、AS SELECT | 交叉页 |
| [表空间专题：通用/undo/NDB、文件、加密、AUTOEXTEND 与删除限制](dml/W02E-TABLESPACES.md) | `W02E-TABLESPACES` | 表空间、TABLESPACE、通用表空间、undo 表空间、NDB 表空间、AUTOEXTEND_SIZE、FILE_BLOCK_SIZE | 交叉页 |
| [CREATE TABLE](dml/15.1-CREATE-TABLE.md) | `15.1-CREATE-TABLE` | 建表 | 专题 |
| [CREATE INDEX](dml/15.1-CREATE-INDEX.md) | `15.1-CREATE-INDEX` | 索引 | 专题 |
| [DROP INDEX](dml/15.1-DROP-INDEX.md) | `15.1-DROP-INDEX` | — | 专题 |
| [ALTER TABLE](dml/15.1-ALTER-TABLE.md) | `15.1-ALTER-TABLE` | 修改表 | 专题 |
| [ALTER TABLE PARTITION](dml/15.1-ALTER-TABLE-PARTITION.md) | `15.1-ALTER-TABLE-PARTITION` | 分区 | 专题 |
| [FOREIGN KEY](dml/15.1-FOREIGN-KEY.md) | `15.1-FOREIGN-KEY` | 外键 | 专题 |
| [CHECK](dml/15.1-CHECK.md) | `15.1-CHECK` | CHECK CONSTRAINT、检查约束 | 专题 |
| [GENERATED COLUMN](dml/15.1-GENERATED-COLUMN.md) | `15.1-GENERATED-COLUMN` | 生成列、VIRTUAL、STORED、虚拟列、GENERATED ALWAYS | 专题 |
| [CREATE VIEW](dml/15.1-CREATE-VIEW.md) | `15.1-CREATE-VIEW` | — | 专题 |
| [ALTER VIEW](dml/15.1-ALTER-VIEW.md) | `15.1-ALTER-VIEW` | — | 专题 |
| [DROP VIEW](dml/15.1-DROP-VIEW.md) | `15.1-DROP-VIEW` | — | 专题 |
| [CREATE TRIGGER](dml/15.1-CREATE-TRIGGER.md) | `15.1-CREATE-TRIGGER` | 触发器 | 专题 |
| [DROP TRIGGER](dml/15.1-DROP-TRIGGER.md) | `15.1-DROP-TRIGGER` | — | 专题 |
| [CREATE TEMPORARY TABLE](dml/15.1-CREATE-TEMPORARY-TABLE.md) | `15.1-CREATE-TEMPORARY-TABLE` | 临时表 | 专题 |
| [CREATE TABLESPACE](dml/15.1-CREATE-TABLESPACE.md) | `15.1-CREATE-TABLESPACE` | — | 专题 |
| [ALTER TABLESPACE](dml/15.1-ALTER-TABLESPACE.md) | `15.1-ALTER-TABLESPACE` | — | 专题 |
| [DROP TABLESPACE](dml/15.1-DROP-TABLESPACE.md) | `15.1-DROP-TABLESPACE` | — | 专题 |
| [DROP TABLE](dml/15.1-DROP-TABLE.md) | `15.1-DROP-TABLE` | — | 专题 |

## 覆盖与串联（9 个交叉专题）

- **W02E-INDEXES**：建表内联 `CREATE TABLE` ↔ 独立 `CREATE INDEX` ↔ `DROP INDEX` ↔ `ALTER TABLE ADD/DROP/RENAME INDEX/ALTER INDEX`；主键、唯一、普通/复合、前缀、表达式、降序、可见性（不可见索引 vs 不可见列）、FULLTEXT、SPATIAL、生成列索引、索引选项/算法锁；`invisible-indexes` 10.3.12、`innodb-online-ddl-operations` 17.12.1。
- **W02E-PARTITIONING**：定义（HASH/KEY/LINEAR、RANGE/LIST/COLUMNS、PARTITIONS、SUBPARTITION、MAXVALUE、分区定义选项）；维护（ADD/DROP/REORGANIZE/COALESCE/EXCHANGE/TRUNCATE/ANALYZE/CHECK/OPTIMIZE/REBUILD/REPAIR）；交换（默认 WITH VALIDATION vs WITHOUT）；显式分区选择；独立 PARTITION BY/REMOVE；引擎/限制（含 TEMPORARY 不可分区）；26.1/26.2/26.3.3/26.3.4/26.6/26.6.2。
- **W02E-FOREIGN-KEYS**：父子列/索引、动作（RESTRICT/CASCADE/SET NULL/NO ACTION/SET DEFAULT）、MATCH 忽略动作、`foreign_key_checks` 开关、ALTER ADD/DROP、父表 DROP/TRUNCATE 限制、InnoDB/NDB 差异与 NO ACTION 检查时机待核实；1.6.3.2、15.1.20.5。
- **W02E-VIEWS**：`CREATE [OR REPLACE]`/`ALTER`/`DROP`；算法 UNDEFINED/MERGE/TEMPTABLE、基表+不可合并查询（聚合/GROUP BY）对照；可更新性（单表投影 vs 聚合）；`WITH CASCADED/LOCAL CHECK OPTION`；DEFINER/INVOKER、权限、依赖；27.5.2/27.9/15.1.23/15.1.11/15.1.35。修正 W02AR2 简评点：不再仅用常量投影推断 MERGE。
- **W02E-GENERATED-COLUMNS**：VIRTUAL/STORED、表达式/限制、虚拟/存储列索引、`INSERT` 显式只允许 DEFAULT、`ALTER ADD/CHANGE/MODIFY ... VIRTUAL, WITH/WITHOUT VALIDATION`（默认 WITHOUT）、外键不能引用虚拟生成列、触发器不能 NEW/OLD 引用；15.1.20.8/15.1.20.9/15.1.9.2。
- **W02E-CHECK-CONSTRAINTS**：表级/列级、CONSTRAINT 符号、ENFORCED（默认）/NOT ENFORCED、ALTER ADD/DROP/ALTER CHECK、8.0.16 起强制执行；CHECK 用 ENFORCED 而非 generic VALIDATION；15.1.20.6/15.1.9。
- **W02E-TRIGGERS**：BEFORE/AFTER × INSERT/UPDATE/DELETE、FOR EACH ROW、FOLLOWS/PRECEDES、OLD/NEW、触发器体、DROP、不能建在 TEMPORARY 表/视图、生成列限制、8.0.29+ `IF NOT EXISTS` 排除；15.1.22/15.1.34/27.3.1。
- **W02E-TEMPORARY-TABLES**：CREATE TEMPORARY/LIKE/AS SELECT、会话级/同名遮蔽/结束自动删、不能分区、不能同语句引用两次（与 W02C 交叉链接）、不能 RENAME TABLE、触发器禁止、DROP TEMPORARY；15.1.20.2/.3/.4/15.1.32/15.3.3/10.4.4/26.6。
- **W02E-TABLESPACES**：InnoDB 通用/undo、NDB（必须 USE LOGFILE GROUP）、CREATE/ALTER/DROP、文件/加密/AUTOEXTEND（CREATE TABLE/ALTER TABLESPACE InnoDB 8.0.23+ 排除；CREATE TABLESPACE NDB 子句 8.0.22 parsed_ignored）、非空/undo 清空限制、TABLESPACE 表选项；15.1.21/15.1.10/15.1.33/17.6.3.4/25.6.11。
- **18 个既有主题**：`15.1-CREATE-TABLE`、`CREATE-INDEX`、`DROP-INDEX`、`ALTER-TABLE`、`ALTER-TABLE-PARTITION`、`FOREIGN-KEY`、`CHECK`、`GENERATED-COLUMN`、`CREATE-VIEW`、`ALTER-VIEW`、`DROP-VIEW`、`CREATE-TRIGGER`、`DROP-TRIGGER`、`CREATE-TEMPORARY-TABLE`、`CREATE-TABLESPACE`、`ALTER-TABLESPACE`、`DROP-TABLESPACE`、`DROP-TABLE`。每篇给出入口语法/2 组独立初态对照，并链接到对应交叉专题；不重抄交叉页全文。

## 写作约定

1. **独立初态**：每组对照 A/B 各用独立初态，不共享前一步骤/数据；写清表结构、初始值、引擎/权限/会话条件；避免连续执行的污染。
2. **具体对照 SQL**：每组给“写法 A/写法 B + 独立初态 + 观察点”；不写“开关一下”式空泛变换；观察点说明比较什么（行/结构/错误/索引/分区/查看输出），不预填结果/错误码/执行计划/锁行为。
3. **限制与版本**：每篇列规则/限制、版本差异、后版本排除与待核实；8.0.22 目标；不可见列 8.0.23+、GIPK 8.0.30+、AUTOEXTEND_SIZE InnoDB 8.0.23+、8.0.29+ IF NOT EXISTS、8.0.31+ INTERSECT/EXCEPT 等排除；8.0.28 备份锁不套用。
4. **章节号**：全部由 `breadth-8022/data/sections.jsonl` 的节点反查（如 create-table 15.1.20、create-index 15.1.15、drop-index 15.1.27、alter-table 15.1.9、alter-table-partition-operations 15.1.9.1、create-table-foreign-keys 15.1.20.5、create-table-check-constraints 15.1.20.6、create-table-generated-columns 15.1.20.8、create-view 15.1.23、alter-view 15.1.11、drop-view 15.1.35、create-trigger 15.1.22、drop-trigger 15.1.34、create-temporary-table 15.1.20.2、create-tablespace 15.1.21、alter-tablespace 15.1.10、drop-tablespace 15.1.33、invisible-indexes 10.3.12、partitioning-limitations 26.6、metadata-locking 10.11.4 等），不猜号。
5. **nodes 统一为数组**：`index.jsonl` 每条 `nodes` 为 JSON 数组（交叉页/主题一致）；正文来源列出同一组节点；无拼接字符串。
6. **证据分层**：全部 `document_increment`，文档级；未运行 SQL；初稿/W00/R6 的 `behavior`/`observed` 入口按原条件回查，不升级。W02D 遗留由审查方处理。
7. **不覆盖初稿**：W02E 为独立增补；`docs/sql-8022/ddl/` 初稿、W02AR2 数据与交接、W02B/W02C/W02D 均只读。

## 缺口/待核实

1. **索引**：键长/行格式边界、全文解析器/停用词/ngram、空间索引/坐标系/几何类型、表达式索引/降序索引/不可见索引的可用性与优化器使用、在线 DDL 算法/锁/并发、外键/主键/唯一/AUTO_INCREMENT 相关索引限制、错误码未穷举。
2. **分区**：引擎限制、唯一键/外键/全文/空间/临时表/存储程序限制、子分区规则、最大分区数、分区裁剪/执行计划、交换完整前提、维护锁/算法、分区表 ALTER 限制、KEY ALGORITHM=1/2 行为未穷举。
3. **外键**：NDB NO ACTION 的 deferred/RESTRICT 矛盾与 8.0.22 目标补丁行为、`foreign_key_checks` 与原子 DDL/复制、级联顺序/触发器、复合/自引用/分区/临时表/生成列限制、错误码/affected 行数未验证。
4. **视图**：MERGE/TEMPTABLE 实际算法、不可合并清单、可更新性/检查选项、DEFINER/INVOKER 权限、依赖/元数据锁、视图中的生成列/临时表/CTE/窗口、错误码未验证；本页只给基表+不可合并查询对照，不预填算法结果。
5. **生成列/CHECK/触发器/临时表/表空间**：表达式/函数/确定性、索引/ALTER 算法校验、CHECK 在 IGNORE/ODKU 下错误降级、触发器同一表修改/执行顺序/复制、临时表事务/复制/属性复制、表空间文件/加密/NDB/undo/AUTOEXTEND 8.0.22 NDB 效果等未穷举。
6. **版本差异**：AUTOEXTEND_SIZE 的 8.0.23+ 与 8.0.22 NDB 解析、不可见列/GIPK、8.0.29+ IF NOT EXISTS、8.0.28 备份锁、8.0.31+ 集合运算等按目标标注/排除；8.0.46 手册内容不直接当 8.0.22 行为。
7. **未覆盖/委托**：W02F 其余语句、W03 函数、W04 类型、W05 检索/指南；复制/备份/NDB/性能模式/优化器执行计划；初稿中的详细测试因子/证据入口仍按原分级。
8. **W02D 遗留**：由审查方处理；本批不返修 W02D。

## 结构自检（非全量验证）

本批只做入口/相对链接/索引路径/章节/`nodes` 数组检查（见交接实际命令与退出码）；不运行数据库、不跑既有校验器、不重建初稿、不打包。
