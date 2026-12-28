# MySQL 8.0.22 SHOW CREATE EVENT、SHOW EVENTS（E20R1 完整返修）

**任务标记**　`SQL8022-CORE-E20R1-82dd4dc9ee47`（E20 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E20 预检](../../reviews/breadth-8022/core-loop/E20/precheck.md) · [E20 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E20/assessment.md) · [本批交接](../handoff/e20r1.md)

本目录是 **E20 完整返修（E20R1）**：2 主题、8 原分支；历史逐条保留并仅作历史；7 组只读独立未执行设计；保留 **6 observed/2 candidate**、无绑定；三套事件样本分开；定义/事件体不回放，身份/定义者/账户/授权/过程/实例脱敏；**仅定义 B3 仅脱敏历史与缺口、无 SQL**（列表 B3 是无证据 candidate 但有只读设计）。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改事件/权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/e20/` 未改（`delivery.sha256` 6/6 OK）。

## 交付（仅 `breadth-work/e20r1/`）

- `README.md`（7/15/8/15 列映射、三套样本、分支速查、状态/时间/错误/脱敏边界）
- 2 主题：`topics/15.7-SHOW-CREATE-EVENT.md`、`topics/15.7-SHOW-EVENTS.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**8 行**）
- 交接：`breadth-work/handoff/e20r1.md`

## 计数、样本与来源

- 2 主题、8 分支：**6 observed（CREATE B1/B2/B4；SHOW B1/B2）、2 candidate（SHOW B3/B4，无步骤/无历史）**；4 run/60 引用/57 去重步（R4 #6/#12/#36 在 B4 复用）；**全无绑定、`criteria_steps=[]`**；46 次成功（含 1 次空集：G1 #48 FROM nosuchdb 0 行）、5 次 1539、8 次 1064、1 次 1044；原级/citation 保留。
- **三套样本分开，不搬用状态**：
  1. **G1/admin 样本**：仅 2 个事件 **e1、e2**（#41–44 各 2 行、#45–46 各 1 行、#47 2 行；不是 5 个）。
  2. **R4 #35/#36 五样本**：同名键 e_min、e_blk、e_cs、e_sm、e_def；**#35 中 e_min=ENABLED、其余四个 DISABLED**；**#36 五者均 NOT PRESERVE**；#35 为 15 列、#36 仅 8 列。
  3. **E20R1 新预置样本**：e_min、**e_pres（替代历史 e_def）**、e_blk、e_cs、e_sm 五个**均 DISABLED**，e20db2 事件数为 0；不搬用 R4 e_min ENABLED 或 G1 两事件计数。
- **历史动作与查询分开**：SHOW CREATE EVENT / SHOW EVENTS 保留脱敏目标与错误写法；真正 CREATE/ALTER/DROP 仅动作摘要（体/操作正文不展示）；#6/#12 摘要区分 DISABLE/ENABLE；#17 保留复合体结构标记；#10 mysql.e_min 仅受限背景（SQL 脱敏，1539）；历史启用/删除不重演；无新的 `mysql.`/`sys.` 查询。

## 字段与键对照

### SHOW CREATE EVENT（7 列，顺序固定）

| 列 | I_S.EVENTS | 说明 |
|---|---|---|
| `Event` | `EVENT_NAME` | 事件名；键 (EVENT_SCHEMA, EVENT_NAME)，库由当前/限定名归属 |
| `sql_mode` | `SQL_MODE` | 创建时 SQL 模式；可与 I_S 同键比较 |
| `time_zone` | `TIME_ZONE` | 事件时区；与会话 `@@time_zone` 分开 |
| `Create Event` | `DEFINER`/`EVENT_DEFINITION` 等摘要（**不回放**） | 结构（单句/复合体）、状态子句（DISABLE/ENABLE）、完成策略（PRESERVE/NOT PRESERVE）按原始输出判读；DEFINER 脱敏 |
| `character_set_client` | `CHARACTER_SET_CLIENT` | 创建时 client 字符集 |
| `collation_connection` | `COLLATION_CONNECTION` | 创建时连接排序规则 |
| `Database Collation` | `DATABASE_COLLATION` | 库默认排序规则 |

### SHOW EVENTS（15 列，顺序固定）

Db, Name, Definer, Time zone, Type, Execute at, Interval value, Interval field, Starts, Ends, Status, Originator, character_set_client, collation_connection, Database Collation ↔ I_S.EVENTS 的 EVENT_SCHEMA, EVENT_NAME, DEFINER（脱敏）, TIME_ZONE, EVENT_TYPE, EXECUTE_AT, INTERVAL_VALUE, INTERVAL_FIELD, STARTS, ENDS, STATUS, ORIGINATOR（脱敏）, CHARACTER_SET_CLIENT, COLLATION_CONNECTION, DATABASE_COLLATION。

### I_S.EVENTS 与对账

- **#36 实际 8 列**（EVENT_NAME, DEFINER, STATUS, ON_COMPLETION, EVENT_DEFINITION, CHARACTER_SET_CLIENT, COLLATION_CONNECTION, DATABASE_COLLATION；身份/正文脱敏），不是全部 I_S 列，也不是列表 15 列。
- **新 B4 投影 15 列**（不含身份/正文）：EVENT_SCHEMA, EVENT_NAME, STATUS, EVENT_TYPE, EXECUTE_AT, INTERVAL_VALUE, INTERVAL_FIELD, STARTS, ENDS, ON_COMPLETION, TIME_ZONE, SQL_MODE, CHARACTER_SET_CLIENT, COLLATION_CONNECTION, DATABASE_COLLATION；**与列表 15 列字段集合不同**（列表无 ON_COMPLETION/SQL_MODE/EVENT_SCHEMA，I_S 投影无 Definer/Originator/Db/Name 别名等）。
- **键与比较**：列表键 (Db,Name)，I_S 键 (EVENT_SCHEMA,EVENT_NAME)，SHOW CREATE 仅 Event 名（库由当前库/限定名归属）；按库+名做**双向差集**；同键比较 STATUS/EVENT_TYPE/EXECUTE_AT/INTERVAL_VALUE/INTERVAL_FIELD/STARTS/ENDS/TIME_ZONE/字符集/排序规则；`SQL_MODE` 对 SHOW CREATE 的 `sql_mode`；`EXECUTE_AT` 对列表 `Execute at`；**`ON_COMPLETION` 只与定义摘要中可见的完成策略对照（列表无此列）**；`Create Event` 仅摘要，不与 I_S 正文全文相等；身份/正文不取不展示。
- **I_S 独有/补充字段**：EVENT_BODY、EVENT_DEFINITION（不回放）、EVENT_COMMENT、CREATED、LAST_ALTERED、LAST_EXECUTED、DEFINER（不展示）、ORIGINATOR（不展示）、SQL_MODE、ON_COMPLETION 等。

## 时间、状态与调度

- **ONE TIME vs RECURRING**：ONE TIME（e_blk）Execute at 非 NULL、Interval value/field/Starts/Ends NULL；RECURRING（e_min/e_pres/e_cs/e_sm）Execute at NULL、Interval value/field 非 NULL、Starts 非 NULL、Ends NULL（按预置事件实际记录）。
- **时区**：事件 `Time zone` 与会话 `@@time_zone` 分别记录；时间基准不确定不换算；事件时区历史 +00:00。
- **状态**：新预置五事件均 DISABLED；`@@event_scheduler` 仅记录调度器开关，与事件 Status/是否执行分开；历史 R4 e_min ENABLED 仅历史，不搬用；启用只描述历史或缺口。
- **LAST_EXECUTED**：**未执行是独立预置条件**；不能仅凭 DISABLED 推断 LAST_EXECUTED 为 NULL；条件成立时预期 NULL，否则记录实际、不符停组；候选 B4 只读不启停/不改调度器。
- **错误**：SHOW CREATE EVENT 缺对象/缺库 **1539**（含 mysql.e_min 历史仅受限背景）；语法 1064；R4/show-create-routine #62 为另一运行唯一一次 E_MIN 引用（1539），不能单独推出大小写结论；同会话按 `e_min → E_MIN → e_min` 顺序仅观察差异、不预断（不设 E2 拼写对照）。SHOW EVENTS：`FROM nosuchdb` 返回**成功 0 行空集**（不是 1049/1539），与定义事件缺库 1539 分开；存在空库 e20db2 0 行、无匹配 0 行；LIKE+WHERE/FULL/ORDER BY 1064；无默认库 1046 仅为候选预测。
- **B1 缺失目标**：`e20db.e_min`、同库缺事件 `e20db.nosuch`、空库 `e20db2.e_min`、缺库 `e20_nosuch.e_min` 分开；新 SQL 不含 `mysql.`/`sys.`。
- **B2 环境**：e_cs 创建时 latin1/latin1_swedish_ci、e_sm 创建时 ANSI_QUOTES；选定 e20db 后读取 `@@collation_database`；查看时引号样式按实际记录；不执行 SET、不虚构恢复。
- **列表 B1**：G1 仅 2 事件；新设计按预置 5 事件重算：`e_%` 5（下划线通配单字符）、`e_m%` 1、`nomatch%` 0、`Name=e_min` 1、`Name=e_pres` 1、`Status=DISABLED` 5、`Type=ONE TIME` 1、`FROM e20db LIKE 'e_%'` 5；LIKE+WHERE 负例只在 B2，不与常规成功混写。
- **列表 B3 candidate**：无历史证据但有只读设计；新连接全程不 USE、前后 `DATABASE()` 为 SQL NULL；`SHOW EVENTS` 无默认库 1046 仅为预测；FROM e20db 5、e20db2 0、e20_nosuch 0；权限仅前提。**定义 B3 是受限无新 SQL**，与列表 B3 candidate 区分。

## 独立设计（7 组只读；定义 B3 除外）

- 七组均在首次 SHOW 前与末次 SHOW 后使用**同一条有序清单查询**覆盖 e20db/e20db2：`SELECT EVENT_SCHEMA, EVENT_NAME, STATUS, EVENT_TYPE, ON_COMPLETION, TIME_ZONE, EXECUTE_AT, INTERVAL_VALUE, INTERVAL_FIELD, STARTS, ENDS, CHARACTER_SET_CLIENT, COLLATION_CONNECTION, DATABASE_COLLATION, SQL_MODE FROM information_schema.EVENTS WHERE EVENT_SCHEMA IN ('e20db','e20db2') ORDER BY EVENT_SCHEMA, EVENT_NAME;`，核对前后无变化；并核对 e20db 5 行、**e20db2 事件数 0**、ENABLED 计数 0。
- 预检两库存在/可见、缺库 e20_nosuch 不存在、I_S.TABLES 0、五事件逐项条件（e_min/e_pres/e_blk/e_cs/e_sm 均 DISABLED；e_pres PRESERVE；e_blk ONE TIME；e_cs latin1 创建环境；e_sm ANSI_QUOTES 创建模式）、`@@event_scheduler`/`@@time_zone`/环境；不符停组。**e20db2 事件数为 0 不能只查 ENABLED 数**。
- 每条非诊断语句独占一行，先保存脱敏返回，再同连接紧接一次 `SHOW WARNINGS`（诊断不递归、注释不带诊断），再独立读回；负例后查清单/正例；**只读**：不新建/启停/改删事件、不改调度器/全局/权限/账号、不写表、不含 `mysql.`/`sys.` 新查询；结束/异常均复核清单未变并断开。
- 定义 B4 新投影 15 列；SHOW B4 显式含 `LAST_EXECUTED` 与 `EXECUTE_AT`。

## 关联阅读与版本

- [CREATE EVENT 阅读版](../../docs/sql-8022/ddl/15.1-CREATE-EVENT.md)、[ALTER EVENT 阅读版](../../docs/sql-8022/ddl/15.1-ALTER-EVENT.md)、[DROP EVENT 阅读版](../../docs/sql-8022/ddl/15.1-DROP-EVENT.md)、[D01bR1 DDL/视图](../../docs/sql-8022/core/d01br1/README.md)、[E18R1 库/视图定义 SHOW](../../docs/sql-8022/core/e18r1/README.md)、[E19R1 触发器 SHOW](../../docs/sql-8022/core/e19r1/README.md)、[E16R1 表/列元数据](../../docs/sql-8022/core/e16r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)。
- 版本：8.0.22；7/15/8 列历史与 15 列新投影；1539/1064/1044；ONE TIME/RECURRING；事件时区 vs 会话时区；`@@event_scheduler`；后续版本不纳入。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E20/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E20/audit_refs.py e20r1
python3 -B reviews/breadth-8022/core-loop/E20/design_review.py e20r1
python3 -B reviews/breadth-8022/core-loop/check.py E20R1
```

- `shasum`：E20 原件 **6/6 OK**，exit 0。
- `audit_refs.py e20r1`：**exit 0，无 inspect 项**；`PASS E20 8 branches 4 runs 60 refs 57 steps 1 empty result 0 bound; 7/15/8 columns, common fields, status, names, filters and errors`；`Screening only, review SQL and metadata independently 0 flags`。
- `design_review.py e20r1`：**exit 0**；`Screening flags 0 manual review required`。
- `check.py E20R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E20R1", "topics": 2, "branches": 8, "links": 44, "status": "structure_only", "files": 6, "evidence": {"observed": 6, "candidate": 2}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；6 observed/2 candidate 原级；全无绑定；7 组只读新增未执行文本；仅定义 B3 仅脱敏历史/缺口。
- 不把 FROM 缺库 0 行当错误；不把定义侧 1539 当列表侧 1049；不把 #62 单独推大小写结论；不设 E2 拼写对照；不把 #35/#36 与 G1/新样本混用；不把 #36 的 8 列当全部 I_S 列；不把列表与 I_S 字段集合当相同；不把 ON_COMPLETION 当列表列；不把调度器开关当事件状态/执行；不把 LAST_EXECUTED 由 DISABLED 推断；不把 CREATE 事件体/定义回放；不展示身份/定义者/账户/授权/过程/实例；不新建/启停/改删事件、不改调度器/全局/权限/账号；不查 mysql./sys.；不复制手册；未提交推送；只新增 `breadth-work/e20r1/` 与 `handoff/e20r1.md`。
