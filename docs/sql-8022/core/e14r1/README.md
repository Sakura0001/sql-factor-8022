# MySQL 8.0.22 · XA COMMIT 与 XA ROLLBACK

10 个分支，174 次引用，123 个不同步骤。7 组新增示例都未运行。历史有 9 步设置了行值预期，当前分支未绑定这些判据。

[主题](index.jsonl) · [分支与历史](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E14R1/assessment.md)

- [XA COMMIT](topics/15.3-XA-COMMIT.md)　普通 XA COMMIT 用于 PREPARED。ONE PHASE 的成功路径从 IDLE 开始。恢复列表和逐键读回分别核对。五个分支均无绑定。
- [XA ROLLBACK](topics/15.3-XA-ROLLBACK.md)　区分 ACTIVE、IDLE、PREPARED 和已决分支。单独核对非事务引擎的实际行值与 1196 警告。五个分支均无绑定。

## 联查

- [开始与结束](../e12r1/README.md) · [准备与恢复](../e13r1/README.md)　RECOVER 仅列已准备分支，四列分别为 formatID、gtrid_length、bqual_length 和 data。长度按原字节核对。
- [事务](../m1r1/README.md) · [诊断](../m2r1/README.md)　先保留返回和完整结果，再由原连接立刻读取诊断。观察连接只读本组数据。
