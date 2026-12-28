# M1R1 · MySQL 8.0.22 事务、保存点与表锁独立验收

第 64 轮[交接](../../../../breadth-work/handoff/m1r1.md)的[结构检查](check.log)覆盖 9 主题、49 分支、76 条链接。保留[原交付摘要](delivery.sha256)。原稿仍混用提交后和事务内的 1305，部分建表、写入和锁竞争示例缺少初态或命中检查。按[八组返修](../M1/assessment.md)独立改写，验收仅限[修订阅读版](../../../../docs/sql-8022/core/m1r1/README.md)。新增对照均未执行。没有变更原始证据或运行交付脚本。

## 判据和修订

1. START TRANSACTION 把 start-tx-br4 #11–13 的触发器和过程分开。只绑定 SELECT @x 返回 75 和成功码。区分临时表创建失败与预建表写入，RR 快照组分别在 B 提交前后固定视图。
2. COMMIT 和 ROLLBACK 拆分 AND CHAIN RELEASE 与 AND NO CHAIN RELEASE。断开后用新连接观察。MyISAM 回滚警告参考 tx-basic #54 的 1196。
3. SAVEPOINT 的函数 DDL 移到事务前。#61 只绑定返回 1，#62 对应 ROLLBACK TO 的 1305，#63 回到外层点仅观察。重名点单独建组。
4. ROLLBACK TO 的历史 #50 已改走 a=1，#52 再查原值，#55 的 1205 不足以证明回滚后保留点后锁。用三行分别判定点前写、点后写和未写的竞争，分组限时、回滚、释放、重试。
5. RELEASE 的 savepoint-release #14 在 #12 提交之后。连续释放的 #18 不继承其绑定。#4 只建内层点，#28 在外层释放失败，#29 成功仅观察。释放较早点后后续点失效只记 savepoint-release-order #23–27 的现象，维持 pending。B6 无历史。
6. LOCK TABLES 保留别名正反例。B5 仅绑 lock-tables-br5 #6 建 t5 的 1100。触发器另组锁写，解锁后查源行与日志。
7. UNLOCK TABLES 对照 lock-tables #59–65 与 #66–70 的 1、0。显式锁组在加锁之后写，排除加锁导致的提交。两条受限分支只保留引用。
8. SET TRANSACTION 的 #19 只绑事务内 1568。#33–37 及 #40–42 分别为 4、4、5 和 5、6。#46–48 串行化读后写超时。区分读未提交、提交后可见和回滚，先释放再重试。

[步骤表](../M1/step-map.jsonl)按运行、连接与步骤定位。20 个运行共 750 条关联，9 项绑定含 7 项纯错误和 2 项行集。33 pending、4 observed、1 candidate、2 restricted 均不升级。结合历史记录和文档生成的预期须在 8.0.22 另验，不能据此推断所有引擎或并发行为。

## 离线复核和回退

[回归脚本](regression.py)逐条比对原目录、原始步骤、绑定值及本地链接。[复核记录](verification.log)与[阅读版摘要](installed.sha256)供复查。回退前检查 build.py 和阅读版仍匹配安装摘要，若已有新批则仅撤回本批接入。否则用 before/build.py 还原 docs/sql-8022/build.py，运行 python3 -B docs/sql-8022/build.py 并对照 before.sha256。仅归档本批新增的两个模块和 core/m1r1，保留两轮交付和原证据。
