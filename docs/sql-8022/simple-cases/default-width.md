# 默认值大小边界

[补充用例](README.md) · MySQL 8.0.22 · `default-width` · 两轮实测通过

VARCHAR(3) 的默认值依次取 2、3、4 个字符。用中文区分字符数与字节数。超限后重新读元数据、写入并核旧行。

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
CREATE TABLE sc_def(id INT PRIMARY KEY,v VARCHAR(3) NOT NULL DEFAULT 'ab') ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

## 3 · 预期成功

```sql
INSERT INTO sc_def(id) VALUES (1);
```

## 4 · 预期成功

```sql
ALTER TABLE sc_def ALTER COLUMN v SET DEFAULT '一二三';
```

## 5 · 预期行

```sql
SELECT COLUMN_DEFAULT,CHARACTER_MAXIMUM_LENGTH FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_def' AND COLUMN_NAME='v';
```

```json
[["一二三", 3]]
```

## 6 · 预期成功

```sql
INSERT INTO sc_def(id) VALUES (2);
```

## 7 · 预期错误 1067

```sql
ALTER TABLE sc_def ALTER COLUMN v SET DEFAULT '一二三四';
```

## 8 · 预期行

```sql
SELECT COLUMN_DEFAULT,CHARACTER_MAXIMUM_LENGTH FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_def' AND COLUMN_NAME='v';
```

```json
[["一二三", 3]]
```

## 9 · 预期成功

```sql
INSERT INTO sc_def(id) VALUES (3);
```

## 10 · 预期行

```sql
SELECT id,v,CHAR_LENGTH(v),OCTET_LENGTH(v) FROM sc_def ORDER BY id;
```

```json
[[1, "ab", 2, 2], [2, "一二三", 3, 9], [3, "一二三", 3, 9]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_def;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.9 alter-table](https://dev.mysql.com/doc/refman/8.0/en/alter-table.html)
- [13.6 data-type-defaults](https://dev.mysql.com/doc/refman/8.0/en/data-type-defaults.html)
- [7.1.11 sql-mode](https://dev.mysql.com/doc/refman/8.0/en/sql-mode.html)

关联目录项　`15.1-ALTER-TABLE` · `15.1-CREATE-TABLE`
