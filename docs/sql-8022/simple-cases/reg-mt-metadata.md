# USE 失败、通配列过滤与元数据一致性

[补充用例](README.md) · MySQL 8.0.22 · `reg-mt-metadata` · 两轮实测通过

切换不存在的库后检查当前库与原表解析。比较列名通配、WHERE 和精确名，改名后检查旧列空集与不存在表错误。HELP 只核无匹配和缺参。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。本例专用空库固定为 sc_mt_home。表按 DDL 显式选用引擎。使用目标构建的英文诊断。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_meta(id INT PRIMARY KEY,v1 INT,v2 INT) ENGINE=InnoDB;
```

## 2 · 预期错误 1049

```sql
USE sc_mt_absent;
```

## 3 · 预期行

```sql
SELECT DATABASE(),SCHEMA();
```

```json
[["sc_mt_home", "sc_mt_home"]]
```

## 4 · 预期行

```sql
DESCRIBE sc_meta;
```

```json
[["id", "int", "NO", "PRI", null, ""], ["v1", "int", "YES", "", null, ""], ["v2", "int", "YES", "", null, ""]]
```

## 5 · 预期行

```sql
DESC sc_meta 'v_';
```

```json
[["v1", "int", "YES", "", null, ""], ["v2", "int", "YES", "", null, ""]]
```

## 6 · 预期行

```sql
SHOW COLUMNS FROM sc_meta WHERE Field LIKE 'v_';
```

```json
[["v1", "int", "YES", "", null, ""], ["v2", "int", "YES", "", null, ""]]
```

## 7 · 预期错误 1064

```sql
SHOW COLUMNS FROM sc_meta LIKE 'v%' WHERE Field='v1';
```

## 8 · 预期成功

```sql
ALTER TABLE sc_meta RENAME COLUMN v1 TO score;
```

## 9 · 预期行

```sql
DESCRIBE sc_meta v1;
```

```json
[]
```

## 10 · 预期行

```sql
SHOW COLUMNS FROM sc_meta LIKE 'v_';
```

```json
[["v2", "int", "YES", "", null, ""]]
```

## 11 · 预期行

```sql
DESC sc_meta score;
```

```json
[["score", "int", "YES", "", null, ""]]
```

## 12 · 预期错误 1146

```sql
DESCRIBE sc_absent;
```

## 13 · 预期行

```sql
HELP 'scmtunmatchedtopic';
```

```json
[]
```

## 14 · 预期错误 1064

```sql
HELP;
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_meta;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.8.4 use](https://dev.mysql.com/doc/refman/8.0/en/use.html)
- [15.8.1 describe](https://dev.mysql.com/doc/refman/8.0/en/describe.html)
- [15.7.7.5 show-columns](https://dev.mysql.com/doc/refman/8.0/en/show-columns.html)
- [15.8.3 help](https://dev.mysql.com/doc/refman/8.0/en/help.html)

关联目录项　`15.8-USE` · `15.8-DESCRIBE` · `15.7-SHOW` · `15.8-HELP`
