# MySQL 8.0.22 事务、保存点与表锁

9 个主题，49 个分支。2 个有行集判据，7 个只绑定错误，4 个观察、33 个待核、1 个候选、2 个受限。新增预期未跑库。

[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/M1R1/assessment.md)

- [START TRANSACTION](topics/15.3-START-TRANSACTION.md)　分清程序块、显式事务和触发器赋值。快照对照固定 RR。
- [COMMIT](topics/15.3-COMMIT.md)　结束事务和断开连接分开。每个 RELEASE 样本都用新连接。
- [ROLLBACK](topics/15.3-ROLLBACK.md)　区分数据撤销、连接释放与非事务表残留。
- [SAVEPOINT](topics/15.3-SAVEPOINT.md)　同名覆盖以最后位置为准。程序对象在事务前创建。
- [ROLLBACK TO SAVEPOINT](topics/15.3-ROLLBACK-TO-SAVEPOINT.md)　行值恢复与锁释放分开判断。只检查已存在行的更新。
- [RELEASE SAVEPOINT](topics/15.3-RELEASE-SAVEPOINT.md)　分开提交后释放、重复释放和函数层级。较早点的连带失效限原版本观察。
- [SET TRANSACTION](topics/15.3-SET-TRANSACTION.md)　区分仅下一事务、会话默认和访问模式。全局设置只列前提。
- [LOCK TABLES](topics/15.3-LOCK-TABLES.md)　按加锁时的表名与别名访问。争用、视图、触发器分组检查。
- [UNLOCK TABLES](topics/15.3-UNLOCK-TABLES.md)　显式锁的释放和无显式锁时的事务边界分别观察。
