# MySQL 8.0.22 SHOW STATUS、SHOW VARIABLES（E24）

**任务标记**　`SQL8022-CORE-E24-530b95515dba`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E24 预检](../../reviews/breadth-8022/core-loop/E24/precheck.md) · [本批交接](../handoff/e24.md)

本批按 dispatch 只做 **2 主题 13 分支**：`SHOW STATUS`（5）、`SHOW VARIABLES`（8）。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未调用例程、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不写账号授权操作；不展示实例配置/原始状态值/身份/账号/授权/调用/线程/文件；系统行仅计数；状态 B5、变量 B8 仅脱敏历史与缺口。**

## 交付（仅 `breadth-work/e24/`）

- `README.md`（范围/名称集合、通配/转义、告警、单值聚合、唯一绑定、11 组设计边界）
- 2 主题：`topics/15.7-SHOW-STATUS.md`、`topics/15.7-SHOW-VARIABLES.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**13 行**）
- 交接：`breadth-work/handoff/e24.md`

## 计数与来源

- 2 主题、13 分支：**11 observed、VARIABLES B3 pending、VARIABLES B7 behavior**；5 run/**134 引用/134 步**；**唯一绑定：`R6/show-variables #22` LIMIT 1 → errno=1064**（不转移 #23/#24/#44 或整分支）；按引用 124 成功、6×1064、2×1054、各 1×1109 与 1193；历史逐条保留 run/conn/seq/errno/形状/诊断级别与代码；原级/citation 保留。
- **11 组只读独立未执行设计**：STATUS B1–B4；VARIABLES B1–B7；**STATUS B5、VARIABLES B8 仅脱敏历史与缺口、无 SQL**。
- 全量输出仅列头/计数/非敏感集合差异；值只用**等价类、长度、相对变化、聚合数**；不导出配置值/原始状态值；不查身份/线程/账号/文件；历史 SET/FLUSH/写入/调用/初始化仅动作摘要、不重演。

## SHOW STATUS

- **两列 `Variable_name, Value`；默认/SESSION/LOCAL 为会话范围，GLOBAL 为全局范围**。
- **B1 范围/集合/聚合**：#5–8 默认/SESSION/GLOBAL/LOCAL **401/401/396/401 行**（仅计数/列头；默认=SESSION、默认=LOCAL 名称集合双向差集为空；GLOBAL 与默认差异记录；不硬编码）；#20–27 指标（`Com_select`/`Questions`/`Uptime`/`Compression`/`Aborted_connects` 的会话/全局）**不能用 `SELECT @@` 代替**；#42–45 各一行聚合：P_S.global_status **226**、session_status **231**、status_by_thread **60**、status_by_account **129**（**聚合数，不硬等同 SHOW 或推断原因**）；#46 `I_S.GLOBAL_STATUS` **1109**；G2 batch6 #79/#80 另一运行 401/396 行（仅计数）；#15 `1=0` 成功零行；#16 未知列 1054；#17 LIKE+WHERE 1064；#18 LIMIT 1064；#19 ORDER BY 1064。
- **B2 LIKE/WHERE/数值**：#10 `Threads%` 4 行；#11 `Com_select` 1；#12 `Innodb_buffer_pool_read%` 5；#13 `WHERE Variable_name='Threads_connected'` 1；#14 `WHERE Variable_name LIKE 'Threads%' AND Value>0` 3（数值条件）；#15 `1=0` 0；#16 未知列 1054；#17–19 1064；#47 `Com\_select` 1（转义；反斜线实传文本、受 SQL 模式影响）；#48 `COM_SELECT` 1（大小写按实际规则）；#49 `nosuchvar%` 0；指标不用 `SELECT @@` 代替；0 行与错误分开。
- **B3 工作负载/FLUSH 相对变化**：#28 写入、#29 `SELECT * FROM t` 2 行（历史动作/测试表数据，不重演）；#30 `Com_%` **174 行**（`Com_select` 是其中一个键；全量仅计数/列头）；#31 GLOBAL `Com_select`（相对读数）、#32 `FLUSH STATUS`（历史动作，不重演）、#33 SESSION `Com_select` **非零**、#34 GLOBAL `Com_select` **高于 #31**（仅相对关系；不展示原值）；**不推断因果或归零**；新设计只读前后采样，记录 SHOW/SELECT 检查本身干扰，不作固定增量断言。
- **B4 新旧名称**：#35 `%slave%` 5 行、#36 `%replica%` 6 行；#37 `Slave_running` 0 行、#38 `Replica_running` 0 行；两模式 5/6 行与两个精确样式零行分开；**不推断复制状态、新旧名称等价或版本替换关系**。
- **B5 权限/过程**：R5 #40/#41 与 G2 batch6 #18/#22–27 仅脱敏；形状 #18/#22/#23/#25/#26 无行集、#24 401 行×2 列、#27 396 行×2 列、#41 1 行×2 列；无新 SQL。

## SHOW VARIABLES

- **两列 `Variable_name, Value`；默认/SESSION/LOCAL/GLOBAL 范围**。
- **B1 计数与名称集合**：R6 #3 SHOW VARIABLES 575 行（仅计数/列头）；#4 P_S.global_variables 553；#5 P_S.session_variables 575；R6-2 #37 P_S session 名称 575、#38 SHOW VARIABLES 575、#39 SHOW GLOBAL 553；**#37 与 #38 名称集合相同；会话独有 22、全局独有 0；重复 0**；不导出配置值；不把 575/553 当所有实例固定值。
- **B2 通配/转义/空串/大小写**：`max_join_size` 默认/SESSION/GLOBAL/LOCAL 各 1 行；`%size%` 74/74 行；`max_connection_` 1（下划线通配）；`max\_connections` 1（转义）；`nosuchvar%` 0；`MAX_CONNECTIONS` 1（大小写）；`''` 0；R6-2 `max_connect_error_` 1、`max_connect_error\_` 0、`max\_connect\_errors` 1、`Sort_Buffer_Size` 1；反斜线实传文本、受 SQL 模式影响；大集合仅计数/列头，小集合名称+值不回放。
- **B3 pending（WHERE）**：`Variable_name='autocommit'` 1；`'AUTOCOMMIT'` 1；`LIKE 'max_conn%'` 2；`name='max_connections' AND Value>100` 1（数值条件）；未知列 1054；`IN ('autocommit','sort_buffer_size')` 2；`name='sql_mode' AND Value LIKE '%STRICT%'` 1（字符串过滤）；**数值/字符串过滤与 1054 均不能升级**；新设计只读只作未验候选。
- **B4 会话/全局分歧（c1/c2 拆分）**：R6 #25 SET SESSION `autocommit`（历史动作）、#26/#27 会话范围、#28 全局范围；#29 SET GLOBAL `max_connections`、#30 GLOBAL、#31 c1 SESSION、#32 c2 SESSION、#33 c2 连接标识（不回放）；R6-2 #4/#7/#8 同值组 A；#5 SET GLOBAL `sort_buffer_size`；#6/#14/#20 同值组 B；#18/#19 同值组 C；#21/#22 P_S session/global 各自对应；#13 调用仅背景、**不推断 c2 重连**；**全局改变不等同已连接会话立即改变**；#21/#22 单独与对应范围比；原值只用等价类/相对/聚合；新设计只读 c1/c2 派生等式，不查连接标识/线程/账号、不调用/不 kill。
- **B5 超长值与告警**：两次 Warning **3090**（R6 #36、R6-2 #33 SET `sql_mode`，历史动作不重演）；`sql_mode` 可比长度 **363**（R6 #38、R6-2 #35/#36；值不回放）；**不能据此证明任意长度不截断**；#39 1054；G2 batch7 #36–38 `init_connect` 超长与复位仅脱敏背景、不展示内容。
- **B6 key cache/告警**：两次 Warning **1287**（R6 #40、G2 #39 SET key cache 变量，历史动作不重演）；R6 #41 `LIKE 'kc1%'` **0 行** vs #42 P_S `COUNT(kc1%)` **一行计数 0**（零行与一行计数 0 分开）；#43 `key_buffer_size` 1 行（值不回放，不同模式）；G2 #40 另一实例/模式 1 行（值不回放）。
- **B7 不支持子句/未知变量**：**#22 `SHOW VARIABLES LIMIT 1` → 1064（唯一绑定，仅该原句错误码）**；#23 `ORDER BY Variable_name` 1064、#24 `LIKE 'a%' WHERE 1=1` 1064、#44 `SELECT @@nosuchvar` **1193**——均**不绑定、不转移**；#23/#24/1193 与 SHOW 成功空集（如 `nosuchvar%` 0 行、`''` 0 行）分开。
- **B8 权限/过程**：G2 batch7 #20/#32–35 仅脱敏；形状 #20/#32/#33 无行集、#34/#35 各 575 行×2 列；无新 SQL。

## 11 组只读设计（STATUS B1–B4；VARIABLES B1–B7）

- 预置隔离会话 c1（B4 另用已知 c2）；**只用 SHOW/SELECT**，不 SET/FLUSH/写入/初始化/调用/等待/改配置/权限/全局；先读 `VERSION()` 与 `NO_BACKSLASH_ESCAPES` 派生布尔；**前后同一有序键清单**（STATUS：`Com_select/Com_commit/Questions/Uptime` 的 P_S 测试键；VARIABLES：`autocommit/max_connections/sort_buffer_size/sql_mode`）核对稳定；动态值另记。
- 全量输出仅列头/计数/非敏感集合差异；**不给无过滤配置值导出**；值只用等价类/长度/相对变化/聚合数；不查身份/线程/账号/文件/processlist；不展示连接标识（B4 用已知会话、仅派生等式）；每条非诊断语句单行、同连接紧跟一次 `SHOW WARNINGS`；负例后正例；观察干扰（SHOW/SELECT 自身影响计数）另记；异常复核并断开；权限仅前提。
- STATUS B1：默认/SESSION/GLOBAL/LOCAL 集合与计数、默认↔SESSION/默认↔LOCAL 双向差集、全局差异；P_S 聚合不硬等同 SHOW；`I_S.GLOBAL_STATUS` 1109；不用 `SELECT @@` 代替指标。
- VARIABLES B1：P_S session/global 名称集合去重/重复、session-only/global-only、SHOW 与 P_S 名称集合比对；不导出值。
- VARIABLES B4：c1 后 c2 顺序采 `@@SESSION.x = @@GLOBAL.x` 派生等式与 `SHOW SESSION/GLOBAL VARIABLES LIKE` 名称/行数（值不回放）；不执行 SET、不重演历史 max_connections/sort_buffer_size 改变、不查 CONNECTION_ID/PROCESSLIST/kill；全局改变与已连接会话立即改变不互推。
- VARIABLES B6：只读观察 `kc1%` 0 行、P_S 计数一行 0、`key_buffer_size` 1 行；不 SET、不触发 1287。
- VARIABLES B7：只读复现 LIMIT/ORDER/LIKE+WHERE/`@@nosuchvar` 四类负例并正例，记录实际、不升级绑定。

## 关联阅读与版本

- [E23R1 库名/打开表 SHOW](../../docs/sql-8022/core/e23r1/README.md)、[E22R1 例程状态 SHOW](../../docs/sql-8022/core/e22r1/README.md)、[E21R1 例程定义 SHOW](../../docs/sql-8022/core/e21r1/README.md)、[E16R1 表/列元数据](../../docs/sql-8022/core/e16r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)。
- 版本：8.0.22；STATUS/VARIABLES 两列；GLOBAL/SESSION/LOCAL；唯一绑定 #22；1064/1054/1109/1193；Warning 3090/1287；长度 363 不证明任意不截断；后续版本不纳入。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E24
```

```json
{"batch": "E24", "topics": 2, "branches": 13, "links": 34, "status": "structure_only", "files": 6, "evidence": {"observed": 11, "pending": 1, "behavior": 1, "error_no_rows": 1}}
```

`check.py` exit **0**；2 ID、13 分支、criteria（仅 VARIABLES B7 #22）、nodes/sections、34 本地链接全部通过；证据分类与预检一致（11 observed / 1 pending / 1 behavior；error_no_rows 1）。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；11 observed + B3 pending + B7 behavior 原级；唯一绑定 #22 1064；11 组只读新增未执行文本；状态 B5、变量 B8 仅脱敏历史/缺口。
- 不导出配置值/原始状态值/身份/账号/授权/调用/线程/文件；不把 575/553 当固定；不把 363 长度当任意不截断；不把零行与一行计数 0 混同；不把 P_S 聚合等同 SHOW/推断原因；不把 #33/#34 推因果或归零；不把 5/6 行与精确零行推断复制状态/版本替换；不把 #13 推 c2 重连；不把全局改变等同已连接会话立即改变；不把 #23/#24/#44 绑定；B3 不升级；B5/B8 不写操作；不复制手册；未提交推送；只新增 `breadth-work/e24/` 与 `handoff/e24.md`。
