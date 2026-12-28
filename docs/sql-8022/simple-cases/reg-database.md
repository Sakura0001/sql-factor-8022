# 建库、切换、条件创建与条件删除

[补充用例](README.md) · MySQL 8.0.22 · `reg-database` · 两轮实测通过

用两个独立库确认 USE 生效。核对重建警告、删除后库名消失以及缺失对象的条件删除。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。仅在本例独占的一次性实例运行，初始测试库为 sc_case_home，sc_case_aux 必须不存在。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='sc_case_aux';
```

```json
[[0]]
```

## 2 · 预期成功

```sql
CREATE DATABASE sc_case_aux;
```

## 3 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='sc_case_aux';
```

```json
[[1]]
```

## 4 · 预期错误 1007

```sql
CREATE DATABASE sc_case_aux;
```

## 5 · 预期成功

```sql
CREATE DATABASE IF NOT EXISTS sc_case_aux;
```

## 6 · 预期行

```sql
SHOW WARNINGS;
```

```json
[["Note", 1007, "Can't create database 'sc_case_aux'; database exists"]]
```

## 7 · 预期成功

```sql
USE sc_case_aux;
```

## 8 · 预期行

```sql
SELECT DATABASE();
```

```json
[["sc_case_aux"]]
```

## 9 · 预期成功

```sql
USE sc_case_home;
```

## 10 · 预期行

```sql
SELECT DATABASE();
```

```json
[["sc_case_home"]]
```

## 11 · 预期成功

```sql
DROP DATABASE sc_case_aux;
```

## 12 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='sc_case_aux';
```

```json
[[0]]
```

## 13 · 预期成功

```sql
DROP DATABASE IF EXISTS sc_case_aux;
```

## 14 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='sc_case_aux';
```

```json
[[0]]
```

## 15 · 预期成功

```sql
CREATE DATABASE IF NOT EXISTS sc_case_aux;
```

## 16 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='sc_case_aux';
```

```json
[[1]]
```

## 17 · 预期成功

```sql
DROP DATABASE IF EXISTS sc_case_aux;
```

## 18 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='sc_case_aux';
```

```json
[[0]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP DATABASE IF EXISTS sc_case_aux;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.12 create-database](https://dev.mysql.com/doc/refman/8.0/en/create-database.html)
- [15.8.4 use](https://dev.mysql.com/doc/refman/8.0/en/use.html)
- [15.1.24 drop-database](https://dev.mysql.com/doc/refman/8.0/en/drop-database.html)

关联目录项　`15.1-CREATE-DATABASE` · `15.1-DROP-DATABASE` · `15.8-USE`
