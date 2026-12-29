# B 组专项步骤

先读 PLAN.md 的调度和停止条件。步骤中的 A、B、C 为数据库连接。# 行为调度指令，优先于默认时序。每例重新建独立初态。

## B01 普通索引构建期间拒绝原唯一键冲突

P0 · R14 · U03 · SCAN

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
ALTER TABLE t ADD KEY iv(v);
```

**时序**

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'dup')``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,v FROM t FORCE INDEX(iv) WHERE v IN (11,22,33,99) ORDER BY id;
```

首句 1062 指向 ua，id=3 缺失。新索引 iv 存在，按 v 查到 (1,11),(2,22),(9,99)。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib iv。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B02 强制重建期间分别冲突主键与二级键

P0 · R01 · U04 · SCAN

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

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(1,30,300,33,'dup-id')``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'dup')``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
```

两次 1062 分别为 PRIMARY、ua。原行 id=1 的 a=10、s=alpha，id=2 的 a=20、s=bravo。其余仅 id=9。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B03 一次插入分别碰撞两个所有者

P0 · R10 · U19 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b), UNIQUE KEY uv(v)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t MODIFY v INT NOT NULL;
```

**时序**

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,22,'both')``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(4,40,400,22,'v-only')``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(uv) WHERE v IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(uv) WHERE v IS NOT NULL ORDER BY id;
SHOW CREATE TABLE t;
```

两次均 1062。首次报告键须为 ua 或 uv，与同定义无 DDL 基线对照，第二次只命中 uv。最终 (id,a,v) 为 (1,10,11),(2,20,22),(9,90,99)，v 已变为 NOT NULL。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。 原结构索引 PRIMARY ua ib uv，生效后索引 PRIMARY ua ib uv。 生效后分别制造单键冲突 ua uv。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B04 批量写入首行撞键与语句原子性

P1 · R04 · U21 · SCAN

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
ALTER TABLE t ADD z INT NOT NULL DEFAULT 7 FIRST;
```

**时序**

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(8,80,800,88,'before')``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(5,10,500,55,'dup'),(3,30,300,33,'ok3'),(4,40,400,44,'ok4')``
5. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``
6. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,z FROM t ORDER BY id;
```

多行语句 1062，id=3、4、5 全部不存在。同事务 id=8、9 提交成功。最终 id=1、2、8、9 的 z 全为 7。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。逐条核影响行、警告、跳过/替换对象与关联副作用次数。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B05 批量写入中间行撞键与语句原子性

P1 · R04 · U21 · SCAN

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
ALTER TABLE t ADD z INT NOT NULL DEFAULT 7 FIRST;
```

**时序**

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(8,80,800,88,'before')``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,33,'ok3'),(5,10,500,55,'dup'),(4,40,400,44,'ok4')``
5. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``
6. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,z FROM t ORDER BY id;
```

多行语句 1062，id=3、4、5 全部不存在。同事务 id=8、9 提交成功。最终 id=1、2、8、9 的 z 全为 7。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。逐条核影响行、警告、跳过/替换对象与关联副作用次数。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B06 批量写入末行撞键与语句原子性

P1 · R04 · U21 · SCAN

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
ALTER TABLE t ADD z INT NOT NULL DEFAULT 7 FIRST;
```

**时序**

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(8,80,800,88,'before')``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,30,300,33,'ok3'),(4,40,400,44,'ok4'),(5,10,500,55,'dup')``
5. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``
6. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,z FROM t ORDER BY id;
```

多行语句 1062，id=3、4、5 全部不存在。同事务 id=8、9 提交成功。最终 id=1、2、8、9 的 z 全为 7。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。逐条核影响行、警告、跳过/替换对象与关联副作用次数。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B07 忽略旧键重复与同批重复

P1 · R05 · U22 · SCAN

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
ALTER TABLE t ADD z INT NOT NULL DEFAULT 7 AFTER a;
```

**时序**

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 会话 B · ``INSERT IGNORE INTO t(id,a,b,v,s) VALUES(3,10,300,33,'existing'),(4,40,400,44,'winner'),(5,40,500,55,'same-batch'),(6,60,600,66,'last')``
3. 会话 B · ``SHOW WARNINGS``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,z FROM t ORDER BY id;
```

影响 2 行，记录两条 1062 警告。最终 id=1、2、4、6、9。a=40 属于 id=4，s=winner，新增 z 均为 7。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。逐条核影响行、警告、跳过/替换对象与关联副作用次数。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B08 冲突转更新非键、迁移键、再次碰撞

P0 · R08 · U23 U19 · SCAN

**初态**

```sql
CREATE TABLE t(id INT NOT NULL,a INT NOT NULL,b INT NOT NULL,v INT NULL,s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,PRIMARY KEY(id),UNIQUE KEY ua(a),KEY ib(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
ALTER TABLE t ADD UNIQUE KEY uv(v);
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t MODIFY a INT NOT NULL AFTER b;
```

**时序**

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'dup') ON DUPLICATE KEY UPDATE b=101``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'dup') ON DUPLICATE KEY UPDATE a=30``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(4,30,400,44,'next') ON DUPLICATE KEY UPDATE v=22,b=999``
5. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(uv) WHERE v IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(uv) WHERE v IS NOT NULL ORDER BY id;
SHOW CREATE TABLE t;
```

前两次依次更新 id=1 的 b、a，第三次因 uv 冲突报 1062，b=999 也不得残留。最终 (id,a,b,v) 为 (1,30,101,11),(2,20,200,22),(9,90,900,99)，列 a 已移至 b 后。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。逐条核影响行、警告、跳过/替换对象与关联副作用次数。 原结构索引 PRIMARY ua ib uv，生效后索引 PRIMARY ua ib uv。 生效后分别制造单键冲突 ua uv。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B09 REPLACE 命中两行及触发器业务副作用

P0 · R02 · U19 U24 · SCAN

**初态**

```sql
CREATE TABLE t(id INT NOT NULL,a INT NOT NULL,b INT NOT NULL,v INT NULL,s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,PRIMARY KEY(id),UNIQUE KEY ua(a),KEY ib(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
ALTER TABLE t ADD UNIQUE KEY uv(v);
CREATE TABLE trace_t(op CHAR(1),rid INT,aval INT,vval INT) ENGINE=InnoDB;
CREATE TRIGGER log_d AFTER DELETE ON t FOR EACH ROW INSERT INTO trace_t VALUES('D',OLD.id,OLD.a,OLD.v);
CREATE TRIGGER log_i AFTER INSERT ON t FOR EACH ROW INSERT INTO trace_t VALUES('I',NEW.id,NEW.a,NEW.v);
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ENGINE=InnoDB;
```

**时序**

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 会话 B · ``REPLACE INTO t(id,a,b,v,s) VALUES(3,10,300,22,'winner')``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(uv) WHERE v IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(uv) WHERE v IS NOT NULL ORDER BY id;
SELECT op,rid,aval,vval FROM trace_t ORDER BY op,rid;
```

REPLACE 影响 3 行。最终仅有 (3,10,300,22,winner) 和标记行。审计集合仅含 (D,1,10,11),(D,2,20,22),(I,3,10,22),(I,9,90,99)，各一次，不限定两次删除顺序。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　核两个被替换主键、插入主键和非冲突标记。逐项比 trace_t 的 op、rid、aval、vval 与次数，探针回滚后再查。逐条核影响行、警告、跳过/替换对象与关联副作用次数。 原结构索引 PRIMARY ua ib uv，生效后索引 PRIMARY ua ib uv。 生效后分别制造单键冲突 ua uv。另对账 trace_t。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B10 INSERT SELECT 源内重复、跨批次及目标冲突

P1 · R03 · U25 · SCAN

**初态**

```sql
CREATE TABLE t(id INT NOT NULL,a INT NOT NULL,b INT NOT NULL,v INT NULL,s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,PRIMARY KEY(id),UNIQUE KEY ua(a),KEY ib(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
CREATE TABLE src_t(id INT PRIMARY KEY,a INT,b INT,v INT,s VARCHAR(32)) ENGINE=InnoDB;
INSERT INTO src_t VALUES (3,30,300,33,'x'),(4,30,400,44,'y'),(5,50,500,55,'z'),(6,60,600,66,'w'),(7,10,700,77,'orig');
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ROW_FORMAT=COMPACT;
```

**时序**

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) SELECT id,a,b,v,s FROM src_t WHERE id IN (3,4) ORDER BY id``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) SELECT id,a,b,v,s FROM src_t WHERE id IN (3,5) ORDER BY id``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) SELECT id,a,b,v,s FROM src_t WHERE id IN (4,6) ORDER BY id``
5. 会话 B · ``INSERT INTO t(id,a,b,v,s) SELECT id,a,b,v,s FROM src_t WHERE id IN (6,7) ORDER BY id``
6. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT COUNT(*) FROM src_t;
SHOW CREATE TABLE t;
```

四批结果依次为源内 1062、成功写入 3 和 5、与前批 3 冲突 1062、与原行 1 冲突 1062。最终 id=1、2、3、5、9，失败批次的 id=6 不得留下，源表仍有 5 行，表行格式为 COMPACT。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。逐条核影响行、警告、跳过/替换对象与关联副作用次数。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。另对账 src_t。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B11 临时改键再恢复，中间更新撞键

P1 · R09 · U26 · SCAN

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
ALTER TABLE t MODIFY v INT NULL FIRST;
```

**时序**

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``UPDATE t SET a=30 WHERE id=1``
4. 会话 B · ``UPDATE t SET a=20 WHERE id=1``
5. 会话 B · ``SELECT id,a FROM t ORDER BY id``
6. 会话 B · ``UPDATE t SET a=10 WHERE id=1``
7. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``
8. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
```

第二次更新报 ua 冲突，事务内读到 (1,30),(2,20)。最终 a=30 不存在，a=10 和 20 各归原主，另有 id=9。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B12 先删除再移交唯一键

P0 · R01 · U27 U16 · SCAN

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

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``DELETE FROM t WHERE id=1``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'new')``
5. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``
6. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
```

两步均成功。最终仅 id=2、3、9，a=10 的所有者为 id=3 且 s=new，与反向时序对照，旧删除不能误删新行。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B13 先撞键后释放并重试

P0 · R01 · U27 U16 · SCAN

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

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'new')``
4. 会话 B · ``DELETE FROM t WHERE id=1``
5. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'new')``
6. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``
7. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
```

第一次写入报 1062，删除后重试成功。最终仅 id=2、3、9，a=10 的所有者为 id=3 且 s=new，与反向时序对照，旧删除不能误删新行。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B14 完全合法的三步唯一键交换

P0 · R28 · U26 U27 · SCAN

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
ALTER TABLE t FORCE, ADD KEY iv(v);
```

**时序**

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 会话 B · ``START TRANSACTION``
3. 会话 B · ``UPDATE t SET a=99 WHERE id=1``
4. 会话 B · ``UPDATE t SET a=10 WHERE id=2``
5. 会话 B · ``UPDATE t SET a=20 WHERE id=1``
6. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``
7. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a FROM t FORCE INDEX(iv) WHERE v IN (11,22,99) ORDER BY id;
```

全过程不出现业务冲突。最终 (id,a) 为 (1,20),(2,10),(9,90)，a=99 无残留，新 iv 回读与基表相同；若仅 A 报冲突，保存回放顺序和索引名。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib iv。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B15 扫描到回放，跨批次合法释放与复用

P0 · R02 · U27 U40 · SCAN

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
ALTER TABLE t ENGINE=InnoDB;
```

**时序**

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 确认 A 已扫描 id=1，尚未完成源扫描，由 B 单独提交下方第一条，确保其进入增量队列。
3. 会话 B · ``DELETE FROM t WHERE id=1``
4. 允许 A 回放删除，确认删除已应用且批次边界已越过，切换前暂停下一批。无分批证据记未命中。
5. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'new')``
6. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
```

删除和新写均成功，最终 id=2、3、9，a=10 只属于 id=3，标记不重放两次。若引擎不允许在批次间写入，按能力记录阻塞对照，不记命中。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B16 唯一索引变为不可见时仍须判重

P1 · M02 · U35 U17 · PUBLISH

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
ALTER TABLE t ALTER INDEX ua INVISIBLE;
```

**时序**

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 确认进入发布边界，B 异步发送冲突写；若写入被锁阻塞，立即释放 A 并记录真实生效顺序。
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'dup')``
4. 释放 A，等 A 和 B 均结束。C 再写一条同键行。
5. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(4,10,400,44,'after')``
6. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
```

两次均应由 ua 拒绝，最终 id=1、2、9，目录中 ua 的 NON_UNIQUE=0、IS_VISIBLE=NO。若只观察到发布后的拒绝，记录后置验证通过但并发窗口未命中。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　不可见 ua 继续约束写入。经允许的独立会话检查其访问路径。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B17 删除唯一索引前后约束生效时刻

P1 · M04 · U35 U17 · PUBLISH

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
ALTER TABLE t DROP INDEX ua;
```

**时序**

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. B 在切换点异步提交，禁止客户端重试，记录写锁等待及实际生效时刻。
3. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'dup')``
4. 释放 A 并等待 A、B 终态，C 在确认索引移除后写入。
5. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(4,10,400,44,'after')``
6. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
```

ua 已移除，id=4 和 9 写入成功。若 B 在旧定义下被拒，a=10 对应 1、4；若 B 排队到新定义后成功，则对应 1、3、4。不能按客户端返回先后推测生效顺序。没有窗口证据则仅作切换后对照。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　确认 ua 消失，非冲突主键复用 a 应按删除后规则成功。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ib。 生效后分别制造单键冲突 PRIMARY。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B18 BEFORE 触发器改键引发冲突及回滚

P1 · R01 · U36 · SCAN

**初态**

```sql
CREATE TABLE t(id INT NOT NULL,a INT NOT NULL,b INT NOT NULL,v INT NULL,s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,PRIMARY KEY(id),UNIQUE KEY ua(a),KEY ib(b)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
CREATE TRIGGER remap BEFORE INSERT ON t FOR EACH ROW SET NEW.a=IF(NEW.a=30,31,IF(NEW.a>=100,NEW.a-100,NEW.a));
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t FORCE;
```

**时序**

1. B、C 关闭客户端自动重试，默认自动提交。按步骤逐句执行。预期错误发生时先记原始诊断再继续，非预期错误先回滚并停止本例。
2. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,110,300,33,'mapped')``
3. 会话 B · ``START TRANSACTION``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(4,130,400,44,'mapped-ok')``
5. 会话 B · ``COMMIT``
6. 会话 B · ``START TRANSACTION``
7. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(5,140,500,55,'undo')``
8. 会话 B · ``SELECT id,a FROM t WHERE id=5``
9. 会话 B · ``ROLLBACK``
10. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t' ORDER BY INDEX_NAME,SEQ_IN_INDEX;
EXPLAIN SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
SELECT id,a,b,v,s FROM t FORCE INDEX(ua) WHERE a IS NOT NULL ORDER BY id;
```

输入 110 被改写成 10 后触发 1062。输入 130 提交为 30；事务内 id=5 为 40，回滚后消失。最终 (id,a) 为 (1,10),(2,20),(4,30),(9,90)。若二次触发，a=30 会变成 31，必须判失败。 核 A 成功且定义生效，所有已提交标记仅一份，未指明变化的原行及字段不变。按完整主键行对账，EXPLAIN 未命中指定索引时另记访问路径未覆盖。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。逐条核影响行、警告、跳过/替换对象与关联副作用次数。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B19 可更新视图写入路径

P1 · R01 · U03 U26 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
CREATE VIEW v_write AS SELECT id,a,b,v,s FROM t WHERE id>0 WITH CASCADED CHECK OPTION;
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t FORCE;
```

**时序**

1. 会话 B · ``INSERT INTO v_write(id,a,b,v,s) VALUES(3,10,300,33,'blocked')``
2. 会话 C · ``INSERT INTO v_write(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT * FROM v_write ORDER BY id;
```

旧键拒绝 3。若视图写入获准，表和视图只有 1、2、9，结构有效。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。另对账 v_write。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B20 存储过程异常处理后继续写

P1 · R02 · U03 U22 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
CREATE PROCEDURE pr() BEGIN DECLARE CONTINUE HANDLER FOR 1062 SET @caught=1; SET @caught=0; INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'blocked'); INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker'); END;
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t ENGINE=InnoDB;
```

**时序**

1. 会话 B · ``CALL pr()``
2. 会话 B · ``SELECT @caught``

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SELECT id,a,b,v,s FROM t ORDER BY id;
```

@caught=1，保留 1、2、9。SQL 通过驱动整句发送，处理器不得吞掉 DDL 的错误。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。逐条核影响行、警告、跳过/替换对象与关联副作用次数。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B21 外键级联迁移后复用旧值

P1 · R01 · U36 U27 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
CREATE TABLE par(a INT PRIMARY KEY) ENGINE=InnoDB;
INSERT INTO par VALUES(10),(20),(30);
ALTER TABLE t ADD CONSTRAINT fk FOREIGN KEY(a) REFERENCES par(a) ON UPDATE CASCADE;
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t FORCE;
```

**时序**

1. 会话 B · ``START TRANSACTION``
2. 会话 B · ``UPDATE par SET a=40 WHERE a=10``
3. 会话 B · ``INSERT INTO par VALUES(10)``
4. 会话 B · ``INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'blocked')``
5. 会话 B · ``COMMIT``

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT a FROM par ORDER BY a;
```

级联释放旧值后允许插入。id=1 的 a=40，id=3 的 a=10。父表为 10、20、30、40。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。逐条核影响行、警告、跳过/替换对象与关联副作用次数。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。另对账 par。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B22 多表连接更新二次碰撞

P1 · R08 · U26 U19 · SCAN

**初态**

```sql
CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC;
INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo');
CREATE TABLE src(id INT PRIMARY KEY,n INT);
INSERT INTO src VALUES(1,20),(2,20);
```

**会话 A 待发 DDL**

```sql
ALTER TABLE t MODIFY a INT NOT NULL AFTER b;
```

**时序**

1. 会话 B · ``UPDATE t JOIN src USING(id) SET t.a=src.n WHERE t.id=1``
2. 会话 C · ``INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')``

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SELECT id,a,b,v,s FROM t ORDER BY id;
SELECT * FROM src ORDER BY id;
```

第一条撞 id=2，a=10、20 保留，src 不变，只有正常标记新增。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。另对账 src。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

## B23 预编译句柄跨列移动

P1 · R08 · U03 U17 · SCAN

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
ALTER TABLE t MODIFY a INT NOT NULL AFTER b;
```

**时序**

1. 覆盖默认调度。A 启动前由 B 在同一连接预编译，保持连接。
2. 会话 B · ``PREPARE ps FROM 'INSERT INTO t(id,a,b,v,s) VALUES(3,?,300,33,CHAR(120))'``
3. 启动 A，确认扫描阶段。
4. 会话 B · ``SET @a=10``
5. 会话 B · ``EXECUTE ps USING @a``
6. 释放 A 并等完成。
7. 会话 B · ``SET @a=30``
8. 会话 B · ``EXECUTE ps USING @a``
9. 会话 B · ``DEALLOCATE PREPARE ps``

**独立会话读回**

```sql
SHOW CREATE TABLE t;
SELECT id,a,b,v,s FROM t ORDER BY id;
```

首次撞 ua。第二次经重准备后执行成功，id=3 的 a=30、b=300、v=33、s=x，列顺序不能串位。

**判定前必查**　逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY ua ib，生效后索引 PRIMARY ua ib。 生效后分别制造单键冲突 ua。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。
