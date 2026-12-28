"""MySQL 8.0.22 transaction checks, for reading only."""
RULE = ('每组在独立库重置，装载后提交。A、B 为不同会话，默认 autocommit=1、completion_type=0、RR。'
        'B 观察提交结果时单独开新快照。将 id=N 改为 V 指 UPDATE t SET v=V WHERE id=N，按主键命中一行，复读用 SELECT id,v FROM t ORDER BY id，未写行保持原值。'
        '取响应后同连接立即 SHOW WARNINGS，再查值。RELEASE 断开连接时仅记录响应，由 B 检查。'
        '各组结束回滚未结束事务、解除本组表锁、恢复原设置，清理新对象并关闭专用连接。')
LOCK = ('竞争组先核无竞争基线。保存双方设置，行锁 innodb_lock_wait_timeout=1，元数据锁 lock_wait_timeout=2，'
        '客户端总限时 5 秒。客户端超时不算服务端 1205。竞争端先回滚，持锁端释放后新事务重试并复原。')
SEED = 'CREATE TABLE t(id INT PRIMARY KEY,v INT) ENGINE=InnoDB; INSERT INTO t VALUES (1,10),(2,20); COMMIT;'
FUNC = ('在事务前按 savepoint #58 创建函数 CREATE FUNCTION f1() RETURNS INT DETERMINISTIC BEGIN SAVEPOINT inner_sp; RETURN 1; END。'
        'A START TRANSACTION 后 SAVEPOINT outer_sp，再 SELECT f1() 得 1。')
CASES = {
'START-TRANSACTION': (
'分清程序块、显式事务和触发器赋值。快照对照固定 RR。',
'START TRANSACTION 后 UPDATE t SET v=11 WHERE id=1。A 见 (1,11),(2,20)，B 普通读见 (1,10),(2,20)。A ROLLBACK 后两端都见原行。',
'先在 A 建 CREATE TEMPORARY TABLE tmp(x INT) ENGINE=InnoDB 并提交。START TRANSACTION READ ONLY 后 INSERT INTO tmp VALUES (8) 候选成功，写永久表 UPDATE t SET v=11 WHERE id=1 核 1792。回滚后 tmp 空且 t 未变。另组 READ WRITE 更新成功并回滚。tx-basic #25 建临时表失败，#27 的 1146 不能证明已建临时表不可写。',
'RR 下 A START TRANSACTION WITH CONSISTENT SNAPSHOT，B 将 id=1 改为 11 并提交，A 第一次普通读仍为 10，结束后新读为 11。重置后只去掉快照子句，B 提交后 A 才首次普通读，应见 11。另组 RC 先查快照子句被忽略的诊断。',
'独立表 p(a INT)。CREATE TRIGGER trg BEFORE INSERT ON p FOR EACH ROW SET @x=NEW.a。SET @x=NULL 后 INSERT INTO p VALUES (75)，查 SELECT @x 得 75。start-tx-br4 #11–13 的绑定仅最后一步。#5–10 是两个过程，BEGIN…END 分组本身不启动事务，另查过程显式 START TRANSACTION 与 COMMIT 后新连接能否读到 60。',
'START TRANSACTION READ WRITE, READ ONLY 核 1064。另组 START TRANSACTION 后更新 id=1 为 11，再 START TRANSACTION，更新 id=2 为 21 后 ROLLBACK。B 新读应为 (1,11),(2,20)，不能当作嵌套事务。'),
'COMMIT': (
'结束事务和断开连接分开。每个 RELEASE 样本都用新连接。',
'START TRANSACTION 后 UPDATE t SET v=11 WHERE id=1。提交前 A 读 11、B 读 10。COMMIT 后 B 新读 (1,11),(2,20)。',
'START TRANSACTION 后更新 id=1 为 11，COMMIT AND CHAIN，再 UPDATE t SET v=21 WHERE id=2 后 ROLLBACK。B 读 (1,11),(2,20)。改 AND NO CHAIN 且 autocommit=1，第二次写自动提交，B 读 (1,11),(2,21)。',
'START TRANSACTION 后更新 id=1 为 11，COMMIT RELEASE 结束连接，B 读 11。独立对照 COMMIT NO RELEASE 后 A 可继续 SELECT 1，B 同样读 11。',
'独立对照 COMMIT AND CHAIN RELEASE 核 1064，COMMIT AND NO CHAIN RELEASE 成功且断开。COMMIT RELEASE AND CHAIN 按 matrix2 #9 核 1064。不得引用已断开连接上的后续步骤推断语法。',
'START TRANSACTION 后把 id=1 改为 11，再 CREATE TABLE aux(id INT) ENGINE=InnoDB，B 应已看到 11。之后 COMMIT 不改变该值。另组不建表而直接 ROLLBACK，B 仍见 10。'),
'ROLLBACK': (
'区分数据撤销、连接释放与非事务表残留。',
'START TRANSACTION 后 UPDATE t SET v=11 WHERE id=1，再 INSERT INTO t VALUES(3,30)。A 见三行，B 只见原两行。ROLLBACK 后两端均回到 (1,10),(2,20)。',
'仅限已确认 MyISAM 可用。先建 m(id INT PRIMARY KEY,v INT) ENGINE=MyISAM 并写 (1,100)。START TRANSACTION，分别将 t、m 的 id=1 改为 11、101。ROLLBACK 后立即查警告 1196，t 恢复 10，m 保留 101。对照 tx-basic #54。',
'START TRANSACTION 后更新 id=1 为 11，ROLLBACK AND CHAIN，再更新 id=2 为 21，ROLLBACK。B 见 10、20。改 AND NO CHAIN 且 autocommit=1 时 B 见 10、21。autocommit=0 时另组第二次写仍可回滚，B 见 10、20。',
'START TRANSACTION 后将 id=1 改为 11，ROLLBACK RELEASE 断开 A，B 仍读 10。改 NO RELEASE 后 A 也能继续查到 10。',
'ROLLBACK AND CHAIN RELEASE 核 1064，单独 ROLLBACK AND NO CHAIN RELEASE 成功并断开。另组将 id=1 改为 11 并 COMMIT，之后 ROLLBACK 不能撤销，B 见 11。'),
'SAVEPOINT': (
'同名覆盖以最后位置为准。程序对象在事务前创建。',
'START TRANSACTION 后把 id=1 改为 11，SAVEPOINT s1，再把 id=2 改为 21。ROLLBACK TO SAVEPOINT s1 后为 (1,11),(2,20)，s1 仍有效。完整回滚后两行恢复，保存点清空。',
'START TRANSACTION，先 SAVEPOINT s1，更新 id=1 为 11，再 SAVEPOINT s1，更新 id=2 为 21。ROLLBACK TO s1 只撤销第二行变动，得到 11、20。对照去掉第二次建点应为 10、20。',
'START TRANSACTION 后 SAVEPOINT `s 1`，写 id=1 为 11 后 ROLLBACK TO `s 1` 恢复 10。裸写 SAVEPOINT s-1 核 1064，对照反引号包裹的 `s-1`。',
'autocommit=1 且无显式事务，SAVEPOINT sp3 后立即 ROLLBACK TO SAVEPOINT sp3 核 1305，见 savepoint #47–48。显式开启事务后同一组合应成功。',
FUNC+'只有 #61 绑定返回值。调用者 ROLLBACK TO inner_sp 核 1305，ROLLBACK TO outer_sp 成功。随后完整回滚。'),
'ROLLBACK-TO-SAVEPOINT': (
'行值恢复与锁释放分开判断。只检查已存在行的更新。',
'START TRANSACTION 后更新 id=1 为 11，SAVEPOINT s1，再更新 id=2 为 21 并 SAVEPOINT s2。ROLLBACK TO s1 恢复 11、20。再回到 s1 成功，回到 s2 核 1305，完整回滚恢复 10、20。',
'START TRANSACTION 后未建点即 ROLLBACK TO SAVEPOINT s1 核 1305。另组建 s1 并释放后同查也核 1305，行值未变。绑定范围按原 #25。',
'另提交 (3,30)。A START TRANSACTION，UPDATE t SET v=11 WHERE id=1，SAVEPOINT s1，UPDATE t SET v=21 WHERE id=2，先核 11、21、30。ROLLBACK TO s1 后核 11、20、30。B 在独立组先 START TRANSACTION 再用 UPDATE t SET v=v+1 WHERE id=2 竞争，候选为 1205。改 id=1 也核 1205，改 id=3 成功后回滚。A 完整回滚，B 新事务可写且回滚后为 10、20、30。原 #50 改走 a=1，#52 未命中，#55 不能证明点后锁。',
FUNC+'外层 ROLLBACK TO SAVEPOINT inner_sp 核 1305，外层回到 outer_sp 成功。#62 只绑定前者。另组在事务前建 BEFORE INSERT 触发器设点 tsp，插入新主键 3 命中后外层回到 tsp 核 1305，完整回滚后无 3。',
'无显式事务时 SAVEPOINT sp3 接受，随后的 ROLLBACK TO SAVEPOINT sp3 核 1305。改为先 START TRANSACTION，设点后更新 id=1 为 11，回到 sp3 后见 10。'),
'RELEASE-SAVEPOINT': (
'分开提交后释放、重复释放和函数层级。较早点的连带失效限原版本观察。',
'START TRANSACTION 后更新 id=1 为 11，SAVEPOINT s1，再更新 id=2 为 21。RELEASE SAVEPOINT s1 后 A 仍见 11、21，B 见 10、20。完整回滚后 A 见 10、20。',
'savepoint-release #9 已释放 s1，#12 已提交，#14 再 RELEASE SAVEPOINT s1 才是绑定 1305。另组 START TRANSACTION 后 SAVEPOINT s2 并连续释放两次，第二次的 1305 是 #18 观察。再单独建点后直接提交，再释放核 1305。',
FUNC+'savepoint-release #4 的函数只创建内层点。外层 RELEASE SAVEPOINT inner_sp 对应 #28 绑定 1305，RELEASE SAVEPOINT outer_sp 对应 #29 成功观察。',
'START TRANSACTION 后依次 SAVEPOINT b1、写 id=1 为 11、SAVEPOINT b2、写 id=2 为 21、SAVEPOINT b3。释放 b2 后 A 仍见 11、21。按 savepoint-release-order #23–27 的观察，回到 b3、b2 各核 1305，回到 b1 恢复 10、20。另组只释放 b3，回到 b2、b1 均成功。#34–37 释放最早点后两个名称均失效，原行保留。维持 pending。',
'START TRANSACTION 后更新 id=1 为 11，SAVEPOINT s1 后 RELEASE SAVEPOINT s1。B 读 10，A 仍读 11。A 完整回滚后读 10。释放点本身不提交。',
'无历史步骤。事务前建函数 CREATE FUNCTION f2() RETURNS INT DETERMINISTIC BEGIN SAVEPOINT p; RELEASE SAVEPOINT p; RETURN 1; END。A START TRANSACTION，SAVEPOINT p 后更新 id=1 为 11，SELECT f2() 候选为 1，外层 ROLLBACK TO p 仍恢复 10。'),
'SET-TRANSACTION': (
'区分仅下一事务、会话默认和访问模式。全局设置只列前提。',
'SET TRANSACTION ISOLATION LEVEL SERIALIZABLE 后 A START TRANSACTION 并普通读 id=1。B 竞争写该行核 1205。A 结束后下一显式事务按默认 RR，A 普通读 10 不阻止 B 改为 11 并提交，A 再读仍为 10。',
'SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED 后检查 A 的 @@session.transaction_isolation 为 READ-COMMITTED，B 原 RR 不变。A 连续两次新事务均核 RC，之后恢复。全局默认只读记录。',
'A START TRANSACTION 后将 id=1 改为 11，再 SET TRANSACTION ISOLATION LEVEL SERIALIZABLE 核 1568。A 仍读 11，B 仍读 10，回滚后 A 读 10。#19 只绑 1568。',
'每级单独设置 A 会话隔离并 START TRANSACTION，首读 id=1 为 10。B 显式事务写 11。RU、RC、RR 在 B 未提交时二读分别核 11、10、10，B 提交后三读分别核 11、11、10。另组 B 撤销，RU 再读恢复 10。SERIALIZABLE 显式事务下 B 等待超时 1205 并回滚，A 仍读 10。A 结束后 B 重试提交，A 新事务读 11。历史 #33–37 计数 4、4、5，#40–42 为 5、6，#46–48 先读 6 再遇超时。',
'SET TRANSACTION READ ONLY 后显式 START TRANSACTION READ WRITE，更新 id=1 为 11 成功并回滚。重置后省略 READ WRITE，更新核 1792。反向显式 READ ONLY 也核 1792。',
'分别核 SET TRANSACTION READ ONLY, READ WRITE 以及 SET TRANSACTION ISOLATION LEVEL FOO 的 1064，和事务内 #19 的 1568 分开。失败后新事务仍按原 RR 可写，回滚复原。'),
'LOCK-TABLES': (
'按加锁时的表名与别名访问。争用、视图、触发器分组检查。',
'基线 B 可读写后回滚。A LOCK TABLES t READ，A 读 10、20。B 更新 id=1 核 1205，回滚。A UNLOCK TABLES 后 B 重试写 11 成功。独立组 A LOCK TABLES t WRITE 后写 12，B 普通读等待超时，解锁后 B 可读 12。',
'A LOCK TABLES t AS x READ。SELECT * FROM t AS x 得两行。SELECT * FROM x 和 SELECT * FROM t 各核 1100。解锁后原表可读，裸 x 不代表实体表。',
'另建同结构 t2、t3 分别提交 (1,100)、(1,1000)。A LOCK TABLES t READ,t2 WRITE。读 t 成功，更新 t2 为 101 成功，SELECT * FROM t3 核 1100。解锁后查三表，t3 保持 1000。',
'A START TRANSACTION 后把 id=1 改为 11，再 LOCK TABLES t READ。B 普通读见 11。A 解锁再 ROLLBACK 不能撤销。独立组先 LOCK TABLES t WRITE 再 START TRANSACTION，B 可重新读表，A 回滚。',
'A LOCK TABLES t READ 后 CREATE TABLE t5(a INT) 核 1100。解锁后核 t5 不存在，独立无锁组创建成功。仅 lock-tables-br5 #6 有绑定，不外推到其他 DDL。',
'先建 CREATE VIEW v_t AS SELECT * FROM t。A LOCK TABLES v_t READ 后查视图得两行，B 更新基表核 1205，解锁后重试。另组只锁 t READ 后查 v_t 核 1100。第三组预建 log_t(id INT PRIMARY KEY) ENGINE=InnoDB 和 CREATE TRIGGER log_insert AFTER INSERT ON t FOR EACH ROW INSERT INTO log_t VALUES(NEW.id)。A LOCK TABLES t WRITE，插入 (3,30) 成功，再插相同键核 1062。解锁后源表和日志对 id=3 各一行。',
None),
'UNLOCK-TABLES': (
'显式锁的释放和无显式锁时的事务边界分别观察。',
'A LOCK TABLES t READ，B 更新 id=1 为 11 超时回滚。A UNLOCK TABLES 后 B 重试并提交，A 新读 11、20。',
'A SET autocommit=0，先 UPDATE t SET v=11 WHERE id=1，UNLOCK TABLES 后 ROLLBACK，B 读 10。另一组先 SET autocommit=0，再 LOCK TABLES t WRITE，写 11 后 UNLOCK TABLES 再 ROLLBACK，B 读 11。对应 lock-tables #66–70 计数 0 与 #59–65 计数 1。',
None,
'只核作用域。A START TRANSACTION 后更新 id=1 为 11，再 UNLOCK TABLES。无显式表锁时 B 竞争更新该行仍核 1205。A 回滚后 B 可更新并回滚。实例级机制仅保留前提。',
'无显式表锁时独立 UNLOCK TABLES 应成功且不改行。另组 A、B 各 LOCK TABLES t READ 均可成功。A 单独解锁后仍不能据此断言 B 已释放，B 自行解锁后再核 A 写入成功。'),
}
