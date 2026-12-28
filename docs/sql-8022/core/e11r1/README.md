# MySQL 8.0.22 · 备份锁与解锁

10 分支。5 个待验、2 个带判据、2 个候选、1 个受限。7 组双连接设计均未执行。

[主题](index.jsonl) · [分支与历史](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E11R1/assessment.md)

- [LOCK INSTANCE FOR BACKUP](topics/15.3-LOCK-INSTANCE-FOR-BACKUP.md)　B2 仅绑定 R1 的两次维护语句返回码与各自两行结果。普通表超时、临时表读回及事务边界须独立判断。
- [UNLOCK INSTANCE](topics/15.3-UNLOCK-INSTANCE.md)　B2 只绑定 R1 第 11 步仍持锁的 c2 建表返回 0。其他连接、全部锁的释放和表结构均未绑定。B3 只留受限历史摘要。

## 联查

- [事务与表锁](../m1r1/README.md)　分开记录事务结束、表锁解锁和备份锁释放。锁等待前后由同一连接对同一目标重试。
- [会话与诊断](../m2r1/README.md)　记录返回码及全部结果行后立即在原连接取诊断。维护结果中的 Error 行不等于语句直接报错。
- [实例管理](../e10/README.md)　仅对照前提与风险。8.0.28 的日志清理限制不作为 8.0.22 的预期。
