# CHECK 三值与存量违规行

[补充用例](README.md) · MySQL 8.0.22 · `reg-check-toggle` · 两轮实测通过

关闭约束后写入正数、NULL 和负数。启用失败时核对数据与约束状态，修复后再启用。批量写入中途失败须保留原行，NULL 对应 UNKNOWN 仍可通过。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_check(id INT PRIMARY KEY,v INT,CONSTRAINT sc_pos CHECK(v>0) NOT ENFORCED) ENGINE=InnoDB;
```

## 2 · 预期行

```sql
SELECT ENFORCED FROM information_schema.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_check' AND CONSTRAINT_NAME='sc_pos';
```

```json
[["NO"]]
```

## 3 · 预期成功 · 影响 3 行 · 警告码 []

```sql
INSERT INTO sc_check VALUES (1,1),(2,NULL),(3,-1);
```

## 4 · 预期错误 3819

```sql
ALTER TABLE sc_check ALTER CHECK sc_pos ENFORCED;
```

## 5 · 预期行

```sql
SELECT ENFORCED FROM information_schema.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_check' AND CONSTRAINT_NAME='sc_pos';
```

```json
[["NO"]]
```

## 6 · 预期行

```sql
SELECT id,v FROM sc_check ORDER BY id;
```

```json
[[1, 1], [2, null], [3, -1]]
```

## 7 · 预期成功 · 影响 1 行 · 警告码 []

```sql
UPDATE sc_check SET v=3 WHERE id=3;
```

## 8 · 预期成功

```sql
ALTER TABLE sc_check ALTER CHECK sc_pos ENFORCED;
```

## 9 · 预期行

```sql
SELECT ENFORCED FROM information_schema.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_check' AND CONSTRAINT_NAME='sc_pos';
```

```json
[["YES"]]
```

## 10 · 预期错误 3819

```sql
INSERT INTO sc_check VALUES (4,4),(5,0);
```

## 11 · 预期行

```sql
SELECT id,v FROM sc_check ORDER BY id;
```

```json
[[1, 1], [2, null], [3, 3]]
```

## 12 · 预期错误 3819

```sql
UPDATE sc_check SET v=-1 WHERE id=1;
```

## 13 · 预期行

```sql
SELECT id,v FROM sc_check ORDER BY id;
```

```json
[[1, 1], [2, null], [3, 3]]
```

## 14 · 预期成功 · 影响 1 行 · 警告码 []

```sql
INSERT INTO sc_check VALUES (6,NULL);
```

## 15 · 预期行

```sql
SELECT id,v FROM sc_check ORDER BY id;
```

```json
[[1, 1], [2, null], [3, 3], [6, null]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_check;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.20.6 create-table-check-constraints](https://dev.mysql.com/doc/refman/8.0/en/create-table-check-constraints.html)
- [15.1.9 alter-table](https://dev.mysql.com/doc/refman/8.0/en/alter-table.html)

关联目录项　`15.1-CHECK` · `15.1-ALTER-TABLE`
