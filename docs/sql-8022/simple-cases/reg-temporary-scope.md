# 同名临时表的会话隔离与 DDL 隐式提交

[补充用例](README.md) · MySQL 8.0.22 · `reg-temporary-scope` · 两轮实测通过

A 建同名临时表遮蔽普通表。B 只看到已提交的普通行。回滚撤销两表的数据变更，临时表仍存在。删除临时表后普通表重新可见。另以普通 ALTER TABLE 核对前序写入隐式提交。

## 初态与执行约定

两个独立会话 A、B 使用同一个空测试库，utf8mb4、InnoDB、自动提交。按标注的会话逐步串行执行，设置 innodb_lock_wait_timeout=2，等待耗时单独记录。异常时先回滚两侧，再由 A 清理。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 会话 A · 预期成功

```sql
CREATE TABLE sc_scope(id INT PRIMARY KEY,v INT) ENGINE=InnoDB;
```

## 2 · 会话 A · 预期成功 · 影响 1 行 · 警告码 []

```sql
INSERT INTO sc_scope VALUES (1,10);
```

## 3 · 会话 A · 预期成功

```sql
START TRANSACTION;
```

## 4 · 会话 A · 预期成功 · 影响 1 行 · 警告码 []

```sql
UPDATE sc_scope SET v=11 WHERE id=1;
```

## 5 · 会话 A · 预期成功

```sql
CREATE TEMPORARY TABLE sc_scope(id INT PRIMARY KEY,v INT) ENGINE=InnoDB;
```

## 6 · 会话 A · 预期成功 · 影响 1 行 · 警告码 []

```sql
INSERT INTO sc_scope VALUES (2,20);
```

## 7 · 会话 A · 预期行

```sql
SELECT id,v FROM sc_scope ORDER BY id;
```

```json
[[2, 20]]
```

## 8 · 会话 B · 预期行

```sql
SELECT id,v FROM sc_scope ORDER BY id;
```

```json
[[1, 10]]
```

## 9 · 会话 A · 预期成功 · 警告码 [1751]

```sql
ROLLBACK;
```

## 10 · 会话 A · 预期行

```sql
SELECT id,v FROM sc_scope ORDER BY id;
```

```json
[]
```

## 11 · 会话 B · 预期行

```sql
SELECT id,v FROM sc_scope ORDER BY id;
```

```json
[[1, 10]]
```

## 12 · 会话 A · 预期成功

```sql
DROP TEMPORARY TABLE sc_scope;
```

## 13 · 会话 A · 预期行

```sql
SELECT id,v FROM sc_scope ORDER BY id;
```

```json
[[1, 10]]
```

## 14 · 会话 A · 预期成功

```sql
START TRANSACTION;
```

## 15 · 会话 A · 预期成功 · 影响 1 行 · 警告码 []

```sql
UPDATE sc_scope SET v=12 WHERE id=1;
```

## 16 · 会话 B · 预期行

```sql
SELECT id,v FROM sc_scope ORDER BY id;
```

```json
[[1, 10]]
```

## 17 · 会话 A · 预期成功

```sql
ALTER TABLE sc_scope ADD COLUMN tag INT NOT NULL DEFAULT 9;
```

## 18 · 会话 A · 预期成功

```sql
ROLLBACK;
```

## 19 · 会话 A · 预期行

```sql
SELECT id,v,tag FROM sc_scope ORDER BY id;
```

```json
[[1, 12, 9]]
```

## 20 · 会话 B · 预期行

```sql
SELECT id,v,tag FROM sc_scope ORDER BY id;
```

```json
[[1, 12, 9]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TEMPORARY TABLE IF EXISTS sc_scope;
DROP TABLE sc_scope;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.20.2 create-temporary-table](https://dev.mysql.com/doc/refman/8.0/en/create-temporary-table.html)
- [15.3.3 implicit-commit](https://dev.mysql.com/doc/refman/8.0/en/implicit-commit.html)
- [15.1.9 alter-table](https://dev.mysql.com/doc/refman/8.0/en/alter-table.html)
- [15.3.1 commit](https://dev.mysql.com/doc/refman/8.0/en/commit.html)

关联目录项　`15.1-CREATE-TEMPORARY-TABLE` · `15.1-ALTER-TABLE` · `15.3-COMMIT` · `15.3-ROLLBACK`
