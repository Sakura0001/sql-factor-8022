# 子查询内 LIMIT 对照

[补充用例](README.md) · MySQL 8.0.22 · `limit-subquery` · 两轮实测通过

分别对 IN、NOT IN、ANY、ALL 比较完整右集、直接 LIMIT 负例和派生表内排序取首行。完整右集是 2 和 4，派生表只返回 2。检查空结果和失败后的下一条查询。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_lim_l(id INT PRIMARY KEY) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE TABLE sc_lim_r(id INT PRIMARY KEY) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
INSERT INTO sc_lim_l VALUES (1),(2),(3),(4);
```

## 4 · 预期成功

```sql
INSERT INTO sc_lim_r VALUES (2),(4);
```

## 5 · 预期行

```sql
SELECT id FROM sc_lim_l WHERE id IN (SELECT id FROM sc_lim_r) ORDER BY id;
```

```json
[[2], [4]]
```

## 6 · 预期错误 1235

```sql
SELECT id FROM sc_lim_l WHERE id IN (SELECT id FROM sc_lim_r ORDER BY id LIMIT 1) ORDER BY id;
```

## 7 · 预期行

```sql
SELECT id FROM sc_lim_l WHERE id IN (SELECT id FROM (SELECT id FROM sc_lim_r ORDER BY id LIMIT 1) AS picked) ORDER BY id;
```

```json
[[2]]
```

## 8 · 预期行

```sql
SELECT id FROM sc_lim_l WHERE id NOT IN (SELECT id FROM sc_lim_r) ORDER BY id;
```

```json
[[1], [3]]
```

## 9 · 预期错误 1235

```sql
SELECT id FROM sc_lim_l WHERE id NOT IN (SELECT id FROM sc_lim_r ORDER BY id LIMIT 1) ORDER BY id;
```

## 10 · 预期行

```sql
SELECT id FROM sc_lim_l WHERE id NOT IN (SELECT id FROM (SELECT id FROM sc_lim_r ORDER BY id LIMIT 1) AS picked) ORDER BY id;
```

```json
[[1], [3], [4]]
```

## 11 · 预期行

```sql
SELECT id FROM sc_lim_l WHERE id < ANY (SELECT id FROM sc_lim_r) ORDER BY id;
```

```json
[[1], [2], [3]]
```

## 12 · 预期错误 1235

```sql
SELECT id FROM sc_lim_l WHERE id < ANY (SELECT id FROM sc_lim_r ORDER BY id LIMIT 1) ORDER BY id;
```

## 13 · 预期行

```sql
SELECT id FROM sc_lim_l WHERE id < ANY (SELECT id FROM (SELECT id FROM sc_lim_r ORDER BY id LIMIT 1) AS picked) ORDER BY id;
```

```json
[[1]]
```

## 14 · 预期行

```sql
SELECT id FROM sc_lim_l WHERE id > ALL (SELECT id FROM sc_lim_r) ORDER BY id;
```

```json
[]
```

## 15 · 预期错误 1235

```sql
SELECT id FROM sc_lim_l WHERE id > ALL (SELECT id FROM sc_lim_r ORDER BY id LIMIT 1) ORDER BY id;
```

## 16 · 预期行

```sql
SELECT id FROM sc_lim_l WHERE id > ALL (SELECT id FROM (SELECT id FROM sc_lim_r ORDER BY id LIMIT 1) AS picked) ORDER BY id;
```

```json
[[3], [4]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_lim_r;
DROP TABLE sc_lim_l;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.15.12 subquery-restrictions](https://dev.mysql.com/doc/refman/8.0/en/subquery-restrictions.html)
- [15.2.15.8 derived-tables](https://dev.mysql.com/doc/refman/8.0/en/derived-tables.html)
- [15.2.15.3 any-in-some-subqueries](https://dev.mysql.com/doc/refman/8.0/en/any-in-some-subqueries.html)
- [15.2.15.4 all-subqueries](https://dev.mysql.com/doc/refman/8.0/en/all-subqueries.html)

关联目录项　`15.2-SUBQUERIES` · `15.2-IN-SUBQUERY` · `15.2-QUANTIFIED-SUBQUERY`
