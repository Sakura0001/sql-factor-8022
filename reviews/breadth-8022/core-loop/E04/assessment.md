# 第 73 轮 E04 · MySQL 8.0.22 事件 DDL 验收

**内容未通过，暂不接入阅读版。** 原会话 2987 步、12:28 完成。[交接](../../../../breadth-work/handoff/e04.md)与[七件摘要](delivery.sha256)一致。[检查日志](check.log)记录 3 主题、21 分支、44 链接结构通过，冻结 1394 项和上批阅读版未变化。未运行 SQL、调度器或交付脚本。

[来源核验](audit_refs.py)对照 9 个历史运行、165 条关联。126 条无判据，12 条含行集、13 条纯错误、14 条仅成功。R2/readback/event #7 保留两行名称与状态，第二列已脱敏。原 citation 和 criteria_steps 无变化。新设计中的预期错误、对象状态及初态仍有以下问题。

## E04R1 七组返修

1. **CREATE EVENT B4 过去时间与重名**。主题第 60–63 行及 next_check 先确认 e_past 计数 0，又把首次新建 e_past 写为 1537，前提矛盾。按 B/create-event #28–29 分开过去时间默认不保留、观察 1588、绑定计数 0。#30–31 另组 PRESERVE，观察 1544 及 DISABLED。重名单独先建未来 e_min 并查到一行，再做同名和大小写变体，分别对齐 #25、42 的 1537。#26–27 IF NOT EXISTS 成功与诊断、旧定义保持另列。每组重置。
2. **CREATE EVENT B4 调度表达式**。第 67–68 行把 #38 的已定义存储函数 f_now() 换成内置 NOW()，#39 的带表子查询换成无表子查询，却都套用 1235。保留原表达式和依赖，#37 有函数定义，#39 为 (SELECT NOW() FROM log_t)。#34 是 MICROSECOND。C/alter-event-chars #35 的 ALTER AT (SELECT NOW()) 反而成功，不能套用到 CREATE；无直接证据时仅作新候选。#32、33 缺子句是 1064。#40–41 的 64/65 字符事件名与注释边界分开。
3. **CREATE EVENT B5–B8**。只读既有 OFF，e_def 与 e_badtbl 均 ENABLED，R2 #7–9 分别为两条元数据、日志计数 0、事件数 2，不证明实际触发。B2/generated-check-event #34、36 的 EXECUTE_AT 均为 2027-01-01 08:00:00 且 TIME_ZONE 为 +08:00。新例用仍在未来的共同基准，明写有效时间范围，两会话 +08:00 与 +00:00 同一 UTC 时刻建两个不同名事件，分别查 EXECUTE_AT 与 TIME_ZONE，恢复会话。第 90–91 行正文注释字面量长度确为 64、65，但机器表只有占位符。按 #38–40 两条均成功、CHAR_LENGTH(EVENT_COMMENT) 为 64、65 写独立判定。B8 的 1543 限 B2/routines-events #40 的 CREATE 条件。
4. **ALTER EVENT B1–B6**。每个独立组都提供明确的建表和 CREATE EVENT 或完整公共初态编号。第 48 行 B2 未独立创建 e1，直接接 B1 会沿用已禁用对象，不能断言仍为 ENABLED。B3 把名称冲突、同名改名 1551、跨库改名分开，失败后复查旧名、定义和状态，限定两个测试库。B4 的 1539 仅绑缺失对象，缺子句 1064 另建 d2.e2。B5 和 B6 明确原定义、变更后定义、事件状态，嵌套文本只说明已保存。所有引用 log_t 的组先定义该表并记录初态。
5. **ALTER EVENT B7**。第 78–82 行将历史成功路径改写成 ENDS CURRENT_TIME 并暗示 1543。C2/ddl-object-gaps #29 当时为 ON，#30 建 EVERY 1 DAY，#31 改 EVERY 2 HOUR STARTS CURRENT_TIMESTAMP + INTERVAL 1 HOUR ENDS CURRENT_TIMESTAMP + INTERVAL 1 DAY DISABLE 成功。#32–37 是保留、状态、注释、改名和主体变化，#38 缺对象 1539。只在历史解释 ON。独立组预设 OFF，给定明确未来的 STARTS/ENDS、预期状态与读回。逆序时间只作另一待核组，不能把 CREATE 的 1543 称为原 ALTER 观察。
6. **DROP EVENT**。B1/B5 区分事件状态与全局 OFF。R4/ddl/drop-event #2、7、9、11、12、21、24、25 的双判据保持。B2 的 Note 1305 是 C/drop-event-routines #10–11 的观察，和普通缺失错误 1539 分开。B6 #20 实际是 DROP EVENT IF EXISTS q，普通 DROP 单独列为新变体。预置 t 一行，删除不存在的同名事件失败后 SELECT 读回原行，核限定名与同名表命名空间。B3 只保留候选，不做开关操作。
7. **整批一致性**。同步 README、3 篇主题、branches、index 和交接。历史按完整 run、连接、seq 列入 scope，next_check 只写独立设计，去除原步骤号、占位值和“按实际”。每个可操作组有初态、单因素变更、诊断时点、具体读回与仅本组清理。保留 5 behavior、15 observed、1 candidate，所有定义者脱敏。仅静态资料，不运行 SQL、启动调度器、修改全局或权限。交接最后写。审查方按[预检](precheck.md)复跑结构、冻结、E04/audit_refs.py 及七组语义检查。
