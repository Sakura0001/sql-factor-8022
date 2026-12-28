# 79 个核心主题完成后的交叉复核

[跨批检查](../check_core_reading.py)按目录稳定 ID 与每条原分支核对，[结果](after-core.log)为 79/79、645/645，判据引用 1173 次，去重后 159 个运行、1148 个步骤。399 个 behavior 也只证明已绑定的步骤，186 observed、41 pending、12 candidate、7 restricted 均未升级。阅读索引顶层 status 延用原始语句稿状态，复核内容按 core_review.topic_path 和 branches_path 读取。此为文档覆盖，不代表实机覆盖。

| 核心交叉点 | 已区分的结果与剩余边界 |
|---|---|
| SELECT INTO、EXECUTE B4 | 变量赋值与后续读取分开，单行、零行和多行重置哨兵。1172 后变量值不固定 |
| ALTER TABLE、SHOW INDEX B4、EXPLAIN | ALTER TABLE 改索引可见性后查两条列记录。统计、选用索引与实际行集分别核，不能用估算代替结果 |
| START TRANSACTION B4、SAVEPOINT、DEALLOCATE B5 | 区分过程块、触发器赋值、函数内保存点和会话中准备语句。过程返回不等于语句释放，E01 接续过程全生命周期 |
| SET NAMES、PREPARE、SHOW WARNINGS | 固定客户端字节与连接项。准备时参数上下文和执行时转换区分，目标诊断之前禁止工具自动查询。字符集与参数交叉仍待独立实测 |
| CALL、EXECUTE B6、SHOW WARNINGS B9 | LIMIT 的绑定不能证明 CALL 输出，先区分响应与 OUT 读回，再另组触发诊断。E01 核多结果集、异常处理与事务内写入 |

以 221 个语句主题为分母，尚有 142 个未进入核心复核。DDL 23 和 DML 6 优先。E01 取其中 6 个例程 DDL 和 CALL，其后剩 17 个 DDL、5 个 DML。先按使用场景核 DO、HANDLER、INSERT DELAYED、事件和空间参考系，再按环境前提分组处理导入、表空间、日志文件组、SERVER、实例与可加载函数。其他语句按 PLAN 分批去重。账号权限始终后置，仅保留前提。
