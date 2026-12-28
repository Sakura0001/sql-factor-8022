# Hash Join

[补充用例](README.md) · MySQL 8.0.22 · `hash-join` · 两轮实测通过

连接键无索引。开关两侧都应保留 2×2 次匹配，NULL 不等值连接。计划和行集分开判。仅 on 侧出现哈希连接且 off 侧未出现时，才算计划对照命中。否则记录计划差异或未命中，不能只凭开关宣称覆盖。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_ha(id INT PRIMARY KEY,k INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
CREATE TABLE sc_hb(id INT PRIMARY KEY,k INT) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
INSERT INTO sc_ha VALUES (1,7),(2,7),(3,NULL),(4,8);
```

## 4 · 预期成功

```sql
INSERT INTO sc_hb VALUES (11,7),(12,7),(13,NULL),(14,9);
```

## 5 · 预期成功

```sql
SET SESSION optimizer_switch='block_nested_loop=on';
```

## 6 · 计划观察

```sql
EXPLAIN FORMAT=TREE SELECT a.id,b.id FROM sc_ha a JOIN sc_hb b ON a.k=b.k ORDER BY a.id,b.id;
```

核对树形计划的 hash join 节点。忽略成本数字，缺失连接节点时记录未命中。

## 7 · 预期行

```sql
SELECT a.id,b.id FROM sc_ha a JOIN sc_hb b ON a.k=b.k ORDER BY a.id,b.id;
```

```json
[[1, 11], [1, 12], [2, 11], [2, 12]]
```

## 8 · 预期成功

```sql
SET SESSION optimizer_switch='block_nested_loop=off';
```

## 9 · 计划观察

```sql
EXPLAIN FORMAT=TREE SELECT a.id,b.id FROM sc_ha a JOIN sc_hb b ON a.k=b.k ORDER BY a.id,b.id;
```

核对树形计划的 nested loop join 节点。忽略成本数字，缺失连接节点时记录未命中。

## 10 · 预期行

```sql
SELECT a.id,b.id FROM sc_ha a JOIN sc_hb b ON a.k=b.k ORDER BY a.id,b.id;
```

```json
[[1, 11], [1, 12], [2, 11], [2, 12]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_hb;
DROP TABLE sc_ha;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [10.2.1.4 hash-joins](https://dev.mysql.com/doc/refman/8.0/en/hash-joins.html)
- [15.2.13.2 join](https://dev.mysql.com/doc/refman/8.0/en/join.html)

关联目录项　`15.8-EXPLAIN` · `15.2-JOIN`
