# 第 59 轮 D03b · MySQL 8.0.22 独立审查

**需返修，未合入。** [交接](../../../../breadth-work/handoff/d03b.md)、[16 文件摘要](delivery.sha256)一致。[静态检查](check.log)通过 12 主题、79 分支、100 个链接，1394/1394 冻结项不变。已读每个主题的独立用例，按[步骤表](step-map.jsonl)核历史和判据。不运行 SQL 或数据库。

## 必改

1. IN-SUBQUERY 第 38–49 行与 B1、B2、B7。外层按 id 的 x=10,20,NULL,40，内层 10,NULL,30。IN 逐项 T,U,U,U，NOT IN 为 F,U,U,U，WHERE 分别只留 1 和无行。匹配兼 NULL 的 NOT IN 是 FALSE。内层过滤 NULL 才保留 2、4。NOT EXISTS 按等值条件保留 2、3、4。空集和仅 NULL 另列，保留投影与 WHERE 双重判据。对照 in-subquery #26–30。in #24 为列数 1241，#25 是 IN 子查询 LIMIT 报 1235，#26 行构造成功，#29 ANY 常量列表 1064。不能写行构造报 1235。
2. QUANTIFIED-SUBQUERY 第 38 行起。单列 u(v) 必须写 VALUES (10),(NULL)。10 = ANY 真，10 = ALL 未知，但 10 <> ALL 和 10 NOT IN 都是假。10,20,NULL 对该集的 > ALL 依次 F,U,U。补 SOME、全 NULL、空集和否定位置对照，列出逐行值和保留集合，删除“11?”。仅 = ANY 对应 IN，<> ALL 对应 NOT IN。quantified-subquery-variation #27–29、31 分别 1241、1235、1064、1241。
3. ROW-SUBQUERY 第 41 行。按现有种子 (a,b)>(1,5) 对 id=1..4 为 F,T,T,U。id=3 的 (2,NULL) 第一列已决定为真，应返回 2、3。另加 (1,NULL) 第二列才决定时对照。区分相等、NULL 安全相等、字典序。row #14、15、18、19、22 与 row-subquery #41、42、44 单列，=ANY 的成功不能外推 >ALL。
4. EXISTS-SUBQUERY 的 u 主键 1 重复，改 (1,1),(3,1),(2,2)，保留 k 重复。核 EXISTS 只返回外层 1、2 各一次，反连接 3。exists-subquery #33–36 的 COUNT、HAVING、LIMIT 0、1 结果分开。CORRELATED-SUBQUERY 的 v、w 改 VARCHAR，避免 INT 写字母。遮蔽与改名给两条能区分的完整 SQL，核双层 EXISTS 及 HAVING 返回的计数。保存并恢复真实 optimizer_switch。
5. UNION 一列五行却 INTO 两变量，不能证明两行错误。B4 只绑 r1-union #26 的 SELECT 1 UNION SELECT 2 INTO @u 报 1172。另列单行成功和列数 1222。列名取首块，类型综合各块，区分数值和字符串合并、重复次数、ALL 与 DISTINCT 混合范围、局部和全局排序。无全局 ORDER BY 不固定顺序。
6. WITH-RECURSIVE 的新示例和 B5/B7 next_check 必须去掉无终止递归。历史 r1-with-recursive #26 的 3636 仅作静态引用，禁止引导执行。以独立计数列作终止条件，字符串截断不得阻止终止。低深度与超时双限并恢复保存值，禁止固定恢复 1000。深度 10、n<100、外层无序 LIMIT 3 不能承诺 1,2,3。改为 n<5、外层 ORDER BY n LIMIT 3，并区分 #8 递归内部 LIMIT 2。B3 #15 严格 1406 与 CAST 正例、B4 #17 聚合 3575、B10 #38 列数 1222 分开。B7 #32–34 的 LEFT JOIN 右侧 3636 仍为观察。
7. SUBQUERIES、WITH、CORRELATED 的写入用例补完整初态、显式事务、每次写入响应后立即 SHOW WARNINGS，再读目标和未命中行、ROLLBACK 后再核。去掉 PostgreSQL 草稿注释。WITH B5 r1-with #28 只证成功，#29 或 missing-four #81 的读回只作观察。另给先后引用 CTE 正反例，未知列 y 并非前向引用。SCALAR 保留零行、NULL、1242 与 1241 正确对照，补 B3 长度、类型、可空性，区分空表和无分组聚合。
8. DERIVED 的普通聚合 JOIN 没有外层引用。另给同层前表引用失败、外层查询块相关和合法 LATERAL 对照，B1 的 1248、1353、B3/B4 的两条 1109 按实句。LATERAL 缺别名例去掉对不存在 d.w 的投影，直接用 lateral-derived #17 原句。#13、14 两个方向 1054 单列，左连接保留第三行 NULL，EXPLAIN 不证明性能或执行结果。
9. 全部 35 个 observed 的独立预期具体到结果、错误或可判断的不变量。不能只写“逐项给出”“按实际”或摘抄历史。保持 748 关联、168 个 criteria_steps 引用和原 citation，其中 CORRELATED B4 虽是 observed，仍关联 correlated #15–18 四个开关检查，不能称无关联，更不证明计划改写。67 条关联同时有 expect_rows 与 expect_errno，在同一条记录完整展示，避免丢失字段。逐处同步 README、正文、索引、分支与交接。历史仅作证据，不能把多 run 初态拼成执行顺序。

只写全新完整替代目录 breadth-work/d03br1/ 及最后的交接。复验时检查以上九组、原件摘要、结构和冻结。不得改旧交付、判据或调度。
