# 五种有符号整数的边界与 BIT 回读

[补充用例](README.md) · MySQL 8.0.22 · `reg-type-integers` · 两轮实测通过

逐列写入有符号整数的两个端点，BIT(8) 分别写入全零和全一。严格模式下单独越过 TINYINT 上界，核整行未写入。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
SET SESSION sql_mode='STRICT_ALL_TABLES';
```

## 2 · 预期成功

```sql
CREATE TABLE sc_ints(id INT PRIMARY KEY,i INT,b BIGINT,t TINYINT,s SMALLINT,m MEDIUMINT,bits BIT(8)) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
INSERT INTO sc_ints VALUES (1,-2147483648,-9223372036854775808,-128,-32768,-8388608,b'00000000'),(2,2147483647,9223372036854775807,127,32767,8388607,b'11111111');
```

## 4 · 预期行

```sql
SELECT id,i,b,t,s,m,CAST(bits AS UNSIGNED) FROM sc_ints ORDER BY id;
```

```json
[[1, -2147483648, -9223372036854775808, -128, -32768, -8388608, 0], [2, 2147483647, 9223372036854775807, 127, 32767, 8388607, 255]]
```

## 5 · 预期错误 1264

```sql
INSERT INTO sc_ints(id,t) VALUES (3,128);
```

## 6 · 预期行

```sql
SELECT id,i,b,t,s,m,CAST(bits AS UNSIGNED) FROM sc_ints ORDER BY id;
```

```json
[[1, -2147483648, -9223372036854775808, -128, -32768, -8388608, 0], [2, 2147483647, 9223372036854775807, 127, 32767, 8388607, 255]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_ints;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [13.1.2 integer-types](https://dev.mysql.com/doc/refman/8.0/en/integer-types.html)
- [13.1.5 bit-type](https://dev.mysql.com/doc/refman/8.0/en/bit-type.html)

关联目录项　`13-INT` · `13-BIGINT` · `13-TINYINT` · `13-SMALLINT` · `13-MEDIUMINT` · `13-BIT`
