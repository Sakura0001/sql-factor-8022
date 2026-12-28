# 库默认排序规则切换与新旧表比较

[补充用例](README.md) · MySQL 8.0.22 · `reg-rare-o-database` · 两轮实测通过

在专用库内交替设置不区分大小写与二进制排序规则。错误的字符集组合须保留原默认值。恢复默认值后分别验证列元数据和等值匹配。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。仅对本例独占、可丢弃的空测试库修改默认值。初始库排序规则为 utf8mb4_0900_ai_ci。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
ALTER DATABASE DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
```

## 2 · 预期成功

```sql
CREATE TABLE sc_before(s VARCHAR(8)) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
INSERT INTO sc_before VALUES ('Ab');
```

## 4 · 预期成功

```sql
ALTER DATABASE DEFAULT COLLATE utf8mb4_bin;
```

## 5 · 预期行

```sql
SELECT DEFAULT_COLLATION_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=DATABASE();
```

```json
[["utf8mb4_bin"]]
```

## 6 · 预期错误 1253

```sql
ALTER DATABASE CHARACTER SET latin1 COLLATE utf8mb4_bin;
```

## 7 · 预期行

```sql
SELECT DEFAULT_COLLATION_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=DATABASE();
```

```json
[["utf8mb4_bin"]]
```

## 8 · 预期成功

```sql
CREATE TABLE sc_after(s VARCHAR(8)) ENGINE=InnoDB;
```

## 9 · 预期成功

```sql
INSERT INTO sc_after SELECT s FROM sc_before;
```

## 10 · 预期成功

```sql
ALTER DATABASE DEFAULT COLLATE utf8mb4_0900_ai_ci;
```

## 11 · 预期行

```sql
SELECT DEFAULT_COLLATION_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=DATABASE();
```

```json
[["utf8mb4_0900_ai_ci"]]
```

## 12 · 预期行

```sql
SELECT TABLE_NAME,COLLATION_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND COLUMN_NAME='s' ORDER BY TABLE_NAME;
```

```json
[["sc_after", "utf8mb4_bin"], ["sc_before", "utf8mb4_0900_ai_ci"]]
```

## 13 · 预期行

```sql
SELECT (SELECT COUNT(*) FROM sc_before WHERE s='ab'),(SELECT COUNT(*) FROM sc_after WHERE s='ab');
```

```json
[[1, 0]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE IF EXISTS sc_after;
DROP TABLE IF EXISTS sc_before;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.2 alter-database](https://dev.mysql.com/doc/refman/8.0/en/alter-database.html)
- [15.1.20 create-table](https://dev.mysql.com/doc/refman/8.0/en/create-table.html)

关联目录项　`15.1-ALTER-DATABASE` · `15.1-CREATE-TABLE`
