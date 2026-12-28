# 虚拟列和函数索引的更新与回滚

[补充用例](README.md) · MySQL 8.0.22 · `reg-expression-index` · 两轮实测通过

分别核生成列名和函数键表达式。基列改值后检查旧键消失、新键命中，再回滚并核对原行与重复匹配。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_expr(id INT PRIMARY KEY,v INT,g INT AS (v*2) VIRTUAL) ENGINE=InnoDB;
```

## 2 · 预期成功 · 影响 3 行 · 警告码 []

```sql
INSERT INTO sc_expr(id,v) VALUES (1,-3),(2,3),(3,NULL);
```

## 3 · 预期成功

```sql
CREATE INDEX sc_g ON sc_expr(g);
```

## 4 · 预期成功

```sql
CREATE INDEX sc_abs ON sc_expr((ABS(v)));
```

## 5 · 预期行

```sql
SELECT INDEX_NAME,COLUMN_NAME,EXPRESSION IS NOT NULL FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_expr' AND INDEX_NAME IN ('sc_g','sc_abs') ORDER BY INDEX_NAME;
```

```json
[["sc_abs", null, 1], ["sc_g", "g", 0]]
```

## 6 · 预期行

```sql
SELECT id,v,g FROM sc_expr ORDER BY id;
```

```json
[[1, -3, -6], [2, 3, 6], [3, null, null]]
```

## 7 · 预期行

```sql
SELECT id FROM sc_expr FORCE INDEX(sc_g) WHERE g=-6 ORDER BY id;
```

```json
[[1]]
```

## 8 · 预期行

```sql
SELECT id FROM sc_expr FORCE INDEX(sc_abs) WHERE ABS(v)=3 ORDER BY id;
```

```json
[[1], [2]]
```

## 9 · 预期成功

```sql
START TRANSACTION;
```

## 10 · 预期成功 · 影响 1 行 · 警告码 []

```sql
UPDATE sc_expr SET v=-4 WHERE id=1;
```

## 11 · 预期行

```sql
SELECT id,v,g FROM sc_expr ORDER BY id;
```

```json
[[1, -4, -8], [2, 3, 6], [3, null, null]]
```

## 12 · 预期行

```sql
SELECT id FROM sc_expr FORCE INDEX(sc_g) WHERE g=-6 ORDER BY id;
```

```json
[]
```

## 13 · 预期行

```sql
SELECT id FROM sc_expr FORCE INDEX(sc_abs) WHERE ABS(v)=3 ORDER BY id;
```

```json
[[2]]
```

## 14 · 预期行

```sql
SELECT id FROM sc_expr FORCE INDEX(sc_g) WHERE g=-8;
```

```json
[[1]]
```

## 15 · 预期行

```sql
SELECT id FROM sc_expr FORCE INDEX(sc_abs) WHERE ABS(v)=4;
```

```json
[[1]]
```

## 16 · 预期成功

```sql
ROLLBACK;
```

## 17 · 预期行

```sql
SELECT id,v,g FROM sc_expr ORDER BY id;
```

```json
[[1, -3, -6], [2, 3, 6], [3, null, null]]
```

## 18 · 预期行

```sql
SELECT id FROM sc_expr FORCE INDEX(sc_g) WHERE g=-6 ORDER BY id;
```

```json
[[1]]
```

## 19 · 预期行

```sql
SELECT id FROM sc_expr FORCE INDEX(sc_abs) WHERE ABS(v)=3 ORDER BY id;
```

```json
[[1], [2]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_expr;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.20.8 create-table-generated-columns](https://dev.mysql.com/doc/refman/8.0/en/create-table-generated-columns.html)
- [15.1.20.9 create-table-secondary-indexes](https://dev.mysql.com/doc/refman/8.0/en/create-table-secondary-indexes.html)
- [15.1.15 create-index](https://dev.mysql.com/doc/refman/8.0/en/create-index.html)

关联目录项　`15.1-GENERATED-COLUMN` · `15.1-CREATE-INDEX` · `15.2-UPDATE`
