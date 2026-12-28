# 句柄位置、刷新读锁与解锁后继续读取

[补充用例](README.md) · MySQL 8.0.22 · `reg-edge-handler` · 两轮实测通过

比较正常推进、普通刷新和持锁期间报错。解锁后用同一句柄连续读两次，再核关闭状态。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_h(id INT PRIMARY KEY) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_h VALUES (3),(1),(2);
```

## 3 · 预期成功

```sql
HANDLER sc_h OPEN AS h;
```

## 4 · 预期行

```sql
HANDLER h READ `PRIMARY` FIRST;
```

```json
[[1]]
```

## 5 · 预期行

```sql
HANDLER h READ `PRIMARY` NEXT;
```

```json
[[2]]
```

## 6 · 预期成功

```sql
FLUSH TABLES sc_h;
```

## 7 · 预期行

```sql
HANDLER h READ `PRIMARY` NEXT;
```

```json
[[1]]
```

## 8 · 预期行

```sql
HANDLER h READ `PRIMARY` NEXT;
```

```json
[[2]]
```

## 9 · 预期成功

```sql
FLUSH TABLES sc_h WITH READ LOCK;
```

## 10 · 预期错误 1192

```sql
HANDLER h READ `PRIMARY` NEXT;
```

## 11 · 预期成功

```sql
UNLOCK TABLES;
```

## 12 · 预期行

```sql
HANDLER h READ `PRIMARY` NEXT;
```

```json
[[1]]
```

## 13 · 预期行

```sql
HANDLER h READ `PRIMARY` NEXT;
```

```json
[[2]]
```

## 14 · 预期成功

```sql
HANDLER h CLOSE;
```

## 15 · 预期错误 1109

```sql
HANDLER h READ `PRIMARY` NEXT;
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
UNLOCK TABLES;
DROP TABLE sc_h;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.2.5 handler](https://dev.mysql.com/doc/refman/8.0/en/handler.html)
- [15.7.8.3 flush](https://dev.mysql.com/doc/refman/8.0/en/flush.html)

关联目录项　`15.2-HANDLER` · `15.7-FLUSH`
