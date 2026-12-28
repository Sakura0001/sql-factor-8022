# 空间索引列的坐标系冲突与失败残留

[补充用例](README.md) · MySQL 8.0.22 · `reg-sp-srid` · 两轮实测通过

分别检查写入列时的 SRID 约束和二元关系计算时的 SRID 一致性。混合批次的首行合法、第二行冲突，读取原行并确保合法前缀未残留。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_srid(id INT PRIMARY KEY,g POINT NOT NULL SRID 0,SPATIAL INDEX ix(g)) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_srid VALUES (1,POINT(1,2)),(2,POINT(2,1));
```

## 3 · 预期行

```sql
SELECT id,ST_SRID(g),ST_X(g),ST_Y(g) FROM sc_srid ORDER BY id;
```

```json
[[1, 0, 1, 2], [2, 0, 2, 1]]
```

## 4 · 预期错误 3643

```sql
INSERT INTO sc_srid VALUES (3,POINT(3,3)),(4,ST_GeomFromText('POINT(1 2)',4326));
```

## 5 · 预期行

```sql
SELECT id,ST_SRID(g),ST_X(g),ST_Y(g) FROM sc_srid ORDER BY id;
```

```json
[[1, 0, 1, 2], [2, 0, 2, 1]]
```

## 6 · 预期错误 3643

```sql
UPDATE sc_srid SET g=ST_GeomFromText('POINT(1 2)',4326) WHERE id=1;
```

## 7 · 预期行

```sql
SELECT id,ST_SRID(g),ST_X(g),ST_Y(g) FROM sc_srid ORDER BY id;
```

```json
[[1, 0, 1, 2], [2, 0, 2, 1]]
```

## 8 · 预期错误 3033

```sql
SELECT ST_Intersects(g,ST_GeomFromText('POINT(1 2)',4326)) FROM sc_srid WHERE id=1;
```

## 9 · 预期行

```sql
SELECT id FROM sc_srid WHERE ST_Intersects(g,POINT(1,2)) ORDER BY id;
```

```json
[[1]]
```

## 10 · 预期行

```sql
SELECT id,ST_SRID(g),ST_X(g),ST_Y(g) FROM sc_srid ORDER BY id;
```

```json
[[1, 0, 1, 2], [2, 0, 2, 1]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_srid;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [13.4.6 creating-spatial-columns](https://dev.mysql.com/doc/refman/8.0/en/creating-spatial-columns.html)
- [13.4.10 creating-spatial-indexes](https://dev.mysql.com/doc/refman/8.0/en/creating-spatial-indexes.html)
- [13.4.5 spatial-reference-systems](https://dev.mysql.com/doc/refman/8.0/en/spatial-reference-systems.html)
- [14.16.7.1 gis-general-property-functions](https://dev.mysql.com/doc/refman/8.0/en/gis-general-property-functions.html)

关联目录项　`15.1-CREATE-TABLE` · `15.1-CREATE-INDEX` · `15.2-INSERT` · `15.2-UPDATE` · `13-POINT` · `fn.ST_SRID`
