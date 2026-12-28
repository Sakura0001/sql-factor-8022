# MySQL 8.0.22 · XA START、XA BEGIN 与 XA END

2 主题、10 分支。5 个待验、5 个仅历史观察，未绑定判据。以下 SQL 仅供静态查阅。

[主题](index.jsonl) · [分支与历史](branches.jsonl) · [审查](../../../../reviews/breadth-8022/core-loop/E12R1/assessment.md)

- [XA START](topics/15.3-XA-START.md)　XA BEGIN 是别名。xid 必填，gtrid、bqual 分别按字节核对。区分选项错误、长度错误和连接已有事务的情况。5 分支均未绑定判据。
- [XA END](topics/15.3-XA-END.md)　XA END xid 结束活动阶段。区分 IDLE、PREPARED 与最终决议。独立连接读回与 RECOVER 的观察范围不同。5 分支均未绑定判据。

## 联查

- [事务与锁](../m1r1/README.md)　F1/xa-basic #61–67 分开记录本地事务中申请 XA 和 XA 中开启本地事务的结果。
- [会话诊断](../m2r1/README.md)　记录目标返回、完整行和同连接诊断，再由独立观察者读回。
- [准备](../../tx/15.3-XA-PREPARE.md) · [恢复列表](../../tx/15.3-XA-RECOVER.md) · [提交](../../tx/15.3-XA-COMMIT.md) · [回滚](../../tx/15.3-XA-ROLLBACK.md)　关联主题按各页复核状态使用。
