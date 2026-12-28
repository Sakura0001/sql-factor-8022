# MySQL 8.0.22 SHOW CREATE TRIGGER、SHOW TRIGGERS（E19R1 完整返修）

**任务标记**　`SQL8022-CORE-E19R1-7942dbcda110`（E19 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E19 预检](../../reviews/breadth-8022/core-loop/E19/precheck.md) · [E19 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E19/assessment.md) · [本批交接](../handoff/e19r1.md)

本目录是 **E19 完整返修（E19R1）**：2 主题、13 原分支、10 组独立未执行 SQL；历史逐条保留并仅作历史；保留 10 observed/2 pending/1 behavior 与唯一绑定；定义/动作不回放，身份/定义者/账户/授权/过程/路径/系统对象脱敏；定义 B4 与列表 B7/B8 仅脱敏历史与缺口。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不写账号授权操作。** 原件 `breadth-work/e19/` 未改（`delivery.sha256` 6/6 OK）。

## 交付（仅 `breadth-work/e19r1/`）

- `README.md`（字段/键对照、分支速查、错误/时区/脱敏边界）
- 2 主题：`topics/15.7-SHOW-CREATE-TRIGGER.md`、`topics/15.7-SHOW-TRIGGERS.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**13 行**）
- 交接：`breadth-work/handoff/e19r1.md`

## 计数与来源

- 2 主题、13 分支：**10 observed、2 pending（TRIGGERS B3/B5）、1 behavior（TRIGGERS B6）**；8 run/132 关联/130 去重步（R6/show-triggers #7、G2/g2-batch7 #13 各两处）；**仅列表 B6 的 R6/show-triggers #32 c1 绑定 errno=1064**，无行集判据；#31/#33/#29/#34/#35 等运行级预期不升级；`criteria_steps` 原样保留。
- 历史逐条保留 run/conn/seq/errno/关键列与形状/诊断级别与代码；空集按 `rows=[]`；无行集与空集区分；**定义 B4（R4 #47/#77、G2 batch3 #82–86）与列表 B7/B8（G2 batch7 #10–13/#24–31）仅脱敏历史与缺口、无 SQL 设计**；其余身份/定义者/系统对象/过程/调用片段仅脱敏形状；原级/citation 保留。
- 10 组独立未执行 SQL（CREATE B1/B2/B3/B5；TRIGGERS B1/B2/B3/B4/B5/B6），正文与 next_check 同步；B5 #17 仅保留目标测试对象行字段，系统触发器 2 行仅记数量。

## 字段与键对照（SHOW ↔ I_S.TRIGGERS）

### SHOW CREATE TRIGGER（7 列，顺序固定）

| 列 | I_S.TRIGGERS | 说明 |
|---|---|---|
| `Trigger` | `TRIGGER_NAME` | 触发器名；键 (TRIGGER_SCHEMA, TRIGGER_NAME) |
| `sql_mode` | `SQL_MODE` | 创建时 SQL 模式 |
| `SQL Original Statement` | —（定义摘要；**不回放**） | 定义原文仅摘要/不回放；FOLLOWS/PRECEDES 是否显示按原始输出判读 |
| `character_set_client` | `CHARACTER_SET_CLIENT` | 创建时 client 字符集（与查看时环境分开） |
| `collation_connection` | `COLLATION_CONNECTION` | 创建时连接排序规则（与库默认排序规则分开） |
| `Database Collation` | `DATABASE_COLLATION` | 库默认排序规则 |
| `Created` | `CREATED` | 时区显示；与 SHOW TRIGGERS/I_S 分别记录，不预设相同 |

### SHOW TRIGGERS（11 列，顺序固定）

| 列 | I_S.TRIGGERS | 说明 |
|---|---|---|
| `Trigger` | `TRIGGER_NAME` | 触发器名 |
| `Event` | `EVENT_MANIPULATION` | INSERT/UPDATE/DELETE；值大小写敏感（历史 `Event='insert'` 0 行） |
| `Table` | `EVENT_OBJECT_TABLE` | 表名；**LIKE 作用于表名**，不是触发器名 |
| `Statement` | `ACTION_STATEMENT` | 动作摘要/不回放 |
| `Timing` | `ACTION_TIMING` | BEFORE/AFTER |
| `Created` | `CREATED` | 时区显示；原值与归一化分别记录 |
| `sql_mode` | `SQL_MODE` | 创建时 SQL 模式 |
| `Definer` | `DEFINER` | 身份字段，**脱敏/不展示** |
| `character_set_client` | `CHARACTER_SET_CLIENT` | 创建时 client 字符集 |
| `collation_connection` | `COLLATION_CONNECTION` | 创建时连接排序规则 |
| `Database Collation` | `DATABASE_COLLATION` | 库默认排序规则 |

- **I_S 独有/补充**：`TRIGGER_SCHEMA`、`EVENT_OBJECT_SCHEMA`、`ACTION_ORDER`、`ACTION_CONDITION`、`ACTION_ORIENTATION`、`ACTION_REFERENCE_OLD_TABLE`/`NEW_TABLE`、`ACTION_REFERENCE_OLD_ROW`/`NEW_ROW`、`DEFINER`（不展示）。**`ACTION_ORDER` 是触发次序依据**，不能从 SHOW 返回行序或定义摘要未显示的 FOLLOWS/PRECEDES 推断；新设计用 I_S.ACTION_ORDER 另查。
- **键与对账**：按 (TRIGGER_SCHEMA, TRIGGER_NAME) 键；`Table`/`Event`/`Timing` 为属性；LIKE 按表名匹配（表 t 的触发器命中 `LIKE 't%'`，触发器名 `trg%` 不作为表名匹配 → 0 行）；`WHERE` 需反引号 `Table`/`Trigger`/`Database Collation`，未引用 `Table`/`Trigger` 在 8.0.22 报 1064。
- **错误/诊断**：SHOW CREATE TRIGGER 缺触发器 1360、缺库 1049、语法 1064；SHOW TRIGGERS 缺库 1049、无默认库 1046（运行级，不绑定）、未知列 1054、LIKE+WHERE/ORDER BY/LIMIT 1064；**仅 R6/show-triggers #32（ORDER BY Trigger）绑定 errno=1064**；#32 同时含未引用标识符，不据此单独定位错误原因；#31/#33 观察。
- **时区**：同一新触发器在 +00:00/+08:00/-05:00 下分别读 SHOW CREATE 的 Created、SHOW TRIGGERS 的 Created、I_S.TRIGGERS.CREATED（CAST/DATE_FORMAT）；**分接口**记录原值与观察预期：SHOW CREATE 历史跨偏移不变（#33/#36/#39、#10/#13/#17/#21），列表与 I_S 随会话偏移变（#12/#16/#20；#34/#37；-05 可跨日）；不要求每接口统一呈现 +8/-5 小时；按**明确会话偏移**归一化随会话变化的时间，未确认时区来源的值保留原文、不直接减会话偏移；小数显示与实际精度分开（列表 6 位、I_S CAST 2 位、DATE_FORMAT 6 位）；恢复会话原值并断开，不假定 `DEFAULT` 等于初态；未映射 SET 仅明确标号上下文。
- **LIKE/WHERE 与顺序**：B2 用表名与触发器名前缀不同对照（`t%` 2、`trg%` 0、`T%` 2 大小写前提）；B3 仍 pending，逐项核反引号 `Table`/`Trigger`、Event、Timing、`Database Collation`、空集、错列、大小写；B6 补引用列名 ORDER BY、LIMIT、LIKE+WHERE 负例与 WHERE `Table`/`Trigger` 正例。
- **B5**：空库（e19db2 0 行）、缺库（1049）、无默认库（c1 无 USE，`SHOW TRIGGERS` 1046 运行级）；c0/c1 建表清理与观察分离，c1 前后 `DATABASE()` 为 SQL NULL；不把 1046 升级为绑定。
- **脱敏**：定义 B4、列表 B7/B8 仅脱敏历史与缺口；`Statement`/`Definer` 在其它分支也仅摘要/脱敏；G2 batch7 #13 系统/身份背景仅形状；定义 B5 的 R4 #17 仅留目标测试对象行字段，系统触发器 2 行仅记数量；不列过程名/调用文本/身份/定义者/账户/授权/例程体/路径/操作/系统对象明细；定义不回放。

## 分支速查

| 分支 | 内容 | 要点 |
|---|---|---|
| CREATE B1 | 7 列、限定/大小写、1360/1049/1064 | 7 列；`e19db.trg1`；`TRG1` 配置前提；缺触发器 1360；缺库 1049；语法 1064；插入后非空结果 |
| CREATE B2 | 两个库、USE 前后、FOLLOWS/PRECEDES、非交换判序 | 顺序子句在 **FOR EACH ROW 之后、体之前**；trg1 `*10+1`、trg3 `FOLLOWS trg1 *10+3`、trg4 `PRECEDES trg1 *10+4`；初值 0 预期 **413**（记录实际，非 301）；I_S.ACTION_ORDER trg4=1、trg1=2、trg3=3、另库 trg_x=1；R4 #21/#22 实际定义均未出现 FOLLOWS/PRECEDES；e19db 下未限定 trg_x 1360、e19db2 下默认 trg_x 与跨库 e19db.trg1 分开；1049 仅不存在库 `e19_nosuch.trg1` 并配预检 |
| CREATE B3 | 创建时环境 vs 查看时/库默认、sql_mode | `SET NAMES latin1` 创建：client/collation_connection=latin1/latin1_swedish_ci、Database Collation 为库默认（与连接排序规则分开）；另保存/切换/读回/恢复 `sql_mode=ANSI_QUOTES` 创建 trg_sm（R4 #41–43：创建模式与查看模式分开，查看时 sql_mode 列仍为创建值、定义保持创建风格）；显式 `INSERT (id,a)=(1,5)` 预期 **(1,6)**；不把库排序规则当连接排序规则 |
| CREATE B4 | 过程/身份背景 | 仅脱敏历史与缺口；无 SQL 设计 |
| CREATE B5 | 时区样本（定义侧） | +00/+08/-05 各查 SHOW CREATE Created、SHOW TRIGGERS Created、I_S CREATED（CAST/DATE_FORMAT）；历史 SHOW CREATE 跨偏移不变（#33/#36/#39、#10/#13/#17/#21）、I_S CREATED 变（#34/#37）、列表变（#12/#16/#20）；按接口记录、不要求统一变化；小数：I_S CAST 2 位/DATE_FORMAT 6 位/SHOW TRIGGERS 6 位；按会话偏移归一化随会话变的值，未确认来源保留原文；恢复 @saved_tz 并断开，不假定 DEFAULT；#17 系统触发器仅数量 |
| TRIGGERS B1 | 11 列、空集/FROM/IN/空库/删触发器、AFTER UPDATE | 3 行（t:trg_bi/trg_ai，u:trg_au）；先初始化 @x/@y/@z；插 t 验 @x=1/@y=2；插 u 确认 @z 未变；UPDATE u 已知行验 a 新值与 @z=3；删 trg_bi 后重置标记再插 t 验 @x 未变、@y=2；空库 0；删后 2 行；定义/身份摘要脱敏 |
| TRIGGERS B2 | LIKE 按表名 | t% 2、trg% 0（表名与触发器名前缀不同）、t 2、u 1、zz% 0、'' 0、% 3、T% 2（大小写前提） |
| TRIGGERS B3 | WHERE（pending） | `Table`='t' 命中 trg_bi,trg_ai（2）；`Trigger`='trg_bi' 1；Event='INSERT' 2；**Timing='AFTER' 命中 trg_ai,trg_au（2）**；Event='UPDATE' 1（trg_au）；`Database Collation` 3；1=0 0；`Table`='T' 2；Event='insert' 0；Table/Trigger 未引用 1064；未知列 1054；不按 Definer 过滤 |
| TRIGGERS B4 | 列表 Created 时区 | +00/+08/-05 各查 SHOW TRIGGERS/SHOW CREATE/I_S CREATED；历史 SHOW CREATE 跨偏移不变（#10/#13/#17/#21），列表变（#12 +08、#16 -05 跨日 2026-12-15 20:04:40.480000、#20 SYSTEM），I_S 也变（#14 等）；不要求接口统一呈现 +8/-5；小数显示与实际精度分开；恢复 @saved_tz 并断开；不假定 DEFAULT |
| TRIGGERS B5 | 空库/缺库/无默认库（pending） | e19db2 空库 0 行；缺库 1049；无默认库 1046 运行级不绑定；c0 建表/清理，c1 不 USE、前后 DATABASE() 均 SQL NULL；注释不带孤立诊断 |
| TRIGGERS B6 | 不支持子句（behavior，仅 #32 绑定 1064） | LIKE+WHERE 1064；ORDER BY `Trigger` 1064；ORDER BY Trigger 1064（不单独归因）；LIMIT 1 1064；负例后 trg 计数仍 2 并正例；基线 2 行、WHERE `Table`/`Trigger` 正例 |
| TRIGGERS B7/B8 | 身份/权限/系统背景 | 仅脱敏历史与缺口；无 SQL 设计；系统行/身份仅形状 |

## 独立设计（10 组；B4/B7/B8 除外）

- 十组均先核两库存在/可见且完整为空（I_S.TABLES 与 I_S.TRIGGERS 分开计数 0）、缺库名确实缺失、目标名 0；建表后、建触发器前按名核所有基表实际 ENGINE（不符停组）；USE e19db 后 `SELECT DATABASE()`；仅最小自有对象与单语句触发器体（不引入客户端分隔符）；每条实际非诊断语句独占一行，同连接立即一次 `SHOW WARNINGS`（诊断不递归、注释不带孤立诊断），先保存脱敏返回，再独立读回；负例后补正例或独立状态检查；异常停组；只清成功创建对象、**先清触发器再表**并核两库残留；会话变量保存/读回/按保存值恢复/断开；不使用全局；权限仅前提；不写账号/授权。
- B5 列表：c0 建表/清理，c1 无默认库、全程不 USE、前后 `DATABASE()` 均 SQL NULL；无默认库 1046 仅运行级不绑定；删除孤立 SHOW WARNINGS。
- B6：`ORDER BY \`Trigger\``、`ORDER BY Trigger`、`LIMIT 1`、`LIKE+WHERE` 四个负例与 WHERE 正例，不把 #32 的未引用标识符单独归因。

## 关联阅读与版本

- [CREATE TRIGGER 阅读版](../../docs/sql-8022/ddl/15.1-CREATE-TRIGGER.md)、[DROP TRIGGER 阅读版](../../docs/sql-8022/ddl/15.1-DROP-TRIGGER.md)、[D01bR1 DDL/视图](../../docs/sql-8022/core/d01br1/README.md)、[E18R1 库/视图定义 SHOW](../../docs/sql-8022/core/e18r1/README.md)、[CREATE DATABASE 阅读版](../../docs/sql-8022/ddl/15.1-CREATE-DATABASE.md)、[CREATE VIEW 阅读版](../../docs/sql-8022/ddl/15.1-CREATE-VIEW.md)、[E16R1 表/列元数据](../../docs/sql-8022/core/e16r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)。
- 版本：8.0.22；7/11 列；FOLLOWS/PRECEDES 与 ACTION_ORDER；`Table`/`Trigger` 反引号；1360/1049/1046/1054/1064；Created 时区显示；系统触发器/身份仅形状；后续版本不纳入。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E19
```

```json
{"batch": "E19", "topics": 2, "branches": 13, "links": 37, "status": "structure_only", "files": 6, "evidence": {"observed": 10, "pending": 2, "behavior": 1, "error_no_rows": 1}}
```

`check.py` exit **0**；2 ID、13 分支、criteria（仅 TRIGGERS B6 #32）、nodes/sections、37 本地链接全部通过；证据分类与预检一致（10 observed / 2 pending / 1 behavior；error_no_rows 1）。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；10 observed/2 pending/1 behavior 原级；仅列表 B6 #32 绑定 errno=1064；无行集绑定；10 组新增独立未执行文本；定义 B4、列表 B7/B8 仅脱敏历史/缺口。
- 不把 #31/#33/#29/#34/#35 升级；不把 #32 的未引用标识符单独归因；不从 SHOW 行序/定义摘要推触发次序（用 I_S.ACTION_ORDER 另查）；不预设 SHOW CREATE/SHOW TRIGGERS/I_S Created 相同；不推广历史时区差值；不回放定义/动作；不展示身份/定义者/账户/授权/过程/调用/路径/系统对象明细；B4/B7/B8 不写操作；不写账号/授权；不复制手册；未提交推送；只新增 `breadth-work/e19/` 与 `handoff/e19.md`。
