# GROUP BY 相关子查询

[补充用例](README.md) · MySQL 8.0.22 · `group-correlated` · 两轮实测通过

相关子查询把不同的 k 映到同一个最大值，缺失键映到 NULL。先核映射，再按组大小与组内主键集合对照预聚合左连接。负例投影未分组且不由组键决定的 id。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
SET SESSION sql_mode='STRICT_TRANS_TABLES,ONLY_FULL_GROUP_BY';
```

## 2 · 预期成功

```sql
CREATE TABLE sc_ga(id INT PRIMARY KEY,k INT) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
CREATE TABLE sc_gb(k INT,score INT) ENGINE=InnoDB;
```

## 4 · 预期成功

```sql
INSERT INTO sc_ga VALUES (1,1),(2,1),(3,2),(4,3),(5,4),(6,4);
```

## 5 · 预期成功

```sql
INSERT INTO sc_gb VALUES (1,5),(1,9),(2,9),(3,6);
```

## 6 · 预期行

```sql
SELECT a.id,(SELECT MAX(b.score) FROM sc_gb b WHERE b.k=a.k) AS g FROM sc_ga a ORDER BY a.id;
```

```json
[[1, 9], [2, 9], [3, 9], [4, 6], [5, null], [6, null]]
```

## 7 · 预期行

```sql
SELECT COUNT(*) AS n FROM sc_ga a GROUP BY (SELECT MAX(b.score) FROM sc_gb b WHERE b.k=a.k) ORDER BY n;
```

```json
[[1], [2], [3]]
```

## 8 · 预期行

```sql
SELECT COUNT(*) AS n,GROUP_CONCAT(a.id ORDER BY a.id) FROM sc_ga a GROUP BY (SELECT MAX(b.score) FROM sc_gb b WHERE b.k=a.k) ORDER BY n;
```

```json
[[1, "4"], [2, "5,6"], [3, "1,2,3"]]
```

## 9 · 预期行

```sql
SELECT b.g,COUNT(*) AS n,GROUP_CONCAT(a.id ORDER BY a.id) FROM sc_ga a LEFT JOIN
(SELECT k,MAX(score) AS g FROM sc_gb GROUP BY k) b ON b.k=a.k GROUP BY b.g ORDER BY n;
```

```json
[[6, 1, "4"], [null, 2, "5,6"], [9, 3, "1,2,3"]]
```

## 10 · 预期错误 1055

```sql
SELECT a.id,COUNT(*) AS n FROM sc_ga a GROUP BY (SELECT MAX(b.score) FROM sc_gb b WHERE b.k=a.k) ORDER BY n;
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_gb;
DROP TABLE sc_ga;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.15.7 correlated-subqueries](https://dev.mysql.com/doc/refman/8.0/en/correlated-subqueries.html)
- [14.19.3 group-by-handling](https://dev.mysql.com/doc/refman/8.0/en/group-by-handling.html)

关联目录项　`15.2-CORRELATED-SUBQUERY` · `15.2-SELECT-GROUP-BY`
