# 触发器改写异常与多行写入回滚

[补充用例](README.md) · MySQL 8.0.22 · `reg-cp-trigger` · 两轮实测通过

触发器先改第一行，再拒绝第二行。核外层错误号、原始原因、多行语句整体撤销和事务内既有行。重试后 COMMIT，核被改写的列值。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。每个例程定义按一条完整语句发送，保留体内分号。会话变量仅用于本例的路径记录。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_guarded(id INT PRIMARY KEY,v INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE TRIGGER sc_guard BEFORE INSERT ON sc_guarded FOR EACH ROW
BEGIN
 DECLARE bad CONDITION FOR SQLSTATE '45000';
 DECLARE EXIT HANDLER FOR bad
 BEGIN
   GET STACKED DIAGNOSTICS CONDITION 1 @reason=MESSAGE_TEXT;
   RESIGNAL SET MYSQL_ERRNO=30004,MESSAGE_TEXT='rejected';
 END;
 CASE WHEN NEW.v<0 THEN SIGNAL bad SET MESSAGE_TEXT='negative';
 ELSE SET NEW.v=NEW.v+1;
 END CASE;
END;
```

## 3 · 预期成功

```sql
START TRANSACTION;
```

## 4 · 预期成功

```sql
SET @reason=NULL;
```

## 5 · 预期成功

```sql
INSERT INTO sc_guarded VALUES (1,10);
```

## 6 · 预期错误 30004

```sql
INSERT INTO sc_guarded VALUES (2,20),(3,-1);
```

## 7 · 预期行

```sql
SELECT @reason;
```

```json
[["negative"]]
```

## 8 · 预期行

```sql
SELECT * FROM sc_guarded ORDER BY id;
```

```json
[[1, 11]]
```

## 9 · 预期成功

```sql
INSERT INTO sc_guarded VALUES (2,20),(3,30);
```

## 10 · 预期成功

```sql
COMMIT;
```

## 11 · 预期行

```sql
SELECT * FROM sc_guarded ORDER BY id;
```

```json
[[1, 11], [2, 21], [3, 31]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TRIGGER sc_guard;
DROP TABLE sc_guarded;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.6.7.4 resignal](https://dev.mysql.com/doc/refman/8.0/en/resignal.html)
- [15.6.7.5 signal](https://dev.mysql.com/doc/refman/8.0/en/signal.html)
- [15.6.5.1 case](https://dev.mysql.com/doc/refman/8.0/en/case.html)
- [15.6.7.2 declare-handler](https://dev.mysql.com/doc/refman/8.0/en/declare-handler.html)
- [15.6.7.1 declare-condition](https://dev.mysql.com/doc/refman/8.0/en/declare-condition.html)
- [15.6.7.3 get-diagnostics](https://dev.mysql.com/doc/refman/8.0/en/get-diagnostics.html)

关联目录项　`15.6-RESIGNAL` · `15.6-SIGNAL` · `15.6-CASE` · `15.6-DECLARE-HANDLER` · `15.6-DECLARE-CONDITION` · `15.6-GET-DIAGNOSTICS`
