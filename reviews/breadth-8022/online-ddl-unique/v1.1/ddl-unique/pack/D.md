# D 组专项步骤

先读 PLAN.md 的调度和停止条件。步骤中的 A、B、C 为数据库连接。# 行为调度指令，优先于默认时序。每例重新建独立初态。

## D01 修复前后原缺陷原样对跑

P0 · K01 · U01 · CONTROL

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

1. 覆盖默认流程。向主会话取内网原缺陷最小复现材料，替换本例的占位初态、DDL、DML 和阶段。未提供则 BLOCKED。不要用通用 K01 代替。
2. 旧版及修复版各独立初始化，使用同一模式、参数、阶段和数据，各执行三次，逐次记录任务状态、键冲突、已提交集合和耗时。

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT id,a,b FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1;
```

至少一次旧版命中原症状，修复版三次均命中目标阶段并按契约完成。原复现若用其他表，按原表重写校验。没有旧版或原症状未复现则保留基线缺口。

**判定前必查**　替换为真实复现表及列。按旧版和修复版各自的契约推导预期，核对同键主人的前后变化。 原结构索引 按原缺陷，生效后索引 按原缺陷。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## D02 无冲突双基线

P0 · K01 · U02 · SCAN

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

1. 分两轮。第一轮跳过 B，第二轮按相同阶段提交标记。记录 DDL 正常耗时和阻塞时间。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT id,a,b FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1;
```

初始两行 (1,10,100)、(2,20,200)保持。首轮只有两行，次轮另有 (9,90,900)，无重复，ub 已生效。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## D03 存量重复与新增冲突分离

P0 · K01 · U14 U13 · CONTROL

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

1. 覆盖默认流程。A 启动前执行 B 并确认已提交。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'transient')``
3. 会话 C · ``SELECT id FROM t WHERE b=100 ORDER BY id``
4. 确认 1、3 后启动 A。若进入等待，只观察至批准时限，不再加压。与 A 组增量冲突对照。

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT id,a,b FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1;
```

存量冲突按独立契约拒绝或等待，拒绝时两条 b=100 的原始记录均在，ub 不生效。不能直接把存量拒绝判作修复失败。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## D04 等待期间仅取消本次任务

P1 · K01 · U41 · SCAN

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

1. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'transient')``
2. 只在冲突已提交且任务处于等待处理状态时，通过产品提供的任务取消接口取消本例 A。记录已确认取消或切换已完成，不取消其他任务。

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT id,a,b FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1;
```

已确认取消时 ub 未发布，保留 id=1,2,3 和原约束。若提前拦截或任务已结束，未命中等待取消。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## D05 冲突解除后恢复中取消

P1 · K01 · U41 U43 · APPLY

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

1. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'transient')``
2. 若写入成功且观察到冲突等待，继续修正，恢复回放时仅取消本任务。
3. 会话 B · ``UPDATE t SET b=300 WHERE id=3``
4. 在恢复进度与发布之间提交取消。记录任务最终唯一终态。

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT id,a,b FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1;
```

修正提交后 id=3 的 b=300 不丢失。确认取消则无 ub，若抢先完成则必须有有效 ub 并标明未命中取消窗口。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## D06 未提交重复行的会话退出

P1 · K01 · U42 U08 · SCAN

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
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'transient')``
3. 在确认写入尚未提交后，关闭本例 B 客户端连接，禁用自动重连。
4. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT id,a,b FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1;
```

初始两行 (1,10,100)、(2,20,200)与 id=9 各一份，id=3 不存在，锁释放，ub 可用。若提前拒绝，另记未命中。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。核撤销范围、同笔合法行及回滚后空档。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## D07 冲突修正、重试与重复提交

P1 · K01 · U43 U14 · CONTROL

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

1. 覆盖默认流程。启动前先制造存量冲突。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'transient')``
3. 发起 A，等明确拒绝。若为长期等待策略，按 D04 处理，不并发重复提交。
4. 会话 B · ``UPDATE t SET b=300 WHERE id=3``
5. 先确认前次已结束，再由 A 重试相同 DDL，完成后再提交一次相同请求。

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT id,a,b FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1;
```

修复后 3 行 b 为 100、200、300。仅有一个 ub。重复提交按产品返回同一任务或名称重复，禁止额外副作用。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## D08 专用副本的等待与回放恢复

P1 · K01 · U44 · SCAN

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

1. 仅在主会话书面放行的可丢弃独立实例，两轮分别选冲突等待时、解除后增量追赶时。没有恢复预案则 BLOCKED。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'transient')``
3. 仅恢复轮在重复已提交时执行下面的修正。
4. 会话 B · ``UPDATE t SET b=300 WHERE id=3``
5. 已确认目标阶段后由内网值守人员按批准预案进行受控重启，恢复后用新会话查任务和提交明细，不盲重放。

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT id,a,b FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1;
```

已确认提交集合完整，未确认的事务独立对账。等待轮若仍有重复则不能发布唯一键。恢复轮核 b=300 与任务终态一致。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。恢复或同位点追平后在独立连接重查行、定义与键归属，副本不做试写。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## D09 复制追平后的主备一致性

P1 · R01 · U45 · APPLY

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

1. 仅限配有独立测试副本和可读位点的环境。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'blocked')``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``
4. 任务结束后记录目标提交位点，等待副本追平后用新会话在两侧执行相同只读校验。超时不判断数据差异。

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT id,a,b FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1;
```

初始两行 (1,10,100)、(2,20,200)及 (9,90,900) 在两侧一致，3 不存在。结构、ua 和后续正常事务复制状态一致。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。恢复或同位点追平后在独立连接重查行、定义与键归属，副本不做试写。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。另对账 replica。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## D10 已有键失败后的正常通道

P0 · R01 · U02 U03 U39 · SCAN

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

1. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'blocked')``
2. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(4,40,400,44,'next')``

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT id,a,b FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1;
```

初始两行 (1,10,100)、(2,20,200)和 id=4、9 各一行，3 被拒。重建成功，业务会话未因前次冲突失去正常写入能力。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## D11 切换后同一请求重试

P0 · K01 · U20 U43 · POST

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

1. 先等 A 成功完成。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'transient')``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``
5. 会话 C · ``SELECT id,b FROM t WHERE b=900``

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT id,a,b FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1;
```

重复 b=100 被拒。第一次标记成功，第二次相同主键被拒。id=9 恰有一行。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## D12 连续建删与冲突交替

P2 · K01 · U48 · SCAN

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

1. 同一专库最多三轮，每轮由 A 创建 ub。首轮不写，次轮仅执行下列事务，末轮仅执行已提交重复写。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'transient')``
4. 会话 B · ``DELETE FROM t WHERE id=3``
5. 会话 B · ``COMMIT``
6. 仅末轮执行下一条。
7. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'transient')``
8. 每轮先记录终态及资源，再仅移除本轮成功建立的 ub。末轮持续冲突按批准超时策略退出，禁止无界等待。

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT id,a,b FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1;
```

首两轮无残留，第三轮按持续冲突契约。每轮对比任务、临时对象、锁、资源水位，禁止累积重复索引。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。逐批核全部已确认提交、标记行与残留，不能用吞吐量替代对账。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## D13 冲突比例和热点分布

P2 · R01 · U46 U47 U39 · SCAN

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

1. 按容量矩阵逐格重新初始化，先完成无压对照。按 PLAN.md 的确定性公式产生冲突与正常请求，在 A 结束或达到限额时停止。
2. 短事务与五条一批分开，B 处理冲突通道，C 独立提交标记，核逐笔提交和延迟。

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT id,a,b FROM t ORDER BY id;
SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1;
```

逐次提交账本与终态行、旧键和索引一致。未确认提交先对账。没有约定阈值时报告实测分位数，不能判性能通过。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。按实际提交与发布先后验快照、锁释放及非冲突通道。逐批核全部已确认提交、标记行与残留，不能用吞吐量替代对账。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## D14 客户端重试已提交合法业务写

P1 · R01 · U43 U39 · SCAN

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

1. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``
2. 确认服务端已提交后，用 C 模拟客户端未记账而重复请求。
3. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SELECT id,a,b,v,s FROM t ORDER BY id;
```

第一次写入 1 行，第二次按主键或 ua 拒绝，只有一行 9，不能因失败重试中止整表重建。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## D15 索引名称冲突与行冲突隔离

P1 · K01 · U43 U14 · CONTROL

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
ALTER TABLE t ADD INDEX ub(v);
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ADD UNIQUE KEY ub(b);
```

**时序**

1. 只做名称冲突，不改变权限。

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT id,a,b,v,s FROM t ORDER BY id;
```

同名普通索引已存在。命名错误单列，不应进入数据冲突重试。ub 仍只指向 v。

**判定前必查**　同名报错后 ub 仍是 v 上普通索引，不能只查名称。旧 ua、ib 与数据不变。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。 原结构索引 PRIMARY ua ib ub，生效后索引 PRIMARY ua ib ub。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。
