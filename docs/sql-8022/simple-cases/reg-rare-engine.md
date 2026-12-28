# 日志文件组引擎前提与实例语法边界

[补充用例](README.md) · MySQL 8.0.22 · `reg-rare-engine` · 两轮实测通过

对照省略引擎与显式缺失引擎。仅检查拒绝路径和无文件组记录，另核目标版本无法解析的实例选项。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。仅在锁定的 8.0.22 无 NDB 发行版中测试。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.ENGINES WHERE ENGINE IN ('NDBCLUSTER','NDB');
```

```json
[[0]]
```

## 2 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.FILES WHERE LOGFILE_GROUP_NAME='sc_lg';
```

```json
[[0]]
```

## 3 · 预期错误 3658

```sql
CREATE LOGFILE GROUP sc_lg ADD UNDOFILE 'sc_g.dat' INITIAL_SIZE=1M;
```

## 4 · 预期错误 1286

```sql
CREATE LOGFILE GROUP sc_lg ADD UNDOFILE 'sc_g.dat' INITIAL_SIZE=1M ENGINE=NDBCLUSTER;
```

## 5 · 预期错误 1286

```sql
ALTER LOGFILE GROUP sc_lg ADD UNDOFILE 'sc_g2.dat' INITIAL_SIZE=1048575 ENGINE=NDBCLUSTER;
```

## 6 · 预期错误 1286

```sql
DROP LOGFILE GROUP sc_lg ENGINE=NDBCLUSTER;
```

## 7 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.FILES WHERE LOGFILE_GROUP_NAME='sc_lg';
```

```json
[[0]]
```

## 8 · 预期错误 1064

```sql
ALTER INSTANCE RELOAD KEYRING;
```

## 9 · 预期行

```sql
SELECT VERSION();
```

```json
[["8.0.22"]]
```

## 清理

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.16 create-logfile-group](https://dev.mysql.com/doc/refman/8.0/en/create-logfile-group.html)
- [15.1.6 alter-logfile-group](https://dev.mysql.com/doc/refman/8.0/en/alter-logfile-group.html)
- [15.1.28 drop-logfile-group](https://dev.mysql.com/doc/refman/8.0/en/drop-logfile-group.html)
- [15.1.5 alter-instance](https://dev.mysql.com/doc/refman/8.0/en/alter-instance.html)

关联目录项　`15.1-CREATE-LOGFILE-GROUP` · `15.1-ALTER-LOGFILE-GROUP` · `15.1-DROP-LOGFILE-GROUP` · `15.1-ALTER-INSTANCE`
