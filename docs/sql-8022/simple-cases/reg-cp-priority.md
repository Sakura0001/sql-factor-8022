# 异常就近匹配、同层优先级与多条件处理器

[补充用例](README.md) · MySQL 8.0.22 · `reg-cp-priority` · 两轮实测通过

同一重复键在内层由宽泛 EXIT 捕获，退出后同层错误号处理器优先于 SQLSTATE。随后由一个 CONTINUE 处理器分别处理警告与未找到。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。每个例程定义按一条完整语句发送，保留体内分号。会话变量仅用于本例的路径记录。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_key(id INT PRIMARY KEY) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_key VALUES (1);
```

## 3 · 预期成功

```sql
CREATE PROCEDURE sc_priority(OUT s VARCHAR(32))
BEGIN
 DECLARE CONTINUE HANDLER FOR 1062 SET s=CONCAT(s,'E');
 DECLARE CONTINUE HANDLER FOR SQLSTATE '23000' SET s=CONCAT(s,'S');
 SET s='';
 BEGIN
   DECLARE EXIT HANDLER FOR SQLEXCEPTION SET s=CONCAT(s,'X');
   INSERT INTO sc_key VALUES (1);
   SET s=CONCAT(s,'!');
 END;
 INSERT INTO sc_key VALUES (1);
 BEGIN
   DECLARE CONTINUE HANDLER FOR SQLWARNING,NOT FOUND SET s=CONCAT(s,'W');
   SIGNAL SQLSTATE '01000';
   SIGNAL SQLSTATE '02000';
 END;
 SET s=CONCAT(s,'.');
END;
```

## 4 · 预期成功

```sql
CALL sc_priority(@s);
```

## 5 · 预期行

```sql
SELECT @s;
```

```json
[["XEWW."]]
```

## 6 · 预期行

```sql
SELECT id FROM sc_key;
```

```json
[[1]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP PROCEDURE sc_priority;
DROP TABLE sc_key;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.6.7.2 declare-handler](https://dev.mysql.com/doc/refman/8.0/en/declare-handler.html)
- [15.6.7.5 signal](https://dev.mysql.com/doc/refman/8.0/en/signal.html)
- [15.6.1 begin-end](https://dev.mysql.com/doc/refman/8.0/en/begin-end.html)

关联目录项　`15.6-DECLARE-HANDLER` · `15.6-SIGNAL` · `15.6-BEGIN-END`
