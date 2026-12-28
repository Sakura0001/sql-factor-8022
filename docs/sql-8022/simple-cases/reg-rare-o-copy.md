# LIKE、查询建表与截断的约束和行值差异

[补充用例](README.md) · MySQL 8.0.22 · `reg-rare-o-copy` · 两轮实测通过

同源两种复制方式分别核主键、自增、检查约束及存储生成列。查询建表中途唯一冲突不留目标表。截断后回滚，核另一表的提交标记与生成列再次计算。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_src(id INT AUTO_INCREMENT PRIMARY KEY,v INT CHECK(v>0),g INT AS (v*2) STORED) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_src(v) VALUES (4),(4);
```

## 3 · 预期成功

```sql
CREATE TABLE sc_like LIKE sc_src;
```

## 4 · 预期成功

```sql
CREATE TABLE sc_copy AS SELECT id,v,g FROM sc_src;
```

## 5 · 预期行

```sql
SELECT TABLE_NAME,COLUMN_NAME,COLUMN_KEY,EXTRA FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('sc_like','sc_copy') ORDER BY TABLE_NAME,ORDINAL_POSITION;
```

```json
[["sc_copy", "id", "", ""], ["sc_copy", "v", "", ""], ["sc_copy", "g", "", ""], ["sc_like", "id", "PRI", "auto_increment"], ["sc_like", "v", "", ""], ["sc_like", "g", "", "STORED GENERATED"]]
```

## 6 · 预期行

```sql
SELECT * FROM sc_like;
```

```json
[]
```

## 7 · 预期行

```sql
SELECT * FROM sc_copy ORDER BY id;
```

```json
[[1, 4, 8], [2, 4, 8]]
```

## 8 · 预期错误 1062

```sql
CREATE TABLE sc_bad(v INT UNIQUE) AS SELECT v FROM sc_src;
```

## 9 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_bad';
```

```json
[[0]]
```

## 10 · 预期错误 3819

```sql
INSERT INTO sc_like(id,v) VALUES (7,-1);
```

## 11 · 预期行

```sql
SELECT * FROM sc_like;
```

```json
[]
```

## 12 · 预期成功

```sql
INSERT INTO sc_like(id,v) VALUES (7,3);
```

## 13 · 预期行

```sql
SELECT * FROM sc_like;
```

```json
[[7, 3, 6]]
```

## 14 · 预期成功

```sql
START TRANSACTION;
```

## 15 · 预期成功

```sql
UPDATE sc_copy SET v=-1 WHERE id=1;
```

## 16 · 预期成功

```sql
TRUNCATE TABLE sc_like;
```

## 17 · 预期成功

```sql
ROLLBACK;
```

## 18 · 预期行

```sql
SELECT * FROM sc_like;
```

```json
[]
```

## 19 · 预期行

```sql
SELECT * FROM sc_copy ORDER BY id;
```

```json
[[1, -1, 8], [2, 4, 8]]
```

## 20 · 预期成功

```sql
INSERT INTO sc_like(v) VALUES (5);
```

## 21 · 预期行

```sql
SELECT * FROM sc_like;
```

```json
[[1, 5, 10]]
```

## 22 · 预期行

```sql
SELECT TABLE_NAME,COLUMN_NAME,COLUMN_KEY,EXTRA FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('sc_like','sc_copy') ORDER BY TABLE_NAME,ORDINAL_POSITION;
```

```json
[["sc_copy", "id", "", ""], ["sc_copy", "v", "", ""], ["sc_copy", "g", "", ""], ["sc_like", "id", "PRI", "auto_increment"], ["sc_like", "v", "", ""], ["sc_like", "g", "", "STORED GENERATED"]]
```

## 23 · 预期行

```sql
SELECT * FROM sc_src ORDER BY id;
```

```json
[[1, 4, 8], [2, 4, 8]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE IF EXISTS sc_bad;
DROP TABLE IF EXISTS sc_copy;
DROP TABLE IF EXISTS sc_like;
DROP TABLE IF EXISTS sc_src;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.20.3 create-table-like](https://dev.mysql.com/doc/refman/8.0/en/create-table-like.html)
- [15.1.20.4 create-table-select](https://dev.mysql.com/doc/refman/8.0/en/create-table-select.html)
- [15.1.37 truncate-table](https://dev.mysql.com/doc/refman/8.0/en/truncate-table.html)
- [15.3.3 implicit-commit](https://dev.mysql.com/doc/refman/8.0/en/implicit-commit.html)

关联目录项　`15.1-CREATE-TABLE-LIKE` · `15.1-CREATE-TABLE-SELECT` · `15.1-TRUNCATE-TABLE` · `15.1-GENERATED-COLUMN` · `15.1-CHECK` · `15.1-AUTO-INCREMENT`
