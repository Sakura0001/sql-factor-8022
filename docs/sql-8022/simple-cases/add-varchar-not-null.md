# 增加 VARCHAR(20) NOT NULL 列

[补充用例](README.md) · MySQL 8.0.22 · `add-varchar-not-null` · 两轮实测通过

向非空表追加无显式默认值的非空列。核对已有两行、列定义、20 个汉字的写入与字节数。严格模式下分别省略该列、写入 NULL 或超长字符串，失败后核对行集。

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
CREATE TABLE sc_add(id INT PRIMARY KEY) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

## 3 · 预期成功

```sql
INSERT INTO sc_add VALUES (1),(2);
```

## 4 · 预期成功

```sql
ALTER TABLE sc_add ADD COLUMN v VARCHAR(20) NOT NULL;
```

## 5 · 预期行

```sql
SELECT ORDINAL_POSITION,COLUMN_TYPE,IS_NULLABLE,COLUMN_DEFAULT,CHARACTER_MAXIMUM_LENGTH
FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_add' AND COLUMN_NAME='v';
```

```json
[[2, "varchar(20)", "NO", null, 20]]
```

## 6 · 预期行

```sql
SELECT id,v,CHAR_LENGTH(v),OCTET_LENGTH(v) FROM sc_add ORDER BY id;
```

```json
[[1, "", 0, 0], [2, "", 0, 0]]
```

## 7 · 预期成功

```sql
INSERT INTO sc_add VALUES (3,REPEAT('字',20));
```

## 8 · 预期错误 1364

```sql
INSERT INTO sc_add(id) VALUES (4);
```

## 9 · 预期错误 1048

```sql
INSERT INTO sc_add VALUES (5,NULL);
```

## 10 · 预期错误 1406

```sql
INSERT INTO sc_add VALUES (6,REPEAT('字',21));
```

## 11 · 预期行

```sql
SELECT id,v,CHAR_LENGTH(v),OCTET_LENGTH(v) FROM sc_add ORDER BY id;
```

```json
[[1, "", 0, 0], [2, "", 0, 0], [3, "字字字字字字字字字字字字字字字字字字字字", 20, 60]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_add;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.9 alter-table](https://dev.mysql.com/doc/refman/8.0/en/alter-table.html)
- [13.6 data-type-defaults](https://dev.mysql.com/doc/refman/8.0/en/data-type-defaults.html)
- [7.1.11 sql-mode](https://dev.mysql.com/doc/refman/8.0/en/sql-mode.html)

关联目录项　`15.1-ALTER-TABLE`
