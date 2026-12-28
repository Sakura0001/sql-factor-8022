# MySQL 8.0.22 事务与表锁 · M1 预检

本表为审查准备，不代表已派工。遵循[计划](../PLAN.md)。[步骤定位](step-map.jsonl)按原 catalog 保留 9 个主题、49 分支、20 个运行中的 750 条关联。仅 bound 为真时列出绑定 SQL 和 criterion。其余按 run、seq、conn 反查原始记录，勿串联不同运行。33 pending、4 observed、1 candidate、2 restricted 保留原等级，9 behavior 仅 2 个有行集、7 个只有错误。不得把历史升格为新结论。受限条目 LOCK-TABLES B7、UNLOCK-TABLES B3 只写索引、限制及不适用原因，不抄写操作，不展开复现。全程只做静态文档。

每个可设计分支都有具体检验目标，正文和 next_check 同步。准备已提交的 InnoDB 主键行、固定会话 A/B、初始 autocommit、隔离级别和读写模式。标明每一步的连接、事务是否仍开、读到的值与未命中行。区分一致性读、当前读与竞争写。先读响应，再同连接紧接 SHOW WARNINGS，然后查值。按等待类型区分行锁、元数据锁和客户端超时，设会话超时与客户端总上限，失败后双端清理并恢复原值，禁止全局修改。每组无竞争基线、竞争时预期、释放后新事务重试。没有并发需求的分支说明理由。

1. START TRANSACTION 5 分支。BEGIN 语句与程序块、嵌套起始边界、READ ONLY 和临时对象、WITH CONSISTENT SNAPSHOT 产生快照的时点与警告。B4 仅 #13 SELECT @x 绑定 [[75]] 和成功码。
2. COMMIT 及 ROLLBACK 各 5 分支。分开持久可见与撤销、隐式提交、非事务表、AND CHAIN、RELEASE 和 completion_type。用未改行和第二连接作对照。确实断开的情形不用原连接做后续查询。所有 pending 都写缺少哪项独立证据。
3. SAVEPOINT 5、ROLLBACK TO SAVEPOINT 5、RELEASE SAVEPOINT 6 分支。按时间轴逐步列出行值与有效保存点集合，覆盖同名覆盖、回滚后保留目标、释放、后建点和事务结束。把锁是否释放另列，不从行值推断。程序与调用者层级分开。SAVEPOINT B5 只绑 SELECT f1() 得 1。ROLLBACK TO B2、B4、B5 和 RELEASE B2、B3 的五个 1305 逐句标清，不合并。RELEASE B6 无既有证据。
4. SET TRANSACTION 6 分支。分开仅下一事务、会话默认值和全局前提。B3 只绑 #19 活跃事务内 1568。四级隔离各写能区分的同一时间线，明确首读、并发提交与第二次读，串行化读注明 autocommit 与阻塞顺序，不安排互等。
5. LOCK TABLES 7、UNLOCK TABLES 5 分支。核别名、未列对象、视图和触发器、读写权限与竞争，区分事务行锁和显式表锁。分别列出有无显式表锁时的 UNLOCK 边界、START TRANSACTION 及隐式提交前后。LOCK B5 仅 #6 CREATE TABLE t5(a INT) 的 1100，不能替代双连接判据。
