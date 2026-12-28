# 非空通用表空间改名、索引回读和移出

[补充用例](README.md) · MySQL 8.0.22 · `reg-rare-storage` · 两轮实测通过

跟踪原空间编号和表归属。改名后拒绝删除非空空间，将表移出再删除，核生成列和索引仍可读。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。仅在一次性实例验证独立测试空间，异常时随实例整体清理。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期行

```sql
SELECT NAME FROM information_schema.INNODB_TABLESPACES WHERE NAME IN ('sc_ts','sc_ts2');
```

```json
[]
```

## 2 · 预期成功

```sql
CREATE TABLESPACE sc_ts ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
SET @old=(SELECT SPACE FROM information_schema.INNODB_TABLESPACES WHERE NAME='sc_ts');
```

## 4 · 预期成功

```sql
CREATE TABLE sc_t(id INT PRIMARY KEY,g INT AS (id+1) STORED,KEY ix(g)) TABLESPACE sc_ts ENGINE=InnoDB;
```

## 5 · 预期成功

```sql
INSERT INTO sc_t(id) VALUES(2),(5);
```

## 6 · 预期行

```sql
SELECT s.NAME,s.SPACE=@old FROM information_schema.INNODB_TABLES t JOIN information_schema.INNODB_TABLESPACES s ON t.SPACE=s.SPACE WHERE t.NAME=CONCAT(DATABASE(),'/sc_t');
```

```json
[["sc_ts", 1]]
```

## 7 · 预期成功

```sql
ALTER TABLESPACE sc_ts RENAME TO sc_ts2;
```

## 8 · 预期行

```sql
SELECT s.NAME,s.SPACE=@old FROM information_schema.INNODB_TABLES t JOIN information_schema.INNODB_TABLESPACES s ON t.SPACE=s.SPACE WHERE t.NAME=CONCAT(DATABASE(),'/sc_t');
```

```json
[["sc_ts2", 1]]
```

## 9 · 预期错误 3120

```sql
DROP TABLESPACE sc_ts2;
```

## 10 · 预期行

```sql
SELECT NAME FROM information_schema.INNODB_TABLESPACES WHERE NAME IN ('sc_ts','sc_ts2');
```

```json
[["sc_ts2"]]
```

## 11 · 预期行

```sql
SELECT id,g FROM sc_t FORCE INDEX(ix) WHERE g>0 ORDER BY id;
```

```json
[[2, 3], [5, 6]]
```

## 12 · 预期成功

```sql
ALTER TABLE sc_t TABLESPACE=innodb_file_per_table;
```

## 13 · 预期成功

```sql
DROP TABLESPACE sc_ts2;
```

## 14 · 预期行

```sql
SELECT NAME FROM information_schema.INNODB_TABLESPACES WHERE NAME IN ('sc_ts','sc_ts2');
```

```json
[]
```

## 15 · 预期行

```sql
SELECT id,g FROM sc_t FORCE INDEX(ix) WHERE g>0 ORDER BY id;
```

```json
[[2, 3], [5, 6]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_t;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.21 create-tablespace](https://dev.mysql.com/doc/refman/8.0/en/create-tablespace.html)
- [15.1.10 alter-tablespace](https://dev.mysql.com/doc/refman/8.0/en/alter-tablespace.html)
- [15.1.33 drop-tablespace](https://dev.mysql.com/doc/refman/8.0/en/drop-tablespace.html)
- [15.1.9 alter-table](https://dev.mysql.com/doc/refman/8.0/en/alter-table.html)

关联目录项　`15.1-CREATE-TABLESPACE` · `15.1-ALTER-TABLESPACE` · `15.1-DROP-TABLESPACE` · `15.1-ALTER-TABLE`
