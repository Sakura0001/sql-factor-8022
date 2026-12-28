# 禁用事件的重名冲突、调度类型转换及删除

[补充用例](README.md) · MySQL 8.0.22 · `reg-rare-o-events` · 两轮实测通过

所有事件从创建到删除均禁用，开始时间在未来。对比重复创建和改为另一已占用名称的 1537 与原地同名的 1551，释放目标名后改名并改周期，再核重复删除。只核目录。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE EVENT sc_once ON SCHEDULE AT CURRENT_TIMESTAMP + INTERVAL 1 DAY ON COMPLETION PRESERVE DISABLE COMMENT 'one' DO SET @sc_unused=1;
```

## 2 · 预期错误 1537

```sql
CREATE EVENT sc_once ON SCHEDULE AT CURRENT_TIMESTAMP + INTERVAL 1 DAY ON COMPLETION PRESERVE DISABLE COMMENT 'one' DO SET @sc_unused=1;
```

## 3 · 预期错误 1551

```sql
ALTER EVENT sc_once RENAME TO sc_once DISABLE;
```

## 4 · 预期行

```sql
SELECT EVENT_NAME,STATUS,EVENT_TYPE,EVENT_COMMENT,LAST_EXECUTED IS NULL FROM information_schema.EVENTS WHERE EVENT_SCHEMA=DATABASE() ORDER BY EVENT_NAME;
```

```json
[["sc_once", "DISABLED", "ONE TIME", "one", 1]]
```

## 5 · 预期成功

```sql
CREATE EVENT sc_repeat ON SCHEDULE EVERY 1 DAY STARTS CURRENT_TIMESTAMP + INTERVAL 1 DAY DISABLE COMMENT 'two' DO SET @sc_unused=2;
```

## 6 · 预期错误 1537

```sql
ALTER EVENT sc_once RENAME TO sc_repeat DISABLE;
```

## 7 · 预期行

```sql
SELECT EVENT_NAME,STATUS,EVENT_TYPE,EVENT_COMMENT,LAST_EXECUTED IS NULL FROM information_schema.EVENTS WHERE EVENT_SCHEMA=DATABASE() ORDER BY EVENT_NAME;
```

```json
[["sc_once", "DISABLED", "ONE TIME", "one", 1], ["sc_repeat", "DISABLED", "RECURRING", "two", 1]]
```

## 8 · 预期成功

```sql
DROP EVENT sc_repeat;
```

## 9 · 预期行

```sql
SELECT EVENT_NAME,STATUS,EVENT_TYPE,EVENT_COMMENT,LAST_EXECUTED IS NULL FROM information_schema.EVENTS WHERE EVENT_SCHEMA=DATABASE() ORDER BY EVENT_NAME;
```

```json
[["sc_once", "DISABLED", "ONE TIME", "one", 1]]
```

## 10 · 预期成功

```sql
ALTER EVENT sc_once ON SCHEDULE EVERY 2 HOUR STARTS CURRENT_TIMESTAMP + INTERVAL 1 DAY RENAME TO sc_repeat DISABLE COMMENT 'merged';
```

## 11 · 预期行

```sql
SELECT EVENT_NAME,STATUS,EVENT_TYPE,EVENT_COMMENT,LAST_EXECUTED IS NULL FROM information_schema.EVENTS WHERE EVENT_SCHEMA=DATABASE() ORDER BY EVENT_NAME;
```

```json
[["sc_repeat", "DISABLED", "RECURRING", "merged", 1]]
```

## 12 · 预期行

```sql
SELECT INTERVAL_VALUE,INTERVAL_FIELD,EXECUTE_AT IS NULL FROM information_schema.EVENTS WHERE EVENT_SCHEMA=DATABASE() AND EVENT_NAME='sc_repeat';
```

```json
[["2", "HOUR", 1]]
```

## 13 · 预期错误 1539

```sql
DROP EVENT sc_once;
```

## 14 · 预期成功

```sql
DROP EVENT sc_repeat;
```

## 15 · 预期错误 1539

```sql
DROP EVENT sc_repeat;
```

## 16 · 预期行

```sql
SELECT EVENT_NAME,STATUS,EVENT_TYPE,EVENT_COMMENT,LAST_EXECUTED IS NULL FROM information_schema.EVENTS WHERE EVENT_SCHEMA=DATABASE() ORDER BY EVENT_NAME;
```

```json
[]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP EVENT IF EXISTS sc_repeat;
DROP EVENT IF EXISTS sc_once;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [15.1.13 create-event](https://dev.mysql.com/doc/refman/8.0/en/create-event.html)
- [15.1.3 alter-event](https://dev.mysql.com/doc/refman/8.0/en/alter-event.html)
- [15.1.25 drop-event](https://dev.mysql.com/doc/refman/8.0/en/drop-event.html)
- [28.3.14 information-schema-events-table](https://dev.mysql.com/doc/refman/8.0/en/information-schema-events-table.html)

关联目录项　`15.1-CREATE-EVENT` · `15.1-ALTER-EVENT` · `15.1-DROP-EVENT`
