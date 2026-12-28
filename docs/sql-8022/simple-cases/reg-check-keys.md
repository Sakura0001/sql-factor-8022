# 主键、唯一、普通和组合索引的增删

[补充用例](README.md) · MySQL 8.0.22 · `reg-check-keys` · 两轮实测通过

每次添加后核索引列顺序和唯一性。主键和唯一索引验证冲突拒绝。分别使用 DROP INDEX 与 ALTER TABLE 删除，核元数据消失、原行保留和约束解除。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_keys(id INT NOT NULL,a INT,b INT,c INT) ENGINE=InnoDB;
```

## 2 · 预期成功 · 影响 2 行 · 警告码 []

```sql
INSERT INTO sc_keys VALUES (1,10,20,30),(2,11,21,31);
```

## 3 · 预期成功

```sql
ALTER TABLE sc_keys ADD PRIMARY KEY (id);
```

## 4 · 预期行

```sql
SELECT COLUMN_NAME,SEQ_IN_INDEX,NON_UNIQUE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_keys' AND INDEX_NAME='PRIMARY' ORDER BY SEQ_IN_INDEX;
```

```json
[["id", 1, 0]]
```

## 5 · 预期错误 1062

```sql
INSERT INTO sc_keys VALUES (1,12,22,32);
```

## 6 · 预期行

```sql
SELECT id,a,b,c FROM sc_keys ORDER BY id,a;
```

```json
[[1, 10, 20, 30], [2, 11, 21, 31]]
```

## 7 · 预期成功

```sql
ALTER TABLE sc_keys DROP PRIMARY KEY;
```

## 8 · 预期行

```sql
SELECT COLUMN_NAME,SEQ_IN_INDEX,NON_UNIQUE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_keys' AND INDEX_NAME='PRIMARY' ORDER BY SEQ_IN_INDEX;
```

```json
[]
```

## 9 · 预期行

```sql
SELECT id,a,b,c FROM sc_keys ORDER BY id,a;
```

```json
[[1, 10, 20, 30], [2, 11, 21, 31]]
```

## 10 · 预期成功

```sql
ALTER TABLE sc_keys ADD UNIQUE ix_u (a);
```

## 11 · 预期行

```sql
SELECT COLUMN_NAME,SEQ_IN_INDEX,NON_UNIQUE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_keys' AND INDEX_NAME='ix_u' ORDER BY SEQ_IN_INDEX;
```

```json
[["a", 1, 0]]
```

## 12 · 预期错误 1062

```sql
INSERT INTO sc_keys VALUES (3,10,22,32);
```

## 13 · 预期行

```sql
SELECT id,a,b,c FROM sc_keys ORDER BY id,a;
```

```json
[[1, 10, 20, 30], [2, 11, 21, 31]]
```

## 14 · 预期成功

```sql
DROP INDEX ix_u ON sc_keys;
```

## 15 · 预期行

```sql
SELECT COLUMN_NAME,SEQ_IN_INDEX,NON_UNIQUE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_keys' AND INDEX_NAME='ix_u' ORDER BY SEQ_IN_INDEX;
```

```json
[]
```

## 16 · 预期行

```sql
SELECT id,a,b,c FROM sc_keys ORDER BY id,a;
```

```json
[[1, 10, 20, 30], [2, 11, 21, 31]]
```

## 17 · 预期成功

```sql
ALTER TABLE sc_keys ADD INDEX ix_b (b);
```

## 18 · 预期行

```sql
SELECT COLUMN_NAME,SEQ_IN_INDEX,NON_UNIQUE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_keys' AND INDEX_NAME='ix_b' ORDER BY SEQ_IN_INDEX;
```

```json
[["b", 1, 1]]
```

## 19 · 预期成功

```sql
DROP INDEX ix_b ON sc_keys;
```

## 20 · 预期行

```sql
SELECT COLUMN_NAME,SEQ_IN_INDEX,NON_UNIQUE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_keys' AND INDEX_NAME='ix_b' ORDER BY SEQ_IN_INDEX;
```

```json
[]
```

## 21 · 预期行

```sql
SELECT id,a,b,c FROM sc_keys ORDER BY id,a;
```

```json
[[1, 10, 20, 30], [2, 11, 21, 31]]
```

## 22 · 预期成功

```sql
ALTER TABLE sc_keys ADD INDEX ix_pair (c,b);
```

## 23 · 预期行

```sql
SELECT COLUMN_NAME,SEQ_IN_INDEX,NON_UNIQUE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_keys' AND INDEX_NAME='ix_pair' ORDER BY SEQ_IN_INDEX;
```

```json
[["c", 1, 1], ["b", 2, 1]]
```

## 24 · 预期成功

```sql
ALTER TABLE sc_keys DROP INDEX ix_pair;
```

## 25 · 预期行

```sql
SELECT COLUMN_NAME,SEQ_IN_INDEX,NON_UNIQUE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_keys' AND INDEX_NAME='ix_pair' ORDER BY SEQ_IN_INDEX;
```

```json
[]
```

## 26 · 预期行

```sql
SELECT id,a,b,c FROM sc_keys ORDER BY id,a;
```

```json
[[1, 10, 20, 30], [2, 11, 21, 31]]
```

## 27 · 预期成功 · 影响 1 行 · 警告码 []

```sql
INSERT INTO sc_keys VALUES (1,10,22,32);
```

## 28 · 预期行

```sql
SELECT id,a,b,c FROM sc_keys ORDER BY id,b;
```

```json
[[1, 10, 20, 30], [1, 10, 22, 32], [2, 11, 21, 31]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_keys;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.9 alter-table](https://dev.mysql.com/doc/refman/8.0/en/alter-table.html)
- [15.1.27 drop-index](https://dev.mysql.com/doc/refman/8.0/en/drop-index.html)

关联目录项　`15.1-ALTER-TABLE` · `15.1-DROP-INDEX`
