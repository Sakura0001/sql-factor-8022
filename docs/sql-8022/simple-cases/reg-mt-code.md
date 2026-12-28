# 例程代码入口与实际调用分离

[补充用例](README.md) · MySQL 8.0.22 · `reg-mt-code` · 两轮实测通过

非调试构建中对照存在、缺失与不合法代码请求。用 OUT 变量核真实调用。剖析保持关闭，仅核空历史与未知编号。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。本例专用空库固定为 sc_mt_home。表按 DDL 显式选用引擎。使用目标构建的英文诊断。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期行

```sql
SELECT @@session.profiling;
```

```json
[[0]]
```

## 2 · 预期行

```sql
SHOW PROFILES;
```

```json
[]
```

## 3 · 预期行

```sql
SHOW PROFILE FOR QUERY 999;
```

```json
[]
```

## 4 · 预期成功

```sql
CREATE FUNCTION sc_mf(n INT) RETURNS INT DETERMINISTIC NO SQL RETURN n+1;
```

## 5 · 预期成功

```sql
CREATE PROCEDURE sc_mp(OUT n INT) SET n=sc_mf(7);
```

## 6 · 预期错误 1289

```sql
SHOW FUNCTION CODE sc_mf;
```

## 7 · 预期错误 1289

```sql
SHOW PROCEDURE CODE sc_mp;
```

## 8 · 预期错误 1064

```sql
SHOW PROCEDURE CODE sc_mp LIKE 'x';
```

## 9 · 预期成功

```sql
CALL sc_mp(@mt);
```

## 10 · 预期行

```sql
SELECT @mt,sc_mf(-2);
```

```json
[[8, -1]]
```

## 11 · 预期成功

```sql
DROP PROCEDURE sc_mp;
```

## 12 · 预期成功

```sql
DROP FUNCTION sc_mf;
```

## 13 · 预期错误 1289

```sql
SHOW PROCEDURE CODE sc_mp;
```

## 14 · 预期错误 1289

```sql
SHOW FUNCTION CODE sc_mf;
```

## 15 · 预期错误 1305

```sql
CALL sc_mp(@mt);
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP PROCEDURE IF EXISTS sc_mp;
DROP FUNCTION IF EXISTS sc_mf;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.7.7.19 show-function-code](https://dev.mysql.com/doc/refman/8.0/en/show-function-code.html)
- [15.7.7.27 show-procedure-code](https://dev.mysql.com/doc/refman/8.0/en/show-procedure-code.html)
- [15.7.7.30 show-profile](https://dev.mysql.com/doc/refman/8.0/en/show-profile.html)
- [15.7.7.31 show-profiles](https://dev.mysql.com/doc/refman/8.0/en/show-profiles.html)
- [15.2.1 call](https://dev.mysql.com/doc/refman/8.0/en/call.html)

关联目录项　`15.7-SHOW-FUNCTION-CODE` · `15.7-SHOW-PROCEDURE-CODE` · `15.2-CALL` · `15.7-SHOW-PROFILE` · `15.7-SHOW-PROFILES`
