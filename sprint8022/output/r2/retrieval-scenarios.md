# MySQL 8.0.22 用户视角检索样例（R3）

本文件与 `output/r3/retrieval-scenarios.tsv` 由同一份结构化来源 `output/r3/scenarios.json` 生成。
SQL 步骤按顺序可在空白、一次性、核准确认的 MySQL 8.0.22 隔离实例中执行；R3 运行与步号见每例。

## S1 BINARY(4) 写入 'a' 后与 'a\0\0' 比较为真吗？VARBINARY 有什么不同？

- 条目：`13-BINARY;13-VARBINARY`；可引用分支：`13-BINARY#B1;13-VARBINARY#B1;13-VARBINARY#B4`
- 变化方向：声明 BINARY(4)/VARBINARY(4)；输入 X'41'、'a '、'a\0'、X'41424344'、空串、NULL；3 字节与 4 字节字面量比较；BINARY 尾部 0x00 补齐与 VARBINARY 不补齐。
- 适用条件：InnoDB；默认严格 sql_mode；用 HEX 读字节；比较按实际存储字节，较短字面量不自动右补；一次性隔离实例。
- 可引用结果：BINARY(4) 的 61000000 对 'a\0\0' 为 0、对 'a\0\0\0' 为 1、对 X'61000000' 为 1；NULL 比较为 NULL。VARBINARY(4) 存 6100，对 'a\0' 为 1、对 'a\0\0' 为 0；唯一索引三成员 HEX 61/6100/6120、OCTET_LENGTH 1/2/2 均可共存；重复写入 HEX 61 报 1062。
- 预期错误码：assert.vu_dup=>1062
- 分支判据：work/evidence/R1/A/binary-varbinary-formal.json#8,work/evidence/R1/A/binary-varbinary-formal.json#9,work/evidence/R1/A/binary-varbinary-formal.json#10,work/evidence/R1/A/binary-varbinary-formal.json#11,work/evidence/R1/A/binary-varbinary-formal.json#12,work/evidence/R1/A/binary-varbinary-formal.json#13,work/evidence/R1/A/binary-varbinary-formal.json#14,work/evidence/R1/A/binary-varbinary-formal.json#15,work/evidence/R2/types/varbinary-unique.json#5,work/evidence/R2/types/varbinary-unique.json#6
- R3 独立运行：`work/evidence/R3/scenarios/S1.json`；run_id：`probe-20261216T054640Z-acb71c`；步号映射：`{"setup.db":1,"setup.use":2,"setup.b4":3,"setup.v4":4,"action.b4":5,"action.v4":6,"assert.b4_compare":7,"assert.v4_compare":8,"setup.vu":9,"action.vu":10,"assert.vu":11,"assert.vu_dup":12}`
- 缺口/限制：前缀索引、生成列、分区键、max_allowed_packet 未在本例验证。
- 清理/隔离策略：使用 tools/probe.py 的一次性隔离实例；手工复跑后 DROP DATABASE r3s1。
- 检索命令：`python3 -B lookup.py BINARY --branches --proof --citation behavior; python3 -B lookup.py VARBINARY --branches --proof --citation behavior`

```sql
-- 1 setup.db
CREATE DATABASE r3s1;
-- 2 setup.use
USE r3s1;
-- 3 setup.b4
CREATE TABLE b4(a BINARY(4)) ENGINE=InnoDB;
-- 4 setup.v4
CREATE TABLE v4(a VARBINARY(4)) ENGINE=InnoDB;
-- 5 action.b4
INSERT INTO b4 VALUES (X'41'),('a '),('a\0'),(X'41424344'),(NULL);
-- 6 action.v4
INSERT INTO v4 VALUES (X'41'),('a '),('a\0'),(X'41424344'),(X''),(NULL);
-- 7 assert.b4_compare
SELECT HEX(a), a IS NULL, a = 'a', a = 'a\0', a = 'a\0\0', a = 'a\0\0\0', a = 'a ', a = X'61000000' FROM b4 ORDER BY a;
-- 8 assert.v4_compare
SELECT HEX(a), a IS NULL, a = 'a', a = 'a\0', a = 'a\0\0', a = 'a\0\0\0', a = 'a ', a = X'6100' FROM v4 ORDER BY a;
-- 9 setup.vu
CREATE TABLE vu(a VARBINARY(3), UNIQUE KEY(a)) ENGINE=InnoDB;
-- 10 action.vu
INSERT INTO vu VALUES ('a'),('a\0'),('a ');
-- 11 assert.vu
SELECT HEX(a), OCTET_LENGTH(a) FROM vu ORDER BY a;
-- 12 assert.vu_dup
INSERT INTO vu VALUES ('a');
```

## S2 INT 有符号和无符号的边界怎么写？写 2147483648 或 4294967296 会怎样？

- 条目：`13-INT`；可引用分支：`13-INT#B1;13-INT#B3`
- 变化方向：有符号 INT 边界/越界；无符号 0 与 4294967295；4294967296 与 -1 负例；读回值与 HEX；严格 sql_mode。
- 适用条件：InnoDB；默认严格 sql_mode；一次性隔离实例。
- 可引用结果：INT 元数据 int/精度10；-2147483648、0、2147483647、NULL 写入并读回；2147483648 与 -2147483649 报 1264；INT UNSIGNED 接受 0/4294967295，4294967296 与 -1 报 1264。
- 预期错误码：action.t_over=>1264;action.t_under=>1264;action.u_over=>1264;action.u_neg=>1264
- 分支判据：work/evidence/R2/types/int.json#4,work/evidence/R2/types/int.json#5,work/evidence/R2/types/int.json#6,work/evidence/R2/types/int.json#7,work/evidence/R2/types/int.json#8,work/evidence/R2/types/int.json#10,work/evidence/R2/types/int.json#11,work/evidence/R2/types/int.json#12,work/evidence/R2/types/int.json#13,work/evidence/R2/types/int.json#14
- R3 独立运行：`work/evidence/R3/scenarios/S2.json`；run_id：`probe-20261216T054643Z-5eac81`；步号映射：`{"setup.db":1,"setup.use":2,"setup.t":3,"assert.t_meta":4,"action.t_bounds":5,"assert.t_rows":6,"action.t_over":7,"action.t_under":8,"setup.u":9,"assert.u_meta":10,"action.u_ok":11,"assert.u_rows":12,"action.u_over":13,"action.u_neg":14}`
- 缺口/限制：AUTO_INCREMENT 上界序列、LOAD DATA、分区键/外键语境未测。
- 清理/隔离策略：一次性隔离实例；手工复跑后 DROP DATABASE r3s2。
- 检索命令：`python3 -B lookup.py INT --branches --proof --citation behavior`

```sql
-- 1 setup.db
CREATE DATABASE r3s2;
-- 2 setup.use
USE r3s2;
-- 3 setup.t
CREATE TABLE t(a INT) ENGINE=InnoDB;
-- 4 assert.t_meta
SELECT COLUMN_TYPE, NUMERIC_PRECISION, IS_NULLABLE FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='t';
-- 5 action.t_bounds
INSERT INTO t VALUES (-2147483648),(2147483647),(0),(NULL);
-- 6 assert.t_rows
SELECT a, CAST(a AS CHAR), HEX(a), a IS NULL FROM t ORDER BY a;
-- 7 action.t_over
INSERT INTO t VALUES (2147483648);
-- 8 action.t_under
INSERT INTO t VALUES (-2147483649);
-- 9 setup.u
CREATE TABLE u(a INT UNSIGNED) ENGINE=InnoDB;
-- 10 assert.u_meta
SELECT COLUMN_TYPE FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='u';
-- 11 action.u_ok
INSERT INTO u VALUES (0),(4294967295);
-- 12 assert.u_rows
SELECT a, CAST(a AS CHAR) FROM u ORDER BY a;
-- 13 action.u_over
INSERT INTO u VALUES (4294967296);
-- 14 action.u_neg
INSERT INTO u VALUES (-1);
```

## S3 DECIMAL(5,2) 的舍入、严格模式越界和非严格模式写入怎么验证？

- 条目：`13-DECIMAL`；可引用分支：`13-DECIMAL#B1;13-DECIMAL#B3`
- 变化方向：DECIMAL(5,2) 元数据；1.005/1.004/-1.005 舍入；1000 与 999.995 严格模式报 1264；sql_mode='' 下非严格写入并读回。
- 适用条件：默认严格 sql_mode；DECIMAL 读回以字符串形式呈现；变化段显式切换到 sql_mode=''；一次性隔离实例。
- 可引用结果：元数据 decimal(5,2)/precision5/scale2；1.005→1.01、1.004→1.00、-1.005→-1.01；严格模式 1000 与 999.995 报 1264；非严格模式 1000/999.995 写入后两行读回 999.99。
- 预期错误码：action.strict_1000=>1264;action.strict_over=>1264
- 分支判据：work/evidence/R2/types/decimal.json#4,work/evidence/R2/types/decimal.json#5,work/evidence/R2/types/decimal.json#6,work/evidence/R2/types/decimal.json#7,work/evidence/R2/types/decimal.json#8,work/evidence/R2/types/decimal.json#9,work/evidence/R2/types/decimal.json#10,work/evidence/R1/E-types/numeric-int-dec.json#78,work/evidence/R1/E-types/numeric-int-dec.json#79
- R3 独立运行：`work/evidence/R3/scenarios/S3.json`；run_id：`probe-20261216T054646Z-62eba7`；步号映射：`{"setup.db":1,"setup.use":2,"setup.d52":3,"assert.d52_meta":4,"action.base":5,"action.round":6,"assert.d52_rows":7,"assert.d52_count":8,"action.strict_1000":9,"action.strict_over":10,"variation.nonstrict_mode":11,"variation.ns_table":12,"variation.ns_insert":13,"assert.ns_rows":14}`
- 缺口/限制：DECIMAL(65,30)、除法精度、与 FLOAT/DOUBLE 混合运算、LOAD DATA 未测。
- 清理/隔离策略：一次性隔离实例；手工复跑后 DROP DATABASE r3s3。
- 检索命令：`python3 -B lookup.py DECIMAL --branches --proof --citation behavior`

```sql
-- 1 setup.db
CREATE DATABASE r3s3;
-- 2 setup.use
USE r3s3;
-- 3 setup.d52
CREATE TABLE d52(a DECIMAL(5,2)) ENGINE=InnoDB;
-- 4 assert.d52_meta
SELECT COLUMN_TYPE, NUMERIC_PRECISION, NUMERIC_SCALE FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='d52';
-- 5 action.base
INSERT INTO d52 VALUES (-999.99),(999.99),(0),(NULL);
-- 6 action.round
INSERT INTO d52 VALUES (1.005),(1.004),(-1.005);
-- 7 assert.d52_rows
SELECT a, CAST(a AS CHAR), a IS NULL FROM d52 ORDER BY a;
-- 8 assert.d52_count
SELECT COUNT(*), COUNT(a), SUM(a IS NULL) FROM d52;
-- 9 action.strict_1000
INSERT INTO d52 VALUES (1000);
-- 10 action.strict_over
INSERT INTO d52 VALUES (999.995);
-- 11 variation.nonstrict_mode
SET SESSION sql_mode='';
-- 12 variation.ns_table
CREATE TABLE dec_ns(a DECIMAL(5,2)) ENGINE=InnoDB;
-- 13 variation.ns_insert
INSERT INTO dec_ns VALUES (1000),(999.995);
-- 14 assert.ns_rows
SELECT a FROM dec_ns ORDER BY a;
```

## S4 CHAR 和 VARCHAR 写入带尾部空格的值，读回有什么不同？中文和 emoji 怎么算字节？

- 条目：`13-CHAR;13-VARCHAR`；可引用分支：`13-CHAR#B1;13-CHAR#B4;13-VARCHAR#B1`
- 变化方向：CHAR(4)/VARCHAR(4)；值 'ab'、'ab  '、''、'abcd'、NULL；utf8mb4 中文与 emoji；字符长度 CHAR_LENGTH 与字节长度 OCTET_LENGTH。
- 适用条件：默认严格 sql_mode；utf8mb4；PAD_CHAR_TO_FULL_LENGTH 关闭；一次性隔离实例。
- 可引用结果：CHAR(4) 默认读回去掉尾部空格（'ab  '→'ab'，CHAR_LENGTH=2），VARCHAR(4) 保留（'ab  '，长度4，HEX 61622020）；中文和 emoji 的 CHAR(4) 占 12/16 字节。
- 预期错误码：无
- 分支判据：work/evidence/R1/E-types/strings.json#6,work/evidence/R1/E-types/strings.json#7,work/evidence/R1/E-types/strings.json#8,work/evidence/R1/E-types/strings.json#9,work/evidence/R1/E-types/strings.json#10,work/evidence/R1/E-types/strings.json#11,work/evidence/R1/E-types/strings.json#12,work/evidence/R1/E-types/strings.json#31,work/evidence/R1/E-types/strings.json#32,work/evidence/R1/E-types/strings.json#33,work/evidence/R1/E-types/strings.json#34,work/evidence/R1/E-types/strings.json#35,work/evidence/R1/E-types/strings.json#36,work/evidence/R1/E-types/strings.json#37,work/evidence/R1/E-types/strings.json#38,work/evidence/R1/E-types/strings.json#39,work/evidence/R1/E-types/strings.json#40,work/evidence/R1/E-types/strings.json#41,work/evidence/R1/E-types/strings.json#42,work/evidence/R1/E-types/strings.json#43,work/evidence/R1/E-types/strings.json#44,work/evidence/R1/E-types/strings.json#64,work/evidence/R1/E-types/strings.json#66,work/evidence/R1/E-types/strings.json#67,work/evidence/R1/E-types/strings.json#68
- R3 独立运行：`work/evidence/R3/scenarios/S4.json`；run_id：`probe-20261216T054650Z-ea77f3`；步号映射：`{"setup.db":1,"setup.use":2,"setup.ch":3,"setup.vc":4,"setup.chmb":5,"action.ch":6,"action.vc":7,"action.chmb":8,"assert.ch":9,"assert.vc":10,"assert.chmb":11}`
- 缺口/限制：LOAD DATA、索引前缀、其他字符集转换、最值边界未测。
- 清理/隔离策略：一次性隔离实例；手工复跑后 DROP DATABASE r3s4。
- 检索命令：`python3 -B lookup.py CHAR --branches --proof --citation behavior; python3 -B lookup.py VARCHAR --branches --proof --citation behavior`

```sql
-- 1 setup.db
CREATE DATABASE r3s4;
-- 2 setup.use
USE r3s4;
-- 3 setup.ch
CREATE TABLE ch(a CHAR(4)) ENGINE=InnoDB;
-- 4 setup.vc
CREATE TABLE vc(a VARCHAR(4)) ENGINE=InnoDB;
-- 5 setup.chmb
CREATE TABLE ch_mb(a CHAR(4) CHARACTER SET utf8mb4, b CHAR(1) CHARACTER SET utf8mb4) ENGINE=InnoDB;
-- 6 action.ch
INSERT INTO ch VALUES ('ab'),('ab  '),(''),('abcd'),(NULL);
-- 7 action.vc
INSERT INTO vc VALUES ('ab'),('ab  '),(''),('abcd'),(NULL);
-- 8 action.chmb
INSERT INTO ch_mb(a) VALUES ('你好世界'),('😀😀😀😀');
-- 9 assert.ch
SELECT CONCAT('(',a,')'), CHAR_LENGTH(a), OCTET_LENGTH(a), HEX(a), a IS NULL FROM ch ORDER BY a;
-- 10 assert.vc
SELECT CONCAT('(',a,')'), CHAR_LENGTH(a), OCTET_LENGTH(a), HEX(a), a IS NULL FROM vc ORDER BY a;
-- 11 assert.chmb
SELECT a, CHAR_LENGTH(a), OCTET_LENGTH(a), HEX(a) FROM ch_mb ORDER BY a;
```

## S5 CREATE TABLE 常用列属性、默认值、索引、CHECK 和外键怎么写在一起？

- 条目：`15.1-CREATE-TABLE`；可引用分支：`15.1-CREATE-TABLE#B2`
- 变化方向：列 NOT NULL/DEFAULT/AUTO_INCREMENT/COMMENT/字符集/排序；表达式默认值；NOT NULL 写 NULL 负例；父表 p 与外键 fk_b；CHECK。
- 适用条件：InnoDB；默认严格 sql_mode；父表 p 必须先存在；一次性隔离实例。
- 可引用结果：t_col 的 14 个列属性按预期落入 information_schema.COLUMNS（含 c 的 latin1/latin1_bin/NOT NULL DEFAULT x、表达式默认值、时间自动更新）；向 NOT NULL 列 c 写 NULL 报 1048；fk_b 外键存在。
- 预期错误码：assert.not_null=>1048
- 分支判据：work/evidence/R2/readback/create-table.json#4,work/evidence/R2/readback/create-table.json#5
- R3 独立运行：`work/evidence/R3/scenarios/S5.json`；run_id：`probe-20261216T054653Z-e9013c`；步号映射：`{"setup.db":1,"setup.use":2,"setup.parent":3,"action.create":4,"assert.columns":5,"assert.fk":6,"assert.not_null":7}`
- 缺口/限制：生成列、CHECK 违规、4096 列、行大小、NDB/FEDERATED、DATA DIRECTORY 成功路径未在本例覆盖。
- 清理/隔离策略：一次性隔离实例；手工复跑后可 DROP DATABASE r3s5。
- 检索命令：`python3 -B lookup.py "CREATE TABLE" --branches --proof --citation behavior`

```sql
-- 1 setup.db
CREATE DATABASE r3s5;
-- 2 setup.use
USE r3s5;
-- 3 setup.parent
CREATE TABLE p(id INT PRIMARY KEY) ENGINE=InnoDB;
-- 4 action.create
CREATE TABLE t_col(id INT NOT NULL AUTO_INCREMENT PRIMARY KEY COMMENT 'id col', b INT NULL DEFAULT 5, c VARCHAR(20) CHARACTER SET latin1 COLLATE latin1_bin NOT NULL DEFAULT 'x' COMMENT 'c col', d TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, e INT DEFAULT (1+2), f CHAR(1) DEFAULT 'a', g TEXT, h JSON, i DECIMAL(10,2) DEFAULT 0.00, j ENUM('a','b') DEFAULT 'a', k BLOB, l GEOMETRY, m INT UNIQUE KEY, o INT COLUMN_FORMAT FIXED, CONSTRAINT fk_b FOREIGN KEY (b) REFERENCES p(id), CHECK (b >= 0)) ENGINE=InnoDB;
-- 5 assert.columns
SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT, EXTRA, CHARACTER_SET_NAME, COLLATION_NAME, COLUMN_COMMENT FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t_col' ORDER BY ORDINAL_POSITION;
-- 6 assert.fk
SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS WHERE CONSTRAINT_SCHEMA=DATABASE() AND TABLE_NAME='t_col' AND CONSTRAINT_NAME='fk_b';
-- 7 assert.not_null
INSERT INTO t_col(c) VALUES (NULL);
```

## S6 ALTER TABLE 加列、改列、加索引的常见组合和错误码？

- 条目：`15.1-ALTER-TABLE`；可引用分支：`15.1-ALTER-TABLE#B1;15.1-ALTER-TABLE#B2;15.1-ALTER-TABLE#B3`
- 变化方向：ADD COLUMN；ADD COLUMN FIRST；MODIFY INT→BIGINT；ADD COLUMN ... ALGORITHM=INSTANT；重复列 1060。
- 适用条件：InnoDB；原有表 t 与两行种子数据；一次性隔离实例。
- 可引用结果：列顺序为 z/a/b/d，a 类型变为 bigint；原有两行数据保留（z 与 d 为 NULL）；重复增加 d 报 1060；INSTANT 增加 c 成功。
- 预期错误码：action.dup=>1060
- 分支判据：work/evidence/R1/E-ddl/repl-alter-table-columns.json#5,work/evidence/R1/E-ddl/repl-alter-table-columns.json#9,work/evidence/R1/E-ddl/repl-alter-table-algorithm-lock.json#5,work/evidence/R1/E-ddl/repl-alter-table-instant-scope.json#6,work/evidence/R1/E-ddl/repl-alter-table-columns.json#13
- R3 独立运行：`work/evidence/R3/scenarios/S6.json`；run_id：`probe-20261216T054656Z-54ed45`；步号映射：`{"setup.db":1,"setup.use":2,"setup.t":3,"action.seed":4,"action.add_d":5,"action.add_z":6,"action.modify_a":7,"assert.columns":8,"assert.rows":9,"action.dup":10,"variation.instant":11,"assert.c":12}`
- 缺口/限制：DISCARD/IMPORT TABLESPACE 文件闭环、并发 MDL 等待、NDB/FEDERATED 未测。
- 清理/隔离策略：一次性隔离实例；手工复跑后 DROP DATABASE r3s6。
- 检索命令：`python3 -B lookup.py "ALTER TABLE" --branches --proof --citation behavior`

```sql
-- 1 setup.db
CREATE DATABASE r3s6;
-- 2 setup.use
USE r3s6;
-- 3 setup.t
CREATE TABLE t(a INT PRIMARY KEY, b INT) ENGINE=InnoDB;
-- 4 action.seed
INSERT INTO t VALUES (1,10),(2,20);
-- 5 action.add_d
ALTER TABLE t ADD COLUMN d INT;
-- 6 action.add_z
ALTER TABLE t ADD COLUMN z INT FIRST;
-- 7 action.modify_a
ALTER TABLE t MODIFY COLUMN a BIGINT;
-- 8 assert.columns
SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT FROM information_schema.COLUMNS WHERE table_schema=DATABASE() AND table_name='t' ORDER BY ORDINAL_POSITION;
-- 9 assert.rows
SELECT z,a,b,d FROM t ORDER BY a;
-- 10 action.dup
ALTER TABLE t ADD COLUMN d INT;
-- 11 variation.instant
ALTER TABLE t ADD COLUMN c INT, ALGORITHM=INSTANT;
-- 12 assert.c
SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT FROM information_schema.COLUMNS WHERE table_schema=DATABASE() AND table_name='t' AND COLUMN_NAME='c';
```

## S7 生成列 + 索引是否能用？VIRTUAL 和 STORED 的表达式怎么选？

- 条目：`15.1-GENERATED-COLUMN;15.1-CREATE-INDEX`；可引用分支：`15.1-GENERATED-COLUMN#B1;15.1-GENERATED-COLUMN#B5`
- 变化方向：默认 VIRTUAL 生成列；插入两行 (1,2),(3,4)；更新基列；显式写入/更新生成列 3105；STORED/VIRTUAL 对照；生成列上的索引。
- 适用条件：InnoDB；生成列表达式确定性；一次性隔离实例。
- 可引用结果：t1 的 c 为 VIRTUAL GENERATED、表达式 (`a` + `b`)；插入后读回 [[1,2,3],[3,4,7]]；更新 a=10 后读回 [[10,2,12],[3,4,7]]；显式写 c 报 3105；t2 的 STORED/VIRTUAL 读回 [[5,10,6]]；t17 的 idx_g 索引列 g。
- 预期错误码：action.write_gen=>3105;action.update_gen=>3105
- 分支判据：work/evidence/R2/readback/generated.json#4,work/evidence/R2/readback/generated.json#6,work/evidence/R2/readback/generated.json#10,work/evidence/R2/readback/generated.json#11,work/evidence/R2/readback/generated.json#12,work/evidence/R2/readback/generated.json#13,work/evidence/R2/readback/generated.json#14,work/evidence/R1/E-ddl/repl-generated-column.json#41
- R3 独立运行：`work/evidence/R3/scenarios/S7.json`；run_id：`probe-20261216T054659Z-ebb890`；步号映射：`{"setup.db":1,"setup.use":2,"setup.t1":3,"assert.t1_meta":4,"action.t1_insert":5,"assert.t1_rows":6,"action.write_gen":7,"action.update_gen":8,"action.update_base":9,"assert.t1_after_update":10,"variation.t2":11,"action.t2_insert":12,"assert.t2_rows":13,"variation.t17":14,"assert.t17_index":15}`
- 缺口/限制：多值索引、JSON 函数索引、NDB/分区、版本和排序规则组合未测。
- 清理/隔离策略：一次性隔离实例；手工复跑后 DROP DATABASE r3s7。
- 检索命令：`python3 -B lookup.py "GENERATED COLUMN" --branches --proof --citation behavior; python3 -B lookup.py "CREATE INDEX" --branches --proof --citation behavior`

```sql
-- 1 setup.db
CREATE DATABASE r3s7;
-- 2 setup.use
USE r3s7;
-- 3 setup.t1
CREATE TABLE t1(a INT, b INT, c INT AS (a+b)) ENGINE=InnoDB;
-- 4 assert.t1_meta
SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT, EXTRA, GENERATION_EXPRESSION FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t1' ORDER BY ORDINAL_POSITION;
-- 5 action.t1_insert
INSERT INTO t1(a,b) VALUES (1,2),(3,4);
-- 6 assert.t1_rows
SELECT a,b,c FROM t1 ORDER BY a;
-- 7 action.write_gen
INSERT INTO t1(a,b,c) VALUES (1,1,99);
-- 8 action.update_gen
UPDATE t1 SET c=5 WHERE a=1;
-- 9 action.update_base
UPDATE t1 SET a=10 WHERE b=2;
-- 10 assert.t1_after_update
SELECT a,b,c FROM t1 ORDER BY b;
-- 11 variation.t2
CREATE TABLE t2(a INT, g INT GENERATED ALWAYS AS (a*2) STORED, v INT GENERATED ALWAYS AS (a+1) VIRTUAL) ENGINE=InnoDB;
-- 12 action.t2_insert
INSERT INTO t2(a) VALUES (5);
-- 13 assert.t2_rows
SELECT a,g,v FROM t2;
-- 14 variation.t17
CREATE TABLE t17(a INT, g INT AS (a+1) VIRTUAL, INDEX idx_g (g)) ENGINE=InnoDB;
-- 15 assert.t17_index
SELECT INDEX_NAME, COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='t17' ORDER BY INDEX_NAME;
```

## S8 INSERT 写默认值、生成列、自增和冲突更新怎么写？

- 条目：`15.2-INSERT;15.2-INSERT-ON-DUPLICATE-KEY-UPDATE`；可引用分支：`15.2-INSERT#B1;15.2-INSERT#B5;15.2-INSERT-ON-DUPLICATE-KEY-UPDATE#B1`
- 变化方向：INSERT VALUES 未指定列取默认；LAST_INSERT_ID；值个数不符 1136；生成列 DEFAULT；显式写生成列 3105；ODKU 冲突与插入。
- 适用条件：InnoDB；默认严格 sql_mode；ODKU 依赖主键/唯一键冲突；一次性隔离实例。
- 可引用结果：INSERT t(v) 写 1 行读回 [1,1,'x']、LAST_INSERT_ID=1；值个数不符报 1136；生成列 gc 写 DEFAULT 读回 10，显式写 99 报 3105；ODKU 冲突将 v 更新为 11，新键插入后读回 [[1,11],[2,20]]。
- 预期错误码：action.t_arity=>1136;action.g_explicit=>3105
- 分支判据：work/evidence/R2/dml/r2-insert-extras.json#5,work/evidence/R2/dml/r2-insert-extras.json#6,work/evidence/R2/dml/r2-insert-extras.json#7,work/evidence/R2/dml/r2-insert-extras.json#10,work/evidence/R2/dml/r2-insert-extras.json#12,work/evidence/R2/dml/r2-insert-extras.json#13,work/evidence/R1/E-dml/r1-insert-odku.json#18
- R3 独立运行：`work/evidence/R3/scenarios/S8.json`；run_id：`probe-20261216T054703Z-16e0fe`；步号映射：`{"setup.db":1,"setup.use":2,"setup.t":3,"action.t_insert":4,"assert.t_row":5,"assert.last_id":6,"action.t_arity":7,"setup.g":8,"action.g_default":9,"assert.g_row":10,"action.g_explicit":11,"setup.u":12,"action.u_seed":13,"action.u_odku":14,"assert.u_row1":15,"variation.u_new":16,"assert.u_rows":17}`
- 缺口/限制：CLIENT_FOUND_ROWS、批量行大小上限、触发器交互未测。
- 清理/隔离策略：一次性隔离实例；手工复跑后 DROP DATABASE r3s8。
- 检索命令：`python3 -B lookup.py INSERT --branches --proof --citation behavior; python3 -B lookup.py "INSERT ON DUPLICATE KEY UPDATE" --branches --proof --citation behavior`

```sql
-- 1 setup.db
CREATE DATABASE r3s8;
-- 2 setup.use
USE r3s8;
-- 3 setup.t
CREATE TABLE t(id INT PRIMARY KEY AUTO_INCREMENT, v INT NOT NULL DEFAULT 7, s VARCHAR(10) DEFAULT 'x', KEY k(v)) ENGINE=InnoDB;
-- 4 action.t_insert
INSERT INTO t(v) VALUES (1);
-- 5 assert.t_row
SELECT id, v, s FROM t ORDER BY id;
-- 6 assert.last_id
SELECT LAST_INSERT_ID();
-- 7 action.t_arity
INSERT INTO t(v) VALUES (1,2);
-- 8 setup.g
CREATE TABLE g(id INT PRIMARY KEY, v INT, gc INT AS (v*2) STORED) ENGINE=InnoDB;
-- 9 action.g_default
INSERT INTO g(id,v,gc) VALUES (1, 5, DEFAULT);
-- 10 assert.g_row
SELECT id, v, gc FROM g ORDER BY id;
-- 11 action.g_explicit
INSERT INTO g(id,v,gc) VALUES (2, 6, 99);
-- 12 setup.u
CREATE TABLE u(id INT PRIMARY KEY, v INT) ENGINE=InnoDB;
-- 13 action.u_seed
INSERT INTO u VALUES (1,10);
-- 14 action.u_odku
INSERT INTO u VALUES (1,20) ON DUPLICATE KEY UPDATE v=v+1;
-- 15 assert.u_row1
SELECT id,v FROM u ORDER BY id;
-- 16 variation.u_new
INSERT INTO u VALUES (2,20) ON DUPLICATE KEY UPDATE v=v+1;
-- 17 assert.u_rows
SELECT id,v FROM u ORDER BY id;
```

## S9 UPDATE/DELETE 带 ORDER BY/LIMIT、子查询和种子数据时要注意什么？

- 条目：`15.2-UPDATE;15.2-DELETE`；可引用分支：`15.2-UPDATE#B1;15.2-UPDATE#B3;15.2-DELETE#B1;15.2-DELETE#B3;15.2-DELETE#B4`
- 变化方向：UPDATE 单行；DELETE 单行/无行/IN 子查询/ORDER BY DESC LIMIT 1；同表子查询 1093；UPDATE ORDER BY LIMIT。
- 适用条件：InnoDB；表 t 有种子数据；单表 DELETE/UPDATE 允许 ORDER BY+LIMIT；同表子查询需派生表或 CTE 绕行；一次性隔离实例。
- 可引用结果：UPDATE id=1 后 v=11；DELETE id=1 后剩 2..6；建立 s 后 IN 子查询删除 5/6，剩 2/3/4；同表子查询报 1093；ORDER BY DESC LIMIT 1 删除 id=4；UPDATE ORDER BY DESC LIMIT 1 只把 id=3 的 v 增为 31。
- 预期错误码：action.delete_same_table=>1093
- 分支判据：work/evidence/R1/E-dml/r1-update.json#22,work/evidence/R1/E-dml/r1-update.json#25,work/evidence/R1/E-dml/r1-update.json#32,work/evidence/R1/E-dml/r1-update.json#34,work/evidence/R1/E-dml/r1-update.json#35,work/evidence/R1/E-dml/r1-update.json#37,work/evidence/R2/dml/r2-delete-extras.json#6,work/evidence/R2/dml/r2-delete-extras.json#8,work/evidence/R2/dml/r2-delete-extras.json#23,work/evidence/R2/dml/r2-delete-extras.json#24,work/evidence/R2/dml/r2-delete-extras.json#26,work/evidence/R2/dml/r2-delete-extras.json#28,work/evidence/R2/dml/r2-delete-extras.json#36,work/evidence/R2/dml/r2-delete-extras.json#37,work/evidence/R2/dml/r2-delete-extras.json#39,work/evidence/R2/dml/r2-delete-extras.json#41,work/evidence/R2/dml/r2-delete-extras.json#43,work/evidence/R2/dml/r2-delete-extras.json#44,work/evidence/R2/dml/r2-delete-extras.json#48,work/evidence/R2/dml/r2-delete-extras.json#49
- R3 独立运行：`work/evidence/R3/scenarios/S9.json`；run_id：`probe-20261216T054706Z-56570a`；步号映射：`{"setup.db":1,"setup.use":2,"setup.t":3,"action.seed":4,"action.update1":5,"assert.after_update1":6,"action.delete1":7,"assert.after_delete1":8,"setup.s":9,"action.s_seed":10,"action.delete_in":11,"assert.after_delete_in":12,"action.delete_same_table":13,"action.delete_limit":14,"assert.after_delete_limit":15,"variation.update_limit":16,"assert.after_update_limit":17}`
- 缺口/限制：并发锁等待/隔离级别可见性、触发器副作用、分区裁剪细节未测。
- 清理/隔离策略：一次性隔离实例；手工复跑后 DROP DATABASE r3s9。
- 检索命令：`python3 -B lookup.py UPDATE --branches --proof --citation behavior; python3 -B lookup.py DELETE --branches --proof --citation behavior`

```sql
-- 1 setup.db
CREATE DATABASE r3s9;
-- 2 setup.use
USE r3s9;
-- 3 setup.t
CREATE TABLE t(id INT PRIMARY KEY AUTO_INCREMENT, v INT, KEY k(v)) ENGINE=InnoDB;
-- 4 action.seed
INSERT INTO t(v) VALUES (10),(20),(30),(40),(50),(60);
-- 5 action.update1
UPDATE t SET v=11 WHERE id=1;
-- 6 assert.after_update1
SELECT id,v FROM t ORDER BY id;
-- 7 action.delete1
DELETE FROM t WHERE id=1;
-- 8 assert.after_delete1
SELECT id,v FROM t ORDER BY id;
-- 9 setup.s
CREATE TABLE s(id INT PRIMARY KEY) ENGINE=InnoDB;
-- 10 action.s_seed
INSERT INTO s VALUES (5),(6);
-- 11 action.delete_in
DELETE FROM t WHERE id IN (SELECT id FROM s);
-- 12 assert.after_delete_in
SELECT id,v FROM t ORDER BY id;
-- 13 action.delete_same_table
DELETE FROM t WHERE id IN (SELECT id FROM t);
-- 14 action.delete_limit
DELETE FROM t ORDER BY id DESC LIMIT 1;
-- 15 assert.after_delete_limit
SELECT id,v FROM t ORDER BY id;
-- 16 variation.update_limit
UPDATE t SET v=v+1 ORDER BY id DESC LIMIT 1;
-- 17 assert.after_update_limit
SELECT id,v FROM t ORDER BY id;
```

## S10 SELECT WHERE 的 NULL 比较、AND/OR 优先级和 JOIN 的类型/列展开怎么查？

- 条目：`15.2-SELECT-WHERE;15.2-JOIN`；可引用分支：`15.2-SELECT-WHERE#B1;15.2-SELECT-WHERE#B2;15.2-JOIN#B1;15.2-JOIN#B3`
- 变化方向：WHERE v=10 / v=NULL / v<=>NULL / v IS NULL / IN；AND/OR 优先级；NATURAL JOIN；LEFT JOIN USING；NATURAL JOIN 后写 ON 报 1064。
- 适用条件：InnoDB；NULL 比较需用 IS NULL/<=>；NATURAL/USING 会合并同名列；一次性隔离实例。
- 可引用结果：WHERE v=10 返回 1/5；v=NULL 为空、v<=>NULL 返回 2；OR/AND 优先级返回 1/4/5；IN (10,20) 返回 1/4/5/6；NATURAL JOIN 返回 [[1,1,1]]；LEFT JOIN USING 返回合并列且无匹配行补 NULL；NATURAL JOIN ON 报 1064。
- 预期错误码：assert.natural_on_error=>1064
- 分支判据：work/evidence/R1/E-dml/r1-select-where.json#5,work/evidence/R1/E-dml/r1-select-where.json#13,work/evidence/R1/E-dml/r1-join.json#17,work/evidence/R2/dml/r2-join-extras.json#7,work/evidence/R2/dml/r2-join-extras.json#8,work/evidence/R2/dml/r2-join-extras.json#9,work/evidence/R2/dml/r2-join-extras.json#10,work/evidence/R2/dml/r2-join-extras.json#11,work/evidence/R2/dml/r2-join-extras.json#12,work/evidence/R2/dml/r2-join-extras.json#13,work/evidence/R2/dml/r2-join-extras.json#14
- R3 独立运行：`work/evidence/R3/scenarios/S10.json`；run_id：`probe-20261216T054709Z-d0bed4`；步号映射：`{"setup.db":1,"setup.use":2,"setup.t":3,"action.seed":4,"assert.where_eq":5,"assert.where_null_eq":6,"assert.where_null_safe":7,"assert.where_is_null":8,"assert.where_in":9,"assert.where_precedence":10,"setup.n1":11,"setup.n2":12,"action.n1_seed":13,"action.n2_seed":14,"assert.natural_join":15,"assert.left_using":16,"assert.left_on":17,"assert.natural_on_error":18}`
- 缺口/限制：执行计划/物化、外连接优化、索引条件下推、复杂相关子查询未测。
- 清理/隔离策略：一次性隔离实例；手工复跑后 DROP DATABASE r3s10。
- 检索命令：`python3 -B lookup.py "SELECT WHERE" --branches --proof --citation behavior; python3 -B lookup.py JOIN --branches --proof --citation behavior`

```sql
-- 1 setup.db
CREATE DATABASE r3s10;
-- 2 setup.use
USE r3s10;
-- 3 setup.t
CREATE TABLE t(id INT PRIMARY KEY, v INT, s VARCHAR(5)) ENGINE=InnoDB;
-- 4 action.seed
INSERT INTO t VALUES (1,10,'a'),(2,NULL,'b'),(3,5,''),(4,20,'A'),(5,10,'b'),(6,20,'b');
-- 5 assert.where_eq
SELECT id FROM t WHERE v=10 ORDER BY id;
-- 6 assert.where_null_eq
SELECT id FROM t WHERE v=NULL ORDER BY id;
-- 7 assert.where_null_safe
SELECT id FROM t WHERE v<=>NULL ORDER BY id;
-- 8 assert.where_is_null
SELECT id FROM t WHERE v IS NULL ORDER BY id;
-- 9 assert.where_in
SELECT id FROM t WHERE v IN (10,20) ORDER BY id;
-- 10 assert.where_precedence
SELECT id FROM t WHERE v=10 OR v=20 AND s='a' ORDER BY id;
-- 11 setup.n1
CREATE TABLE n1(i INT, j INT);
-- 12 setup.n2
CREATE TABLE n2(k INT, j INT);
-- 13 action.n1_seed
INSERT INTO n1 VALUES (1,1),(NULL,2);
-- 14 action.n2_seed
INSERT INTO n2 VALUES (1,1),(2,NULL);
-- 15 assert.natural_join
SELECT * FROM n1 NATURAL JOIN n2;
-- 16 assert.left_using
SELECT * FROM n1 LEFT JOIN n2 USING (j);
-- 17 assert.left_on
SELECT * FROM n1 LEFT JOIN n2 ON n1.j=n2.j;
-- 18 assert.natural_on_error
SELECT * FROM n1 NATURAL JOIN n2 ON n1.j=n2.j;
```

## S11 MySQL 8.0.22 支持 EXCEPT/INTERSECT 吗？如果写会怎样？

- 条目：`EXCEPT;INTERSECT`；可引用分支：``
- 变化方向：目标版本固定 MySQL 8.0.22；EXCEPT 与 INTERSECT 是两条独立版本排除，分别核对。
- 适用条件：不执行受限操作；用 excluded.jsonl 与旧 samples 的解析错误步核对；两者均自 8.0.31 起。
- 可引用结果：8.0.22 对 SELECT 1 EXCEPT SELECT 2 与 SELECT 1 INTERSECT SELECT 2 均报 1064；excluded.jsonl 记录 introduced=8.0.31。不能当作可用语法。
- 预期错误码：无执行（版本排除）
- 分支判据：
- R3 独立运行：``；run_id：``；步号映射：`{}`
- 缺口/限制：这是版本排除，不是可引用行为；需要后续目标版本才能验证语义。
- 清理/隔离策略：无需执行；仅做版本排除核对。
- 检索命令：`python3 -B lookup.py EXCEPT --proof; python3 -B lookup.py INTERSECT --proof`

```sql
SELECT 1 EXCEPT SELECT 2; SELECT 1 INTERSECT SELECT 2;
```

## S12 ALTER LOGFILE GROUP 这类 NDB 语句在 8.0.22 能直接验证吗？

- 条目：`15.1-ALTER-LOGFILE-GROUP`；可引用分支：`15.1-ALTER-LOGFILE-GROUP#B1;15.1-ALTER-LOGFILE-GROUP#B2;15.1-ALTER-LOGFILE-GROUP#B3`
- 变化方向：环境依赖：NDB Cluster Disk Data；普通实例无 NDB 引擎；不运行受限操作，仅核对候选与未测原因。
- 适用条件：需要真实 NDB Cluster；核准的普通隔离 8.0.22 实例未执行；不能把无 NDB 的错误替代 NDB 语义。
- 可引用结果：3 个分支均为 candidate；unknown/omissions 明确记录依赖 NDB；本轮不执行。
- 预期错误码：无执行（环境受限）
- 分支判据：
- R3 独立运行：``；run_id：``；步号映射：`{}`
- 缺口/限制：真实 NDB Cluster 与多节点失败行为未验证，保留下一轮环境补测。
- 清理/隔离策略：不执行受限操作。
- 检索命令：`python3 -B lookup.py "ALTER LOGFILE GROUP" --branches --proof`

```sql
ALTER LOGFILE GROUP lg_3 ADD UNDOFILE 'undo_10.dat' INITIAL_SIZE=32M ENGINE=NDBCLUSTER;
```

