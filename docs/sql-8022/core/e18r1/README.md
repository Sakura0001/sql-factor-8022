# MySQL 8.0.22 · 库和视图定义

[索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E18R1/assessment.md)

8 个分支均为观察，未绑定判据。5 个运行，89 次引用、88 个不同步骤。7 组独立设计未运行。

- [SHOW CREATE DATABASE](topics/15.7-SHOW-CREATE-DATABASE.md)　库定义返回 Database 和 Create Database。区分库名、默认属性、引用和版本注释。IF NOT EXISTS 影响返回文本，缺库仍观察到 1049。未验证定义回放。
- [SHOW CREATE VIEW](topics/15.7-SHOW-CREATE-VIEW.md)　视图定义返回 View、Create View、character_set_client、collation_connection。区分创建时环境和查看时模式。依赖失效后分别判断 SHOW 的警告与 SELECT 的错误。

## 速查与字段对账

库 B1 看语法、别名和大小写，B2 查默认属性，B3 查引用开关，B4 查缺库。按库名核双向差集，定义中的字符集和排序规则对 DEFAULT_CHARACTER_SET_NAME 和 DEFAULT_COLLATION_NAME。记录 COLLATE 是否显式出现。加密 Y/N 对 DEFAULT_ENCRYPTION 的 YES/NO。CATALOG_NAME 和 SQL_PATH 仅作元数据背景。另比较 SCHEMATA_EXTENSIONS.OPTIONS 的只读标志。

视图 B1 查缺对象、类型错误与失效依赖，B2 查 ANSI 模式，B3 为权限缺口，B4 查三组视图属性。按库、视图名核两侧差集。对照创建时的字符集、排序规则、可见的安全类型和检查选项。算法单看 SHOW，可更新标记单看 VIEWS。省略身份，不回放定义。

[库定义](../../ddl/15.1-CREATE-DATABASE.md) · [修改库](../../ddl/15.1-ALTER-DATABASE.md) · [视图](../d01br1/README.md) · [表和列](../e16r1/README.md) · [字符集](../e15r1/README.md)
