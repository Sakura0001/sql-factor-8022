# 第 66 轮 M2R1 · MySQL 8.0.22 独立复核

[原交接](../../../../breadth-work/handoff/m2r1.md)与桌面末轮一致。[14 文件清单](delivery.sha256)及[结构检查](check.log)通过 10 个主题、65 个分支和 104 条链接。原稿部分表述仍会产生错误判据，按计划由验收方另写[修订阅读版](../../../../docs/sql-8022/core/m2r1/README.md)，只验收修订版。未运行 SQL、交付代码或实机测试。交付和历史证据未改。

## 独立处理

对照[上轮问题](../M2/assessment.md)、[差异表](interim.md)及[原步骤定位](../M2/step-map.jsonl)，本轮交付保留了索引语法和 EXPLAIN 格式修正，以下内容仍需修正或明确。修订版独立维护初态、历史范围及 next_check，正文和 JSON 同源。

- PREPARE 将值参数和操作符位置拆开。按 prepared-supp #31–32、41–42、49–50 定位准备结果。EXECUTE B4 把第 41 步无行集与第 42 步 SELECT @out 区分。B7 分开投影不变、列增加、计数增量与失败。B8 修正原 px() 调用。DEALLOCATE B5 在过程返回后分别核会话内未释放的 42 与显式释放后的 1243。
- SET 用不同初值对照错误残留。SET NAMES 在 latin1 默认库下区分 set_show #8 和 #23 的连接项，记录客户端字节与转换结果。全局、持久化及授权只列前提。
- SHOW WARNINGS 逐组重新触发，区分列表、总数、Note、连续诊断与工具干扰。SHOW ERRORS 纠正 showerrors #26 的两个计数变量，LIMIT 偏移不能返回这两个计数。未确认的环境差异须独立验证。
- SHOW CREATE TABLE 修正主键写法，区分定义和引擎实际状态。SHOW INDEX 按新种子五行检查两行索引可见性，不移植历史九行。EXPLAIN 将表结构、普通计划、ANALYZE 与独立行集核对分开。仅引用原无效连接边界。
- 15 个运行、625 条关联中只有 ps-basic #7、9、57 三个行集绑定。EXECUTE B1、B6 保持 behavior，其余 49 observed、8 pending、4 candidate、2 restricted 均保留。新增用例未验，不能用文档复核状态代替实测。

## 复查和回退

[回归](regression.py)逐条核等级、步骤、值、链接及高风险误写。[离线日志](verification.log)含重建一致性、早期批次、CLI、网页与冻结检查。[安装摘要](installed.sha256)仅在该时点适用。回退前确认无后续改动，保留原交接，用 before 下的 build.py、mechanism_review.py 恢复同名文件后运行 python3 -B docs/sql-8022/build.py 并核 before.sha256。只归档此次新增 session_cases.py 与 core/m2r1。如后批已接入，单独撤回本批配置，不覆盖后续修改。
