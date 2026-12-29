# 增补 P0 · 28 项操作卡

每轮先阅读[共用调度、分流与重试](../HISTORY.md)和[隔离规则](../PLAN.md)。下表按排查顺序排列，各组只领自己队列。A 为 DDL 连接，B、C 为写入或观察连接，O 协调时序。下列目标任务均未执行。

先读完整调度，再按前置条件初始化。没有单独指令时，A 在初态就绪后异步发出，O 确认目标可写窗口后才发写入，确认事务结束后放行 A 并等待终态。CONTROL 按文字同步执行一次。索引不存在时跳过引用该索引的语句，保留原定义与主键读回。

| 序号 | 组 | 任务 | 阶段 | 目标 |
|---:|---|---|---|---|
| 1 | D | [HC01-plain-commit](#hc01-plain-commit) | SCAN | 未占用主键与成员 · plain / 提交 |
| 2 | D | [HC01-multi-commit](#hc01-multi-commit) | SCAN | 未占用主键与成员 · multi / 提交 |
| 3 | A | [HB-solo-alter-copy-empty](#hb-solo-alter-copy-empty) | CONTROL | 新增多值唯一键 · 成员单键 · alter / copy · 空数组 |
| 4 | A | [HB-solo-alter-online-empty](#hb-solo-alter-online-empty) | CONTROL | 新增多值唯一键 · 成员单键 · alter / online · 空数组 |
| 5 | A | [HB-solo-alter-default-overlap](#hb-solo-alter-default-overlap) | CONTROL | 新增多值唯一键 · 成员单键 · alter / default · 存量重复 |
| 6 | D | [HP-inplace](#hp-inplace) | CONTROL | 同一预编译句柄 · inplace 失败、清重、重提、同名冲突 |
| 7 | A | [HC02-same](#hc02-same) | APPLY | 回放判重 · 同事务改正 |
| 8 | A | [HC02-split](#hc02-split) | APPLY | 回放判重 · 跨批次改正 |
| 9 | A | [HC02-keep](#hc02-keep) | APPLY | 回放判重 · 持续冲突 |
| 10 | B | [HC03-replace-commit](#hc03-replace-commit) | SCAN | 同列再加等价键 · 换主键 / 提交 |
| 11 | B | [HC03-replace-abort](#hc03-replace-abort) | SCAN | 同列再加等价键 · 换主键 / 整笔撤销 |
| 12 | C | [HC04-tail-abort](#hc04-tail-abort) | APPLY | 删除未提交时第三方插入 (10,NULL) / 整笔撤销 |
| 13 | C | [HC04-lead-abort](#hc04-lead-abort) | APPLY | 删除未提交时第三方插入 (NULL,10) / 整笔撤销 |
| 14 | C | [HC04-both-abort](#hc04-both-abort) | APPLY | 删除未提交时第三方插入 (NULL,NULL) / 整笔撤销 |
| 15 | C | [HC04-full-abort](#hc04-full-abort) | APPLY | 删除未提交时第三方插入 (10,20) / 整笔撤销 |
| 16 | A | [HC05-VIRTUAL-commit](#hc05-virtual-commit) | SCAN | 计算值释放再复用 · VIRTUAL / 提交 |
| 17 | A | [HC05-VIRTUAL-q](#hc05-virtual-q) | SCAN | 计算值释放再复用 · VIRTUAL / 仅撤销复用 |
| 18 | B | [HW-first-secondary-collision-commit](#hw-first-secondary-collision-commit) | SCAN | 已有多值唯一键 · 租户在前 / 另建普通键 / 跨行部分重叠 / 提交 |
| 19 | B | [HW-first-force-move-commit](#hw-first-force-move-commit) | SCAN | 已有多值唯一键 · 租户在前 / 强制重建 / 释放后移交 / 提交 |
| 20 | B | [HW-first-force-move-savepoint](#hw-first-force-move-savepoint) | SCAN | 已有多值唯一键 · 租户在前 / 强制重建 / 释放后移交 / 撤销至保存点 |
| 21 | C | [HC06-solo-REP-COMMIT](#hc06-solo-rep-commit) | SCAN | 释放未提交成员时争用 · 成员单键 / RR / COMMIT |
| 22 | C | [HC06-solo-REP-ROLLBACK](#hc06-solo-rep-rollback) | SCAN | 释放未提交成员时争用 · 成员单键 / RR / ROLLBACK |
| 23 | B | [HW-first-secondary-remove-commit](#hw-first-secondary-remove-commit) | SCAN | 已有多值唯一键 · 租户在前 / 另建普通键 / 清空数组 / 提交 |
| 24 | C | [HQ-first-1-empty](#hq-first-1-empty) | SCAN | 租户在前唯一 · 空数组 / 仅按租户读取 |
| 25 | C | [HQ-first-0-empty](#hq-first-0-empty) | SCAN | 租户在前普通 · 空数组 / 仅按租户读取 |
| 26 | B | [HR-UNSIGNED-2-6](#hr-unsigned-2-6) | SCAN | REPLACE 数组顺序 · UNSIGNED [2,6] |
| 27 | B | [HR-UNSIGNED-6-2](#hr-unsigned-6-2) | SCAN | REPLACE 数组顺序 · UNSIGNED [6,2] |
| 28 | D | [HI-instant-abort](#hi-instant-abort) | SCAN | 即时列历史行与显式值混排 · instant / 整笔撤销 |

## 先排除无冲突误报和能力差异

### HC01-plain-commit

**未占用主键与成员 · plain / 提交**

D 组 · SCAN · REQ01 REQ02 · U02 · C01 · 8.0.41-F015

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON) ENGINE=InnoDB;
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
```

**A 待发语句**

```sql
ALTER TABLE t FORCE, ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `O 发起 A 前 SELECT id FROM t FORCE INDEX(PRIMARY) WHERE id=3 OR 6 MEMBER OF (j->'$.a') 〔空〕`
2. `O 异步发起 A，确认进入构建期`
3. `B START TRANSACTION`
4. `B INSERT INTO t VALUES(3,7,'{"a":[6]}')`
5. `B COMMIT`

**终态**　A、B 均不应报重复，1、2 不变。新增 3 且 6 仅归 3。

**判定前必查**　主键 3 与成员 6 的有无均须符合事务结局，确认原两份文档未变。 原结构索引 PRIMARY，生效后索引 PRIMARY。 生效后分别制造单键冲突 PRIMARY。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
SELECT id FROM t WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
```

**失败与重试**　核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。

**仅清理本例自建对象**　`DROP TABLE t`

### HC01-multi-commit

**未占用主键与成员 · multi / 提交**

D 组 · SCAN · REQ01 REQ02 · U02 · C01 M02 · 8.0.41-F015

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
```

**A 待发语句**

```sql
ALTER TABLE t FORCE, ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `O 发起 A 前 SELECT id FROM t FORCE INDEX(PRIMARY) WHERE id=3 OR 6 MEMBER OF (j->'$.a') 〔空〕`
2. `O 异步发起 A，确认进入构建期`
3. `B START TRANSACTION`
4. `B INSERT INTO t VALUES(3,7,'{"a":[6]}')`
5. `B COMMIT`

**终态**　A、B 均不应报重复，1、2 不变。新增 3 且 6 仅归 3。

**判定前必查**　保留原 JSON 及数组次序。按完整键展开后，逐成员比对所有主键和重数。核已释放成员、冲突成员、空数组行与跨租户复用。 原结构索引 PRIMARY um，生效后索引 PRIMARY um。 生效后分别制造单键冲突 um。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
```

**失败与重试**　核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`write-solo-force-collision-commit`

### HB-solo-alter-copy-empty

**新增多值唯一键 · 成员单键 · alter / copy · 空数组**

A 组 · CONTROL · REQ04 REQ05 · U14 U20 U29 U32 · M01 M04 · 8.0.22-F010 8.0.30-F023

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON) ENGINE=InnoDB;
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
INSERT INTO t VALUES(3,7,'{"a":[]}');
```

**A 待发语句**

```sql
ALTER TABLE t ADD UNIQUE KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY))) , ALGORITHM=COPY;
```

**会话顺序**

1. `A 同步执行，8.0.22 参考返回 0。立即保存诊断和原定义对比。若分支不同按 HISTORY.md 分流。`
2. `A SELECT COUNT(DISTINCT index_name) FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name='t' AND index_name='um' 〔应得 [[1]]〕`
3. `A SELECT id FROM t ORDER BY id 〔应得 [[1], [2], [3]]〕`
4. `A INSERT INTO t VALUES(4,7,'{"a":[8,1]}') 〔参考错误 1062，保留诊断〕`
5. `A SELECT id FROM t IGNORE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id 〔应得 [[1]]〕`
6. `A SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id 〔应得 [[1]]〕`

**终态**　发布后原三行逐值不变。 对照完成后 um 存在，1 仅归 id=1，id=4 不得写入。若按步骤清掉 3，最终只余 1、2。核成员重复时行重数仍为一。

**判定前必查**　保留原 JSON 及数组次序。按完整键展开后，逐成员比对所有主键和重数。核已释放成员、冲突成员、空数组行与跨租户复用。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。 原结构索引 PRIMARY，生效后索引 PRIMARY um。 生效后分别制造单键冲突 um。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
```

**失败与重试**　按调度先查失败现场，再按记录执行清重及建键。默认建键是独立能力对照，原算法获支持时从相同干净初态再试原 DDL。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`build-solo-alter-copy-empty`

### HB-solo-alter-online-empty

**新增多值唯一键 · 成员单键 · alter / online · 空数组**

A 组 · CONTROL · REQ04 REQ05 · U14 U20 U29 U32 · M01 M04 · 8.0.22-F010 8.0.30-F023

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON) ENGINE=InnoDB;
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
INSERT INTO t VALUES(3,7,'{"a":[]}');
```

**A 待发语句**

```sql
ALTER TABLE t ADD UNIQUE KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY))) , ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `A 同步执行，8.0.22 参考返回 1846。立即保存诊断和原定义对比。若分支不同按 HISTORY.md 分流。`
2. `A SELECT COUNT(DISTINCT index_name) FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name='t' AND index_name='um' 〔应得 [[0]]〕`
3. `A SELECT id FROM t ORDER BY id 〔应得 [[1], [2], [3]]〕`
4. `A DELETE FROM t WHERE id=3`
5. `A ALTER TABLE t ADD UNIQUE KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))`
6. `A SELECT COUNT(DISTINCT index_name) FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name='t' AND index_name='um' 〔应得 [[1]]〕`
7. `A INSERT INTO t VALUES(4,7,'{"a":[8,1]}') 〔参考错误 1062，保留诊断〕`
8. `A SELECT id FROM t IGNORE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id 〔应得 [[1]]〕`
9. `A SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id 〔应得 [[1]]〕`

**终态**　显式在线组合被拒，三行不变。不能将算法拒绝当成数据冲突。 对照完成后 um 存在，1 仅归 id=1，id=4 不得写入。若按步骤清掉 3，最终只余 1、2。核成员重复时行重数仍为一。

**判定前必查**　保留原 JSON 及数组次序。按完整键展开后，逐成员比对所有主键和重数。核已释放成员、冲突成员、空数组行与跨租户复用。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。 原结构索引 PRIMARY，生效后索引 PRIMARY um。 生效后分别制造单键冲突 um。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
```

**失败与重试**　按调度先查失败现场，再按记录执行清重及建键。默认建键是独立能力对照，原算法获支持时从相同干净初态再试原 DDL。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`build-solo-alter-online-empty`

### HB-solo-alter-default-overlap

**新增多值唯一键 · 成员单键 · alter / default · 存量重复**

A 组 · CONTROL · REQ04 REQ05 · U14 U20 U32 · M01 M04 · 8.0.22-F010 8.0.30-F023

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON) ENGINE=InnoDB;
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
INSERT INTO t VALUES(3,7,'{"a":[2,3]}');
```

**A 待发语句**

```sql
ALTER TABLE t ADD UNIQUE KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)));
```

**会话顺序**

1. `A 同步执行，8.0.22 参考返回 1062。立即保存诊断和原定义对比。若分支不同按 HISTORY.md 分流。`
2. `A SELECT COUNT(DISTINCT index_name) FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name='t' AND index_name='um' 〔应得 [[0]]〕`
3. `A SELECT id FROM t ORDER BY id 〔应得 [[1], [2], [3]]〕`
4. `A DELETE FROM t WHERE id=3`
5. `A ALTER TABLE t ADD UNIQUE KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))`
6. `A SELECT COUNT(DISTINCT index_name) FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name='t' AND index_name='um' 〔应得 [[1]]〕`
7. `A INSERT INTO t VALUES(4,7,'{"a":[8,1]}') 〔参考错误 1062，保留诊断〕`
8. `A SELECT id FROM t IGNORE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id 〔应得 [[1]]〕`
9. `A SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id 〔应得 [[1]]〕`

**终态**　仅因存量重复建键失败，原三行不变。 对照完成后 um 存在，1 仅归 id=1，id=4 不得写入。若按步骤清掉 3，最终只余 1、2。核成员重复时行重数仍为一。

**判定前必查**　保留原 JSON 及数组次序。按完整键展开后，逐成员比对所有主键和重数。核已释放成员、冲突成员、空数组行与跨租户复用。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。 原结构索引 PRIMARY，生效后索引 PRIMARY um。 生效后分别制造单键冲突 um。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
```

**失败与重试**　按调度先查失败现场，再按记录执行清重及建键。默认建键是独立能力对照，原算法获支持时从相同干净初态再试原 DDL。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`build-solo-alter-default-overlap`

### HP-inplace

**同一预编译句柄 · inplace 失败、清重、重提、同名冲突**

D 组 · CONTROL · REQ04 REQ07 · U14 U43 · R06 · 8.0.40-F046

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY,a INT UNIQUE,b INT) ENGINE=InnoDB;
INSERT INTO t VALUES(1,10,100),(2,20,200);
INSERT INTO t VALUES(3,30,100);
PREPARE p FROM 'ALTER TABLE t ADD UNIQUE KEY ub(b), ALGORITHM=INPLACE, LOCK=NONE';
```

**A 待发语句**

```sql
EXECUTE p;
```

**会话顺序**

1. `A 在 PREPARE 的同一连接执行上列 EXECUTE p 〔存量重复，参考 1062〕`
2. `A SHOW INDEX FROM t 〔无 ub〕`
3. `A SELECT * FROM t ORDER BY id 〔1、2、3 均在〕`
4. `A UPDATE t SET b=300 WHERE id=3`
5. `A EXECUTE p 〔成功〕`
6. `A EXECUTE p 〔参考 1061，同名冲突〕`
7. `A DEALLOCATE PREPARE p`
8. `A ALTER TABLE t ADD INDEX ix(a,b), ALGORITHM=INPLACE, LOCK=NONE 〔核后继原地变更〕`

**终态**　仅一个 ub 和一个 ix。1、2 保持，3 的 b=300。区分同名与数据重复。不得重用失败临时对象。

**判定前必查**　分别留存首次重复失败无 ub、清重重提仅一个 ub、同名拒绝后 ub 未变、后续 ix 成功四个时点。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。 原结构索引 PRIMARY a，生效后索引 PRIMARY a ub。 生效后分别制造单键冲突 a ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=100 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=100 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ub) WHERE b=100 ORDER BY id;
SELECT id FROM t FORCE INDEX(ub) WHERE b=100 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=300 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=300 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ub) WHERE b=300 ORDER BY id;
SELECT id FROM t FORCE INDEX(ub) WHERE b=300 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a=30 AND b=300 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a=30 AND b=300 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ix) WHERE a=30 AND b=300 ORDER BY id;
SELECT id FROM t FORCE INDEX(ix) WHERE a=30 AND b=300 ORDER BY id;
```

**失败与重试**　按调度使用原句柄。PREPARE 被拒时记录能力，禁止用直发冒充。清理前关闭句柄。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`prepared-OR`

## 区分回放暂重、持久重复和重复建键

### HC02-same

**回放判重 · 同事务改正**

A 组 · APPLY · REQ03 REQ04 REQ06 · U07 · C02 · BUG-104626 BUG-117237 BUG-67500

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY,a INT UNIQUE,b INT) ENGINE=InnoDB;
INSERT INTO t VALUES(1,10,100),(2,20,200);
```

**A 待发语句**

```sql
ALTER TABLE t ADD UNIQUE KEY ub(b), ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B START TRANSACTION`
2. `B SAVEPOINT p`
3. `B INSERT INTO t VALUES(3,30,100)`
4. `B UPDATE t SET b=300 WHERE id=3`
5. `B COMMIT`

**终态**　若承诺最终态判重，修正生效后应发布。记录提前拦截、等待或有界失败的契约分支。 1、2、3，300 属于 3。 1、2 原值不变。

**判定前必查**　按 b=100、200、300 和标记值核所有者；持续重复时先验原表及未发布状态，再独立记录清重重提。核撤销范围、同笔合法行及回滚后空档。 原结构索引 PRIMARY a，生效后索引 PRIMARY a ub。 生效后分别制造单键冲突 a ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=100 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=100 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ub) WHERE b=100 ORDER BY id;
SELECT id FROM t FORCE INDEX(ub) WHERE b=100 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=200 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=200 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ub) WHERE b=200 ORDER BY id;
SELECT id FROM t FORCE INDEX(ub) WHERE b=200 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=300 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=300 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ub) WHERE b=300 ORDER BY id;
SELECT id FROM t FORCE INDEX(ub) WHERE b=300 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=900 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=900 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ub) WHERE b=900 ORDER BY id;
SELECT id FROM t FORCE INDEX(ub) WHERE b=900 ORDER BY id;
```

**失败与重试**　仅当 3 的 b 仍冲突且 300 空闲，先 UPDATE t SET b=300 WHERE id=3。核对原约束，再原样重试。

**仅清理本例自建对象**　`DROP TABLE t`

### HC02-split

**回放判重 · 跨批次改正**

A 组 · APPLY · REQ03 REQ04 REQ06 · U12 U40 · C02 · BUG-104626 BUG-117237 BUG-67500

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY,a INT UNIQUE,b INT) ENGINE=InnoDB;
INSERT INTO t VALUES(1,10,100),(2,20,200);
```

**A 待发语句**

```sql
ALTER TABLE t ADD UNIQUE KEY ub(b), ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B INSERT INTO t VALUES(3,30,100)`
2. `O 证明上一条已提交且对应日志单独进入回放，尚能写时进入下一批。否则本项 MISS。`
3. `C UPDATE t SET b=300 WHERE id=3`

**终态**　若承诺最终态判重，修正生效后应发布。记录提前拦截、等待或有界失败的契约分支。 1、2、3，300 属于 3。 1、2 原值不变。

**判定前必查**　按 b=100、200、300 和标记值核所有者；持续重复时先验原表及未发布状态，再独立记录清重重提。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。 原结构索引 PRIMARY a，生效后索引 PRIMARY a ub。 生效后分别制造单键冲突 a ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=100 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=100 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ub) WHERE b=100 ORDER BY id;
SELECT id FROM t FORCE INDEX(ub) WHERE b=100 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=200 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=200 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ub) WHERE b=200 ORDER BY id;
SELECT id FROM t FORCE INDEX(ub) WHERE b=200 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=300 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=300 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ub) WHERE b=300 ORDER BY id;
SELECT id FROM t FORCE INDEX(ub) WHERE b=300 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=900 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=900 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ub) WHERE b=900 ORDER BY id;
SELECT id FROM t FORCE INDEX(ub) WHERE b=900 ORDER BY id;
```

**失败与重试**　仅当 3 的 b 仍冲突且 300 空闲，先 UPDATE t SET b=300 WHERE id=3。核对原约束，再原样重试。

**仅清理本例自建对象**　`DROP TABLE t`

### HC02-keep

**回放判重 · 持续冲突**

A 组 · APPLY · REQ03 REQ04 REQ06 · U13 · C02 · BUG-104626 BUG-117237 BUG-67500

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY,a INT UNIQUE,b INT) ENGINE=InnoDB;
INSERT INTO t VALUES(1,10,100),(2,20,200);
```

**A 待发语句**

```sql
ALTER TABLE t ADD UNIQUE KEY ub(b), ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B INSERT INTO t VALUES(3,30,100)`

**终态**　若重复已提交且仍存在，禁止发布有效新键、丢行或无限等待。按 I/F/W/E 验失败方和期限。 应有 1、2、3，100 属于 1、3。 1、2 原值不变。

**判定前必查**　按 b=100、200、300 和标记值核所有者；持续重复时先验原表及未发布状态，再独立记录清重重提。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。 原结构索引 PRIMARY a，生效后索引 PRIMARY a ub。 生效后分别制造单键冲突 a ub。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=100 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=100 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ub) WHERE b=100 ORDER BY id;
SELECT id FROM t FORCE INDEX(ub) WHERE b=100 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=200 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=200 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ub) WHERE b=200 ORDER BY id;
SELECT id FROM t FORCE INDEX(ub) WHERE b=200 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=300 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=300 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ub) WHERE b=300 ORDER BY id;
SELECT id FROM t FORCE INDEX(ub) WHERE b=300 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=900 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE b=900 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ub) WHERE b=900 ORDER BY id;
SELECT id FROM t FORCE INDEX(ub) WHERE b=900 ORDER BY id;
```

**失败与重试**　仅当 3 的 b 仍冲突且 300 空闲，先 UPDATE t SET b=300 WHERE id=3。核对原约束，再原样重试。

**仅清理本例自建对象**　`DROP TABLE t`

### HC03-replace-commit

**同列再加等价键 · 换主键 / 提交**

B 组 · SCAN · REQ02 REQ03 · U27 U35 · C03 D15 · BUG-116142

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY,k INT,v INT,UNIQUE KEY u1(k)) ENGINE=InnoDB;
INSERT INTO t VALUES(1,10,1),(2,20,1);
```

**A 待发语句**

```sql
ALTER TABLE t ADD UNIQUE KEY u2(k), ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B START TRANSACTION`
2. `B DELETE FROM t WHERE id=1`
3. `B INSERT INTO t VALUES(3,10,3)`
4. `B COMMIT`
5. `O 放行 A 后立即由 A 执行 SHOW WARNINGS`

**终态**　核等价定义是否获准。已发布则 u1、u2 归属完全相同，20 始终只归 2。仅 2、3，10 归 3。

**判定前必查**　k=10、20、30 逐个比对 PRIMARY、u1、u2，尤其核旧主键已消失，等价双键各自实际被选。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。 原结构索引 PRIMARY u1，生效后索引 PRIMARY u1 u2。 生效后分别制造单键冲突 u1|u2。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=10 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=10 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u1) WHERE k=10 ORDER BY id;
SELECT id FROM t FORCE INDEX(u1) WHERE k=10 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=20 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=20 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u1) WHERE k=20 ORDER BY id;
SELECT id FROM t FORCE INDEX(u1) WHERE k=20 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=30 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=30 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u1) WHERE k=30 ORDER BY id;
SELECT id FROM t FORCE INDEX(u1) WHERE k=30 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=10 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=10 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u2) WHERE k=10 ORDER BY id;
SELECT id FROM t FORCE INDEX(u2) WHERE k=10 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=20 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=20 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u2) WHERE k=20 ORDER BY id;
SELECT id FROM t FORCE INDEX(u2) WHERE k=20 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=30 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=30 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u2) WHERE k=30 ORDER BY id;
SELECT id FROM t FORCE INDEX(u2) WHERE k=30 ORDER BY id;
```

**失败与重试**　核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`same-INSERT-hit`

### HC03-replace-abort

**同列再加等价键 · 换主键 / 整笔撤销**

B 组 · SCAN · REQ02 REQ03 · U27 U35 U08 · C03 D15 · BUG-116142

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY,k INT,v INT,UNIQUE KEY u1(k)) ENGINE=InnoDB;
INSERT INTO t VALUES(1,10,1),(2,20,1);
```

**A 待发语句**

```sql
ALTER TABLE t ADD UNIQUE KEY u2(k), ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B START TRANSACTION`
2. `B DELETE FROM t WHERE id=1`
3. `B INSERT INTO t VALUES(3,10,3)`
4. `B ROLLBACK`
5. `O 放行 A 后立即由 A 执行 SHOW WARNINGS`

**终态**　核等价定义是否获准。已发布则 u1、u2 归属完全相同，20 始终只归 2。恢复两原行，10 归 1，30 空。

**判定前必查**　k=10、20、30 逐个比对 PRIMARY、u1、u2，尤其核旧主键已消失，等价双键各自实际被选。核撤销范围、同笔合法行及回滚后空档。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。 原结构索引 PRIMARY u1，生效后索引 PRIMARY u1 u2。 生效后分别制造单键冲突 u1|u2。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=10 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=10 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u1) WHERE k=10 ORDER BY id;
SELECT id FROM t FORCE INDEX(u1) WHERE k=10 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=20 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=20 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u1) WHERE k=20 ORDER BY id;
SELECT id FROM t FORCE INDEX(u1) WHERE k=20 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=30 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=30 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u1) WHERE k=30 ORDER BY id;
SELECT id FROM t FORCE INDEX(u1) WHERE k=30 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=10 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=10 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u2) WHERE k=10 ORDER BY id;
SELECT id FROM t FORCE INDEX(u2) WHERE k=10 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=20 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=20 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u2) WHERE k=20 ORDER BY id;
SELECT id FROM t FORCE INDEX(u2) WHERE k=20 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=30 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE k=30 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u2) WHERE k=30 ORDER BY id;
SELECT id FROM t FORCE INDEX(u2) WHERE k=30 ORDER BY id;
```

**失败与重试**　核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`same-INSERT-hit`

## 卡住删除已回放、事务未结束的窗口

### HC04-tail-abort

**删除未提交时第三方插入 (10,NULL) / 整笔撤销**

C 组 · APPLY · REQ04 REQ05 REQ06 · U15 U29 U40 · C04 D13 · BUG-116502

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY,a INT,b INT) ENGINE=InnoDB;
INSERT INTO t VALUES(1,10,NULL);
```

**A 待发语句**

```sql
ALTER TABLE t ADD UNIQUE KEY u(a,b), ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `O 扫描后暂停 A`
2. `B START TRANSACTION`
3. `B DELETE FROM t WHERE id=1`
4. `O 放到第二个可写屏障，证明该删除已应用且未发布，不得仅凭回放开始`
5. `C 异步自动提交 INSERT INTO t VALUES(3,10,NULL)`
6. `O 确认 C 已提交后才结束 B。若 C 等待先解阻并记 MISS`
7. `B ROLLBACK`

**终态**　保留 1、3。含 NULL，均可共存，建键应成功。

**判定前必查**　按实际元组用 <=> 逐列匹配。尾 NULL、首 NULL、双 NULL 分开查。全非空重复仍存在时 u 必须未发布。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY，生效后索引 PRIMARY u。 生效后分别制造单键冲突 u。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a <=> 10 AND b <=> NULL ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a <=> 10 AND b <=> NULL ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u) WHERE a <=> 10 AND b <=> NULL ORDER BY id;
SELECT id FROM t FORCE INDEX(u) WHERE a <=> 10 AND b <=> NULL ORDER BY id;
```

**失败与重试**　如全非空冲突且两行均存，先 UPDATE t SET b=30 WHERE id=3。含 NULL 时保持数据原样。原 DDL 重试。

**仅清理本例自建对象**　`DROP TABLE t`

### HC04-lead-abort

**删除未提交时第三方插入 (NULL,10) / 整笔撤销**

C 组 · APPLY · REQ04 REQ05 REQ06 · U15 U29 U40 · C04 D13 · BUG-116502

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY,a INT,b INT) ENGINE=InnoDB;
INSERT INTO t VALUES(1,NULL,10);
```

**A 待发语句**

```sql
ALTER TABLE t ADD UNIQUE KEY u(a,b), ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `O 扫描后暂停 A`
2. `B START TRANSACTION`
3. `B DELETE FROM t WHERE id=1`
4. `O 放到第二个可写屏障，证明该删除已应用且未发布，不得仅凭回放开始`
5. `C 异步自动提交 INSERT INTO t VALUES(3,NULL,10)`
6. `O 确认 C 已提交后才结束 B。若 C 等待先解阻并记 MISS`
7. `B ROLLBACK`

**终态**　保留 1、3。含 NULL，均可共存，建键应成功。

**判定前必查**　按实际元组用 <=> 逐列匹配。尾 NULL、首 NULL、双 NULL 分开查。全非空重复仍存在时 u 必须未发布。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY，生效后索引 PRIMARY u。 生效后分别制造单键冲突 u。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a <=> NULL AND b <=> 10 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a <=> NULL AND b <=> 10 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u) WHERE a <=> NULL AND b <=> 10 ORDER BY id;
SELECT id FROM t FORCE INDEX(u) WHERE a <=> NULL AND b <=> 10 ORDER BY id;
```

**失败与重试**　如全非空冲突且两行均存，先 UPDATE t SET b=30 WHERE id=3。含 NULL 时保持数据原样。原 DDL 重试。

**仅清理本例自建对象**　`DROP TABLE t`

### HC04-both-abort

**删除未提交时第三方插入 (NULL,NULL) / 整笔撤销**

C 组 · APPLY · REQ04 REQ05 REQ06 · U15 U29 U40 · C04 D13 · BUG-116502

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY,a INT,b INT) ENGINE=InnoDB;
INSERT INTO t VALUES(1,NULL,NULL);
```

**A 待发语句**

```sql
ALTER TABLE t ADD UNIQUE KEY u(a,b), ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `O 扫描后暂停 A`
2. `B START TRANSACTION`
3. `B DELETE FROM t WHERE id=1`
4. `O 放到第二个可写屏障，证明该删除已应用且未发布，不得仅凭回放开始`
5. `C 异步自动提交 INSERT INTO t VALUES(3,NULL,NULL)`
6. `O 确认 C 已提交后才结束 B。若 C 等待先解阻并记 MISS`
7. `B ROLLBACK`

**终态**　保留 1、3。含 NULL，均可共存，建键应成功。

**判定前必查**　按实际元组用 <=> 逐列匹配。尾 NULL、首 NULL、双 NULL 分开查。全非空重复仍存在时 u 必须未发布。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY，生效后索引 PRIMARY u。 生效后分别制造单键冲突 u。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a <=> NULL AND b <=> NULL ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a <=> NULL AND b <=> NULL ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u) WHERE a <=> NULL AND b <=> NULL ORDER BY id;
SELECT id FROM t FORCE INDEX(u) WHERE a <=> NULL AND b <=> NULL ORDER BY id;
```

**失败与重试**　如全非空冲突且两行均存，先 UPDATE t SET b=30 WHERE id=3。含 NULL 时保持数据原样。原 DDL 重试。

**仅清理本例自建对象**　`DROP TABLE t`

### HC04-full-abort

**删除未提交时第三方插入 (10,20) / 整笔撤销**

C 组 · APPLY · REQ04 REQ05 REQ06 · U15 U29 U40 · C04 D13 · BUG-116502

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY,a INT,b INT) ENGINE=InnoDB;
INSERT INTO t VALUES(1,10,20);
```

**A 待发语句**

```sql
ALTER TABLE t ADD UNIQUE KEY u(a,b), ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `O 扫描后暂停 A`
2. `B START TRANSACTION`
3. `B DELETE FROM t WHERE id=1`
4. `O 放到第二个可写屏障，证明该删除已应用且未发布，不得仅凭回放开始`
5. `C 异步自动提交 INSERT INTO t VALUES(3,10,20)`
6. `O 确认 C 已提交后才结束 B。若 C 等待先解阻并记 MISS`
7. `B ROLLBACK`

**终态**　保留 1、3。若重复已提交且仍存在，禁止发布有效新键、丢行或无限等待。按 I/F/W/E 验失败方和期限。

**判定前必查**　按实际元组用 <=> 逐列匹配。尾 NULL、首 NULL、双 NULL 分开查。全非空重复仍存在时 u 必须未发布。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY，生效后索引 PRIMARY u。 生效后分别制造单键冲突 u。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a <=> 10 AND b <=> 20 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a <=> 10 AND b <=> 20 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(u) WHERE a <=> 10 AND b <=> 20 ORDER BY id;
SELECT id FROM t FORCE INDEX(u) WHERE a <=> 10 AND b <=> 20 ORDER BY id;
```

**失败与重试**　如全非空冲突且两行均存，先 UPDATE t SET b=30 WHERE id=3。含 NULL 时保持数据原样。原 DDL 重试。

**仅清理本例自建对象**　`DROP TABLE t`

## 比较释放与复用的事务结局

### HC05-VIRTUAL-commit

**计算值释放再复用 · VIRTUAL / 提交**

A 组 · SCAN · REQ03 REQ05 · U32 U27 · C05 D01 · 8.0.26-F146

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY,n INT,g INT GENERATED ALWAYS AS (ABS(n)) VIRTUAL) ENGINE=InnoDB;
INSERT INTO t(id,n) VALUES(1,-7),(2,9);
```

**A 待发语句**

```sql
ALTER TABLE t ADD UNIQUE KEY ug(g), ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B START TRANSACTION`
2. `B SAVEPOINT p`
3. `B UPDATE t SET n=NULL WHERE id=1`
4. `B SAVEPOINT q`
5. `B UPDATE t SET n=7 WHERE id=2`
6. `B COMMIT`

**终态**　id 1、2 的 g 依次为 (NULL,7)，各自等于 ABS(n)。保留全部已提交行，要求受支持的 DDL 成功，不能把业务端拒绝传给 A。

**判定前必查**　核 n 原值、ABS(n)、g 与 ug，按 7、9、NULL 分别列出主键。撤至 q 后 7 无主。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。 原结构索引 PRIMARY，生效后索引 PRIMARY ug。 生效后分别制造单键冲突 ug。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
SELECT id,n,g,ABS(n) FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE g IS NULL ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE g IS NULL ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ug) WHERE g IS NULL ORDER BY id;
SELECT id FROM t FORCE INDEX(ug) WHERE g IS NULL ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE g=7 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE g=7 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ug) WHERE g=7 ORDER BY id;
SELECT id FROM t FORCE INDEX(ug) WHERE g=7 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE g=9 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE g=9 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ug) WHERE g=9 ORDER BY id;
SELECT id FROM t FORCE INDEX(ug) WHERE g=9 ORDER BY id;
```

**失败与重试**　若两行计算值均为 7，先 UPDATE t SET n=9 WHERE id=2。按原算法重试。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`gen-VIRTUAL-ABS-insert-1`

### HC05-VIRTUAL-q

**计算值释放再复用 · VIRTUAL / 仅撤销复用**

A 组 · SCAN · REQ03 REQ05 · U32 U09 · C05 D01 · 8.0.26-F146

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY,n INT,g INT GENERATED ALWAYS AS (ABS(n)) VIRTUAL) ENGINE=InnoDB;
INSERT INTO t(id,n) VALUES(1,-7),(2,9);
```

**A 待发语句**

```sql
ALTER TABLE t ADD UNIQUE KEY ug(g), ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B START TRANSACTION`
2. `B SAVEPOINT p`
3. `B UPDATE t SET n=NULL WHERE id=1`
4. `B SAVEPOINT q`
5. `B UPDATE t SET n=7 WHERE id=2`
6. `B ROLLBACK TO q`
7. `B COMMIT`

**终态**　id 1、2 的 g 依次为 (NULL,9)，各自等于 ABS(n)。保留全部已提交行，要求受支持的 DDL 成功，不能把业务端拒绝传给 A。

**判定前必查**　核 n 原值、ABS(n)、g 与 ug，按 7、9、NULL 分别列出主键。撤至 q 后 7 无主。核撤销范围、同笔合法行及回滚后空档。 原结构索引 PRIMARY，生效后索引 PRIMARY ug。 生效后分别制造单键冲突 ug。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
SELECT id,n,g,ABS(n) FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE g IS NULL ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE g IS NULL ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ug) WHERE g IS NULL ORDER BY id;
SELECT id FROM t FORCE INDEX(ug) WHERE g IS NULL ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE g=7 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE g=7 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ug) WHERE g=7 ORDER BY id;
SELECT id FROM t FORCE INDEX(ug) WHERE g=7 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE g=9 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE g=9 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(ug) WHERE g=9 ORDER BY id;
SELECT id FROM t FORCE INDEX(ug) WHERE g=9 ORDER BY id;
```

**失败与重试**　若两行计算值均为 7，先 UPDATE t SET n=9 WHERE id=2。按原算法重试。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`gen-VIRTUAL-ABS-insert-1`

### HW-first-secondary-collision-commit

**已有多值唯一键 · 租户在前 / 另建普通键 / 跨行部分重叠 / 提交**

B 组 · SCAN · REQ02 REQ05 REQ06 · U03 U20 · C06 M01 M02 M03 · 8.0.22-F010

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
```

**A 待发语句**

```sql
ALTER TABLE t ADD INDEX it(tenant), ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B START TRANSACTION`
2. `B SAVEPOINT before_write`
3. `B INSERT INTO t VALUES(3,7,'{"a":[3,2]}') 〔参考错误 1062，保留诊断〕`
4. `B SELECT id,tenant,CAST(j->'$.a' AS CHAR) FROM t IGNORE INDEX(um) ORDER BY id 〔应得 [[1, 7, "[1, 2]"], [2, 7, "[4, 5]"]]〕`
5. `B COMMIT`

**终态**　保留全部已提交行，要求受支持的 DDL 成功，不能把业务端拒绝传给 A。 按 id、tenant、数组核 [[1, 7, '[1, 2]'], [2, 7, '[4, 5]']]。成员→全租户有序主键 {1: [1], 2: [1], 3: [], 4: [2], 5: [2], 6: []}。复合键按上述行账再分租户核。空数组仍在基表，重复元素不重复返回主键。

**判定前必查**　保留原 JSON 及数组次序。按完整键展开后，逐成员比对所有主键和重数。核已释放成员、冲突成员、空数组行与跨租户复用。 原结构索引 PRIMARY um，生效后索引 PRIMARY um it。 生效后分别制造单键冲突 um。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
SELECT t.id,t.tenant,x.pos,x.v FROM t FORCE INDEX(PRIMARY) JOIN JSON_TABLE(t.j,'$.a[*]' COLUMNS(pos FOR ORDINALITY,v INT PATH '$')) AS x ON TRUE ORDER BY t.id,x.pos;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(it) WHERE tenant=7 ORDER BY id;
SELECT id FROM t FORCE INDEX(it) WHERE tenant=7 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=8 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=8 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(it) WHERE tenant=8 ORDER BY id;
SELECT id FROM t FORCE INDEX(it) WHERE tenant=8 ORDER BY id;
```

**失败与重试**　核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`write-first-secondary-collision-commit` · `write-first-none-collision-commit`

### HW-first-force-move-commit

**已有多值唯一键 · 租户在前 / 强制重建 / 释放后移交 / 提交**

B 组 · SCAN · REQ02 REQ05 REQ06 · U26 U27 U20 · C06 M01 M02 M03 · 8.0.22-F010

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
```

**A 待发语句**

```sql
ALTER TABLE t FORCE, ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B START TRANSACTION`
2. `B SAVEPOINT before_write`
3. `B UPDATE t SET j=JSON_ARRAY_APPEND(j,'$.a',2) WHERE id=2 〔先核旧 um 拒绝 1062，原两行不变，确认事务仍有效〕`
4. `B UPDATE t SET j=JSON_REMOVE(j,'$.a[1]') WHERE id=1`
5. `B UPDATE t SET j=JSON_SET(j,'$.a[0]',2) WHERE id=2`
6. `B SELECT id,tenant,CAST(j->'$.a' AS CHAR) FROM t IGNORE INDEX(um) ORDER BY id 〔应得 [[1, 7, "[1]"], [2, 7, "[2, 5]"]]〕`
7. `B COMMIT`

**终态**　保留全部已提交行，要求受支持的 DDL 成功，不能把业务端拒绝传给 A。 按 id、tenant、数组核 [[1, 7, '[1]'], [2, 7, '[2, 5]']]。成员→全租户有序主键 {1: [1], 2: [2], 3: [], 4: [], 5: [2], 6: []}。复合键按上述行账再分租户核。空数组仍在基表，重复元素不重复返回主键。

**判定前必查**　保留原 JSON 及数组次序。按完整键展开后，逐成员比对所有主键和重数。核已释放成员、冲突成员、空数组行与跨租户复用。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。 原结构索引 PRIMARY um，生效后索引 PRIMARY um。 生效后分别制造单键冲突 um。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
SELECT t.id,t.tenant,x.pos,x.v FROM t FORCE INDEX(PRIMARY) JOIN JSON_TABLE(t.j,'$.a[*]' COLUMNS(pos FOR ORDINALITY,v INT PATH '$')) AS x ON TRUE ORDER BY t.id,x.pos;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
```

**失败与重试**　核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`write-first-force-move-commit` · `write-first-none-move-commit`

### HW-first-force-move-savepoint

**已有多值唯一键 · 租户在前 / 强制重建 / 释放后移交 / 撤销至保存点**

B 组 · SCAN · REQ02 REQ05 REQ06 · U26 U27 U09 · C06 M01 M02 M03 · 8.0.22-F010

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
```

**A 待发语句**

```sql
ALTER TABLE t FORCE, ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B START TRANSACTION`
2. `B SAVEPOINT before_write`
3. `B UPDATE t SET j=JSON_ARRAY_APPEND(j,'$.a',2) WHERE id=2 〔先核旧 um 拒绝 1062，原两行不变，确认事务仍有效〕`
4. `B UPDATE t SET j=JSON_REMOVE(j,'$.a[1]') WHERE id=1`
5. `B UPDATE t SET j=JSON_SET(j,'$.a[0]',2) WHERE id=2`
6. `B SELECT id,tenant,CAST(j->'$.a' AS CHAR) FROM t IGNORE INDEX(um) ORDER BY id 〔应得 [[1, 7, "[1]"], [2, 7, "[2, 5]"]]〕`
7. `B ROLLBACK TO SAVEPOINT before_write`
8. `B COMMIT`

**终态**　保留全部已提交行，要求受支持的 DDL 成功，不能把业务端拒绝传给 A。 按 id、tenant、数组核 [[1, 7, '[1, 2]'], [2, 7, '[4, 5]']]。成员→全租户有序主键 {1: [1], 2: [1], 3: [], 4: [2], 5: [2], 6: []}。复合键按上述行账再分租户核。空数组仍在基表，重复元素不重复返回主键。

**判定前必查**　保留原 JSON 及数组次序。按完整键展开后，逐成员比对所有主键和重数。核已释放成员、冲突成员、空数组行与跨租户复用。核撤销范围、同笔合法行及回滚后空档。旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。 原结构索引 PRIMARY um，生效后索引 PRIMARY um。 生效后分别制造单键冲突 um。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
SELECT t.id,t.tenant,x.pos,x.v FROM t FORCE INDEX(PRIMARY) JOIN JSON_TABLE(t.j,'$.a[*]' COLUMNS(pos FOR ORDINALITY,v INT PATH '$')) AS x ON TRUE ORDER BY t.id,x.pos;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
```

**失败与重试**　核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`write-first-force-move-savepoint` · `write-first-none-move-savepoint`

### HC06-solo-REP-COMMIT

**释放未提交成员时争用 · 成员单键 / RR / COMMIT**

C 组 · SCAN · REQ02 REQ06 · U15 U38 U42 · C06 M16 · 8.0.22-F010

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
```

**A 待发语句**

```sql
ALTER TABLE t FORCE, ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B SET TRANSACTION ISOLATION LEVEL REPEATABLE READ`
2. `B START TRANSACTION`
3. `B UPDATE t SET j=JSON_REMOVE(j,'$.a[1]') WHERE id=1`
4. `C SET innodb_lock_wait_timeout=1`
5. `C SET TRANSACTION ISOLATION LEVEL REPEATABLE READ`
6. `O 下一步 C 异步发出，等待期间取证持锁方、um、事务与等待类型。C 首次请求限 1 秒，超时后确认已结束`
7. `C INSERT INTO t VALUES(3,7,'{"a":[2]}') 〔参考错误 1205，保留诊断〕`
8. `B COMMIT`
9. `C INSERT INTO t VALUES(3,7,'{"a":[2]}')`

**终态**　首轮须证实等待 um 记录，排除元数据锁。第二次插入在 B 结束后独立提交。仅 1=[1]、2=[4,5]、3=[2]。保留全部已提交行，要求受支持的 DDL 成功，不能把业务端拒绝传给 A。

**判定前必查**　保留原 JSON 及数组次序。按完整键展开后，逐成员比对所有主键和重数。核已释放成员、冲突成员、空数组行与跨租户复用。核撤销范围、同笔合法行及回滚后空档。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY um，生效后索引 PRIMARY um。 生效后分别制造单键冲突 um。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
SELECT t.id,t.tenant,x.pos,x.v FROM t FORCE INDEX(PRIMARY) JOIN JSON_TABLE(t.j,'$.a[*]' COLUMNS(pos FOR ORDINALITY,v INT PATH '$')) AS x ON TRUE ORDER BY t.id,x.pos;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
```

**失败与重试**　核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`wait-solo-REP-COMMIT`

### HC06-solo-REP-ROLLBACK

**释放未提交成员时争用 · 成员单键 / RR / ROLLBACK**

C 组 · SCAN · REQ02 REQ06 · U15 U38 U42 · C06 M16 · 8.0.22-F010

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
```

**A 待发语句**

```sql
ALTER TABLE t FORCE, ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B SET TRANSACTION ISOLATION LEVEL REPEATABLE READ`
2. `B START TRANSACTION`
3. `B UPDATE t SET j=JSON_REMOVE(j,'$.a[1]') WHERE id=1`
4. `C SET innodb_lock_wait_timeout=1`
5. `C SET TRANSACTION ISOLATION LEVEL REPEATABLE READ`
6. `O 下一步 C 异步发出，等待期间取证持锁方、um、事务与等待类型。C 首次请求限 1 秒，超时后确认已结束`
7. `C INSERT INTO t VALUES(3,7,'{"a":[2]}') 〔参考错误 1205，保留诊断〕`
8. `B ROLLBACK`
9. `C INSERT INTO t VALUES(3,7,'{"a":[2]}') 〔参考错误 1062，保留诊断〕`

**终态**　首轮须证实等待 um 记录，排除元数据锁。第二次插入在 B 结束后独立提交。复用被拒，1=[1,2]、2=[4,5]，无 3。保留全部已提交行，要求受支持的 DDL 成功，不能把业务端拒绝传给 A。

**判定前必查**　保留原 JSON 及数组次序。按完整键展开后，逐成员比对所有主键和重数。核已释放成员、冲突成员、空数组行与跨租户复用。核撤销范围、同笔合法行及回滚后空档。按实际提交与发布先后验快照、锁释放及非冲突通道。 原结构索引 PRIMARY um，生效后索引 PRIMARY um。 生效后分别制造单键冲突 um。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
SELECT t.id,t.tenant,x.pos,x.v FROM t FORCE INDEX(PRIMARY) JOIN JSON_TABLE(t.j,'$.a[*]' COLUMNS(pos FOR ORDINALITY,v INT PATH '$')) AS x ON TRUE ORDER BY t.id,x.pos;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 3 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
```

**失败与重试**　核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`wait-solo-REP-ROLLBACK`

## 核对空数组、重数、语句失败后的状态和历史行

### HW-first-secondary-remove-commit

**已有多值唯一键 · 租户在前 / 另建普通键 / 清空数组 / 提交**

B 组 · SCAN · REQ02 REQ05 REQ06 · U29 U20 · C06 M01 M02 M03 · 8.0.22-F010

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
```

**A 待发语句**

```sql
ALTER TABLE t ADD INDEX it(tenant), ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B START TRANSACTION`
2. `B SAVEPOINT before_write`
3. `B UPDATE t SET j=JSON_SET(j,'$.a',JSON_ARRAY()) WHERE id=1`
4. `B SELECT id,tenant,CAST(j->'$.a' AS CHAR) FROM t IGNORE INDEX(um) ORDER BY id 〔应得 [[1, 7, "[]"], [2, 7, "[4, 5]"]]〕`
5. `B COMMIT`

**终态**　保留全部已提交行，要求受支持的 DDL 成功，不能把业务端拒绝传给 A。 按 id、tenant、数组核 [[1, 7, '[]'], [2, 7, '[4, 5]']]。成员→全租户有序主键 {1: [], 2: [], 3: [], 4: [2], 5: [2], 6: []}。复合键按上述行账再分租户核。空数组仍在基表，重复元素不重复返回主键。

**判定前必查**　保留原 JSON 及数组次序。按完整键展开后，逐成员比对所有主键和重数。核已释放成员、冲突成员、空数组行与跨租户复用。 原结构索引 PRIMARY um，生效后索引 PRIMARY um it。 生效后分别制造单键冲突 um。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
SELECT t.id,t.tenant,x.pos,x.v FROM t FORCE INDEX(PRIMARY) JOIN JSON_TABLE(t.j,'$.a[*]' COLUMNS(pos FOR ORDINALITY,v INT PATH '$')) AS x ON TRUE ORDER BY t.id,x.pos;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 3 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 6 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(it) WHERE tenant=7 ORDER BY id;
SELECT id FROM t FORCE INDEX(it) WHERE tenant=7 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=8 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=8 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(it) WHERE tenant=8 ORDER BY id;
SELECT id FROM t FORCE INDEX(it) WHERE tenant=8 ORDER BY id;
```

**失败与重试**　核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`write-first-secondary-remove-commit` · `write-first-none-remove-commit`

### HQ-first-1-empty

**租户在前唯一 · 空数组 / 仅按租户读取**

C 组 · SCAN · REQ02 REQ05 · U20 U29 U32 · M05 M07 · 8.0.29-F110 BUG-113557 BUG-118299

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
```

**A 待发语句**

```sql
ALTER TABLE t FORCE, ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B INSERT INTO t VALUES(3,7,'{"a":[]}')`
2. `O 核 B 已提交，A 处于重建中。无 DDL 对照也做相同读回`

**终态**　应有 1、2、3 各一次，tenant=7 总数为 3。1、2 保持原数组，3 保持插入文档或 SQL NULL。只按租户查询时不得按成员计数；不以 DISTINCT 掩盖重复。若无 DDL 已有差异，单列既有读路径问题。

**判定前必查**　仅查 tenant=7 时应返回 [1,2,3] 各一次。按默认、主键、um 逐项比较，严禁用 DISTINCT 遮掉重复。 原结构索引 PRIMARY um，生效后索引 PRIMARY um。 生效后分别制造单键冲突 um。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 ORDER BY id;
EXPLAIN SELECT COUNT(*) FROM t FORCE INDEX(PRIMARY) WHERE tenant=7;
SELECT COUNT(*) FROM t FORCE INDEX(PRIMARY) WHERE tenant=7;
EXPLAIN SELECT id FROM t  WHERE tenant=7 ORDER BY id;
SELECT id FROM t  WHERE tenant=7 ORDER BY id;
EXPLAIN SELECT COUNT(*) FROM t  WHERE tenant=7;
SELECT COUNT(*) FROM t  WHERE tenant=7;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
EXPLAIN SELECT COUNT(*) FROM t FORCE INDEX(um) WHERE tenant=7;
SELECT COUNT(*) FROM t FORCE INDEX(um) WHERE tenant=7;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
```

**失败与重试**　核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`prefix-first-1-empty` · `natural-first-1-auto-rows`

### HQ-first-0-empty

**租户在前普通 · 空数组 / 仅按租户读取**

C 组 · SCAN · REQ02 REQ05 · U20 U29 U32 · M05 M07 · 8.0.29-F110 BUG-113557 BUG-118299

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
```

**A 待发语句**

```sql
ALTER TABLE t FORCE, ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B INSERT INTO t VALUES(3,7,'{"a":[]}')`
2. `O 核 B 已提交，A 处于重建中。无 DDL 对照也做相同读回`

**终态**　应有 1、2、3 各一次，tenant=7 总数为 3。1、2 保持原数组，3 保持插入文档或 SQL NULL。只按租户查询时不得按成员计数；不以 DISTINCT 掩盖重复。若无 DDL 已有差异，单列既有读路径问题。

**判定前必查**　仅查 tenant=7 时应返回 [1,2,3] 各一次。按默认、主键、um 逐项比较，严禁用 DISTINCT 遮掉重复。 原结构索引 PRIMARY um，生效后索引 PRIMARY um。 生效后分别制造单键冲突 PRIMARY。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE tenant=7 ORDER BY id;
EXPLAIN SELECT COUNT(*) FROM t FORCE INDEX(PRIMARY) WHERE tenant=7;
SELECT COUNT(*) FROM t FORCE INDEX(PRIMARY) WHERE tenant=7;
EXPLAIN SELECT id FROM t  WHERE tenant=7 ORDER BY id;
SELECT id FROM t  WHERE tenant=7 ORDER BY id;
EXPLAIN SELECT COUNT(*) FROM t  WHERE tenant=7;
SELECT COUNT(*) FROM t  WHERE tenant=7;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
EXPLAIN SELECT COUNT(*) FROM t FORCE INDEX(um) WHERE tenant=7;
SELECT COUNT(*) FROM t FORCE INDEX(um) WHERE tenant=7;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
```

**失败与重试**　核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`prefix-first-0-empty` · `natural-first-0-auto-rows`

### HR-UNSIGNED-2-6

**REPLACE 数组顺序 · UNSIGNED [2,6]**

B 组 · SCAN · REQ02 REQ07 · U24 U43 · M10 · BUG-109544

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
```

**A 待发语句**

```sql
ALTER TABLE t FORCE, ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B REPLACE INTO t VALUES(3,7,'{"a":[2,6]}')`
2. `B 无论成功或报错，先留诊断，再查 SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id`
3. `C 确认 B 结束后独立提交 INSERT INTO t VALUES(9,7,'{"a":[9]}')`

**终态**　先做无 DDL 同序对照。若成功，除标记外仅 2、3，5 归 2，成员 2、6 归 3。 若失败，原 1、2 及数组逐值不变，3 不可见。标记 9 一份。未预期的 1032 单列 REVIEW 并核原子性；异常或提交未知按停止规则处理。#109544 官方判定 Not a Bug。

**判定前必查**　保留原 JSON 及数组次序。按完整键展开后，逐成员比对所有主键和重数。核已释放成员、冲突成员、空数组行与跨租户复用。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。逐条核影响行、警告、跳过/替换对象与关联副作用次数。 原结构索引 PRIMARY um，生效后索引 PRIMARY um。 生效后分别制造单键冲突 um。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
SELECT t.id,t.tenant,x.pos,x.v FROM t FORCE INDEX(PRIMARY) JOIN JSON_TABLE(t.j,'$.a[*]' COLUMNS(pos FOR ORDINALITY,v INT PATH '$')) AS x ON TRUE ORDER BY t.id,x.pos;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 9 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 9 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 9 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 9 MEMBER OF (j->'$.a') ORDER BY id;
```

**失败与重试**　核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`replace-UNSIGNED-2-6`

### HR-UNSIGNED-6-2

**REPLACE 数组顺序 · UNSIGNED [6,2]**

B 组 · SCAN · REQ02 REQ07 · U24 U43 · M10 · BUG-109544

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
```

**A 待发语句**

```sql
ALTER TABLE t FORCE, ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B REPLACE INTO t VALUES(3,7,'{"a":[6,2]}')`
2. `B 无论成功或报错，先留诊断，再查 SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id`
3. `C 确认 B 结束后独立提交 INSERT INTO t VALUES(9,7,'{"a":[9]}')`

**终态**　先做无 DDL 同序对照。若成功，除标记外仅 2、3，5 归 2，成员 2、6 归 3。 若失败，原 1、2 及数组逐值不变，3 不可见。标记 9 一份。未预期的 1032 单列 REVIEW 并核原子性；异常或提交未知按停止规则处理。#109544 官方判定 Not a Bug。

**判定前必查**　保留原 JSON 及数组次序。按完整键展开后，逐成员比对所有主键和重数。核已释放成员、冲突成员、空数组行与跨租户复用。失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。逐条核影响行、警告、跳过/替换对象与关联副作用次数。 原结构索引 PRIMARY um，生效后索引 PRIMARY um。 生效后分别制造单键冲突 um。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
SELECT t.id,t.tenant,x.pos,x.v FROM t FORCE INDEX(PRIMARY) JOIN JSON_TABLE(t.j,'$.a[*]' COLUMNS(pos FOR ORDINALITY,v INT PATH '$')) AS x ON TRUE ORDER BY t.id,x.pos;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 4 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 5 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 6 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 9 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE 9 MEMBER OF (j->'$.a') ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 9 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t FORCE INDEX(um) WHERE 9 MEMBER OF (j->'$.a') ORDER BY id;
```

**失败与重试**　核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。

**仅清理本例自建对象**　`DROP TABLE t`

**历史参考**　`replace-UNSIGNED-6-2`

### HI-instant-abort

**即时列历史行与显式值混排 · instant / 整笔撤销**

D 组 · SCAN · REQ02 REQ07 · U03 U04 U08 · 原条目推导 · 8.0.22-F015 8.0.32-F005

**独立初态**

```sql
CREATE TABLE t(id INT PRIMARY KEY,a INT UNIQUE,b INT) ENGINE=InnoDB;
INSERT INTO t VALUES(1,10,100),(2,20,200);
ALTER TABLE t ADD COLUMN v INT DEFAULT 7, ALGORITHM=INSTANT;
INSERT INTO t VALUES(4,40,400,8);
```

**A 待发语句**

```sql
ALTER TABLE t FORCE, ALGORITHM=INPLACE, LOCK=NONE;
```

**会话顺序**

1. `B START TRANSACTION`
2. `B UPDATE t SET v=17 WHERE id=1`
3. `B INSERT INTO t VALUES(3,10,300,11) 〔旧 a 拒绝 1062〕`
4. `B ROLLBACK`
5. `C INSERT INTO t(id,a,b) VALUES(9,90,900)`

**终态**　保留全部已提交行，要求受支持的 DDL 成功，不能把业务端拒绝传给 A。 按 id=1、2、4、9，v=7、7、8、7。3 不存在，a=10 只归 1。核原列顺序/default 和实际重建。

**判定前必查**　按 id 对比 v 的历史默认值、显式值和撤销值；同列物化对照必须相同。核撤销范围、同笔合法行及回滚后空档。 原结构索引 PRIMARY a，生效后索引 PRIMARY a。 生效后分别制造单键冲突 a。按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。

**新连接读回**

```sql
SHOW CREATE TABLE t;
SHOW INDEX FROM t;
SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a=10 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a=10 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(a) WHERE a=10 ORDER BY id;
SELECT id FROM t FORCE INDEX(a) WHERE a=10 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a=90 ORDER BY id;
SELECT id FROM t FORCE INDEX(PRIMARY) WHERE a=90 ORDER BY id;
EXPLAIN SELECT id FROM t FORCE INDEX(a) WHERE a=90 ORDER BY id;
SELECT id FROM t FORCE INDEX(a) WHERE a=90 ORDER BY id;
```

**失败与重试**　核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。

**仅清理本例自建对象**　`DROP TABLE t`
