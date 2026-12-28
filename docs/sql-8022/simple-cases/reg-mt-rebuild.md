# 重建后生成列索引和自增水位

[补充用例](README.md) · MySQL 8.0.22 · `reg-mt-rebuild` · 两轮实测通过

删除最大自增行后对照重建前后数据、生成列索引和下一次分配。单独确认 InnoDB 的 QUICK 校验值和 REPAIR 提示。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。本例专用空库固定为 sc_mt_home。表按 DDL 显式选用引擎。使用目标构建的英文诊断。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_opt(id INT AUTO_INCREMENT PRIMARY KEY,v INT,g INT AS (v*2) VIRTUAL,KEY ix(g)) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_opt(v) VALUES (4),(NULL),(5);
```

## 3 · 预期成功

```sql
DELETE FROM sc_opt WHERE id=3;
```

## 4 · 预期行

```sql
SELECT id,v,g FROM sc_opt ORDER BY id;
```

```json
[[1, 4, 8], [2, null, null]]
```

## 5 · 预期行

```sql
CHECKSUM TABLE sc_opt QUICK;
```

```json
[["sc_mt_home.sc_opt", null]]
```

## 6 · 预期行

```sql
REPAIR TABLE sc_opt;
```

```json
[["sc_mt_home.sc_opt", "repair", "note", "The storage engine for the table doesn't support repair"]]
```

## 7 · 预期行

```sql
OPTIMIZE LOCAL TABLE sc_opt;
```

```json
[["sc_mt_home.sc_opt", "optimize", "note", "Table does not support optimize, doing recreate + analyze instead"], ["sc_mt_home.sc_opt", "optimize", "status", "OK"]]
```

## 8 · 预期行

```sql
CHECK TABLE sc_opt EXTENDED;
```

```json
[["sc_mt_home.sc_opt", "check", "status", "OK"]]
```

## 9 · 预期行

```sql
SELECT id,v,g FROM sc_opt ORDER BY id;
```

```json
[[1, 4, 8], [2, null, null]]
```

## 10 · 预期成功

```sql
INSERT INTO sc_opt(v) VALUES (4);
```

## 11 · 预期行

```sql
SELECT LAST_INSERT_ID();
```

```json
[[4]]
```

## 12 · 预期行

```sql
SELECT id FROM sc_opt FORCE INDEX(ix) WHERE g=8 ORDER BY id;
```

```json
[[1], [4]]
```

## 13 · 预期行

```sql
SELECT id,v,g FROM sc_opt ORDER BY id;
```

```json
[[1, 4, 8], [2, null, null], [4, 4, 8]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_opt;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.7.3.4 optimize-table](https://dev.mysql.com/doc/refman/8.0/en/optimize-table.html)
- [15.7.3.3 checksum-table](https://dev.mysql.com/doc/refman/8.0/en/checksum-table.html)
- [15.7.3.2 check-table](https://dev.mysql.com/doc/refman/8.0/en/check-table.html)
- [15.7.3.5 repair-table](https://dev.mysql.com/doc/refman/8.0/en/repair-table.html)

关联目录项　`15.7-OPTIMIZE-TABLE` · `15.7-CHECKSUM-TABLE` · `15.7-CHECK-TABLE` · `15.7-REPAIR-TABLE` · `15.1-GENERATED-COLUMN` · `15.1-AUTO-INCREMENT`
