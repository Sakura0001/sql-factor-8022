# 二进制元数据、位宽与日期下界

[补充用例](README.md) · MySQL 8.0.22 · `reg-edge-binary` · 两轮实测通过

核显式 binary 字符集列的实际列类型、元数据与表达式字符集。对比位值和字节的十六进制表示，核 0999 与 1000 年边界。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
SET SESSION sql_mode='STRICT_ALL_TABLES,NO_ZERO_DATE,NO_ZERO_IN_DATE,ERROR_FOR_DIVISION_BY_ZERO';
```

## 2 · 预期成功

```sql
CREATE TABLE sc_edge(id INT PRIMARY KEY,b BIT(8),v VARCHAR(4) CHARACTER SET binary COLLATE binary,d DATE,dt DATETIME) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
INSERT INTO sc_edge VALUES(1,b'0',X'00','0999-12-31','0999-12-31 23:59:59'),(2,b'00001111',X'0F','1000-01-01','1000-01-01 00:00:00');
```

## 4 · 预期行

```sql
SELECT COLUMN_TYPE,CHARACTER_SET_NAME,COLLATION_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_edge' AND COLUMN_NAME='v';
```

```json
[["varbinary(4)", null, null]]
```

## 5 · 预期行

```sql
SELECT id,HEX(b),OCTET_LENGTH(b),HEX(v),CHARSET(v),COLLATION(v) FROM sc_edge ORDER BY id;
```

```json
[[1, "0", 1, "00", "binary", "binary"], [2, "F", 1, "0F", "binary", "binary"]]
```

## 6 · 预期行

```sql
SELECT id,CAST(d AS CHAR),CAST(dt AS CHAR),DATEDIFF(d,'1000-01-01') FROM sc_edge ORDER BY id;
```

```json
[[1, "0999-12-31", "0999-12-31 23:59:59", -1], [2, "1000-01-01", "1000-01-01 00:00:00", 0]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_edge;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [13.1.5 bit-type](https://dev.mysql.com/doc/refman/8.0/en/bit-type.html)
- [13.3.3 binary-varbinary](https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html)
- [13.2.2 datetime](https://dev.mysql.com/doc/refman/8.0/en/datetime.html)

关联目录项　`13-BIT` · `13-BINARY` · `13-VARBINARY` · `13-DATE` · `13-DATETIME`
