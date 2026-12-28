# 派生表、CTE 与相关 HAVING

[补充用例](README.md) · MySQL 8.0.22 · `reg-checklist-grouping` · 两轮实测通过

多列分组的四个小计分别用直接查询、派生表和 CTE 验证。标量常量子查询形成一组。对照聚合阈值与相关子查询阈值，相关计数含相等及零匹配。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_grp(id INT PRIMARY KEY,g INT,b INT,v INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE TABLE sc_ref(g INT) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
INSERT INTO sc_grp VALUES (1,1,1,5),(2,1,1,7),(3,1,2,3),(4,2,1,8),(5,3,2,9);
```

## 4 · 预期成功

```sql
INSERT INTO sc_ref VALUES (1),(1),(2);
```

## 5 · 预期行

```sql
SELECT g,b,SUM(v) AS total FROM sc_grp GROUP BY g,b ORDER BY g,b;
```

```json
[[1, 1, 12], [1, 2, 3], [2, 1, 8], [3, 2, 9]]
```

## 6 · 预期行

```sql
SELECT g,b,total FROM (SELECT g,b,SUM(v) AS total FROM sc_grp GROUP BY g,b) AS d ORDER BY g,b;
```

```json
[[1, 1, 12], [1, 2, 3], [2, 1, 8], [3, 2, 9]]
```

## 7 · 预期行

```sql
WITH totals AS (SELECT g,b,SUM(v) AS total FROM sc_grp GROUP BY g,b) SELECT g,b,total FROM totals ORDER BY g,b;
```

```json
[[1, 1, 12], [1, 2, 3], [2, 1, 8], [3, 2, 9]]
```

## 8 · 预期行

```sql
SELECT COUNT(*),SUM(v) FROM sc_grp GROUP BY (SELECT 1);
```

```json
[[5, 32]]
```

## 9 · 预期行

```sql
SELECT g,b,COUNT(*) FROM sc_grp GROUP BY g,b HAVING COUNT(*)>1 ORDER BY g,b;
```

```json
[[1, 1, 2]]
```

## 10 · 预期行

```sql
SELECT a.g,COUNT(*) FROM sc_grp a GROUP BY a.g HAVING COUNT(*) > (SELECT COUNT(*) FROM sc_ref r WHERE r.g=a.g) ORDER BY a.g;
```

```json
[[1, 3], [3, 1]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_ref;
DROP TABLE sc_grp;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.15.8 derived-tables](https://dev.mysql.com/doc/refman/8.0/en/derived-tables.html)
- [15.2.20 with](https://dev.mysql.com/doc/refman/8.0/en/with.html)
- [15.2.15.1 scalar-subqueries](https://dev.mysql.com/doc/refman/8.0/en/scalar-subqueries.html)
- [15.2.15.7 correlated-subqueries](https://dev.mysql.com/doc/refman/8.0/en/correlated-subqueries.html)
- [15.2.13 select](https://dev.mysql.com/doc/refman/8.0/en/select.html)

关联目录项　`15.2-SELECT-GROUP-BY` · `15.2-DERIVED-TABLE` · `15.2-WITH` · `15.2-SCALAR-SUBQUERY` · `15.2-CORRELATED-SUBQUERY`
