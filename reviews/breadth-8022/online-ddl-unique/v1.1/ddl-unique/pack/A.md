# A 组专项步骤

先读 PLAN.md 的调度和停止条件。步骤中的 A、B、C 为数据库连接。# 行为调度指令，优先于默认时序。每例重新建独立初态。

## A01 旧键、新键和多键分别命中不同记录

P0 · K01 · U05 U19 · SCAN

**初态**

```sql
CREATE TABLE t (id INT NOT NULL,a INT NOT NULL,b INT NOT NULL,v INT NULL,s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,PRIMARY KEY(id),UNIQUE KEY ua(a),KEY ib(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
ALTER TABLE t ADD UNIQUE KEY uv(v);
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD UNIQUE KEY ub(b);
```

**时序**

1. B 使用自动提交逐条执行，记录各错误键名。首三条预期旧键冲突，逐条处理错误并继续。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(4,10,400,44,'old')``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(5,10,500,22,'two-old')``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(6,10,200,66,'old-new')``
5. 会话 B · ``START TRANSACTION``
6. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'delta')``
7. 会话 B · ``ROLLBACK``
8. 若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT b,id FROM t WHERE b IN (100,200,300,400) ORDER BY b,id;
```

前两条分别撞 ua 和 ua/uv，第三条同时撞 id=1 的 ua 和 id=2 的新 b。三条均不得入表，不强定多冲突的报错顺序。末条只撞 b，若准入则回滚。最终旧键 a 和 v 归属不变，只有种子两行。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。 原结构索引 PRIMARY ua ib uv，生效后索引 PRIMARY ua ib uv ub。 生效后分别制造单键冲突 ua uv ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A02 同一事务插入再删除新键重复行

P0 · K01 · U06 · SCAN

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

1. 若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'delta')``
4. 会话 B · ``DELETE FROM t WHERE id=3``
5. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT b,id FROM t WHERE b IN (100,200,300,400) ORDER BY b,id;
```

两次影响行数各 1，提交后只有种子两行，b=100 仍对应 id=1。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　未填充时只余原两行，含 v、s。ua 的 30、ib 和 ub 中的 (100,3) 均不存在，100 只归 1。另验改键失败不改值、删除后可复用。核撤销范围、同笔合法行及回滚后空档。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A03 由独立建索引入口触发同一事务改键

P0 · K02 · U07 U26 · SCAN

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
CREATE UNIQUE INDEX ub ON t(b);
```

**时序**

1. 若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'delta')``
4. 会话 B · ``UPDATE t SET b=300 WHERE id=3``
5. 会话 B · ``UPDATE t SET b=100 WHERE id=3``
6. 会话 B · ``UPDATE t SET b=300 WHERE id=3``
7. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT b,id FROM t WHERE b IN (100,200,300,400) ORDER BY b,id;
```

id=3 只在 b=300 下出现一次，b=100 仍对应 1。检查中途往返未产生多余索引项。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。核撤销范围、同笔合法行及回滚后空档。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A04 冲突与无关更新同笔回滚

P0 · K18 · U08 · SCAN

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
ALTER TABLE t DROP PRIMARY KEY, ADD PRIMARY KEY(b);
```

**时序**

1. 若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``UPDATE t SET s='undo' WHERE id=2``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'delta')``
5. 会话 B · ``ROLLBACK``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT b,id FROM t WHERE b IN (100,200,300,400) ORDER BY b,id;
```

id=2 的 s 仍为 bravo，id=3 不存在。换主键成功时 PRIMARY 仅含 b，ua 保留。回滚产生的键不得成为阻塞源。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　新主键为 b，保留 id 业务归属，核旧 id 的复用规则。核撤销范围、同笔合法行及回滚后空档。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 PRIMARY ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A05 保存点局部撤销后再写，保留旧主键唯一性

P0 · K20 · U09 · SCAN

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
ALTER TABLE t DROP PRIMARY KEY, ADD PRIMARY KEY(b), ADD UNIQUE KEY uid(id);
```

**时序**

1. 若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``UPDATE t SET s='before' WHERE id=1``
4. 会话 B · ``SAVEPOINT sp``
5. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'delta')``
6. 会话 B · ``ROLLBACK TO SAVEPOINT sp``
7. 会话 B · ``UPDATE t SET s='after' WHERE id=2``
8. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT b,id FROM t WHERE b IN (100,200,300,400) ORDER BY b,id;
```

最终 id=1、2 的 s 分别为 before、after，id=3 不存在。成功时 PRIMARY(b)、uid(id)、ua(a) 都在。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　以 b 为主键，同时逐行核 uid(id) 保留的唯一性。核撤销范围、同笔合法行及回滚后空档。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib uid。 生效后分别制造单键冲突 PRIMARY ua uid。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A06 跨事务删除新行，保留原键所有者

P0 · K13 · U10 · SCAN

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
ALTER TABLE t DROP INDEX ib, ADD UNIQUE KEY ib(b);
```

**时序**

1. 会话 B · ``START TRANSACTION``
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'delta')``
3. 会话 B · ``COMMIT``
4. 若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。确认 B 已提交，C 在新事务开始前必须读到同键的 id=1、3。
5. 会话 C · ``SELECT id FROM t WHERE b=100 ORDER BY id``
6. 会话 C · ``START TRANSACTION``
7. 会话 C · ``DELETE FROM t WHERE id=3``
8. 会话 C · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT b,id FROM t WHERE b IN (100,200,300,400) ORDER BY b,id;
```

B、C 都提交后原始两行完整，b=100 仅归 id=1。成功时 ib(b) 已成为唯一索引。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　确认 ib 从普通改为唯一，同名不能代表约束生效。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua ib。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A07 同键所有者连续移交，区分旧行与新行

P0 · K01 · U11 U16 · SCAN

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

1. 会话 B · ``START TRANSACTION``
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'delta')``
3. 会话 B · ``COMMIT``
4. 若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。确认 B 已提交，C 在新事务开始前必须读到同键的 id=1、3。
5. 会话 C · ``SELECT id FROM t WHERE b=100 ORDER BY id``
6. 会话 C · ``START TRANSACTION``
7. 会话 C · ``DELETE FROM t WHERE id=1``
8. 会话 C · ``DELETE FROM t WHERE id=3``
9. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(4,40,100,44,'foxtrot')``
10. 会话 C · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT b,id FROM t WHERE b IN (100,200,300,400) ORDER BY b,id;
```

C 先删旧行，再删中间行并插入 id=4。最终只剩 id=2 和 id=4，b=100 仅指向 id=4 且 s=foxtrot。另从同初态复跑一轮，略去 C 对 id=3 的删除和 id=4 的插入，b=100 应仅指向 id=3。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A08 增量跨批次纠正新键冲突

P0 · K01 · U12 · APPLY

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

1. 会话 B · ``START TRANSACTION``
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'delta')``
3. 会话 B · ``COMMIT``
4. 若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。确认 B 已提交，C 在新事务开始前必须读到同键的 id=1、3。
5. 会话 C · ``SELECT id FROM t WHERE b=100 ORDER BY id``
6. 推进到首次提交已进入一批回放，下一批仍可接收变更的位置。记录两个批次边界。不能区分批次时只记普通跨事务对照。
7. 会话 C · ``START TRANSACTION``
8. 会话 C · ``UPDATE t SET b=300 WHERE id=3``
9. 会话 C · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT b,id FROM t WHERE b IN (100,200,300,400) ORDER BY b,id;
```

最终 b 与 id 分别为 (100,1)、(200,2)、(300,3)。核重复批次未重复落行或丢失更新。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A09 持续重复到切换，同句加列并建唯一键

P0 · K21 · U13 U18 · SCAN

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
ALTER TABLE t ADD z INT DEFAULT 0, ADD UNIQUE KEY ub(b);
```

**时序**

1. 会话 B · ``START TRANSACTION``
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'delta')``
3. 会话 B · ``COMMIT``
4. 若写入成功则保留重复，释放 A 并观察至产品规定的等待上限。不得在 A 仍等待时删除冲突来替代持续冲突验证。若写入阻塞，按限时停止并记录先后次序。

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT b,id FROM t WHERE b IN (100,200,300,400) ORDER BY b,id;
SHOW CREATE TABLE t;
SELECT * FROM t ORDER BY id;
```

未启用显式去重。若重复已提交，b=100 必须保留 id=1、3，不能发布有效 ub。若按约定 DDL 失败，z 与 ub 均不存在。若约定等待人工修复，单列等待状态，由主会话按时限收尾。若写入被拒，按拦截路径核种子行，DDL 成功后 z 默认 0 且 ub 生效，持续重复路径未命中。

**判定前必查**　z 默认值 0 与 ub 必须同时生效或同时不存在。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A10 两条新唯一键发布后再碰撞、改键、复用

P0 · K12 · U19 U20 · POST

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
ALTER TABLE t ADD UNIQUE KEY ub(b), ADD UNIQUE KEY uv(v);
```

**时序**

1. 先确认 A 成功、ub 和 uv 都已发布。B 在同一事务中逐条处理首条 INSERT 及第一次 UPDATE 的重复键错误。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,22,'reject')``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,33,'ok')``
5. 会话 B · ``UPDATE t SET b=100 WHERE id=3``
6. 会话 B · ``UPDATE t SET b=400 WHERE id=3``
7. 会话 B · ``DELETE FROM t WHERE id=3``
8. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(4,40,400,33,'reuse')``
9. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT b,id FROM t WHERE b IN (100,200,300,400) ORDER BY b,id;
SELECT id,b FROM t FORCE INDEX(ub) WHERE b IN (100,200,300,400) ORDER BY id;
SELECT id,v FROM t FORCE INDEX(uv) WHERE v IN (11,22,33) ORDER BY id;
```

第一次 INSERT 同时命中 id=1 的 ub、id=2 的 uv，首次 UPDATE 命中 ub。两条应拒绝且事务其余语句继续。两条种子不变，id=4 唯一拥有 (400,33)，不得再读到 id=3。

**判定前必查**　ub、uv 各自对照 PRIMARY，禁止只创建一把键或一行覆盖两个旧主键。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub uv。 生效后分别制造单键冲突 ua ub uv。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A11 租户键、跨租户同值及部分空键 b,v

P1 · K03 · U28 U29 · SCAN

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
ALTER TABLE t ADD UNIQUE KEY ubv(b,v);
```

**时序**

1. 将 b 视为租户，v 视为业务键。若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,11,'same')``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(4,40,300,11,'other'),(5,50,100,NULL,'n1'),(6,60,100,NULL,'n2')``
5. 会话 B · ``DELETE FROM t WHERE id=3``
6. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT b,v,COUNT(*) FROM t GROUP BY b,v ORDER BY b,v;
```

仅 id=3 与 id=1 的完整键重复。MySQL 空值语义下 id=4、5、6 都保留。两种列序的终态行相同，元数据的索引列顺序应与指定顺序一致。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　按 (b,v) 判重，对比同 b 异 v、部分 NULL。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ubv。 生效后分别制造单键冲突 ua ubv。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A12 租户键、跨租户同值及部分空键 v,b

P1 · K03 · U28 U29 · SCAN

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
ALTER TABLE t ADD UNIQUE KEY ubv(v,b);
```

**时序**

1. 将 b 视为租户，v 视为业务键。若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,11,'same')``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(4,40,300,11,'other'),(5,50,100,NULL,'n1'),(6,60,100,NULL,'n2')``
5. 会话 B · ``DELETE FROM t WHERE id=3``
6. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT b,v,COUNT(*) FROM t GROUP BY b,v ORDER BY b,v;
```

仅 id=3 与 id=1 的完整键重复。MySQL 空值语义下 id=4、5、6 都保留。两种列序的终态行相同，元数据的索引列顺序应与指定顺序一致。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　按 (v,b) 的实际列序核复合唯一性，再按 b 与 v 分别反查同租户、跨租户、NULL 和撤销行。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ubv。 生效后分别制造单键冲突 ua ubv。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A13 空串、零和 NULL 分别在唯一键下比较

P1 · K12 · U29 · SCAN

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
ALTER TABLE t ADD UNIQUE KEY us(s), ADD UNIQUE KEY uv(v);
```

**时序**

1. 在新规则生效前，第二个空串和第二个零分别造成独立冲突。若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,0,'')``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(4,40,400,NULL,'')``
5. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(5,50,500,0,'zero')``
6. 会话 B · ``UPDATE t SET s='null1' WHERE id=4``
7. 会话 B · ``UPDATE t SET v=NULL WHERE id=5``
8. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT id,v,HEX(s) FROM t WHERE id>=3 ORDER BY id;
```

最终只有 id=3 的 s 为空串、v 为零。id=4、5 的 v 都是 NULL，s 各不相同。唯一索引应分别是 us(s) 和 uv(v)。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　us(s) 和 uv(v) 分别对照空串、零和 SQL NULL，核 HEX(s) 及每个值下的主键重数。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib us uv。 生效后分别制造单键冲突 ua us uv。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A14 排序规则转换下的大小写、重音和尾空格

P1 · K22 · U30 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b), UNIQUE KEY us(s)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t MODIFY s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL;
```

**时序**

1. 本地参考构建不接受显式 INPLACE 加 LOCK=NONE，仅在目标确有并发转换路径执行。先校验目标比较规则，再分别写入。尾空格如被原唯一键拒绝，记录后继续。若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。
2. 会话 C · ``SELECT _utf8mb4'alpha' COLLATE utf8mb4_0900_ai_ci = _utf8mb4'ALPHA',_utf8mb4'alpha' COLLATE utf8mb4_0900_ai_ci = _utf8mb4'álpha',_utf8mb4'alpha' COLLATE utf8mb4_0900_ai_ci = _utf8mb4'alpha '``
3. 会话 B · ``START TRANSACTION``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,33,'ALPHA')``
5. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(4,40,400,44,'álpha')``
6. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(5,50,500,55,'alpha ')``
7. 会话 B · ``UPDATE t SET s='charlie' WHERE id=3``
8. 会话 B · ``UPDATE t SET s='delta' WHERE id=4``
9. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT id,HEX(s) FROM t ORDER BY id;
SHOW FULL COLUMNS FROM t;
```

比较列预期 1、1、0。id=3、4 修正后应分别是 charlie、delta。原 utf8mb4_bin 下尾空格若被拒绝，id=5 不得出现。若获准，HEX(s) 应以 20 结尾。核成功后的实际列排序规则与 us 所指对象。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　核目标列定义与字符权重、长度及 HEX(s)，同权重不同字节不能误覆盖原行。 原结构索引 PRIMARY ua ib us，生效后索引 PRIMARY ua ib us。 生效后分别制造单键冲突 ua us。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A15 多字节唯一前缀的第三字符边界

P1 · K06 · U31 · SCAN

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
ALTER TABLE t ADD UNIQUE KEY us(s(3));
```

**时序**

1. 若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,33,'数据库甲')``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(4,40,400,44,'数据库乙')``
5. 会话 B · ``UPDATE t SET s='数据表乙' WHERE id=4``
6. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT id,LEFT(s,3),CHAR_LENGTH(s),OCTET_LENGTH(s) FROM t WHERE id>=3 ORDER BY id;
SELECT SUB_PART FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' AND INDEX_NAME='us';
```

冲突时前 3 个字符同为数据库，修正后分别为数据库和数据表。两行均保留，索引前缀长度应为 3。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　按 LEFT(s,3) 及目标排序规则判重，核 HEX(s)、前缀长度与完整原值。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib us。 生效后分别制造单键冲突 ua us。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A16 不同基列生成同一键 VIRTUAL

P1 · K09 · U32 · SCAN

**初态**

```sql
CREATE TABLE t (id INT NOT NULL,a INT NOT NULL,b INT NOT NULL,v INT NULL,s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,PRIMARY KEY(id),UNIQUE KEY ua(a),KEY ib(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
ALTER TABLE t ADD g INT AS (ABS(v)) VIRTUAL;
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD UNIQUE KEY ug(g);
```

**时序**

1. 若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,-11,'abs')``
4. 会话 B · ``UPDATE t SET v=-33 WHERE id=3``
5. 会话 B · ``SAVEPOINT repaired``
6. 会话 B · ``UPDATE t SET v=-22 WHERE id=3``
7. 会话 B · ``ROLLBACK TO SAVEPOINT repaired``
8. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT id,v,g,ABS(v) FROM t ORDER BY id;
SHOW CREATE TABLE t;
```

id=3 先与 id=1 同为 11，再与 id=2 同为 22，局部回滚后 (v,g)=(-33,33)。三个 g 应为 11、22、33。核两种存储形式的列定义、索引值和直接 ABS 结果。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　分别按基列重算 ABS(v) 与 g。更新前后两端与 NULL 桶均逐主键核对。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ug。 生效后分别制造单键冲突 ua ug。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A17 不同基列生成同一键 STORED

P1 · K09 · U32 · SCAN

**初态**

```sql
CREATE TABLE t (id INT NOT NULL,a INT NOT NULL,b INT NOT NULL,v INT NULL,s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,PRIMARY KEY(id),UNIQUE KEY ua(a),KEY ib(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
ALTER TABLE t ADD g INT AS (ABS(v)) STORED;
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD UNIQUE KEY ug(g);
```

**时序**

1. 若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,-11,'abs')``
4. 会话 B · ``UPDATE t SET v=-33 WHERE id=3``
5. 会话 B · ``SAVEPOINT repaired``
6. 会话 B · ``UPDATE t SET v=-22 WHERE id=3``
7. 会话 B · ``ROLLBACK TO SAVEPOINT repaired``
8. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT id,v,g,ABS(v) FROM t ORDER BY id;
SHOW CREATE TABLE t;
```

id=3 先与 id=1 同为 11，再与 id=2 同为 22，局部回滚后 (v,g)=(-33,33)。三个 g 应为 11、22、33。核两种存储形式的列定义、索引值和直接 ABS 结果。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　分别按基列重算 ABS(v) 与 g。更新前后两端与 NULL 桶均逐主键核对。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ug。 生效后分别制造单键冲突 ua ug。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A18 整数转 FLOAT 后相邻键折叠

P1 · K24 · U33 · SCAN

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
ALTER TABLE t MODIFY a FLOAT NOT NULL;
```

**时序**

1. 本地参考构建不接受显式 INPLACE 加 LOCK=NONE。只在支持并发转换时注入。先验证目标转换结果，再写入，逐步保留诊断。无窗口则记未命中。
2. 会话 C · ``SELECT CAST(16777216 AS FLOAT)=CAST(16777217 AS FLOAT)``
3. 会话 B · ``START TRANSACTION``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,16777216,300,33,'exact')``
5. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(4,16777217,400,44,'rounded')``
6. 会话 B · ``UPDATE t SET a=16777218 WHERE id=4``
7. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
SELECT id,CAST(a AS SIGNED) FROM t WHERE id>=3 ORDER BY id;
SHOW CREATE TABLE t;
```

单精度对照应为 1。旧整数键不同，转换后中间值重合，修正后两个 a 分别为 16777216、16777218。核转换警告与重复键错误来源。若目标写入被提前拦截或阻塞到窗口外，停止依赖该写入的步骤，回滚未提交事务并解除暂停。另记拦截或阻塞结果。本例的增量冲突未命中，不能判通过。若契约按最终提交状态校验，DDL 应完成。若按中间状态立即判冲突，单列为该策略结果。核终态索引定义和实际键归属。

**判定前必查**　比较转换前原整数、转换后精确存储值与索引命中，区分舍入和重复。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A19 JSON 提取后不同文档撞同一生成键

P1 · K09 · U32 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
ALTER TABLE t ADD g INT AS (b+1) VIRTUAL;
ALTER TABLE t DROP COLUMN g, ADD doc JSON;
UPDATE t SET doc=JSON_OBJECT('code',s,'n',id);
ALTER TABLE t ADD gx VARCHAR(12) AS (JSON_UNQUOTE(JSON_EXTRACT(doc,'$.code'))) STORED;
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD UNIQUE KEY ux(gx);
```

**时序**

1. 会话 B · ``START TRANSACTION``
2. 会话 B · ``INSERT INTO t(id,a,b,v,s,doc) VALUES(3,30,300,33,'third',JSON_OBJECT('code','alpha','n',3))``
3. 会话 B · ``UPDATE t SET doc=JSON_SET(doc,'$.code','charlie') WHERE id=3``
4. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SELECT id,gx,JSON_UNQUOTE(JSON_EXTRACT(doc,'$.code')) FROM t ORDER BY id;
```

两文档 code 均为 alpha 后修正。若获准提交，列与表达式应依次为 alpha、bravo、charlie。

**判定前必查**　分别按基列重算 JSON_UNQUOTE(JSON_EXTRACT(doc,'$.code')) 与 gx。更新前后两端与 NULL 桶均逐主键核对。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ux。 生效后分别制造单键冲突 ua ux。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A20 原生函数唯一键正负折叠

P1 · K08 · U32 · SCAN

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
ALTER TABLE t ADD UNIQUE KEY uf ((ABS(v)));
```

**时序**

1. 会话 B · ``START TRANSACTION``
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,-11,'abs')``
3. 会话 B · ``UPDATE t SET v=-33 WHERE id=3``
4. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SELECT id,v,ABS(v) FROM t ORDER BY id;
```

命中并发写后最终绝对值为 11、22、33，不能漏判 -11。对照 A16 的预建虚拟列。

**判定前必查**　基列 v 与 ABS(v) 两端核归属，正负同绝对值和 NULL 分开查。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib uf。 生效后分别制造单键冲突 ua uf。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## A21 新主键列含 NULL 与存量重复分开

P1 · K17 · U14 U18 · CONTROL

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
UPDATE t SET v=NULL WHERE id=1;
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD PRIMARY KEY(v);
```

**时序**

1. 先记录 SQL 模式。此为 NULL 边界，禁止用冲突重试掩盖独立约束错误。

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SELECT id,a,b,v,s FROM t ORDER BY id;
```

严格模式拒绝时原两行和空值保留，无新增主键。若产品允许隐式转换，须有已批准规则才可裁定。

**判定前必查**　v 有 NULL，失败后仍无显式主键。查 id=1 的 v IS NULL 和原键 ua。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。 原结构索引 ua ib，生效后索引 ua ib PRIMARY。 生效后分别制造单键冲突 ua PRIMARY。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。
