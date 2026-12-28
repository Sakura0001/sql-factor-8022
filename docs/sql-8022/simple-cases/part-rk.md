# RANGE + KEY

[补充用例](README.md) · MySQL 8.0.22 · `part-rk` · 两轮实测通过

按 k 定父分区，按 b 定子分区。四个子分区用 UNION ALL 保留重数，核每个 id 恰好出现一次。对比 9 与 10、未覆盖的 20、跨区更新与删除。同一父分区中给相同 b 插入不同 k 的配对行。按父分区与 b 核主键集合和命中的子分区数，包括跨区更新的 id=2。KEY 桶号不写死。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_rk(id INT NOT NULL,k INT NOT NULL,b INT NOT NULL) ENGINE=InnoDB
PARTITION BY RANGE(k) SUBPARTITION BY KEY(b) (
 PARTITION p0 VALUES LESS THAN (10) (SUBPARTITION s00, SUBPARTITION s01),
 PARTITION p1 VALUES LESS THAN (20) (SUBPARTITION s10, SUBPARTITION s11)
);
```

## 2 · 预期行

```sql
SELECT PARTITION_NAME,SUBPARTITION_NAME,PARTITION_METHOD,SUBPARTITION_METHOD
FROM information_schema.PARTITIONS
WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_rk' ORDER BY 1,2;
```

```json
[["p0", "s00", "RANGE", "KEY"], ["p0", "s01", "RANGE", "KEY"], ["p1", "s10", "RANGE", "KEY"], ["p1", "s11", "RANGE", "KEY"]]
```

## 3 · 预期成功

```sql
INSERT INTO sc_rk VALUES (1,1,2),(2,9,3),(3,10,4),(4,19,5);
```

## 4 · 预期行

```sql
SELECT id,k,b FROM sc_rk ORDER BY id;
```

```json
[[1, 1, 2], [2, 9, 3], [3, 10, 4], [4, 19, 5]]
```

## 5 · 预期行

```sql
SELECT parent_id,id FROM (SELECT '0' AS parent_id,id FROM sc_rk PARTITION(s00) UNION ALL SELECT '0' AS parent_id,id FROM sc_rk PARTITION(s01) UNION ALL SELECT '1' AS parent_id,id FROM sc_rk PARTITION(s10) UNION ALL SELECT '1' AS parent_id,id FROM sc_rk PARTITION(s11)) AS hits ORDER BY parent_id,id;
```

```json
[["0", 1], ["0", 2], ["1", 3], ["1", 4]]
```

## 6 · 预期行

```sql
SELECT id FROM sc_rk PARTITION(s00,s01) ORDER BY id;
```

```json
[[1], [2]]
```

## 7 · 计划观察

```sql
EXPLAIN SELECT id FROM sc_rk WHERE k=10 AND b=4;
```

记录 partitions 和访问方式，另查真实命中行。KEY 的桶号不作常量。

## 8 · 预期行

```sql
SELECT id FROM sc_rk WHERE k=10 AND b=4;
```

```json
[[3]]
```

## 9 · 预期错误 1526

```sql
INSERT INTO sc_rk VALUES (5,20,6);
```

## 10 · 预期行

```sql
SELECT id,k,b FROM sc_rk ORDER BY id;
```

```json
[[1, 1, 2], [2, 9, 3], [3, 10, 4], [4, 19, 5]]
```

## 11 · 预期成功

```sql
UPDATE sc_rk SET k=10 WHERE id=2;
```

## 12 · 预期行

```sql
SELECT parent_id,id FROM (SELECT '0' AS parent_id,id FROM sc_rk PARTITION(s00) UNION ALL SELECT '0' AS parent_id,id FROM sc_rk PARTITION(s01) UNION ALL SELECT '1' AS parent_id,id FROM sc_rk PARTITION(s10) UNION ALL SELECT '1' AS parent_id,id FROM sc_rk PARTITION(s11)) AS hits ORDER BY parent_id,id;
```

```json
[["0", 1], ["1", 2], ["1", 3], ["1", 4]]
```

## 13 · 预期成功

```sql
DELETE FROM sc_rk WHERE id=3;
```

## 14 · 预期行

```sql
SELECT id,k,b FROM sc_rk ORDER BY id;
```

```json
[[1, 1, 2], [2, 10, 3], [4, 19, 5]]
```

## 15 · 预期成功

```sql
INSERT INTO sc_rk VALUES (6,9,2),(7,19,3),(8,10,5);
```

## 16 · 预期行

```sql
SELECT p,b,COUNT(DISTINCT bucket),GROUP_CONCAT(id ORDER BY id)
FROM (SELECT 0 AS p,0 AS bucket,id,b FROM sc_rk PARTITION(s00)
UNION ALL SELECT 0 AS p,1 AS bucket,id,b FROM sc_rk PARTITION(s01)
UNION ALL SELECT 1 AS p,0 AS bucket,id,b FROM sc_rk PARTITION(s10)
UNION ALL SELECT 1 AS p,1 AS bucket,id,b FROM sc_rk PARTITION(s11)) AS routed GROUP BY p,b ORDER BY p,b;
```

```json
[[0, 2, 1, "1,6"], [1, 3, 1, "2,7"], [1, 5, 1, "4,8"]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_rk;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [26.2.6 partitioning-subpartitions](https://dev.mysql.com/doc/refman/8.0/en/partitioning-subpartitions.html)
- [26.2.1 partitioning-range](https://dev.mysql.com/doc/refman/8.0/en/partitioning-range.html)
- [26.2.5 partitioning-key](https://dev.mysql.com/doc/refman/8.0/en/partitioning-key.html)
- [26.5 partitioning-selection](https://dev.mysql.com/doc/refman/8.0/en/partitioning-selection.html)

关联目录项　`15.1-CREATE-TABLE` · `15.1-ALTER-TABLE-PARTITION`
