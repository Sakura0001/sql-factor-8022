# SELECT INTO 行数边界与变量恢复

[补充用例](README.md) · MySQL 8.0.22 · `reg-rare-q-into` · 两轮实测通过

检查零行警告与变量保留、单行写入、列数不符和多行报错。多行错误后先核源表，再用 TABLE 的确定性首行覆盖会话变量。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_into(id INT PRIMARY KEY,n INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_into VALUES (1,10),(2,NULL);
```

## 3 · 预期成功

```sql
SET @i=-1,@n=-2;
```

## 4 · 预期成功 · 警告码 [1329]

```sql
SELECT id,n INTO @i,@n FROM sc_into WHERE id=0;
```

## 5 · 预期行

```sql
SELECT @i,@n;
```

```json
[[-1, -2]]
```

## 6 · 预期成功

```sql
SELECT id,n INTO @i,@n FROM sc_into WHERE id=1;
```

## 7 · 预期行

```sql
SELECT @i,@n;
```

```json
[[1, 10]]
```

## 8 · 预期错误 1222

```sql
SELECT id,n INTO @i FROM sc_into WHERE id=2;
```

## 9 · 预期行

```sql
SELECT @i,@n;
```

```json
[[1, 10]]
```

## 10 · 预期错误 1172

```sql
SELECT id,n INTO @i,@n FROM sc_into ORDER BY id;
```

## 11 · 预期行

```sql
TABLE sc_into ORDER BY id;
```

```json
[[1, 10], [2, null]]
```

## 12 · 预期成功

```sql
TABLE sc_into ORDER BY id DESC LIMIT 1 INTO @i,@n;
```

## 13 · 预期行

```sql
SELECT @i,@n;
```

```json
[[2, null]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_into;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.13.1 select-into](https://dev.mysql.com/doc/refman/8.0/en/select-into.html)
- [15.2.16 table](https://dev.mysql.com/doc/refman/8.0/en/table.html)

关联目录项　`15.2-SELECT-INTO` · `15.2-TABLE`
