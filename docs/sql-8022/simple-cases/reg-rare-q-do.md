# DO 表达式与 DUAL 会话读回

[补充用例](README.md) · MySQL 8.0.22 · `reg-rare-q-do` · 两轮实测通过

检查 DO 不返回行集但保留会话副作用。用带 DUAL 和省略 FROM 的投影互证，再检查空表达式列表被拒绝后的会话值。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 无结果集 · 影响 0 行

```sql
DO NULL, LAST_INSERT_ID(7);
```

```json
null
```

## 2 · 预期行

```sql
SELECT LAST_INSERT_ID(),NULL,2+3 FROM DUAL;
```

```json
[[7, null, 5]]
```

## 3 · 预期行

```sql
SELECT LAST_INSERT_ID(),NULL,2+3;
```

```json
[[7, null, 5]]
```

## 4 · 预期行

```sql
SELECT 1 FROM DUAL WHERE FALSE;
```

```json
[]
```

## 5 · 预期错误 1064

```sql
DO;
```

## 6 · 预期行

```sql
SELECT LAST_INSERT_ID(),NULL,2+3 FROM DUAL;
```

```json
[[7, null, 5]]
```

## 7 · 无结果集 · 影响 0 行

```sql
DO LAST_INSERT_ID(0);
```

```json
null
```

## 8 · 预期行

```sql
SELECT LAST_INSERT_ID(),NULL,2+3 FROM DUAL;
```

```json
[[0, null, 5]]
```

## 清理

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.3 do](https://dev.mysql.com/doc/refman/8.0/en/do.html)
- [15.2.13 select](https://dev.mysql.com/doc/refman/8.0/en/select.html)

关联目录项　`15.2-DO` · `15.2-DUAL`
