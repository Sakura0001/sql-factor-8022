# MySQL 8.0.22 事件 DDL

3 主题，21 分支。5 个有行为判据，15 个只有观察，1 个候选。历史 165 条关联中有 39 项绑定。新例未执行。

[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E04R1/assessment.md)

- [CREATE EVENT](topics/15.1-CREATE-EVENT.md)　区分一次与周期、完成保留与启用状态。定义已保存不能证明主体已运行。历史定义者字段已省略。
- [ALTER EVENT](topics/15.1-ALTER-EVENT.md)　分别读回时间表、名称、主体和状态。缺失对象的错误不能判定间隔表达式对已有对象的行为。
- [DROP EVENT](topics/15.1-DROP-EVENT.md)　区分普通缺失、IF EXISTS 诊断及同名表。调度器运行中的删除竞争仅列缺口。

## 联查

- 生命周期按 CREATE B2、ALTER B2、DROP B5 比较周期、单次和删除后的元数据。各组重新建对象。
- CREATE B4 的调度表达式与[存储函数](../e01r1/README.md)联查。区分存储函数、带表子查询和内置函数。
- CREATE B5、ALTER B6 只检查保存的主体。DROP B6 另查同名表的行值。任何一项都不能推断后台执行结果。
