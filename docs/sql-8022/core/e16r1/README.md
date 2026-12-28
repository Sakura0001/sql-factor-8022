# MySQL 8.0.22 · 表与列元数据

2 主题 12 分支。8 observed、2 pending、2 behavior。11 组独立设计未执行。权限只作前提。

[主题](index.jsonl) · [分支和历史步骤](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E16R1/assessment.md)

查对象先看 TABLES B1，模式与条件看 B2–B3，库名与特殊对象看 B4–B5，无默认库与语法负例看 B6–B7。列的限定名、输出修饰、过滤和对象差异依次见 COLUMNS B1–B4，权限缺口见 B5。

- [SHOW TABLES](topics/15.7-SHOW-TABLES.md)　普通输出按动态列头取名，FULL 多 Table_type。按对象名核集合，另外检查行数与重复。临时表须在创建连接证明存在。仅 B6 和 B7 各有一个历史错误码判据。
- [SHOW COLUMNS](topics/15.7-SHOW-COLUMNS.md)　对比 Field、Type、Null、Key、Default、Extra。FULL 在 Type 后插入 Collation，末尾追加 Privileges 和 Comment。扩展内部列单列，用户不可见列从 8.0.23 起另论。无绑定判据。

## 交叉核对

固定库和可见范围，用对象名关联 TABLE_NAME，FULL 类型对 TABLE_TYPE。列按库、表、Field 关联 COLUMN_NAME。以 ORDINAL_POSITION 核用户列顺序。Type 对 COLUMN_TYPE，Null 对 IS_NULLABLE，Key 对 COLUMN_KEY，Default 对 COLUMN_DEFAULT，Extra 对 EXTRA。FULL 另核 COLLATION_NAME 和 COLUMN_COMMENT。权限值省略。保留 SQL NULL、空串和文本 NULL 的差异。先报两侧独有键、重复键，再报同键属性差。过滤先从完整列表算命中集。视图按投影核对，临时表和引擎内部列另取证。行数、空间等统计不作相等依据。

[表定义](../../ddl/15.1-CREATE-TABLE.md) · [视图与分区](../d01br1/README.md) · [字符集与排序规则](../e15r1/README.md)
