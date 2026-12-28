# MySQL 8.0.22 用户清单对照

按简单覆盖拆为 **158 项**，有样例 **134**，部分 **16**，未见 **8**。见[可筛选明细](checklist.tsv)。

用户和授权、连接方式也纳入本次范围。按功能点计数，母项和子项不重复计算。不同索引动作与指定语法入口分别保留，七个比较符合并为一组，NOT LIKE 去重，常量列表与子查询分列。空用户指匿名账户，空密码单独看。更换表名、示例常量或列宽不单独计数。只核清单列出的函数，不推算省略号。

**有样例**表示有对应写法的具体用例、历史操作或连接实现。**部分**表示只有目录、通用语法、辅助调用、相关观察，或只验证了部分条件。**未见**表示在本次范围内未找到对应场景。语句执行与新会话验证分开。所有数字均不代表用例实测通过率。

核对[广度目录](../../../breadth-8022/data/catalog.jsonl)、[阅读索引](../../../docs/sql-8022/index.jsonl)、R6 运行与[深度库](../../../knowledge/8022/INDEX.md)和隔离工具。未运行 SQL 或登录。步骤编号对应 JSON 的 seq。对账号只列位置，无需使用真实凭据。

| 类别 | 项数 | 有样例 | 部分 | 未见 |
|---|---:|---:|---:|---:|
| 用户与授权 | 17 | 12 | 2 | 3 |
| 数据库 | 5 | 5 | 0 | 0 |
| 表与分区 | 22 | 19 | 3 | 0 |
| 视图 | 8 | 7 | 1 | 0 |
| 索引 | 16 | 15 | 1 | 0 |
| 缺省值 | 4 | 3 | 1 | 0 |
| 触发器、例程与自增 | 12 | 12 | 0 | 0 |
| 查询算子 | 28 | 25 | 3 | 0 |
| 数据类型 | 22 | 22 | 0 | 0 |
| 函数 | 18 | 13 | 5 | 0 |
| 连接方式 | 6 | 1 | 0 | 5 |

## 优先补充

1. 补 RANGE + KEY、LIST + HASH、LIST + KEY。沿用 RANGE + HASH 的分区元数据预期，增加各子分区的行归属和查询结果。
2. 将匿名账户与具名账户、密码设置与否、本地与授权远端分开。逐项核实际匹配身份、授权后允许的操作和未授权操作的拒绝。现有隔离工具只用私有 socket，四种指定账号属于环境用例。
3. 两张不同基表建视图，分别查视图、修改一侧并回读两表。另补 FULLTEXT 索引删除、默认值长度临界、NOT LIKE 与 NULL、相关子查询分组正例及 Hash Join 计划对照。
4. 函数目录中本次 18 个名称均有预编译记录。优先补 WEEK、DAYOFYEAR、FLOOR 的结果样例，REPLACE 的字符串结果和 RAND 的种子、值域。

## 原清单里需要修订的预期

- [EXISTS](https://dev.mysql.com/doc/refman/8.0/en/exists-and-not-exists-subqueries.html) 只判断是否有返回行。即使该行全是 NULL 也为真。原示例未引用外表，属于非相关子查询。
- [子查询限制](https://dev.mysql.com/doc/refman/8.0/en/subquery-restrictions.html)中，标量 IN 对应单列，行构造器 IN 可对应多列。不要把 <> 写成 ANY/ALL 的通用多列例外。本库[行比较记录](../../../docs/sql-8022/core/d03br1/topics/15.2-ROW-SUBQUERY.md)另有行 = ANY 成功、> ALL 报错的区别。LIMIT 限制针对直接使用的特定子查询形式。
- [GROUP BY](https://dev.mysql.com/doc/refman/8.0/en/group-by-handling.html) 不要求与 SELECT 的列数相等。聚合、函数依赖和 ONLY_FULL_GROUP_BY 分开设计。
- [Hash Join](https://dev.mysql.com/doc/refman/8.0/en/hash-joins.html) 是物理执行算法，通过计划确认，结果行另验。UNION 是集合运算。

## 用户与授权

| 检查点 | 状态 | 库内依据 | 判定与差距 |
|---|---|---|---|
| 匿名用户创建，指定密码 | 有样例 | [15.7-CREATE-USER](../../../docs/sql-8022/admin/15.7-CREATE-USER.md) · [步骤 67](../../../sprint8022/work/evidence/R2/user-create.json) | 有匿名账户指定密码的历史步骤，仅能证明建号。 |
| 匿名用户创建，不指定密码 | 有样例 | [15.7-CREATE-USER](../../../docs/sql-8022/admin/15.7-CREATE-USER.md) · [步骤 10](../../../sprint8022/work/evidence/R2/user-create.json) | 有省略认证选项的创建样例。 |
| 匿名用户本地登录 | 未见 | [15.7-CREATE-USER](../../../docs/sql-8022/admin/15.7-CREATE-USER.md) | 只见本地主机账户定义，未见以其身份建立新会话的验证。 |
| 匿名用户远端登录 | 未见 | [15.7-CREATE-USER](../../../docs/sql-8022/admin/15.7-CREATE-USER.md) | 未见另一台授权客户端的实际登录验证。 |
| 具名用户创建 | 有样例 | [15.7-CREATE-USER](../../../docs/sql-8022/admin/15.7-CREATE-USER.md) | 有指定主机、认证选项、重复账户等分支。 |
| 匿名用户删除 | 有样例 | [15.7-DROP-USER](../../../docs/sql-8022/admin/15.7-DROP-USER.md) · [步骤 58,59](../../../sprint8022/work/evidence/R2/role-create-drop.json) | 有单独删除和再次删除的历史步骤。 |
| 具名用户删除 | 有样例 | [15.7-DROP-USER](../../../docs/sql-8022/admin/15.7-DROP-USER.md) · [步骤 64](../../../sprint8022/work/evidence/G1/accounts.json) | 有删除账户记录。 |
| 匿名用户修改密码 | 未见 | [15.7-SET-PASSWORD](../../../docs/sql-8022/admin/15.7-SET-PASSWORD.md) · [步骤 60](../../../sprint8022/work/evidence/R2/user-alter.json) | 匿名用户的 ALTER 历史是锁定账户，未见其修改密码。 |
| 具名本地用户修改密码 | 有样例 | [15.7-SET-PASSWORD](../../../docs/sql-8022/admin/15.7-SET-PASSWORD.md) · [步骤 22,23](../../../sprint8022/work/evidence/G1/accounts2.json) | 存在本地账户改密语句，未核新旧密码登录。 |
| 具名远端用户修改密码 | 部分 | [15.7-SET-PASSWORD](../../../docs/sql-8022/admin/15.7-SET-PASSWORD.md) · [步骤 77,79](../../../sprint8022/work/evidence/G1/accounts.json) | 有通配主机账户改密，未验证从指定远端重新登录。 |
| 匿名用户授权 | 有样例 | [15.7-GRANT](../../../docs/sql-8022/admin/15.7-GRANT.md) · [步骤 48](../../../sprint8022/work/evidence/R2/grant-levels.json) | 有 SELECT 授权记录，未验证实际访问。 |
| 具名本地用户授权 | 有样例 | [15.7-GRANT](../../../docs/sql-8022/admin/15.7-GRANT.md) · [步骤 29,30,31](../../../sprint8022/work/evidence/G1/accounts4.json) | 有按权限授权的记录，未以目标用户验证权限生效。 |
| 具名远端用户授权 | 部分 | [15.7-GRANT](../../../docs/sql-8022/admin/15.7-GRANT.md) · [步骤 47](../../../sprint8022/work/evidence/G1/accounts.json) | 有通配主机目标，缺指定远端实际访问和拒绝对照。 |
| GRANT SELECT | 有样例 | [15.7-GRANT](../../../docs/sql-8022/admin/15.7-GRANT.md) · [步骤 11](../../../sprint8022/work/evidence/R2/grant-levels.json) | 有授予查询权限的样例。 |
| GRANT INSERT | 有样例 | [15.7-GRANT](../../../docs/sql-8022/admin/15.7-GRANT.md) · [步骤 29](../../../sprint8022/work/evidence/G1/accounts4.json) | 有授予插入权限的样例。 |
| GRANT DELETE | 有样例 | [15.7-GRANT](../../../docs/sql-8022/admin/15.7-GRANT.md) · [步骤 31](../../../sprint8022/work/evidence/G1/accounts4.json) | 有授予删除权限的样例。 |
| GRANT UPDATE | 有样例 | [15.7-GRANT](../../../docs/sql-8022/admin/15.7-GRANT.md) · [步骤 30](../../../sprint8022/work/evidence/G1/accounts4.json) | 有授予更新权限的样例。 |

## 数据库

| 检查点 | 状态 | 库内依据 | 判定与差距 |
|---|---|---|---|
| CREATE DATABASE | 有样例 | [15.1-CREATE-DATABASE](../../../docs/sql-8022/ddl/15.1-CREATE-DATABASE.md) | 普通建库。 |
| CREATE DATABASE IF NOT EXISTS | 有样例 | [15.1-CREATE-DATABASE](../../../docs/sql-8022/ddl/15.1-CREATE-DATABASE.md) · [步骤 6](../../../sprint8022/work/evidence/B/create-database.json) | 有同名库条件创建。 |
| DROP DATABASE | 有样例 | [15.1-DROP-DATABASE](../../../docs/sql-8022/ddl/15.1-DROP-DATABASE.md) | 普通删库。 |
| DROP DATABASE IF EXISTS | 有样例 | [15.1-DROP-DATABASE](../../../docs/sql-8022/ddl/15.1-DROP-DATABASE.md) · [步骤 22](../../../sprint8022/work/evidence/C/drop-database.json) | 有不存在库的条件删除。 |
| USE | 有样例 | [15.8-USE](../../../docs/sql-8022/tools/15.8-USE.md) | 有切换库记录，使用失败后的当前库状态待核。 |

## 表与分区

| 检查点 | 状态 | 库内依据 | 判定与差距 |
|---|---|---|---|
| 创建普通表 | 有样例 | [15.1-CREATE-TABLE](../../../docs/sql-8022/ddl/15.1-CREATE-TABLE.md) | 有最小建表与完整列定义。 |
| HASH 分区 | 有样例 | [15.1-CREATE-TABLE](../../../docs/sql-8022/ddl/15.1-CREATE-TABLE.md) · [步骤 24,26](../../../sprint8022/work/evidence/B/create-table-partition.json) | 有按列和按表达式建表。 |
| RANGE 分区 | 有样例 | [15.1-CREATE-TABLE](../../../docs/sql-8022/ddl/15.1-CREATE-TABLE.md) · [步骤 5,14](../../../sprint8022/work/evidence/B/create-table-partition.json) | 有普通与 COLUMNS 形式。 |
| KEY 分区 | 有样例 | [15.1-CREATE-TABLE](../../../docs/sql-8022/ddl/15.1-CREATE-TABLE.md) · [步骤 29,31,33](../../../sprint8022/work/evidence/B/create-table-partition.json) | 有 KEY 及 ALGORITHM 变体。 |
| LIST 分区 | 有样例 | [15.1-CREATE-TABLE](../../../docs/sql-8022/ddl/15.1-CREATE-TABLE.md) · [步骤 18,21](../../../sprint8022/work/evidence/B/create-table-partition.json) | 有普通与 COLUMNS 形式。 |
| RANGE + HASH | 有样例 | [15.1-CREATE-TABLE](../../../docs/sql-8022/ddl/15.1-CREATE-TABLE.md) · [步骤 4,5](../../../sprint8022/work/evidence/R2/ddl/create-table-b9.json) | 已核子分区元数据，路由和裁剪仍可深化。 |
| RANGE + KEY | 部分 | [15.1-CREATE-TABLE](../../../docs/sql-8022/ddl/15.1-CREATE-TABLE.md) | 有通用子分区语法，未见此组合的独立正例。 |
| LIST + HASH | 部分 | [15.1-CREATE-TABLE](../../../docs/sql-8022/ddl/15.1-CREATE-TABLE.md) | 有通用子分区语法，未见此组合的独立正例。 |
| LIST + KEY | 部分 | [15.1-CREATE-TABLE](../../../docs/sql-8022/ddl/15.1-CREATE-TABLE.md) | 有通用子分区语法，未见此组合的独立正例。 |
| 删除表 | 有样例 | [15.1-DROP-TABLE](../../../docs/sql-8022/ddl/15.1-DROP-TABLE.md) | 有单表、多对象和缺失对象。 |
| ALTER TABLE 改表名 | 有样例 | [15.1-ALTER-TABLE](../../../docs/sql-8022/ddl/15.1-ALTER-TABLE.md) · [步骤 22](../../../sprint8022/work/evidence/C/alter-table-foreign-keys.json) | 有 RENAME TO。 |
| ALTER TABLE 增加列 | 有样例 | [15.1-ALTER-TABLE](../../../docs/sql-8022/ddl/15.1-ALTER-TABLE.md) · [步骤 53](../../../sprint8022/work/evidence/C/alter-table-columns.json) | 有 NOT NULL 加列，样例用 INT。未把 VARCHAR(20) 这一参数组合另计。 |
| ALTER TABLE 删除列 | 有样例 | [15.1-ALTER-TABLE](../../../docs/sql-8022/ddl/15.1-ALTER-TABLE.md) | B21 有删列及关联索引。 |
| DELETE 条件删除 | 有样例 | [15.2-DELETE](../../../docs/sql-8022/dml/15.2-DELETE.md) | 有单行、范围、未命中。 |
| UPDATE 条件更新多列 | 有样例 | [15.2-UPDATE](../../../docs/sql-8022/dml/15.2-UPDATE.md) · [步骤 27,29](../../../sprint8022/work/evidence/R1/E-dml/r1-update.json) | 有多个赋值和顺序变化。 |
| 简单查询 | 有样例 | [15.2-SELECT](../../../docs/sql-8022/dml/15.2-SELECT.md) | 有单表、表达式与投影。 |
| 嵌套查询 | 有样例 | [15.2-SUBQUERIES](../../../docs/sql-8022/dml/15.2-SUBQUERIES.md) | 含标量、行和集合子查询。 |
| 派生表 | 有样例 | [15.2-DERIVED-TABLE](../../../docs/sql-8022/dml/15.2-DERIVED-TABLE.md) | 另有 LATERAL。 |
| CTE | 有样例 | [15.2-WITH](../../../docs/sql-8022/dml/15.2-WITH.md) | 另有递归 CTE。 |
| 查询虚拟列 | 有样例 | [15.1-GENERATED-COLUMN](../../../docs/sql-8022/ddl/15.1-GENERATED-COLUMN.md) · [专题](../../../knowledge/8022/O-gen-index-pilot.md) | 有 VIRTUAL 定义与读回。 |
| 相关子查询 | 有样例 | [15.2-CORRELATED-SUBQUERY](../../../docs/sql-8022/dml/15.2-CORRELATED-SUBQUERY.md) | 有相关引用和作用域。 |
| 临时表 | 有样例 | [15.1-CREATE-TEMPORARY-TABLE](../../../docs/sql-8022/ddl/15.1-CREATE-TEMPORARY-TABLE.md) | 有会话作用域及同名对象。 |

## 视图

| 检查点 | 状态 | 库内依据 | 判定与差距 |
|---|---|---|---|
| 创建单表视图 | 有样例 | [15.1-CREATE-VIEW](../../../docs/sql-8022/ddl/15.1-CREATE-VIEW.md) | 有最小视图定义。 |
| 创建多表视图 | 部分 | [15.1-CREATE-VIEW](../../../docs/sql-8022/ddl/15.1-CREATE-VIEW.md) · [步骤 37](../../../sprint8022/work/evidence/B/create-view.json) | 找到同表双别名自连接，未确认两张不同基表的创建正例。 |
| 查询视图 | 有样例 | [15.1-CREATE-VIEW](../../../docs/sql-8022/ddl/15.1-CREATE-VIEW.md) | 有视图读回与依赖失效。 |
| 修改视图定义 | 有样例 | [15.1-ALTER-VIEW](../../../docs/sql-8022/ddl/15.1-ALTER-VIEW.md) | 有 ALTER VIEW。 |
| 删除视图 | 有样例 | [15.1-DROP-VIEW](../../../docs/sql-8022/ddl/15.1-DROP-VIEW.md) | 有 DROP VIEW。 |
| 通过视图 INSERT | 有样例 | [15.1-CREATE-VIEW](../../../docs/sql-8022/ddl/15.1-CREATE-VIEW.md) · [步骤 34,35](../../../sprint8022/work/evidence/B/create-view.json) | 简单视图有写入与计数观察。 |
| 通过视图 DELETE | 有样例 | [15.1-CREATE-VIEW](../../../docs/sql-8022/ddl/15.1-CREATE-VIEW.md) · [步骤 36](../../../sprint8022/work/evidence/B/create-view.json) | 有简单视图删除记录，需另核基表终态。 |
| 通过视图 UPDATE | 有样例 | [15.1-CREATE-VIEW](../../../docs/sql-8022/ddl/15.1-CREATE-VIEW.md) · [步骤 32,33](../../../sprint8022/work/evidence/B/create-view.json) | 有简单视图更新及读回。 |

## 索引

| 检查点 | 状态 | 库内依据 | 判定与差距 |
|---|---|---|---|
| 单列添加多个索引 | 有样例 | [15.1-CREATE-INDEX](../../../docs/sql-8022/ddl/15.1-CREATE-INDEX.md) · [专题](../../../breadth-work/d01ar1/topics/15.1-CREATE-INDEX.md) | B10 有同列异名成功记录，需另核重复索引警告。 |
| 虚拟列添加索引 | 有样例 | [15.1-GENERATED-COLUMN](../../../docs/sql-8022/ddl/15.1-GENERATED-COLUMN.md) · [专题](../../../knowledge/8022/O-gen-index-pilot.md) | B5 以及生成列二级索引试点。 |
| 添加主键 | 有样例 | [15.1-ALTER-TABLE](../../../docs/sql-8022/ddl/15.1-ALTER-TABLE.md) · [步骤 11](../../../sprint8022/work/evidence/C/alter-table-index-constraints.json) | 有 ADD PRIMARY KEY。 |
| 添加唯一索引 | 有样例 | [15.1-ALTER-TABLE](../../../docs/sql-8022/ddl/15.1-ALTER-TABLE.md) · [步骤 7](../../../sprint8022/work/evidence/C/alter-table-index-constraints.json) | 有 ADD UNIQUE INDEX。 |
| 添加普通索引 | 有样例 | [15.1-ALTER-TABLE](../../../docs/sql-8022/ddl/15.1-ALTER-TABLE.md) | 有 ADD INDEX。 |
| 添加全文索引 | 有样例 | [15.1-ALTER-TABLE](../../../docs/sql-8022/ddl/15.1-ALTER-TABLE.md) · [步骤 25](../../../sprint8022/work/evidence/C2/alter-table-extras.json) | 有 ADD FULLTEXT INDEX。 |
| 添加组合索引 | 有样例 | [15.1-ALTER-TABLE](../../../docs/sql-8022/ddl/15.1-ALTER-TABLE.md) · [步骤 16,18](../../../sprint8022/work/evidence/C/alter-table-index-constraints.json) | 有多列与混合方向。 |
| CREATE INDEX 独立语句 | 有样例 | [15.1-CREATE-INDEX](../../../docs/sql-8022/ddl/15.1-CREATE-INDEX.md) | 有一般键项、表达式、前缀等。 |
| ALTER TABLE ADD INDEX 写法 | 有样例 | [15.1-ALTER-TABLE](../../../docs/sql-8022/ddl/15.1-ALTER-TABLE.md) | B5 有 ALTER 增加索引。 |
| 删除主键 | 有样例 | [15.1-ALTER-TABLE](../../../docs/sql-8022/ddl/15.1-ALTER-TABLE.md) | 有主键删除及主键要求开关。 |
| 删除唯一索引 | 有样例 | [15.1-DROP-INDEX](../../../docs/sql-8022/ddl/15.1-DROP-INDEX.md) · [步骤 10](../../../sprint8022/work/evidence/C/drop-index.json) | 有删除唯一索引。 |
| 删除普通索引 | 有样例 | [15.1-DROP-INDEX](../../../docs/sql-8022/ddl/15.1-DROP-INDEX.md) · [步骤 7](../../../sprint8022/work/evidence/C/drop-index.json) | 有删除普通索引。 |
| 删除全文索引 | 部分 | [15.1-DROP-INDEX](../../../docs/sql-8022/ddl/15.1-DROP-INDEX.md) | 列为边界项，专题明确标为未展开，未见可核的删除正例。 |
| 删除组合索引 | 有样例 | [15.1-ALTER-TABLE](../../../docs/sql-8022/ddl/15.1-ALTER-TABLE.md) · [步骤 18,33](../../../sprint8022/work/evidence/C/alter-table-index-constraints.json) | 有创建双列 idx_desc 后同时删除两个索引的步骤，缺单独删除后的独立读回。 |
| DROP INDEX … ON 写法 | 有样例 | [15.1-DROP-INDEX](../../../docs/sql-8022/ddl/15.1-DROP-INDEX.md) · [步骤 7](../../../sprint8022/work/evidence/C/drop-index.json) | 有独立写法。 |
| ALTER TABLE DROP PRIMARY KEY 写法 | 有样例 | [15.1-ALTER-TABLE](../../../docs/sql-8022/ddl/15.1-ALTER-TABLE.md) | B19 可查。 |

## 缺省值

| 检查点 | 状态 | 库内依据 | 判定与差距 |
|---|---|---|---|
| 建表指定 DEFAULT | 有样例 | [15.1-CREATE-TABLE](../../../docs/sql-8022/ddl/15.1-CREATE-TABLE.md) | B2、B3 有常量和表达式默认值。 |
| ALTER 设置 DEFAULT | 有样例 | [15.1-ALTER-TABLE](../../../docs/sql-8022/ddl/15.1-ALTER-TABLE.md) · [步骤 26,28](../../../sprint8022/work/evidence/C/alter-table-columns.json) | 有字面量和表达式。 |
| 默认值大小边界 | 部分 | [15.1-ALTER-TABLE](../../../docs/sql-8022/ddl/15.1-ALTER-TABLE.md) | 有改值，缺跟列宽联动的临界、超限和失败后旧值保留对照。 |
| ALTER 删除 DEFAULT | 有样例 | [15.1-ALTER-TABLE](../../../docs/sql-8022/ddl/15.1-ALTER-TABLE.md) · [步骤 30,32](../../../sprint8022/work/evidence/C/alter-table-columns.json) | 有 DROP DEFAULT。 |

## 触发器、例程与自增

| 检查点 | 状态 | 库内依据 | 判定与差距 |
|---|---|---|---|
| 删除触发器 | 有样例 | [15.1-DROP-TRIGGER](../../../docs/sql-8022/ddl/15.1-DROP-TRIGGER.md) | 有删除后再写入的设计。 |
| INSERT 触发器 | 有样例 | [15.1-CREATE-TRIGGER](../../../docs/sql-8022/ddl/15.1-CREATE-TRIGGER.md) · [步骤 6](../../../sprint8022/work/evidence/B/create-trigger.json) | 有 INSERT 事件。 |
| UPDATE 触发器 | 有样例 | [15.1-CREATE-TRIGGER](../../../docs/sql-8022/ddl/15.1-CREATE-TRIGGER.md) · [步骤 17](../../../sprint8022/work/evidence/B/create-trigger.json) | 有 UPDATE 事件。 |
| DELETE 触发器 | 有样例 | [15.1-CREATE-TRIGGER](../../../docs/sql-8022/ddl/15.1-CREATE-TRIGGER.md) · [步骤 21](../../../sprint8022/work/evidence/B/create-trigger.json) | 有 DELETE 事件。 |
| 创建存储过程 | 有样例 | [15.1-CREATE-PROCEDURE](../../../docs/sql-8022/ddl/15.1-CREATE-PROCEDURE.md) | 有输入、输出及特征。 |
| 修改存储过程 | 有样例 | [15.1-ALTER-PROCEDURE](../../../docs/sql-8022/ddl/15.1-ALTER-PROCEDURE.md) | 覆盖过程特征，修改过程体另论。 |
| 删除存储过程 | 有样例 | [15.1-DROP-PROCEDURE](../../../docs/sql-8022/ddl/15.1-DROP-PROCEDURE.md) | 有存在与缺失场景。 |
| CALL 调用过程 | 有样例 | [15.2-CALL](../../../docs/sql-8022/dml/15.2-CALL.md) | 有结果集和参数设计。 |
| 创建存储函数 | 有样例 | [15.1-CREATE-FUNCTION-STORED](../../../docs/sql-8022/ddl/15.1-CREATE-FUNCTION-STORED.md) | 按存储函数统计。 |
| 删除存储函数 | 有样例 | [15.1-DROP-FUNCTION-STORED](../../../docs/sql-8022/ddl/15.1-DROP-FUNCTION-STORED.md) | 按存储函数统计。 |
| SELECT 调用存储函数 | 有样例 | [15.1-CREATE-FUNCTION-STORED](../../../docs/sql-8022/ddl/15.1-CREATE-FUNCTION-STORED.md) | 有调用和返回转换。 |
| AUTO_INCREMENT | 有样例 | [15.1-AUTO-INCREMENT](../../../docs/sql-8022/ddl/15.1-AUTO-INCREMENT.md) | 按自增列统计，未额外计独立序列对象。 |

## 查询算子

| 检查点 | 状态 | 库内依据 | 判定与差距 |
|---|---|---|---|
| WHERE | 有样例 | [15.2-SELECT-WHERE](../../../docs/sql-8022/dml/15.2-SELECT-WHERE.md) | 有普通过滤、三值逻辑及类型转换。 |
| LEFT JOIN | 有样例 | [15.2-JOIN](../../../docs/sql-8022/dml/15.2-JOIN.md) | 有外连接及补行。 |
| RIGHT JOIN | 有样例 | [15.2-JOIN](../../../docs/sql-8022/dml/15.2-JOIN.md) · [步骤 24](../../../sprint8022/work/evidence/D/join-types.json) | 有右连接样例。 |
| INNER JOIN | 有样例 | [15.2-JOIN](../../../docs/sql-8022/dml/15.2-JOIN.md) | 有内连接。 |
| Hash Join | 部分 | [15.8-EXPLAIN](../../../docs/sql-8022/tools/15.8-EXPLAIN.md) · [步骤 32](../../../sprint8022/work/evidence/D2/pqe-explain-routine-locking.json) | IN 子查询计划出现过 hash join，未见独立的计划与结果对照。 |
| UNION | 有样例 | [15.2-UNION](../../../docs/sql-8022/dml/15.2-UNION.md) | 含 UNION ALL 与去重。 |
| 比较运算符 =、>、<、>=、<=、<>、!= | 有样例 | [15.2-QUANTIFIED-SUBQUERY](../../../docs/sql-8022/dml/15.2-QUANTIFIED-SUBQUERY.md) · [步骤 12,13](../../../sprint8022/work/evidence/R4/dml/quantified-subquery-basic.json) | 七种拼写都有样例，未要求每个量词逐一交叉。 |
| EXISTS | 有样例 | [15.2-EXISTS-SUBQUERY](../../../docs/sql-8022/dml/15.2-EXISTS-SUBQUERY.md) | 判断是否返回行，允许多列。 |
| NOT EXISTS | 有样例 | [15.2-EXISTS-SUBQUERY](../../../docs/sql-8022/dml/15.2-EXISTS-SUBQUERY.md) · [步骤 28](../../../sprint8022/work/evidence/D/exists-subquery.json) | 含空集对照。 |
| IN 子查询 | 有样例 | [15.2-IN-SUBQUERY](../../../docs/sql-8022/dml/15.2-IN-SUBQUERY.md) | 标量与行构造器另有对照。 |
| NOT IN 子查询 | 有样例 | [15.2-IN-SUBQUERY](../../../docs/sql-8022/dml/15.2-IN-SUBQUERY.md) | 区分 NULL、空集与过滤。 |
| ORDER BY | 有样例 | [15.2-SELECT-ORDER-BY-LIMIT](../../../docs/sql-8022/dml/15.2-SELECT-ORDER-BY-LIMIT.md) | 有排序与分页。 |
| LIMIT / OFFSET | 有样例 | [15.2-SELECT-ORDER-BY-LIMIT](../../../docs/sql-8022/dml/15.2-SELECT-ORDER-BY-LIMIT.md) · [步骤 20](../../../sprint8022/work/evidence/D/orderby-limit.json) | 有两种偏移写法。 |
| 量化子查询内 LIMIT 限制 | 有样例 | [15.2-SUBQUERIES](../../../docs/sql-8022/dml/15.2-SUBQUERIES.md) · [步骤 42,43](../../../sprint8022/work/evidence/D/quantified-subquery.json) | 有 IN、ANY、ALL 负例，NOT IN 和 SOME 不逐项外推。 |
| 多列 GROUP BY | 有样例 | [15.2-SELECT-GROUP-BY](../../../docs/sql-8022/dml/15.2-SELECT-GROUP-BY.md) · [步骤 17](../../../sprint8022/work/evidence/D/groupby-rollup.json) | 有多列分组及汇总。 |
| GROUP BY 标量子查询 | 有样例 | [15.2-SCALAR-SUBQUERY](../../../docs/sql-8022/dml/15.2-SCALAR-SUBQUERY.md) · [步骤 17](../../../sprint8022/work/evidence/D/batch1-supp.json) | 有按常量子查询分组的成功记录。 |
| GROUP BY 相关子查询 | 部分 | [15.2-CORRELATED-SUBQUERY](../../../docs/sql-8022/dml/15.2-CORRELATED-SUBQUERY.md) · [步骤 19](../../../sprint8022/work/evidence/S3/select-derived-lateral-supp.json) | 见 1055 记录，缺与之配对的确定性正例。 |
| HAVING 与聚合函数 | 有样例 | [15.2-SELECT-GROUP-BY](../../../docs/sql-8022/dml/15.2-SELECT-GROUP-BY.md) · [步骤 25](../../../sprint8022/work/evidence/D/groupby-rollup.json) | 含 COUNT 过滤。 |
| HAVING 子查询或相关子查询 | 有样例 | [15.2-CORRELATED-SUBQUERY](../../../docs/sql-8022/dml/15.2-CORRELATED-SUBQUERY.md) · [步骤 10](../../../sprint8022/work/evidence/R1/B-derived/correlated.json) | 有相关 COUNT 对照。 |
| DESC 与 ASC | 有样例 | [15.2-SELECT-ORDER-BY-LIMIT](../../../docs/sql-8022/dml/15.2-SELECT-ORDER-BY-LIMIT.md) | 有升降序及多键排序。 |
| LIKE | 有样例 | [15.2-SELECT-WHERE](../../../docs/sql-8022/dml/15.2-SELECT-WHERE.md) | B8 有模式匹配。 |
| NOT LIKE | 部分 | [op.operator_not-like.NOT LIKE](../../../breadth-8022/data/catalog.jsonl) | 有运算符目录项，未见 R6 直接 SQL 样例。清单两处合并。 |
| ANY | 有样例 | [15.2-QUANTIFIED-SUBQUERY](../../../docs/sql-8022/dml/15.2-QUANTIFIED-SUBQUERY.md) · [步骤 27](../../../sprint8022/work/evidence/D/quantified-subquery.json) | 有 <> ANY。 |
| SOME | 有样例 | [15.2-QUANTIFIED-SUBQUERY](../../../docs/sql-8022/dml/15.2-QUANTIFIED-SUBQUERY.md) · [步骤 23](../../../sprint8022/work/evidence/D/quantified-subquery.json) | 有 > SOME 和 <= SOME，未见示例原样的 <> SOME。 |
| ALL | 有样例 | [15.2-QUANTIFIED-SUBQUERY](../../../docs/sql-8022/dml/15.2-QUANTIFIED-SUBQUERY.md) · [步骤 9,11](../../../sprint8022/work/evidence/R4/dml/quantified-subquery-basic.json) | 有 > ALL 与 <> ALL。 |
| BETWEEN … AND | 有样例 | [op.operator_between.BETWEEN ... AND ...](../../../breadth-8022/data/catalog.jsonl) · [步骤 39](../../../sprint8022/work/evidence/A/date.json) | 有日期区间过滤。 |
| IN 常量列表 | 有样例 | [op.operator_in.IN()](../../../breadth-8022/data/catalog.jsonl) · [步骤 11](../../../sprint8022/work/evidence/R1/E-dml/r1-select-where.json) | 独立于子查询计。 |
| NOT IN 常量列表 | 有样例 | [op.operator_not-in.NOT IN()](../../../breadth-8022/data/catalog.jsonl) · [步骤 27](../../../sprint8022/work/evidence/R1/E-dml/r1-select-where.json) | 有含 NULL 的列表。 |

## 数据类型

| 检查点 | 状态 | 库内依据 | 判定与差距 |
|---|---|---|---|
| INT | 有样例 | [13-INT](../../../knowledge/8022/T-type-int.md) | 有类型专题、分支和实测判据。 |
| BIGINT | 有样例 | [13-BIGINT](../../../knowledge/8022/T-type-bigint.md) | 有类型专题、分支和实测判据。 |
| TINYINT | 有样例 | [13-TINYINT](../../../knowledge/8022/T-type-tinyint.md) | 有类型专题、分支和实测判据。 |
| SMALLINT | 有样例 | [13-SMALLINT](../../../knowledge/8022/T-type-smallint.md) | 有类型专题、分支和实测判据。 |
| MEDIUMINT | 有样例 | [13-MEDIUMINT](../../../knowledge/8022/T-type-mediumint.md) | 有类型专题、分支和实测判据。 |
| BIT | 有样例 | [13-BIT](../../../knowledge/8022/T-type-bit.md) | 有类型专题、分支和实测判据。 |
| BINARY | 有样例 | [13-BINARY](../../../knowledge/8022/T-type-binary.md) | 有类型专题、分支和实测判据。 |
| CHAR | 有样例 | [13-CHAR](../../../knowledge/8022/T-type-char.md) | 有类型专题、分支和实测判据。 |
| VARCHAR | 有样例 | [13-VARCHAR](../../../knowledge/8022/T-type-varchar.md) | 有类型专题、分支和实测判据。 |
| DATE | 有样例 | [13-DATE](../../../knowledge/8022/T-type-date.md) | 有类型专题、分支和实测判据。 |
| TIME | 有样例 | [13-TIME](../../../knowledge/8022/T-type-time.md) | 有类型专题、分支和实测判据。 |
| YEAR | 有样例 | [13-YEAR](../../../knowledge/8022/T-type-year.md) | 有类型专题、分支和实测判据。 |
| DATETIME | 有样例 | [13-DATETIME](../../../knowledge/8022/T-type-datetime.md) | 有类型专题、分支和实测判据。 |
| TIMESTAMP | 有样例 | [13-TIMESTAMP](../../../knowledge/8022/T-type-timestamp.md) | 有类型专题、分支和实测判据。 |
| FLOAT | 有样例 | [13-FLOAT](../../../knowledge/8022/T-type-float.md) | 有类型专题、分支和实测判据。 |
| DOUBLE | 有样例 | [13-DOUBLE](../../../knowledge/8022/T-type-double.md) | 有类型专题、分支和实测判据。 |
| DECIMAL | 有样例 | [13-DECIMAL](../../../knowledge/8022/T-type-decimal.md) | 有类型专题、分支和实测判据。 |
| ENUM | 有样例 | [13-ENUM](../../../knowledge/8022/T-type-enum.md) | 有类型专题、分支和实测判据。 |
| BLOB | 有样例 | [13-BLOB](../../../knowledge/8022/T-type-blob.md) | 有类型专题、分支和实测判据。 |
| JSON | 有样例 | [13-JSON](../../../knowledge/8022/T-type-json.md) | 有类型专题、分支和实测判据。 |
| TEXT | 有样例 | [13-TEXT](../../../knowledge/8022/T-type-text.md) | 有类型专题、分支和实测判据。 |
| SET | 有样例 | [13-SET](../../../knowledge/8022/T-type-set.md) | 有类型专题、分支和实测判据。 |

## 函数

| 检查点 | 状态 | 库内依据 | 判定与差距 |
|---|---|---|---|
| AVG | 有样例 | [fn.AVG](../../../docs/sql-8022/function-names.jsonl) · [步骤 41](../../../sprint8022/work/evidence/A/decimal.json) | 有数值聚合样例。 |
| COUNT | 有样例 | [fn.COUNT](../../../docs/sql-8022/function-names.jsonl) · [步骤 41](../../../sprint8022/work/evidence/A/decimal.json) | 有聚合样例。 |
| MAX | 有样例 | [fn.MAX](../../../docs/sql-8022/function-names.jsonl) · [步骤 12](../../../sprint8022/work/evidence/A/date.json) | 有日期聚合样例。 |
| MIN | 有样例 | [fn.MIN](../../../docs/sql-8022/function-names.jsonl) · [步骤 12](../../../sprint8022/work/evidence/A/date.json) | 有日期聚合样例。 |
| JSON_ARRAY | 有样例 | [fn.JSON_ARRAY](../../../docs/sql-8022/function-names.jsonl) · [步骤 45](../../../sprint8022/work/evidence/R1/json-a.json) | 有构造与比较。 |
| JSON_OBJECT | 有样例 | [fn.JSON_OBJECT](../../../docs/sql-8022/function-names.jsonl) · [步骤 45](../../../sprint8022/work/evidence/R1/json-a.json) | 有构造与比较。 |
| YEAR() | 有样例 | [fn.YEAR](../../../docs/sql-8022/function-names.jsonl) · [步骤 11](../../../sprint8022/work/evidence/A/date.json) | 与 YEAR 类型分开统计。 |
| WEEK | 部分 | [fn.WEEK](../../../docs/sql-8022/function-names.jsonl) | 预编译通过，未见独立结果样例。 |
| DAYOFWEEK | 有样例 | [fn.DAYOFWEEK](../../../docs/sql-8022/function-names.jsonl) · [步骤 31](../../../sprint8022/work/evidence/A/date.json) | 有日期样例。 |
| DAYOFYEAR | 部分 | [fn.DAYOFYEAR](../../../docs/sql-8022/function-names.jsonl) | 预编译通过，未见独立结果样例。 |
| CONCAT | 有样例 | [fn.CONCAT](../../../docs/sql-8022/function-names.jsonl) · [步骤 12](../../../sprint8022/work/evidence/A/char.json) | 有实际拼接。 |
| UPPER | 有样例 | [fn.UPPER](../../../docs/sql-8022/function-names.jsonl) · [步骤 16](../../../sprint8022/work/evidence/R3/subquery/scalar.json) | 有标量子查询转大写。 |
| SUBSTR | 有样例 | [fn.SUBSTR](../../../docs/sql-8022/function-names.jsonl) · [专题](../../../knowledge/8022/F-str-substring.md) | 深度库有别名测试。 |
| REPLACE 字符串函数 | 部分 | [fn.REPLACE](../../../docs/sql-8022/function-names.jsonl) · [步骤 101](../../../sprint8022/work/evidence/R1/json-c.json) | 有修改会话设置的辅助调用，未见面向字符串结果的独立样例。 |
| ABS | 有样例 | [fn.ABS](../../../docs/sql-8022/function-names.jsonl) · [步骤 10](../../../sprint8022/work/evidence/D/orderby-limit.json) | 用于排序表达式。 |
| FLOOR | 部分 | [fn.FLOOR](../../../docs/sql-8022/function-names.jsonl) | 预编译通过，未见独立结果样例。 |
| POW | 有样例 | [fn.POW](../../../docs/sql-8022/function-names.jsonl) · [步骤 10,11,12](../../../sprint8022/work/evidence/F1/ps-basic.json) | 预处理后执行了含 POW 的表达式，整体返回 5。 |
| RAND | 部分 | [fn.RAND](../../../docs/sql-8022/function-names.jsonl) · [步骤 22](../../../sprint8022/work/evidence/S3/values-3d.json) | 有随机排序，未见针对函数值域或种子复现的独立对照。 |

## 连接方式

| 检查点 | 状态 | 库内依据 | 判定与差距 |
|---|---|---|---|
| IP + 端口登录 | 未见 | [probe.py](../../../sprint8022/tools/probe.py) | 现有隔离探针禁用 TCP 网络，未见面向客户端的 IP 和端口登录用例。 |
| Unix socket 基本连接 | 有样例 | [instance.py](../../../lab/mysql8022/instance.py) | 私有 socket 用于隔离实例。只覆盖通道建立，未计作指定角色测试。 |
| rdsAdmin 经 socket 登录 | 未见 | [instance.py](../../../lab/mysql8022/instance.py) | 清单指定的环境账号未见独立场景。需目标环境提供相应角色。 |
| rdsBackup 经 socket 登录 | 未见 | [instance.py](../../../lab/mysql8022/instance.py) | 清单指定的环境账号未见独立场景。需目标环境提供相应角色。 |
| rdsRepl 经 socket 登录 | 未见 | [instance.py](../../../lab/mysql8022/instance.py) | 清单指定的环境账号未见独立场景。需目标环境提供相应角色。 |
| rdsMetric 经 socket 登录 | 未见 | [instance.py](../../../lab/mysql8022/instance.py) | 清单指定的环境账号未见独立场景。需目标环境提供相应角色。 |
