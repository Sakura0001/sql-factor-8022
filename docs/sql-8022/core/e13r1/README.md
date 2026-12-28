# MySQL 8.0.22 · XA PREPARE 与 XA RECOVER

11 分支，175 条关联，135 个不同步骤。9 个普通对照仅为文本，受限历史与权限缺口单列。

[主题](index.jsonl) · [分支与历史](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E13R1/assessment.md)

- [XA PREPARE](topics/15.3-XA-PREPARE.md)　仅 B6 有 7 个判据，4 个只核返回码，3 个只核计数。其两条路径均未执行 PREPARE，不能用来证明两阶段准备成功。B3 只保留脱敏历史。
- [XA RECOVER](topics/15.3-XA-RECOVER.md)　XA RECOVER 不带 xid。CONVERT XID 改变 data 的显示。空集、无结果集和客户端解码失败分开记录，五个分支均无绑定。

## 联查

- [XA START 与 XA END](../e12r1/README.md)　恢复行依次核对 formatID、gtrid_length、bqual_length 和 data。省略 formatID 时用 1，长度按原始字节计算。
- [事务](../m1r1/README.md) · [诊断](../m2r1/README.md)　IDLE 与 PREPARED 的状态观察和最终按键读回分开。客户端解码失败不能当作服务端空集。
- [提交](../../tx/15.3-XA-COMMIT.md) · [回滚](../../tx/15.3-XA-ROLLBACK.md)　关联主题以各页标记为准。
