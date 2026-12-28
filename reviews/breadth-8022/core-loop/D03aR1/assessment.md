# 第 58 轮 D03aR1 · MySQL 8.0.22 查询文档复核

[原交接](../../../../breadth-work/handoff/d03ar1.md)与[11 个文件](delivery.sha256)一致。[首轮七组问题](../D03a/assessment.md)重新逐项核对。[结构检查](check.log)通过 7 主题、55 分支和 75 个链接。19 个分支有行集，9 个有错误无行集，27 个 observed。未执行数据库或交付代码。

**经审查方本地修正后通过文档验收。** 交付表中的 91 项绑定 SQL 与判据已逐项查对，但文首仍有相反结论，多个初态标成不存在的第 1000000000 步，部分历史表只保留最前几行，观察类 next_check 常以待办代替可判定结果。保留原交付，另由 [query_review.py](../../../../docs/sql-8022/query_review.py) 生成[复核版](../../../../docs/sql-8022/core/d03ar1/README.md)。每个分支含独立对照和完整历史引用。读 history 时只用 bound=true 的 criterion 判定绑定范围。历史初态以原运行在目标步前的建表、会话及写入为准。各批例子只供设计。

- SELECT。r2-select #5–11 的重复列名、星号和隐式别名均已还原。ALL DISTINCT 1221 和 UNION 第二分支 HIGH_PRIORITY 1234 只限各自原句。8.0.22 不可见列建表失败不能推出星号投影行为。补子句次序、无 FROM、修饰符对照。
- WHERE。核 r1-select-where #3–5、13、20、23–26、28、30–37，s=0 与空串、二进制比较分开。补三个逻辑运算的真值和保留行。where-logic #27 聚合 1111 不外推至窗口及别名。
- JOIN。修正原文 ON 1=1 和 CROSS 带 ON 报错两处。r1-join #17 是等值，#35 成功得一行，#33 ON 和 USING 同写才报 1064。r2-join-extras #7–14 核 USING 与 ON 列宽，#21–26 保留重复次数，#30 全表，#41 核 1248。补 ON、WHERE 左右 id 对和 NULL 安全等值。
- GROUP BY。groupby-rollup #21 1064，#23 1055，groupby-having-unknown #6 1054 独立。补真实 NULL 与 ROLLUP 汇总 NULL 的计数、GROUPING 位、去重与模式恢复。
- WINDOW。window-unknown-name #6 的 n.val 负例只证 3579。补同投影分区 10,30,5 和不分区 10,30,35，默认 RANGE、显式 ROWS 同值两种顺序、NULL 和第二分区。window-basics #20–25 与 batch1-supp2 的 FROM LAST 位置不同。B4–8 保留观察。
- ORDER BY LIMIT。r2-order-by-limit #7 为 v+1，非初态。核 #11–13，补唯一排序键同值跨页。orderby-limit-subquery #7 单独核 1064，裸问号的历史错误与 SQL 预处理、整数上界另列。
- LOCKING READ。basic #7 值 20，variation #6 为 NULL、#12 1064。locking-concurrency #8–13 仅观察。统一 c2 持锁、c3 竞争，明确 1 秒锁等待、客户端上限、超时回滚与释放重试；等值跳锁空集和全表返回 2、3 分开。OF、子查询内外、CTAS 与集合语句分列。

[独立回归](regression.py)直接反查原 catalog 与 28 个 run 的全部 505 条分支步骤关联、91 个绑定、27 个观察分支，核正文及 966 个本地链接。首次比较把分隔空格计入用例正文，修正测试后全过。[最终记录](verification.log)包括[重建一致性](installed.sha256)、前批、221 模块、1043 条网页渲染、20 组 CLI 和网页查询、冻结 1394/1394、两版交付摘要。文档复核不代表并发时序、优化器选择或新增预期已在数据库复现。

回退时，若无后续变动，用 before/build.py 恢复生成入口，再重建并核 before.sha256。新增 query_review.py 与 core/d03ar1 可独立留存。若后续批次已接入，只撤本批注册和进度行再重建，勿覆盖后续内容。保留 D03a/step-map.jsonl 作为有摘要保护的重建输入，原证据不变。
