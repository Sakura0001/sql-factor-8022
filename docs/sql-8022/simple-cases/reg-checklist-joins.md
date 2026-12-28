# 左右外连接、内连接与并集重数

[补充用例](README.md) · MySQL 8.0.22 · `reg-checklist-joins` · 两轮实测通过

重复键产生四对匹配。左右各有一行未匹配和一个 NULL 键。核对两侧补行、内连接以及并集去重和重数。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_jl(id INT PRIMARY KEY,k INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE TABLE sc_jr(id INT PRIMARY KEY,k INT) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
INSERT INTO sc_jl VALUES (1,7),(2,7),(3,8),(4,NULL);
```

## 4 · 预期成功

```sql
INSERT INTO sc_jr VALUES (11,7),(12,7),(13,9),(14,NULL);
```

## 5 · 预期行

```sql
SELECT l.id,r.id FROM sc_jl l LEFT JOIN sc_jr r ON l.k=r.k ORDER BY l.id,r.id;
```

```json
[[1, 11], [1, 12], [2, 11], [2, 12], [3, null], [4, null]]
```

## 6 · 预期行

```sql
SELECT l.id,r.id FROM sc_jl l RIGHT JOIN sc_jr r ON l.k=r.k ORDER BY l.id,r.id;
```

```json
[[null, 13], [null, 14], [1, 11], [1, 12], [2, 11], [2, 12]]
```

## 7 · 预期行

```sql
SELECT l.id,r.id FROM sc_jl l INNER JOIN sc_jr r ON l.k=r.k ORDER BY l.id,r.id;
```

```json
[[1, 11], [1, 12], [2, 11], [2, 12]]
```

## 8 · 预期行

```sql
SELECT k FROM sc_jl UNION SELECT k FROM sc_jr ORDER BY k;
```

```json
[[null], [7], [8], [9]]
```

## 9 · 预期行

```sql
SELECT k FROM sc_jl UNION ALL SELECT k FROM sc_jr ORDER BY k;
```

```json
[[null], [null], [7], [7], [7], [7], [8], [9]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_jr;
DROP TABLE sc_jl;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.13.2 join](https://dev.mysql.com/doc/refman/8.0/en/join.html)
- [15.2.18 union](https://dev.mysql.com/doc/refman/8.0/en/union.html)

关联目录项　`15.2-JOIN` · `15.2-UNION`
