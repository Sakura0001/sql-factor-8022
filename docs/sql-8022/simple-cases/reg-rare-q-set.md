# SET 列间赋值与 DELAYED 写入诊断

[补充用例](README.md) · MySQL 8.0.22 · `reg-rare-q-set` · 两轮实测通过

检查前列参与计算、默认值、DELAYED 兼容告警与事务可见性。严格模式缺列和重复键各自失败后核全表，最后回滚事务内的写入。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
SET SESSION sql_mode='STRICT_ALL_TABLES';
```

## 2 · 预期成功

```sql
CREATE TABLE sc_ins(id INT PRIMARY KEY,a INT NOT NULL,b INT DEFAULT 4) ENGINE=InnoDB;
```

## 3 · 预期成功 · 影响 1 行

```sql
INSERT INTO sc_ins SET id=1,a=7,b=a*2;
```

## 4 · 预期行

```sql
SELECT id,a,b FROM sc_ins ORDER BY id;
```

```json
[[1, 7, 14]]
```

## 5 · 预期成功

```sql
START TRANSACTION;
```

## 6 · 预期成功 · 影响 1 行 · 警告码 [3005]

```sql
INSERT DELAYED INTO sc_ins SET id=2,a=9,b=DEFAULT;
```

## 7 · 预期行

```sql
SELECT id,a,b FROM sc_ins ORDER BY id;
```

```json
[[1, 7, 14], [2, 9, 4]]
```

## 8 · 预期错误 1364

```sql
INSERT INTO sc_ins SET id=3;
```

## 9 · 预期行

```sql
SELECT id,a,b FROM sc_ins ORDER BY id;
```

```json
[[1, 7, 14], [2, 9, 4]]
```

## 10 · 预期错误 1062

```sql
INSERT INTO sc_ins SET id=2,a=0;
```

## 11 · 预期行

```sql
SELECT id,a,b FROM sc_ins ORDER BY id;
```

```json
[[1, 7, 14], [2, 9, 4]]
```

## 12 · 预期成功

```sql
ROLLBACK;
```

## 13 · 预期行

```sql
SELECT id,a,b FROM sc_ins ORDER BY id;
```

```json
[[1, 7, 14]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_ins;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.7 insert](https://dev.mysql.com/doc/refman/8.0/en/insert.html)
- [15.2.7.3 insert-delayed](https://dev.mysql.com/doc/refman/8.0/en/insert-delayed.html)

关联目录项　`15.2-INSERT-SET` · `15.2-INSERT-DELAYED`
