# MySQL 8.0.22 SHOW STATUS、SHOW VARIABLES（E24R1 完整返修）

**任务标记**　`SQL8022-CORE-E24R1-9d109004adf5`（E24 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E24 预检](../../reviews/breadth-8022/core-loop/E24/precheck.md) · [E24 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E24/assessment.md) · [本批交接](../handoff/e24r1.md)

本目录是 **E24 完整返修（E24R1）**：2 主题、13 原分支、11 组只读未执行设计；保留 11 observed、变量 B3 pending、B7 behavior；唯一绑定仍仅 `R6/show-variables #22`；历史逐条保留并仅作历史；不展示实例配置/原始状态值/身份/账号/授权/调用/线程/文件；状态 B5、变量 B8 仅脱敏历史与缺口。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未调用例程、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/e24/` 未改（`delivery.sha256` 6/6 OK）。

## 交付（仅 `breadth-work/e24r1/`）

- `README.md`（范围/键集/通配与精确、两连接、告警、单值聚合、判据分层、11 组设计边界）
- 2 主题：`topics/15.7-SHOW-STATUS.md`、`topics/15.7-SHOW-VARIABLES.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**13 行**）
- 交接：`breadth-work/handoff/e24r1.md`

## 计数与来源

- 2 主题、13 分支：**11 observed、VARIABLES B3 pending、VARIABLES B7 behavior**；5 run/**134 引用/134 步**；**唯一目录绑定：`R6/show-variables #22` LIMIT 1 → errno=1064**；按引用 124 成功、6×1064、2×1054、各 1×1109 与 1193；8 个成功零行；原始 5 条 `expect_errno` 全部命中（#21/#22/#23/#24/#44 = 1054/1064/1064/1064/1193），**仅 #22 绑定**；原级/citation 保留。
- **11 组只读独立未执行设计**：STATUS B1–B4；VARIABLES B1–B7；**STATUS B5、VARIABLES B8 仅脱敏历史与缺口、无 SQL**。
- 全量输出仅列头/计数/非敏感集合差异；值只用**等价类、长度、相对变化、聚合数**；不给无过滤配置值导出；不查身份/线程/账号/文件；历史 SET/FLUSH/写入/调用/初始化仅动作摘要、不重演。

## SHOW STATUS

- **两列 `Variable_name, Value`；默认/SESSION/LOCAL 会话范围，GLOBAL 全局范围。**
- **B1 范围/集合/聚合**：#5–8 默认/SESSION/GLOBAL/LOCAL **401/401/396/401 行**；**#5/#6/#8 名称集合相同；#6 相对 #7 独有 5，反向 0**；#20–27 指标不用 `SELECT @@` 代替；#42–45 聚合 226/231/60/129（**P_S 仅历史汇总；新设计不查 status_by_thread/status_by_account**）；#46 `I_S.GLOBAL_STATUS` **1109**；G2 #79/#80 401/396（仅计数）；#15 `1=0` 0 行；#16 1054；#17–19 1064。
  - **新设计不直接无过滤 SHOW**：各作用域 `SHOW STATUS WHERE Variable_name IN ('Com_select','Com_commit','Questions','Uptime')` 限定四键观察；全量名称集合用 P_S 仅名称/聚合、查重复、规范化后双向差集（考虑 NULL）；**限定键不能宣称证明全量 SHOW**；**不硬编码 401/396 或 P_S 聚合数**。
- **B2**：LIKE/WHERE/Value 数值条件/通配/转义/大小写/精确对照；`Threads%` 4、`Com_select` 1、`Innodb_buffer_pool_read%` 5、`WHERE Variable_name='Threads_connected'` 1、`Value>0` 3、`1=0` 0、`Com\_select` 1（转义；反斜线实传文本、受 SQL 模式影响）、`COM_SELECT` 1（大小写按实际规则）、`nosuchvar%` 0；**Threads% 等计数按实测、不硬套历史**；0 行与错误分开。
- **B3**：#28 写入/#29 `SELECT * FROM t`（历史/测试表数据）、#30 `Com_%` **174 行**（`Com_select` 是其中一键）、#31 全局、#32 `FLUSH STATUS`（历史）、#33 **非零**、#34 **高于 #31**；**Com_% 大集合新设计用 P_S 计数替代**（标明替代范围与原语句历史，不输出全量值）；**不推断因果或归零**；新设计只读前后采样，记录 SHOW/SELECT 自身干扰，不作固定增量断言。
- **B4**：`%slave%` 5、`%replica%` 6；**`LIKE 'Slave_running'`/`LIKE 'Replica_running'` 中下划线为通配，先前把它当精确名称的说法有误**；保留 #37/#38 实际 LIKE 模式与零行，**新增 `WHERE Variable_name='Slave_running'`、`WHERE Variable_name='Replica_running'` 精确名称对照并按实记录（0/1/缺失）**；不推断复制状态、新旧名称等价或版本替换。
- **B5**：R5 #40/#41、G2 batch6 #18/#22–27 仅脱敏；形状无行集/401×2/396×2/1×2；无新 SQL。

## SHOW VARIABLES

- **两列 `Variable_name, Value`；默认/SESSION/LOCAL/GLOBAL 范围。**
- **B1**：SHOW VARIABLES 575、P_S global/session 553/575；#37/#38 名称 575、#39 553；**#37/#38 名称集合相同；会话独有 22、全局独有 0；重复 0**；不导出配置值；**新设计不直接无过滤 SHOW**：各作用域 `WHERE Variable_name IN (四键)` 四键限定 + P_S 名称/聚合/重复/双向差集/NULL；**限定键不能宣称证明全量 SHOW**；不把 575/553 当固定。
- **B2**：`max_join_size` 默认/SESSION/GLOBAL/LOCAL 各 1 行；`%size%` 74/74（**新设计用 P_S 仅计数替代，标明替代范围与原语句历史，不增设全量值输出**）；`max_connection_` 1（通配）、`max\_connections` 1（转义）、`nosuchvar%` 0、`MAX_CONNECTIONS` 1（大小写）、`''` 0、R6-2 `max_connect_error_` 1/`max_connect_error\_` 0/`max\_connect\_errors` 1/`Sort_Buffer_Size` 1；`WHERE Variable_name='max_connections'` 精确对照；**max_conn% 等计数按实测、不硬套历史**。
- **B3 pending**：`autocommit` 1、`AUTOCOMMIT` 1、`LIKE 'max_conn%'` 2、`name='max_connections' AND Value>100` 1、未知列 1054（**原运行错误码匹配、未绑定本分支**）、`IN` 2、`sql_mode`+`STRICT` 1；**不能无条件要求 Value>100、含 STRICT 都为一行**；新设计加 `SELECT @@GLOBAL.max_connections > 100` 与 `SELECT @@SESSION.sql_mode LIKE '%STRICT%'` 派生布尔，**按键存在性与布尔值给 0/1/缺失预期**，按实记录；只作未验候选，不升级。
- **B4 两连接 c1/c2**：**c1、c2 各自独立预检（VERSION()+模式派生）、同一有序四键清单（`autocommit/max_connections/sort_buffer_size/innodb_buffer_pool_size`）前后、四项各自 SESSION/GLOBAL 观察、收尾与断开；顺序 c1→c2；不跨连接充当稳定性对照**。
  - **不使用 `@@SESSION.max_connections`、`@@SESSION.innodb_buffer_pool_size` 布尔相等**（不可用/未验；旁证 R3 #43/#44、G1 #52/#54 均 1238；不计入 134 步或绑定）；两项只按名过滤 SHOW，**本地比等价性、不导出值**；`autocommit`、`sort_buffer_size` 保留派生等式；**预置相同/不同条件分开、不硬判结果**。
  - 历史：组 A（#4/#7/#8）、组 B（#6/#14/#20）、组 C（#18/#19）；**#8 为 c2 的 SHOW SESSION（非默认写法）**；#5/#17 SET 历史；**#13 历史例程调用仅背景形状、不推断 c2 重连（例程名不回放）**；#16 连接标识不回放；#21/#22 单独与对应范围比；**全局改变不等同已连接会话立即改变**；#33 不在映射、未计入。
- **B5**：两次 **Warning 3090**；`sql_mode` 可比长度 **363**（不证明任意长度不截断）；#39 不在映射、未计入；G2 #36–38 `init_connect` 仅脱敏背景、不展示内容。
- **B6**：两次 **Warning 1287**；#41 `LIKE 'kc1%'` **0 行** vs #42 P_S `COUNT(kc1%)` **一行计数 0**（零行与一行计数 0 分开）；**kc1% 0 行/计数 0 仅历史、不硬套，按预置与实测记录**；#43 默认写法、G2 #40 GLOBAL 写法，**同为 `key_buffer_size` 模式、区别默认/GLOBAL 与不同运行，不能断言不同实例**。
- **B7（behavior）**：**原始 #21/#22/#23/#24/#44 五条 `expect_errno` 全部命中（1054/1064/1064/1064/1193）；仅 #22 `SHOW VARIABLES LIMIT 1` 为目录绑定（仅该原句错误码）**；#23 ORDER BY、#24 LIKE+WHERE、#44 `SELECT @@nosuchvar` 均写“**原运行错误码匹配，未绑定本分支**”；#21 属 B3 pending（原运行匹配、未绑定）；不转移、不新增绑定；SHOW 空集与错误分开。
- **B8**：G2 #20/#32–35 仅脱敏；形状无行集/575×2；无新 SQL。

## 11 组只读设计

- 预置隔离会话 c1（B4 另用已知 c2）；**只用 SHOW/SELECT**，不 SET/FLUSH/写入/初始化/调用/等待/改配置/权限/全局；不直接无过滤 SHOW；先读 `VERSION()` 与 `NO_BACKSLASH_ESCAPES` 派生布尔；**前后同一有序键清单**（STATUS 四键；VARIABLES 四键）；动态值另记；观察干扰另记；每条非诊断语句单行、同连接紧跟一次 `SHOW WARNINGS`；负例后正例；异常复核并断开；权限仅前提。
- 全量输出仅列头/计数/非敏感集合差异；**不给无过滤配置值导出**；值只用等价类/长度/相对/聚合；不查身份/线程/账号/文件/processlist；不查 `status_by_thread`/`status_by_account`；不查连接标识；不把 P_S 聚合等同 SHOW 或推断原因；不把限定键观察当全量 SHOW 证明；不把零行与一行聚合 0 混同；不把缺键/ SQL NULL/零行混同。
- STATUS B1：P_S 名称/聚合、重复、双向差集（NULL 考虑）；各作用域限定四键；`I_S.GLOBAL_STATUS` 1109 后正例；不用 `SELECT @@` 代替指标。
- VARIABLES B1：P_S 名称/聚合、重复、session-only/global-only、NULL；限定四键各作用域；不声称证明全量 SHOW。
- VARIABLES B4：c1/c2 各自完整；autocommit/sort_buffer_size 派生等式；max_connections/innodb 仅 SHOW 本地等价性；不跨连接、不 SET、不调用/kill、不查连接标识。
- VARIABLES B6：只读观察 kc1%（按预置/实测，不硬套 0/0）、P_S 计数一行 0 与 SHOW 0 行分开、key_buffer_size 默认与 GLOBAL 各 1 行；不 SET、不触发 1287。
- VARIABLES B7：只读复现 LIMIT/ORDER/LIKE+WHERE/`@@nosuchvar` 并正例；仅 #22 绑定，其余原运行匹配未绑定；不升级。
- VARIABLES B2/B3/STATUS B3：大集合替代观察（`%size%`、`Com_%` 用 P_S 计数）、派生布尔（gt100/strict）与 0/1/缺失预期；原语句历史标明；不增设全量值输出。

## 关联阅读与版本

- [E23R1 库名/打开表 SHOW](../../docs/sql-8022/core/e23r1/README.md)、[E22R1 例程状态 SHOW](../../docs/sql-8022/core/e22r1/README.md)、[E21R1 例程定义 SHOW](../../docs/sql-8022/core/e21r1/README.md)、[E16R1 表/列元数据](../../docs/sql-8022/core/e16r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)。
- 版本：8.0.22；STATUS/VARIABLES 两列；GLOBAL/SESSION/LOCAL；唯一绑定 #22；1064/1054/1109/1193；Warning 3090/1287；长度 363 不证明任意不截断；两连接各自预检/收尾；限定键不证明全量；后续版本不纳入。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E24/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E24/audit_refs.py e24r1
python3 -B reviews/breadth-8022/core-loop/E24/design_review.py e24r1
python3 -B reviews/breadth-8022/core-loop/check.py E24R1
```

- `shasum`：E24 原件 **6/6 OK**，exit 0。
- `audit_refs.py e24r1`：**exit 0，无 inspect 项**；`PASS E24 134 refs/steps, 5 runs, 13 branches, 5 raw errno checks, 1 binding, 8 empty sets; session-only names 5 and 22, session/global equivalence and lengths checked`；`Screening only, review SQL and metadata independently 0 flags`。
- `design_review.py e24r1`：**exit 0**；`Screening flags 0 manual review required`。
- `check.py E24R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E24R1", "topics": 2, "branches": 13, "links": 35, "status": "structure_only", "files": 6, "evidence": {"observed": 11, "pending": 1, "behavior": 1, "error_no_rows": 1}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；11 observed + B3 pending + B7 behavior 原级；唯一绑定 #22 1064；11 组只读新增未执行文本；状态 B5、变量 B8 仅脱敏历史/缺口。
- 不导出配置值/原始状态值/身份/账号/授权/调用/线程/文件；不把 575/553 当固定；不把 363 长度当任意不截断；不把零行与一行计数 0 混同；不把 P_S 聚合等同 SHOW/推断原因；不把 #33/#34 推因果或归零；不把 5/6 行与两个 LIKE 零行推断复制状态/版本替换；不把 #13 推 c2 重连；不把全局改变等同已连接会话立即改变；不把 #23/#24/#44 绑定；B3 不升级；不用 @@SESSION.max_connections/@@SESSION.innodb_buffer_pool_size；不无过滤 SHOW；不查 status_by_thread/account；B5/B8 不写操作；不复制手册；未提交推送；只新增 `breadth-work/e24r1/` 与 `handoff/e24r1.md`。
