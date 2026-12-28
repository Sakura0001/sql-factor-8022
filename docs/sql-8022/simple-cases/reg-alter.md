# 在线加列、建索引和复制重建

[补充用例](README.md) · MySQL 8.0.22 · `reg-alter` · 两轮实测通过

分别核 INSTANT、INPLACE、COPY 成功路径。拒绝不兼容的 LOCK 或算法后核列、索引和旧行。不可见唯一索引仍拒绝重复值。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_ddl(id INT PRIMARY KEY,v INT DEFAULT 5) ENGINE=InnoDB;
```

## 2 · 预期成功 · 影响 1 行 · 警告码 []

```sql
INSERT INTO sc_ddl(id) VALUES (1);
```

## 3 · 预期错误 1221

```sql
ALTER TABLE sc_ddl ADD COLUMN tag INT DEFAULT 7, ALGORITHM=INSTANT, LOCK=NONE;
```

## 4 · 预期行

```sql
SELECT COLUMN_NAME,COLUMN_DEFAULT,ORDINAL_POSITION FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_ddl' ORDER BY ORDINAL_POSITION;
```

```json
[["id", null, 1], ["v", "5", 2]]
```

## 5 · 预期成功

```sql
ALTER TABLE sc_ddl ADD COLUMN tag INT DEFAULT 7, ALGORITHM=INSTANT;
```

## 6 · 预期行

```sql
SELECT COLUMN_NAME,COLUMN_DEFAULT,ORDINAL_POSITION FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_ddl' ORDER BY ORDINAL_POSITION;
```

```json
[["id", null, 1], ["v", "5", 2], ["tag", "7", 3]]
```

## 7 · 预期行

```sql
SELECT * FROM sc_ddl ORDER BY id;
```

```json
[[1, 5, 7]]
```

## 8 · 预期错误 1845

```sql
ALTER TABLE sc_ddl ADD INDEX bad(v), ALGORITHM=INSTANT;
```

## 9 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_ddl' AND INDEX_NAME='bad';
```

```json
[[0]]
```

## 10 · 预期成功

```sql
ALTER TABLE sc_ddl ADD UNIQUE INDEX ix(v,tag) INVISIBLE, ALGORITHM=INPLACE, LOCK=NONE;
```

## 11 · 预期行

```sql
SELECT COLUMN_NAME,SEQ_IN_INDEX,IS_VISIBLE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_ddl' AND INDEX_NAME='ix' ORDER BY SEQ_IN_INDEX;
```

```json
[["v", 1, "NO"], ["tag", 2, "NO"]]
```

## 12 · 预期成功

```sql
SET SESSION optimizer_switch='use_invisible_indexes=off';
```

## 13 · 预期错误 1176

```sql
SELECT id FROM sc_ddl FORCE INDEX(ix) WHERE v=5;
```

## 14 · 预期成功

```sql
SET SESSION optimizer_switch='use_invisible_indexes=on';
```

## 15 · 预期行

```sql
SELECT id FROM sc_ddl FORCE INDEX(ix) WHERE v=5;
```

```json
[[1]]
```

## 16 · 预期错误 1062

```sql
INSERT INTO sc_ddl(id) VALUES (2);
```

## 17 · 预期成功

```sql
ALTER TABLE sc_ddl MODIFY COLUMN v BIGINT DEFAULT 6, ALGORITHM=COPY, LOCK=SHARED;
```

## 18 · 预期行

```sql
SELECT COLUMN_NAME,COLUMN_DEFAULT,ORDINAL_POSITION FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_ddl' ORDER BY ORDINAL_POSITION;
```

```json
[["id", null, 1], ["v", "6", 2], ["tag", "7", 3]]
```

## 19 · 预期成功 · 影响 1 行 · 警告码 []

```sql
INSERT INTO sc_ddl(id) VALUES (2);
```

## 20 · 预期行

```sql
SELECT * FROM sc_ddl ORDER BY id;
```

```json
[[1, 5, 7], [2, 6, 7]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_ddl;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.9 alter-table](https://dev.mysql.com/doc/refman/8.0/en/alter-table.html)
- [15.1.15 create-index](https://dev.mysql.com/doc/refman/8.0/en/create-index.html)

关联目录项　`15.1-ALTER-TABLE` · `15.1-CREATE-INDEX`
