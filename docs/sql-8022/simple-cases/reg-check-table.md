# 普通表改名、删除列与条件写入

[补充用例](README.md) · MySQL 8.0.22 · `reg-check-table` · 两轮实测通过

改名后核对新旧表名和原行。严格模式下移除默认值，对照省略列与显式 NULL，核失败残留和新旧行，删除列后核列序。用不同赋值顺序更新两行，条件删除只移除命中行。删表后核目录与旧名称。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
SET SESSION sql_mode='STRICT_TRANS_TABLES';
```

## 2 · 预期成功

```sql
CREATE TABLE sc_old(id INT PRIMARY KEY,a INT DEFAULT 5,b INT,spare INT) ENGINE=InnoDB;
```

## 3 · 预期行

```sql
SELECT TABLE_NAME,ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('sc_old','sc_new') ORDER BY TABLE_NAME;
```

```json
[["sc_old", "InnoDB"]]
```

## 4 · 预期成功 · 影响 1 行 · 警告码 []

```sql
INSERT INTO sc_old(id,b,spare) VALUES (1,10,90);
```

## 5 · 预期成功

```sql
ALTER TABLE sc_old RENAME TO sc_new;
```

## 6 · 预期行

```sql
SELECT TABLE_NAME,ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('sc_old','sc_new') ORDER BY TABLE_NAME;
```

```json
[["sc_new", "InnoDB"]]
```

## 7 · 预期行

```sql
SELECT * FROM sc_new;
```

```json
[[1, 5, 10, 90]]
```

## 8 · 预期成功

```sql
ALTER TABLE sc_new ALTER COLUMN a DROP DEFAULT;
```

## 9 · 预期行

```sql
SELECT COLUMN_DEFAULT,IS_NULLABLE FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_new' AND COLUMN_NAME='a';
```

```json
[[null, "YES"]]
```

## 10 · 预期错误 1364

```sql
INSERT INTO sc_new(id,b) VALUES (2,20);
```

## 11 · 预期行

```sql
SELECT id,a,b FROM sc_new ORDER BY id;
```

```json
[[1, 5, 10]]
```

## 12 · 预期成功 · 影响 1 行 · 警告码 []

```sql
INSERT INTO sc_new(id,a,b) VALUES (2,NULL,20);
```

## 13 · 预期行

```sql
SELECT id,a,b FROM sc_new ORDER BY id;
```

```json
[[1, 5, 10], [2, null, 20]]
```

## 14 · 预期成功

```sql
ALTER TABLE sc_new DROP COLUMN spare;
```

## 15 · 预期行

```sql
SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_new' ORDER BY ORDINAL_POSITION;
```

```json
[["id"], ["a"], ["b"]]
```

## 16 · 预期行

```sql
SELECT * FROM sc_new ORDER BY id;
```

```json
[[1, 5, 10], [2, null, 20]]
```

## 17 · 预期成功 · 影响 1 行 · 警告码 []

```sql
UPDATE sc_new SET a=a+1,b=a WHERE id=1;
```

## 18 · 预期行

```sql
SELECT id,a,b FROM sc_new ORDER BY id;
```

```json
[[1, 6, 6], [2, null, 20]]
```

## 19 · 预期成功 · 影响 1 行 · 警告码 []

```sql
UPDATE sc_new SET a=b,b=b+1 WHERE id=2;
```

## 20 · 预期行

```sql
SELECT id,a,b FROM sc_new ORDER BY id;
```

```json
[[1, 6, 6], [2, 20, 21]]
```

## 21 · 预期成功 · 影响 1 行 · 警告码 []

```sql
DELETE FROM sc_new WHERE b>10;
```

## 22 · 预期行

```sql
SELECT id,a,b FROM sc_new ORDER BY id;
```

```json
[[1, 6, 6]]
```

## 23 · 预期成功

```sql
DROP TABLE sc_new;
```

## 24 · 预期行

```sql
SELECT TABLE_NAME,ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('sc_old','sc_new') ORDER BY TABLE_NAME;
```

```json
[]
```

## 25 · 预期错误 1146

```sql
SELECT id,a,b FROM sc_new ORDER BY id;
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE IF EXISTS sc_new;
DROP TABLE IF EXISTS sc_old;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.20 create-table](https://dev.mysql.com/doc/refman/8.0/en/create-table.html)
- [15.1.9 alter-table](https://dev.mysql.com/doc/refman/8.0/en/alter-table.html)
- [15.1.32 drop-table](https://dev.mysql.com/doc/refman/8.0/en/drop-table.html)
- [13.6 data-type-defaults](https://dev.mysql.com/doc/refman/8.0/en/data-type-defaults.html)
- [15.2.17 update](https://dev.mysql.com/doc/refman/8.0/en/update.html)
- [15.2.2 delete](https://dev.mysql.com/doc/refman/8.0/en/delete.html)

关联目录项　`15.1-CREATE-TABLE` · `15.1-ALTER-TABLE` · `15.1-DROP-TABLE` · `15.2-UPDATE` · `15.2-DELETE`
