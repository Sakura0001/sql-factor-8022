# E24 第 112 轮 · 状态量和系统变量需返修

[交接](../../../../breadth-work/handoff/e24.md) · [结构和冻结](check.log) · [历史核对](audit.log) · [设计筛查](design.log) · [预检](precheck.md)

MySQL 8.0.22。结构与引用通过，语义退回，不接入阅读版。2 主题、13 分支、34 链接、6 文件及冻结 1394 项通过。5 运行、134 不同步骤，11 observed、变量 B3 pending、B7 behavior。按引用成功 124，1064 六次，1054 两次，1109 与 1193 各一次。8 个成功零行。第一个快照采集时仍在生成，四个文件随后变化，已隔离在 in_progress/，末轮完成后重新检查，以本目录 delivery.sha256 为准。仅静态审查，未执行交付脚本和 SQL。

## E24R1 五项返修

1. **变量 B4 的两连接正例当前会报错。** @@SESSION.max_connections 不能用作布尔相等正例。独立旁证 sprint8022/work/evidence/R3/set-variable.json #43、44 和 G1/set_show.json #52、54 均为 1238。这里只用于纠错，不计入 134 步或绑定。SHOW SESSION 中可见不保证可用 @@SESSION 读取。两个会话均删除 max_connections、innodb_buffer_pool_size 的 @@SESSION 等式，后者也未获本批正例支持。改为按名过滤的会话/全局 SHOW，只比行数、名称和本地等价性，不导出值。autocommit、sort_buffer_size 保留派生等式，预置相同或不同会话条件分开，不硬判结果。每个会话单独标 -- c1、-- c2，各包含自己的版本和模式预检、前后同一有序四键清单、四项各自 SESSION/GLOBAL 观察及断开。现有预检在 c1、收尾在 c2，不能跨连接充当稳定性对照。明确顺序和异常处置。
2. **缩小新增查询范围。** STATUS B1 与变量 B1 不得在新增 SQL 中直接无过滤 SHOW，注释说不展示值并未限制查询。改用各作用域 WHERE Variable_name IN (...) 的非敏感同组测试键。全局名称集合用 P_S 仅投影名称或聚合，查重复，规范化后双向差集，考虑空值。限定键不能宣称证明全量 SHOW。STATUS #5/6/8 的名称集合相同，#6 相对 #7 独有 5，反向 0，核后补入历史。P_S #42–45 仅历史汇总，新设计不查 status_by_thread 或 status_by_account。保留 #46 缺表及正例。变量 B2 的 %size%、STATUS B3 的 Com_% 等大集合用仅名称或计数的替代设计，清楚标注替代观察范围及原语句历史，不增设全量值输出。
3. **通配、精确与变动条件。** STATUS B4 的 LIKE 'Slave_running' 和 LIKE 'Replica_running' 都含下划线通配，先前“精确样式”说法有误。保留 #37、38 实际模式和零行，新增两个 WHERE Variable_name = '…' 精确名称对照并按实记录。其他 LIKE 同理，区分 SQL 字面量、实传反斜线和模式条件。变量 B3 仍为 pending，不能无条件要求 Value>100、含 STRICT 都为一行。加 SELECT @@GLOBAL.max_connections > 100 和 @@SESSION.sql_mode LIKE '%STRICT%' 派生布尔，按键存在性及布尔值给出 0/1/缺失的预期。Threads、max_conn%、kc1% 也不能硬套历史计数。变量 B6 #43 与 G2 #40 同为 key_buffer_size 模式，区别为默认与 GLOBAL、不同运行，不能断言不同实例。
4. **判据分层和引用。** R6/show-variables #21、22、23、24、44 在原始记录均有 expect_errno 且命中，依次为 1054、1064、1064、1064、1193。只有 #22 是目录绑定，其他写“原运行错误码匹配，未绑定本分支”，不得写成原运行无判据。变量 B3 仍 pending，B7 仅该句 behavior，不新增 criteria_steps。保留 3090 与 1287 各两次。变量 B4 的 #33、B5 的 #39 不在映射中，删除或明示未计入背景。第二运行 B4 #8 为 c2 的 SHOW SESSION，并非默认写法。删去 #13 受限例程名，仅留背景形状和缺口，不推断重连。STATUS B5、变量 B8 继续仅脱敏记录。
5. **同步与采样。** 11 组各自写明只读预置条件、检查顺序、可见与采集前提、稳定键清单、逐句即时诊断、后续正例、异常及断开。动态值的变化只作观察。区分缺键、SQL NULL、零行和一行聚合值 0。验收前确认 README、两个主题、索引、分支和交接均为新批次，与 SQL 和证据一致。先完成全部文档与自检，最后一次写交接即停。禁止新增运行、权限或配置操作。

返修后重跑 check.py E24R1、冻结、E24/audit_refs.py e24r1 和 E24/design_review.py e24r1，再人工核查两连接、作用域、查询范围、判据和语义。筛查仅作提示。
