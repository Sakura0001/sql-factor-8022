# 行子查询的空行、空值与多行错误

[补充用例](README.md) · MySQL 8.0.22 · `reg-rare-q-row` · 两轮实测通过

核字典序和普通等值、NULL 安全等值及空右集。用行子查询驱动更新，列数错误和多行错误分别检查无残留，再核正常更新与回滚。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_pair(id INT PRIMARY KEY,n INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_pair VALUES (1,4),(2,NULL),(3,3);
```

## 3 · 预期行

```sql
SELECT id,(id,n)=(SELECT id,n FROM sc_pair WHERE id=2),(id,n)<=>(SELECT id,n FROM sc_pair WHERE id=2),(id,n)>(SELECT id,n FROM sc_pair WHERE id=2) FROM sc_pair ORDER BY id;
```

```json
[[1, 0, 0, 0], [2, null, 1, null], [3, 0, 0, 1]]
```

## 4 · 预期行

```sql
SELECT id FROM sc_pair WHERE (id,n)=(SELECT id,n FROM sc_pair WHERE id=9);
```

```json
[]
```

## 5 · 预期成功

```sql
CREATE TABLE sc_pairs_src LIKE sc_pair;
```

## 6 · 预期成功

```sql
INSERT INTO sc_pairs_src SELECT * FROM sc_pair;
```

## 7 · 预期成功

```sql
START TRANSACTION;
```

## 8 · 预期错误 1241

```sql
UPDATE sc_pair SET n=8 WHERE (id,n)=(SELECT id FROM sc_pairs_src WHERE id=1);
```

## 9 · 预期行

```sql
SELECT id,n FROM sc_pair ORDER BY id;
```

```json
[[1, 4], [2, null], [3, 3]]
```

## 10 · 预期错误 1242

```sql
UPDATE sc_pair SET n=8 WHERE (id,n)=(SELECT id,n FROM sc_pairs_src);
```

## 11 · 预期行

```sql
SELECT id,n FROM sc_pair ORDER BY id;
```

```json
[[1, 4], [2, null], [3, 3]]
```

## 12 · 预期成功 · 影响 1 行

```sql
UPDATE sc_pair SET n=8 WHERE (id,n)=(SELECT id,n FROM sc_pairs_src WHERE id=1);
```

## 13 · 预期行

```sql
SELECT id,n FROM sc_pair ORDER BY id;
```

```json
[[1, 8], [2, null], [3, 3]]
```

## 14 · 预期成功

```sql
ROLLBACK;
```

## 15 · 预期行

```sql
SELECT id,n FROM sc_pair ORDER BY id;
```

```json
[[1, 4], [2, null], [3, 3]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_pairs_src;
DROP TABLE sc_pair;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.15.5 row-subqueries](https://dev.mysql.com/doc/refman/8.0/en/row-subqueries.html)
- [14.4.2 comparison-operators](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html)

关联目录项　`15.2-ROW-SUBQUERY`
