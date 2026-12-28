# 全文布尔短语、前缀和复合列限制

[补充用例](README.md) · MySQL 8.0.22 · `reg-sp-phrase` · 两轮实测通过

相邻词、间隔词与逆序词分开。对照必含词、排除词、前缀和纯否定式。只剩复合全文索引时检查单列检索拒绝，单列索引加入和移除后再核同一查询。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。内置全文解析器，英文种子词均在有效词长内且不在停用词表，使用 utf8mb4。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_words(id INT PRIMARY KEY,heading TEXT,body TEXT,FULLTEXT INDEX ix_all(heading,body)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

## 2 · 预期成功

```sql
INSERT INTO sc_words VALUES (1,'alpha','violet orchid'),(2,'beta','violet cedar orchid'),(3,'gamma','orchid violet'),(4,'delta','violet orchids'),(5,'violet','cedar');
```

## 3 · 预期行

```sql
SELECT id FROM sc_words WHERE MATCH(heading,body) AGAINST('"violet orchid"' IN BOOLEAN MODE) ORDER BY id;
```

```json
[[1]]
```

## 4 · 预期行

```sql
SELECT id FROM sc_words WHERE MATCH(heading,body) AGAINST('+violet +orchid' IN BOOLEAN MODE) ORDER BY id;
```

```json
[[1], [2], [3]]
```

## 5 · 预期行

```sql
SELECT id FROM sc_words WHERE MATCH(heading,body) AGAINST('+violet +orchid -cedar' IN BOOLEAN MODE) ORDER BY id;
```

```json
[[1], [3]]
```

## 6 · 预期行

```sql
SELECT id FROM sc_words WHERE MATCH(heading,body) AGAINST('+violet +orchid*' IN BOOLEAN MODE) ORDER BY id;
```

```json
[[1], [2], [3], [4]]
```

## 7 · 预期行

```sql
SELECT id FROM sc_words WHERE MATCH(heading,body) AGAINST('-cedar' IN BOOLEAN MODE) ORDER BY id;
```

```json
[]
```

## 8 · 预期错误 1191

```sql
SELECT id FROM sc_words WHERE MATCH(body) AGAINST('violet' IN BOOLEAN MODE) ORDER BY id;
```

## 9 · 预期成功

```sql
CREATE FULLTEXT INDEX ix_body ON sc_words(body);
```

## 10 · 预期行

```sql
SELECT id FROM sc_words WHERE MATCH(body) AGAINST('violet' IN BOOLEAN MODE) ORDER BY id;
```

```json
[[1], [2], [3], [4]]
```

## 11 · 预期行

```sql
SELECT id FROM sc_words WHERE MATCH(heading,body) AGAINST('violet' IN BOOLEAN MODE) ORDER BY id;
```

```json
[[1], [2], [3], [4], [5]]
```

## 12 · 预期成功

```sql
DROP INDEX ix_body ON sc_words;
```

## 13 · 预期错误 1191

```sql
SELECT id FROM sc_words WHERE MATCH(body) AGAINST('violet' IN BOOLEAN MODE) ORDER BY id;
```

## 14 · 预期行

```sql
SELECT id FROM sc_words WHERE MATCH(heading,body) AGAINST('"violet orchid"' IN BOOLEAN MODE) ORDER BY id;
```

```json
[[1]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_words;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [14.9.2 fulltext-boolean](https://dev.mysql.com/doc/refman/8.0/en/fulltext-boolean.html)
- [14.9.5 fulltext-restrictions](https://dev.mysql.com/doc/refman/8.0/en/fulltext-restrictions.html)
- [15.1.15 create-index](https://dev.mysql.com/doc/refman/8.0/en/create-index.html)

关联目录项　`15.1-CREATE-INDEX` · `15.2-SELECT-WHERE` · `fn.MATCH`
