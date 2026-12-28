# E25 第 114 轮独立审查 · MySQL 8.0.22

**结构通过，内容需 E25R1 返修。** 保留原稿，不接入阅读版。初稿在桌面完成前有变更，旧校验隔离在 in_progress，以下仅针对 14:36 完成后重新取样的 [最终清单](delivery.sha256)。原先 ENGINE B4 缺口误标 candidate 已由作者改回 observed，不重复派。

[结构与冻结](check.log)通过 2 主题、7 分支、34 链接、6 文件、1394 冻结项。[原始证据复核](audit.log)按目录核 3 运行 35 步、6 observed，唯 ENGINES B3 candidate 零引用，绑定与原始预期均为零。23 成功含 6 零行，12 个错误诊断均与错误码对应。拼写告警按整页扫描，三个提示来自同一页。[设计筛查](design.log)核 6 组共 72 对语句和即时诊断、前后五列清单。通过仅指静态结构，未执行候选 SQL 或脚本，未连接数据库。

- ENGINE 的 R4 #9/#13 返回同类三列，Name 空串、Status 非空。#14 和五次 MUTEX 是成功零行。#12 为 243 行且 Name 各异。#15 与 G2 #44 仅证明本次 1286，#16/#17/#19/#20 为 1064。#27–29 的 1227 与 G2 #43 的成功均属调用路径。B4 只保留脱敏记录，无新增操作。
- ENGINES 的 G1 #15/#16 各 9 个不同引擎，按名称对齐六列相同。去注释后与 #20 的有序五列查询双向相等，FEDERATED 三个能力字段都是 SQL NULL。#17–19 为普通写法三个 1064，不能充作 STORAGE 过滤实测。

## E25R1 五项修正

1. 两页第 20 行把 G1 #20 选出的列当成表定义。[官方 ENGINES 字段表](https://dev.mysql.com/doc/refman/8.0/en/information-schema-engines-table.html)含 COMMENT。明确完整六列与本次五列投影，后者主动省略 COMMENT。只有 ENGINE 是本次对齐键，先分别查重，再比双向键差及每键其余四字段，保留 NULL 安全比较。两种 SHOW 的六列可在本地逐字段比较后丢弃原文，不能仅凭 Comment 等长判相同。
2. ENGINES B1/B3 设计把 9 行、7 YES、1 NO、0 DISABLED 及具体引擎写进预期。全部移至历史参考，改用前后稳定的当次清单作参照，按 SUPPORT 各组计数及键集重新计算，零行与 COUNT 的一行零分开。区分 NO 和 DISABLED 的含义。B3 仅本分支零引用，不能否认 B1 的清单历史。默认引擎派生布尔不保证清单组成。
3. ENGINE B1–B3 将 0 行、243、9 和 NDB 1286 限定为历史或明确环境条件。新设计须按引擎可用性分流，NDB 若可用则跳过该负例，未知名也须先确认。监控开关的 NULL 标志不能证明 MUTEX 必空，按三列结构与实际行数判定，不能固定为零。Name 空串及非空 Status 限定具体样本。按[官方 SHOW ENGINE](https://dev.mysql.com/doc/refman/8.0/en/show-engine.html)仅列既有 PROCESS 为直接语句前提，禁止写授权操作，也不从 B4 推断。
4. ENGINES B2 的 STOWAGE 改成 STORAGE。按[官方 SHOW ENGINES](https://dev.mysql.com/doc/refman/8.0/en/show-engines.html)区分语法不含过滤、普通形式实测三次 1064、STORAGE 负例待测。两页摘要、版本节、README、scope、gap、next_check 和交接须一致。手册说明与 8.0.22 实测分别标记，不新增绑定。
5. 将重复的通用 gap 改为各分支的具体遗漏。每个只读场景单独说明控制量、判据和意外结果处理，预期错误后继续取诊断和正对照。保留现有六组独立设计、B4 无操作、版本及有序前后清单、即时诊断、清理和脱敏约束。所有文件先定稿，最后只写一次交接。

## 复验

新目录完整替代。运行 core-loop/check.py E25R1、E25/audit_refs.py e25r1、E25/design_review.py e25r1 和冻结检查，核原稿 SHA 与五项语义。抽查清单增减、出现 DISABLED、非空 MUTEX、NDB 可用时设计是否仍自洽。阅读版现有 136 主题与 963 分支不变，无需回退。
