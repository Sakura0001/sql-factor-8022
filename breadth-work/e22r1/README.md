# MySQL 8.0.22 SHOW FUNCTION STATUS、SHOW PROCEDURE STATUS（E22R1 完整返修）

**任务标记**　`SQL8022-CORE-E22R1-3565371a13b4`（E22 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E22 预检](../../reviews/breadth-8022/core-loop/E22/precheck.md) · [E22 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E22/assessment.md) · [本批交接](../handoff/e22r1.md)

本目录是 **E22 完整返修（E22R1）**：2 主题、9 原分支、6 组只读未执行设计；保留 9 observed、无绑定；历史逐条保留并仅作历史；定义/主体不回放，身份/定义者/账号/授权/调用/注释原值/实例/系统对象明细脱敏（系统行仅计数）；函数 B5、过程 B3/B4 仅脱敏历史与缺口。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未调用例程、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/e22/` 未改（`delivery.sha256` 6/6 OK）。

## 交付（仅 `breadth-work/e22r1/`）

- `README.md`（11 列、无 Db 限制/系统行、LIKE/WHERE/错误、时间/对象归属、6 组只读设计边界）
- 2 主题：`topics/15.7-SHOW-FUNCTION-STATUS.md`、`topics/15.7-SHOW-PROCEDURE-STATUS.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**9 行**）
- 交接：`breadth-work/handoff/e22r1.md`

## 计数与来源

- 2 主题、9 分支**全 observed、无绑定、`criteria_steps=[]`**；4 run/141 引用/129 去重步（函数 5 分支、过程 4 分支）；按引用 132 次成功、7 次 1064、2 次 1054；历史逐条保留 run/conn/seq/errno/关键值或形状/诊断级别与代码；空集按 `rows=[]`；原级/citation 保留。
- **6 组只读独立未执行设计**：函数 B1–B4；过程 B1–B2；**函数 B5、过程 B3/B4 仅脱敏历史与缺口、无 SQL**。
- 系统行（mysql/sys 等）只统计数量，不列明细；SHOW 的 Definer 脱敏、Comment 仅记存在/空；定义/主体不回放；历史变更/删除只摘要、不重演。

## 11 列与行为

`SHOW FUNCTION STATUS` / `SHOW PROCEDURE STATUS` 均 11 列（顺序固定）：`Db, Name, Type, Definer, Modified, Created, Security_type, Comment, character_set_client, collation_connection, Database Collation`。

- **无 Db 限制的 SHOW 不能用默认库限定**：R5 #24 无过滤 28 行 = 测试库 d 5 + d2 1 + **系统行 22**；#49 `USE mysql` 后 `LIKE 'f%'` 9 行 = 测试 d 5 + 系统 4（默认库不限制）；#40 过程 28 行 = 测试 d 2 + 系统 26。新设计以预置测试库（e22db 6 函数/2 过程、e22db2 1 函数/1 过程）本地过滤 `WHERE Db=<库名>`，其他/系统行仅按实际计数；无过滤 SHOW 只记录测试行 + 其他行数量。
- **LIKE 作用于 Name**：R5 #25 `f%` 9（测试 d 5 + 系统 4）；#26 `f\_x` 1（转义下划线，f_x）；#27 `f_x` 2（下划线通配，f_x/fAx）；#28 `F%` 9（大小写按实际比较规则）；#29 `nosuch%` 0；#39 `LIKE 'f%' WHERE Db='d'` **1064**。G2 #75 `WHERE Db='db_bin'` 1（跨库/WHERE）；#76 `LIKE 'ZZBIN'` 1、#77 `LIKE 'zzbin'` 1（跨库/大小写）；**不能把库排序规则当 LIKE 实际比较规则**；新设计记录 `@@sql_mode`/`lower_case_table_names`/库排序规则但按实际匹配对象列集合。
- **FROM/IN 不支持（1064）**：R5 #36 `FROM d`、#37 `IN d`（函数）、#44 `FROM d`（过程）均 1064；与 9 行/28 行不矛盾（已支持 LIKE/WHERE）。新设计函数/过程均列 FROM、IN 负例。
- **WHERE 过滤列用实际返回列名**：`Db`、`Name`、`Type`、`Security_type`、`` `Database Collation` ``（带空格需反引号）；R5 #30 `Db='d'` 5；#31 `Name='f1'` 1；#32 `Type='FUNCTION'` 28（测试 6 + 系统 22）；#33 **`Routine_type='FUNCTION'` 1054**（错列，实际列名 `Type`）；#34 `Security_type='INVOKER'` 23（测试 1 + 系统 22）；#35 `1=0` 0 行；#38 未知列 1054；G2 #74 `Database Collation`+`Db='d'` 3。过程侧：#42 `Type='PROCEDURE'` 28；**#43 语句是 `SHOW PROCEDURE STATUS WHERE Type='FUNCTION'` → 成功 0 行空集**（过程侧过滤 FUNCTION，不能当无函数）；extra #27/#35 `Db='d'` 1；G2 #80 `Database Collation`+`Db='d'` 16。
- **LIKE+WHERE 互斥（1064）**：R5 #39、extra #36（`LIKE 'p%' WHERE Db='d'`）；**ORDER BY 1064**（extra #37 `SHOW PROCEDURE STATUS ORDER BY Name`）；**LIMIT：R5/extra #38 是 `SHOW FUNCTION STATUS LIMIT 1`（函数侧 1064），不能当过程 LIMIT 已测**；新设计把过程 `LIMIT 1` 作为**新候选**记录实际、不预断。
- **错误/空集**：7×1064（R5 #36,#37,#39,#44；extra #36,#37,#38）；2×1054（R5 #33,#38）；成功零行与无行集分开（#29/#35/#43/#52/extra #31 等 0 行；DDL/DML 无行集）。**过程 B1 历史仅 #44 FROM 1064；#37 IN 是函数侧，不能当过程 IN 历史；extra #38 是函数侧 LIMIT（保留在过程 B1 原引用中，不转移绑定）；过程 IN、LIMIT、Routine_type、未知列均为未验候选；#43 是过程侧筛 FUNCTION 的成功零行；函数 B1 新设计补 ORDER BY Name（新候选）与 LIMIT 1（函数侧历史旁证），均未执行、记录实际。**

## 时间与对象归属

- **Created/Modified 原值保留，时区未知不换算；不从时间相等推未发生改变**。
- **函数 B4**：**同运行 R5 #31 与 #45–46：f1 注释由空转非空，但 Modified/Created 前后均为 01:02:06（同秒；属性变化与时间相等并存；相等无法判定没有变化）**；extra #4 创建 f1 → #5 SLEEP(1.2) → #6 ALTER FUNCTION COMMENT → #7 SHOW f1 1 行（Created 01:09:50/Modified 01:09:51 跨秒）；#12 ALTER SQL SECURITY INVOKER → #13 SHOW f1（跨秒）；#24 `Database Collation`+`Db='d'` 5；#25 `character_set_client='latin1'` 1；#26 `Modified>Created AND Db='d'` 1；G2 #78 SLEEP、#79 ALTER f_mod、#80 SHOW f_mod 1（跨秒）；R5 #45 ALTER FUNCTION f1 COMMENT、#46 SHOW 1、#47 I_S **8 行×9 列（不含时间）**、#51 DROP、#52 `LIKE 'f1'` 0（删除后空集）；#47 的 8 个测试键与 #24/#40 及用 #46 更新后的 f1 可比字段一致；**extra #10–11、#35 为过程背景；#4–7、#12–13、#26 为函数背景**。
- **过程 B2**：extra #4–7 函数 f1（#5 SLEEP、#6 ALTER COMMENT、#7 SHOW：Created 01:09:50/Modified 01:09:51 跨秒）；#8 创建 p1、#9 SLEEP(1.2)、#10 ALTER PROCEDURE COMMENT、#11 SHOW p1（Created 01:09:51/Modified 01:09:52 跨秒）；#12–13 函数 f1、#26 函数 `Modified>Created`；#29 `WHERE Db='d2'` 1 行；#30 DROP DATABASE d2；#31 `WHERE Db='d2'` **0 行（删除后空集）**；同秒未变更对象的 Created=Modified 按实际；注释有无/变化只看存在与变化、不展示原值；跨库同名新样本用 e22db2 的 f1/p1。
- **I_S.ROUTINES 对照**：R5 #47 为 **8 行×9 列（不含时间）**（d/d2；DEFINER/ROUTINE_COMMENT 脱敏）；extra #34 为 **6 行×11 列**（11 列；脱敏）；函数 B4 对齐两库 **7 键**、过程 B2 对齐两库 **3 键**；按 (Db,Name,Type)↔(ROUTINE_SCHEMA,ROUTINE_NAME,ROUTINE_TYPE) 全键对齐、重复键检查、双向差集与各键属性；两侧列映射：Security_type↔SECURITY_TYPE、character_set_client↔CHARACTER_SET_CLIENT、collation_connection↔COLLATION_CONNECTION、Database Collation↔DATABASE_COLLATION、Modified↔LAST_ALTERED、Created↔CREATED；公共清单加入 `CASE WHEN ROUTINE_COMMENT IS NULL THEN NULL ELSE CHAR_LENGTH(ROUTINE_COMMENT)>0 END AS has_comment`，SHOW 侧本地区分 NULL/空串/非空，禁止保留身份/注释原值；当前投影不能检验注释有无。

## 6 组只读设计（函数 B1–B4；过程 B1–B2）

- **预置样本**（e22db/e22db2，缺库 e22_nosuch 不存在）：
  - e22db 函数：f1（COMMENT 存在、跨秒 ALTER 后 Modified>Created）、f2（INVOKER、无注释）、f_x（无注释、未变更 Created=Modified）、fAx（无注释）、`f space`（带空格名、无注释）、f_lat（创建时 client=latin1、无注释）；过程：p1（COMMENT 存在、跨秒 ALTER 后 Modified>Created）、p2（无注释、未变更 Created=Modified）。
  - e22db2：同名函数 f1、同名过程 p1；无并发、完整可见；f_del/p_del 不存在（删除后空集样本，不执行删除）；系统行不列明细、只计数量。
- 先读版本、`@@sql_mode`/字符集/排序规则/库排序规则/`lower_case_table_names`/`@@session.time_zone` 与 `I_S.ROUTINES` 有序清单（函数 7、过程 3、安全类型/注释标志/时间关系/字符集/排序规则）；不符停组；预置状态只检验当前值，不证明曾修改。
- **只读**：不执行/调用/新建/删除/修改例程、不改权限/配置/全局、不设 SET、不 SLEEP/等待；每条非诊断语句单行、先保存脱敏返回再同连接紧跟一次 `SHOW WARNINGS`，再独立读回；**LIKE 不与 WHERE 拼作正例**（只作 1064 负例）；负例后正例；前后用同一有序清单（`ROUTINE_SCHEMA, ROUTINE_NAME, ROUTINE_TYPE, SQL_MODE, SECURITY_TYPE, CHARACTER_SET_CLIENT, COLLATION_CONNECTION, DATABASE_COLLATION, CREATED, LAST_ALTERED`）核对未变；异常复核并断开。
- 无 Db 限制 SHOW 不计入默认库限定：函数 B1 用 `USE e22db2` 后无过滤 SHOW 仍含 e22db 6 行；每个无 Db 约束的 Name/LIKE/Security_type 先客户端按 Db 分桶，写出两预置库命中键与计数，其他行只另计总数；`f1`/`p1` 两行与 `nomatch%` 零行只适用于测试子集；**LIKE 的 `f_del`/`p_del` 中下划线为通配符**，精确缺失另用 `WHERE Db='e22db' AND Name='f_del'`/p_del；未预置不证明删除成功，缺库同理；历史删除仅 R5 #51–52、extra #29–31；保留 `f_x`/`fAx` 一/二行对照，说明反斜线实传文本、SQL 模式与大小写条件；同一会话比较时间、历史未知不换算。

## 关联阅读与版本

- [E21R1 例程定义 SHOW](../../docs/sql-8022/core/e21r1/README.md)、[E20R1 事件 SHOW](../../docs/sql-8022/core/e20r1/README.md)、[E16R1 表/列元数据](../../docs/sql-8022/core/e16r1/README.md)、[D01bR1 DDL/视图](../../docs/sql-8022/core/d01br1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)。
- 版本：8.0.22；11 列；无过滤/系统行仅计数；FROM/IN/LIKE+WHERE/ORDER BY 1064；LIMIT 函数侧历史 #38、过程 LIMIT 新候选；Type/Routine_type；Created/Modified；后续版本不纳入。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E22
```

```json
{"batch": "E22", "topics": 2, "branches": 9, "links": 34, "status": "structure_only", "files": 6, "evidence": {"observed": 9}}
```

`check.py` exit **0**；2 ID、9 分支、criteria（全空）、nodes/sections、34 本地链接全部通过；证据分类与预检一致（9 observed；无绑定）。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；9 observed 原级；全无绑定；6 组只读新增未执行文本；函数 B5、过程 B3/B4 仅脱敏历史/缺口。
- 不把库排序规则当 LIKE 规则；不把系统行计入测试集合或列明细；不把 FROM/IN 1064 当矛盾；不把 #38 函数侧 LIMIT 当过程 LIMIT 已测；不把 Type=FUNCTION 空集当无函数；不把时间相等当未改变；不换算未知时区；不展示身份/账号/授权/调用/定义/主体/注释原值/系统对象明细；不执行/调用/新建/删除/修改例程、不操作权限/配置/全局、不等待；B5/B3/B4 不写操作；不复制手册；未提交推送；只新增 `breadth-work/e22/` 与 `handoff/e22.md`。
