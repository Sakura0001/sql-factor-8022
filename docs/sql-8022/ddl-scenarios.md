# MySQL 8.0.22 DDL 专题对照

[语句目录](README.md) · [本轮审阅](../../reviews/breadth-8022/W02E/assessment.md) · 自编示例，文档级，未执行。

每组用独立的本地空测试库，除明确说明外选用 InnoDB。比较两种建表方式时，各从空库开始。只在一次性测试对象上演练，DDL 可能隐式提交。每轮记录版本、引擎、SQL 模式、警告和对象定义，先取 SHOW WARNINGS 再发其他语句。反例与正常路径分开。

<a id="indexes"></a>
## 索引

**观察点**　核对索引名、键顺序、前缀长度、唯一性和可见性。索引存在和优化器实际选用要分别记录。

```sql
CREATE TABLE idx_t (
  id INT PRIMARY KEY, c VARCHAR(64), body TEXT, n INT,
  UNIQUE KEY uq_c(c), KEY k(c(10),body(16))
) ENGINE=InnoDB;
SHOW INDEX FROM idx_t;
```

- 路径二从建表定义去掉 `, KEY k(c(10),body(16))`，再执行 `CREATE INDEX k ON idx_t(c(10),body(16))`。路径三在同样无 k 的初态执行 `ALTER TABLE idx_t ADD INDEX k(c(10),body(16))`。删索引用 `DROP INDEX k ON idx_t` 或 `ALTER TABLE idx_t DROP INDEX k`。主键走建表或 ALTER TABLE。
- 普通索引的 TEXT 键必须指定前缀。把 body(16) 改为 body 是负例。非二进制字符串前缀按字符，二进制串按字节，最终键长限制按字节。另测多个 NULL 与相同非 NULL 值对唯一键的影响。
- 以已建 k 为初态执行 `ALTER TABLE idx_t ALTER INDEX k INVISIBLE`，再改回 VISIBLE。不可见列从 8.0.23 起才有。普通 InnoDB 二级索引增删不支持 INSTANT。
- 在基本表上分轮尝试 `CREATE INDEX fx ON idx_t ((ABS(n)))`、`CREATE INDEX ord ON idx_t (n DESC,id ASC)`、`CREATE FULLTEXT INDEX ft ON idx_t(body)`。空间索引单独建表 `CREATE TABLE geo_t(g POINT NOT NULL SRID 4326, SPATIAL KEY sp(g)) ENGINE=InnoDB`。用 EXPLAIN 对照谓词，避免由定义推断使用情况。

参考 [CREATE INDEX](https://dev.mysql.com/doc/refman/8.0/en/create-index.html)、[在线 DDL 操作表](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-operations.html)。

<a id="partitioning"></a>
## 分区

**观察点**　分开检查分区定义、边界值落点、显式分区选择和执行计划。交换会互换两侧数据，务必使用空白测试环境。

```sql
CREATE TABLE pt(id INT PRIMARY KEY, v INT) ENGINE=InnoDB
  PARTITION BY RANGE(id) (
    PARTITION p0 VALUES LESS THAN (10),
    PARTITION p1 VALUES LESS THAN MAXVALUE
  );
INSERT INTO pt VALUES (9,1),(10,2);
SELECT * FROM pt PARTITION(p0);
SELECT * FROM pt PARTITION(p1);
```

- 仅建 p0 的变体不要求 MAXVALUE。先尝试单独写入 10 作为越界反例，再用 `ALTER TABLE pt ADD PARTITION (PARTITION p1 VALUES LESS THAN MAXVALUE)` 扩展范围。已有 MAXVALUE 时改试 `ALTER TABLE pt REORGANIZE PARTITION p1 INTO (PARTITION p1a VALUES LESS THAN (20), PARTITION p1b VALUES LESS THAN MAXVALUE)`。
- 交换另起一轮，沿用上方完整初态。建 `CREATE TABLE nt(id INT PRIMARY KEY, v INT) ENGINE=InnoDB` 并写入 `INSERT INTO nt VALUES(8,3)`。执行 `ALTER TABLE pt EXCHANGE PARTITION p0 WITH TABLE nt WITH VALIDATION` 后核对两侧。另轮把 8 换成 10 测区间冲突。WITHOUT VALIDATION 跳过行范围检查，不能据此判断数据合规。
- 对照 `PARTITION BY HASH(id) PARTITIONS 4` 与 `PARTITION BY KEY(id) PARTITIONS 4`，另测 LINEAR 和 COALESCE。RANGE 或 LIST 可配 HASH 或 KEY 子分区。上例若在分区定义列表前加入 `SUBPARTITION BY HASH(v) SUBPARTITIONS 2`，同步改为主键 (id,v)。保留原主键是负例，每个唯一键都须包含分区表达式使用的全部列。用户分区 InnoDB 表与外键不兼容。临时表不能分区。

参考 [RANGE](https://dev.mysql.com/doc/refman/8.0/en/partitioning-range.html)、[分区与唯一键](https://dev.mysql.com/doc/refman/8.0/en/partitioning-limitations-partitioning-keys-unique-keys.html)、[交换前提](https://dev.mysql.com/doc/refman/8.0/en/partitioning-management-exchange.html)。

<a id="foreign-keys"></a>
## 外键

**观察点**　观察父行能否删除、子行是否存在、pid 是否变为 NULL。先确认会话 foreign_key_checks=1。仅操作本轮测试表。

```sql
CREATE TABLE par(id INT PRIMARY KEY) ENGINE=InnoDB;
CREATE TABLE chi(id INT PRIMARY KEY, pid INT NULL, KEY k_pid(pid),
  CONSTRAINT fk_p FOREIGN KEY(pid) REFERENCES par(id) ON DELETE CASCADE
) ENGINE=InnoDB;
INSERT INTO par VALUES (1);
INSERT INTO chi VALUES (11,1);
START TRANSACTION;
DELETE FROM par WHERE id=1;
SELECT * FROM par;
SELECT id,pid FROM chi;
ROLLBACK;
```

- 各轮只替换 CASCADE 为 SET NULL、RESTRICT 或 NO ACTION。前两者对照删除子行和保留子行置空，后两者在 InnoDB 下均为即时限制。若删除报错，记录后仍要核对并回滚。SET NULL 要求子列可空，SET DEFAULT 在手册中受限。8.0.22 有建表成功、删除被引用父行时报 1451 的记录，参见[外键 F3](core/d01br1/topics/15.1-FOREIGN-KEY.md)。更新路径改用 ON UPDATE 配合修改父键。
- 手动增删用 `ALTER TABLE chi DROP FOREIGN KEY fk_p` 及 `ALTER TABLE chi ADD CONSTRAINT fk_p FOREIGN KEY(pid) REFERENCES par(id)`。分开检查约束和索引。父子索引前导列顺序要匹配，整数位宽及符号应一致，非二进制字符串需匹配字符集和排序规则。
- 关闭检查后再打开不会自动复核旧数据。检查异常存量可用 `SELECT c.id FROM chi c LEFT JOIN par p ON c.pid=p.id WHERE c.pid IS NOT NULL AND p.id IS NULL`。不要把关闭检查当作修复。NDB 的检查时机单列待核实。

参考 [外键约束](https://dev.mysql.com/doc/refman/8.0/en/create-table-foreign-keys.html)。

<a id="views"></a>
## 视图

**观察点**　比较写入是否成功、基表是否增加记录、各层能否读到该记录。已写入但被视图过滤与写入失败要分开。

```sql
CREATE TABLE vt(id INT PRIMARY KEY, v INT) ENGINE=InnoDB;
CREATE VIEW v1 AS SELECT * FROM vt WHERE id < 10;
CREATE VIEW v2 AS SELECT * FROM v1 WHERE v > 5 WITH LOCAL CHECK OPTION;
INSERT INTO v2 VALUES (12,6);
SELECT * FROM vt;
SELECT * FROM v1;
SELECT * FROM v2;
```

- 第二轮仅改 LOCAL 为 CASCADED。第三轮保留 LOCAL，给 v1 加 WITH CHECK OPTION。LOCAL 检查当前层后仍按下层各自声明递归检查。CASCADED 对下层也施加级联检查。单写 WITH CHECK OPTION 默认 CASCADED。
- 单独比较 `CREATE ALGORITHM=MERGE VIEW vm AS SELECT id,v FROM vt WHERE v>0` 和 `CREATE ALGORITHM=MERGE VIEW vg AS SELECT v,COUNT(*) AS n FROM vt GROUP BY v`。强制 MERGE 遇只能物化的查询，手册预期告警并将算法置为 UNDEFINED。查看警告、SHOW CREATE VIEW 与 INFORMATION_SCHEMA.VIEWS.IS_UPDATABLE。
- 另测 CREATE OR REPLACE VIEW 与 ALTER VIEW 的对象存在性和权限，保留完整定义。SQL SECURITY DEFINER 与 INVOKER 分别按定义者和调用者权限检查底层对象。只用既有测试身份。DROP VIEW 只针对本轮视图，先处理依赖者。

参考 [算法](https://dev.mysql.com/doc/refman/8.0/en/view-algorithms.html)、[可更新性](https://dev.mysql.com/doc/refman/8.0/en/view-updatability.html)、[检查选项](https://dev.mysql.com/doc/refman/8.0/en/view-check-option.html)。

<a id="generated-columns"></a>
## 生成列

**观察点**　用相同表达式比较 VIRTUAL 与 STORED 的列定义和索引，再区分更新源列与直接写生成列。

`CREATE TABLE gc(a INT, b INT GENERATED ALWAYS AS (a+1) VIRTUAL, KEY k(b)) ENGINE=InnoDB`。执行 `INSERT INTO gc VALUES (1,DEFAULT)` 后更新 a 并查询 b。另轮仅改为 STORED。显式给 b 赋普通常量是反例，触发器也不能用 NEW.b 或 OLD.b 引用生成列。见[生成列](https://dev.mysql.com/doc/refman/8.0/en/create-table-generated-columns.html)。

<a id="check-constraints"></a>
## CHECK 约束

**观察点**　分开测试 TRUE、FALSE、UNKNOWN 与约束是否启用。

`CREATE TABLE ck(v INT, CONSTRAINT positive_v CHECK (v>0) ENFORCED)`。将 1、0、NULL 分三次单行插入，避免失败干扰其他值。另轮改 NOT ENFORCED，再尝试 `ALTER TABLE ck ALTER CHECK positive_v ENFORCED`。表达式为 UNKNOWN 时不因该检查失败，要排除 NULL 需另外限制。见 [CHECK](https://dev.mysql.com/doc/refman/8.0/en/create-table-check-constraints.html)。

<a id="triggers"></a>
## 触发器

**观察点**　比较触发时机、事件、OLD 与 NEW 可用性，同一时机同一事件的多个触发器另测顺序。

先建 `CREATE TABLE tr(v INT)`，再建 `CREATE TRIGGER tr_bi BEFORE INSERT ON tr FOR EACH ROW SET NEW.v=COALESCE(NEW.v,0)`。用 `INSERT INTO tr VALUES(NULL)` 对照无触发器的空表。改为 AFTER 再赋值是反例。UPDATE 可观察前后值，DELETE 只有 OLD。8.0.22 不用 CREATE TRIGGER IF NOT EXISTS。见[触发器定义](https://dev.mysql.com/doc/refman/8.0/en/create-trigger.html)。

<a id="temporary-tables"></a>
## 临时表

**观察点**　对比会话内名称遮蔽、跨会话可见性和删除临时表后的重新解析。

A 建 `CREATE TABLE tt(v INT)` 并写入 1，再用 `CREATE TEMPORARY TABLE tt(v INT)` 建同名临时表并写入 2。A 和 B 在相同库分别读 `SELECT * FROM tt`。A 执行 `DROP TEMPORARY TABLE tt`，再读。另测 LIKE 与 AS SELECT 的结构差异。见[临时表](https://dev.mysql.com/doc/refman/8.0/en/create-temporary-table.html)及[事务边界](tx-scenarios.md#implicit-commit)。

<a id="tablespaces"></a>
## 表空间

**观察点**　区分 InnoDB 通用表空间、undo 表空间和 NDB。文件操作仅作语法示意，未创建文件。

在已具备专用空闲通用表空间 ts_lab 的独立实例中，建表入口为 `CREATE TABLE ts_t(id INT) TABLESPACE ts_lab ENGINE=InnoDB`。对照省略 TABLESPACE 时的定义和元数据。另查 CREATE TABLESPACE 的引擎、数据文件与权限，ALTER TABLESPACE 的重命名和加密条件，DROP TABLESPACE 前的对象占用。InnoDB 的 AUTOEXTEND_SIZE 属于 8.0.23 起的扩展，NDB 单独核对。见[表空间](https://dev.mysql.com/doc/refman/8.0/en/create-tablespace.html)。
