# 分区边界、重组与交换

[补充用例](README.md) · MySQL 8.0.22 · `reg-partition` · 两轮实测通过

先用上界 6 拒绝越界值，随后加入 MAXVALUE，再对照跨区更新、分区重组、验证交换及截断前后的主键集合。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_partition(id INT NOT NULL,k INT NOT NULL, PRIMARY KEY(id,k)) ENGINE=InnoDB PARTITION BY RANGE(k) (PARTITION p0 VALUES LESS THAN (3), PARTITION p1 VALUES LESS THAN (6));
```

## 2 · 预期成功 · 影响 2 行 · 警告码 []

```sql
INSERT INTO sc_partition VALUES (1,2),(2,5);
```

## 3 · 预期错误 1526

```sql
UPDATE sc_partition SET k=6 WHERE id=2;
```

## 4 · 预期行

```sql
SELECT id,k FROM sc_partition ORDER BY id;
```

```json
[[1, 2], [2, 5]]
```

## 5 · 预期成功

```sql
ALTER TABLE sc_partition ADD PARTITION (PARTITION p2 VALUES LESS THAN MAXVALUE);
```

## 6 · 预期成功 · 影响 1 行 · 警告码 []

```sql
UPDATE sc_partition SET k=6 WHERE id=2;
```

## 7 · 预期行

```sql
SELECT * FROM sc_partition PARTITION (p1);
```

```json
[]
```

## 8 · 预期行

```sql
SELECT * FROM sc_partition PARTITION (p2);
```

```json
[[2, 6]]
```

## 9 · 预期成功

```sql
ALTER TABLE sc_partition REORGANIZE PARTITION p2 INTO (PARTITION p6 VALUES LESS THAN (7), PARTITION p7 VALUES LESS THAN MAXVALUE);
```

## 10 · 预期行

```sql
SELECT * FROM sc_partition PARTITION (p6);
```

```json
[[2, 6]]
```

## 11 · 预期成功

```sql
CREATE TABLE sc_swap(id INT NOT NULL,k INT NOT NULL, PRIMARY KEY(id,k)) ENGINE=InnoDB;
```

## 12 · 预期成功 · 影响 1 行 · 警告码 []

```sql
INSERT INTO sc_swap VALUES (3,7);
```

## 13 · 预期错误 1737

```sql
ALTER TABLE sc_partition EXCHANGE PARTITION p6 WITH TABLE sc_swap WITH VALIDATION;
```

## 14 · 预期行

```sql
SELECT id,k FROM sc_partition ORDER BY id;
```

```json
[[1, 2], [2, 6]]
```

## 15 · 预期行

```sql
SELECT * FROM sc_swap;
```

```json
[[3, 7]]
```

## 16 · 预期成功 · 影响 1 行 · 警告码 []

```sql
UPDATE sc_swap SET k=6;
```

## 17 · 预期成功

```sql
ALTER TABLE sc_partition EXCHANGE PARTITION p6 WITH TABLE sc_swap WITH VALIDATION;
```

## 18 · 预期行

```sql
SELECT id,k FROM sc_partition ORDER BY id;
```

```json
[[1, 2], [3, 6]]
```

## 19 · 预期行

```sql
SELECT * FROM sc_swap;
```

```json
[[2, 6]]
```

## 20 · 预期成功

```sql
ALTER TABLE sc_partition TRUNCATE PARTITION p6;
```

## 21 · 预期行

```sql
SELECT id,k FROM sc_partition ORDER BY id;
```

```json
[[1, 2]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_swap;
DROP TABLE sc_partition;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.9.1 alter-table-partition-operations](https://dev.mysql.com/doc/refman/8.0/en/alter-table-partition-operations.html)
- [15.2.17 update](https://dev.mysql.com/doc/refman/8.0/en/update.html)
- [15.2.2 delete](https://dev.mysql.com/doc/refman/8.0/en/delete.html)

关联目录项　`15.1-ALTER-TABLE-PARTITION` · `15.2-UPDATE` · `15.2-DELETE`
