# E15 · MySQL 8.0.22 字符集设置与两个 SHOW

[计划](../PLAN.md) · [映射](step-map.jsonl) · [静态对账](inventory.log)。管理语句从常用字符集开始，按以下五项交付。

1. SET CHARACTER SET、SHOW CHARACTER SET、SHOW COLLATION 各 5 分支。14 observed、1 candidate，6 个运行、105 次引用、95 步，criteria_steps 全空。原分支不变。按原 run#seq、conn、errno、关键行与诊断逐条写入 scope 和正文，明确上下文与直接证据。大结果标明列、行数、判别样例、精确定位和限度，无需粘贴大表。禁止复制账号、主机、定义者、授权、权限操作或实例信息。G2/g2-batch2 #22–28 及 R4/binlog-priv 仅脱敏历史和缺口，两 SHOW 的 B5 只记调用结果与边界，不写操作，不把调用行数推为权限结论。
2. README 给 LLM 查全量的入口，链接到 sprint8022/work/evidence/R4/charset-collation.json，按 steps 中 seq=4 与 20 的 columns、rows 取全量，不能把 seq 当数组下标。两个主题页互链。4 列、7 列逐列与 INFORMATION_SCHEMA 映射，给按字符集名、排序规则名和 ID 的无序比对、唯一性、默认项双向对账和差集判定。现有 #4/#20 快照 41/272，41 个默认值一一对应，PAD SPACE 222、NO PAD 50，utf8mb4 子集 75 和 NO PAD 49。#16、28–30 计数不证明逐行等价。不要把特定快照当成所有实例的固定判据。
3. SET CHARACTER SET 区分 CHARSET 别名、引号、DEFAULT、未知、禁止作为客户端与 SET NAMES，联查 M2R1。G1/set_show #20–27 当前库 latin1，client/connection/results 和 collation_connection 分开，#28–29 前后相同不能证明发生了变化，#30 1115 不证明无副作用，#32 无后继绑定。新设计预先给定独占测试库和专用连接、库默认与会话初态、驱动协商边界，逐步查四变量与库默认，设置不同前值对照 DEFAULT，错误后查残留。仅用会话级文本，不改全局。B5 保留未验候选，权限仅前提，不臆造错误码。
4. SHOW CHARACTER SET 对照别名、LIKE 与 WHERE、大小写、尾空格、Maxlen、带空格的列名、utf8 与 utf8mb3 显示、空集、未知列和非法语法，区分 1054/1064。SHOW COLLATION 覆盖 Default 引用与空串、Compiled、Sortlen、Id、二进制、PAD、LIKE 转义与 SQL 模式。特别核对 charset-collation-is #14–16 的尾空格、大小写，不能用目标排序规则的 PAD 解释元数据比较。supp #27/28 错在 CHARSET_NAME，改用 CHARACTER_SET_NAME。按具体证据区分计数、空行、无结果、错误和诊断。
5. 两 SHOW 的 B1–4 与 SET B1–4 正文和 next_check 同步写独立未执行 SQL 文本、正负或边界、单因素、初态、预期、即时诊断、后置读回、异常停止与清理。只读查询无对象收尾可说明理由。设置实验仅独占无事务新会话，记录初态并隔离各组。排除后续版本显示变化，注明来源和待验。不要执行示例，不创建账号或扩写权限流程。交接前逐段核实 SQL 和预期一致。
