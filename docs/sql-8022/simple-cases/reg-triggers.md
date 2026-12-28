# 三类触发器与自增列回读

[补充用例](README.md) · MySQL 8.0.22 · `reg-triggers` · 两轮实测通过

用自增键关联触发器日志。先查 NEW、OLD 与事件顺序，删触发器后再写入，核日志不再变化。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_events(id INT AUTO_INCREMENT PRIMARY KEY,v INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE TABLE sc_audit(seq INT AUTO_INCREMENT PRIMARY KEY,op CHAR(1),pid INT,v INT) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
CREATE TRIGGER sc_i AFTER INSERT ON sc_events FOR EACH ROW INSERT INTO sc_audit(op,pid,v) VALUES ('I',NEW.id,NEW.v);
```

## 4 · 预期成功

```sql
CREATE TRIGGER sc_u AFTER UPDATE ON sc_events FOR EACH ROW INSERT INTO sc_audit(op,pid,v) VALUES ('U',NEW.id,NEW.v);
```

## 5 · 预期成功

```sql
CREATE TRIGGER sc_d AFTER DELETE ON sc_events FOR EACH ROW INSERT INTO sc_audit(op,pid,v) VALUES ('D',OLD.id,OLD.v);
```

## 6 · 预期成功

```sql
INSERT INTO sc_events(v) VALUES (10);
```

## 7 · 预期行

```sql
SELECT LAST_INSERT_ID();
```

```json
[[1]]
```

## 8 · 预期成功

```sql
UPDATE sc_events SET v=v+2 WHERE id=1;
```

## 9 · 预期成功

```sql
DELETE FROM sc_events WHERE id=1;
```

## 10 · 预期行

```sql
SELECT op,pid,v FROM sc_audit ORDER BY seq;
```

```json
[["I", 1, 10], ["U", 1, 12], ["D", 1, 12]]
```

## 11 · 预期成功

```sql
DROP TRIGGER sc_i;
```

## 12 · 预期成功

```sql
DROP TRIGGER sc_u;
```

## 13 · 预期成功

```sql
DROP TRIGGER sc_d;
```

## 14 · 预期行

```sql
SELECT COUNT(*) FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE();
```

```json
[[0]]
```

## 15 · 预期成功

```sql
INSERT INTO sc_events(v) VALUES (5);
```

## 16 · 预期行

```sql
SELECT LAST_INSERT_ID();
```

```json
[[2]]
```

## 17 · 预期成功

```sql
UPDATE sc_events SET v=7 WHERE id=2;
```

## 18 · 预期行

```sql
SELECT * FROM sc_events;
```

```json
[[2, 7]]
```

## 19 · 预期成功

```sql
DELETE FROM sc_events WHERE id=2;
```

## 20 · 预期行

```sql
SELECT op,pid,v FROM sc_audit ORDER BY seq;
```

```json
[["I", 1, 10], ["U", 1, 12], ["D", 1, 12]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_audit;
DROP TABLE sc_events;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.22 create-trigger](https://dev.mysql.com/doc/refman/8.0/en/create-trigger.html)
- [15.1.34 drop-trigger](https://dev.mysql.com/doc/refman/8.0/en/drop-trigger.html)
- [15.1.20 create-table](https://dev.mysql.com/doc/refman/8.0/en/create-table.html)

关联目录项　`15.1-CREATE-TRIGGER` · `15.1-DROP-TRIGGER` · `15.1-AUTO-INCREMENT`
