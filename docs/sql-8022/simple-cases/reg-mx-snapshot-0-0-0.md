# 快照及当前读 · READ COMMITTED · insert · commit

[补充用例](README.md) · MySQL 8.0.22 · `reg-mx-snapshot-0-0-0` · 两轮实测通过

A 先建立快照，B 独立写入。B 结束后对照 A 普通读、锁定读、再次普通读和提交后的可见行。

## 初态与执行约定

两个独立会话在同一空测试库按步骤执行。InnoDB、自动提交，异常先回滚两侧。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 会话 A · 预期成功

```sql
CREATE TABLE sc_snap(id INT PRIMARY KEY,v INT) ENGINE=InnoDB;
```

## 2 · 会话 A · 预期成功

```sql
INSERT INTO sc_snap VALUES (1,10),(2,20);
```

## 3 · 会话 A · 预期成功

```sql
SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
```

## 4 · 会话 A · 预期成功

```sql
START TRANSACTION;
```

## 5 · 会话 A · 预期行

```sql
SELECT id,v FROM sc_snap WHERE id>=1 ORDER BY id;
```

```json
[[1, 10], [2, 20]]
```

## 6 · 会话 B · 预期成功

```sql
START TRANSACTION;
```

## 7 · 会话 B · 预期成功 · 影响 1 行

```sql
INSERT INTO sc_snap VALUES (3,30);
```

## 8 · 会话 B · 预期行

```sql
SELECT id,v FROM sc_snap WHERE id>=1 ORDER BY id;
```

```json
[[1, 10], [2, 20], [3, 30]]
```

## 9 · 会话 B · 预期成功

```sql
COMMIT;
```

## 10 · 会话 A · 预期行

```sql
SELECT id,v FROM sc_snap WHERE id>=1 ORDER BY id;
```

```json
[[1, 10], [2, 20], [3, 30]]
```

## 11 · 会话 A · 预期行

```sql
SELECT id,v FROM sc_snap WHERE id>=1 ORDER BY id FOR UPDATE;
```

```json
[[1, 10], [2, 20], [3, 30]]
```

## 12 · 会话 A · 预期行

```sql
SELECT id,v FROM sc_snap WHERE id>=1 ORDER BY id;
```

```json
[[1, 10], [2, 20], [3, 30]]
```

## 13 · 会话 A · 预期成功

```sql
COMMIT;
```

## 14 · 会话 A · 预期行

```sql
SELECT id,v FROM sc_snap WHERE id>=1 ORDER BY id;
```

```json
[[1, 10], [2, 20], [3, 30]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_snap;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.3.7 set-transaction](https://dev.mysql.com/doc/refman/8.0/en/set-transaction.html)
- [15.3.1 commit](https://dev.mysql.com/doc/refman/8.0/en/commit.html)
- [15.2.13 select](https://dev.mysql.com/doc/refman/8.0/en/select.html)

关联目录项　`15.3-SET-TRANSACTION` · `15.2-SELECT-LOCKING-READ` · `15.3-COMMIT` · `15.2-INSERT`
