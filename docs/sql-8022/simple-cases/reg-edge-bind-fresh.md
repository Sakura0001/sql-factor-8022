# 无类型参数 · 逐值重新预编译

[补充用例](README.md) · MySQL 8.0.22 · `reg-edge-bind-fresh` · 两轮实测通过

以 1、文本 a、NULL 顺序绑定。核前两次返回的字段类型码、值及转换警告。历史不匹配另行保留。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
PREPARE ps FROM 'SELECT ? AS p';
```

## 2 · 预期成功

```sql
SET @p=1;
```

## 3 · 预期行 · 返回列类型码 [8] · 警告码 []

```sql
EXECUTE ps USING @p;
```

```json
[[1]]
```

## 4 · 预期成功

```sql
DEALLOCATE PREPARE ps;
```

## 5 · 预期成功

```sql
PREPARE ps FROM 'SELECT ? AS p';
```

## 6 · 预期成功

```sql
SET @p='a';
```

## 7 · 预期行 · 返回列类型码 [253] · 警告码 []

```sql
EXECUTE ps USING @p;
```

```json
[["a"]]
```

## 8 · 预期成功

```sql
DEALLOCATE PREPARE ps;
```

## 9 · 预期成功

```sql
PREPARE ps FROM 'SELECT ? AS p';
```

## 10 · 预期成功

```sql
SET @p=NULL;
```

## 11 · 预期行 · 警告码 []

```sql
EXECUTE ps USING @p;
```

```json
[[null]]
```

## 12 · 预期成功

```sql
DEALLOCATE PREPARE ps;
```

## 清理

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.5.1 prepare](https://dev.mysql.com/doc/refman/8.0/en/prepare.html)
- [15.5.2 execute](https://dev.mysql.com/doc/refman/8.0/en/execute.html)

关联目录项　`15.5-PREPARE` · `15.5-EXECUTE` · `15.5-DEALLOCATE-PREPARE`
