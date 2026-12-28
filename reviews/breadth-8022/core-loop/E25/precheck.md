# E25 · MySQL 8.0.22 单引擎状态和引擎清单

1. 与 PLAN.md、step-map.jsonl 一致。15.7-SHOW-ENGINE 4 分支，15.7-SHOW-ENGINES 3 分支。3 运行 35 唯一步，6 observed，ENGINES B3 candidate 零引用，全无绑定。按运行、序号、连接、实际类别、errno、诊断级别及编号、行列形状核实，区分空串、SQL NULL、零行、无结果和未采集。23 成功含 6 零行，7×1064，3×1227，2×1286。历史成功或报错均不升级。
2. ENGINE B1 R4/show-engine #8 1×6 仅环境背景（除版本不展示值），#9 与小写 #13 INNODB STATUS 均为 Type,Name,Status 1×3，Name 空字符串，Status 非空仅作不透明字段。#14 MyISAM STATUS 0×3。#15 NOSUCHENGINE 与 G2/g2-batch4 #44 NDB 报 1286 限该环境。#16 无后缀、#17 STATUSX、#19 缺引擎、#20 EXTRA 各 1064。B2 #11/18/22/24/26 均 0×3，#18 PERFORMANCE_SCHEMA MUTEX，其余 INNODB MUTEX。#21/23/25 仅注明历史设置变化，禁止复做。不能推论永空或不支持。B3 #12 PERFORMANCE_SCHEMA STATUS 243×3（243 不同名称）与 #31 SHOW ENGINES 9×6 分开。不得摘录状态、内存值、身份、配置或诊断原文。
3. ENGINE B4 只记脱敏历史与缺口，不拟新操作。#27–29 CALL 1227 无结果，#30 2×1，G2 #39–42 背景、#43 1×3。不得从调用错误推论直接 SHOW 的权限或所需授权。
4. ENGINES B1 G1/admin #15 SHOW ENGINES、#16 SHOW STORAGE ENGINES 样本相同，9×6 Engine Support Comment Transactions XA Savepoints；#20 I_S.ENGINES 9×5 投影 ENGINE SUPPORT TRANSACTIONS XA SAVEPOINTS 无 COMMENT。分别查重、按引擎对齐、去 Comment 后双向差集与 NULL 安全比较，不依赖行序。该样本 InnoDB 为 DEFAULT、7 YES、FEDERATED 为 NO 且三能力均 SQL NULL。未观察 DISABLED，B3 保持候选。B2 #17 LIKE、#18 WHERE、#19 FROM 各 1064。
5. 除 ENGINE B4 外各一组独立未执行只读 SHOW/SELECT 设计。逐组写隔离无业务数据前提、8.0.22 版本、控制变量、前后相同有序限列 I_S.ENGINES 清单、正对照与恢复、清理断开。每条被测 SQL 单行，后面立即且仅一次 SHOW WARNINGS，预期与历史显式分离。仅本地判断形状，不保存未过滤状态输出。不得提供身份、授权、例程、实例变更、全局或配置操作。不得运行 SQL 或连接数据库。
