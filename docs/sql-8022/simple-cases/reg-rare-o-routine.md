# 修改函数特征、拒绝替换函数体与事务边界

[补充用例](README.md) · MySQL 8.0.22 · `reg-rare-o-routine` · 两轮实测通过

先写事务标记再修改函数注释和数据访问特征。回滚后检查标记与计算结果，再单独拒绝修改函数体，确认定义与调用保持一致。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_marker(id INT PRIMARY KEY) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE FUNCTION sc_scalar(i INT) RETURNS INT DETERMINISTIC NO SQL COMMENT 'first' RETURN i*3;
```

## 3 · 预期行

```sql
SELECT ROUTINE_COMMENT,SQL_DATA_ACCESS,IS_DETERMINISTIC FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=DATABASE() AND ROUTINE_NAME='sc_scalar';
```

```json
[["first", "NO SQL", "YES"]]
```

## 4 · 预期行

```sql
SELECT sc_scalar(-2),sc_scalar(NULL);
```

```json
[[-6, null]]
```

## 5 · 预期成功

```sql
START TRANSACTION;
```

## 6 · 预期成功

```sql
INSERT INTO sc_marker VALUES (1);
```

## 7 · 预期成功

```sql
ALTER FUNCTION sc_scalar READS SQL DATA COMMENT 'next';
```

## 8 · 预期成功

```sql
ROLLBACK;
```

## 9 · 预期行

```sql
SELECT id FROM sc_marker;
```

```json
[[1]]
```

## 10 · 预期行

```sql
SELECT ROUTINE_COMMENT,SQL_DATA_ACCESS,IS_DETERMINISTIC FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=DATABASE() AND ROUTINE_NAME='sc_scalar';
```

```json
[["next", "READS SQL DATA", "YES"]]
```

## 11 · 预期错误 1064

```sql
ALTER FUNCTION sc_scalar RETURN 0;
```

## 12 · 预期行

```sql
SELECT ROUTINE_COMMENT,SQL_DATA_ACCESS,IS_DETERMINISTIC FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=DATABASE() AND ROUTINE_NAME='sc_scalar';
```

```json
[["next", "READS SQL DATA", "YES"]]
```

## 13 · 预期行

```sql
SELECT sc_scalar(-2),sc_scalar(NULL);
```

```json
[[-6, null]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP FUNCTION IF EXISTS sc_scalar;
DROP TABLE IF EXISTS sc_marker;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.4 alter-function](https://dev.mysql.com/doc/refman/8.0/en/alter-function.html)
- [15.1.17 create-procedure](https://dev.mysql.com/doc/refman/8.0/en/create-procedure.html)
- [15.3.3 implicit-commit](https://dev.mysql.com/doc/refman/8.0/en/implicit-commit.html)

关联目录项　`15.1-ALTER-FUNCTION` · `15.1-CREATE-FUNCTION-STORED` · `15.3-ROLLBACK`
