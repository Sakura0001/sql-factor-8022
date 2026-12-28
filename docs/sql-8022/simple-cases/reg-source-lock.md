# 插入查询的源行锁对照

[补充用例](README.md) · MySQL 8.0.22 · `reg-source-lock` · 两轮实测通过

固定独立源表、目标表与主键等值访问。对比 RC 和 RR 下命中行与无关行的更新、超时、提交后重试和复制值。

## 初态与执行约定

两个独立会话 A、B 使用同一个空测试库，utf8mb4、InnoDB、自动提交。按标注的会话逐步串行执行，设置 innodb_lock_wait_timeout=2，等待耗时单独记录。异常时先回滚两侧，再由 A 清理。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 会话 A · 预期成功

```sql
CREATE TABLE sc_src(id INT PRIMARY KEY,v INT) ENGINE=InnoDB;
```

## 2 · 会话 A · 预期成功

```sql
CREATE TABLE sc_dst(id INT PRIMARY KEY,v INT) ENGINE=InnoDB;
```

## 3 · 会话 A · 预期成功 · 影响 2 行 · 警告码 []

```sql
INSERT INTO sc_src VALUES (1,10),(2,20);
```

## 4 · 会话 B · 预期成功

```sql
SET SESSION innodb_lock_wait_timeout=2;
```

## 5 · 会话 A · 预期成功

```sql
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
```

## 6 · 会话 A · 预期成功

```sql
START TRANSACTION;
```

## 7 · 会话 A · 预期成功 · 影响 1 行 · 警告码 []

```sql
INSERT INTO sc_dst SELECT id+0,v FROM sc_src WHERE id=1;
```

## 8 · 会话 B · 预期成功 · 影响 1 行 · 警告码 []

```sql
UPDATE sc_src SET v=v+1 WHERE id=2;
```

## 9 · 会话 B · 预期成功 · 影响 1 行 · 警告码 []

```sql
UPDATE sc_src SET v=v+1 WHERE id=1;
```

## 10 · 会话 A · 预期成功

```sql
COMMIT;
```

## 11 · 会话 A · 预期行

```sql
SELECT * FROM sc_src ORDER BY id;
```

```json
[[1, 11], [2, 21]]
```

## 12 · 会话 A · 预期行

```sql
SELECT * FROM sc_dst ORDER BY id;
```

```json
[[1, 10]]
```

## 13 · 会话 A · 预期成功

```sql
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
```

## 14 · 会话 A · 预期成功

```sql
START TRANSACTION;
```

## 15 · 会话 A · 预期成功 · 影响 1 行 · 警告码 []

```sql
INSERT INTO sc_dst SELECT id+1,v FROM sc_src WHERE id=1;
```

## 16 · 会话 B · 预期成功 · 影响 1 行 · 警告码 []

```sql
UPDATE sc_src SET v=v+1 WHERE id=2;
```

## 17 · 会话 B · 预期错误 1205

```sql
UPDATE sc_src SET v=v+1 WHERE id=1;
```

## 18 · 会话 A · 预期成功

```sql
COMMIT;
```

## 19 · 会话 B · 预期成功 · 影响 1 行 · 警告码 []

```sql
UPDATE sc_src SET v=v+1 WHERE id=1;
```

## 20 · 会话 A · 预期行

```sql
SELECT * FROM sc_src ORDER BY id;
```

```json
[[1, 12], [2, 22]]
```

## 21 · 会话 A · 预期行

```sql
SELECT * FROM sc_dst ORDER BY id;
```

```json
[[1, 10], [2, 11]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_dst;
DROP TABLE sc_src;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.13 select](https://dev.mysql.com/doc/refman/8.0/en/select.html)
- [15.2.17 update](https://dev.mysql.com/doc/refman/8.0/en/update.html)
- [15.2.7 insert](https://dev.mysql.com/doc/refman/8.0/en/insert.html)

关联目录项　`15.2-INSERT-SELECT` · `15.2-UPDATE`
