# MySQL 8.0.22 · 触发器定义与列表

[索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E19R1/assessment.md)

13 个分支，10 项观察，2 项待核，1 项仅绑定历史错误码。8 个运行、132 次引用、130 个不同步骤。10 组设计均未执行。

- [SHOW CREATE TRIGGER](topics/15.7-SHOW-CREATE-TRIGGER.md)　按库与触发器名查七列定义。分开观察创建环境、查看环境和动作顺序。定义只比结构，不回放。
- [SHOW TRIGGERS](topics/15.7-SHOW-TRIGGERS.md)　按库查十一列列表。LIKE 按表名筛选，WHERE 按输出列筛选。区分空集、缺库、无默认库和语法错误。

## 速查与字段对账

以 TRIGGER_SCHEMA 和 TRIGGER_NAME 对齐定义、列表与 information_schema.TRIGGERS。列表的 Table、Event、Timing 对应 EVENT_OBJECT_TABLE、EVENT_MANIPULATION、ACTION_TIMING。同表同事件同时机才比较 ACTION_ORDER。定义与列表另核 sql_mode、字符集、连接与库排序规则。定义与动作正文仅核摘要，省略身份。

R6/show-triggers3 的 #16 列表显示前一日 20:04:40.480000，#17 定义显示次日 09:04:40.480000。保留原值，先确认时间基准，再比较同一时刻。小数显示位数不决定存储精度。

[触发器](../../ddl/15.1-CREATE-TRIGGER.md) · [视图与触发器](../d01br1/README.md) · [表和列](../e16r1/README.md) · [库和视图定义](../e18r1/README.md)
