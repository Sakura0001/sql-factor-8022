# 全文检索与普通谓词的事务可见性

[补充用例](README.md) · MySQL 8.0.22 · `reg-sp-visible` · 两轮实测通过

A 写入后能由普通谓词读到本事务新行，全文检索在提交前不命中。B 对照未提交、回滚与提交后结果。两轮复用同一主键，先回滚再提交，检查无残留和最终索引可见性。

## 初态与执行约定

会话 A 和 B 独占同一空测试库，自动提交，按会话标签串行执行。异常时回滚两侧后由 A 清理。内置全文解析器，英文种子词均在有效词长内且不在停用词表，使用 utf8mb4。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 会话 A · 预期成功

```sql
CREATE TABLE sc_pending(id INT PRIMARY KEY,body TEXT,FULLTEXT INDEX ix(body)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

## 2 · 会话 A · 预期成功

```sql
INSERT INTO sc_pending VALUES (1,'cypress'),(2,'maple');
```

## 3 · 会话 A · 预期行

```sql
SELECT id FROM sc_pending WHERE MATCH(body) AGAINST('+orchard' IN BOOLEAN MODE) ORDER BY id;
```

```json
[]
```

## 4 · 会话 A · 预期成功

```sql
START TRANSACTION;
```

## 5 · 会话 A · 预期成功

```sql
INSERT INTO sc_pending VALUES (3,'orchard');
```

## 6 · 会话 A · 预期行

```sql
SELECT id FROM sc_pending WHERE body='orchard' ORDER BY id;
```

```json
[[3]]
```

## 7 · 会话 A · 预期行

```sql
SELECT id FROM sc_pending WHERE MATCH(body) AGAINST('+orchard' IN BOOLEAN MODE) ORDER BY id;
```

```json
[]
```

## 8 · 会话 B · 预期行

```sql
SELECT id FROM sc_pending WHERE body='orchard' ORDER BY id;
```

```json
[]
```

## 9 · 会话 B · 预期行

```sql
SELECT id FROM sc_pending WHERE MATCH(body) AGAINST('+orchard' IN BOOLEAN MODE) ORDER BY id;
```

```json
[]
```

## 10 · 会话 A · 预期成功

```sql
ROLLBACK;
```

## 11 · 会话 A · 预期行

```sql
SELECT id FROM sc_pending WHERE body='orchard' ORDER BY id;
```

```json
[]
```

## 12 · 会话 A · 预期行

```sql
SELECT id FROM sc_pending WHERE MATCH(body) AGAINST('+orchard' IN BOOLEAN MODE) ORDER BY id;
```

```json
[]
```

## 13 · 会话 B · 预期行

```sql
SELECT id FROM sc_pending WHERE body='orchard' ORDER BY id;
```

```json
[]
```

## 14 · 会话 B · 预期行

```sql
SELECT id FROM sc_pending WHERE MATCH(body) AGAINST('+orchard' IN BOOLEAN MODE) ORDER BY id;
```

```json
[]
```

## 15 · 会话 A · 预期成功

```sql
START TRANSACTION;
```

## 16 · 会话 A · 预期成功

```sql
INSERT INTO sc_pending VALUES (3,'orchard');
```

## 17 · 会话 A · 预期行

```sql
SELECT id FROM sc_pending WHERE body='orchard' ORDER BY id;
```

```json
[[3]]
```

## 18 · 会话 A · 预期行

```sql
SELECT id FROM sc_pending WHERE MATCH(body) AGAINST('+orchard' IN BOOLEAN MODE) ORDER BY id;
```

```json
[]
```

## 19 · 会话 B · 预期行

```sql
SELECT id FROM sc_pending WHERE body='orchard' ORDER BY id;
```

```json
[]
```

## 20 · 会话 B · 预期行

```sql
SELECT id FROM sc_pending WHERE MATCH(body) AGAINST('+orchard' IN BOOLEAN MODE) ORDER BY id;
```

```json
[]
```

## 21 · 会话 A · 预期成功

```sql
COMMIT;
```

## 22 · 会话 A · 预期行

```sql
SELECT id FROM sc_pending WHERE body='orchard' ORDER BY id;
```

```json
[[3]]
```

## 23 · 会话 A · 预期行

```sql
SELECT id FROM sc_pending WHERE MATCH(body) AGAINST('+orchard' IN BOOLEAN MODE) ORDER BY id;
```

```json
[[3]]
```

## 24 · 会话 B · 预期行

```sql
SELECT id FROM sc_pending WHERE body='orchard' ORDER BY id;
```

```json
[[3]]
```

## 25 · 会话 B · 预期行

```sql
SELECT id FROM sc_pending WHERE MATCH(body) AGAINST('+orchard' IN BOOLEAN MODE) ORDER BY id;
```

```json
[[3]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_pending;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [17.6.2.4 innodb-fulltext-index](https://dev.mysql.com/doc/refman/8.0/en/innodb-fulltext-index.html)
- [14.9.2 fulltext-boolean](https://dev.mysql.com/doc/refman/8.0/en/fulltext-boolean.html)
- [15.3.1 commit](https://dev.mysql.com/doc/refman/8.0/en/commit.html)

关联目录项　`15.2-INSERT` · `15.3-COMMIT` · `15.3-ROLLBACK` · `fn.MATCH`
