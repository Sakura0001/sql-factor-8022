# MySQL 8.0.22 SHOW CREATE EVENT、SHOW EVENTS（E20）

**任务标记**　`SQL8022-CORE-E20-5eec5921de72`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E20 预检](../../reviews/breadth-8022/core-loop/E20/precheck.md) · [本批交接](../handoff/e20.md)

本批按 dispatch 只做 **2 主题 8 分支**：`SHOW CREATE EVENT`（4）、`SHOW EVENTS`（4）。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改事件/权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不写账号授权操作；定义/事件体不回放，身份/定义者/账户/授权/过程/实例脱敏；定义 B3 仅脱敏历史与缺口。**

## 交付（仅 `breadth-work/e20/`）

- `README.md`（7/15 列与 I_S.EVENTS 映射、分支速查、状态/时间/错误/脱敏边界）
- 2 主题：`topics/15.7-SHOW-CREATE-EVENT.md`、`topics/15.7-SHOW-EVENTS.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**8 行**）
- 交接：`breadth-work/handoff/e20.md`

## 计数与来源

- 2 主题、8 分支：**6 observed（CREATE B1/B2/B4；SHOW B1/B2）、2 candidate（SHOW B3/B4，无步骤/无历史）**；4 run/60 引用/57 去重步（R4/show-create-event #6/#12/#36 在 B4 复用）；**无绑定、`criteria_steps=[]`**；按引用：46 次成功（含 1 次空集：G1 #48 FROM nosuchdb 0 行）、5 次 1539、8 次 1064、1 次 1044；历史逐条保留；定义/事件体不回放；身份/定义者/账户/授权/过程/实例脱敏；原级/citation 保留。
- **7 组独立未执行只读设计**：CREATE B1/B2/B4；SHOW B1/B2/B3/B4；定义 B3 仅脱敏历史与缺口、无 SQL。

## 字段与键对照（SHOW ↔ I_S.EVENTS）

### SHOW CREATE EVENT（7 列，顺序固定）

| 列 | I_S.EVENTS | 说明 |
|---|---|---|
| `Event` | `EVENT_NAME` | 事件名；键 (EVENT_SCHEMA, EVENT_NAME)，库由当前库/限定名确定 |
| `sql_mode` | `SQL_MODE` | 创建时 SQL 模式 |
| `time_zone` | `TIME_ZONE` | 事件时区；与会话 `@@time_zone` 分开 |
| `Create Event` | `DEFINER`/`EVENT_DEFINITION` 等摘要（**不回放**） | 定义/事件体仅摘要；DEFINER 脱敏；单句/复合体结构按原始输出判读 |
| `character_set_client` | `CHARACTER_SET_CLIENT` | 创建时 client 字符集 |
| `collation_connection` | `COLLATION_CONNECTION` | 创建时连接排序规则 |
| `Database Collation` | `DATABASE_COLLATION` | 库默认排序规则 |

### SHOW EVENTS（15 列，顺序固定）

| 列 | I_S.EVENTS | 说明 |
|---|---|---|
| `Db` | `EVENT_SCHEMA` | 库名 |
| `Name` | `EVENT_NAME` | 事件名；键 (Db, Name) |
| `Definer` | `DEFINER` | 身份字段，**脱敏/不展示** |
| `Time zone` | `TIME_ZONE` | 事件时区；与会话时区分开 |
| `Type` | `EVENT_TYPE` | `ONE TIME` / `RECURRING` |
| `Execute at` | `EXECUTE_AT` | ONE TIME 非 NULL；RECURRING NULL（按预置记录） |
| `Interval value` | `INTERVAL_VALUE` | RECURRING 非 NULL；ONE TIME NULL |
| `Interval field` | `INTERVAL_FIELD` | RECURRING 非 NULL；ONE TIME NULL |
| `Starts` | `STARTS` | RECURRING 非 NULL；ONE TIME NULL（按预置记录） |
| `Ends` | `ENDS` | 可 NULL |
| `Status` | `STATUS` | DISABLED/ENABLED；本批预置均 DISABLED |
| `Originator` | `ORIGINATOR` | 实例/复制来源，**脱敏/不展示** |
| `character_set_client` | `CHARACTER_SET_CLIENT` | 创建时 client 字符集 |
| `collation_connection` | `COLLATION_CONNECTION` | 创建时连接排序规则 |
| `Database Collation` | `DATABASE_COLLATION` | 库默认排序规则 |

- **I_S 独有/补充字段**：`EVENT_BODY`、`EVENT_DEFINITION`（正文/定义，不回放）、`SQL_MODE`、`CREATED`、`LAST_ALTERED`、`LAST_EXECUTED`、`EVENT_COMMENT`、`DEFINER`（不展示）、`ORIGINATOR`（不展示）。**#36 实际 8 列**（EVENT_NAME,DEFINER,STATUS,ON_COMPLETION,EVENT_DEFINITION,CHARACTER_SET_CLIENT,COLLATION_CONNECTION,DATABASE_COLLATION）；新投影不取身份/正文（13 列），列数不同仅比可比字段。
- **键与对账**：SHOW EVENTS 键 (Db,Name)；I_S 键 (EVENT_SCHEMA,EVENT_NAME)；SHOW CREATE EVENT 仅 Event 名（库由当前/限定名归属）；按库+名做左右差集与同键字段差（STATUS/ON_COMPLETION/EVENT_TYPE/时间字段/字符集/排序规则/时区）；SHOW CREATE 的 `Create Event` 仅摘要，不与 I_S 正文全文相等；`sql_mode`/`time_zone` 可在 SHOW CREATE 与 I_S 同键比较（记录实际）。
- **时间**：`ONE TIME`（如 e_blk）Execute at 非 NULL、Interval value/field/Starts/Ends NULL；`RECURRING`（e_min/e_pres/e_cs/e_sm）Execute at NULL、Interval value/field 非 NULL、Starts 非 NULL、Ends NULL（按预置事件实际记录）；`Time zone` 为事件时区，会话 `@@time_zone` 单独记录；**时间基准未知不换算**；`LAST_EXECUTED` 记录是否执行（预置 DISABLED 预期 NULL）；`@@event_scheduler` 仅记录调度器开关，与事件 `Status`/是否执行分开。
- **错误/边界**：SHOW CREATE EVENT 缺对象/缺库 **1539**（含 mysql.e_min 的历史 1539、缺库名）；语法 1064；**R4/show-create-routine #62 为另一运行唯一一次 E_MIN 引用（1539），不能据此推断大小写敏感或同名事件已存在**；R4 #34 E2 1539 仅历史；同会话比较 E_MIN/E2 拼写按实际记录、不预断。SHOW EVENTS 语法负例：LIKE+WHERE、FULL、ORDER BY 均 **1064**；`FROM nosuchdb` 返回**成功 0 行空集**（不是 1049/1539），与定义事件缺库 1539 分开；存在空库 e20db2 0 行、无匹配 0 行；无默认库 1046 为候选预期。
- **环境/状态**：创建时字符集/连接排序规则/库默认排序规则/sql_mode 与查看时环境分开（B2：latin1 创建、ANSI_QUOTES 创建/双引号样式）；不虚构 SET/恢复步骤；历史启用（ALTER ENABLE）和删除（DROP）不重演；新设计**只读**，不新建/启停/改删事件、不改调度器/全局/权限/账号；**启用只描述历史或缺口**。

## 分支速查

| 分支 | 内容 | 要点 |
|---|---|---|
| CREATE B1 | 7 列、限定名、1539、语法 1064、单句/复合体、大小写拼写对照 | 7 列顺序；e_min/e_pres/e_blk 定义摘要；缺对象/缺库 1539；5 条语法 1064；同会话先核 e_min 存在→查 E_MIN/E2→再查 e_min，记录实际不预断；R4 routine #62 仅另一运行一次 E_MIN（1539）；G2 保留/删除前后；历史启用/删除不重演；只读 |
| CREATE B2 | 创建环境 vs 查看环境 | e_cs 创建时 latin1/latin1_swedish_ci；e_sm 创建时 ANSI_QUOTES/双引号样式；当前会话与库默认排序规则另列；#26–28 身份背景脱敏；#36 I_S 5 行 8 列（身份/正文脱敏）；不执行 SET/不虚构恢复 |
| CREATE B3 | 过程/身份背景 | 仅脱敏历史与缺口；R4 #38–42、G2 #42–46；#41 返回 1044；无 SQL |
| CREATE B4 | SHOW CREATE / SHOW EVENTS / I_S 对照 | #6/#12 前后 7 列；#35 列表 5 行 15 列；#36 I_S 5 行实际 8 列；按键差集；新投影 13 列不取身份/正文；事件时区与会话时区分开；#36 8 列非全部 I_S 列 |
| SHOW B1 | FROM/IN/LIKE/WHERE 与组合 | G1 #39–47：5 事件、FROM/IN、LIKE e% 2、WHERE Name=e1 1、FROM d LIKE e1 1、Status=DISABLED 2；新设计按预置 5 事件重算：e_% 5、e_m% 1、nomatch% 0、Name=e_min 1、Name=e_pres 1、Status=DISABLED 5、Type=ONE TIME 1；Definer/Originator 脱敏 |
| SHOW B2 | 边界/空集/负例 | #48 FROM nosuchdb 成功 0 行（非缺库错误）；存在空库 0 行、无匹配 0 行；LIKE+WHERE/FULL/ORDER BY 1064；补正例；与定义缺库 1539 分开 |
| SHOW B3 | candidate：无当前库/无权限 | 新连接不 USE、前后 DATABASE() NULL；`SHOW EVENTS` 预期 1046（待验）；FROM e20db 5、e20db2 0、e20_nosuch 0；权限仅前提 |
| SHOW B4 | candidate：状态与调度 | ONE TIME vs RECURRING 时间字段空值分布；Status/ON_COMPLETION/`@@event_scheduler`/LAST_EXECUTED 分开；不启停事件/不改调度器；只读 |

## 独立设计（7 组只读；B3 定义除外）

- 预置：e20db（5 个 DISABLED 事件：e_min/e_pres/e_cs/e_sm RECURRING、e_blk ONE TIME；e_cs 创建环境 latin1；e_sm 创建模式 ANSI_QUOTES）、e20db2 空、e20_nosuch 不存在；**全部事件 DISABLED、无并发**。
- 先查两库存在/可见、缺库不存在、`I_S.TABLES` 0、`I_S.EVENTS` 清单（含 STATUS/类型/字符集/模式）与 `@@event_scheduler`/`@@time_zone` 等配置，**不符停组**；每条非诊断语句独占一行，先保存脱敏返回，再同连接紧接一次 `SHOW WARNINGS`（诊断不递归、注释不产生孤立诊断），再独立读回；负例后查正常状态/正例；**只读**，不新建/启停/改删事件、不改调度器/全局/权限/账号、不写表；结束复核清单未变并断开；异常同样收尾。
- SHOW B3 新连接全程不 USE、前后 `DATABASE()` 为 SQL NULL；无默认库 1046 仅候选预期、记录实际。

## 关联阅读与版本

- [CREATE EVENT 阅读版](../../docs/sql-8022/ddl/15.1-CREATE-EVENT.md)、[ALTER EVENT 阅读版](../../docs/sql-8022/ddl/15.1-ALTER-EVENT.md)、[DROP EVENT 阅读版](../../docs/sql-8022/ddl/15.1-DROP-EVENT.md)、[D01bR1 DDL/视图](../../docs/sql-8022/core/d01br1/README.md)、[E18R1 库/视图定义 SHOW](../../docs/sql-8022/core/e18r1/README.md)、[E19R1 触发器 SHOW](../../docs/sql-8022/core/e19r1/README.md)、[E16R1 表/列元数据](../../docs/sql-8022/core/e16r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)。
- 版本：8.0.22；7/15 列；I_S.EVENTS 8 列投影（#36）与 13 列新投影；1539/1064/1044；ONE TIME/RECURRING；事件时区 vs 会话时区；`@@event_scheduler`；后续版本不纳入。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E20
```

```json
{"batch": "E20", "topics": 2, "branches": 8, "links": 43, "status": "structure_only", "files": 6, "evidence": {"observed": 6, "candidate": 2}}
```

`check.py` exit **0**；2 ID、8 分支、criteria（全空）、nodes/sections、43 本地链接全部通过；证据分类与预检一致（6 observed / 2 candidate；无绑定）。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；6 observed/2 candidate 原级；全无绑定；7 组只读新增未执行文本；定义 B3 仅脱敏历史/缺口。
- 不把 FROM 缺库 0 行当错误；不把定义侧 1539 当列表侧 1049；不把 #62 的 1539 推为大小写敏感/同名事件存在；不把 #36 的 8 列当全部 I_S 列；不把调度器开关当事件状态/执行；不把 CREATE 定义/事件体回放；不展示身份/定义者/账户/授权/过程/实例；不新建/启停/改删事件、不改调度器/全局/权限/账号；B3 不写操作；不复制手册；未提交推送；只新增 `breadth-work/e20/` 与 `handoff/e20.md`。
