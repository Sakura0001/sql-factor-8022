# NOT BETWEEN 与三值逻辑

[补充用例](README.md) · MySQL 8.0.22 · `reg-three-valued` · 两轮实测通过

区间两端、区间外和 NULL 分别核投影真值，再检查四种 WHERE 过滤后的主键。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_truth(id INT PRIMARY KEY,v INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_truth VALUES (1,0),(2,1),(3,2),(4,3),(5,NULL);
```

## 3 · 预期行

```sql
SELECT id,(v NOT BETWEEN 1 AND 2),(v NOT BETWEEN 1 AND 2) IS UNKNOWN,(v NOT BETWEEN 1 AND 2) IS NOT TRUE,(v NOT BETWEEN 1 AND 2) IS NOT FALSE FROM sc_truth ORDER BY id;
```

```json
[[1, 1, 0, 0, 1], [2, 0, 0, 1, 0], [3, 0, 0, 1, 0], [4, 1, 0, 0, 1], [5, null, 1, 1, 1]]
```

## 4 · 预期行

```sql
SELECT id FROM sc_truth WHERE (v NOT BETWEEN 1 AND 2) ORDER BY id;
```

```json
[[1], [4]]
```

## 5 · 预期行

```sql
SELECT id FROM sc_truth WHERE (v NOT BETWEEN 1 AND 2) IS UNKNOWN ORDER BY id;
```

```json
[[5]]
```

## 6 · 预期行

```sql
SELECT id FROM sc_truth WHERE (v NOT BETWEEN 1 AND 2) IS NOT TRUE ORDER BY id;
```

```json
[[2], [3], [5]]
```

## 7 · 预期行

```sql
SELECT id FROM sc_truth WHERE (v NOT BETWEEN 1 AND 2) IS NOT FALSE ORDER BY id;
```

```json
[[1], [4], [5]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_truth;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [14.4.2 comparison-operators](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html)

关联目录项　`op.operator_not-between.NOT BETWEEN ... AND ...` · `15.2-SELECT-WHERE`
