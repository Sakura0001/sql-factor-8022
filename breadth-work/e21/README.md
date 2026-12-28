# MySQL 8.0.22 SHOW CREATE FUNCTION、SHOW CREATE PROCEDURE（E21）

**任务标记**　`SQL8022-CORE-E21-c1489e8cee68`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E21 预检](../../reviews/breadth-8022/core-loop/E21/precheck.md) · [本批交接](../handoff/e21.md)

本批按 dispatch 只做 **2 主题 7 分支**：`SHOW CREATE FUNCTION`（3）、`SHOW CREATE PROCEDURE`（4）。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未调用例程、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不写账号授权操作；定义/主体不回放，身份/定义者/账号/授权/调用/注释值/实例脱敏；函数 B2、过程 B3 仅脱敏历史与缺口。**

## 交付（仅 `breadth-work/e21/`）

- `README.md`（6 列、I_S.ROUTINES/STATUS/PARAMETERS 映射、分支速查、错误/环境/脱敏边界）
- 2 主题：`topics/15.7-SHOW-CREATE-FUNCTION.md`、`topics/15.7-SHOW-CREATE-PROCEDURE.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**7 行**）
- 交接：`breadth-work/handoff/e21.md`

## 计数与来源

- 2 主题、7 分支**全 observed、无绑定、`criteria_steps=[]`**；2 run/126 引用/80 去重步（函数 3 分支 58 引用、过程 4 分支 68 引用）；按引用 107 次成功、12 次 1064、7 次 1305；历史逐条保留 run/conn/seq/errno/关键值或形状/诊断级别与代码；原级/citation 保留。
- **函数 B1 的六条 1064 实为 `SHOW CREATE PROCEDURE` 语法负例（R4 #36–41），同为过程 B1 引用；保留原引用，但不能证明函数侧 1064**；函数侧语法/缺库为**新候选**（记录实际）。**R4 #22–24（nosuch、p_min、concat）均 1305，不能据此补造函数缺库实测，也不推断内置函数可调用性**；R4 #14（nosuchdb.p_min）是**过程**缺库 1305。
- **函数 B2（R4 #45–58、G2 #47–71）与过程 B3（R4 #45–58、G2 #21、#47–71）仅脱敏历史与缺口、无 SQL**；5 组独立只读未执行设计：函数 B1/B3、过程 B1/B2/B4。

## 6 列输出与 I_S 映射

| 列（FUNCTION / PROCEDURE） | I_S 对应 | 说明 |
|---|---|---|
| `Function` / `Procedure` | `ROUTINE_NAME` | 例程名；键 (ROUTINE_SCHEMA, ROUTINE_NAME, ROUTINE_TYPE) |
| `sql_mode` | `SQL_MODE` | 创建时 SQL 模式；可与 I_S 同键比较 |
| `Create Function` / `Create Procedure` | `ROUTINE_DEFINITION`/参数/返回/特征（**摘要不回放**） | 结构（单句/复合体）、参数、返回类型/CHARSET、DETERMINISTIC、SQL SECURITY、COMMENT 存在/无、COMMENT 值不展示；DEFINER 脱敏 |
| `character_set_client` | `CHARACTER_SET_CLIENT` | 创建时 client 字符集 |
| `collation_connection` | `COLLATION_CONNECTION` | 创建时连接排序规则 |
| `Database Collation` | `DATABASE_COLLATION` | 库默认排序规则 |

- **SHOW FUNCTION STATUS / SHOW PROCEDURE STATUS（11 列）**：`Db, Name, Type, Definer, Modified, Created, Security_type, Comment, character_set_client, collation_connection, Database Collation`；Definer 脱敏、Comment 仅存在/空（值不展示）；`Modified/Created` 为 STATUS 独有。
- **I_S.ROUTINES（#59 实际 10 列投影）**：`ROUTINE_NAME, ROUTINE_TYPE, DEFINER, SQL_MODE, CHARACTER_SET_CLIENT, COLLATION_CONNECTION, DATABASE_COLLATION, SQL_DATA_ACCESS, SECURITY_TYPE, ROUTINE_COMMENT`；**不含 ROUTINE_SCHEMA、参数或返回值**；12 行含函数与过程；DEFINER/ROUTINE_COMMENT 值脱敏。
- **I_S.ROUTINES 独有/补充**：`ROUTINE_SCHEMA`（新投影按库限定）、`DTD_IDENTIFIER`（返回类型）、`ROUTINE_DEFINITION`（正文，不回放）、`ROUTINE_BODY`、`EXTERNAL_NAME/LANGUAGE`、`PARAMETER_STYLE`、`IS_DETERMINISTIC`、`SQL_DATA_ACCESS`、`SECURITY_TYPE`、`CREATED`、`LAST_ALTERED`、`ROUTINE_COMMENT`（值不展示）、`DEFINER`（不展示）等；`#59` 的 10 列不是全部 I_S，也不含参数/返回。
- **对账**：按 (schema, name, type) 键；SHOW CREATE 仅例程名（库由当前/限定名归属）；SHOW STATUS 键 (Db, Name)；I_S 键 (ROUTINE_SCHEMA, ROUTINE_NAME, ROUTINE_TYPE)；按库、名称、类型做**双向差集**；同键字段比较 `SQL_MODE`/字符集/排序规则/库排序规则/`SECURITY_TYPE`↔`Security_type`；定义摘要可比结构/参数/返回/特征，但不与正文全文或 COMMENT 值比对；新投影不取身份/正文/注释原值。
- **I_S.PARAMETERS（新只读对照）**：按 (SPECIFIC_SCHEMA, SPECIFIC_NAME, ROUTINE_TYPE, ORDINAL_POSITION) 对齐；函数返回槽 `ORDINAL_POSITION=0`、`PARAMETER_MODE`/`PARAMETER_NAME` NULL；入参 `IN`、出参 `OUT`、入出参 `INOUT`；无参数过程 0 行；无参数函数仍有 1 个返回槽；`DTD_IDENTIFIER` 记录类型；`CHARACTER_SET_NAME`/`COLLATION_NAME` 只对字符类型适用，int 等为 NULL。

## 关键核对

- **函数 B1**：6 列；f_min（无参、RETURNS INT、DETERMINISTIC、无注释）与 f_par（IN s CHAR(20)、RETURNS CHAR(50) CHARSET utf8mb4、DETERMINISTIC）；普通名/库限定/`F_MIN`/原名；**R4 #22–24 均 1305**（nosuch、过程名 p_min、内置函数名 concat；不据此补造函数缺库实测、不推断内置函数可调用性）；**R4 #36–41 是过程语法负例**，不能证明函数侧 1064；函数侧 6 个语法反例与缺库 e21_nosuch.f_min 为新候选，记录实际、不预断。
- **过程 B1**：6 列；p_min、p_par（IN/OUT/INOUT 三参、复合体）、p_ch（COMMENT 存在、MODIFIES SQL DATA、SQL SECURITY INVOKER、复合体）、p_blk（复合体 BEGIN/IF）；`P_MIN` 大小写；**错类型 f_min →1305**；缺对象 `e21db.nosuch` 1305；**缺库 `e21_nosuch.p_min` 1305**（R4 #14）；**R4 #36–41 六条过程语法负例 1064**（无名/多名/三级名/LIKE/WHERE/IF NOT EXISTS）；G2 #21–24 删除背景仅历史。
- **过程 B2**：p_cs 创建时 `latin1/latin1_swedish_ci`、`Database Collation=utf8mb4_0900_ai_ci` 分开；p_sm 创建时 `sql_mode=ANSI_QUOTES` 且字符集 utf8mb4（**与 G2 #17 f_sm 的 ANSI_QUOTES+latin1 不同，不混作单变量结论**）；选定 e21db 后读 `@@collation_database`；当前会话 `@@sql_mode/client/collation` 分列；查看时引号样式按实际记录；不执行 SET、不虚构恢复；#33–35 身份背景脱敏；#60 STATUS 10 行 11 列。
- **函数 B3 / 过程 B4**：R4 #21 f_par / #16 p_ch 的 6 列定义摘要；#59 I_S.ROUTINES 10 列 12 行（不含 ROUTINE_SCHEMA/参数/返回值）；#61 函数 STATUS 2 行 11 列；#60 过程 STATUS 10 行 11 列；按库、名称、类型差集与同键字段；定义、STATUS、ROUTINES 各自独有项；新投影不取身份/正文/注释值；I_S.PARAMETERS 区分返回槽/入出参/无参/字符集/NULL。
- **环境与前提**：G2 #10、#14、#17 与 R4 #20、#21、#31 单列；G2 #17 f_sm 同时 ANSI_QUOTES 与 latin1 非单变量；R4 #31 p_sm 为 ANSI_QUOTES+utf8mb4；新设计预置单因素只读样本。

## 5 组只读设计（函数 B1/B3；过程 B1/B2/B4）

- 预置隔离库 **e21db** 8 个例程：f_min、f_par、p_min、p_par、p_ch、p_blk、p_cs、p_sm；**e21db2 为空库（0 行）**；**e21_nosuch 不存在**；**不存在同名函数/过程（f_min 仅函数、p_min 仅过程）**；无并发、完整可见。
- 先查两库存在/可见、缺库不存在、`I_S.ROUTINES` 清单（8 行、类型、无同名、e21db2 0 行）与当前 `@@sql_mode`/字符集/排序规则/库排序规则/`lower_case_table_names`/`VERSION()`，不符停组。
- 只读：不执行/调用/新建/删除/修改例程、不改权限/配置/全局、不设 SET、不写表；每条非诊断语句独占一行，先保存脱敏返回（定义/主体/身份/注释值不回放），再同连接紧接一次 `SHOW WARNINGS`（诊断不递归、注释不带诊断），再独立读回；负例后正常读回；前后用同一有序清单 `SELECT ROUTINE_SCHEMA, ROUTINE_NAME, ROUTINE_TYPE FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA IN ('e21db','e21db2') ORDER BY ROUTINE_SCHEMA, ROUTINE_NAME;` 核对未变；异常复核并断开。

## 关联阅读与版本

- [CREATE FUNCTION（STORED）阅读版](../../docs/sql-8022/ddl/15.1-CREATE-FUNCTION-STORED.md)、[CREATE PROCEDURE 阅读版](../../docs/sql-8022/ddl/15.1-CREATE-PROCEDURE.md)、[D01bR1 DDL/视图](../../docs/sql-8022/core/d01br1/README.md)、[E18R1 库/视图定义 SHOW](../../docs/sql-8022/core/e18r1/README.md)、[E19R1 触发器 SHOW](../../docs/sql-8022/core/e19r1/README.md)、[E20R1 事件 SHOW](../../docs/sql-8022/core/e20r1/README.md)、[E16R1 表/列元数据](../../docs/sql-8022/core/e16r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)。
- 版本：8.0.22；6 列；1305/1064；I_S.ROUTINES 10 列投影与 STATUS 11 列；I_S.PARAMETERS 返回槽；函数/过程语法与缺库候选边界；后续版本不纳入。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E21
```

```json
{"batch": "E21", "topics": 2, "branches": 7, "links": 43, "status": "structure_only", "files": 6, "evidence": {"observed": 7}}
```

`check.py` exit **0**；2 ID、7 分支、criteria（全空）、nodes/sections、43 本地链接全部通过；证据分类与预检一致（7 observed；无绑定）。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；7 observed 原级；全无绑定；5 组只读新增未执行文本；函数 B2、过程 B3 仅脱敏历史/缺口。
- 不把过程 #36–41 当函数 1064 证据；不据 #22–24 补造函数缺库实测；不推断内置函数可调用性；不把 f_sm 的 ANSI+latin1 当单变量；不把 #59 10 列当全部 I_S 或含参数/返回值；不回放定义/主体/注释值；不展示身份/定义者/账号/授权/调用/实例；不执行/调用/新建/删除/修改例程、不操作权限/配置/全局；B2/B3 不写操作；不复制手册；未提交推送；只新增 `breadth-work/e21/` 与 `handoff/e21.md`。
