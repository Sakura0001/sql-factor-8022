# 递归内部行数与会话深度

[补充用例](README.md) · MySQL 8.0.22 · `reg-recursion` · 两轮实测通过

固定会话深度为 5，用内层 LIMIT 控制生成。另测带显式上界的超深递归与外层取行。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
SET SESSION cte_max_recursion_depth=5;
```

## 2 · 预期行

```sql
WITH RECURSIVE c(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM c LIMIT 2) SELECT n FROM c ORDER BY n;
```

```json
[[1], [2]]
```

## 3 · 预期错误 3636

```sql
WITH RECURSIVE c(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM c WHERE n<10) SELECT n FROM c ORDER BY n;
```

## 4 · 预期行

```sql
WITH RECURSIVE c(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM c WHERE n<4) SELECT n FROM c ORDER BY n DESC LIMIT 2;
```

```json
[[4], [3]]
```

## 清理

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.20 with](https://dev.mysql.com/doc/refman/8.0/en/with.html)

关联目录项　`15.2-WITH-RECURSIVE`
