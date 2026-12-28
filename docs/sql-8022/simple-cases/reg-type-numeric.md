# 浮点数、定点数与空集聚合

[补充用例](README.md) · MySQL 8.0.22 · `reg-type-numeric` · 两轮实测通过

用能精确表达的二进制分数比较浮点运算。分别核定点数、NULL、空输入下的计数、均值及极值。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_nums(id INT PRIMARY KEY,f FLOAT,d DOUBLE,v DECIMAL(6,2)) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_nums VALUES (1,-1.5,0.125,-1.25),(2,2.5,-0.25,2.75),(3,NULL,NULL,NULL);
```

## 3 · 预期行

```sql
SELECT id,ABS(f)=1.5,POW(d,2)=0.015625,ABS(v),f<d FROM sc_nums ORDER BY id;
```

```json
[[1, 1, 1, "1.25", 1], [2, 0, 0, "2.75", 0], [3, null, null, null, null]]
```

## 4 · 预期行

```sql
SELECT id,f=2.5,d=-0.25 FROM sc_nums WHERE id=2;
```

```json
[[2, 1, 1]]
```

## 5 · 预期行

```sql
SELECT COUNT(*),COUNT(v),AVG(v)=0.75,MAX(v),MIN(v) FROM sc_nums;
```

```json
[[3, 2, 1, "2.75", "-1.25"]]
```

## 6 · 预期行

```sql
SELECT COUNT(*),COUNT(v),AVG(v)=0.75,MAX(v),MIN(v) FROM sc_nums WHERE id=3;
```

```json
[[1, 0, null, null, null]]
```

## 7 · 预期行

```sql
SELECT COUNT(*),COUNT(v),AVG(v)=0.75,MAX(v),MIN(v) FROM sc_nums WHERE id=0;
```

```json
[[0, 0, null, null, null]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_nums;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [13.1.4 floating-point-types](https://dev.mysql.com/doc/refman/8.0/en/floating-point-types.html)
- [13.1.3 fixed-point-types](https://dev.mysql.com/doc/refman/8.0/en/fixed-point-types.html)
- [14.19.1 aggregate-functions](https://dev.mysql.com/doc/refman/8.0/en/aggregate-functions.html)
- [14.6.2 mathematical-functions](https://dev.mysql.com/doc/refman/8.0/en/mathematical-functions.html)

关联目录项　`13-FLOAT` · `13-DOUBLE` · `13-DECIMAL` · `fn.AVG` · `fn.COUNT` · `fn.MAX` · `fn.MIN` · `fn.ABS` · `fn.POW`
