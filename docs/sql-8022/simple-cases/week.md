# WEEK

[补充用例](README.md) · MySQL 8.0.22 · `week` · 两轮实测通过

显式指定周模式，避免依赖 default_week_format。跨年周对照允许第 0 周的模式 1 与 ISO 模式 3。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期行

```sql
SELECT WEEK('2021-01-01',1),WEEK('2021-01-01',3),WEEK('2021-01-04',3),WEEK(NULL,3);
```

```json
[[0, 53, 1, null]]
```

## 2 · 预期行

```sql
SELECT WEEK('2023-01-01',0),WEEK('2023-01-01',1);
```

```json
[[1, 0]]
```

## 清理

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [14.7 date-and-time-functions](https://dev.mysql.com/doc/refman/8.0/en/date-and-time-functions.html)

关联目录项　`fn.WEEK`
