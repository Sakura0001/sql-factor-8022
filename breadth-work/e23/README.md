# MySQL 8.0.22 SHOW DATABASES（含 SCHEMAS）、SHOW OPEN TABLES（E23）

**任务标记**　`SQL8022-CORE-E23-a5c3dc58756c`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E23 预检](../../reviews/breadth-8022/core-loop/E23/precheck.md) · [本批交接](../handoff/e23.md)

本批按 dispatch 只做 **2 主题 9 分支**：`SHOW DATABASES`（含 `SHOW SCHEMAS`）3、`SHOW OPEN TABLES` 6。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未调用例程、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不写账号授权操作；身份/账号/授权/调用/实例/配置原值/线程事件标识/系统行明细脱敏（系统行仅计数）；数据库 B2/B3、打开表 B5 仅脱敏历史与缺口。**

## 交付（仅 `breadth-work/e23/`）

- `README.md`（动态列头、库名可见范围/转义、打开表四列/缓存/锁时点/句柄粒度、6 组设计边界）
- 2 主题：`topics/15.7-SHOW-DATABASES.md`、`topics/15.7-SHOW-OPEN-TABLES.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**9 行**）
- 交接：`breadth-work/handoff/e23.md`

## 计数与来源

- 2 主题、9 分支**全 observed、无绑定、`criteria_steps=[]`**；8 run/138 引用/136 去重步（数据库 3 分支、打开表 6 分支）；按引用 115 次成功、12×1064、3×1205、2×1054、2×1238、2×1109、1×3896、1×1229；历史逐条保留 run/conn/seq/errno/关键值或形状/诊断级别与代码；原级/citation 保留。
- **6 组只读独立未执行设计**：数据库 B1；打开表 B1/B2/B3/B4/B6；**数据库 B2/B3、打开表 B5 仅脱敏历史与缺口、无 SQL**。
- 系统/其他行仅计数；配置值（`@@table_open_cache`/`instance`/`open_files_limit`/`lock_wait_timeout` 等）不回放；`OWNER_THREAD_ID`/`OWNER_EVENT_ID` 等线程/事件标识脱敏；历史锁/DDL/临时表/清缓存仅动作摘要、不重演。

## SHOW DATABASES / SHOW SCHEMAS

- **单列 `Database`（SCHEMAS 同）**；**LIKE 时列头动态为 `Database (pattern)`**（如 `Database (d%)`、`Database (my_db)`），与无 LIKE 的 `Database` 分开；`SHOW DATABASES WHERE` 列头仍 `Database`。
- R4 #27/#28 各 **7 行**：测试 d、d2、my-db + **其他/系统行 4 仅计数**；#48 I_S.SCHEMATA 7 行、#49 COUNT 7；测试键与 I_S 两侧按库名唯一、差集、总数核对，不硬编码全局行数。
- **LIKE（匹配库名，测试子集）**：#29 `d%` 2；#30 `d` 1；#31 `my-db` 1；#32 `my_db` 1（**下划线通配匹配 `-`**）；#33 `my\_db` 0（**转义下划线**；反斜线实传文本、受 SQL 模式影响）；#34 `D` 1（大小写按实际规则）；#35 `nosuch%` 0（测试子集；其他行另计）。
- **WHERE**：`Database` 是保留字需反引号：#36 `` `Database`='d' `` 1；#37 `` `Database` LIKE '%schema' `` 2（其他/系统行仅计数）；#38 `LENGTH(\`Database\`)=1` 1；#39 `= 'D'` 1；#40 `1=0` 0。**#41 未引用 `Database` 1064（保留字）** 与 **#42 未知列 1054** 分开；#43 LIKE+WHERE 1064；#44 ORDER BY 1064；#45 LIMIT 1064；#46 FROM 1064；#47 LIKE 1 1064。
- **新设计**：预置 e23a、e23b、e23-x、e23_x；先核 `e23%` 仅 4 个（无同前缀干扰）；`SHOW DATABASES`/`SHOW SCHEMAS`、LIKE（`e23%` 4、`e23_` 2、`e23_x` 2 含 e23-x/e23_x、`e23-x` 1、`e23\_x` 1、`E23A` 1）、WHERE、错误负例、正例、I_S 两侧差集；记录 `lower_case_table_names`/`sql_mode`，不从样例断言跨平台规则。
- **库 B2/B3 仅脱敏**：#51–54/#56–59、supp #16–18（**#17/#18 与 B3 共享**）、partial #20–23；partial2 #11–15/#17/#18（3896）、partial #10–16（1229）、supp #13–15/#17/#18、G2 batch4 #28/#33/#34/#37/#29/#30/#32/#36/#38（1238）；只保留引用/连接/诊断级别与代码/形状/缺口，不列身份/账号/授权/调用/定义/实例/配置/具体操作。

## SHOW OPEN TABLES

- **四列**：`Database, Table, In_use, Name_locked`；支持 `FROM/IN db`、LIKE（表名）、WHERE；`Database`/`Table` 需反引号；`FROM db.table`、裸 `db`、LIKE+WHERE 均 1064；未知列 1054。
- **计数与范围**：#12 无过滤 **44 行**（测试 d.t + 其他/系统行 43）；extra #30 无过滤 **49 行**（另一运行；测试 d.t + 其他 48）——**不同运行不硬判全局行数**；#13/#14 FROM/IN d 1 行 (d,t,0,0)；#15 LIKE `t%` 13（测试 d.t + 其他 12）；#21 FROM nosuchdb **0 行**、#22 FROM d2 **0 行**（**空集不推不存在**）；#25 SELECT * FROM t 2 行；#26 FROM d 仍 1 行 0,0；#38 临时表 tmp1、#39 FROM d 1 行（**临时表不显示**）；#49 FLUSH TABLES、#50 FROM d 0 行。
- **WHERE**：#16 未引用 `Database` 1064；#17 `In_use>0` 0；#18 `1=0` 0；#19 未知列 1054；#20 `LIKE 't%' WHERE Database='d'` 1064（**同时混入保留字，不单独证明 LIKE+WHERE**）；extra #7 `` `Database`='d' `` 1；#8 `` `Table`='t' `` 1；#9 `Name_locked=1` 0；#10 `In_use=1` 0；#11 `` `Database`='d' AND In_use>=0 `` 1；#12 `` `Database` LIKE 'd%' `` 1。新设计用无歧义纯 LIKE+WHERE 1064 负例，`In_use`/`Name_locked` 期望按预置窗口记录、不硬编码。
- **B3 锁观察时点**：主运行 #27 c2 `LOCK TABLES d.t WRITE` → #28 c1 **1,0**；#29 c2 `HANDLER d.t OPEN` **1192**；#31 HANDLER CLOSE 1064；#33 c2 UNLOCK → #34 c1 **0,0**；#35 c2 LOCK READ → #36 c1 **1,0**；#37 c2 UNLOCK；**WRITE/释放/READ 下 In_use 1→0→1，Name_locked 均 0**。extra #13–26：两 HANDLER 打开 1→2；两关闭 1064 仍 2；c2 LOCK WRITE；c3 lock_wait_timeout=1；c3 LOCK WRITE **1205**；之后 #24 c1 **3,0**、#25 c2 UNLOCK、#26 c1 **2,0**；**#23 超时来自 c3，不能写成等待期间或已全释放**。
- **B4 Name_locked**：#40 c2 BEGIN；#41 c2 SELECT d.t；#42 c1 会话 lock_wait_timeout；#43 c1 DROP TABLE d.t **1205**；#44 c1 0,0；#45 c1 RENAME TABLE **1205**；#46 c1 0,0；#47 c2 ROLLBACK；#48 c1 0,0；**#44/#46/#48 的 0/0 不能排除元数据锁**；Name_locked 0/0。
- **B5 权限**：G2 batch5 #28–38 仅脱敏历史/缺口；系统行仅计数；不列账号/授权/过程/调用/实例/配置原值；不推断权限结论。
- **B6 句柄/目录**：#51/#52 `information_schema.OPEN_TABLES` 查询均 **1109**（8.0.22 无该表）；#53 配置读取 3 列（值不回放）；extra #27 I_S.TABLES 查 `information_schema.OPEN_TABLES` **0 行**（目录无该表）；#28 `performance_schema.table_handles` 聚合 1 行：OBJECT_TYPE=TABLE、d、t、**COUNT=3**；#29 明细 3 行（含 `OWNER_THREAD_ID`/`OWNER_EVENT_ID`/`INTERNAL_LOCK`/`EXTERNAL_LOCK`，**线程/事件标识脱敏**）；**table_handles 与 SHOW OPEN TABLES 粒度、快照/采集条件不同，不能保证与 In_use 等值**；#24 的 In_use=3 与 #28 的 COUNT=3 仅本场景记录、不推广。
- **新 B3/B4 外部窗口**：SQL 不生成 LOCK/HANDLER/UNLOCK/DDL/清缓存/改名/删表/阻塞/配置操作、不等待；外部负载/操作者按预定窗口持有锁或 DDL 等待并经外部通道同步；观察连接只读采样基线/已知状态/释放后；写明超时退出（外部超时即退出、不等待）与无法观察条件（错过窗口、缓存淘汰、并发变化）；空白/未捕获记录为未观察、不判定；0/0 不排除元数据锁。

## 6 组只读设计（数据库 B1；打开表 B1/B2/B3/B4/B6）

- 预置：e23a、e23b（普通表 t）、e23c（空库）；e23_nosuch 不存在；无同前缀干扰；数据库 B1 另预置 e23-x、e23_x；无并发、完整可见；专用新会话；只用 **SHOW、SELECT**（不调用、不等待、不新建改删、不改锁/清缓存/配置/权限）。
- 先查版本/环境/配置、两库/缺库、有序目录清单（测试键；`I_S.TABLES`/`I_S.SCHEMATA`）；SHOW OPEN TABLES 为动态缓存快照，SELECT 预热可能打开/保留表，缓存淘汰/其他会话可改变；记录观察窗口、可见范围、测试键与总数，不硬判全局行数/缓存一定保留；普通目录与动态缓存分别判定。
- 每条非诊断语句单行、同连接紧跟一次 `SHOW WARNINGS`；负例后正例；前后同一有序清单；异常复核并断开；系统/其他行仅计数；配置值/线程事件标识/身份不回放；B3/B4 外部窗口不生成操作、不等待。
- B6 新比较只投影隔离测试键与计数：`OBJECT_TYPE, OBJECT_SCHEMA, OBJECT_NAME, COUNT(*)`；不读 `OWNER_THREAD_ID`/`OWNER_EVENT_ID`；与 `In_use` 不保证等值。

## 关联阅读与版本

- [E22R1 例程状态 SHOW](../../docs/sql-8022/core/e22r1/README.md)、[E21R1 例程定义 SHOW](../../docs/sql-8022/core/e21r1/README.md)、[E18R1 库/视图定义 SHOW](../../docs/sql-8022/core/e18r1/README.md)、[E16R1 表/列元数据](../../docs/sql-8022/core/e16r1/README.md)、[D01bR1 DDL/视图](../../docs/sql-8022/core/d01br1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)。
- 版本：8.0.22；SHOW DATABASES/SCHEMAS 单列与动态列头；SHOW OPEN TABLES 四列；1064/1054/1205/1192/1109/1229/1238/3896 边界；SHOW OPEN TABLES 为动态缓存快照；table_handles 与 In_use 不保证等值；后续版本不纳入。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E23
```

```json
{"batch": "E23", "topics": 2, "branches": 9, "links": 37, "status": "structure_only", "files": 6, "evidence": {"observed": 9}}
```

`check.py` exit **0**；2 ID、9 分支、criteria（全空）、nodes/sections、37 本地链接全部通过；证据分类与预检一致（9 observed；无绑定）。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；9 observed 原级；全无绑定；6 组只读新增未执行文本；数据库 B2/B3、打开表 B5 仅脱敏历史/缺口。
- 不生成锁表/关表/清缓存/改名/删表/阻塞/配置操作；不等待；不把空集当不存在；不硬判全局行数/缓存保留；不把 0/0 排除元数据锁；不把等待期间/已全释放写进 1205 场景；不把 table_handles 计数当 In_use 等值；不读线程/事件标识；不展示身份/账号/授权/调用/实例/配置原值/系统行明细；B2/B3/B5 不写操作；不复制手册；未提交推送；只新增 `breadth-work/e23/` 与 `handoff/e23.md`。
