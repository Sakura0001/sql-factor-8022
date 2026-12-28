# ANY 与 SOME 七种比较

[补充用例](README.md) · MySQL 8.0.22 · `quantified-comparisons` · 两轮实测通过

首列为左值，随后依次为 =、>、<、>=、<=、<>、!=。对照重复值、不同值、含 NULL 和空集，同时核三值投影与 <> ANY、<> SOME 的过滤结果。右侧含 2 和 4 时，左值 2 仍满足至少一次不等。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_cmp_l(id INT PRIMARY KEY,s1 INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE TABLE sc_cmp_r(s1 INT) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
INSERT INTO sc_cmp_l VALUES (1,1),(2,2),(3,3),(4,4),(5,5),(6,NULL);
```

## 4 · 预期成功

```sql
INSERT INTO sc_cmp_r VALUES (2),(2),(4),(NULL);
```

## 5 · 预期行

```sql
SELECT s1,
 s1 = ANY (SELECT s1 FROM sc_cmp_r WHERE s1=2),
 s1 > ANY (SELECT s1 FROM sc_cmp_r WHERE s1=2),
 s1 < ANY (SELECT s1 FROM sc_cmp_r WHERE s1=2),
 s1 >= ANY (SELECT s1 FROM sc_cmp_r WHERE s1=2),
 s1 <= ANY (SELECT s1 FROM sc_cmp_r WHERE s1=2),
 s1 <> ANY (SELECT s1 FROM sc_cmp_r WHERE s1=2),
 s1 != ANY (SELECT s1 FROM sc_cmp_r WHERE s1=2)
FROM sc_cmp_l ORDER BY id;
```

```json
[[1, 0, 0, 1, 0, 1, 1, 1], [2, 1, 0, 0, 1, 1, 0, 0], [3, 0, 1, 0, 1, 0, 1, 1], [4, 0, 1, 0, 1, 0, 1, 1], [5, 0, 1, 0, 1, 0, 1, 1], [null, null, null, null, null, null, null, null]]
```

## 6 · 预期行

```sql
SELECT s1,
 s1 = ANY (SELECT s1 FROM sc_cmp_r WHERE s1 IS NOT NULL),
 s1 > ANY (SELECT s1 FROM sc_cmp_r WHERE s1 IS NOT NULL),
 s1 < ANY (SELECT s1 FROM sc_cmp_r WHERE s1 IS NOT NULL),
 s1 >= ANY (SELECT s1 FROM sc_cmp_r WHERE s1 IS NOT NULL),
 s1 <= ANY (SELECT s1 FROM sc_cmp_r WHERE s1 IS NOT NULL),
 s1 <> ANY (SELECT s1 FROM sc_cmp_r WHERE s1 IS NOT NULL),
 s1 != ANY (SELECT s1 FROM sc_cmp_r WHERE s1 IS NOT NULL)
FROM sc_cmp_l ORDER BY id;
```

```json
[[1, 0, 0, 1, 0, 1, 1, 1], [2, 1, 0, 1, 1, 1, 1, 1], [3, 0, 1, 1, 1, 1, 1, 1], [4, 1, 1, 0, 1, 1, 1, 1], [5, 0, 1, 0, 1, 0, 1, 1], [null, null, null, null, null, null, null, null]]
```

## 7 · 预期行

```sql
SELECT s1,
 s1 = ANY (SELECT s1 FROM sc_cmp_r),
 s1 > ANY (SELECT s1 FROM sc_cmp_r),
 s1 < ANY (SELECT s1 FROM sc_cmp_r),
 s1 >= ANY (SELECT s1 FROM sc_cmp_r),
 s1 <= ANY (SELECT s1 FROM sc_cmp_r),
 s1 <> ANY (SELECT s1 FROM sc_cmp_r),
 s1 != ANY (SELECT s1 FROM sc_cmp_r)
FROM sc_cmp_l ORDER BY id;
```

```json
[[1, null, null, 1, null, 1, 1, 1], [2, 1, null, 1, 1, 1, 1, 1], [3, null, 1, 1, 1, 1, 1, 1], [4, 1, 1, null, 1, 1, 1, 1], [5, null, 1, null, 1, null, 1, 1], [null, null, null, null, null, null, null, null]]
```

## 8 · 预期行

```sql
SELECT s1,
 s1 = ANY (SELECT s1 FROM sc_cmp_r WHERE s1<0),
 s1 > ANY (SELECT s1 FROM sc_cmp_r WHERE s1<0),
 s1 < ANY (SELECT s1 FROM sc_cmp_r WHERE s1<0),
 s1 >= ANY (SELECT s1 FROM sc_cmp_r WHERE s1<0),
 s1 <= ANY (SELECT s1 FROM sc_cmp_r WHERE s1<0),
 s1 <> ANY (SELECT s1 FROM sc_cmp_r WHERE s1<0),
 s1 != ANY (SELECT s1 FROM sc_cmp_r WHERE s1<0)
FROM sc_cmp_l ORDER BY id;
```

```json
[[1, 0, 0, 0, 0, 0, 0, 0], [2, 0, 0, 0, 0, 0, 0, 0], [3, 0, 0, 0, 0, 0, 0, 0], [4, 0, 0, 0, 0, 0, 0, 0], [5, 0, 0, 0, 0, 0, 0, 0], [null, 0, 0, 0, 0, 0, 0, 0]]
```

## 9 · 预期行

```sql
SELECT s1 FROM sc_cmp_l WHERE s1 <> ANY (SELECT s1 FROM sc_cmp_r) ORDER BY s1;
```

```json
[[1], [2], [3], [4], [5]]
```

## 10 · 预期行

```sql
SELECT s1,
 s1 = SOME (SELECT s1 FROM sc_cmp_r WHERE s1=2),
 s1 > SOME (SELECT s1 FROM sc_cmp_r WHERE s1=2),
 s1 < SOME (SELECT s1 FROM sc_cmp_r WHERE s1=2),
 s1 >= SOME (SELECT s1 FROM sc_cmp_r WHERE s1=2),
 s1 <= SOME (SELECT s1 FROM sc_cmp_r WHERE s1=2),
 s1 <> SOME (SELECT s1 FROM sc_cmp_r WHERE s1=2),
 s1 != SOME (SELECT s1 FROM sc_cmp_r WHERE s1=2)
FROM sc_cmp_l ORDER BY id;
```

```json
[[1, 0, 0, 1, 0, 1, 1, 1], [2, 1, 0, 0, 1, 1, 0, 0], [3, 0, 1, 0, 1, 0, 1, 1], [4, 0, 1, 0, 1, 0, 1, 1], [5, 0, 1, 0, 1, 0, 1, 1], [null, null, null, null, null, null, null, null]]
```

## 11 · 预期行

```sql
SELECT s1,
 s1 = SOME (SELECT s1 FROM sc_cmp_r WHERE s1 IS NOT NULL),
 s1 > SOME (SELECT s1 FROM sc_cmp_r WHERE s1 IS NOT NULL),
 s1 < SOME (SELECT s1 FROM sc_cmp_r WHERE s1 IS NOT NULL),
 s1 >= SOME (SELECT s1 FROM sc_cmp_r WHERE s1 IS NOT NULL),
 s1 <= SOME (SELECT s1 FROM sc_cmp_r WHERE s1 IS NOT NULL),
 s1 <> SOME (SELECT s1 FROM sc_cmp_r WHERE s1 IS NOT NULL),
 s1 != SOME (SELECT s1 FROM sc_cmp_r WHERE s1 IS NOT NULL)
FROM sc_cmp_l ORDER BY id;
```

```json
[[1, 0, 0, 1, 0, 1, 1, 1], [2, 1, 0, 1, 1, 1, 1, 1], [3, 0, 1, 1, 1, 1, 1, 1], [4, 1, 1, 0, 1, 1, 1, 1], [5, 0, 1, 0, 1, 0, 1, 1], [null, null, null, null, null, null, null, null]]
```

## 12 · 预期行

```sql
SELECT s1,
 s1 = SOME (SELECT s1 FROM sc_cmp_r),
 s1 > SOME (SELECT s1 FROM sc_cmp_r),
 s1 < SOME (SELECT s1 FROM sc_cmp_r),
 s1 >= SOME (SELECT s1 FROM sc_cmp_r),
 s1 <= SOME (SELECT s1 FROM sc_cmp_r),
 s1 <> SOME (SELECT s1 FROM sc_cmp_r),
 s1 != SOME (SELECT s1 FROM sc_cmp_r)
FROM sc_cmp_l ORDER BY id;
```

```json
[[1, null, null, 1, null, 1, 1, 1], [2, 1, null, 1, 1, 1, 1, 1], [3, null, 1, 1, 1, 1, 1, 1], [4, 1, 1, null, 1, 1, 1, 1], [5, null, 1, null, 1, null, 1, 1], [null, null, null, null, null, null, null, null]]
```

## 13 · 预期行

```sql
SELECT s1,
 s1 = SOME (SELECT s1 FROM sc_cmp_r WHERE s1<0),
 s1 > SOME (SELECT s1 FROM sc_cmp_r WHERE s1<0),
 s1 < SOME (SELECT s1 FROM sc_cmp_r WHERE s1<0),
 s1 >= SOME (SELECT s1 FROM sc_cmp_r WHERE s1<0),
 s1 <= SOME (SELECT s1 FROM sc_cmp_r WHERE s1<0),
 s1 <> SOME (SELECT s1 FROM sc_cmp_r WHERE s1<0),
 s1 != SOME (SELECT s1 FROM sc_cmp_r WHERE s1<0)
FROM sc_cmp_l ORDER BY id;
```

```json
[[1, 0, 0, 0, 0, 0, 0, 0], [2, 0, 0, 0, 0, 0, 0, 0], [3, 0, 0, 0, 0, 0, 0, 0], [4, 0, 0, 0, 0, 0, 0, 0], [5, 0, 0, 0, 0, 0, 0, 0], [null, 0, 0, 0, 0, 0, 0, 0]]
```

## 14 · 预期行

```sql
SELECT s1 FROM sc_cmp_l WHERE s1 <> SOME (SELECT s1 FROM sc_cmp_r) ORDER BY s1;
```

```json
[[1], [2], [3], [4], [5]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_cmp_r;
DROP TABLE sc_cmp_l;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.15.3 any-in-some-subqueries](https://dev.mysql.com/doc/refman/8.0/en/any-in-some-subqueries.html)
- [15.2.15.2 comparisons-using-subqueries](https://dev.mysql.com/doc/refman/8.0/en/comparisons-using-subqueries.html)

关联目录项　`15.2-QUANTIFIED-SUBQUERY`
