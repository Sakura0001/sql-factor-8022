# 日期时间的跨年与会话时区

[补充用例](README.md) · MySQL 8.0.22 · `reg-type-temporal` · 两轮实测通过

核闰日、超过一天的负时间和 YEAR。UTC 跨年时刻切换至东八区后，分别核 DATETIME 和 TIMESTAMP 的日期、星期及年份。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
SET SESSION time_zone='+00:00';
```

## 2 · 预期成功

```sql
CREATE TABLE sc_dates(id INT PRIMARY KEY,d DATE,t TIME,y YEAR,dt DATETIME,ts TIMESTAMP NULL) ENGINE=InnoDB;
```

## 3 · 预期成功

```sql
INSERT INTO sc_dates VALUES (1,'2024-02-29','-25:10:09',2024,'2023-12-31 19:05:06','2023-12-31 19:05:06'),(2,NULL,NULL,NULL,NULL,NULL);
```

## 4 · 预期行

```sql
SELECT CAST(d AS CHAR),CAST(t AS CHAR),CAST(y AS CHAR),YEAR(d),DAYOFWEEK(d) FROM sc_dates ORDER BY id;
```

```json
[["2024-02-29", "-25:10:09", "2024", 2024, 5], [null, null, null, null, null]]
```

## 5 · 预期行

```sql
SELECT CAST(dt AS CHAR),CAST(ts AS CHAR),YEAR(ts),DAYOFWEEK(ts) FROM sc_dates ORDER BY id;
```

```json
[["2023-12-31 19:05:06", "2023-12-31 19:05:06", 2023, 1], [null, null, null, null]]
```

## 6 · 预期成功

```sql
SET SESSION time_zone='+08:00';
```

## 7 · 预期行

```sql
SELECT CAST(dt AS CHAR),CAST(ts AS CHAR),YEAR(ts),DAYOFWEEK(ts) FROM sc_dates ORDER BY id;
```

```json
[["2023-12-31 19:05:06", "2024-01-01 03:05:06", 2024, 2], [null, null, null, null]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_dates;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [13.2.2 datetime](https://dev.mysql.com/doc/refman/8.0/en/datetime.html)
- [13.2.3 time](https://dev.mysql.com/doc/refman/8.0/en/time.html)
- [13.2.4 year](https://dev.mysql.com/doc/refman/8.0/en/year.html)
- [14.7 date-and-time-functions](https://dev.mysql.com/doc/refman/8.0/en/date-and-time-functions.html)

关联目录项　`13-DATE` · `13-TIME` · `13-YEAR` · `13-DATETIME` · `13-TIMESTAMP` · `fn.YEAR` · `fn.DAYOFWEEK`
