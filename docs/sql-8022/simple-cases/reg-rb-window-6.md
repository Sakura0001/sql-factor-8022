# 相邻行与分桶

[补充用例](README.md) · MySQL 8.0.22 · `reg-rb-window-6` · 两轮实测通过

首尾用 -1 标记越界，保留真实 NULL，按唯一主键分为两桶。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

关联历史分支 `15.2-SELECT-WINDOW#B6`。本例使用独立初态与判据。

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
SELECT id,LAG(val,1,-1) OVER (ORDER BY id),LEAD(val,1,-1) OVER (ORDER BY id),NTILE(2) OVER (ORDER BY id) FROM rb_n ORDER BY id;
```

```json
[[1, -1, 10, 1], [2, 10, 20, 1], [3, 10, 5, 1], [4, 20, null, 2], [5, 5, 7, 2], [6, null, -1, 2]]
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
