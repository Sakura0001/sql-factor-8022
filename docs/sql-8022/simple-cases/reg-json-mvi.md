# 多值索引的数组更新与回滚

[补充用例](README.md) · MySQL 8.0.22 · `reg-json-mvi` · 两轮实测通过

比较建索引前后、事务内修改数组后和回滚后的三组谓词。核重复元素、空数组转非空及旧元素消失。索引存在性和结果集分开检查，未限定优化器的访问路径。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_mv(id INT PRIMARY KEY,doc JSON) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_mv VALUES (1,'{"tags":[1,2,2]}'),(2,'{"tags":[2,3]}'),(3,'{"tags":[]}');
```

## 3 · 预期行

```sql
SELECT id FROM sc_mv WHERE 2 MEMBER OF(doc->'$.tags') ORDER BY id;
```

```json
[[1], [2]]
```

## 4 · 预期行

```sql
SELECT id FROM sc_mv WHERE JSON_CONTAINS(doc->'$.tags',JSON_ARRAY(1,2)) ORDER BY id;
```

```json
[[1]]
```

## 5 · 预期行

```sql
SELECT id FROM sc_mv WHERE JSON_OVERLAPS(doc->'$.tags',JSON_ARRAY(1,4)) ORDER BY id;
```

```json
[[1]]
```

## 6 · 预期成功

```sql
ALTER TABLE sc_mv ADD INDEX ix_tags ((CAST(doc->'$.tags' AS UNSIGNED ARRAY)));
```

## 7 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_mv' AND INDEX_NAME='ix_tags';
```

```json
[[1]]
```

## 8 · 预期行

```sql
SELECT id FROM sc_mv WHERE 2 MEMBER OF(doc->'$.tags') ORDER BY id;
```

```json
[[1], [2]]
```

## 9 · 预期行

```sql
SELECT id FROM sc_mv WHERE JSON_CONTAINS(doc->'$.tags',JSON_ARRAY(1,2)) ORDER BY id;
```

```json
[[1]]
```

## 10 · 预期行

```sql
SELECT id FROM sc_mv WHERE JSON_OVERLAPS(doc->'$.tags',JSON_ARRAY(1,4)) ORDER BY id;
```

```json
[[1]]
```

## 11 · 预期成功

```sql
START TRANSACTION;
```

## 12 · 预期成功 · 影响 1 行

```sql
UPDATE sc_mv SET doc=JSON_SET(doc,'$.tags',JSON_ARRAY(4)) WHERE id=1;
```

## 13 · 预期成功 · 影响 1 行

```sql
UPDATE sc_mv SET doc=JSON_SET(doc,'$.tags',JSON_ARRAY(1,2)) WHERE id=3;
```

## 14 · 预期行

```sql
SELECT id,JSON_LENGTH(doc,'$.tags'),doc->>'$.tags[0]' FROM sc_mv ORDER BY id;
```

```json
[[1, 1, "4"], [2, 2, "2"], [3, 2, "1"]]
```

## 15 · 预期行

```sql
SELECT id FROM sc_mv WHERE 2 MEMBER OF(doc->'$.tags') ORDER BY id;
```

```json
[[2], [3]]
```

## 16 · 预期行

```sql
SELECT id FROM sc_mv WHERE JSON_CONTAINS(doc->'$.tags',JSON_ARRAY(1,2)) ORDER BY id;
```

```json
[[3]]
```

## 17 · 预期行

```sql
SELECT id FROM sc_mv WHERE JSON_OVERLAPS(doc->'$.tags',JSON_ARRAY(1,4)) ORDER BY id;
```

```json
[[1], [3]]
```

## 18 · 预期成功

```sql
ROLLBACK;
```

## 19 · 预期行

```sql
SELECT id,JSON_LENGTH(doc,'$.tags'),doc->>'$.tags[0]' FROM sc_mv ORDER BY id;
```

```json
[[1, 3, "1"], [2, 2, "2"], [3, 0, null]]
```

## 20 · 预期行

```sql
SELECT id FROM sc_mv WHERE 2 MEMBER OF(doc->'$.tags') ORDER BY id;
```

```json
[[1], [2]]
```

## 21 · 预期行

```sql
SELECT id FROM sc_mv WHERE JSON_CONTAINS(doc->'$.tags',JSON_ARRAY(1,2)) ORDER BY id;
```

```json
[[1]]
```

## 22 · 预期行

```sql
SELECT id FROM sc_mv WHERE JSON_OVERLAPS(doc->'$.tags',JSON_ARRAY(1,4)) ORDER BY id;
```

```json
[[1]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_mv;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.15 create-index](https://dev.mysql.com/doc/refman/8.0/en/create-index.html)
- [14.17.3 json-search-functions](https://dev.mysql.com/doc/refman/8.0/en/json-search-functions.html)
- [14.17.4 json-modification-functions](https://dev.mysql.com/doc/refman/8.0/en/json-modification-functions.html)

关联目录项　`15.1-CREATE-INDEX` · `15.2-UPDATE` · `13-JSON` · `fn.JSON_OVERLAPS` · `fn.JSON_SET` · `fn.JSON_CONTAINS` · `op.operator_member-of.MEMBER OF()`
