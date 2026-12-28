# 重复键冲突与事务回读

[补充用例](README.md) · MySQL 8.0.22 · `reg-conflicts` · 两轮实测通过

区分改值、同值与忽略。两唯一键分别命中不同旧行时检查失败原子性，REPLACE 核两删一插，回滚后核原表。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。客户端关闭 CLIENT_FOUND_ROWS。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_write(id INT PRIMARY KEY,k INT UNIQUE,v INT) ENGINE=InnoDB;
```

## 2 · 预期成功 · 影响 2 行 · 警告码 []

```sql
INSERT INTO sc_write VALUES (1,11,10),(2,22,20);
```

## 3 · 预期成功

```sql
START TRANSACTION;
```

## 4 · 预期成功 · 影响 2 行 · 警告码 []

```sql
INSERT INTO sc_write VALUES (1,11,30) ON DUPLICATE KEY UPDATE v=30;
```

## 5 · 预期行

```sql
SELECT id,k,v FROM sc_write ORDER BY id;
```

```json
[[1, 11, 30], [2, 22, 20]]
```

## 6 · 预期成功 · 影响 0 行 · 警告码 []

```sql
INSERT INTO sc_write VALUES (1,11,30) ON DUPLICATE KEY UPDATE v=30;
```

## 7 · 预期行

```sql
SELECT id,k,v FROM sc_write ORDER BY id;
```

```json
[[1, 11, 30], [2, 22, 20]]
```

## 8 · 预期错误 1062

```sql
INSERT INTO sc_write VALUES (3,33,30),(1,22,40) ON DUPLICATE KEY UPDATE k=22;
```

## 9 · 预期行

```sql
SELECT id,k,v FROM sc_write ORDER BY id;
```

```json
[[1, 11, 30], [2, 22, 20]]
```

## 10 · 预期成功 · 影响 1 行 · 警告码 [1062]

```sql
INSERT IGNORE INTO sc_write VALUES (1,33,99),(3,33,30);
```

## 11 · 预期行

```sql
SELECT id,k,v FROM sc_write ORDER BY id;
```

```json
[[1, 11, 30], [2, 22, 20], [3, 33, 30]]
```

## 12 · 预期成功 · 影响 3 行 · 警告码 []

```sql
REPLACE INTO sc_write VALUES (1,22,40);
```

## 13 · 预期行

```sql
SELECT id,k,v FROM sc_write ORDER BY id;
```

```json
[[1, 22, 40], [3, 33, 30]]
```

## 14 · 预期成功

```sql
ROLLBACK;
```

## 15 · 预期行

```sql
SELECT id,k,v FROM sc_write ORDER BY id;
```

```json
[[1, 11, 10], [2, 22, 20]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_write;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.7 insert](https://dev.mysql.com/doc/refman/8.0/en/insert.html)
- [15.2.12 replace](https://dev.mysql.com/doc/refman/8.0/en/replace.html)

关联目录项　`15.2-INSERT-ON-DUPLICATE-KEY-UPDATE` · `15.2-INSERT-IGNORE` · `15.2-REPLACE`
