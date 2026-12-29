# MySQL 历史因子手工验证计划

[因子表](factors.tsv)中的 C01 至 C06、V01 至 V09 均未执行。8.0.22 是基线，C01 至 C06 需另证实并发窗口。V01 在基线只记版本门槛，V02 只准备升级前样本，V03、V04 可取基线对照。后续版本及兼容产品分开记账。报告编号只标明设计来源。

## 隔离、同步与取证

每个变体用一次性本地实例。示例库名每轮换唯一后缀，创建遇到同名立即停止。初始化连接执行第一句，参与会话各执行其余语句。每轮保存构建号、连接号、语句起止时间、错误码、键名、受影响行数和提交回执。

```sql
CREATE DATABASE hist_r01 CHARACTER SET utf8mb4;
USE hist_r01;
SET SESSION lock_wait_timeout=8, SESSION innodb_lock_wait_timeout=5;
SELECT VERSION(), CONNECTION_ID(), @@sql_mode, @@autocommit;
```

各 SQL 块按会话注释拆开发送，遇到异步语句就按下文的观察条件切换连接，避免把整段交给同一客户端顺序运行。使用独立的观察连接初始化，终态核对时重新连接。使用自动提交，显式事务除外。最多四个连接，A 异步执行 DDL，B、C 写入，O 观察。每个等待点限 5 秒，每 50 毫秒检查一次，每个变体最多三轮，每轮客户端限 30 秒。V02 升级另限 10 分钟。超时或中止先放开测试暂停点，撤销本轮未提交事务，取消本轮未完成请求并核对连接退出。连接超时不代表事务已回滚。若提交回执丢失，等本轮请求终止后用新连接核对行和索引，单独标记“提交状态待核”，不自动重发。已提交 DML 及 DDL 用销毁该轮隔离副本恢复，不对已有库做清理。

O 将 `@a` 赋为 A 的连接号，如 `SET @a=123` 中的 123 应替换为本轮实值，按[阶段事件](https://dev.mysql.com/doc/refman/8.0/en/innodb-performance-schema.html)采样。若未采集，可用测试构建提供的有超时暂停点和任务日志。没有阶段证据就记“未观测”。

```sql
SELECT t.PROCESSLIST_ID,s.EVENT_ID,s.EVENT_NAME,s.WORK_COMPLETED
FROM performance_schema.threads t
JOIN performance_schema.events_stages_current s USING(THREAD_ID)
WHERE t.PROCESSLIST_ID=@a AND s.EVENT_NAME LIKE 'stage/innodb/alter table%';
```

C01 至 C06 的“构建中”要求在扫描、排序或建树开始后发写，写入返回后再次确认同一 DDL 仍处于构建期，或由暂停点证明。先跑无写对照。窗口太短时，可用预处理批次预填最多 5 万行，主键和各业务键用 1000 起连续值，JSON 的 a 属性用对应单元素数组，避免与样本冲突。仅有请求重叠、写操作排队到发布后，均记“未命中”。显式算法或锁模式被拒记“不适用”，不降级重试。精确回放时序需另有回放证据。

C01 至 C06 每轮完成后换新会话读 `SHOW CREATE TABLE t`、`SHOW INDEX FROM t` 和 `SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id`，按实际提交对账。对每个已发布键，用相同谓词分别强制该键与主键查有序主键列表，保留 `EXPLAIN`。计划未走指定键时只记录结果。失败后核对旧约束仍生效、新键未残留。下文列出各例的额外判据和恢复点。

建议为每轮保留一张时序表。各事件使用同一观察端的单调时钟，线程号由本轮握手结果映射。不同连接的事件编号不能直接排列先后。

| 取证时刻 | 保留内容 | 用途 |
|---|---|---|
| 发出改表前 | 原定义、主键清单、旧约束和样本值 | 排除已有冲突 |
| 写请求发出与返回 | 两侧阶段快照、事务边界、写入结果 | 区分成功写入、提前拒绝和等待 |
| 日志应用与发布 | 阶段切换、锁等待对象、错误归属 | 区分回放失败和写侧失败 |
| 所有连接结束后 | 新连接回读、索引清单、执行计划 | 排除旧快照或读取路径相同造成的误判 |

用同一份原始样本分出串行对照、并发提交、并发撤销三组。每次只改变一个条件。额外填充行不计入下文给出的样本行数，另对照完整主键清单核实没有丢行。若没有专用测试暂停点，不设置全局锁来模拟建树。

## C01 无冲突插入与在线重建

```sql
CREATE TABLE t(id INT PRIMARY KEY,k INT,j JSON,
  UNIQUE KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
INSERT INTO t VALUES (1,10,'{"a":[1,2]}'),(2,20,'{"a":[4,5]}');
-- A
ALTER TABLE t FORCE, ALGORITHM=INPLACE, LOCK=NONE;
-- B
INSERT INTO t VALUES (3,30,'{"a":[6]}');
```

构建前确认主键 3 和成员 6 均空闲。B 在构建中提交，另轮移除建表时的 um。两轮都应保留三条样本且 3 仅一次。遇 1062 分别定位 A、B 和错误键。若 A 报错而 B 已提交，仍应在旧结构中读到 3。若 B 报错，保存错误前后的主键列表，排查是否复用了之前的样本。[115511 的修复说明](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-41.html)还涉及释放页锁存器，普通重叠不能证明命中了该细节。回滚对照将 B 包在事务内撤销，只留下 1、2。

## C02 新唯一键的临时重复

```sql
CREATE TABLE t(id INT PRIMARY KEY,a INT UNIQUE,b INT) ENGINE=InnoDB;
INSERT INTO t VALUES (1,10,100),(2,20,200);
-- A
ALTER TABLE t ADD UNIQUE KEY un(b), ALGORITHM=INPLACE, LOCK=NONE;
-- B
START TRANSACTION;
SAVEPOINT s;
INSERT INTO t VALUES (3,30,100);
UPDATE t SET b=300 WHERE id=3;
COMMIT;
```

B 在构建中完成。另轮在 INSERT 后先提交，再独立改键，或把 UPDATE 换为 `ROLLBACK TO s`，或保留重复直到校验。改成 a=10 时旧键应先拒绝，B 回滚。若新键提前拦截，停止依赖该写入的后续步骤。

同事务和跨事务改键成功后 100 属于 1，300 属于 3，保存点撤销后无 3。[上游在线日志回放](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-limitations.html)可因瞬时重复返回 1062。产品是否承诺按最终态判重、何时拦截和失败方均待确认。持续重复不得发布有效唯一键或静默丢行。若重复已提交且 DDL 失败，在副本内修正 3 的 b 为 300 后重试一次。

若要判定重复是否进入过回放，须将写入、改键所在的日志批次同回放轨迹关联。即使两次提交都早于建键完成，也可能已在同一批中合并。证据只够确认写入重叠时，回放结论保留为空。

## C03 等价唯一键与删除重插

```sql
CREATE TABLE t(id INT PRIMARY KEY,k INT,UNIQUE KEY u1(k)) ENGINE=InnoDB;
INSERT INTO t VALUES (1,10),(2,20);
-- A
ALTER TABLE t ADD UNIQUE KEY u2(k), ALGORITHM=INPLACE, LOCK=NONE;
-- B
START TRANSACTION;
DELETE FROM t WHERE id=1;
INSERT INTO t VALUES (3,10);
COMMIT;
```

B 在构建中执行，另试重插原主键 1，或用 `UPDATE t SET k=30 WHERE id=1` 替代删除再插 3。记录 A 对等价键的警告。改表结束先在 A 上执行 `SHOW WARNINGS`，再执行其他查询。若目标版本拒绝等价定义，保留旧键的回读结果，双键比较记为不适用。发布后按 u1、u2 查询 k=10，均应仅指向最后提交的拥有者，迁移轮 k=30 指向 1。将提交换成回滚，两键均只应将 10 指向 1，3 不可见。

## C04 可空复合键的三会话回滚

```sql
CREATE TABLE t(id INT PRIMARY KEY,a INT,b INT) ENGINE=InnoDB;
INSERT INTO t VALUES (1,10,NULL);
-- A
ALTER TABLE t ADD UNIQUE KEY u(a,b), ALGORITHM=INPLACE, LOCK=NONE;
-- B
START TRANSACTION;
DELETE FROM t WHERE id=1;
-- C
INSERT INTO t VALUES (3,10,NULL);
-- B
ROLLBACK;
```

按[报告 116502](https://bugs.mysql.com/bug.php?id=116502)分两次暂停 A。建树中等 B 删除返回，放行到该删除日志已应用且尚未发布，再等 C 自动提交，B 回滚后放行 A。仅看到 log apply 开始不足以判定结束。若 C 阻塞，按时解锁并标记未命中，单列实际提交顺序。

两处键值同步换成 (NULL,10)、(NULL,NULL) 和 (10,20)。含 NULL 时，按 `a <=> 10 AND b IS NULL` 或相应空值安全谓词应读到 1、3，建键应成功。全非空时，若 3 已提交且 1 恢复，建键必须失败。C 若被拒绝则只剩 1，核对拒绝方后丢弃副本。

## C05 生成列旧值释放与复用

```sql
CREATE TABLE t(id INT PRIMARY KEY,n INT,
  g INT GENERATED ALWAYS AS (ABS(n)) VIRTUAL) ENGINE=InnoDB;
INSERT INTO t(id,n) VALUES (1,-7),(2,9);
-- A
ALTER TABLE t ADD UNIQUE KEY ug(g), ALGORITHM=INPLACE, LOCK=NONE;
-- B
START TRANSACTION;
SAVEPOINT p;
UPDATE t SET n=NULL WHERE id=1;
SAVEPOINT q;
UPDATE t SET n=7 WHERE id=2;
COMMIT;
```

构建中执行 B，另轮换 STORED。按主键扫描逐行计算 ABS(n)，与 ug 上 g=7、g=9、g IS NULL 对照。提交后依次应为 2、空、1。在提交前分别 `ROLLBACK TO p` 或 `ROLLBACK TO q`，前者恢复两原值，后者保留 1 为空且 2 为 9。另轮保留 -7 并改第二行为 7，按 C02 持续重复判定。

## C06 已有多值唯一索引的成员迁移

沿用 C01 含 um 的建表与两行初值。A 分轮执行 C01 的 FORCE 或下列普通建键。B 在构建中先单独验证追加冲突并等待 1062，再开启迁移事务。

```sql
-- A
ALTER TABLE t ADD INDEX ik(k), ALGORITHM=INPLACE, LOCK=NONE;
-- B
UPDATE t SET j=JSON_ARRAY_APPEND(j,'$.a',2) WHERE id=2;
START TRANSACTION;
UPDATE t SET j=JSON_REMOVE(j,'$.a[1]') WHERE id=1;
UPDATE t SET j=JSON_SET(j,'$.a[0]',2) WHERE id=2;
COMMIT;
-- O 等 A 与 B 结束后核对
SELECT t.id,x.v FROM t FORCE INDEX(PRIMARY)
JOIN JSON_TABLE(t.j,'$.a[*]' COLUMNS(v INT PATH '$')) AS x ON TRUE
ORDER BY t.id,x.v;
SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a') ORDER BY id;
```

提交后 1 持有 [1]，2 持有 [2,5]，成员 4 消失。成员探针轮换 1、2、4、5，对照数组展开。改为回滚后 2 仍归 1。另在无 um 的 C01 表上执行 `ALTER TABLE t ADD UNIQUE KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY))), ALGORITHM=INPLACE, LOCK=NONE`。这是拒绝对照，[上游新建多值索引要求 COPY](https://dev.mysql.com/doc/refman/8.0/en/create-index.html)，8.0.22 预期 1846，核对未留下 um。兼容产品若接受，另核实算法和锁策略。

若改用直接存放数组的 JSON 列，建表表达式、变更路径和成员查询须一起调整。单独保存优化器是否以成员条件定位记录。强制索引后若仍然全表扫描，无法据此证明成员索引内容正确。

## V01 集合运算 CTE 二次引用

[8.0.31 起支持两种运算](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-31.html)。单会话先把末句改为 `SELECT k FROM q ORDER BY k` 取基数，再原样运行。无持久对象，结束只读事务即可。

```sql
WITH l(k) AS (SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 1
              UNION ALL SELECT 2 UNION ALL SELECT 2 UNION ALL SELECT 3),
     r(k) AS (SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 4),
     q AS (SELECT k FROM l INTERSECT ALL SELECT k FROM r)
SELECT a.k,COUNT(*) FROM q a JOIN q b ON b.k=a.k GROUP BY a.k ORDER BY a.k;
```

等值自连接每个值的行数为原频数平方。交集 ALL 返回 (1,4)，去重为 (1,1)。换 EXCEPT ALL 应为 (1,1)、(2,4)、(3,1)，去重仅 (2,1)、(3,1)。交集右侧加 WHERE FALSE 应为空。若首个结果已经有误，先标记集合计算差异。只有单次取数正确而自连接不同，才归入重复引用差异。对照[8.4.0 的二次引用修复](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-0.html)。

## V02 旧版瞬时加列后升级

```sql
-- 8.0.22
CREATE TABLE t(id INT PRIMARY KEY,n INT NULL) ENGINE=InnoDB;
INSERT INTO t VALUES (1,NULL);
ALTER TABLE t ADD COLUMN a INT DEFAULT 7, ALGORITHM=INSTANT;
INSERT INTO t VALUES (2,2,8);
-- 仅在升级成功的新副本
INSERT INTO t VALUES (3,NULL,9);
ALTER TABLE t ADD COLUMN b INT DEFAULT 11, ALGORITHM=INSTANT;
INSERT INTO t VALUES (4,4,10,12);
SELECT * FROM t ORDER BY id;
ALTER TABLE t FORCE, ALGORITHM=INPLACE;
SELECT * FROM t ORDER BY id;
```

停写后保存旧实例冷快照，仅在克隆副本按受支持路径升级到具备行版本的目标版，如 [8.0.31](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-31.html)。逻辑导入会丢失物理初态。升级完成前禁止继续写。各阶段按 NAME='hist_r01/t' 读取 [INNODB_TABLES](https://dev.mysql.com/doc/refman/8.0/en/information-schema-innodb-tables-table.html) 的 INSTANT_COLS，8.0.29 起另查 TOTAL_ROW_VERSIONS，观察再次加列后递增、重建后归零。前 3 行 b=11，首行 n 仍为空且 a=7，第四行 b=12。目标版全新建表重跑对照。失败丢弃升级副本，从旧快照另起，禁止原目录降级。

## V03 待决删表与第三会话选库

只允许删除本轮新建的空测试表。另建空库 hist_alt_r01。C 用未选库的新连接，跳过通用初始化里的 USE。分别比较驱动直发、交互客户端默认设置和关闭自动补全的耗时。

```sql
CREATE DATABASE hist_alt_r01;
CREATE TABLE t(id INT PRIMARY KEY) ENGINE=InnoDB;
-- A
START TRANSACTION;
SELECT * FROM t;
-- B
DROP TABLE hist_r01.t;
-- O
SELECT t.PROCESSLIST_ID,m.LOCK_TYPE,m.LOCK_STATUS
FROM performance_schema.metadata_locks m
JOIN performance_schema.threads t ON t.THREAD_ID=m.OWNER_THREAD_ID
WHERE m.OBJECT_TYPE='TABLE' AND m.OBJECT_SCHEMA='hist_r01' AND m.OBJECT_NAME='t';
-- C
USE hist_r01;
SELECT DATABASE();
-- A
ROLLBACK;
```

O 确认 A 已获锁、B 独占锁 PENDING 后才让 C 选库，另轮选备用库或省略 B。C 应能独立完成。发出后最迟 2 秒由 A 回滚，区分释放前返回、释放后返回与超时。B 成功后表应消失，两库仍可选，B 未执行时空表仍在。若仅交互客户端受阻，分开登记选库响应和客户端获取表列清单的耗时，避免把补全查询等待算到服务端选库。记录客户端与服务端版本，对照[报告 115706](https://bugs.mysql.com/bug.php?id=115706)，禁用自动补全可用 `mysql -A`。重建空表或丢弃本轮副本。

## V04 零长度字符串的值与元数据

单会话在空库依次运行，先用支持列元数据的客户端保存原查询类型码、长度及字符集，再核对派生表落地。

```sql
SELECT '' AS a UNION SELECT '' AS b;
CREATE TABLE t ENGINE=InnoDB AS
  SELECT * FROM (SELECT '' AS a UNION SELECT '' AS b) d;
SHOW CREATE TABLE t;
SHOW FULL COLUMNS FROM t;
SELECT COUNT(*),COUNT(a),MIN(OCTET_LENGTH(a)),MAX(CHAR_LENGTH(a)) FROM t;
```

默认应为 (1,1,0,0)，两处改 UNION ALL 应为 (2,2,0,0)。另将两个常量均改成 `CAST('' AS CHAR(4))` 观察声明宽度。按[8.4.0 修复说明](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/news-8-4-0.html)，原始 UNION 的目标类型为 VARCHAR(0)。8.0.22 单独记录 CHAR(0) 或 VARCHAR(0)，不从空串显示反推类型。客户端报告的字节宽度、建表定义中的字符宽度和实际空串长度分别保留。若直接查询和落地列只有类型不同，标为元数据差异，单独报告是否有值被转换成空值。每轮保存建表定义后弃用该库，换新副本重跑。

## V05 字符数组与字符集转换

使用本页开头的隔离和限时规则。V05 至 V09 都是设计，尚未在本地执行。每个变体建新库，保存结果后弃用副本。

```sql
CREATE TABLE t(id INT PRIMARY KEY, label VARCHAR(20), j JSON,
  KEY um((CAST(j->'$.a' AS CHAR(12) ARRAY)))) DEFAULT CHARSET=utf8mb4;
INSERT INTO t VALUES(1,'x','{"a":["树","x"]}'),(2,'X','{"a":["X"]}');
SHOW CREATE TABLE t;
EXPLAIN FORMAT=TREE SELECT id FROM t WHERE 'x' MEMBER OF (j->'$.a');
SELECT id FROM t IGNORE INDEX(um) WHERE 'x' MEMBER OF (j->'$.a');
```

在产品声明支持转换的构建中，比较转换前后同一查询与全扫结果。候选变更为 `ALTER TABLE t CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci`。核对普通字符列变化、隐藏键表达式及大小写边界，拒绝时核对原定义。另以二进制字段为对照记录 TREE 中的十六进制显示，不依赖文本格式判定行集。使用发行说明核实目标版本的可见字段。

## V06 存储函数内的成员查询

V06 至 V09 分别使用下列独立初态。每例可用 2 至 1000 条无重叠、自行编号的合成数据调整选择率，每轮只允许一个写入会话。

```sql
CREATE TABLE t(id INT PRIMARY KEY,k INT,j JSON,
  KEY um(k,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
INSERT INTO t VALUES(1,7,'{"a":[1,2]}'),(2,9,'{"a":[2,3]}');
CREATE FUNCTION hits(x INT) RETURNS INT READS SQL DATA
  RETURN (SELECT COUNT(*) FROM t WHERE k=7 AND x MEMBER OF (j->'$.a'));
SELECT hits(2),hits(3),hits(2);
SELECT COUNT(*) FROM t IGNORE INDEX(um) WHERE k=7 AND 2 MEMBER OF (j->'$.a');
```

两行样本预期分别为 (1,0,1) 和 1。保存会话 Handler_read 计数差及已有监控中的内部语句事件。无内部路径证据时只判结果。函数创建若被环境的二进制日志策略拒绝，记录不可执行，不更改全局配置。

## V07 范围代价

沿用 V06 两行表，不创建函数。每轮先加 EXPLAIN，再直接执行及禁用 um 各一次。

```sql
SELECT id FROM t WHERE k=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t WHERE k<8 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
SELECT id FROM t WHERE k>8 AND 2 MEMBER OF (j->'$.a') ORDER BY id;
```

预期主键依次为 1、1、2。分别记录估算行、读行、回表与选键。范围条件位于前导标量列，这组是派生对照，不能证明原单的多值虚拟列范围路径已触发。每种条件最多测五轮，比较相同命中数下中位耗时。

## V08 隐藏列维护与无关投影

V06 建表语句分别保留和去掉 um。初态相同，按以下顺序最多十轮，每轮在独立事务中回滚。每轮 5 秒，总时限 30 秒，超时停止。使用已有的会话和内存计量，缺少计量时保留观察缺口。

```sql
START TRANSACTION;
INSERT INTO t VALUES(3,7,'{"a":[7,8,9]}');
UPDATE t SET j=JSON_ARRAY_APPEND(j,'$.a',5) WHERE id=1;
SELECT id,k FROM t FORCE INDEX(PRIMARY) ORDER BY id;
ROLLBACK;
SELECT id,k FROM t ORDER BY id;
```

事务内三行，回滚后两行。记录两种建表方式在相同数组长度下的执行时间、内存峰值及回落趋势，区分保留缓存与持续增长。无预设门槛时仅报差值。

## V09 构建差异观察

仅使用 V06 两行表和 V07 等值查询作常规功能基线。保存 `SELECT VERSION()`、构建标识、查询结果、所选键和现有日志摘要。标准构建与调试构建单独记账。公开条件不足时保留待核，成功返回不等于覆盖了报告中的内部路径。
