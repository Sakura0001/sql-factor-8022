# 坐标系多表依赖、拷贝结构与条件删除

[补充用例](README.md) · MySQL 8.0.22 · `reg-rare-srs` · 两轮实测通过

用 LIKE 复制受限几何列。移除原表后仍有副本引用，删除必须被拒。核副本坐标系和依赖解除后的目录状态。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。仅在初始无 SRID 100000 的一次性实例运行。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期行

```sql
SELECT SRS_NAME FROM information_schema.ST_SPATIAL_REFERENCE_SYSTEMS WHERE SRS_ID=100000;
```

```json
[]
```

## 2 · 预期成功

```sql
CREATE SPATIAL REFERENCE SYSTEM 100000 NAME 'sc_ref' DEFINITION 'GEOGCS["Greek",DATUM["Greek",SPHEROID["Bessel 1841",6377397.155,299.1528128,AUTHORITY["EPSG","7004"]],AUTHORITY["EPSG","6120"]],PRIMEM["Greenwich",0,AUTHORITY["EPSG","8901"]],UNIT["degree",0.017453292519943278,AUTHORITY["EPSG","9122"]],AXIS["Lat",NORTH],AXIS["Lon",EAST],AUTHORITY["EPSG","4120"]]';
```

## 3 · 预期成功

```sql
CREATE TABLE sc_geo(id INT PRIMARY KEY,pt POINT NOT NULL SRID 100000,SPATIAL KEY ip(pt)) ENGINE=InnoDB;
```

## 4 · 预期成功

```sql
CREATE TABLE sc_copy LIKE sc_geo;
```

## 5 · 预期成功

```sql
DROP TABLE sc_geo;
```

## 6 · 预期行

```sql
SELECT TABLE_NAME,COLUMN_NAME,SRS_ID FROM information_schema.ST_GEOMETRY_COLUMNS WHERE SRS_ID=100000;
```

```json
[["sc_copy", "pt", 100000]]
```

## 7 · 预期错误 3716

```sql
DROP SPATIAL REFERENCE SYSTEM IF EXISTS 100000;
```

## 8 · 预期行

```sql
SELECT SRS_NAME FROM information_schema.ST_SPATIAL_REFERENCE_SYSTEMS WHERE SRS_ID=100000;
```

```json
[["sc_ref"]]
```

## 9 · 预期成功

```sql
INSERT INTO sc_copy VALUES(1,ST_GeomFromText('POINT(1 2)',100000));
```

## 10 · 预期行

```sql
SELECT id,ST_SRID(pt),ST_AsText(pt) FROM sc_copy;
```

```json
[[1, 100000, "POINT(1 2)"]]
```

## 11 · 预期成功

```sql
DROP TABLE sc_copy;
```

## 12 · 预期成功

```sql
DROP SPATIAL REFERENCE SYSTEM IF EXISTS 100000;
```

## 13 · 预期行

```sql
SELECT SRS_NAME FROM information_schema.ST_SPATIAL_REFERENCE_SYSTEMS WHERE SRS_ID=100000;
```

```json
[]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE IF EXISTS sc_geo,sc_copy;
DROP SPATIAL REFERENCE SYSTEM IF EXISTS 100000;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.19 create-spatial-reference-system](https://dev.mysql.com/doc/refman/8.0/en/create-spatial-reference-system.html)
- [15.1.31 drop-spatial-reference-system](https://dev.mysql.com/doc/refman/8.0/en/drop-spatial-reference-system.html)
- [15.1.20.3 create-table-like](https://dev.mysql.com/doc/refman/8.0/en/create-table-like.html)

关联目录项　`15.1-CREATE-SPATIAL-REFERENCE-SYSTEM` · `15.1-DROP-SPATIAL-REFERENCE-SYSTEM` · `15.1-CREATE-TABLE-LIKE`
