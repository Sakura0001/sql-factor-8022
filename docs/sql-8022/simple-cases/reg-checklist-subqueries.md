# 相关存在性与 ALL 过滤

[补充用例](README.md) · MySQL 8.0.22 · `reg-checklist-subqueries` · 两轮实测通过

比较标量嵌套、只返回 NULL 的非空结果、按外行匹配和反匹配。核对 ALL 在右侧含重复值、NULL 和空集时的保留行。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_sq_l(id INT PRIMARY KEY,v INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE TABLE sc_sq_r(v INT) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
INSERT INTO sc_sq_l VALUES (1,1),(2,2),(3,3),(4,NULL);
```

## 4 · 预期成功

```sql
INSERT INTO sc_sq_r VALUES (2),(2),(NULL);
```

## 5 · 预期行

```sql
SELECT l.id FROM sc_sq_l l WHERE l.v=(SELECT MAX(v) FROM sc_sq_r) ORDER BY l.id;
```

```json
[[2]]
```

## 6 · 预期行

```sql
SELECT l.id FROM sc_sq_l l WHERE EXISTS (SELECT NULL FROM sc_sq_r WHERE v IS NULL) ORDER BY l.id;
```

```json
[[1], [2], [3], [4]]
```

## 7 · 预期行

```sql
SELECT l.id FROM sc_sq_l l WHERE EXISTS (SELECT 1 FROM sc_sq_r r WHERE r.v=l.v) ORDER BY l.id;
```

```json
[[2]]
```

## 8 · 预期行

```sql
SELECT l.id FROM sc_sq_l l WHERE NOT EXISTS (SELECT 1 FROM sc_sq_r r WHERE r.v=l.v) ORDER BY l.id;
```

```json
[[1], [3], [4]]
```

## 9 · 预期行

```sql
SELECT l.id FROM sc_sq_l l WHERE l.v > ALL (SELECT v FROM sc_sq_r WHERE v IS NOT NULL) ORDER BY l.id;
```

```json
[[3]]
```

## 10 · 预期行

```sql
SELECT l.id FROM sc_sq_l l WHERE l.v <> ALL (SELECT v FROM sc_sq_r WHERE v IS NOT NULL) ORDER BY l.id;
```

```json
[[1], [3]]
```

## 11 · 预期行

```sql
SELECT l.id FROM sc_sq_l l WHERE l.v <> ALL (SELECT v FROM sc_sq_r) ORDER BY l.id;
```

```json
[]
```

## 12 · 预期行

```sql
SELECT l.id FROM sc_sq_l l WHERE l.v > ALL (SELECT v FROM sc_sq_r WHERE v<0) ORDER BY l.id;
```

```json
[[1], [2], [3], [4]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_sq_r;
DROP TABLE sc_sq_l;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.15 subqueries](https://dev.mysql.com/doc/refman/8.0/en/subqueries.html)
- [15.2.15.7 correlated-subqueries](https://dev.mysql.com/doc/refman/8.0/en/correlated-subqueries.html)
- [15.2.15.6 exists-and-not-exists-subqueries](https://dev.mysql.com/doc/refman/8.0/en/exists-and-not-exists-subqueries.html)
- [15.2.15.4 all-subqueries](https://dev.mysql.com/doc/refman/8.0/en/all-subqueries.html)

关联目录项　`15.2-SUBQUERIES` · `15.2-CORRELATED-SUBQUERY` · `15.2-EXISTS-SUBQUERY` · `15.2-QUANTIFIED-SUBQUERY`
