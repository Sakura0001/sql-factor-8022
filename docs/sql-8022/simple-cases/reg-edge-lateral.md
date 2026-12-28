# 横向派生表、每组首行与窗口等价性

[补充用例](README.md) · MySQL 8.0.22 · `reg-edge-lateral` · 两轮实测通过

每组按分数倒序、主键升序取首行。用窗口和相关横向派生表交叉验证同分、全空和无匹配的父键。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_l(id INT PRIMARY KEY);
```

## 2 · 预期成功

```sql
CREATE TABLE sc_r(id INT PRIMARY KEY,k INT,v INT, KEY ix(k,v DESC,id));
```

## 3 · 预期成功

```sql
INSERT INTO sc_l VALUES(1),(2),(3);
```

## 4 · 预期成功

```sql
INSERT INTO sc_r VALUES(1,1,7),(2,1,7),(3,1,NULL),(4,2,NULL);
```

## 5 · 预期行

```sql
SELECT a.id,b.id,b.v FROM sc_l a LEFT JOIN LATERAL (SELECT id,v FROM sc_r WHERE k=a.id ORDER BY v DESC,id LIMIT 1) b ON TRUE ORDER BY a.id;
```

```json
[[1, 1, 7], [2, 4, null], [3, null, null]]
```

## 6 · 预期行

```sql
SELECT a.id,b.id,b.v FROM sc_l a LEFT JOIN (SELECT id,k,v,ROW_NUMBER() OVER (PARTITION BY k ORDER BY v DESC,id) rn FROM sc_r) b ON b.k=a.id AND b.rn=1 ORDER BY a.id;
```

```json
[[1, 1, 7], [2, 4, null], [3, null, null]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_r;
DROP TABLE sc_l;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.15.9 lateral-derived-tables](https://dev.mysql.com/doc/refman/8.0/en/lateral-derived-tables.html)
- [15.2.13 select](https://dev.mysql.com/doc/refman/8.0/en/select.html)

关联目录项　`15.2-LATERAL-DERIVED-TABLE` · `15.2-SELECT-WINDOW` · `15.2-JOIN`
