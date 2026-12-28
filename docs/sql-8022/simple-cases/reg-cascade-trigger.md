# 外键级联、子表触发器与回滚

[补充用例](README.md) · MySQL 8.0.22 · `reg-cascade-trigger` · 两轮实测通过

改父键时检查两个子行。级联删除后子表日志应为空，直接删除相同子行则写入两条日志。两次回滚分别核父表、子表和日志。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。会话启用 foreign_key_checks。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_parent(id INT PRIMARY KEY) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE TABLE sc_child(id INT PRIMARY KEY,pid INT NOT NULL,CONSTRAINT sc_fk FOREIGN KEY(pid) REFERENCES sc_parent(id) ON UPDATE CASCADE ON DELETE CASCADE) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
CREATE TABLE sc_deleted(id INT PRIMARY KEY) ENGINE=InnoDB;
```

## 4 · 预期成功

```sql
CREATE TRIGGER sc_log_child AFTER DELETE ON sc_child FOR EACH ROW INSERT INTO sc_deleted VALUES (OLD.id);
```

## 5 · 预期成功 · 影响 2 行 · 警告码 []

```sql
INSERT INTO sc_parent VALUES (1),(2);
```

## 6 · 预期成功 · 影响 3 行 · 警告码 []

```sql
INSERT INTO sc_child VALUES (10,1),(11,1),(20,2);
```

## 7 · 预期错误 1452

```sql
INSERT INTO sc_child VALUES (30,3);
```

## 8 · 预期行

```sql
SELECT id,pid FROM sc_child ORDER BY id;
```

```json
[[10, 1], [11, 1], [20, 2]]
```

## 9 · 预期成功

```sql
START TRANSACTION;
```

## 10 · 预期成功 · 影响 1 行 · 警告码 []

```sql
UPDATE sc_parent SET id=3 WHERE id=1;
```

## 11 · 预期行

```sql
SELECT id FROM sc_parent ORDER BY id;
```

```json
[[2], [3]]
```

## 12 · 预期行

```sql
SELECT id,pid FROM sc_child ORDER BY id;
```

```json
[[10, 3], [11, 3], [20, 2]]
```

## 13 · 预期成功 · 影响 1 行 · 警告码 []

```sql
DELETE FROM sc_parent WHERE id=3;
```

## 14 · 预期行

```sql
SELECT id FROM sc_parent ORDER BY id;
```

```json
[[2]]
```

## 15 · 预期行

```sql
SELECT id,pid FROM sc_child ORDER BY id;
```

```json
[[20, 2]]
```

## 16 · 预期行

```sql
SELECT id FROM sc_deleted ORDER BY id;
```

```json
[]
```

## 17 · 预期成功

```sql
ROLLBACK;
```

## 18 · 预期行

```sql
SELECT id FROM sc_parent ORDER BY id;
```

```json
[[1], [2]]
```

## 19 · 预期行

```sql
SELECT id,pid FROM sc_child ORDER BY id;
```

```json
[[10, 1], [11, 1], [20, 2]]
```

## 20 · 预期行

```sql
SELECT id FROM sc_deleted ORDER BY id;
```

```json
[]
```

## 21 · 预期成功

```sql
START TRANSACTION;
```

## 22 · 预期成功 · 影响 2 行 · 警告码 []

```sql
DELETE FROM sc_child WHERE pid=1;
```

## 23 · 预期行

```sql
SELECT id,pid FROM sc_child ORDER BY id;
```

```json
[[20, 2]]
```

## 24 · 预期行

```sql
SELECT id FROM sc_deleted ORDER BY id;
```

```json
[[10], [11]]
```

## 25 · 预期成功

```sql
ROLLBACK;
```

## 26 · 预期行

```sql
SELECT id FROM sc_parent ORDER BY id;
```

```json
[[1], [2]]
```

## 27 · 预期行

```sql
SELECT id,pid FROM sc_child ORDER BY id;
```

```json
[[10, 1], [11, 1], [20, 2]]
```

## 28 · 预期行

```sql
SELECT id FROM sc_deleted ORDER BY id;
```

```json
[]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TRIGGER sc_log_child;
DROP TABLE sc_deleted;
DROP TABLE sc_child;
DROP TABLE sc_parent;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.20.5 create-table-foreign-keys](https://dev.mysql.com/doc/refman/8.0/en/create-table-foreign-keys.html)
- [15.1.22 create-trigger](https://dev.mysql.com/doc/refman/8.0/en/create-trigger.html)
- [15.3.1 commit](https://dev.mysql.com/doc/refman/8.0/en/commit.html)

关联目录项　`15.1-FOREIGN-KEY` · `15.1-CREATE-TRIGGER` · `15.3-ROLLBACK`
