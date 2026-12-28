# MySQL 8.0.22 SHOW ENGINE、SHOW ENGINES（含 STORAGE）（E25）

**任务标记**　`SQL8022-CORE-E25-9bef4e270505`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E25 预检](../../reviews/breadth-8022/core-loop/E25/precheck.md) · [本批交接](../handoff/e25.md)

本批按 dispatch 只做 **2 主题 7 分支**：`SHOW ENGINE`（4）、`SHOW ENGINES`（含 `STORAGE ENGINES` 同义写法，3）。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未调用例程、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不展示状态正文、内存值、身份/授权/例程/配置/诊断原文；ENGINE B4 仅脱敏历史与缺口。**

## 交付（仅 `breadth-work/e25/`）

- `README.md`（三列/六列、空串与零行、SQL NULL、错误归属、五列投影双向差集、6 组设计边界）
- 2 主题：`topics/15.7-SHOW-ENGINE.md`、`topics/15.7-SHOW-ENGINES.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**7 行**）
- 交接：`breadth-work/handoff/e25.md`

## 计数与来源

- 2 主题、7 分支：**6 observed、ENGINES B3 candidate（零引用）**；3 run/**35 步**；全无绑定、`criteria_steps=[]`；按引用 23 成功（含 6 个零行）、7×1064、3×1227、2×1286；历史逐条保留 run/conn/seq/errno/形状/诊断级别与代码；原级/citation 保留。
- **6 组只读独立未执行设计**：ENGINE B1–B3；ENGINES B1–B3；**ENGINE B4 仅脱敏历史与缺口、无 SQL**。
- 不保存/摘录未过滤状态输出、状态正文、内存值、身份、授权、例程、配置、诊断原文；B4 不从调用 1227 推论直接 SHOW 的权限或所需授权。

## SHOW ENGINE

- **三列 `Type, Name, Status`**；`INNODB`/`MYISAM`/`PERFORMANCE_SCHEMA`/`NDB`；未知引擎 **1286**（限该环境）；缺引擎/无后缀/STATUSX/EXTRA 均 **1064**。
- **B1**：#8 `1×6` 仅环境背景（VERSION 8.0.22、innodb_version 8.0.22、三项监控变量 NULL、身份脱敏；**除版本不展示值**）；#9 `SHOW ENGINE INNODB STATUS` 与 #13 小写 `show engine innodb status` 均 **Type,Name,Status，1×3**，**Name 为空字符串**、Status 非空仅作不透明字段（不摘录正文）；#14 `MYISAM STATUS` **0×3**；#15 `NOSUCHENGINE` 与 G2 #44 `NDB` 报 **1286**（限环境，不推广）；#16 无后缀、#17 STATUSX、#19 缺引擎、#20 EXTRA 各 **1064**；#31 SHOW ENGINES 9×6 属引擎清单背景（不在 B1 引用）。
- **B2**：#11/#18/#22/#24/#26 均 **0×3**（#18 PERFORMANCE_SCHEMA MUTEX，其余 INNODB MUTEX）；#21/#23/#25 `SET GLOBAL innodb_monitor_*`（历史设置动作、值不回放、**禁止复做**）；**不能推论永空或不支持**；不摘录状态/内存/配置原文。
- **B3**：#12 `PERFORMANCE_SCHEMA STATUS` **243×3（243 个不同 Name）** 与 #31 `SHOW ENGINES` **9×6** 分开；仅计数/列头/名称唯一性，**不摘录状态、内存值、身份、配置或诊断原文**。
- **B4 仅脱敏**：#27–29 调用 **1227** 无结果、#30 **2×1**；G2 #39–42 背景、#43 **1×3**（Status 正文不回放）；**不得从调用错误推论直接 SHOW 的权限或所需授权**；无新操作。

## SHOW ENGINES / SHOW STORAGE ENGINES

- **六列 `Engine, Support, Comment, Transactions, XA, Savepoints`**；`SHOW STORAGE ENGINES` 为同义写法；**不支持 LIKE/WHERE/FROM（1064）**。
- **B1 样本**：G1 #15 `SHOW ENGINES`、#16 `SHOW STORAGE ENGINES` **样本相同、9×6**；#20 `I_S.ENGINES` **9×5**（`ENGINE, SUPPORT, TRANSACTIONS, XA, SAVEPOINTS`，无 `COMMENT`）；样本 **InnoDB=DEFAULT、7 个 YES、FEDERATED=NO 且三能力均 SQL NULL**；分别查重、按引擎对齐、**去 Comment 后五键双向差集与 NULL 安全比较、不依赖行序**；Comment 原文不回放（仅长度）；未观察 DISABLED；新设计按实测记录、不硬套样本。
- **B2**：`SHOW ENGINES LIKE 'Inno%'` 1064、`WHERE Support='DEFAULT'` 1064、`FROM d` 1064；**STORAGE 写法过滤为未验候选**，新设计按实记录、不预判；不摘录原文。
- **B3 candidate（零引用）**：未采集、无历史步骤；**未观察 DISABLED**；不推断不可用/不存在；新设计只读观察 SUPPORT 的 DEFAULT/NO/DISABLED 计数与键；**不安装、不启用、不改插件或配置**。

## 6 组只读设计（ENGINE B1–B3；ENGINES B1–B3）

- 逐组写明：隔离实例（无业务数据）、目标 **8.0.22**、控制变量（ENGINE：`innodb_monitor_*` 派生 NULL 标志；ENGINES：`@@default_storage_engine = 'InnoDB'` 派生布尔；不展示配置值）、**前后同一有序限列 `I_S.ENGINES` 五列清单**与计数/去重、正对照（INNODB STATUS 或 SHOW ENGINES/STORAGE ENGINES）、**恢复=无状态变更（以前后清单一致确认）**、清理（无对象创建）与断开。
- **只读**：只用 SHOW/SELECT；不调用/不等待/不建改删/不装启用插件/不改配置/权限/全局/例程；**每条被测 SQL 单行、紧跟且仅一次 `SHOW WARNINGS`**；负例后正例；**预期与历史显式分离**；**仅本地判断形状**，不保存未过滤状态输出；不摘录状态正文/内存值/身份/配置/诊断原文；异常复核清单并断开；权限仅前提。
- ENGINE B1：INNODB STATUS 1×3（Name 空串、Status 非空仅形状）、小写、MYISAM 0×3、NOSUCH/NDB 1286（限环境）、四类 1064、正例；不把 0 行/1286 推广。
- ENGINE B2：INNODB/PERFORMANCE_SCHEMA MUTEX 0×3、INNODB STATUS 正对照；不 SET/不复做监控设置；0 行不推永空/不支持。
- ENGINE B3：PERFORMANCE_SCHEMA STATUS 计数/去重（历史 243/243）与 SHOW ENGINES 9×6 分开；不摘录值。
- ENGINES B1：SHOW ENGINES/STORAGE 共同样本、I_S 五列对齐、去 Comment 五键双向差集、NULL 安全、不依赖行序；InnoDB DEFAULT、7 YES、FEDERATED NO+NULL；Comment 仅长度；不把样本当固定。
- ENGINES B2：三项 1064；STORAGE 过滤候选按实记录；正例 SHOW ENGINES。
- ENGINES B3：SUPPORT 计数/键（DEFAULT/NO/DISABLED）；未观察 DISABLED 不作不存在/不可用；不装启用插件。

## 关联阅读与版本

- [E24R1 状态/变量 SHOW](../../docs/sql-8022/core/e24r1/README.md)、[E23R1 库名/打开表 SHOW](../../docs/sql-8022/core/e23r1/README.md)、[E22R1 例程状态 SHOW](../../docs/sql-8022/core/e22r1/README.md)、[E16R1 表/列元数据](../../docs/sql-8022/core/e16r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)。
- 版本：8.0.22；SHOW ENGINE 三列；SHOW ENGINES 六列；I_S.ENGINES 五列；1286/1064/1227；空串 Name、非空 Status；0 行/243×3/9×6；FEDERATED NULL 三能力；DISABLED 未观察（candidate）；后续版本不纳入。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E25
```

```json
{"batch": "E25", "topics": 2, "branches": 7, "links": 34, "status": "structure_only", "files": 6, "evidence": {"observed": 6, "candidate": 1}}
```

`check.py` exit **0**；2 ID、7 分支、criteria（全空）、nodes/sections、34 本地链接全部通过；证据分类与预检一致（6 observed / 1 candidate）。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；6 observed + ENGINE B4 脱敏 + ENGINES B3 candidate 零引用；全无绑定；6 组只读新增未执行文本。
- 不摘录状态正文/内存值/身份/授权/例程/配置/诊断原文；不把 0 行推永空/不支持；不把 1286 推广；不复做监控设置；不从调用 1227 推直接 SHOW 权限/所需授权；不把 9 行样本当固定；不把 DISABLED 未观察当不存在/不可用；不把 SHOW ENGINES 1064 推 STORAGE 过滤必 1064；不装启用插件/不改配置/权限/全局；B4 不写操作；不复制手册；未提交推送；只新增 `breadth-work/e25/` 与 `handoff/e25.md`。
