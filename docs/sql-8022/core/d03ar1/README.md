# MySQL 8.0.22 查询用例

7 个主题、55 个分支。19 个分支含行集，9 个仅绑定错误，27 个为观察。新增对照未运行。

[主题索引](index.jsonl) · [分支](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/D03aR1/assessment.md)

- [JOIN](topics/15.2-JOIN.md)　按原 run 和 seq 读取判据。独立对照未实测。注意多重匹配、NULL 补行、列宽与 ON 可见范围。
- [SELECT](topics/15.2-SELECT.md)　按原 run 和 seq 读取判据。独立对照未实测。区分列名与值，修饰符不证明执行计划。
- [SELECT GROUP BY](topics/15.2-SELECT-GROUP-BY.md)　按原 run 和 seq 读取判据。独立对照未实测。区分真实 NULL 和汇总 NULL，固定分组模式。
- [SELECT LOCKING READ](topics/15.2-SELECT-LOCKING-READ.md)　按原 run 和 seq 读取判据。独立对照未实测。B7 仅观察，B8、B9 无竞争行集不证明争用。
- [SELECT ORDER BY LIMIT](topics/15.2-SELECT-ORDER-BY-LIMIT.md)　按原 run 和 seq 读取判据。独立对照未实测。分页须有唯一键与稳定快照。预处理与直发分开。
- [SELECT WHERE](topics/15.2-SELECT-WHERE.md)　按原 run 和 seq 读取判据。独立对照未实测。区分三值逻辑、过滤结果与排序规则。
- [SELECT WINDOW](topics/15.2-SELECT-WINDOW.md)　按原 run 和 seq 读取判据。独立对照未实测。B2 只绑定未声明窗口。区分窗口顺序与输出顺序。
