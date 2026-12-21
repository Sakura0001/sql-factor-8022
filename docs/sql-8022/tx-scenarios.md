# MySQL 8.0.22 事务与锁的五组对照

[语句目录](README.md) · [原稿审阅](../../reviews/breadth-8022/W02D/assessment.md) · 手册整理，未执行。文中预期只用于设计实验。

A 和 B 表示两个独立连接。数字表示先后顺序。每个变体从相同初态开始，不能把所有片段连起来执行。仅在本地一次性测试库使用，每轮换用空库和新连接。两连接选中同一库，使用默认事务结束方式，关闭自动重连，分别设置下列会话参数。客户端另设单步 10 秒截止时间，超时即停止本轮并核对清理情况。

```sql
SET SESSION autocommit=1;
SET SESSION innodb_lock_wait_timeout=5;
SET SESSION lock_wait_timeout=5;
```

`innodb_lock_wait_timeout` 限制 InnoDB 行锁等待，`lock_wait_timeout` 限制元数据锁等待。两者都不能替代总时限。A 在每轮开始前建立并提交初态，B 用普通读检查两行。若表已存在或初值不符，停止并换空库。

```sql
CREATE TABLE tx_probe(id INT PRIMARY KEY, v INT NOT NULL) ENGINE=InnoDB;
INSERT INTO tx_probe VALUES (1,10),(2,30);
SELECT id,v FROM tx_probe ORDER BY id;
```

记录连接、轮次、步骤、行值、错误、告警与耗时。普通事务异常时两端回滚，持锁者显式释放表锁或备份锁。XA 按最后一节单独收尾。确认没有遗留分支后再回收一次性环境。

<a id="autocommit"></a>
## 1　自动提交与保存点

1. A 依次执行 `SET autocommit=0`、`UPDATE tx_probe SET v=11 WHERE id=1`、`SAVEPOINT s`、`UPDATE tx_probe SET v=12 WHERE id=1`。
2. A 执行 `ROLLBACK TO SAVEPOINT s`。A 和 B 分别执行 `SELECT v FROM tx_probe WHERE id=1`。B 始终保持自动提交。
3. A 执行 `RELEASE SAVEPOINT s`。第一轮执行 `COMMIT`，第二轮执行 `ROLLBACK`，第三轮执行 `SET autocommit=1`。每轮重建初态，重复步骤 1、2，B 在终点重读。
4. 单独加一轮，在释放后重试 `ROLLBACK TO SAVEPOINT s`，保留诊断，再执行完整回滚。不要由行值恢复推断锁也已释放。

参考 [15.3.4 保存点](https://dev.mysql.com/doc/refman/8.0/en/savepoint.html)和 [17.7.2.2 自动提交](https://dev.mysql.com/doc/refman/8.0/en/innodb-autocommit-commit-rollback.html)。

<a id="isolation-snapshot"></a>
## 2　隔离级别与首次读的时机

每轮从已提交的 10 开始。对下表四种组合各运行一次，A 在 B 提交之前不访问测试表。

| 轮次 | A 在事务开始前执行 | A 开始事务 |
|---|---|---|
| 1 | `SET TRANSACTION ISOLATION LEVEL REPEATABLE READ` | `START TRANSACTION` |
| 2 | `SET TRANSACTION ISOLATION LEVEL REPEATABLE READ` | `START TRANSACTION WITH CONSISTENT SNAPSHOT` |
| 3 | `SET TRANSACTION ISOLATION LEVEL READ COMMITTED` | `START TRANSACTION` |
| 4 | `SET TRANSACTION ISOLATION LEVEL READ COMMITTED` | `START TRANSACTION WITH CONSISTENT SNAPSHOT` |

1. A 按表执行两句，立即 `SHOW WARNINGS`。手册限定快照修饰符仅在 REPEATABLE READ 生效，其他级别忽略并告警。
2. B 执行 `UPDATE tx_probe SET v=20 WHERE id=1`，确认自动提交完成。A 首次执行 `SELECT v FROM tx_probe WHERE id=1`。
3. B 再执行 `UPDATE tx_probe SET v=21 WHERE id=1` 并等提交完成。A 重复同一普通读，随后 `ROLLBACK`。
4. 比较第 1、2 轮的首次读，再比较第 1、3 轮的两次读。第 4 轮专看警告及是否仍按原级别读。锁定读单独测。

参考 [15.3.1 快照修饰符](https://dev.mysql.com/doc/refman/8.0/en/commit.html)、[15.3.7 设置范围](https://dev.mysql.com/doc/refman/8.0/en/set-transaction.html)与 [17.7.2.3 一致性读](https://dev.mysql.com/doc/refman/8.0/en/innodb-consistent-read.html)。

<a id="implicit-commit"></a>
## 3　隐式提交和对象能否回滚

1. A 执行 `START TRANSACTION`，然后 `UPDATE tx_probe SET v=11 WHERE id=1`。
2. 第一轮直接进入步骤 3。第二轮插入 `CREATE TABLE tx_side(id INT) ENGINE=InnoDB`。第三轮改成 `CREATE TEMPORARY TABLE tx_side(id INT) ENGINE=InnoDB`。每轮使用新的空库。
3. A 执行 `ROLLBACK`。B 执行 `SELECT v FROM tx_probe WHERE id=1`。A 在原连接执行 `SHOW CREATE TABLE tx_side`，记录对象存在性或诊断。
4. 普通建表会隐式提交。创建临时表不触发该提交，但回滚也不会撤销临时表的创建。B 看不到 A 的临时表，不能用 B 判断对象是否仍存在。

参考 [15.3.3 隐式提交](https://dev.mysql.com/doc/refman/8.0/en/implicit-commit.html)与 [15.3.2 不可回滚语句](https://dev.mysql.com/doc/refman/8.0/en/cannot-roll-back.html)。

<a id="locking-overview"></a>
## 4　行锁、表锁与备份锁

- **行锁**　A 执行 `START TRANSACTION` 和 `SELECT * FROM tx_probe WHERE id=1 FOR UPDATE`。B 开始事务，执行 `SELECT * FROM tx_probe WHERE id IN (1,2) ORDER BY id FOR UPDATE NOWAIT`。下一轮仅将 NOWAIT 换为 SKIP LOCKED。比较错误、返回的主键和耗时。B 先回滚，A 再回滚。两个修饰符仅针对行锁。
- **表锁**　独立一轮，A 执行 `LOCK TABLES tx_probe READ`。B 尝试 `UPDATE tx_probe SET v=12 WHERE id=1`，记录等待或诊断。A 在 2 秒内执行 `UNLOCK TABLES`，B 记录最终状态。另取两轮，A 分别持 READ 和 WRITE，B 两次都用 `SELECT * FROM tx_probe WHERE id=1` 对照。A 持锁期间不要再发 START TRANSACTION。
- **备份锁**　仅限独占的测试实例且已有 BACKUP_ADMIN 权限。A 执行 `LOCK INSTANCE FOR BACKUP`，B 试普通更新，另轮改为创建独立普通表 `CREATE TABLE tx_backup_probe(id INT) ENGINE=InnoDB`。A 在 2 秒内执行 `UNLOCK INSTANCE`。用独立控制计时，不要等 B 返回才解锁。缺权限直接记录未测。

参考 [17.7.2.4 锁定读](https://dev.mysql.com/doc/refman/8.0/en/innodb-locking-reads.html)、[15.3.6 表锁](https://dev.mysql.com/doc/refman/8.0/en/lock-tables.html)和 [15.3.5 备份锁](https://dev.mysql.com/doc/refman/8.0/en/lock-instance-for-backup.html)。

<a id="xa-states"></a>
## 5　XA 分支状态与连接归属

8.0.22 正常连接存活时由发起连接结束分支。8.0.29 起才引入 detached XA。连接意外丢失后的恢复另行核实。本例需要能执行 XA RECOVER 的观察连接，缺少 XA_RECOVER_ADMIN 时跳过。每轮将示例 XID 全部换成本轮唯一值并预先登记。只追踪自己的 XID。

1. A 执行 `XA START 'probe_01'`、`UPDATE tx_probe SET v=15 WHERE id=1`、`XA END 'probe_01'`。B 执行 `XA RECOVER`，只记录本轮 XID 是否出现。
2. A 执行 `XA PREPARE 'probe_01'`，B 再执行 `XA RECOVER`。按手册，恢复列表展示 PREPARED 分支。A 不得在当前分支尚未结束时继续开启新事务。
3. 第一轮 A 执行 `XA COMMIT 'probe_01'`。独立第二轮从步骤 1 重做并换用新 XID，步骤 3 改成 `XA ROLLBACK 'probe_02'`。独立第三轮换新 XID，在 END 后直接执行 `XA COMMIT 'probe_03' ONE PHASE`，跳过 PREPARE。
4. 每轮结束后 B 复查列表和行值。异常时先核对状态，ACTIVE 先 END，IDLE 或 PREPARED 由 A 对本轮 XID 执行 XA ROLLBACK。若连接失效、提交结果不明或仍有遗留，停止后续轮次并保留现场。不能用普通回滚代替分支处理。

参考 [15.3.8.1 语句和权限](https://dev.mysql.com/doc/refman/8.0/en/xa-statements.html)与 [15.3.8.2 状态和版本分界](https://dev.mysql.com/doc/refman/8.0/en/xa-states.html)。
