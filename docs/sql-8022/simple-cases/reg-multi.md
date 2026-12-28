# 一对多匹配的更新与删除

[补充用例](README.md) · MySQL 8.0.22 · `reg-multi` · 两轮实测通过

同一左行匹配两条右行，左侧只递增一次。逐表验证双目标更新、单目标删除、双目标删除和回滚。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_left(id INT PRIMARY KEY,v INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE TABLE sc_right(id INT PRIMARY KEY,pid INT,v INT) ENGINE=InnoDB;
```

## 3 · 预期成功 · 影响 2 行 · 警告码 []

```sql
INSERT INTO sc_left VALUES (1,5),(2,8);
```

## 4 · 预期成功 · 影响 3 行 · 警告码 []

```sql
INSERT INTO sc_right VALUES (11,1,2),(12,1,4),(13,9,6);
```

## 5 · 预期成功

```sql
START TRANSACTION;
```

## 6 · 预期成功 · 影响 3 行 · 警告码 []

```sql
UPDATE sc_left l JOIN sc_right r ON r.pid=l.id SET l.v=l.v+1,r.v=r.v+2;
```

## 7 · 预期行

```sql
SELECT id,v FROM sc_left ORDER BY id;
```

```json
[[1, 6], [2, 8]]
```

## 8 · 预期行

```sql
SELECT id,pid,v FROM sc_right ORDER BY id;
```

```json
[[11, 1, 4], [12, 1, 6], [13, 9, 6]]
```

## 9 · 预期成功

```sql
SAVEPOINT changed;
```

## 10 · 预期成功 · 影响 1 行 · 警告码 []

```sql
DELETE l FROM sc_left l JOIN sc_right r ON l.id=r.pid;
```

## 11 · 预期行

```sql
SELECT id,v FROM sc_left ORDER BY id;
```

```json
[[2, 8]]
```

## 12 · 预期行

```sql
SELECT id,pid,v FROM sc_right ORDER BY id;
```

```json
[[11, 1, 4], [12, 1, 6], [13, 9, 6]]
```

## 13 · 预期成功

```sql
ROLLBACK TO changed;
```

## 14 · 预期成功 · 影响 3 行 · 警告码 []

```sql
DELETE l,r FROM sc_left l JOIN sc_right r ON l.id=r.pid;
```

## 15 · 预期行

```sql
SELECT id,v FROM sc_left ORDER BY id;
```

```json
[[2, 8]]
```

## 16 · 预期行

```sql
SELECT id,pid,v FROM sc_right ORDER BY id;
```

```json
[[13, 9, 6]]
```

## 17 · 预期成功

```sql
ROLLBACK;
```

## 18 · 预期行

```sql
SELECT id,v FROM sc_left ORDER BY id;
```

```json
[[1, 5], [2, 8]]
```

## 19 · 预期行

```sql
SELECT id,pid,v FROM sc_right ORDER BY id;
```

```json
[[11, 1, 2], [12, 1, 4], [13, 9, 6]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_right;
DROP TABLE sc_left;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.17 update](https://dev.mysql.com/doc/refman/8.0/en/update.html)
- [15.2.2 delete](https://dev.mysql.com/doc/refman/8.0/en/delete.html)

关联目录项　`15.2-UPDATE-MULTI-TABLE` · `15.2-DELETE-MULTI-TABLE`
