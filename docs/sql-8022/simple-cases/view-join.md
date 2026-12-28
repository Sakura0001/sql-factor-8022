# 创建多表视图

[补充用例](README.md) · MySQL 8.0.22 · `view-join` · 两轮实测通过

两张不同的基表，一对多内连接。未匹配的两侧行均不展示。只更新明细一侧，分别核两表和视图。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_parent(id INT PRIMARY KEY,label VARCHAR(8)) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE TABLE sc_line(id INT PRIMARY KEY,pid INT,qty INT) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
INSERT INTO sc_parent VALUES (1,'A'),(2,'B');
```

## 4 · 预期成功

```sql
INSERT INTO sc_line VALUES (11,1,3),(12,1,4),(13,9,5);
```

## 5 · 预期成功

```sql
CREATE ALGORITHM=MERGE VIEW sc_v AS SELECT l.id,p.label,l.qty
FROM sc_line AS l JOIN sc_parent AS p ON p.id=l.pid;
```

## 6 · 预期行

```sql
SELECT id,label,qty FROM sc_v ORDER BY id;
```

```json
[[11, "A", 3], [12, "A", 4]]
```

## 7 · 预期成功

```sql
UPDATE sc_v SET qty=qty+2 WHERE id=11;
```

## 8 · 预期行

```sql
SELECT id,pid,qty FROM sc_line ORDER BY id;
```

```json
[[11, 1, 5], [12, 1, 4], [13, 9, 5]]
```

## 9 · 预期行

```sql
SELECT id,label FROM sc_parent ORDER BY id;
```

```json
[[1, "A"], [2, "B"]]
```

## 10 · 预期行

```sql
SELECT id,label,qty FROM sc_v ORDER BY id;
```

```json
[[11, "A", 5], [12, "A", 4]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP VIEW sc_v;
DROP TABLE sc_line;
DROP TABLE sc_parent;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.23 create-view](https://dev.mysql.com/doc/refman/8.0/en/create-view.html)
- [27.5.3 view-updatability](https://dev.mysql.com/doc/refman/8.0/en/view-updatability.html)

关联目录项　`15.1-CREATE-VIEW` · `15.2-JOIN`
