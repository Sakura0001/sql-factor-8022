# 同值组、累计分布与窗口末值

[补充用例](README.md) · MySQL 8.0.22 · `reg-window-peers` · 两轮实测通过

按分区比较同值行、非同值行与单行分区。核默认帧和全分区帧的末值。分布和百分比排名乘一万并四舍五入至整数。

## 初态与执行约定

每例独占新会话，连接字符集 utf8mb4。使用独立空测试库、InnoDB 和自动提交。只清理本例成功创建的对象。
逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。

按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。[第 1 轮](../../../breadth-8022/tools/fixtures/simple-a.json) · [第 2 轮](../../../breadth-8022/tools/fixtures/simple-b.json)

## 1 · 预期成功

```sql
CREATE TABLE sc_win(id INT PRIMARY KEY,g INT,v INT) ENGINE=InnoDB;
```

## 2 · 预期成功

```sql
INSERT INTO sc_win VALUES (1,1,10),(2,1,10),(3,1,20),(4,1,30),(5,2,7);
```

## 3 · 预期行

```sql
SELECT id,LAST_VALUE(v) OVER w,
LAST_VALUE(v) OVER (w ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING),
CAST(ROUND(10000*CUME_DIST() OVER w) AS SIGNED),
CAST(ROUND(10000*PERCENT_RANK() OVER w) AS SIGNED)
FROM sc_win WINDOW w AS (PARTITION BY g ORDER BY v) ORDER BY id;
```

```json
[[1, 10, 30, 5000, 0], [2, 10, 30, 5000, 0], [3, 20, 30, 7500, 6667], [4, 30, 30, 10000, 10000], [5, 7, 7, 10000, 0]]
```

## 清理

仅删除本例已创建的对象，按以下顺序执行。

```sql
DROP TABLE sc_win;
```

关闭本例全部会话，丢弃会话变量和设置。

## 出处与范围

手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。

- [14.20.1 window-function-descriptions](https://dev.mysql.com/doc/refman/8.0/en/window-function-descriptions.html)
- [14.20.3 window-functions-frames](https://dev.mysql.com/doc/refman/8.0/en/window-functions-frames.html)

关联目录项　`15.2-SELECT-WINDOW` · `fn.LAST_VALUE` · `fn.CUME_DIST` · `fn.PERCENT_RANK`
