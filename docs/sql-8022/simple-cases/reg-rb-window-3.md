# ROWS、RANGE 与默认帧

[补充用例](README.md) · MySQL 8.0.22 · `reg-rb-window-3` · 两轮实测通过

按主键滑动与按值滑动对照。同值 10 在默认帧内共享累计和 32，空值帧返回 NULL。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

关联历史分支 `15.2-SELECT-WINDOW#B3`。本例使用独立初态与判据。

## 1 · 预期成功

```sql
SET SESSION sql_mode='ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES';
```

## 2 · 预期成功

```sql
CREATE TABLE rb_n (id INT PRIMARY KEY, grp VARCHAR(4), val INT) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
INSERT INTO rb_n VALUES (1,'a',10),(2,'a',10),(3,'a',20),(4,'b',5),(5,'b',NULL),(6,'b',7);
```

## 4 · 预期行

```sql
SELECT id,CAST(SUM(val) OVER (ORDER BY id ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS SIGNED) FROM rb_n ORDER BY id;
```

```json
[[1, 10], [2, 20], [3, 30], [4, 25], [5, 5], [6, 7]]
```

## 5 · 预期行

```sql
SELECT id,CAST(SUM(val) OVER (ORDER BY val RANGE BETWEEN 1 PRECEDING AND CURRENT ROW) AS SIGNED) FROM rb_n ORDER BY id;
```

```json
[[1, 20], [2, 20], [3, 20], [4, 5], [5, null], [6, 7]]
```

## 6 · 预期行

```sql
SELECT id,CAST(SUM(val) OVER (ORDER BY val) AS SIGNED) FROM rb_n ORDER BY id;
```

```json
[[1, 32], [2, 32], [3, 52], [4, 5], [5, null], [6, 12]]
```

## 7 · 预期行

```sql
SELECT id,CAST(SUM(val) OVER (ORDER BY id ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS SIGNED) FROM rb_n ORDER BY id;
```

```json
[[1, 52], [2, 52], [3, 52], [4, 52], [5, 52], [6, 52]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE rb_n;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.13 select](https://dev.mysql.com/doc/refman/8.0/en/select.html)

关联目录项　`15.2-SELECT-WINDOW`
