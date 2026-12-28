# 四种单层分区的行归属

[补充用例](README.md) · MySQL 8.0.22 · `reg-check-partitions` · 两轮实测通过

同一组输入分别核分区名称、方法、全表和分区内主键。KEY 核同键同桶，RANGE 和 LIST 核越界失败后原表。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_p_hash(id INT,k INT NOT NULL) ENGINE=InnoDB PARTITION BY HASH(k) PARTITIONS 2;
```

## 2 · 预期行

```sql
SELECT PARTITION_NAME,PARTITION_METHOD FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_p_hash' ORDER BY PARTITION_NAME;
```

```json
[["p0", "HASH"], ["p1", "HASH"]]
```

## 3 · 预期成功 · 影响 4 行 · 警告码 []

```sql
INSERT INTO sc_p_hash VALUES (10,8),(11,9),(12,10),(13,11);
```

## 4 · 预期行

```sql
SELECT id,k FROM sc_p_hash ORDER BY id;
```

```json
[[10, 8], [11, 9], [12, 10], [13, 11]]
```

## 5 · 预期行

```sql
SELECT id FROM sc_p_hash PARTITION(p0) ORDER BY id;
```

```json
[[10], [12]]
```

## 6 · 预期行

```sql
SELECT id FROM sc_p_hash PARTITION(p1) ORDER BY id;
```

```json
[[11], [13]]
```

## 7 · 预期成功

```sql
CREATE TABLE sc_p_range(id INT,k INT NOT NULL) ENGINE=InnoDB PARTITION BY RANGE(k) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN (20));
```

## 8 · 预期行

```sql
SELECT PARTITION_NAME,PARTITION_METHOD FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_p_range' ORDER BY PARTITION_NAME;
```

```json
[["p0", "RANGE"], ["p1", "RANGE"]]
```

## 9 · 预期成功 · 影响 4 行 · 警告码 []

```sql
INSERT INTO sc_p_range VALUES (10,8),(11,9),(12,10),(13,11);
```

## 10 · 预期行

```sql
SELECT id,k FROM sc_p_range ORDER BY id;
```

```json
[[10, 8], [11, 9], [12, 10], [13, 11]]
```

## 11 · 预期行

```sql
SELECT id FROM sc_p_range PARTITION(p0) ORDER BY id;
```

```json
[[10], [11]]
```

## 12 · 预期行

```sql
SELECT id FROM sc_p_range PARTITION(p1) ORDER BY id;
```

```json
[[12], [13]]
```

## 13 · 预期错误 1526

```sql
INSERT INTO sc_p_range VALUES (14,20);
```

## 14 · 预期行

```sql
SELECT id,k FROM sc_p_range ORDER BY id;
```

```json
[[10, 8], [11, 9], [12, 10], [13, 11]]
```

## 15 · 预期成功

```sql
CREATE TABLE sc_p_key(id INT,k INT NOT NULL) ENGINE=InnoDB PARTITION BY KEY(k) PARTITIONS 2;
```

## 16 · 预期行

```sql
SELECT PARTITION_NAME,PARTITION_METHOD FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_p_key' ORDER BY PARTITION_NAME;
```

```json
[["p0", "KEY"], ["p1", "KEY"]]
```

## 17 · 预期成功 · 影响 4 行 · 警告码 []

```sql
INSERT INTO sc_p_key VALUES (10,8),(11,9),(12,10),(13,11);
```

## 18 · 预期行

```sql
SELECT id,k FROM sc_p_key ORDER BY id;
```

```json
[[10, 8], [11, 9], [12, 10], [13, 11]]
```

## 19 · 预期成功 · 影响 2 行 · 警告码 []

```sql
INSERT INTO sc_p_key VALUES (14,8),(15,11);
```

## 20 · 预期行

```sql
SELECT k,COUNT(DISTINCT bucket),GROUP_CONCAT(id ORDER BY id) FROM (SELECT 0 AS bucket,id,k FROM sc_p_key PARTITION(p0) UNION ALL SELECT 1,id,k FROM sc_p_key PARTITION(p1)) AS routed GROUP BY k ORDER BY k;
```

```json
[[8, 1, "10,14"], [9, 1, "11"], [10, 1, "12"], [11, 1, "13,15"]]
```

## 21 · 预期成功

```sql
CREATE TABLE sc_p_list(id INT,k INT NOT NULL) ENGINE=InnoDB PARTITION BY LIST(k) (PARTITION p0 VALUES IN (8,11), PARTITION p1 VALUES IN (9,10));
```

## 22 · 预期行

```sql
SELECT PARTITION_NAME,PARTITION_METHOD FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_p_list' ORDER BY PARTITION_NAME;
```

```json
[["p0", "LIST"], ["p1", "LIST"]]
```

## 23 · 预期成功 · 影响 4 行 · 警告码 []

```sql
INSERT INTO sc_p_list VALUES (10,8),(11,9),(12,10),(13,11);
```

## 24 · 预期行

```sql
SELECT id,k FROM sc_p_list ORDER BY id;
```

```json
[[10, 8], [11, 9], [12, 10], [13, 11]]
```

## 25 · 预期行

```sql
SELECT id FROM sc_p_list PARTITION(p0) ORDER BY id;
```

```json
[[10], [13]]
```

## 26 · 预期行

```sql
SELECT id FROM sc_p_list PARTITION(p1) ORDER BY id;
```

```json
[[11], [12]]
```

## 27 · 预期错误 1526

```sql
INSERT INTO sc_p_list VALUES (14,20);
```

## 28 · 预期行

```sql
SELECT id,k FROM sc_p_list ORDER BY id;
```

```json
[[10, 8], [11, 9], [12, 10], [13, 11]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_p_list;
DROP TABLE sc_p_key;
DROP TABLE sc_p_range;
DROP TABLE sc_p_hash;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [26.2.4 partitioning-hash](https://dev.mysql.com/doc/refman/8.0/en/partitioning-hash.html)
- [26.2.1 partitioning-range](https://dev.mysql.com/doc/refman/8.0/en/partitioning-range.html)
- [26.2.5 partitioning-key](https://dev.mysql.com/doc/refman/8.0/en/partitioning-key.html)
- [26.2.2 partitioning-list](https://dev.mysql.com/doc/refman/8.0/en/partitioning-list.html)
- [26.5 partitioning-selection](https://dev.mysql.com/doc/refman/8.0/en/partitioning-selection.html)

关联目录项　`15.1-CREATE-TABLE`
