# JSON_TABLE 层级、空值与外连接

[补充用例](README.md) · MySQL 8.0.22 · `reg-json-table` · 两轮实测通过

展开数组并核父子序号。区分路径不存在、JSON null、对象无法写入整数列、空子数组和空父数组。外连接保留未展开的基表行，对照内连接的实际行数。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_jt(id INT PRIMARY KEY,doc JSON) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_jt VALUES
(1,'{"items":[{"v":4,"nested":[7,8]},{"v":null,"nested":[]},{},{"v":{"k":1}}]}'),
(2,'{"items":[]}'),(3,'{}');
```

## 3 · 预期行

```sql
SELECT d.id,j.pos,j.has_v,j.val,j.n,j.x FROM sc_jt AS d LEFT JOIN
JSON_TABLE(d.doc,'$.items[*]' COLUMNS (pos FOR ORDINALITY,has_v INT EXISTS PATH '$.v',
val INT PATH '$.v' DEFAULT '-2' ON EMPTY DEFAULT '-1' ON ERROR,
NESTED PATH '$.nested[*]' COLUMNS(n FOR ORDINALITY,x INT PATH '$'))) AS j ON TRUE
ORDER BY d.id,j.pos,j.n;
```

```json
[[1, 1, 1, 4, 1, 7], [1, 1, 1, 4, 2, 8], [1, 2, 1, null, null, null], [1, 3, 0, -2, null, null], [1, 4, 1, -1, null, null], [2, null, null, null, null, null], [3, null, null, null, null, null]]
```

## 4 · 预期行

```sql
SELECT d.id,COUNT(*) FROM sc_jt AS d JOIN JSON_TABLE(d.doc,'$.items[*]' COLUMNS(pos FOR ORDINALITY)) AS j ON TRUE GROUP BY d.id ORDER BY d.id;
```

```json
[[1, 4]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_jt;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [14.17.6 json-table-functions](https://dev.mysql.com/doc/refman/8.0/en/json-table-functions.html)
- [15.2.13.2 join](https://dev.mysql.com/doc/refman/8.0/en/join.html)

关联目录项　`15.2-SELECT` · `15.2-JOIN` · `fn.JSON_TABLE` · `13-JSON`
