# 两层视图 LOCAL 与 CASCADED 写入路径

[补充用例](README.md) · MySQL 8.0.22 · `reg-edge-view` · 两轮实测通过

内层筛正值但不设置检查选项。外层 LOCAL 可写入内层不可见行，CASCADED 拒绝。更新和回滚后核基表。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_t(id INT PRIMARY KEY,n INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE VIEW sc_p AS SELECT * FROM sc_t WHERE n>0;
```

## 3 · 预期成功

```sql
CREATE VIEW sc_l AS SELECT * FROM sc_p WHERE n<10 WITH LOCAL CHECK OPTION;
```

## 4 · 预期成功

```sql
CREATE VIEW sc_c AS SELECT * FROM sc_p WHERE n<10 WITH CASCADED CHECK OPTION;
```

## 5 · 预期成功

```sql
START TRANSACTION;
```

## 6 · 预期成功

```sql
INSERT INTO sc_l VALUES(1,-1),(2,3);
```

## 7 · 预期行

```sql
SELECT * FROM sc_l ORDER BY id;
```

```json
[[2, 3]]
```

## 8 · 预期错误 1369

```sql
INSERT INTO sc_c VALUES(3,-1);
```

## 9 · 预期错误 1369

```sql
UPDATE sc_c SET n=-2 WHERE id=2;
```

## 10 · 预期行

```sql
SELECT * FROM sc_t ORDER BY id;
```

```json
[[1, -1], [2, 3]]
```

## 11 · 预期成功

```sql
UPDATE sc_l SET n=-2 WHERE id=2;
```

## 12 · 预期行

```sql
SELECT * FROM sc_c;
```

```json
[]
```

## 13 · 预期行

```sql
SELECT * FROM sc_t ORDER BY id;
```

```json
[[1, -1], [2, -2]]
```

## 14 · 预期成功

```sql
ROLLBACK;
```

## 15 · 预期行

```sql
SELECT * FROM sc_t;
```

```json
[]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP VIEW sc_c;
DROP VIEW sc_l;
DROP VIEW sc_p;
DROP TABLE sc_t;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.23 create-view](https://dev.mysql.com/doc/refman/8.0/en/create-view.html)

关联目录项　`15.1-CREATE-VIEW` · `15.2-UPDATE` · `15.2-INSERT`
