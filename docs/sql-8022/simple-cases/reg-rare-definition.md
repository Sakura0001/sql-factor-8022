# 外部服务器定义的重名、变更及删除

[补充用例](README.md) · MySQL 8.0.22 · `reg-rare-definition` · 两轮实测通过

只核本地数据字典。重名失败后核原定义，修改库名后核端口保持，删除后再修改。没有远端连接或账号操作。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。仅在全新隔离实例测试定义。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期行

```sql
SELECT Server_name,Db,Port FROM mysql.servers WHERE Server_name='sc_def';
```

```json
[]
```

## 2 · 预期成功

```sql
CREATE SERVER sc_def FOREIGN DATA WRAPPER mysql OPTIONS (HOST '127.0.0.1', DATABASE 'sc_old', PORT 3307);
```

## 3 · 预期错误 1476

```sql
CREATE SERVER sc_def FOREIGN DATA WRAPPER mysql OPTIONS (HOST '127.0.0.1', DATABASE 'sc_old', PORT 3307);
```

## 4 · 预期行

```sql
SELECT Server_name,Db,Port FROM mysql.servers WHERE Server_name='sc_def';
```

```json
[["sc_def", "sc_old", 3307]]
```

## 5 · 预期成功

```sql
ALTER SERVER sc_def OPTIONS (DATABASE 'sc_new');
```

## 6 · 预期行

```sql
SELECT Server_name,Db,Port FROM mysql.servers WHERE Server_name='sc_def';
```

```json
[["sc_def", "sc_new", 3307]]
```

## 7 · 预期成功

```sql
DROP SERVER sc_def;
```

## 8 · 预期错误 1477

```sql
ALTER SERVER sc_def OPTIONS (DATABASE 'sc_old');
```

## 9 · 预期行

```sql
SELECT Server_name,Db,Port FROM mysql.servers WHERE Server_name='sc_def';
```

```json
[]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP SERVER IF EXISTS sc_def;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.18 create-server](https://dev.mysql.com/doc/refman/8.0/en/create-server.html)
- [15.1.8 alter-server](https://dev.mysql.com/doc/refman/8.0/en/alter-server.html)
- [15.1.30 drop-server](https://dev.mysql.com/doc/refman/8.0/en/drop-server.html)

关联目录项　`15.1-CREATE-SERVER` · `15.1-ALTER-SERVER` · `15.1-DROP-SERVER`
