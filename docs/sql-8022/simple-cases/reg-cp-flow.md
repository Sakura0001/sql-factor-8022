# 嵌套同名变量与三种循环的边界

[补充用例](README.md) · MySQL 8.0.22 · `reg-cp-flow` · 两轮实测通过

函数内循环跳过第二轮，第三轮只退出内块。内变量 9 遮蔽外变量后应恢复。REPEAT 首轮 ITERATE 跳过 UNTIL，故 n 为零仍执行两轮。LOOP 最多五轮，WHILE 与 REPEAT 最多四轮。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。每个例程定义按一条完整语句发送，保留体内分号。会话变量仅用于本例的路径记录。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE FUNCTION sc_path(n INT) RETURNS VARCHAR(32) DETERMINISTIC NO SQL
BEGIN
 DECLARE i INT DEFAULT 0;
 DECLARE j INT DEFAULT 0;
 DECLARE k INT DEFAULT 0;
 DECLARE s VARCHAR(32) DEFAULT '';
 IF n IS NULL THEN RETURN NULL; END IF;
 outer_lp: LOOP
   SET i=i+1;
   IF i>n OR i>4 THEN LEAVE outer_lp; END IF;
   IF i=2 THEN ITERATE outer_lp; END IF;
   inner_block: BEGIN
     DECLARE v INT DEFAULT i*10;
     BEGIN DECLARE v INT DEFAULT 9; SET s=CONCAT(s,v); END;
     IF i=3 THEN LEAVE inner_block; END IF;
     SET s=CONCAT(s,v);
   END inner_block;
 END LOOP outer_lp;
 WHILE j<n AND j<4 DO SET j=j+1; END WHILE;
 rp: REPEAT
   SET k=k+1;
   IF k=1 THEN ITERATE rp; END IF;
 UNTIL k>=n OR k>=4 END REPEAT rp;
 RETURN CONCAT(s,'/',j,'/',k);
END;
```

## 2 · 预期行

```sql
SELECT sc_path(NULL),sc_path(-1),sc_path(0),sc_path(1);
```

```json
[[null, "/0/2", "/0/2", "910/1/2"]]
```

## 3 · 预期行

```sql
SELECT sc_path(2),sc_path(3),sc_path(4),sc_path(999);
```

```json
[["910/2/2", "9109/3/3", "9109940/4/4", "9109940/4/4"]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP FUNCTION sc_path;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.6.5.5 loop](https://dev.mysql.com/doc/refman/8.0/en/loop.html)
- [15.6.2 statement-labels](https://dev.mysql.com/doc/refman/8.0/en/statement-labels.html)
- [15.6.5.3 iterate](https://dev.mysql.com/doc/refman/8.0/en/iterate.html)
- [15.6.5.4 leave](https://dev.mysql.com/doc/refman/8.0/en/leave.html)
- [15.6.1 begin-end](https://dev.mysql.com/doc/refman/8.0/en/begin-end.html)
- [15.6.4.1 declare-local-variable](https://dev.mysql.com/doc/refman/8.0/en/declare-local-variable.html)
- [15.6.5.2 if](https://dev.mysql.com/doc/refman/8.0/en/if.html)
- [15.6.5.8 while](https://dev.mysql.com/doc/refman/8.0/en/while.html)
- [15.6.5.6 repeat](https://dev.mysql.com/doc/refman/8.0/en/repeat.html)
- [15.6.5.7 return](https://dev.mysql.com/doc/refman/8.0/en/return.html)

关联目录项　`15.6-LOOP` · `15.6-LABELS` · `15.6-ITERATE` · `15.6-LEAVE` · `15.6-BEGIN-END` · `15.6-DECLARE-VARIABLE` · `15.6-IF` · `15.6-WHILE` · `15.6-REPEAT` · `15.6-RETURN`
