# 派生条件下推与聚合空组

[补充用例](README.md) · MySQL 8.0.22 · `reg-edge-pushdown` · 两轮实测通过

不可合并派生表同时过滤分组键和聚合值。开关两侧核行集，另记过滤节点。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_d(g INT,v INT, KEY ix(g,v)) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_d VALUES (1,20),(2,2),(2,3),(3,NULL),(4,4),(5,10);
```

## 3 · 预期成功

```sql
SET optimizer_switch='derived_condition_pushdown=on';
```

## 4 · 计划观察

```sql
EXPLAIN FORMAT=TREE SELECT g,s FROM (SELECT g,SUM(v) s FROM sc_d GROUP BY g) t WHERE g>1 AND s>=5 ORDER BY g;
```

记录分组前后过滤位置，不比较成本或限定访问路径。

## 5 · 预期行

```sql
SELECT g,s FROM (SELECT g,SUM(v) s FROM sc_d GROUP BY g) t WHERE g>1 AND s>=5 ORDER BY g;
```

```json
[[2, 5], [5, 10]]
```

## 6 · 预期成功

```sql
SET optimizer_switch='derived_condition_pushdown=off';
```

## 7 · 计划观察

```sql
EXPLAIN FORMAT=TREE SELECT g,s FROM (SELECT g,SUM(v) s FROM sc_d GROUP BY g) t WHERE g>1 AND s>=5 ORDER BY g;
```

记录分组前后过滤位置，不比较成本或限定访问路径。

## 8 · 预期行

```sql
SELECT g,s FROM (SELECT g,SUM(v) s FROM sc_d GROUP BY g) t WHERE g>1 AND s>=5 ORDER BY g;
```

```json
[[2, 5], [5, 10]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_d;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.15.8 derived-tables](https://dev.mysql.com/doc/refman/8.0/en/derived-tables.html)
- [15.2.13 select](https://dev.mysql.com/doc/refman/8.0/en/select.html)

关联目录项　`15.2-DERIVED-TABLE` · `15.2-SELECT-GROUP-BY` · `15.8-EXPLAIN`
