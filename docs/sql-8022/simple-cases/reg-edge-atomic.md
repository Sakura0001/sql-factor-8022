# 多对象改名失败、原子删除与隐式提交

[补充用例](README.md) · MySQL 8.0.22 · `reg-edge-atomic` · 两轮实测通过

先制造改名目的表冲突。随后在事务中更新一行，再发含缺失表的 DROP。检查表名、索引和两个表的数据，区分语句原子性与先前事务的提交。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_a(id INT PRIMARY KEY,n INT,KEY ix(n)) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE TABLE sc_b LIKE sc_a;
```

## 3 · 预期成功

```sql
INSERT INTO sc_a VALUES(1,10);
```

## 4 · 预期成功

```sql
INSERT INTO sc_b VALUES(2,20);
```

## 5 · 预期行

```sql
SELECT TABLE_NAME,INDEX_NAME,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME,INDEX_NAME;
```

```json
[["sc_a", "ix", "n"], ["sc_a", "PRIMARY", "id"], ["sc_b", "ix", "n"], ["sc_b", "PRIMARY", "id"]]
```

## 6 · 预期错误 1050

```sql
RENAME TABLE sc_a TO sc_tmp, sc_b TO sc_tmp;
```

## 7 · 预期行

```sql
SELECT TABLE_NAME,INDEX_NAME,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME,INDEX_NAME;
```

```json
[["sc_a", "ix", "n"], ["sc_a", "PRIMARY", "id"], ["sc_b", "ix", "n"], ["sc_b", "PRIMARY", "id"]]
```

## 8 · 预期行

```sql
SELECT 'a',id,n FROM sc_a UNION ALL SELECT 'b',id,n FROM sc_b ORDER BY id;
```

```json
[["a", 1, 10], ["b", 2, 20]]
```

## 9 · 预期成功

```sql
START TRANSACTION;
```

## 10 · 预期成功

```sql
UPDATE sc_a SET n=11;
```

## 11 · 预期错误 1051

```sql
DROP TABLE sc_a,sc_missing;
```

## 12 · 预期成功

```sql
ROLLBACK;
```

## 13 · 预期行

```sql
SELECT TABLE_NAME,INDEX_NAME,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME,INDEX_NAME;
```

```json
[["sc_a", "ix", "n"], ["sc_a", "PRIMARY", "id"], ["sc_b", "ix", "n"], ["sc_b", "PRIMARY", "id"]]
```

## 14 · 预期行

```sql
SELECT 'a',id,n FROM sc_a UNION ALL SELECT 'b',id,n FROM sc_b ORDER BY id;
```

```json
[["a", 1, 11], ["b", 2, 20]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE IF EXISTS sc_a,sc_b,sc_tmp;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.1 atomic-ddl](https://dev.mysql.com/doc/refman/8.0/en/atomic-ddl.html)
- [15.1.36 rename-table](https://dev.mysql.com/doc/refman/8.0/en/rename-table.html)
- [15.1.32 drop-table](https://dev.mysql.com/doc/refman/8.0/en/drop-table.html)

关联目录项　`15.1-ATOMIC-DDL` · `15.1-RENAME-TABLE` · `15.1-DROP-TABLE`
