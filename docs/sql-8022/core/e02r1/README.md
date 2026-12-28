# MySQL 8.0.22 DO、HANDLER 与 INSERT DELAYED

3 主题，29 分支。8 个分支有行集判据，10 个只绑错误，10 个只绑成功，1 个仅观察。新设计未跑库。

[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E02R1/assessment.md)

- [DO](topics/15.2-DO.md)　DO 不返回结果集。变量副作用、诊断和行数分组读取。自动获取警告可能影响后续语句，不能混判。
- [HANDLER](topics/15.2-HANDLER.md)　句柄限当前会话。测试游标移动要先定位，关闭、DDL 后失效、到达末尾以及 LIMIT 0 需分别判定。无索引读取的顺序只限本组种子。
- [INSERT DELAYED](topics/15.2-INSERT-DELAYED.md)　8.0.22 将 DELAYED 作为兼容写法处理。分开记录最终响应、3005 警告和同步读回，不能据此推断异步执行。

## 跨主题对照

- [CALL](../e01r1/README.md) 与 [诊断](../m2r1/README.md)　DO B5 在过程内部立即取行数，再通过 OUT 回读。DO B3 的日期警告另组查看，不能插在行数检查之前。
- [事务](../m1r1/README.md)　HANDLER B8 由 B 写入，A 读主键末行。比较 B 回滚与提交，A 关闭句柄并结束旧快照后再读。调用只含普通 DML 的过程与删除过程引发的提交应分开。
- [INSERT 与 REPLACE](../d02ar1/README.md)　INSERT DELAYED B7 从 (1,10) 开始，带或不带 DELAYED 的冲突更新均预期得到 (1,11)，替换写入则为 (1,99)。
