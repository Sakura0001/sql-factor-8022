# 直方图桶数、重复值与空值比例

[补充用例](README.md) · MySQL 8.0.22 · `reg-mt-hist` · 两轮实测通过

八行含两个 NULL、三个不同非空值。逐次比较三桶、越界与一桶，错误后核原统计，删除后区分结果行错误和语句错误。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。本例专用空库固定为 sc_mt_home。表按 DDL 显式选用引擎。使用目标构建的英文诊断。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_hist(id INT PRIMARY KEY,v INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_hist VALUES (1,NULL),(2,10),(3,20),(4,30),(5,30),(6,30),(7,NULL),(8,20);
```

## 3 · 预期行

```sql
ANALYZE LOCAL TABLE sc_hist;
```

```json
[["sc_mt_home.sc_hist", "analyze", "status", "OK"]]
```

## 4 · 预期行

```sql
ANALYZE TABLE sc_hist UPDATE HISTOGRAM ON v WITH 3 BUCKETS;
```

```json
[["sc_mt_home.sc_hist", "histogram", "status", "Histogram statistics created for column 'v'."]]
```

## 5 · 预期行

```sql
SELECT HISTOGRAM->>'$."histogram-type"',JSON_LENGTH(HISTOGRAM,'$.buckets'),
CAST(HISTOGRAM->>'$."null-values"' AS DECIMAL(5,2))=0.25
FROM information_schema.COLUMN_STATISTICS
WHERE SCHEMA_NAME=DATABASE() AND TABLE_NAME='sc_hist' AND COLUMN_NAME='v';
```

```json
[["singleton", 3, 1]]
```

## 6 · 预期错误 1690

```sql
ANALYZE TABLE sc_hist UPDATE HISTOGRAM ON v WITH 1025 BUCKETS;
```

## 7 · 预期行

```sql
SELECT HISTOGRAM->>'$."histogram-type"',JSON_LENGTH(HISTOGRAM,'$.buckets'),
CAST(HISTOGRAM->>'$."null-values"' AS DECIMAL(5,2))=0.25
FROM information_schema.COLUMN_STATISTICS
WHERE SCHEMA_NAME=DATABASE() AND TABLE_NAME='sc_hist' AND COLUMN_NAME='v';
```

```json
[["singleton", 3, 1]]
```

## 8 · 预期行

```sql
ANALYZE TABLE sc_hist UPDATE HISTOGRAM ON v WITH 1 BUCKETS;
```

```json
[["sc_mt_home.sc_hist", "histogram", "status", "Histogram statistics created for column 'v'."]]
```

## 9 · 预期行

```sql
SELECT HISTOGRAM->>'$."histogram-type"',JSON_LENGTH(HISTOGRAM,'$.buckets'),
CAST(HISTOGRAM->>'$."null-values"' AS DECIMAL(5,2))=0.25
FROM information_schema.COLUMN_STATISTICS
WHERE SCHEMA_NAME=DATABASE() AND TABLE_NAME='sc_hist' AND COLUMN_NAME='v';
```

```json
[["equi-height", 1, 1]]
```

## 10 · 预期行

```sql
ANALYZE LOCAL TABLE sc_hist DROP HISTOGRAM ON v;
```

```json
[["sc_mt_home.sc_hist", "histogram", "status", "Histogram statistics removed for column 'v'."]]
```

## 11 · 预期行

```sql
SELECT HISTOGRAM->>'$."histogram-type"',JSON_LENGTH(HISTOGRAM,'$.buckets'),
CAST(HISTOGRAM->>'$."null-values"' AS DECIMAL(5,2))=0.25
FROM information_schema.COLUMN_STATISTICS
WHERE SCHEMA_NAME=DATABASE() AND TABLE_NAME='sc_hist' AND COLUMN_NAME='v';
```

```json
[]
```

## 12 · 预期行

```sql
ANALYZE LOCAL TABLE sc_hist DROP HISTOGRAM ON v;
```

```json
[["sc_mt_home.sc_hist", "histogram", "Error", "No histogram statistics found for column 'v'."]]
```

## 13 · 预期行

```sql
CHECK TABLE sc_hist, sc_absent;
```

```json
[["sc_mt_home.sc_hist", "check", "status", "OK"], ["sc_mt_home.sc_absent", "check", "Error", "Table 'sc_mt_home.sc_absent' doesn't exist"], ["sc_mt_home.sc_absent", "check", "status", "Operation failed"]]
```

## 14 · 预期行

```sql
SELECT COUNT(*),COUNT(v),COUNT(DISTINCT v) FROM sc_hist;
```

```json
[[8, 6, 3]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_hist;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.7.3.1 analyze-table](https://dev.mysql.com/doc/refman/8.0/en/analyze-table.html)
- [10.9.6 optimizer-statistics](https://dev.mysql.com/doc/refman/8.0/en/optimizer-statistics.html)
- [15.7.3.2 check-table](https://dev.mysql.com/doc/refman/8.0/en/check-table.html)

关联目录项　`15.7-ANALYZE-TABLE` · `15.7-CHECK-TABLE`
