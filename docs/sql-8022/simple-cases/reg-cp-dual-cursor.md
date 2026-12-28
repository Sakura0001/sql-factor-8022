# 双游标先后耗尽与处理器内重开

[补充用例](README.md) · MySQL 8.0.22 · `reg-cp-dual-cursor` · 两轮实测通过

两游标分别由局部 NOT FOUND 标记控制。先发 02000，再交错提取，短侧以短横线填充。显式异常处理器关闭并重开首游标，斜线后核首值。每次最多五轮。表清空后再调用。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。每个例程定义按一条完整语句发送，保留体内分号。会话变量仅用于本例的路径记录。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_q(id INT PRIMARY KEY,k INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_q VALUES (1,1),(2,2),(3,1),(5,1);
```

## 3 · 预期成功

```sql
CREATE PROCEDURE sc_scan(OUT trace VARCHAR(100))
BEGIN
 DECLARE x INT;
 DECLARE y INT;
 DECLARE i INT DEFAULT 0;
 DECLARE dx,dy INT DEFAULT 0;
 DECLARE a CURSOR FOR SELECT id FROM sc_q WHERE k=1 ORDER BY id;
 DECLARE b CURSOR FOR SELECT id FROM sc_q WHERE k=2 ORDER BY id;
 SET trace='';
 OPEN a;
 OPEN b;
 BEGIN
   DECLARE CONTINUE HANDLER FOR NOT FOUND SET trace=CONCAT(trace,'N');
   SIGNAL SQLSTATE '02000';
 END;
 pairs: WHILE i<5 DO
   SET i=i+1;
   BEGIN
     DECLARE CONTINUE HANDLER FOR NOT FOUND SET dx=1;
     IF dx=0 THEN FETCH a INTO x; END IF;
   END;
   BEGIN
     DECLARE CONTINUE HANDLER FOR NOT FOUND SET dy=1;
     IF dy=0 THEN FETCH b INTO y; END IF;
   END;
   IF dx AND dy THEN LEAVE pairs; END IF;
   SET trace=CONCAT(trace,IF(dx,'-',x),IF(dy,'-',y));
 END WHILE pairs;
 CLOSE b;
 BEGIN
   DECLARE CONTINUE HANDLER FOR SQLSTATE '45000'
   BEGIN
     CLOSE a;
     OPEN a;
   END;
   SIGNAL SQLSTATE '45000';
 END;
 BEGIN
   DECLARE CONTINUE HANDLER FOR NOT FOUND SET x=-1;
   FETCH a INTO x;
 END;
 SET trace=CONCAT(trace,'/',x);
 CLOSE a;
END;
```

## 4 · 预期成功

```sql
CALL sc_scan(@t);
```

## 5 · 预期行

```sql
SELECT @t;
```

```json
[["N123-5-/1"]]
```

## 6 · 预期成功

```sql
UPDATE sc_q SET k=3-k;
```

## 7 · 预期成功

```sql
CALL sc_scan(@t);
```

## 8 · 预期行

```sql
SELECT @t;
```

```json
[["N21-3-5/2"]]
```

## 9 · 预期成功

```sql
DELETE FROM sc_q;
```

## 10 · 预期成功

```sql
CALL sc_scan(@t);
```

## 11 · 预期行

```sql
SELECT @t;
```

```json
[["N/-1"]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP PROCEDURE sc_scan;
DROP TABLE sc_q;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.6.6.3 fetch](https://dev.mysql.com/doc/refman/8.0/en/fetch.html)
- [15.6.6.2 declare-cursor](https://dev.mysql.com/doc/refman/8.0/en/declare-cursor.html)
- [15.6.6.4 open](https://dev.mysql.com/doc/refman/8.0/en/open.html)
- [15.6.6.1 close](https://dev.mysql.com/doc/refman/8.0/en/close.html)
- [15.6.7.2 declare-handler](https://dev.mysql.com/doc/refman/8.0/en/declare-handler.html)
- [15.6.5.8 while](https://dev.mysql.com/doc/refman/8.0/en/while.html)
- [15.6.5.4 leave](https://dev.mysql.com/doc/refman/8.0/en/leave.html)
- [15.6.7.5 signal](https://dev.mysql.com/doc/refman/8.0/en/signal.html)

关联目录项　`15.6-FETCH` · `15.6-DECLARE-CURSOR` · `15.6-OPEN` · `15.6-CLOSE` · `15.6-DECLARE-HANDLER` · `15.6-WHILE` · `15.6-LEAVE` · `15.6-SIGNAL`
