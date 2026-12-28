# D03a · MySQL 8.0.22 查询路径验收准备

7 个主题、55 个原分支。19 个含行集，9 个有错误无行集，27 个 observed。逐条按原始 run 和 seq 对账。每条观察必须能独立判断结果，保持原等级。

| 主题 | 有行集 | 错误无行集 | observed |
|---|---|---|---|
| 15.2-JOIN | B1, B2, B3, B4, B5, B6, B7, B9 | B8 | — |
| 15.2-SELECT | B1 | B2, B3 | B4, B5, B6, B7 |
| 15.2-SELECT-GROUP-BY | — | B4, B5, B6 | B1, B2, B3, B7 |
| 15.2-SELECT-LOCKING-READ | B8, B9 | — | B1, B2, B3, B4, B5, B6, B7 |
| 15.2-SELECT-ORDER-BY-LIMIT | B1 | B4 | B2, B3, B5, B6, B7 |
| 15.2-SELECT-WHERE | B1, B2, B3, B4, B6, B7, B8 | B5 | — |
| 15.2-SELECT-WINDOW | — | B2 | B1, B3, B4, B5, B6, B7, B8 |

## 逐主题验收

1. SELECT WINDOW B2 是负例。R1/B-query/window-unknown-name 第 6 步引用不存在的 nosuch 报 3579，不能证明命名窗口正例。分别设计合法命名窗口、内联等价写法、未定义名称。以同分区 (id,k,v) 为 (1,1,10),(2,1,20),(3,2,5)，独立预期 SUM(v) 无窗口排序时全组 35，窗口仅按 k 排序时默认帧结果 30、30、35。显式 ROWS 加唯一顺序 k,id 得 10、30、35。另补显式 RANGE 和 ROWS 同一排序键下的对照，保留同值排序不确定性。外层 ORDER BY id 不能改变窗口顺序。加入 NULL、第二分区和空集。B4、B6 结合实际错误和 8.0.22 边界逐项列举。
2. SELECT B2 仅绑定 ALL DISTINCT 同现 1221，B3 仅绑定 UNION 第二分支 HIGH_PRIORITY 1234。B5 建含 INVISIBLE 列的表历史先报 1064，后续 1146 不证明星号会隐藏列。单列版本排除。B4 子句次序与逻辑求值分开。
3. WHERE B5 的 D/where-logic 第 27 步只绑定 COUNT(*) 用于 WHERE 报 1111，窗口函数、别名、未知列单列。AND、OR、NOT 与 NULL 用三值逻辑枚举，区分表达式结果与过滤结果。
4. JOIN 对比 ON 和 WHERE 过滤在外连接下的保留行，纳入多重匹配、NULL 键、左右未匹配及 USING 合并列。B5、B6、B7、B8 逐步核 1054、1735、1064、1052，明确失败的具体写法。无排序时按多重集对比，保留重复次数。
5. GROUP BY B4 只绑定 GROUP BY v ASC 的 1064。B5 HAVING id>1 的 1054 与 B6 选择未分组列的 1055 分开。固定并恢复 ONLY_FULL_GROUP_BY。ROLLUP 用 GROUPING 区分实际 NULL 与汇总 NULL，无 ORDER BY 不要求隐含排序。
6. ORDER BY LIMIT 对比同值排序不确定性与唯一键稳定分页，写出两页具体行和无重叠验证，另列并发变动的快照前提。区分字面量、参数、偏移写法和溢出。B4 只按原语句绑定的 1064 判断。
7. LOCKING READ B7 观察里的 1205、3572、SKIP LOCKED 不升级。双会话写明索引、隔离级别、锁范围、初始提交、未锁对照行、等待上限与释放后重试，分别设计 NOWAIT、SKIP LOCKED、普通等待，样例独立重置并清理。B8、B9 无竞争判据不能证明争用结果。

仅整理文档与既有证据。每条 next_check 给出可判定的行、列、错误、顺序条件及清理。诊断必须紧接目标语句。版本、权限和环境限制明确列出。
