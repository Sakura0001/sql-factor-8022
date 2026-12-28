# 括号分支、TABLE 和 VALUES 的集合分页

[补充用例](README.md) · MySQL 8.0.22 · `reg-rare-q-setops` · 两轮实测通过

在表分支倒序取两行，再与行构造器做并集。核重复次数、全局分页和零行边界。区分构造器列宽错误和并集两侧列宽错误，最后复查源表。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_set(id INT PRIMARY KEY,n INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_set VALUES (2,20),(3,NULL),(1,10);
```

## 3 · 预期行

```sql
TABLE sc_set ORDER BY id;
```

```json
[[1, 10], [2, 20], [3, null]]
```

## 4 · 预期行

```sql
TABLE sc_set ORDER BY id LIMIT 0;
```

```json
[]
```

## 5 · 预期行

```sql
VALUES ROW(2,20),ROW(4,40) LIMIT 1 OFFSET 1;
```

```json
[[4, 40]]
```

## 6 · 预期行

```sql
SELECT * FROM (VALUES ROW(2,20),ROW(4,40)) AS v ORDER BY column_0 DESC;
```

```json
[[4, 40], [2, 20]]
```

## 7 · 预期行

```sql
(TABLE sc_set ORDER BY id DESC LIMIT 2) UNION ALL (VALUES ROW(2,20),ROW(4,40)) ORDER BY id;
```

```json
[[2, 20], [2, 20], [3, null], [4, 40]]
```

## 8 · 预期行

```sql
(TABLE sc_set ORDER BY id DESC LIMIT 2) UNION (VALUES ROW(2,20),ROW(4,40)) ORDER BY id;
```

```json
[[2, 20], [3, null], [4, 40]]
```

## 9 · 预期行

```sql
(TABLE sc_set ORDER BY id DESC LIMIT 2) UNION ALL (VALUES ROW(2,20),ROW(4,40)) ORDER BY id LIMIT 2 OFFSET 1;
```

```json
[[2, 20], [3, null]]
```

## 10 · 预期错误 1136

```sql
VALUES ROW(1,2),ROW(3);
```

## 11 · 预期错误 1222

```sql
TABLE sc_set UNION VALUES ROW(0);
```

## 12 · 预期错误 3953

```sql
(SELECT 1 INTO @a) INTO @b;
```

## 13 · 预期行

```sql
TABLE sc_set ORDER BY id;
```

```json
[[1, 10], [2, 20], [3, null]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_set;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.11 parenthesized-query-expressions](https://dev.mysql.com/doc/refman/8.0/en/parenthesized-query-expressions.html)
- [15.2.14 set-operations](https://dev.mysql.com/doc/refman/8.0/en/set-operations.html)
- [15.2.16 table](https://dev.mysql.com/doc/refman/8.0/en/table.html)
- [15.2.19 values](https://dev.mysql.com/doc/refman/8.0/en/values.html)

关联目录项　`15.2-PARENTHESIZED-QUERY-EXPRESSIONS` · `15.2-SET-OPERATIONS` · `15.2-TABLE` · `15.2-VALUES`
