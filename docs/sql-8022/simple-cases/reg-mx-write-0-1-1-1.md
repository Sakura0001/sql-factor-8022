# 唯一键 ODKU · utf8mb4_0900_ai_ci · VIRTUAL · 尾空格

[补充用例](README.md) · MySQL 8.0.22 · `reg-mx-write-0-1-1-1` · 两轮实测通过

唯一键种子为大写 A。本格预期新增。核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_w(id INT PRIMARY KEY,k VARCHAR(4) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci UNIQUE,n INT, g INT AS (n*2) VIRTUAL, KEY ig(g)) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE TABLE sc_trace(seq INT AUTO_INCREMENT PRIMARY KEY,op CHAR(1),item INT) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
INSERT INTO sc_w(id,k,n) VALUES (1,'A',3);
```

## 4 · 预期成功

```sql
CREATE TRIGGER sc_INSERT AFTER INSERT ON sc_w FOR EACH ROW INSERT INTO sc_trace(op,item) VALUES ('I',NEW.id);
```

## 5 · 预期成功

```sql
CREATE TRIGGER sc_UPDATE AFTER UPDATE ON sc_w FOR EACH ROW INSERT INTO sc_trace(op,item) VALUES ('U',NEW.id);
```

## 6 · 预期成功

```sql
CREATE TRIGGER sc_DELETE AFTER DELETE ON sc_w FOR EACH ROW INSERT INTO sc_trace(op,item) VALUES ('D',OLD.id);
```

## 7 · 预期成功

```sql
START TRANSACTION;
```

## 8 · 预期成功

```sql
SAVEPOINT before_change;
```

## 9 · 预期成功 · 影响 1 行 · 警告码 []

```sql
INSERT INTO sc_w(id,k,n) VALUES(2,'A ',7) ON DUPLICATE KEY UPDATE n=n+7;
```

## 10 · 预期行

```sql
SELECT id,HEX(k),n,g FROM sc_w ORDER BY id;
```

```json
[[1, "41", 3, 6], [2, "4120", 7, 14]]
```

## 11 · 预期行

```sql
SELECT op,item FROM sc_trace ORDER BY seq;
```

```json
[["I", 2]]
```

## 12 · 预期行

```sql
SELECT id FROM sc_w FORCE INDEX (ig) WHERE g IN (14,20) ORDER BY id;
```

```json
[[2]]
```

## 13 · 预期成功

```sql
ROLLBACK TO before_change;
```

## 14 · 预期行

```sql
SELECT id,HEX(k),n,g FROM sc_w ORDER BY id;
```

```json
[[1, "41", 3, 6]]
```

## 15 · 预期行

```sql
SELECT op,item FROM sc_trace ORDER BY seq;
```

```json
[]
```

## 16 · 预期行

```sql
SELECT id FROM sc_w FORCE INDEX (ig) WHERE g IN (14,20);
```

```json
[]
```

## 17 · 预期成功

```sql
COMMIT;
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_w;
DROP TABLE sc_trace;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.7 insert](https://dev.mysql.com/doc/refman/8.0/en/insert.html)
- [15.2.12 replace](https://dev.mysql.com/doc/refman/8.0/en/replace.html)
- [15.1.22 create-trigger](https://dev.mysql.com/doc/refman/8.0/en/create-trigger.html)
- [15.3.4 savepoint](https://dev.mysql.com/doc/refman/8.0/en/savepoint.html)

关联目录项　`15.2-INSERT-ON-DUPLICATE-KEY-UPDATE` · `15.1-GENERATED-COLUMN` · `15.1-CREATE-TRIGGER` · `15.3-ROLLBACK-TO-SAVEPOINT`
