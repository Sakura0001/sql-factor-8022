# 跨会话 DDL、预处理结果形状与对象重建

[补充用例](README.md) · MySQL 8.0.22 · `reg-edge-reprepare` · 两轮实测通过

A 只准备一次。B 加生成列、删除和重建同名表。核列形状变化、缺表错误和新对象的值。

## 初态与执行约定

两个独立会话 A、B 使用同一个空测试库，utf8mb4、InnoDB、自动提交。按标注的会话逐步串行执行，设置 innodb_lock_wait_timeout=2，等待耗时单独记录。异常时先回滚两侧，再由 A 清理。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 会话 A · 预期成功

```sql
CREATE TABLE sc_p(id INT PRIMARY KEY,n INT) ENGINE=InnoDB;
```

## 2 · 会话 A · 预期成功

```sql
INSERT INTO sc_p VALUES(1,4);
```

## 3 · 会话 A · 预期成功

```sql
PREPARE ps FROM 'SELECT * FROM sc_p WHERE id=?';
```

## 4 · 会话 A · 预期成功

```sql
SET @k=1;
```

## 5 · 会话 A · 预期行

```sql
EXECUTE ps USING @k;
```

```json
[[1, 4]]
```

## 6 · 会话 B · 预期成功

```sql
ALTER TABLE sc_p ADD g INT AS(n+10) VIRTUAL;
```

## 7 · 会话 A · 预期行

```sql
EXECUTE ps USING @k;
```

```json
[[1, 4, 14]]
```

## 8 · 会话 B · 预期成功

```sql
DROP TABLE sc_p;
```

## 9 · 会话 A · 预期错误 1146

```sql
EXECUTE ps USING @k;
```

## 10 · 会话 B · 预期成功

```sql
CREATE TABLE sc_p(id INT PRIMARY KEY,s VARCHAR(8)) ENGINE=InnoDB;
```

## 11 · 会话 B · 预期成功

```sql
INSERT INTO sc_p VALUES (1,'again');
```

## 12 · 会话 A · 预期行

```sql
EXECUTE ps USING @k;
```

```json
[[1, "again"]]
```

## 13 · 会话 A · 预期成功

```sql
DEALLOCATE PREPARE ps;
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE IF EXISTS sc_p;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.13 select](https://dev.mysql.com/doc/refman/8.0/en/select.html)
- [15.2.17 update](https://dev.mysql.com/doc/refman/8.0/en/update.html)
- [15.2.7 insert](https://dev.mysql.com/doc/refman/8.0/en/insert.html)

关联目录项　`15.5-PREPARE` · `15.5-EXECUTE` · `15.1-ALTER-TABLE` · `15.1-DROP-TABLE`
