# 单表视图增改查与删除

[补充用例](README.md) · MySQL 8.0.22 · `reg-check-view` · 两轮实测通过

先查单表视图，再经视图插入并读基表。收紧条件后核可见行，删除视图后基表及全部行仍在。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_vbase(id INT PRIMARY KEY,v INT) ENGINE=InnoDB;
```

## 2 · 预期成功 · 影响 2 行 · 警告码 []

```sql
INSERT INTO sc_vbase VALUES (1,10),(2,20);
```

## 3 · 预期成功

```sql
CREATE VIEW sc_vone AS SELECT id,v FROM sc_vbase WHERE v>=20;
```

## 4 · 预期行

```sql
SELECT id,v FROM sc_vone ORDER BY id;
```

```json
[[2, 20]]
```

## 5 · 预期成功 · 影响 1 行 · 警告码 []

```sql
INSERT INTO sc_vone VALUES (3,30);
```

## 6 · 预期行

```sql
SELECT id,v FROM sc_vbase ORDER BY id;
```

```json
[[1, 10], [2, 20], [3, 30]]
```

## 7 · 预期行

```sql
SELECT id,v FROM sc_vone ORDER BY id;
```

```json
[[2, 20], [3, 30]]
```

## 8 · 预期成功

```sql
ALTER VIEW sc_vone AS SELECT id,v FROM sc_vbase WHERE v>20;
```

## 9 · 预期行

```sql
SELECT id,v FROM sc_vone ORDER BY id;
```

```json
[[3, 30]]
```

## 10 · 预期成功

```sql
DROP VIEW sc_vone;
```

## 11 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.VIEWS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_vone';
```

```json
[[0]]
```

## 12 · 预期错误 1146

```sql
SELECT id,v FROM sc_vone ORDER BY id;
```

## 13 · 预期行

```sql
SELECT id,v FROM sc_vbase ORDER BY id;
```

```json
[[1, 10], [2, 20], [3, 30]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP VIEW IF EXISTS sc_vone;
DROP TABLE sc_vbase;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.23 create-view](https://dev.mysql.com/doc/refman/8.0/en/create-view.html)
- [27.5.3 view-updatability](https://dev.mysql.com/doc/refman/8.0/en/view-updatability.html)
- [15.1.11 alter-view](https://dev.mysql.com/doc/refman/8.0/en/alter-view.html)
- [15.1.35 drop-view](https://dev.mysql.com/doc/refman/8.0/en/drop-view.html)

关联目录项　`15.1-CREATE-VIEW` · `15.1-ALTER-VIEW` · `15.1-DROP-VIEW`
