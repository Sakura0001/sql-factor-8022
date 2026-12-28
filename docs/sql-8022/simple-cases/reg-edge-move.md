# 分区内冲突更新、跨区迁移与保存点

[补充用例](README.md) · MySQL 8.0.22 · `reg-edge-move` · 两轮实测通过

冲突更新试图迁移到已有主键，随后成功跨区。替换写再回滚，逐分区核主键、生成列和索引查找。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_p(id INT PRIMARY KEY,n INT,g INT AS (n*2) STORED,KEY ix(g)) ENGINE=InnoDB PARTITION BY RANGE(id)(PARTITION lo VALUES LESS THAN (10),PARTITION hi VALUES LESS THAN MAXVALUE);
```

## 2 · 预期成功

```sql
INSERT INTO sc_p(id,n) VALUES(1,2),(11,3);
```

## 3 · 预期成功

```sql
START TRANSACTION;
```

## 4 · 预期成功

```sql
SAVEPOINT s;
```

## 5 · 预期错误 1062

```sql
INSERT INTO sc_p(id,n) VALUES(1,9) ON DUPLICATE KEY UPDATE id=11,n=9;
```

## 6 · 预期行

```sql
SELECT 'lo',id,n,g FROM sc_p PARTITION(lo) UNION ALL SELECT 'hi',id,n,g FROM sc_p PARTITION(hi) ORDER BY id;
```

```json
[["lo", 1, 2, 4], ["hi", 11, 3, 6]]
```

## 7 · 预期成功

```sql
INSERT INTO sc_p(id,n) VALUES(1,9) ON DUPLICATE KEY UPDATE id=10,n=9;
```

## 8 · 预期行

```sql
SELECT 'lo',id,n,g FROM sc_p PARTITION(lo) UNION ALL SELECT 'hi',id,n,g FROM sc_p PARTITION(hi) ORDER BY id;
```

```json
[["hi", 10, 9, 18], ["hi", 11, 3, 6]]
```

## 9 · 预期成功

```sql
REPLACE INTO sc_p(id,n) VALUES(10,4);
```

## 10 · 预期行

```sql
SELECT id,g FROM sc_p FORCE INDEX(ix) WHERE g IN (4,8,18) ORDER BY id;
```

```json
[[10, 8]]
```

## 11 · 预期成功

```sql
ROLLBACK TO s;
```

## 12 · 预期行

```sql
SELECT 'lo',id,n,g FROM sc_p PARTITION(lo) UNION ALL SELECT 'hi',id,n,g FROM sc_p PARTITION(hi) ORDER BY id;
```

```json
[["lo", 1, 2, 4], ["hi", 11, 3, 6]]
```

## 13 · 预期行

```sql
SELECT id,g FROM sc_p FORCE INDEX(ix) WHERE g IN (4,8,18) ORDER BY id;
```

```json
[[1, 4]]
```

## 14 · 预期成功

```sql
COMMIT;
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_p;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.7 insert](https://dev.mysql.com/doc/refman/8.0/en/insert.html)
- [15.2.12 replace](https://dev.mysql.com/doc/refman/8.0/en/replace.html)
- [15.2.17 update](https://dev.mysql.com/doc/refman/8.0/en/update.html)

关联目录项　`15.2-INSERT-ON-DUPLICATE-KEY-UPDATE` · `15.2-REPLACE` · `15.2-UPDATE` · `15.1-GENERATED-COLUMN`
