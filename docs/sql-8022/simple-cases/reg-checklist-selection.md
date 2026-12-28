# 筛选、双键排序与偏移分页

[补充用例](README.md) · MySQL 8.0.22 · `reg-checklist-selection` · 两轮实测通过

用主键打破同分并列，比较完整顺序、跨同值组的一页和越界空页。核对大小写、闰日闭区间、常量列表以及 NULL 对否定谓词的影响。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_pick(id INT PRIMARY KEY,v INT,s VARCHAR(8) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,d DATE) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_pick VALUES
(1,NULL,NULL,NULL),(2,10,'abc','2024-02-27'),(3,10,'A','2024-02-28'),
(4,15,'a','2024-02-29'),(5,20,'ab','2024-03-01'),(6,30,'b','2024-03-02');
```

## 3 · 预期行

```sql
SELECT id,v FROM sc_pick ORDER BY id;
```

```json
[[1, null], [2, 10], [3, 10], [4, 15], [5, 20], [6, 30]]
```

## 4 · 预期行

```sql
SELECT id,v FROM sc_pick ORDER BY v ASC,id DESC;
```

```json
[[1, null], [3, 10], [2, 10], [4, 15], [5, 20], [6, 30]]
```

## 5 · 预期行

```sql
SELECT id,v FROM sc_pick ORDER BY v ASC,id DESC LIMIT 3 OFFSET 2;
```

```json
[[2, 10], [4, 15], [5, 20]]
```

## 6 · 预期行

```sql
SELECT id,v FROM sc_pick ORDER BY v ASC,id DESC LIMIT 6,2;
```

```json
[]
```

## 7 · 预期行

```sql
SELECT id FROM sc_pick WHERE v=10 ORDER BY id;
```

```json
[[2], [3]]
```

## 8 · 预期行

```sql
SELECT id FROM sc_pick WHERE s LIKE 'a%' ORDER BY id;
```

```json
[[2], [4], [5]]
```

## 9 · 预期行

```sql
SELECT id FROM sc_pick WHERE d BETWEEN '2024-02-28' AND '2024-02-29' ORDER BY id;
```

```json
[[3], [4]]
```

## 10 · 预期行

```sql
SELECT id FROM sc_pick WHERE v IN (10,20) ORDER BY id;
```

```json
[[2], [3], [5]]
```

## 11 · 预期行

```sql
SELECT id FROM sc_pick WHERE v NOT IN (10,20) ORDER BY id;
```

```json
[[4], [6]]
```

## 12 · 预期行

```sql
SELECT id FROM sc_pick WHERE v NOT IN (10,NULL) ORDER BY id;
```

```json
[]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_pick;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.13 select](https://dev.mysql.com/doc/refman/8.0/en/select.html)
- [14.4.2 comparison-operators](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html)
- [14.8.1 string-comparison-functions](https://dev.mysql.com/doc/refman/8.0/en/string-comparison-functions.html)

关联目录项　`15.2-SELECT` · `15.2-SELECT-WHERE` · `15.2-SELECT-ORDER-BY-LIMIT` · `op.operator_between.BETWEEN ... AND ...` · `op.operator_in.IN()` · `op.operator_not-in.NOT IN()`
