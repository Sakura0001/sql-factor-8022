# MySQL 8.0.22 核心因子 D03a：JOIN、SELECT、GROUP BY、锁定读、ORDER BY LIMIT、WHERE、WINDOW

**任务标记**　`SQL8022-CORE-D03a-c555f35f6c00`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [逐主题 CSV](../../reviews/breadth-8022/core-20261221/topics.csv) · [D03a 验收准备](../../reviews/breadth-8022/core-loop/D03a/precheck.md) · [本批交接](../handoff/d03a.md)

本批按 `reviews/breadth-8022/core-loop/PLAN.md` 执行 **D03a 七项**：`JOIN`、`SELECT`、`SELECT GROUP BY`、`SELECT LOCKING READ`、`SELECT ORDER BY LIMIT`、`SELECT WHERE`、`SELECT WINDOW`。**只做静态审查和文档，未运行 SQL/数据库、未执行页内示例、未改旧稿/证据/审查/调度、未复制手册正文、未提交推送。**

## 交付文件（仅 `breadth-work/d03a/`）

- `README.md`
- 7 主题：`topics/15.2-JOIN.md`、`15.2-SELECT.md`、`15.2-SELECT-GROUP-BY.md`、`15.2-SELECT-LOCKING-READ.md`、`15.2-SELECT-ORDER-BY-LIMIT.md`、`15.2-SELECT-WHERE.md`、`15.2-SELECT-WINDOW.md`
- `index.jsonl`（7 行）、`branches.jsonl`（**55 行**）
- 交接：`breadth-work/handoff/d03a.md`

## 计数与证据分类

| 主题 | 稳定 ID | 原分支 | observed |
|---|---|---:|---:|
| [JOIN](topics/15.2-JOIN.md) | `15.2-JOIN` | 9 | 0 |
| [SELECT](topics/15.2-SELECT.md) | `15.2-SELECT` | 7 | 4 |
| [SELECT GROUP BY](topics/15.2-SELECT-GROUP-BY.md) | `15.2-SELECT-GROUP-BY` | 7 | 4 |
| [SELECT LOCKING READ](topics/15.2-SELECT-LOCKING-READ.md) | `15.2-SELECT-LOCKING-READ` | 9 | 7 |
| [SELECT ORDER BY LIMIT](topics/15.2-SELECT-ORDER-BY-LIMIT.md) | `15.2-SELECT-ORDER-BY-LIMIT` | 7 | 5 |
| [SELECT WHERE](topics/15.2-SELECT-WHERE.md) | `15.2-SELECT-WHERE` | 8 | 0 |
| [SELECT WINDOW](topics/15.2-SELECT-WINDOW.md) | `15.2-SELECT-WINDOW` | 8 | 7 |
| **合计** |  | **55** | **27** |

- 28 behavior：19 含预期行、9 含错误码无行集；**27 observed**；无仅成功码/candidate/restricted。27 observed 全部保留等级，`next_check` 逐条给可独立判定对照。
- observed 清单：SELECT B4–B7；GROUP BY B1/B2/B3/B7；LOCKING READ B1–B7；ORDER BY LIMIT B2/B3/B5/B6/B7；WINDOW B1/B3–B8。
- 风险：LOCKING READ 高（双会话/锁/等待/清理）；JOIN、SELECT、GROUP BY、ORDER BY LIMIT、WHERE、WINDOW 中。全部 `document_checked`（静态核对，非行为验收）。

## 针对 precheck 的七组核对

1. **WINDOW**：B2 仅绑定未定义窗口 `OVER nosuch` 的 3579；合法命名窗口 `WINDOW w AS (...)`、内联等价分别设计（不是 B2 绑定）；同分区 `(1,1,10),(2,1,20),(3,2,5)`：`SUM(v) OVER ()`=35；`ORDER BY k` 默认 RANGE 帧=30,30,35；唯一 `ORDER BY k,id ROWS`=10,30,35；显式 RANGE 仅 k 同值同帧 vs ROWS 唯一序对照；外层 `ORDER BY id` 不改变窗口顺序；显式 ROWS 唯一 k,id；NULL/第二分区/空集；B4（GROUPS/EXCLUDE/IGNORE NULLS/FROM LAST/DISTINCT/嵌套）、B6（LAG/LEAD/NTILE 默认帧/偏移）、B5 位置、B7 名称解析、B8 DISTINCT 求值顺序均按 8.0.22 实际/观察。
2. **SELECT**：B2 仅 ALL DISTINCT 同现 1221、B3 仅 UNION 第二分支 HIGH_PRIORITY 1234；B1 行/列/表达式/去重/COUNT 与 #9 1064；B5 含 INVISIBLE 列表历史先 1064 后 1146，**不证明 SELECT \* 隐藏列**，8.0.22 不支持则记录 1064、单列版本排除；B4 子句次序与逻辑求值分开；B6 无 FROM 表达式列名/类型/行；B7 修饰符仅观察。
3. **WHERE**：B5 只绑定 `WHERE COUNT(*)` 的 1111；窗口函数/别名/未知列分别单列（3593/1054 等按 8.0.22 实际）；AND/OR/NOT 与 NULL 三值逻辑真值表枚举，区分表达式结果与过滤；B2 `=NULL`/`<=>NULL`/`IS NULL`；B4/B7 隐式转换/COLLATE/除零/真值/警告；B6 `=` 与 `NOT IN` 含 NULL 三值逻辑；B8 LIKE `%/_`/转义/排序；行/警告不丢弃。
4. **JOIN**：ON vs WHERE 外连接保留行、多重匹配、NULL 键、左右未匹配、USING 合并列；B1–B4/B7/B9 行集按多重集/列；B5 多 JOIN/逗号+JOIN/缺 ON 的 1054（#22/#23/#26）；B6 `PARTITION(p0/p1)`、未知 p9 1735、索引提示/派生表（提示/计划不硬判）；B7 FULL OUTER JOIN 1064、NATURAL 无共同列 1064、USING 未知名 1054、无 ON 1064、重复/别名 1066（#30–34）；B8 同名列未限定 1052；B9 反连接按原种子（#38 绑定空集，不混新种子）。
5. **GROUP BY**：B4 只绑 `GROUP BY v ASC` 的 1064；B5 `HAVING id>1` 1054 与 B6 `SELECT 非分组列` 1055 分开；固定/恢复 ONLY_FULL_GROUP_BY；ROLLUP 用 `GROUPING(k)` 区分实际 NULL（0）与汇总 NULL（1）；`(NULL,7)` 种子；无 ORDER BY 不要求隐含排序；B1/B3/B7 观察位置/别名/GROUPING SETS/CUBE 按 8.0.22 实际。
6. **ORDER BY LIMIT**：B1 同值（v=11×2）不保证顺序；唯一键稳定分页 `ORDER BY id LIMIT 2 / OFFSET 2 / OFFSET 4` 得 `(1,2)/(3,4)/(5,6)`、无重叠；`ORDER BY v,id` 稳定；并发变动快照前提另列；B4 只按原语句绑 1064，字面量/参数/偏移/溢出单列不泛化；B2/B3/B5/B6/B7 观察多键/COLLATE、LIMIT 三写法/偏移、子查询/UNION/ROLLUP 位置、max_sort_length、上界/溢出/非法类型/OFFSET 边界。
7. **LOCKING READ**：B7 观察的 1205/3572/SKIP LOCKED 不升级；双会话：索引/隔离级别/锁范围/初始提交/未锁 2/3/等待上限/释放重试/显式回滚；c1 `FOR UPDATE` 锁 id=1；c2 NOWAIT（按实际 3572）、普通等待（限时 1205/等待）、SKIP LOCKED（按实际读未锁行，不写死 0 行）、FOR SHARE；c1 提交/回滚后释放、c2 重试成功；另无竞争对照、等值点查与范围/表锁分开、无权限只标锁观测前提；B8/B9 无竞争行/空集/语法边界不证明争用；B1–B6 语法/OF/子查询/CTAS/UNION/诊断按 8.0.22 实际。

## 证据与判据规则

- `branch_id`、`citation`、`criteria_steps` 逐行照录 W00；55 行无增删/重复；27 observed 保留等级，`scope`/`gap`/`next_check` 逐条具体；不把历史观察写成当前结果或已绑定判据。
- 诊断紧接目标语句；先读响应/行/错误，再读表；需要额外读取另开等价初态；无 ORDER BY 不保证顺序、同值不保证稳定、窗口外层顺序不改变窗口帧；行集按多重集/列名/列序；锁定读双会话写明时序/超时/回滚/释放/清理。
- 本批未运行数据库；历史证据不是新实测；页内 SQL 是待验证设计；补充预期标独立/未验，不升级；不复制手册正文。
- 版本 8.0.22；8.0.46 手册含后续内容不直接采用；`GROUPING SETS/CUBE`、`GROUPS/EXCLUDE/IGNORE NULLS/FROM LAST`、8.0.22 不支持 `FULL OUTER JOIN`/`GROUP BY ASC` 等按实际/版本边界。