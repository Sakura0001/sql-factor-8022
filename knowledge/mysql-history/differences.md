# 两个独立实例一致出现的差异

每条在两个固定构建的本地实例上独立执行。以下记录两轮相同的第一个偏差。每例使用新建空库，SQL 块仅供阅读，按会话与语句边界复跑请用 [replay.py](replay.py)。遇到首个差异就停止本例，执行回滚与清理。一个差异不等于一个独立缺陷。

重点检查主键重数、空值传播、计划是否选中目标键，以及重准备后是否沿用旧结果。DELETE 分支核对事务内行数及回滚后行数，实际计划以各自 EXPLAIN 为准。

## prefix-first-1-empty

M05 · 第 6 步 · 关联编号 113557,118299

预期 `{"rows":[[1],[2],[3]]}`，两轮均得到 `{"rows":[[1],[1],[2],[2]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES(3,7,'{"a":[]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[2],[3]]
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","5","const",4,100.0,"Using filesort"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[1],[2],[2]]
```

## prefix-first-1-absent

M05 · 第 6 步 · 关联编号 113557,118299

预期 `{"rows":[[1],[2],[3]]}`，两轮均得到 `{"rows":[[1],[1],[2],[2],[3]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES(3,7,'{}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[2],[3]]
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","5","const",5,100.0,"Using filesort"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[1],[2],[2],[3]]
```

## prefix-first-1-null

M05 · 第 6 步 · 关联编号 113557,118299

预期 `{"rows":[[1],[2],[3]]}`，两轮均得到 `{"rows":[[1],[1],[2],[2],[3]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES(3,7,NULL);
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[2],[3]]
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","5","const",5,100.0,"Using filesort"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[1],[2],[2],[3]]
```

## prefix-first-0-empty

M05 · 第 6 步 · 关联编号 113557,118299

预期 `{"rows":[[1],[2],[3]]}`，两轮均得到 `{"rows":[[1],[1],[2],[2]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES(3,7,'{"a":[]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[2],[3]]
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","5","const",4,100.0,"Using filesort"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[1],[2],[2]]
```

## prefix-first-0-absent

M05 · 第 6 步 · 关联编号 113557,118299

预期 `{"rows":[[1],[2],[3]]}`，两轮均得到 `{"rows":[[1],[1],[2],[2],[3]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES(3,7,'{}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[2],[3]]
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","5","const",5,100.0,"Using filesort"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[1],[2],[2],[3]]
```

## prefix-first-0-null

M05 · 第 6 步 · 关联编号 113557,118299

预期 `{"rows":[[1],[2],[3]]}`，两轮均得到 `{"rows":[[1],[1],[2],[2],[3]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES(3,7,NULL);
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[2],[3]]
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","5","const",5,100.0,"Using filesort"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[1],[2],[2],[3]]
```

## page-solo-0-member-DESC-4

M06 M07 M08 · 第 11 步 · 关联编号 106621,106580,35012146,117085,104898,31152942,30477993,30838807

预期 `{"rows":[[5],[3],[1]]}`，两轮均得到 `{"rows":[[5]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES(4,7,'{"a":[]}'),(6,8,'{"a":[6]}');
-- A
INSERT INTO t VALUES(3,7,'{"a":[2,2]}'),(5,7,'{"a":[2,4]}');
-- A
SELECT id FROM t  WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 4;
-- A 轮返回 [[5],[3],[1]]
-- A
ALTER TABLE t ADD INDEX um((CAST(j->'$.a' AS UNSIGNED ARRAY)));
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 4;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","9","const",1,16.67,"Using where; Backward index scan"]]
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 4;
-- A 轮返回 [[5],[3],[1]]
-- A
SELECT COUNT(*) FROM t IGNORE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a');
-- A 轮返回 [[3]]
-- A
SELECT tenant,COUNT(*) FROM t IGNORE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') GROUP BY tenant;
-- A 轮返回 [[7,3]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 4;
-- A 轮返回 [[5]]
```

## page-solo-0-member-DESC-99

M06 M07 M08 · 第 11 步 · 关联编号 106621,106580,35012146,117085,104898,31152942,30477993,30838807

预期 `{"rows":[[5],[3],[1]]}`，两轮均得到 `{"rows":[[5]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES(4,7,'{"a":[]}'),(6,8,'{"a":[6]}');
-- A
INSERT INTO t VALUES(3,7,'{"a":[2,2]}'),(5,7,'{"a":[2,4]}');
-- A
SELECT id FROM t  WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 99;
-- A 轮返回 [[5],[3],[1]]
-- A
ALTER TABLE t ADD INDEX um((CAST(j->'$.a' AS UNSIGNED ARRAY)));
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 99;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","9","const",1,16.67,"Using where; Backward index scan"]]
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 99;
-- A 轮返回 [[5],[3],[1]]
-- A
SELECT COUNT(*) FROM t IGNORE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a');
-- A 轮返回 [[3]]
-- A
SELECT tenant,COUNT(*) FROM t IGNORE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') GROUP BY tenant;
-- A 轮返回 [[7,3]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 99;
-- A 轮返回 [[5]]
```

## page-first-0-member-DESC-4

M06 M07 M08 · 第 11 步 · 关联编号 106621,106580,35012146,117085,104898,31152942,30477993,30838807

预期 `{"rows":[[5],[3],[1]]}`，两轮均得到 `{"rows":[[5]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES(4,7,'{"a":[]}'),(6,8,'{"a":[6]}');
-- A
INSERT INTO t VALUES(3,7,'{"a":[2,2]}'),(5,7,'{"a":[2,4]}');
-- A
SELECT id FROM t  WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 4;
-- A 轮返回 [[5],[3],[1]]
-- A
ALTER TABLE t ADD INDEX um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)));
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 4;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","14","const,const",1,100.0,"Using where; Backward index scan"]]
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 4;
-- A 轮返回 [[5],[3],[1]]
-- A
SELECT COUNT(*) FROM t IGNORE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a');
-- A 轮返回 [[3]]
-- A
SELECT tenant,COUNT(*) FROM t IGNORE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') GROUP BY tenant;
-- A 轮返回 [[7,3]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 4;
-- A 轮返回 [[5]]
```

## page-first-0-member-DESC-99

M06 M07 M08 · 第 11 步 · 关联编号 106621,106580,35012146,117085,104898,31152942,30477993,30838807

预期 `{"rows":[[5],[3],[1]]}`，两轮均得到 `{"rows":[[5]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES(4,7,'{"a":[]}'),(6,8,'{"a":[6]}');
-- A
INSERT INTO t VALUES(3,7,'{"a":[2,2]}'),(5,7,'{"a":[2,4]}');
-- A
SELECT id FROM t  WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 99;
-- A 轮返回 [[5],[3],[1]]
-- A
ALTER TABLE t ADD INDEX um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)));
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 99;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","14","const,const",1,100.0,"Using where; Backward index scan"]]
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 99;
-- A 轮返回 [[5],[3],[1]]
-- A
SELECT COUNT(*) FROM t IGNORE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a');
-- A 轮返回 [[3]]
-- A
SELECT tenant,COUNT(*) FROM t IGNORE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') GROUP BY tenant;
-- A 轮返回 [[7,3]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 AND 2 MEMBER OF (j->'$.a') ORDER BY id DESC LIMIT 99;
-- A 轮返回 [[5]]
```

## bool-SIGNED-contains-and

M09 · 第 6 步 · 关联编号 104700

预期 `{"rows":[[1]]}`，两轮均得到 `{"rows":[]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um((CAST(j->'$.a' AS SIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
EXPLAIN SELECT id FROM t IGNORE INDEX(um) WHERE JSON_CONTAINS(j->'$.a',JSON_ARRAY(1)) AND JSON_CONTAINS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"index",null,"PRIMARY","4",null,2,100.0,"Using where"]]
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE JSON_CONTAINS(j->'$.a',JSON_ARRAY(1)) AND JSON_CONTAINS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 [[1]]
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE JSON_CONTAINS(j->'$.a',JSON_ARRAY(1)) AND JSON_CONTAINS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 [[1,"SIMPLE",null,null,null,null,null,null,null,null,null,"no matching row in const table"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE JSON_CONTAINS(j->'$.a',JSON_ARRAY(1)) AND JSON_CONTAINS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 []
```

## bool-SIGNED-overlaps-and

M09 · 第 6 步 · 关联编号 104700

预期 `{"rows":[[1]]}`，两轮均得到 `{"rows":[]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um((CAST(j->'$.a' AS SIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
EXPLAIN SELECT id FROM t IGNORE INDEX(um) WHERE JSON_OVERLAPS(j->'$.a',JSON_ARRAY(1)) AND JSON_OVERLAPS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"index",null,"PRIMARY","4",null,2,100.0,"Using where"]]
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE JSON_OVERLAPS(j->'$.a',JSON_ARRAY(1)) AND JSON_OVERLAPS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 [[1]]
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE JSON_OVERLAPS(j->'$.a',JSON_ARRAY(1)) AND JSON_OVERLAPS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 [[1,"SIMPLE",null,null,null,null,null,null,null,null,null,"no matching row in const table"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE JSON_OVERLAPS(j->'$.a',JSON_ARRAY(1)) AND JSON_OVERLAPS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 []
```

## bool-UNSIGNED-contains-and

M09 · 第 6 步 · 关联编号 104700

预期 `{"rows":[[1]]}`，两轮均得到 `{"rows":[]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
EXPLAIN SELECT id FROM t IGNORE INDEX(um) WHERE JSON_CONTAINS(j->'$.a',JSON_ARRAY(1)) AND JSON_CONTAINS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"index",null,"PRIMARY","4",null,2,100.0,"Using where"]]
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE JSON_CONTAINS(j->'$.a',JSON_ARRAY(1)) AND JSON_CONTAINS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 [[1]]
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE JSON_CONTAINS(j->'$.a',JSON_ARRAY(1)) AND JSON_CONTAINS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 [[1,"SIMPLE",null,null,null,null,null,null,null,null,null,"no matching row in const table"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE JSON_CONTAINS(j->'$.a',JSON_ARRAY(1)) AND JSON_CONTAINS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 []
```

## bool-UNSIGNED-overlaps-and

M09 · 第 6 步 · 关联编号 104700

预期 `{"rows":[[1]]}`，两轮均得到 `{"rows":[]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
EXPLAIN SELECT id FROM t IGNORE INDEX(um) WHERE JSON_OVERLAPS(j->'$.a',JSON_ARRAY(1)) AND JSON_OVERLAPS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"index",null,"PRIMARY","4",null,2,100.0,"Using where"]]
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE JSON_OVERLAPS(j->'$.a',JSON_ARRAY(1)) AND JSON_OVERLAPS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 [[1]]
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE JSON_OVERLAPS(j->'$.a',JSON_ARRAY(1)) AND JSON_OVERLAPS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 [[1,"SIMPLE",null,null,null,null,null,null,null,null,null,"no matching row in const table"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE JSON_OVERLAPS(j->'$.a',JSON_ARRAY(1)) AND JSON_OVERLAPS(j->'$.a',JSON_ARRAY(2)) ORDER BY id;
-- A 轮返回 []
```

## replace-SIGNED-2-6

M10 · 第 5 步 · 关联编号 109544

预期 `{"errno":0}`，两轮均得到 `{"errno":1032}`。Can't find record in 't'

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um((CAST(j->'$.a' AS SIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
SET @e=0;
-- A
CREATE PROCEDURE p() BEGIN DECLARE CONTINUE HANDLER FOR 1062 SET @e=1062; DECLARE CONTINUE HANDLER FOR 1032 SET @e=1032; REPLACE INTO t VALUES(3,7,'{"a":[2,6]}'); END;
-- A
CALL p();
-- errno 1032
```

## replace-UNSIGNED-2-6

M10 · 第 5 步 · 关联编号 109544

预期 `{"errno":0}`，两轮均得到 `{"errno":1032}`。Can't find record in 't'

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
SET @e=0;
-- A
CREATE PROCEDURE p() BEGIN DECLARE CONTINUE HANDLER FOR 1062 SET @e=1062; DECLARE CONTINUE HANDLER FOR 1032 SET @e=1032; REPLACE INTO t VALUES(3,7,'{"a":[2,6]}'); END;
-- A
CALL p();
-- errno 1032
```

## natural-first-1-auto-count

M05 M07 · 第 6 步 · 关联编号 113557,118299,104898,31152942

预期 `{"rows":[[3]]}`，两轮均得到 `{"rows":[[4]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES (3,7,'{"a":[]}');
-- A
SELECT COUNT(*) FROM t IGNORE INDEX(um) WHERE tenant=7;
-- A 轮返回 [[3]]
-- A
EXPLAIN SELECT COUNT(*) FROM t  WHERE tenant=7;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","5","const",4,100.0,null]]
-- A
SELECT COUNT(*) FROM t  WHERE tenant=7;
-- A 轮返回 [[4]]
```

## natural-first-1-auto-rows

M05 M07 · 第 6 步 · 关联编号 113557,118299,104898,31152942

预期 `{"rows":[[1],[2],[3]]}`，两轮均得到 `{"rows":[[1],[1],[2],[2]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES (3,7,'{"a":[]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[2],[3]]
-- A
EXPLAIN SELECT id FROM t  WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","5","const",4,100.0,"Using filesort"]]
-- A
SELECT id FROM t  WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[1],[2],[2]]
```

## natural-first-1-F-count

M05 M07 · 第 6 步 · 关联编号 113557,118299,104898,31152942

预期 `{"rows":[[3]]}`，两轮均得到 `{"rows":[[4]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES (3,7,'{"a":[]}');
-- A
SELECT COUNT(*) FROM t IGNORE INDEX(um) WHERE tenant=7;
-- A 轮返回 [[3]]
-- A
EXPLAIN SELECT COUNT(*) FROM t FORCE INDEX(um) WHERE tenant=7;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","5","const",4,100.0,null]]
-- A
SELECT COUNT(*) FROM t FORCE INDEX(um) WHERE tenant=7;
-- A 轮返回 [[4]]
```

## natural-first-1-F-rows

M05 M07 · 第 6 步 · 关联编号 113557,118299,104898,31152942

预期 `{"rows":[[1],[2],[3]]}`，两轮均得到 `{"rows":[[1],[1],[2],[2]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, UNIQUE KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES (3,7,'{"a":[]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[2],[3]]
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","5","const",4,100.0,"Using filesort"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[1],[2],[2]]
```

## natural-first-0-auto-count

M05 M07 · 第 6 步 · 关联编号 113557,118299,104898,31152942

预期 `{"rows":[[3]]}`，两轮均得到 `{"rows":[[4]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES (3,7,'{"a":[]}');
-- A
SELECT COUNT(*) FROM t IGNORE INDEX(um) WHERE tenant=7;
-- A 轮返回 [[3]]
-- A
EXPLAIN SELECT COUNT(*) FROM t  WHERE tenant=7;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","5","const",4,100.0,null]]
-- A
SELECT COUNT(*) FROM t  WHERE tenant=7;
-- A 轮返回 [[4]]
```

## natural-first-0-auto-rows

M05 M07 · 第 6 步 · 关联编号 113557,118299,104898,31152942

预期 `{"rows":[[1],[2],[3]]}`，两轮均得到 `{"rows":[[1],[1],[2],[2]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES (3,7,'{"a":[]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[2],[3]]
-- A
EXPLAIN SELECT id FROM t  WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","5","const",4,100.0,"Using filesort"]]
-- A
SELECT id FROM t  WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[1],[2],[2]]
```

## natural-first-0-F-count

M05 M07 · 第 6 步 · 关联编号 113557,118299,104898,31152942

预期 `{"rows":[[3]]}`，两轮均得到 `{"rows":[[4]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES (3,7,'{"a":[]}');
-- A
SELECT COUNT(*) FROM t IGNORE INDEX(um) WHERE tenant=7;
-- A 轮返回 [[3]]
-- A
EXPLAIN SELECT COUNT(*) FROM t FORCE INDEX(um) WHERE tenant=7;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","5","const",4,100.0,null]]
-- A
SELECT COUNT(*) FROM t FORCE INDEX(um) WHERE tenant=7;
-- A 轮返回 [[4]]
```

## natural-first-0-F-rows

M05 M07 · 第 6 步 · 关联编号 113557,118299,104898,31152942

预期 `{"rows":[[1],[2],[3]]}`，两轮均得到 `{"rows":[[1],[1],[2],[2]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um(tenant,(CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1,2]}'),(2,7,'{"a":[4,5]}');
-- A
INSERT INTO t VALUES (3,7,'{"a":[]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[2],[3]]
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","5","const",4,100.0,"Using filesort"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE tenant=7 ORDER BY id;
-- A 轮返回 [[1],[1],[2],[2]]
```

## coerce-SIGNED-str-member

M11 · 第 5 步 · 关联编号 108659,121432

预期 `{"rows":[]}`，两轮均得到 `{"rows":[[1]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um((CAST(j->'$.a' AS SIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":["1"]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE 1 MEMBER OF (j->'$.a');
-- A 轮返回 []
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a');
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","9","const",1,100.0,"Using where"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a');
-- A 轮返回 [[1]]
```

## coerce-SIGNED-str-contains

M11 · 第 5 步 · 关联编号 108659,121432

预期 `{"rows":[]}`，两轮均得到 `{"rows":[[1]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um((CAST(j->'$.a' AS SIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":["1"]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE JSON_CONTAINS(j->'$.a','1');
-- A 轮返回 []
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE JSON_CONTAINS(j->'$.a','1');
-- A 轮返回 [[1,"SIMPLE","t",null,"range","um","um","9",null,1,100.0,"Using where"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE JSON_CONTAINS(j->'$.a','1');
-- A 轮返回 [[1]]
```

## coerce-SIGNED-str-delete

M11 · 第 12 步 · 关联编号 108659,121432

预期 `{"rows":[[1]]}`，两轮均得到 `{"rows":[[0]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um((CAST(j->'$.a' AS SIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":["1"]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE 1 MEMBER OF (j->'$.a');
-- A 轮返回 []
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a');
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","9","const",1,100.0,"Using where"]]
-- A
START TRANSACTION;
-- A
EXPLAIN DELETE FROM t WHERE 1 MEMBER OF (j->'$.a');
-- A 轮返回 [[1,"DELETE","t",null,"ALL",null,null,null,null,1,100.0,"Using where"]]
-- A
DELETE FROM t WHERE 1 MEMBER OF (j->'$.a');
-- A
SELECT id FROM t;
-- A 轮返回 []
-- A
SELECT COUNT(*) INTO @left_n FROM t;
-- A
ROLLBACK;
-- A
SELECT id FROM t;
-- A 轮返回 [[1]]
-- A
SELECT @left_n;
-- A 轮返回 [[0]]
```

## coerce-SIGNED-frac-member

M11 · 第 5 步 · 关联编号 108659,121432

预期 `{"rows":[]}`，两轮均得到 `{"rows":[[1]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um((CAST(j->'$.a' AS SIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1.5]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE 2 MEMBER OF (j->'$.a');
-- A 轮返回 []
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a');
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","9","const",1,100.0,"Using where"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a');
-- A 轮返回 [[1]]
```

## coerce-SIGNED-frac-contains

M11 · 第 5 步 · 关联编号 108659,121432

预期 `{"rows":[]}`，两轮均得到 `{"rows":[[1]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um((CAST(j->'$.a' AS SIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1.5]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE JSON_CONTAINS(j->'$.a','2');
-- A 轮返回 []
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE JSON_CONTAINS(j->'$.a','2');
-- A 轮返回 [[1,"SIMPLE","t",null,"range","um","um","9",null,1,100.0,"Using where"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE JSON_CONTAINS(j->'$.a','2');
-- A 轮返回 [[1]]
```

## coerce-SIGNED-frac-delete

M11 · 第 12 步 · 关联编号 108659,121432

预期 `{"rows":[[1]]}`，两轮均得到 `{"rows":[[0]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um((CAST(j->'$.a' AS SIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1.5]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE 2 MEMBER OF (j->'$.a');
-- A 轮返回 []
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a');
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","9","const",1,100.0,"Using where"]]
-- A
START TRANSACTION;
-- A
EXPLAIN DELETE FROM t WHERE 2 MEMBER OF (j->'$.a');
-- A 轮返回 [[1,"DELETE","t",null,"ALL",null,null,null,null,1,100.0,"Using where"]]
-- A
DELETE FROM t WHERE 2 MEMBER OF (j->'$.a');
-- A
SELECT id FROM t;
-- A 轮返回 []
-- A
SELECT COUNT(*) INTO @left_n FROM t;
-- A
ROLLBACK;
-- A
SELECT id FROM t;
-- A 轮返回 [[1]]
-- A
SELECT @left_n;
-- A 轮返回 [[0]]
```

## coerce-UNSIGNED-str-member

M11 · 第 5 步 · 关联编号 108659,121432

预期 `{"rows":[]}`，两轮均得到 `{"rows":[[1]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":["1"]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE 1 MEMBER OF (j->'$.a');
-- A 轮返回 []
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a');
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","9","const",1,100.0,"Using where"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a');
-- A 轮返回 [[1]]
```

## coerce-UNSIGNED-str-contains

M11 · 第 5 步 · 关联编号 108659,121432

预期 `{"rows":[]}`，两轮均得到 `{"rows":[[1]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":["1"]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE JSON_CONTAINS(j->'$.a','1');
-- A 轮返回 []
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE JSON_CONTAINS(j->'$.a','1');
-- A 轮返回 [[1,"SIMPLE","t",null,"range","um","um","9",null,1,100.0,"Using where"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE JSON_CONTAINS(j->'$.a','1');
-- A 轮返回 [[1]]
```

## coerce-UNSIGNED-str-delete

M11 · 第 12 步 · 关联编号 108659,121432

预期 `{"rows":[[1]]}`，两轮均得到 `{"rows":[[0]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":["1"]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE 1 MEMBER OF (j->'$.a');
-- A 轮返回 []
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 1 MEMBER OF (j->'$.a');
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","9","const",1,100.0,"Using where"]]
-- A
START TRANSACTION;
-- A
EXPLAIN DELETE FROM t WHERE 1 MEMBER OF (j->'$.a');
-- A 轮返回 [[1,"DELETE","t",null,"ALL",null,null,null,null,1,100.0,"Using where"]]
-- A
DELETE FROM t WHERE 1 MEMBER OF (j->'$.a');
-- A
SELECT id FROM t;
-- A 轮返回 []
-- A
SELECT COUNT(*) INTO @left_n FROM t;
-- A
ROLLBACK;
-- A
SELECT id FROM t;
-- A 轮返回 [[1]]
-- A
SELECT @left_n;
-- A 轮返回 [[0]]
```

## coerce-UNSIGNED-frac-member

M11 · 第 5 步 · 关联编号 108659,121432

预期 `{"rows":[]}`，两轮均得到 `{"rows":[[1]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1.5]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE 2 MEMBER OF (j->'$.a');
-- A 轮返回 []
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a');
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","9","const",1,100.0,"Using where"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a');
-- A 轮返回 [[1]]
```

## coerce-UNSIGNED-frac-contains

M11 · 第 5 步 · 关联编号 108659,121432

预期 `{"rows":[]}`，两轮均得到 `{"rows":[[1]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1.5]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE JSON_CONTAINS(j->'$.a','2');
-- A 轮返回 []
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE JSON_CONTAINS(j->'$.a','2');
-- A 轮返回 [[1,"SIMPLE","t",null,"range","um","um","9",null,1,100.0,"Using where"]]
-- A
SELECT id FROM t FORCE INDEX(um) WHERE JSON_CONTAINS(j->'$.a','2');
-- A 轮返回 [[1]]
```

## coerce-UNSIGNED-frac-delete

M11 · 第 12 步 · 关联编号 108659,121432

预期 `{"rows":[[1]]}`，两轮均得到 `{"rows":[[0]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY, tenant INT, j JSON, KEY um((CAST(j->'$.a' AS UNSIGNED ARRAY)))) ENGINE=InnoDB;
-- A
INSERT INTO t VALUES (1,7,'{"a":[1.5]}');
-- A
SELECT id FROM t IGNORE INDEX(um) WHERE 2 MEMBER OF (j->'$.a');
-- A 轮返回 []
-- A
EXPLAIN SELECT id FROM t FORCE INDEX(um) WHERE 2 MEMBER OF (j->'$.a');
-- A 轮返回 [[1,"SIMPLE","t",null,"ref","um","um","9","const",1,100.0,"Using where"]]
-- A
START TRANSACTION;
-- A
EXPLAIN DELETE FROM t WHERE 2 MEMBER OF (j->'$.a');
-- A 轮返回 [[1,"DELETE","t",null,"ALL",null,null,null,null,1,100.0,"Using where"]]
-- A
DELETE FROM t WHERE 2 MEMBER OF (j->'$.a');
-- A
SELECT id FROM t;
-- A 轮返回 []
-- A
SELECT COUNT(*) INTO @left_n FROM t;
-- A
ROLLBACK;
-- A
SELECT id FROM t;
-- A 轮返回 [[1]]
-- A
SELECT @left_n;
-- A 轮返回 [[0]]
```

## hash-VAR-on

Q05 · 第 7 步 · 关联编号 109211,106272,29540230

预期 `{"rows":[[1,null],[2,2],[3,3]]}`，两轮均得到 `{"rows":[[1,null],[2,1],[2,2],[3,3]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY,x VARCHAR(8) COLLATE utf8mb4_0900_ai_ci);
-- A
CREATE TABLE b LIKE t;
-- A
INSERT INTO t VALUES(1,NULL),(2,''),(3,'1.20');
-- A
INSERT INTO b SELECT * FROM t;
-- A
SET optimizer_switch='block_nested_loop=on';
-- A
EXPLAIN FORMAT=TREE SELECT a.id,b.id FROM t a LEFT JOIN b ON a.x=b.x ORDER BY a.id;
-- A 轮返回 [["-> Sort: a.id\n    -> Stream results  (cost=1.33 rows=9)\n        -> Left hash join (b.x = a.x)  (cost=1.33 rows=9)\n            -> Table scan on a  (cost=0.55 rows=3)\n            -> Hash\n                -> Table scan on b  (cost=0.18 rows=3)\n"]]
-- A
SELECT a.id,b.id FROM t a LEFT JOIN b ON a.x=b.x ORDER BY a.id;
-- A 轮返回 [[1,null],[2,1],[2,2],[3,3]]
```

## escape-21

Q12 · 第 6 步 · 关联编号 26086751

预期 `{"rows":[[1]]}`，两轮均得到 `{"rows":[]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY,x VARCHAR(20));
-- A
INSERT INTO t VALUES(1,'a_'),(2,'ab');
-- A
SELECT id FROM t WHERE x LIKE 'a!_' ESCAPE '!';
-- A 轮返回 [[1]]
-- A
CREATE VIEW v AS SELECT id FROM t WHERE x LIKE 'a!_' ESCAPE '!';
-- A
SHOW CREATE VIEW v;
-- A 轮返回 [["v","CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `v` AS select `t`.`id` AS `id` from `t` where (`t`.`x` like 'a!_')","utf8mb4","utf8mb4_0900_ai_ci"]]
-- A
SELECT * FROM v;
-- A 轮返回 []
```

## escape-7e

Q12 · 第 6 步 · 关联编号 26086751

预期 `{"rows":[[1]]}`，两轮均得到 `{"rows":[]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY,x VARCHAR(20));
-- A
INSERT INTO t VALUES(1,'a_'),(2,'ab');
-- A
SELECT id FROM t WHERE x LIKE 'a~_' ESCAPE '~';
-- A 轮返回 [[1]]
-- A
CREATE VIEW v AS SELECT id FROM t WHERE x LIKE 'a~_' ESCAPE '~';
-- A
SHOW CREATE VIEW v;
-- A 轮返回 [["v","CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `v` AS select `t`.`id` AS `id` from `t` where (`t`.`x` like 'a~_')","utf8mb4","utf8mb4_0900_ai_ci"]]
-- A
SELECT * FROM v;
-- A 轮返回 []
```

## merge-DESC-AND-0

R01 · 第 5 步 · 关联编号 106207

预期 `{"rows":[[7],[28],[77]]}`，两轮均得到 `{"rows":[]}`。

```sql
-- A
CREATE TABLE t(id INT,a INT,b INT, PRIMARY KEY(id DESC), KEY ia(a),KEY ib(b));
-- A
INSERT INTO t VALUES (1, 1, 0),(2, 2, 0),(3, 3, 0),(4, 4, 1),(5, 5, 1),(6, 6, 1),(7, 0, 1),(8, 1, 2),(9, 2, 2),(10, 3, 2),(11, 4, 2),(12, 5, 3),(13, 6, 3),(14, 0, 3),(15, 1, 3),(16, 2, 4),(17, 3, 4),(18, 4, 4),(19, 5, 4),(20, 6, 5),(21, 0, 5),(22, 1, 5),(23, 2, 5),(24, 3, 0),(25, 4, 0),(26, 5, 0),(27, 6, 0),(28, 0, 1),(29, 1, 1),(30, 2, 1),(31, 3, 1),(32, 4, 2),(33, 5, 2),(34, 6, 2),(35, 0, 2),(36, 1, 3),(37, 2, 3),(38, 3, 3),(39, 4, 3),(40, 5, 4),(41, 6, 4),(42, 0, 4),(43, 1, 4),(44, 2, 5),(45, 3, 5),(46, 4, 5),(47, 5, 5),(48, 6, 0),(49, 0, 0),(50, 1, 0),(51, 2, 0),(52, 3, 1),(53, 4, 1),(54, 5, 1),(55, 6, 1),(56, 0, 2),(57, 1, 2),(58, 2, 2),(59, 3, 2),(60, 4, 3),(61, 5, 3),(62, 6, 3),(63, 0, 3),(64, 1, 4),(65, 2, 4),(66, 3, 4),(67, 4, 4),(68, 5, 5),(69, 6, 5),(70, 0, 5),(71, 1, 5),(72, 2, 0),(73, 3, 0),(74, 4, 0),(75, 5, 0),(76, 6, 1),(77, 0, 1),(78, 1, 1),(79, 2, 1),(80, 3, 2);
-- A
SELECT /*+ NO_INDEX_MERGE(t) */ id FROM t WHERE a=0 AND b=1 ORDER BY id;
-- A 轮返回 [[7],[28],[77]]
-- A
EXPLAIN SELECT /*+ INDEX_MERGE(t ia,ib) */ id FROM t WHERE a=0 AND b=1 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"index_merge","ia,ib","ia,ib","5,5",null,2,100.0,"Using intersect(ia,ib); Using where; Using index; Using filesort"]]
-- A
SELECT /*+ INDEX_MERGE(t ia,ib) */ id FROM t WHERE a=0 AND b=1 ORDER BY id;
-- A 轮返回 []
```

## merge-DESC-AND-1

R01 · 第 5 步 · 关联编号 106207

预期 `{"rows":[[29],[78]]}`，两轮均得到 `{"rows":[]}`。

```sql
-- A
CREATE TABLE t(id INT,a INT,b INT, PRIMARY KEY(id DESC), KEY ia(a),KEY ib(b));
-- A
INSERT INTO t VALUES (1, 1, 0),(2, 2, 0),(3, 3, 0),(4, 4, 1),(5, 5, 1),(6, 6, 1),(7, 0, 1),(8, 1, 2),(9, 2, 2),(10, 3, 2),(11, 4, 2),(12, 5, 3),(13, 6, 3),(14, 0, 3),(15, 1, 3),(16, 2, 4),(17, 3, 4),(18, 4, 4),(19, 5, 4),(20, 6, 5),(21, 0, 5),(22, 1, 5),(23, 2, 5),(24, 3, 0),(25, 4, 0),(26, 5, 0),(27, 6, 0),(28, 0, 1),(29, 1, 1),(30, 2, 1),(31, 3, 1),(32, 4, 2),(33, 5, 2),(34, 6, 2),(35, 0, 2),(36, 1, 3),(37, 2, 3),(38, 3, 3),(39, 4, 3),(40, 5, 4),(41, 6, 4),(42, 0, 4),(43, 1, 4),(44, 2, 5),(45, 3, 5),(46, 4, 5),(47, 5, 5),(48, 6, 0),(49, 0, 0),(50, 1, 0),(51, 2, 0),(52, 3, 1),(53, 4, 1),(54, 5, 1),(55, 6, 1),(56, 0, 2),(57, 1, 2),(58, 2, 2),(59, 3, 2),(60, 4, 3),(61, 5, 3),(62, 6, 3),(63, 0, 3),(64, 1, 4),(65, 2, 4),(66, 3, 4),(67, 4, 4),(68, 5, 5),(69, 6, 5),(70, 0, 5),(71, 1, 5),(72, 2, 0),(73, 3, 0),(74, 4, 0),(75, 5, 0),(76, 6, 1),(77, 0, 1),(78, 1, 1),(79, 2, 1),(80, 3, 2);
-- A
SELECT /*+ NO_INDEX_MERGE(t) */ id FROM t WHERE a=1 AND b=1 ORDER BY id;
-- A 轮返回 [[29],[78]]
-- A
EXPLAIN SELECT /*+ INDEX_MERGE(t ia,ib) */ id FROM t WHERE a=1 AND b=1 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"index_merge","ia,ib","ia,ib","5,5",null,2,100.0,"Using intersect(ia,ib); Using where; Using index; Using filesort"]]
-- A
SELECT /*+ INDEX_MERGE(t ia,ib) */ id FROM t WHERE a=1 AND b=1 ORDER BY id;
-- A 轮返回 []
```

## merge-DESC-AND-2

R01 · 第 5 步 · 关联编号 106207

预期 `{"rows":[[30],[79]]}`，两轮均得到 `{"rows":[[79]]}`。

```sql
-- A
CREATE TABLE t(id INT,a INT,b INT, PRIMARY KEY(id DESC), KEY ia(a),KEY ib(b));
-- A
INSERT INTO t VALUES (1, 1, 0),(2, 2, 0),(3, 3, 0),(4, 4, 1),(5, 5, 1),(6, 6, 1),(7, 0, 1),(8, 1, 2),(9, 2, 2),(10, 3, 2),(11, 4, 2),(12, 5, 3),(13, 6, 3),(14, 0, 3),(15, 1, 3),(16, 2, 4),(17, 3, 4),(18, 4, 4),(19, 5, 4),(20, 6, 5),(21, 0, 5),(22, 1, 5),(23, 2, 5),(24, 3, 0),(25, 4, 0),(26, 5, 0),(27, 6, 0),(28, 0, 1),(29, 1, 1),(30, 2, 1),(31, 3, 1),(32, 4, 2),(33, 5, 2),(34, 6, 2),(35, 0, 2),(36, 1, 3),(37, 2, 3),(38, 3, 3),(39, 4, 3),(40, 5, 4),(41, 6, 4),(42, 0, 4),(43, 1, 4),(44, 2, 5),(45, 3, 5),(46, 4, 5),(47, 5, 5),(48, 6, 0),(49, 0, 0),(50, 1, 0),(51, 2, 0),(52, 3, 1),(53, 4, 1),(54, 5, 1),(55, 6, 1),(56, 0, 2),(57, 1, 2),(58, 2, 2),(59, 3, 2),(60, 4, 3),(61, 5, 3),(62, 6, 3),(63, 0, 3),(64, 1, 4),(65, 2, 4),(66, 3, 4),(67, 4, 4),(68, 5, 5),(69, 6, 5),(70, 0, 5),(71, 1, 5),(72, 2, 0),(73, 3, 0),(74, 4, 0),(75, 5, 0),(76, 6, 1),(77, 0, 1),(78, 1, 1),(79, 2, 1),(80, 3, 2);
-- A
SELECT /*+ NO_INDEX_MERGE(t) */ id FROM t WHERE a=2 AND b=1 ORDER BY id;
-- A 轮返回 [[30],[79]]
-- A
EXPLAIN SELECT /*+ INDEX_MERGE(t ia,ib) */ id FROM t WHERE a=2 AND b=1 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"index_merge","ia,ib","ia,ib","5,5",null,2,100.0,"Using intersect(ia,ib); Using where; Using index; Using filesort"]]
-- A
SELECT /*+ INDEX_MERGE(t ia,ib) */ id FROM t WHERE a=2 AND b=1 ORDER BY id;
-- A 轮返回 [[79]]
```

## merge-DESC-OR-0

R01 · 第 5 步 · 关联编号 106207

预期 `{"rows":[[4],[5],[6],[7],[14],[21],[28],[29],[30],[31],[35],[42],[49],[52],[53],[54],[55],[56],[63],[70],[76],[77],[78],[79]]}`，两轮均得到 `{"rows":[[4],[5],[6],[7],[7],[14],[21],[28],[28],[29],[30],[31],[35],[42],[49],[52],[53],[54],[55],[56],[63],[70],[76],[77],[77],[78],[79]]}`。

```sql
-- A
CREATE TABLE t(id INT,a INT,b INT, PRIMARY KEY(id DESC), KEY ia(a),KEY ib(b));
-- A
INSERT INTO t VALUES (1, 1, 0),(2, 2, 0),(3, 3, 0),(4, 4, 1),(5, 5, 1),(6, 6, 1),(7, 0, 1),(8, 1, 2),(9, 2, 2),(10, 3, 2),(11, 4, 2),(12, 5, 3),(13, 6, 3),(14, 0, 3),(15, 1, 3),(16, 2, 4),(17, 3, 4),(18, 4, 4),(19, 5, 4),(20, 6, 5),(21, 0, 5),(22, 1, 5),(23, 2, 5),(24, 3, 0),(25, 4, 0),(26, 5, 0),(27, 6, 0),(28, 0, 1),(29, 1, 1),(30, 2, 1),(31, 3, 1),(32, 4, 2),(33, 5, 2),(34, 6, 2),(35, 0, 2),(36, 1, 3),(37, 2, 3),(38, 3, 3),(39, 4, 3),(40, 5, 4),(41, 6, 4),(42, 0, 4),(43, 1, 4),(44, 2, 5),(45, 3, 5),(46, 4, 5),(47, 5, 5),(48, 6, 0),(49, 0, 0),(50, 1, 0),(51, 2, 0),(52, 3, 1),(53, 4, 1),(54, 5, 1),(55, 6, 1),(56, 0, 2),(57, 1, 2),(58, 2, 2),(59, 3, 2),(60, 4, 3),(61, 5, 3),(62, 6, 3),(63, 0, 3),(64, 1, 4),(65, 2, 4),(66, 3, 4),(67, 4, 4),(68, 5, 5),(69, 6, 5),(70, 0, 5),(71, 1, 5),(72, 2, 0),(73, 3, 0),(74, 4, 0),(75, 5, 0),(76, 6, 1),(77, 0, 1),(78, 1, 1),(79, 2, 1),(80, 3, 2);
-- A
SELECT /*+ NO_INDEX_MERGE(t) */ id FROM t WHERE a=0 OR b=1 ORDER BY id;
-- A 轮返回 [[4],[5],[6],[7],[14],[21],[28],[29],[30],[31],[35],[42],[49],[52],[53],[54],[55],[56],[63],[70],[76],[77],[78],[79]]
-- A
EXPLAIN SELECT /*+ INDEX_MERGE(t ia,ib) */ id FROM t WHERE a=0 OR b=1 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"index_merge","ia,ib","ia,ib","5,5",null,27,100.0,"Using union(ia,ib); Using where; Using filesort"]]
-- A
SELECT /*+ INDEX_MERGE(t ia,ib) */ id FROM t WHERE a=0 OR b=1 ORDER BY id;
-- A 轮返回 [[4],[5],[6],[7],[7],[14],[21],[28],[28],[29],[30],[31],[35],[42],[49],[52],[53],[54],[55],[56],[63],[70],[76],[77],[77],[78],[79]]
```

## merge-DESC-OR-1

R01 · 第 5 步 · 关联编号 106207

预期 `{"rows":[[1],[4],[5],[6],[7],[8],[15],[22],[28],[29],[30],[31],[36],[43],[50],[52],[53],[54],[55],[57],[64],[71],[76],[77],[78],[79]]}`，两轮均得到 `{"rows":[[1],[4],[5],[6],[7],[8],[15],[22],[28],[29],[29],[30],[31],[36],[43],[50],[52],[53],[54],[55],[57],[64],[71],[76],[77],[78],[78],[79]]}`。

```sql
-- A
CREATE TABLE t(id INT,a INT,b INT, PRIMARY KEY(id DESC), KEY ia(a),KEY ib(b));
-- A
INSERT INTO t VALUES (1, 1, 0),(2, 2, 0),(3, 3, 0),(4, 4, 1),(5, 5, 1),(6, 6, 1),(7, 0, 1),(8, 1, 2),(9, 2, 2),(10, 3, 2),(11, 4, 2),(12, 5, 3),(13, 6, 3),(14, 0, 3),(15, 1, 3),(16, 2, 4),(17, 3, 4),(18, 4, 4),(19, 5, 4),(20, 6, 5),(21, 0, 5),(22, 1, 5),(23, 2, 5),(24, 3, 0),(25, 4, 0),(26, 5, 0),(27, 6, 0),(28, 0, 1),(29, 1, 1),(30, 2, 1),(31, 3, 1),(32, 4, 2),(33, 5, 2),(34, 6, 2),(35, 0, 2),(36, 1, 3),(37, 2, 3),(38, 3, 3),(39, 4, 3),(40, 5, 4),(41, 6, 4),(42, 0, 4),(43, 1, 4),(44, 2, 5),(45, 3, 5),(46, 4, 5),(47, 5, 5),(48, 6, 0),(49, 0, 0),(50, 1, 0),(51, 2, 0),(52, 3, 1),(53, 4, 1),(54, 5, 1),(55, 6, 1),(56, 0, 2),(57, 1, 2),(58, 2, 2),(59, 3, 2),(60, 4, 3),(61, 5, 3),(62, 6, 3),(63, 0, 3),(64, 1, 4),(65, 2, 4),(66, 3, 4),(67, 4, 4),(68, 5, 5),(69, 6, 5),(70, 0, 5),(71, 1, 5),(72, 2, 0),(73, 3, 0),(74, 4, 0),(75, 5, 0),(76, 6, 1),(77, 0, 1),(78, 1, 1),(79, 2, 1),(80, 3, 2);
-- A
SELECT /*+ NO_INDEX_MERGE(t) */ id FROM t WHERE a=1 OR b=1 ORDER BY id;
-- A 轮返回 [[1],[4],[5],[6],[7],[8],[15],[22],[28],[29],[30],[31],[36],[43],[50],[52],[53],[54],[55],[57],[64],[71],[76],[77],[78],[79]]
-- A
EXPLAIN SELECT /*+ INDEX_MERGE(t ia,ib) */ id FROM t WHERE a=1 OR b=1 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"index_merge","ia,ib","ia,ib","5,5",null,28,100.0,"Using union(ia,ib); Using where; Using filesort"]]
-- A
SELECT /*+ INDEX_MERGE(t ia,ib) */ id FROM t WHERE a=1 OR b=1 ORDER BY id;
-- A 轮返回 [[1],[4],[5],[6],[7],[8],[15],[22],[28],[29],[29],[30],[31],[36],[43],[50],[52],[53],[54],[55],[57],[64],[71],[76],[77],[78],[78],[79]]
```

## merge-DESC-OR-2

R01 · 第 5 步 · 关联编号 106207

预期 `{"rows":[[2],[4],[5],[6],[7],[9],[16],[23],[28],[29],[30],[31],[37],[44],[51],[52],[53],[54],[55],[58],[65],[72],[76],[77],[78],[79]]}`，两轮均得到 `{"rows":[[2],[4],[5],[6],[7],[9],[16],[23],[28],[29],[30],[30],[31],[37],[44],[51],[52],[53],[54],[55],[58],[65],[72],[76],[77],[78],[79],[79]]}`。

```sql
-- A
CREATE TABLE t(id INT,a INT,b INT, PRIMARY KEY(id DESC), KEY ia(a),KEY ib(b));
-- A
INSERT INTO t VALUES (1, 1, 0),(2, 2, 0),(3, 3, 0),(4, 4, 1),(5, 5, 1),(6, 6, 1),(7, 0, 1),(8, 1, 2),(9, 2, 2),(10, 3, 2),(11, 4, 2),(12, 5, 3),(13, 6, 3),(14, 0, 3),(15, 1, 3),(16, 2, 4),(17, 3, 4),(18, 4, 4),(19, 5, 4),(20, 6, 5),(21, 0, 5),(22, 1, 5),(23, 2, 5),(24, 3, 0),(25, 4, 0),(26, 5, 0),(27, 6, 0),(28, 0, 1),(29, 1, 1),(30, 2, 1),(31, 3, 1),(32, 4, 2),(33, 5, 2),(34, 6, 2),(35, 0, 2),(36, 1, 3),(37, 2, 3),(38, 3, 3),(39, 4, 3),(40, 5, 4),(41, 6, 4),(42, 0, 4),(43, 1, 4),(44, 2, 5),(45, 3, 5),(46, 4, 5),(47, 5, 5),(48, 6, 0),(49, 0, 0),(50, 1, 0),(51, 2, 0),(52, 3, 1),(53, 4, 1),(54, 5, 1),(55, 6, 1),(56, 0, 2),(57, 1, 2),(58, 2, 2),(59, 3, 2),(60, 4, 3),(61, 5, 3),(62, 6, 3),(63, 0, 3),(64, 1, 4),(65, 2, 4),(66, 3, 4),(67, 4, 4),(68, 5, 5),(69, 6, 5),(70, 0, 5),(71, 1, 5),(72, 2, 0),(73, 3, 0),(74, 4, 0),(75, 5, 0),(76, 6, 1),(77, 0, 1),(78, 1, 1),(79, 2, 1),(80, 3, 2);
-- A
SELECT /*+ NO_INDEX_MERGE(t) */ id FROM t WHERE a=2 OR b=1 ORDER BY id;
-- A 轮返回 [[2],[4],[5],[6],[7],[9],[16],[23],[28],[29],[30],[31],[37],[44],[51],[52],[53],[54],[55],[58],[65],[72],[76],[77],[78],[79]]
-- A
EXPLAIN SELECT /*+ INDEX_MERGE(t ia,ib) */ id FROM t WHERE a=2 OR b=1 ORDER BY id;
-- A 轮返回 [[1,"SIMPLE","t",null,"index_merge","ia,ib","ia,ib","5,5",null,28,100.0,"Using union(ia,ib); Using where; Using filesort"]]
-- A
SELECT /*+ INDEX_MERGE(t ia,ib) */ id FROM t WHERE a=2 OR b=1 ORDER BY id;
-- A 轮返回 [[2],[4],[5],[6],[7],[9],[16],[23],[28],[29],[30],[30],[31],[37],[44],[51],[52],[53],[54],[55],[58],[65],[72],[76],[77],[78],[79],[79]]
```

## function-JOIN

R05 · 第 9 步 · 关联编号 114235

预期 `{"rows":[[1]]}`，两轮均得到 `{"rows":[[6]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY);
-- A
INSERT INTO t VALUES(1),(2);
-- A
CREATE TABLE b(id INT PRIMARY KEY);
-- A
INSERT INTO b VALUES(2),(3),(4);
-- A
CREATE FUNCTION f() RETURNS INT DETERMINISTIC READS SQL DATA RETURN (SELECT COUNT(*) FROM t JOIN b ON t.id=b.id);
-- A
SELECT f();
-- A 轮返回 [[1]]
-- A
ALTER TABLE b ADD COLUMN y INT;
-- A
SELECT COUNT(*) FROM t JOIN b ON t.id=b.id;
-- A 轮返回 [[1]]
-- A
SELECT f();
-- A 轮返回 [[6]]
```

## function-LEFT

R05 · 第 9 步 · 关联编号 114235

预期 `{"rows":[[2]]}`，两轮均得到 `{"rows":[[6]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY);
-- A
INSERT INTO t VALUES(1),(2);
-- A
CREATE TABLE b(id INT PRIMARY KEY);
-- A
INSERT INTO b VALUES(2),(3),(4);
-- A
CREATE FUNCTION f() RETURNS INT DETERMINISTIC READS SQL DATA RETURN (SELECT COUNT(*) FROM t LEFT JOIN b ON t.id=b.id);
-- A
SELECT f();
-- A 轮返回 [[2]]
-- A
ALTER TABLE b ADD COLUMN y INT;
-- A
SELECT COUNT(*) FROM t LEFT JOIN b ON t.id=b.id;
-- A 轮返回 [[2]]
-- A
SELECT f();
-- A 轮返回 [[6]]
```

## emptyps-SUM

R08 · 第 10 步 · 关联编号 35689804,35730982

预期 `{"rows":[[null]]}`，两轮均得到 `{"rows":[[1]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY);
-- A
INSERT INTO t VALUES(1);
-- A
PREPARE p FROM 'SELECT SUM(id) FROM t WHERE id=?';
-- A
SET @x=3;
-- A
EXECUTE p USING @x;
-- A 轮返回 [[null]]
-- A
SET @x=1;
-- A
EXECUTE p USING @x;
-- A 轮返回 [[1]]
-- A
SET @x=3;
-- A
SELECT SUM(id) FROM t WHERE id=3;
-- A 轮返回 [[null]]
-- A
EXECUTE p USING @x;
-- A 轮返回 [[1]]
```

## emptyps-GROUP_CONCAT

R08 · 第 10 步 · 关联编号 35689804,35730982

预期 `{"rows":[[null]]}`，两轮均得到 `{"rows":[["1"]]}`。

```sql
-- A
CREATE TABLE t(id INT PRIMARY KEY);
-- A
INSERT INTO t VALUES(1);
-- A
PREPARE p FROM 'SELECT GROUP_CONCAT(id) FROM t WHERE id=?';
-- A
SET @x=3;
-- A
EXECUTE p USING @x;
-- A 轮返回 [[null]]
-- A
SET @x=1;
-- A
EXECUTE p USING @x;
-- A 轮返回 [["1"]]
-- A
SET @x=3;
-- A
SELECT GROUP_CONCAT(id) FROM t WHERE id=3;
-- A 轮返回 [[null]]
-- A
EXECUTE p USING @x;
-- A 轮返回 [["1"]]
```
