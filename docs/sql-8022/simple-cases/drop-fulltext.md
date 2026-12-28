# 删除全文索引

[补充用例](README.md) · MySQL 8.0.22 · `drop-fulltext` · 两轮实测通过

分别走 DROP INDEX 与 ALTER TABLE。每次从索引存在开始，核元数据、全文匹配和原始行。删除后无其他全文索引，再删除与再搜索分别判错。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。使用内置全文解析器，orchard 在词长范围内且不在停用词表中。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_ft(id INT PRIMARY KEY,body TEXT, FULLTEXT INDEX ft_body(body)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

## 2 · 预期成功

```sql
INSERT INTO sc_ft VALUES (1,'orchard'),(2,'meadow');
```

## 3 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE()
AND TABLE_NAME='sc_ft' AND INDEX_NAME='ft_body' AND INDEX_TYPE='FULLTEXT';
```

```json
[[1]]
```

## 4 · 预期行

```sql
SELECT id FROM sc_ft WHERE MATCH(body) AGAINST('+orchard' IN BOOLEAN MODE) ORDER BY id;
```

```json
[[1]]
```

## 5 · 预期成功

```sql
DROP INDEX ft_body ON sc_ft;
```

## 6 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE()
AND TABLE_NAME='sc_ft' AND INDEX_NAME='ft_body' AND INDEX_TYPE='FULLTEXT';
```

```json
[[0]]
```

## 7 · 预期行

```sql
SELECT id,body FROM sc_ft ORDER BY id;
```

```json
[[1, "orchard"], [2, "meadow"]]
```

## 8 · 预期错误 1191

```sql
SELECT id FROM sc_ft WHERE MATCH(body) AGAINST('+orchard' IN BOOLEAN MODE) ORDER BY id;
```

## 9 · 预期错误 1091

```sql
DROP INDEX ft_body ON sc_ft;
```

## 10 · 预期成功

```sql
ALTER TABLE sc_ft ADD FULLTEXT INDEX ft_body(body);
```

## 11 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE()
AND TABLE_NAME='sc_ft' AND INDEX_NAME='ft_body' AND INDEX_TYPE='FULLTEXT';
```

```json
[[1]]
```

## 12 · 预期行

```sql
SELECT id FROM sc_ft WHERE MATCH(body) AGAINST('+orchard' IN BOOLEAN MODE) ORDER BY id;
```

```json
[[1]]
```

## 13 · 预期成功

```sql
ALTER TABLE sc_ft DROP INDEX ft_body;
```

## 14 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE()
AND TABLE_NAME='sc_ft' AND INDEX_NAME='ft_body' AND INDEX_TYPE='FULLTEXT';
```

```json
[[0]]
```

## 15 · 预期行

```sql
SELECT id,body FROM sc_ft ORDER BY id;
```

```json
[[1, "orchard"], [2, "meadow"]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_ft;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.27 drop-index](https://dev.mysql.com/doc/refman/8.0/en/drop-index.html)
- [14.9 fulltext-search](https://dev.mysql.com/doc/refman/8.0/en/fulltext-search.html)
- [15.1.9 alter-table](https://dev.mysql.com/doc/refman/8.0/en/alter-table.html)

关联目录项　`15.1-DROP-INDEX` · `15.1-ALTER-TABLE`
