# 重复索引警告和视图删除回读

[补充用例](README.md) · MySQL 8.0.22 · `reg-idx-view` · 两轮实测通过

同一列添加两个不同名普通索引，显式核警告码和两条元数据。通过视图删除后检查基表与过滤视图。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_base(id INT PRIMARY KEY,v INT) ENGINE=InnoDB;
```

## 2 · 预期成功 · 影响 3 行 · 警告码 []

```sql
INSERT INTO sc_base VALUES (1,1),(2,2),(3,3);
```

## 3 · 预期成功 · 影响 0 行 · 警告码 []

```sql
CREATE INDEX ix1 ON sc_base(v);
```

## 4 · 预期成功 · 影响 0 行 · 警告码 [1831]

```sql
CREATE INDEX ix2 ON sc_base(v);
```

## 5 · 预期行

```sql
SELECT INDEX_NAME,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_base' AND COLUMN_NAME='v' ORDER BY INDEX_NAME;
```

```json
[["ix1", "v"], ["ix2", "v"]]
```

## 6 · 预期成功

```sql
CREATE VIEW sc_visible AS SELECT id,v FROM sc_base WHERE v>1;
```

## 7 · 预期成功 · 影响 1 行 · 警告码 []

```sql
DELETE FROM sc_visible WHERE id IN (1,2);
```

## 8 · 预期行

```sql
SELECT * FROM sc_base ORDER BY id;
```

```json
[[1, 1], [3, 3]]
```

## 9 · 预期行

```sql
SELECT * FROM sc_visible ORDER BY id;
```

```json
[[3, 3]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP VIEW sc_visible;
DROP TABLE sc_base;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.15 create-index](https://dev.mysql.com/doc/refman/8.0/en/create-index.html)
- [15.1.23 create-view](https://dev.mysql.com/doc/refman/8.0/en/create-view.html)
- [15.2.2 delete](https://dev.mysql.com/doc/refman/8.0/en/delete.html)

关联目录项　`15.1-CREATE-INDEX` · `15.1-CREATE-VIEW` · `15.2-DELETE`
