# C 组专项步骤

先读 PLAN.md 的调度和停止条件。步骤中的 A、B、C 为数据库连接。# 行为调度指令，优先于默认时序。每例重新建独立初态。

## C01 相同业务键跨物理分区，保存点撤销迁移

P0 · P14 · U34 U09 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
p INT NOT NULL, PRIMARY KEY(id,p), UNIQUE KEY ua(a,p), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC PARTITION BY RANGE(p) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN (20), PARTITION pm VALUES LESS THAN MAXVALUE);
INSERT INTO t(p,id,a,b,v,s) VALUES(1,1,10,100,11,'alpha'),(2,2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD UNIQUE KEY ub(b,p);
```

**时序**

1. 会话 B · ``START TRANSACTION``
2. 会话 B · ``INSERT INTO t(p,id,a,b,v,s) VALUES(12,3,30,100,33,'other')``
3. 会话 B · ``SAVEPOINT sp``
4. 会话 B · ``UPDATE t SET p=15 WHERE id=1 AND p=1``
5. 会话 B · ``SELECT id,p,b FROM t PARTITION(p1) ORDER BY id``
6. 事务内应为 (1,15,100)、(3,12,100)，两行同属 p1，但完整键都不同。
7. 会话 B · ``ROLLBACK TO SAVEPOINT sp``
8. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,p,a,b,v,s FROM t ORDER BY id,p;
SELECT id,p FROM t PARTITION(p0) ORDER BY id;
SELECT id,p FROM t PARTITION(p1) ORDER BY id;
SELECT b,p,COUNT(*) FROM t GROUP BY b,p HAVING COUNT(*)>1 ORDER BY b,p;
SHOW CREATE TABLE t;
```

应成功发布 ub(b,p)。p0 保留 (1,1)、(2,2)，p1 仅 (3,12)，p=15 无残留。全表三行，按完整键分组无重复，同一 b 跨 p 合法。

**判定前必查**　按 (id,p) 保留完整行，按 (a,p) 及生效的 (b,p) 查归属。各分区行合并后与全表对照。交换时两表分别和合并都要核。核撤销范围、同笔合法行及回滚后空档。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C02 跨区更新留下短暂重复后改键

P0 · P14 · U34 U07 · APPLY

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
p INT NOT NULL, PRIMARY KEY(id,p), UNIQUE KEY ua(a,p), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC PARTITION BY RANGE(p) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN (20), PARTITION pm VALUES LESS THAN MAXVALUE);
INSERT INTO t(p,id,a,b,v,s) VALUES(1,1,10,100,11,'alpha'),(2,2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD UNIQUE KEY ub(b,p);
```

**时序**

1. 会话 B · ``START TRANSACTION``
2. 会话 B · ``INSERT INTO t(p,id,a,b,v,s) VALUES(12,3,30,100,33,'move')``
3. 会话 B · ``SAVEPOINT oldpos``
4. 会话 B · ``UPDATE t SET p=1 WHERE p=12 AND id=3``
5. 若更新成功，下一查询须命中 (100,1,2)。若提前拦截，记录冲突键后按下方分支回到 oldpos，并在 p=12 改 b，不计暂态命中。
6. 会话 B · ``SELECT b,p,COUNT(*) FROM t GROUP BY b,p HAVING COUNT(*)>1 ORDER BY b,p``
7. 仅提前拦截时执行下一步。成功迁移跳过该步。
8. 会话 B · ``ROLLBACK TO SAVEPOINT oldpos``
9. 会话 B · ``UPDATE t SET b=300 WHERE id=3``
10. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,p,a,b,v,s FROM t ORDER BY id,p;
SELECT b,p,COUNT(*) FROM t GROUP BY b,p HAVING COUNT(*)>1 ORDER BY b,p;
SELECT id,p,b FROM t PARTITION(p1) ORDER BY id;
SHOW CREATE TABLE t;
```

成功迁移时 p0 有三行，id=3 最终为 (p=1,b=300)，p1 为空。提前拦截时 id=3 在 p1，p=12 且 b=300。两种终态都无重复。核实迁移路径及最终态策略，不能发生主键双写。

**判定前必查**　按 (id,p) 保留完整行，按 (a,p) 及生效的 (b,p) 查归属。各分区行合并后与全表对照。交换时两表分别和合并都要核。核撤销范围、同笔合法行及回滚后空档。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C03 分区键遗漏导致定义拒绝

P1 · P15 · U34 · CONTROL

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
p INT NOT NULL, PRIMARY KEY(id,p), UNIQUE KEY ua(a,p), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC PARTITION BY RANGE(p) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN (20), PARTITION pm VALUES LESS THAN MAXVALUE);
INSERT INTO t(p,id,a,b,v,s) VALUES(1,1,10,100,11,'alpha'),(2,2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD UNIQUE KEY ub(b);
```

**时序**

1. 等 A 返回后再操作。在本地分区唯一键模型下核错误 1503。支持独立全局唯一键的产品按已确认策略分支。
2. 会话 B · ``SHOW INDEX FROM t``
3. 会话 B · ``START TRANSACTION``
4. 会话 B · ``INSERT INTO t(p,id,a,b,v,s) VALUES(12,3,30,100,33,'probe')``
5. 会话 B · ``ROLLBACK``

**独立会话读回**

```sql
SELECT id,p,a,b,v,s FROM t ORDER BY id,p;
SELECT PARTITION_NAME,SUBPARTITION_NAME FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY PARTITION_ORDINAL_POSITION,SUBPARTITION_ORDINAL_POSITION;
SHOW CREATE TABLE t;
```

本地模型拒绝缺少 p 的唯一键，ub 不存在，探针写入可行且已撤销。若确有全局唯一键并发布，跨 p 重复 b 应被它拒绝。两种路径均只保留种子两行，定义拒绝不计并发命中。

**判定前必查**　核不含分区列的唯一键被拒，ub 不得残留。比对每个分区的 (id,p)、(a,p) 与 ib 的键归属。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C04 RANGE 拆分边界与旧键冲突

P1 · P02 · U34 U03 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
p INT NOT NULL, PRIMARY KEY(id,p), UNIQUE KEY ua(a,p), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC PARTITION BY RANGE(p) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN (20), PARTITION pm VALUES LESS THAN MAXVALUE);
INSERT INTO t(p,id,a,b,v,s) VALUES(1,1,10,100,11,'alpha'),(2,2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t REORGANIZE PARTITION p0 INTO (PARTITION pa VALUES LESS THAN (2),PARTITION pb VALUES LESS THAN (10));
```

**时序**

1. 仅在支持并发写的路径执行。若只允许阻塞写，以独立初态重放默认 DDL，先记录写入等待，再释放 A，待 A 完成才放行写入。此轮仅为阻塞对照。
2. 会话 B · ``INSERT INTO t(p,id,a,b,v,s) VALUES(2,3,20,300,33,'dup')``
3. 应命中旧键 ua(20,2)，主键 (3,2) 原本不存在。
4. 会话 C · ``INSERT INTO t(p,id,a,b,v,s) VALUES(3,4,20,400,44,'marker')``

**独立会话读回**

```sql
SELECT id,p,a,b,v,s FROM t ORDER BY id,p;
SELECT PARTITION_NAME,SUBPARTITION_NAME FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY PARTITION_ORDINAL_POSITION,SUBPARTITION_ORDINAL_POSITION;
SELECT id,p FROM t PARTITION(pa) ORDER BY id;
SELECT id,p FROM t PARTITION(pb) ORDER BY id;
SHOW CREATE TABLE t;
```

默认拆分成功后 pa 只含 (1,1)，pb 为 (2,2)、(4,3)。旧 ua 仍有效，id=3 不存在。p=2 位于新分区下界。若显式指定在线算法被拒，保留原分区 p0、p1、pm，跳过 pa、pb 查询并另开默认路径对照。

**判定前必查**　按 (id,p) 保留完整行，按 (a,p) 及生效的 (b,p) 查归属。各分区行合并后与全表对照。交换时两表分别和合并都要核。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C05 复合分区拆分及子分区路由与旧键冲突

P1 · P08 · U34 U03 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
p INT NOT NULL, PRIMARY KEY(id,p), UNIQUE KEY ua(a,p), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC PARTITION BY RANGE(p) SUBPARTITION BY HASH(p) SUBPARTITIONS 2 (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN (20), PARTITION pm VALUES LESS THAN MAXVALUE);
INSERT INTO t(p,id,a,b,v,s) VALUES(1,1,10,100,11,'alpha'),(2,2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t REORGANIZE PARTITION p0 INTO (PARTITION pa VALUES LESS THAN (2),PARTITION pb VALUES LESS THAN (10));
```

**时序**

1. 仅在支持并发写的路径执行。若只允许阻塞写，以独立初态重放默认 DDL，先记录写入等待，再释放 A，待 A 完成才放行写入。此轮仅为阻塞对照。
2. 会话 B · ``INSERT INTO t(p,id,a,b,v,s) VALUES(2,3,20,300,33,'dup')``
3. 应命中旧键 ua(20,2)，主键 (3,2) 原本不存在。
4. 会话 C · ``INSERT INTO t(p,id,a,b,v,s) VALUES(3,4,20,400,44,'marker')``

**独立会话读回**

```sql
SELECT id,p,a,b,v,s FROM t ORDER BY id,p;
SELECT PARTITION_NAME,SUBPARTITION_NAME FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY PARTITION_ORDINAL_POSITION,SUBPARTITION_ORDINAL_POSITION;
SELECT id,p FROM t PARTITION(pa) ORDER BY id;
SELECT id,p FROM t PARTITION(pb) ORDER BY id;
SHOW CREATE TABLE t;
```

默认拆分成功后 pa 只含 (1,1)，pb 为 (2,2)、(4,3)。旧 ua 仍有效，id=3 不存在。核新分区各有两个子分区，按 HASH(p) 复查两行分属不同余数。若显式指定在线算法被拒，保留原分区 p0、p1、pm，跳过 pa、pb 查询并另开默认路径对照。

**判定前必查**　按 (id,p) 保留完整行，按 (a,p) 及生效的 (b,p) 查归属。各分区行合并后与全表对照。交换时两表分别和合并都要核。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C06 HASH 扩容期间目标分区唯一键命中

P1 · P05 · U34 U09 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
p INT NOT NULL, PRIMARY KEY(id,p), UNIQUE KEY ua(a,p), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC PARTITION BY HASH(p) PARTITIONS 4;
INSERT INTO t(p,id,a,b,v,s) VALUES(1,1,10,100,11,'alpha'),(2,2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD PARTITION PARTITIONS 2;
```

**时序**

1. 仅在支持并发写的路径执行。若只允许阻塞写，以独立初态重放默认 DDL，先记录写入等待，再释放 A，待 A 完成才放行写入。此轮仅为阻塞对照。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``INSERT INTO t(p,id,a,b,v,s) VALUES(5,3,10,300,33,'hash')``
4. 会话 B · ``SAVEPOINT sp``
5. 会话 B · ``UPDATE t SET p=1 WHERE id=3 AND p=5``
6. 预期旧键 (10,1) 拒绝更新。
7. 会话 B · ``ROLLBACK TO SAVEPOINT sp``
8. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,p,a,b,v,s FROM t ORDER BY id,p;
SELECT PARTITION_NAME,SUBPARTITION_NAME FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY PARTITION_ORDINAL_POSITION,SUBPARTITION_ORDINAL_POSITION;
SELECT id,p FROM t PARTITION(p5) ORDER BY id;
SHOW CREATE TABLE t;
```

扩容成功后共六个分区，p=5 的 id=3 只在 p5，p=1 的 id=1 仍在 p1，id=2 保持不变。若拒绝显式算法，跳过 p5 查询，核原四个分区未变，再做默认算法对照。

**判定前必查**　按 (id,p) 保留完整行，按 (a,p) 及生效的 (b,p) 查归属。各分区行合并后与全表对照。交换时两表分别和合并都要核。核撤销范围、同笔合法行及回滚后空档。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C07 分区交换校验时同键由拒绝转可写

P1 · P12 · U17 U34 · PUBLISH

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
p INT NOT NULL, PRIMARY KEY(id,p), UNIQUE KEY ua(a,p), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC PARTITION BY RANGE(p) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN (20), PARTITION pm VALUES LESS THAN MAXVALUE);
INSERT INTO t(p,id,a,b,v,s) VALUES(1,1,10,100,11,'alpha'),(2,2,20,200,22,'bravo');
CREATE TABLE swap_t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
p INT NOT NULL, PRIMARY KEY(id,p), UNIQUE KEY ua(a,p), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO swap_t(p,id,a,b,v,s) VALUES(3,3,30,300,33,'charlie');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t EXCHANGE PARTITION p0 WITH TABLE swap_t WITH VALIDATION;
```

**时序**

1. 两侧初态均满足分区范围。B 在交换切换点异步提交以下自动提交语句。若排队，记录等待后立即放行 A，再等 B。无法定位切换点时改为前后顺序对照。
2. 会话 B · ``INSERT INTO t(p,id,a,b,v,s) VALUES(1,4,10,400,44,'race')``
3. 在 B 和 A 均返回且交换成功后，C 写入与原 swap_t 冲突的探针。
4. 会话 C · ``INSERT INTO t(p,id,a,b,v,s) VALUES(3,5,30,500,55,'oldswap')``

**独立会话读回**

```sql
SELECT id,p,a,b,v,s FROM t ORDER BY id,p;
SELECT id,p,a,b FROM swap_t ORDER BY id,p;
SELECT id,p FROM t PARTITION(p0) ORDER BY id;
SHOW CREATE TABLE t;
```

交换成功时 swap_t 仅余 id=1、2，t 有 id=3。B 在交换前生效则冲突拒绝，交换后生效则允许 id=4 且只出现在 t。C 必须被 ua(30,3) 拒绝。交换不成立时保留原对象核查，不能按切换成功判定。

**判定前必查**　按 (id,p) 保留完整行，按 (a,p) 及生效的 (b,p) 查归属。各分区行合并后与全表对照。交换时两表分别和合并都要核。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。另对账 swap_t。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C08 分区交换免校验时同键由拒绝转可写

P1 · P13 · U17 U34 · PUBLISH

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
p INT NOT NULL, PRIMARY KEY(id,p), UNIQUE KEY ua(a,p), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC PARTITION BY RANGE(p) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN (20), PARTITION pm VALUES LESS THAN MAXVALUE);
INSERT INTO t(p,id,a,b,v,s) VALUES(1,1,10,100,11,'alpha'),(2,2,20,200,22,'bravo');
CREATE TABLE swap_t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
p INT NOT NULL, PRIMARY KEY(id,p), UNIQUE KEY ua(a,p), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO swap_t(p,id,a,b,v,s) VALUES(3,3,30,300,33,'charlie');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t EXCHANGE PARTITION p0 WITH TABLE swap_t WITHOUT VALIDATION;
```

**时序**

1. 两侧初态均满足分区范围。B 在交换切换点异步提交以下自动提交语句。若排队，记录等待后立即放行 A，再等 B。无法定位切换点时改为前后顺序对照。
2. 会话 B · ``INSERT INTO t(p,id,a,b,v,s) VALUES(1,4,10,400,44,'race')``
3. 在 B 和 A 均返回且交换成功后，C 写入与原 swap_t 冲突的探针。
4. 会话 C · ``INSERT INTO t(p,id,a,b,v,s) VALUES(3,5,30,500,55,'oldswap')``

**独立会话读回**

```sql
SELECT id,p,a,b,v,s FROM t ORDER BY id,p;
SELECT id,p,a,b FROM swap_t ORDER BY id,p;
SELECT id,p FROM t PARTITION(p0) ORDER BY id;
SHOW CREATE TABLE t;
```

交换成功时 swap_t 仅余 id=1、2，t 有 id=3。B 在交换前生效则冲突拒绝，交换后生效则允许 id=4 且只出现在 t。C 必须被 ua(30,3) 拒绝。交换不成立时保留原对象核查，不能按切换成功判定。

**判定前必查**　按 (id,p) 保留完整行，按 (a,p) 及生效的 (b,p) 查归属。各分区行合并后与全表对照。交换时两表分别和合并都要核。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。另对账 swap_t。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C09 RC 双会话写相同新键，B 提交另一方回滚

P0 · K01 · U15 U38 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD UNIQUE KEY ub(b);
```

**时序**

1. 会话 B · ``SET TRANSACTION ISOLATION LEVEL READ COMMITTED``
2. 会话 C · ``SET TRANSACTION ISOLATION LEVEL READ COMMITTED``
3. 会话 B · ``START TRANSACTION``
4. 会话 C · ``START TRANSACTION``
5. 会话 B · ``SELECT id FROM t WHERE b=300``
6. 会话 C · ``SELECT id FROM t WHERE b=300``
7. 两侧都应为空。先发 B 的 INSERT，再发另一侧，均未结束事务。按会话执行下面两条，不依赖其文本排列顺序。等待者挂起时允许先推进持有者。
8. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,33,'writerB')``
9. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(4,40,300,44,'writerC')``
10. 第二侧异步发出后先提交持有者，再等第二侧语句结束，记录提前拦截、排队或写入成功。
11. 会话 B · ``COMMIT``
12. 会话 C · ``SELECT id FROM t WHERE b=300 ORDER BY id``
13. 如两侧都接受写入且事务仍在，普通读应包含本事务写入。RC 可读到已提交的另一侧，RR 保留初始快照。
14. 会话 C · ``ROLLBACK``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1 ORDER BY b;
SELECT id FROM t WHERE b=300 ORDER BY id;
SHOW CREATE TABLE t;
```

首写会话成功提交、另一侧回滚后，仅有 id=1、2、3。b=300 唯一归属 id=3。若两侧都写入后再回滚一方，应按最终态契约验收，提前拒绝另一侧须单列。用新会话读取终态，不用事务旧快照判断数据缺失。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C10 RR 双会话写相同新键，C 提交另一方回滚

P0 · K01 · U15 U38 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD UNIQUE KEY ub(b);
```

**时序**

1. 会话 B · ``SET TRANSACTION ISOLATION LEVEL REPEATABLE READ``
2. 会话 C · ``SET TRANSACTION ISOLATION LEVEL REPEATABLE READ``
3. 会话 B · ``START TRANSACTION``
4. 会话 C · ``START TRANSACTION``
5. 会话 B · ``SELECT id FROM t WHERE b=300``
6. 会话 C · ``SELECT id FROM t WHERE b=300``
7. 两侧都应为空。先发 C 的 INSERT，再发另一侧，均未结束事务。按会话执行下面两条，不依赖其文本排列顺序。等待者挂起时允许先推进持有者。
8. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(4,40,300,44,'writerC')``
9. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,33,'writerB')``
10. 第二侧异步发出后先提交持有者，再等第二侧语句结束，记录提前拦截、排队或写入成功。
11. 会话 C · ``COMMIT``
12. 会话 B · ``SELECT id FROM t WHERE b=300 ORDER BY id``
13. 如两侧都接受写入且事务仍在，普通读应包含本事务写入。RC 可读到已提交的另一侧，RR 保留初始快照。
14. 会话 B · ``ROLLBACK``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1 ORDER BY b;
SELECT id FROM t WHERE b=300 ORDER BY id;
SHOW CREATE TABLE t;
```

首写会话成功提交、另一侧回滚后，仅有 id=1、2、4。b=300 唯一归属 id=4。若两侧都写入后再回滚一方，应按最终态契约验收，提前拒绝另一侧须单列。用新会话读取终态，不用事务旧快照判断数据缺失。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C11 RC 双会话写相同新键，C 提交另一方回滚

P0 · K01 · U15 U38 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD UNIQUE KEY ub(b);
```

**时序**

1. 会话 B · ``SET TRANSACTION ISOLATION LEVEL READ COMMITTED``
2. 会话 C · ``SET TRANSACTION ISOLATION LEVEL READ COMMITTED``
3. 会话 B · ``START TRANSACTION``
4. 会话 C · ``START TRANSACTION``
5. 会话 B · ``SELECT id FROM t WHERE b=300``
6. 会话 C · ``SELECT id FROM t WHERE b=300``
7. 两侧都应为空。先发 C 的 INSERT，再发另一侧，均未结束事务。按会话执行下面两条，不依赖其文本排列顺序。等待者挂起时允许先推进持有者。
8. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(4,40,300,44,'writerC')``
9. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,33,'writerB')``
10. 第二侧异步发出后先提交持有者，再等第二侧语句结束，记录提前拦截、排队或写入成功。
11. 会话 C · ``COMMIT``
12. 会话 B · ``SELECT id FROM t WHERE b=300 ORDER BY id``
13. 如两侧都接受写入且事务仍在，普通读应包含本事务写入。RC 可读到已提交的另一侧，RR 保留初始快照。
14. 会话 B · ``ROLLBACK``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1 ORDER BY b;
SELECT id FROM t WHERE b=300 ORDER BY id;
SHOW CREATE TABLE t;
```

首写会话成功提交、另一侧回滚后，仅有 id=1、2、4。b=300 唯一归属 id=4。若两侧都写入后再回滚一方，应按最终态契约验收，提前拒绝另一侧须单列。用新会话读取终态，不用事务旧快照判断数据缺失。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C12 RR 双会话写相同新键，B 提交另一方回滚

P0 · K01 · U15 U38 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD UNIQUE KEY ub(b);
```

**时序**

1. 会话 B · ``SET TRANSACTION ISOLATION LEVEL REPEATABLE READ``
2. 会话 C · ``SET TRANSACTION ISOLATION LEVEL REPEATABLE READ``
3. 会话 B · ``START TRANSACTION``
4. 会话 C · ``START TRANSACTION``
5. 会话 B · ``SELECT id FROM t WHERE b=300``
6. 会话 C · ``SELECT id FROM t WHERE b=300``
7. 两侧都应为空。先发 B 的 INSERT，再发另一侧，均未结束事务。按会话执行下面两条，不依赖其文本排列顺序。等待者挂起时允许先推进持有者。
8. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,33,'writerB')``
9. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(4,40,300,44,'writerC')``
10. 第二侧异步发出后先提交持有者，再等第二侧语句结束，记录提前拦截、排队或写入成功。
11. 会话 B · ``COMMIT``
12. 会话 C · ``SELECT id FROM t WHERE b=300 ORDER BY id``
13. 如两侧都接受写入且事务仍在，普通读应包含本事务写入。RC 可读到已提交的另一侧，RR 保留初始快照。
14. 会话 C · ``ROLLBACK``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1 ORDER BY b;
SELECT id FROM t WHERE b=300 ORDER BY id;
SHOW CREATE TABLE t;
```

首写会话成功提交、另一侧回滚后，仅有 id=1、2、3。b=300 唯一归属 id=3。若两侧都写入后再回滚一方，应按最终态契约验收，提前拒绝另一侧须单列。用新会话读取终态，不用事务旧快照判断数据缺失。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C13 发布边界同时发出重复写与正常写

P0 · K01 · U17 U13 · PUBLISH

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD UNIQUE KEY ub(b);
```

**时序**

1. B、C 在同一屏障后分别自动提交，以下两条均异步。发出后立即释放 A，不等待 B 或 C 先返回。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'dup')``
3. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``
4. 对齐请求、返回和真实提交时点。若 B 已提交而 A 按契约等待清理，在超时前记录等待并用 C 修正，核影响一行。其余路径跳过下一步。
5. 会话 C · ``UPDATE t SET b=300 WHERE id=3 AND b=100``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1 ORDER BY b;
SHOW INDEX FROM t;
SHOW CREATE TABLE t;
```

C 成功则 id=9 恰有一行。若先发布，B 必须冲突失败。若 B 先提交，A 仅能在重复解除后发布，或按约定退出且保留已提交行。未修正的两行 b=100 与有效 ub 绝不能共存。排队写须单列。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C14 预置事务占有元数据锁后 COMMIT

P1 · R01 · U37 U03 · WAIT

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t FORCE;
```

**时序**

1. 覆盖默认顺序。暂不启动 A，先由 B 执行到下一处说明。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``UPDATE t SET v=111 WHERE id=1``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'dup')``
5. 确认旧键 ua 拒绝 INSERT 且事务仍在。现在启动 A，观察实际等待阶段。若有支持的跟踪接口，核持有者 B 和等待者 A。观察最多 2 秒后解除 B 的事务。
6. 会话 B · ``COMMIT``
7. 等待 A 结束后，以 C 验证可以继续写入。
8. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT id,a,b FROM t FORCE INDEX(ua) WHERE a IN (10,20,30,40,90) ORDER BY id;
SHOW CREATE TABLE t;
```

初始锁等待与回放冲突分开记。锁释放后重建应可完成。id=1 的 v 为 111。id=2 不变，id=3 不存在，id=9 仅一行，原 ua 有效。未确认等待阶段时不能计该时序通过。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C15 预置事务占有元数据锁后 ROLLBACK

P1 · R01 · U37 U03 · WAIT

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t FORCE;
```

**时序**

1. 覆盖默认顺序。暂不启动 A，先由 B 执行到下一处说明。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``UPDATE t SET v=111 WHERE id=1``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'dup')``
5. 确认旧键 ua 拒绝 INSERT 且事务仍在。现在启动 A，观察实际等待阶段。若有支持的跟踪接口，核持有者 B 和等待者 A。观察最多 2 秒后解除 B 的事务。
6. 会话 B · ``ROLLBACK``
7. 等待 A 结束后，以 C 验证可以继续写入。
8. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT id,a,b FROM t FORCE INDEX(ua) WHERE a IN (10,20,30,40,90) ORDER BY id;
SHOW CREATE TABLE t;
```

初始锁等待与回放冲突分开记。锁释放后重建应可完成。id=1 的 v 仍为 11。id=2 不变，id=3 不存在，id=9 仅一行，原 ua 有效。未确认等待阶段时不能计该时序通过。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C16 热点旧键反复冲突与独立合法写

P1 · R01 · U39 U03 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t FORCE;
```

**时序**

1. 以下三对写入各执行一次。每对同时发出并等待两侧返回后再发下一对，总速率不超过每秒 4 条。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(31,10,300,33,'dup1')``
3. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(41,41,401,44,'ok1')``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(32,10,300,33,'dup2')``
5. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(42,42,402,44,'ok2')``
6. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(33,10,300,33,'dup3')``
7. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(43,43,403,44,'ok3')``
8. 冲突停止后恢复 A，核进度和等待链是否收敛。若阶段过短，只记录实际命中次数。

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT a,COUNT(*) FROM t GROUP BY a HAVING COUNT(*)>1;
SHOW CREATE TABLE t;
```

三次 ua(10) 冲突不应中断重建。合法提交均成功时精确保留 id=1、2、41、42、43，每个标记各一行，热点键所有者始终是 id=1。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C17 两个回放批次边缘，重复值转移与标记保留

P0 · K01 · U40 U12 U39 · APPLY

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD UNIQUE KEY ub(b);
```

**时序**

1. 在进入回放时暂停消费，允许增量写入。使用可观察批次边界控制放行，不能把事务边界当成回放批次。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(8,80,800,88,'before')``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'edge')``
4. 确认重复行已提交并为批尾，再发下批首条修正。若已提前拒绝，跳过修正并记拦截。第二轮换独立初态，使前标记在上一批末、重复行为下一批首，再发修正。
5. 会话 C · ``UPDATE t SET b=300 WHERE id=3 AND b=100``
6. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'after')``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1 ORDER BY b;
SELECT id,b FROM t WHERE id IN (3,8,9) ORDER BY id;
SHOW CREATE TABLE t;
```

两次均核提交顺序。成功修正时应影响一行，id=3 对应 300，id=8、9 各一次，旧 id=1 仍为 100。按最终态契约检查 ub 发布。若无法证明批首尾，只计跨事务对照。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C18 DROP 空分区与保留分区冲突

P1 · P01 · U34 U03 · PUBLISH

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
p INT NOT NULL, PRIMARY KEY(id,p), UNIQUE KEY ua(a,p), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC PARTITION BY RANGE(p) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN (20));
INSERT INTO t(p,id,a,b,v,s) VALUES(1,1,10,100,11,'alpha'),(2,2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t DROP PARTITION p1;
```

**时序**

1. 仅在本例可丢弃表确认 p1 为空后启动 A。
2. 会话 B · ``INSERT INTO t(p,id,a,b,v,s) VALUES(1,3,10,300,33,'old')``

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SELECT id,p,a FROM t ORDER BY id;
SELECT PARTITION_NAME FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY PARTITION_NAME;
```

p0 的 1、2 均保留，3 因旧键被拒。p1 已移除。若无并发窗口，记录顺序对照。

**判定前必查**　先证 p1 为空，变更后 p1 本身应消失。按提交账本核 p0 原行、标记和各键。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C19 TRUNCATE 空分区与保留分区冲突

P1 · P01 · U34 U03 · PUBLISH

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
p INT NOT NULL, PRIMARY KEY(id,p), UNIQUE KEY ua(a,p), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC PARTITION BY RANGE(p) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN (20));
INSERT INTO t(p,id,a,b,v,s) VALUES(1,1,10,100,11,'alpha'),(2,2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t TRUNCATE PARTITION p1;
```

**时序**

1. 仅在本例可丢弃表确认 p1 为空后启动 A。
2. 会话 B · ``INSERT INTO t(p,id,a,b,v,s) VALUES(1,3,10,300,33,'old')``

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SELECT id,p,a FROM t ORDER BY id;
SELECT PARTITION_NAME FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY PARTITION_NAME;
```

p0 的 1、2 均保留，3 因旧键被拒。p1 仍存在且为空。若无并发窗口，记录顺序对照。

**判定前必查**　先证 p1 为空，变更后 p1 本身应保留且为空。按提交账本核 p0 原行、标记和各键。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C20 跨区 UPDATE 真正撞目标分区的旧唯一键

P1 · P14 · U34 U09 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
p INT NOT NULL, PRIMARY KEY(id,p), UNIQUE KEY ua(a,p), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC PARTITION BY RANGE(p) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN (20), PARTITION pm VALUES LESS THAN MAXVALUE);
INSERT INTO t(p,id,a,b,v,s) VALUES(1,1,10,100,11,'alpha'),(2,2,20,200,22,'bravo');
INSERT INTO t(p,id,a,b,v,s) VALUES(12,3,10,300,33,'other');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD UNIQUE KEY ub(b,p);
```

**时序**

1. 会话 B · ``START TRANSACTION``
2. 会话 B · ``SAVEPOINT sp``
3. 会话 B · ``UPDATE t SET p=12 WHERE id=1 AND p=1``
4. 会话 B · ``ROLLBACK TO SAVEPOINT sp``
5. 会话 B · ``UPDATE t SET p=13 WHERE id=1 AND p=1``
6. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SELECT id,p,a,b FROM t ORDER BY id;
SELECT id FROM t PARTITION(p1) ORDER BY id;
```

向 p=12 迁移撞 ua(10,12)。改向 13 成功。最终 (id,p) 为 (1,13)、(2,2)、(3,12)，p1 仅 1、3。

**判定前必查**　按 (id,p) 保留完整行，按 (a,p) 及生效的 (b,p) 查归属。各分区行合并后与全表对照。交换时两表分别和合并都要核。核撤销范围、同笔合法行及回滚后空档。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## C21 交换前存在越界行的校验拒绝

P1 · P12 · U34 U17 · CONTROL

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
p INT NOT NULL, PRIMARY KEY(id,p), UNIQUE KEY ua(a,p), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC PARTITION BY RANGE(p) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN (20), PARTITION pm VALUES LESS THAN MAXVALUE);
INSERT INTO t(p,id,a,b,v,s) VALUES(1,1,10,100,11,'alpha'),(2,2,20,200,22,'bravo');
CREATE TABLE swap_t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
p INT NOT NULL, PRIMARY KEY(id,p), UNIQUE KEY ua(a,p), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO swap_t(p,id,a,b,v,s) VALUES(3,3,30,300,33,'charlie');
UPDATE swap_t SET p=12 WHERE id=3;
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t EXCHANGE PARTITION p0 WITH TABLE swap_t WITH VALIDATION;
```

**时序**

1. 等待校验返回。

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SELECT id,p FROM t ORDER BY id;
SELECT id,p FROM swap_t;
```

要求 WITH VALIDATION 拒绝越界交换。原表保留 (1,1)、(2,2)，swap_t 仍为 (3,12)。

**判定前必查**　按 (id,p) 保留完整行，按 (a,p) 及生效的 (b,p) 查归属。各分区行合并后与全表对照。交换时两表分别和合并都要核。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。另对账 swap_t。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。
