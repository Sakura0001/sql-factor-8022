# 存储过程特征修改与函数调用

[补充用例](README.md) · MySQL 8.0.22 · `reg-routines` · 两轮实测通过

存储过程只改注释，前后用不同输入核 OUT 参数。函数核负数与 NULL。删除后分别核调用错误和元数据。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE PROCEDURE sc_p(IN v INT,OUT w INT) COMMENT 'first' SET w=v+1;
```

## 2 · 预期成功

```sql
CALL sc_p(5,@w);
```

## 3 · 预期行

```sql
SELECT @w;
```

```json
[[6]]
```

## 4 · 预期行

```sql
SELECT ROUTINE_TYPE,ROUTINE_NAME,ROUTINE_COMMENT FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=DATABASE() ORDER BY ROUTINE_NAME;
```

```json
[["PROCEDURE", "sc_p", "first"]]
```

## 5 · 预期成功

```sql
ALTER PROCEDURE sc_p COMMENT 'second';
```

## 6 · 预期成功

```sql
CALL sc_p(-3,@w);
```

## 7 · 预期行

```sql
SELECT @w;
```

```json
[[-2]]
```

## 8 · 预期成功

```sql
CREATE FUNCTION sc_f(x INT) RETURNS INT DETERMINISTIC NO SQL RETURN x*2;
```

## 9 · 预期行

```sql
SELECT sc_f(-2),sc_f(NULL);
```

```json
[[-4, null]]
```

## 10 · 预期行

```sql
SELECT ROUTINE_TYPE,ROUTINE_NAME,ROUTINE_COMMENT FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=DATABASE() ORDER BY ROUTINE_NAME;
```

```json
[["FUNCTION", "sc_f", ""], ["PROCEDURE", "sc_p", "second"]]
```

## 11 · 预期成功

```sql
DROP FUNCTION sc_f;
```

## 12 · 预期错误 1305

```sql
SELECT sc_f(2);
```

## 13 · 预期成功

```sql
DROP PROCEDURE sc_p;
```

## 14 · 预期错误 1305

```sql
CALL sc_p(3,@w);
```

## 15 · 预期行

```sql
SELECT ROUTINE_TYPE,ROUTINE_NAME,ROUTINE_COMMENT FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=DATABASE() ORDER BY ROUTINE_NAME;
```

```json
[]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP FUNCTION IF EXISTS sc_f;
DROP PROCEDURE IF EXISTS sc_p;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.17 create-procedure](https://dev.mysql.com/doc/refman/8.0/en/create-procedure.html)
- [15.1.7 alter-procedure](https://dev.mysql.com/doc/refman/8.0/en/alter-procedure.html)
- [15.1.29 drop-procedure](https://dev.mysql.com/doc/refman/8.0/en/drop-procedure.html)
- [15.2.1 call](https://dev.mysql.com/doc/refman/8.0/en/call.html)

关联目录项　`15.1-CREATE-PROCEDURE` · `15.1-ALTER-PROCEDURE` · `15.1-DROP-PROCEDURE` · `15.2-CALL` · `15.1-CREATE-FUNCTION-STORED` · `15.1-DROP-FUNCTION-STORED`
