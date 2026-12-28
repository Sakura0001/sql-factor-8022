# CASE 与 IF 抛错、嵌套诊断和保存点回滚

[补充用例](README.md) · MySQL 8.0.22 · `reg-cp-stacked` · 两轮实测通过

在事务中嵌套捕获两个不同错误。内层先写表再取 STACKED，改写消息后外层核原编号、状态及新消息。局部回滚保留调用前的写入，正常路径继续，最后全事务回滚。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。每个例程定义按一条完整语句发送，保留体内分号。会话变量仅用于本例的路径记录。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_rows(id INT PRIMARY KEY) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE PROCEDURE sc_tx(IN v INT)
BEGIN
 DECLARE bad CONDITION FOR SQLSTATE '45000';
 DECLARE EXIT HANDLER FOR bad
 BEGIN
   GET STACKED DIAGNOSTICS CONDITION 1 @state_out=RETURNED_SQLSTATE,@err_out=MYSQL_ERRNO,@msg_out=MESSAGE_TEXT;
   ROLLBACK TO SAVEPOINT before_sc;
   SET @path=CONCAT(@path,'X');
 END;
 SET @path='';
 SAVEPOINT before_sc;
 INSERT INTO sc_rows VALUES (10);
 BEGIN
   DECLARE EXIT HANDLER FOR bad
   BEGIN
     INSERT INTO sc_rows VALUES (20);
     GET STACKED DIAGNOSTICS CONDITION 1 @err_in=MYSQL_ERRNO,@msg_in=MESSAGE_TEXT;
     SET @path=CONCAT(@path,'I');
     RESIGNAL SET MESSAGE_TEXT='outer';
   END;
   CASE
     WHEN v IS NULL THEN SIGNAL bad SET MYSQL_ERRNO=30001,MESSAGE_TEXT='null';
     WHEN v<0 THEN
       IF v=-1 THEN SIGNAL bad SET MYSQL_ERRNO=30002,MESSAGE_TEXT='minus'; END IF;
     ELSE SET @path='ok';
   END CASE;
   INSERT INTO sc_rows VALUES (30);
 END;
 SET @path=CONCAT(@path,'Y');
END;
```

## 3 · 预期成功

```sql
START TRANSACTION;
```

## 4 · 预期成功

```sql
INSERT INTO sc_rows VALUES (1);
```

## 5 · 预期成功

```sql
SET @err_in=NULL,@msg_in=NULL,@state_out=NULL,@err_out=NULL,@msg_out=NULL;
```

## 6 · 预期成功

```sql
CALL sc_tx(NULL);
```

## 7 · 预期行

```sql
SELECT @path,@err_in,@msg_in,@state_out,@err_out,@msg_out;
```

```json
[["IX", 30001, "null", "45000", 30001, "outer"]]
```

## 8 · 预期行

```sql
SELECT id FROM sc_rows ORDER BY id;
```

```json
[[1]]
```

## 9 · 预期成功

```sql
SET @err_in=NULL,@msg_in=NULL,@state_out=NULL,@err_out=NULL,@msg_out=NULL;
```

## 10 · 预期成功

```sql
CALL sc_tx(-1);
```

## 11 · 预期行

```sql
SELECT @path,@err_in,@msg_in,@state_out,@err_out,@msg_out;
```

```json
[["IX", 30002, "minus", "45000", 30002, "outer"]]
```

## 12 · 预期行

```sql
SELECT id FROM sc_rows ORDER BY id;
```

```json
[[1]]
```

## 13 · 预期成功

```sql
CALL sc_tx(5);
```

## 14 · 预期行

```sql
SELECT @path;
```

```json
[["okY"]]
```

## 15 · 预期行

```sql
SELECT id FROM sc_rows ORDER BY id;
```

```json
[[1], [10], [30]]
```

## 16 · 预期成功

```sql
ROLLBACK;
```

## 17 · 预期行

```sql
SELECT id FROM sc_rows ORDER BY id;
```

```json
[]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP PROCEDURE sc_tx;
DROP TABLE sc_rows;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.6.7.3 get-diagnostics](https://dev.mysql.com/doc/refman/8.0/en/get-diagnostics.html)
- [15.6.7.4 resignal](https://dev.mysql.com/doc/refman/8.0/en/resignal.html)
- [15.6.7.5 signal](https://dev.mysql.com/doc/refman/8.0/en/signal.html)
- [15.6.7.1 declare-condition](https://dev.mysql.com/doc/refman/8.0/en/declare-condition.html)
- [15.6.7.2 declare-handler](https://dev.mysql.com/doc/refman/8.0/en/declare-handler.html)
- [15.6.5.1 case](https://dev.mysql.com/doc/refman/8.0/en/case.html)
- [15.6.5.2 if](https://dev.mysql.com/doc/refman/8.0/en/if.html)
- [15.6.1 begin-end](https://dev.mysql.com/doc/refman/8.0/en/begin-end.html)

关联目录项　`15.6-GET-DIAGNOSTICS` · `15.6-RESIGNAL` · `15.6-SIGNAL` · `15.6-DECLARE-CONDITION` · `15.6-DECLARE-HANDLER` · `15.6-CASE` · `15.6-IF` · `15.6-BEGIN-END`
