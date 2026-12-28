# 可加载函数声明拒绝与存储函数名称复用

[补充用例](README.md) · MySQL 8.0.22 · `reg-rare-loadable` · 两轮实测通过

使用缺少必要子句的声明和不存在的名称，核注册表未变。再创建同名存储函数并验证其独立生命周期。无共享库加载。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期行

```sql
SELECT COUNT(*) FROM mysql.func WHERE name='sc_unregistered';
```

```json
[[0]]
```

## 2 · 预期错误 1064

```sql
CREATE FUNCTION sc_unregistered RETURNS INTEGER;
```

## 3 · 预期错误 1064

```sql
CREATE AGGREGATE FUNCTION sc_unregistered RETURNS INTEGER;
```

## 4 · 预期错误 1305

```sql
DROP FUNCTION sc_unregistered;
```

## 5 · 预期行

```sql
SELECT COUNT(*) FROM mysql.func WHERE name='sc_unregistered';
```

```json
[[0]]
```

## 6 · 预期成功

```sql
CREATE FUNCTION sc_unregistered() RETURNS INT DETERMINISTIC RETURN 7;
```

## 7 · 预期行

```sql
SELECT sc_unregistered();
```

```json
[[7]]
```

## 8 · 预期行

```sql
SELECT COUNT(*) FROM mysql.func WHERE name='sc_unregistered';
```

```json
[[0]]
```

## 9 · 预期成功

```sql
DROP FUNCTION sc_unregistered;
```

## 10 · 预期错误 1305

```sql
SELECT sc_unregistered();
```

## 11 · 预期行

```sql
SELECT COUNT(*) FROM mysql.func WHERE name='sc_unregistered';
```

```json
[[0]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP FUNCTION IF EXISTS sc_unregistered;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.7.4.1 create-function-loadable](https://dev.mysql.com/doc/refman/8.0/en/create-function-loadable.html)
- [15.7.4.2 drop-function-loadable](https://dev.mysql.com/doc/refman/8.0/en/drop-function-loadable.html)
- [15.1.26 drop-function](https://dev.mysql.com/doc/refman/8.0/en/drop-function.html)

关联目录项　`15.1-CREATE-FUNCTION-LOADABLE` · `15.1-DROP-FUNCTION-LOADABLE` · `15.1-DROP-FUNCTION-STORED`
