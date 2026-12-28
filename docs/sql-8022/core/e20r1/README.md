# MySQL 8.0.22 · 事件定义与列表

[索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E20R1/assessment.md)

8 个分支，6 个观察，列表 B3 和 B4 为候选。4 个运行、60 次引用、57 个不同步骤，均无绑定判据。7 组只读设计均未执行。

- [SHOW CREATE EVENT](topics/15.7-SHOW-CREATE-EVENT.md)　定义返回七列。以限定库名或当前库确定归属，分别核事件名、创建环境、时区、调度与当前状态。大小写对照待验证。
- [SHOW EVENTS](topics/15.7-SHOW-EVENTS.md)　列表返回十五列。区分缺库成功空集、存在空库、过滤无匹配、语法错误与无默认库。按事件名过滤。

## 比较同一事件

按 (EVENT_SCHEMA, EVENT_NAME) 核对列表 (Db, Name)，双向比较缺项。定义只返回 Event 名，库由限定名或当前库确定。定义的 sql_mode 对 SQL_MODE。列表 Type、Execute at、Interval value、Interval field、Starts、Ends、Status 对 EVENT_TYPE、EXECUTE_AT、INTERVAL_VALUE、INTERVAL_FIELD、STARTS、ENDS、STATUS。ON_COMPLETION 只与定义里的策略摘要对照。列表与新投影各十五列，列名和含义不同。

三个来源均核时区、客户端字符集、连接排序规则与库排序规则。按列名对齐，时间基准未确定时保留原值。区分事件状态、调度器开关与执行记录。省略身份、实例和正文。

G1 仅 e1、e2。R4 的五个事件包含 e_def，只有 e_min 启用。新样本把 e_def 换成 e_pres，五个均禁用。G2 的删除记录另查。

[事件 DDL](../e04r1/README.md) · [触发器元数据](../e19r1/README.md) · [库定义](../e18r1/README.md)
