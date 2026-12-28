# 三角形的包围盒、斜边与精确关系

[补充用例](README.md) · MySQL 8.0.22 · `reg-sp-triangle` · 两轮实测通过

四个点分别位于三角形内、包围盒内但图形外、斜边上和包围盒外。斜边点相交但不在内部。对照建索引前后、显式忽略索引、移动点后及回滚后结果，不限定优化器实际访问路径。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_geo(id INT PRIMARY KEY,g POINT NOT NULL SRID 0) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_geo VALUES (1,POINT(1,1)),(2,POINT(6,6)),(3,POINT(4,4)),(4,POINT(9,9));
```

## 3 · 预期行

```sql
SELECT id,MBRContains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g),ST_Contains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g),ST_Within(g,ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0)),ST_Intersects(g,ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0)) FROM sc_geo ORDER BY id;
```

```json
[[1, 1, 1, 1, 1], [2, 1, 0, 0, 0], [3, 1, 0, 0, 1], [4, 0, 0, 0, 0]]
```

## 4 · 预期行

```sql
SELECT id FROM sc_geo WHERE MBRContains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g) AND ST_Contains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g) ORDER BY id;
```

```json
[[1]]
```

## 5 · 预期成功

```sql
CREATE SPATIAL INDEX ix_geo ON sc_geo(g);
```

## 6 · 预期行

```sql
SELECT INDEX_TYPE,COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_geo' AND INDEX_NAME='ix_geo';
```

```json
[["SPATIAL", "g"]]
```

## 7 · 预期行

```sql
SELECT id,MBRContains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g),ST_Contains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g),ST_Within(g,ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0)),ST_Intersects(g,ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0)) FROM sc_geo ORDER BY id;
```

```json
[[1, 1, 1, 1, 1], [2, 1, 0, 0, 0], [3, 1, 0, 0, 1], [4, 0, 0, 0, 0]]
```

## 8 · 预期行

```sql
SELECT id FROM sc_geo WHERE MBRContains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g) ORDER BY id;
```

```json
[[1], [2], [3]]
```

## 9 · 预期行

```sql
SELECT id FROM sc_geo WHERE MBRContains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g) AND ST_Contains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g) ORDER BY id;
```

```json
[[1]]
```

## 10 · 预期行

```sql
SELECT id FROM sc_geo IGNORE INDEX(ix_geo) WHERE MBRContains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g) AND ST_Contains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g) ORDER BY id;
```

```json
[[1]]
```

## 11 · 预期成功

```sql
START TRANSACTION;
```

## 12 · 预期成功

```sql
UPDATE sc_geo SET g=POINT(2,2) WHERE id=2;
```

## 13 · 预期行

```sql
SELECT id FROM sc_geo WHERE MBRContains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g) AND ST_Contains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g) ORDER BY id;
```

```json
[[1], [2]]
```

## 14 · 预期成功

```sql
ROLLBACK;
```

## 15 · 预期行

```sql
SELECT id FROM sc_geo WHERE MBRContains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g) AND ST_Contains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g) ORDER BY id;
```

```json
[[1]]
```

## 16 · 预期行

```sql
SELECT id,MBRContains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g),ST_Contains(ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0),g),ST_Within(g,ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0)),ST_Intersects(g,ST_GeomFromText('POLYGON((0 0,8 0,0 8,0 0))',0)) FROM sc_geo ORDER BY id;
```

```json
[[1, 1, 1, 1, 1], [2, 1, 0, 0, 0], [3, 1, 0, 0, 1], [4, 0, 0, 0, 0]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_geo;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [13.4.10 creating-spatial-indexes](https://dev.mysql.com/doc/refman/8.0/en/creating-spatial-indexes.html)
- [14.16.9.2 spatial-relation-functions-mbr](https://dev.mysql.com/doc/refman/8.0/en/spatial-relation-functions-mbr.html)
- [14.16.9.1 spatial-relation-functions-object-shapes](https://dev.mysql.com/doc/refman/8.0/en/spatial-relation-functions-object-shapes.html)

关联目录项　`15.1-CREATE-INDEX` · `15.2-SELECT-WHERE` · `13-POINT` · `13-POLYGON` · `fn.MBRCONTAINS` · `fn.ST_CONTAINS` · `fn.ST_WITHIN` · `fn.ST_INTERSECTS`
