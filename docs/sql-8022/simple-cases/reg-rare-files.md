# 导入限制、重复键策略与失败残留

[补充用例](README.md) · MySQL 8.0.22 · `reg-rare-files` · 两轮实测通过

固定禁止服务端文件访问。对比 REPLACE、IGNORE 和通配符导入入口，逐次检查原行和目录。只核拒绝路径。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。要求 secure_file_priv=NULL，不提供真实文件。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期行

```sql
SELECT @@secure_file_priv,@@secure_file_priv IS NULL;
```

```json
[["NULL", 0]]
```

## 2 · 预期成功

```sql
CREATE TABLE sc_file(id INT PRIMARY KEY,n INT);
```

## 3 · 预期成功

```sql
INSERT INTO sc_file VALUES(1,5);
```

## 4 · 预期错误 1290

```sql
LOAD DATA INFILE 'sc_empty.csv' REPLACE INTO TABLE sc_file FIELDS TERMINATED BY ',';
```

## 5 · 预期行

```sql
SELECT id,n FROM sc_file ORDER BY id;
```

```json
[[1, 5]]
```

## 6 · 预期错误 1290

```sql
LOAD XML INFILE 'sc_empty.xml' IGNORE INTO TABLE sc_file ROWS IDENTIFIED BY '<item>';
```

## 7 · 预期行

```sql
SELECT id,n FROM sc_file ORDER BY id;
```

```json
[[1, 5]]
```

## 8 · 预期错误 1290

```sql
IMPORT TABLE FROM 'sc_empty*.sdi';
```

## 9 · 预期行

```sql
SELECT id,n FROM sc_file ORDER BY id;
```

```json
[[1, 5]]
```

## 10 · 预期行

```sql
SHOW TABLES;
```

```json
[["sc_file"]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE IF EXISTS sc_file;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.9 load-data](https://dev.mysql.com/doc/refman/8.0/en/load-data.html)
- [15.2.10 load-xml](https://dev.mysql.com/doc/refman/8.0/en/load-xml.html)
- [15.2.6 import-table](https://dev.mysql.com/doc/refman/8.0/en/import-table.html)

关联目录项　`15.2-LOAD-DATA` · `15.2-LOAD-XML` · `15.2-IMPORT-TABLE`
