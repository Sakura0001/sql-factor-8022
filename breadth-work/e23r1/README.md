# MySQL 8.0.22 SHOW DATABASES（含 SCHEMAS）、SHOW OPEN TABLES（E23R1 完整返修）

**任务标记**　`SQL8022-CORE-E23R1-20b63c1003d0`（E23 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E23 预检](../../reviews/breadth-8022/core-loop/E23/precheck.md) · [E23 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E23/assessment.md) · [本批交接](../handoff/e23r1.md)

本目录是 **E23 完整返修（E23R1）**：2 主题、9 原分支、6 组只读未执行设计；保留 9 observed、无绑定；历史逐条保留并仅作历史；身份/账号/授权/调用/实例/配置原值/线程事件标识/系统行明细脱敏（系统行仅计数）；数据库 B2/B3、打开表 B5 仅脱敏历史与缺口。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未调用例程、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/e23/` 未改（`delivery.sha256` 6/6 OK）。

## 交付（仅 `breadth-work/e23r1/`）

- `README.md`（动态列头、库名可见/通配/转义、打开表四列/缓存/外部窗口/句柄粒度、6 组设计边界）
- 2 主题：`topics/15.7-SHOW-DATABASES.md`、`topics/15.7-SHOW-OPEN-TABLES.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**9 行**）
- 交接：`breadth-work/handoff/e23r1.md`

## 计数与来源

- 2 主题、9 分支**全 observed、无绑定、`criteria_steps=[]`**；8 run/138 引用/136 去重步（数据库 3 分支、打开表 6 分支）；按引用 115 成功、12×1064、3×1205、2×1054、2×1238、2×1109、1×3896、1×1229；历史逐条保留 run/conn/seq/errno/关键值或形状/诊断级别与代码；原级/citation 保留。
- **6 组只读独立未执行设计**：数据库 B1；打开表 B1/B2/B3/B4/B6；**数据库 B2/B3、打开表 B5 仅脱敏历史与缺口、无 SQL**。
- 系统/其他行仅计数；配置值不回放；线程/事件标识脱敏；历史锁/DDL/临时表/清缓存仅动作摘要、不重演；`lock_wait_timeout` 等历史值不展示。

## SHOW DATABASES / SHOW SCHEMAS

- **单列 `Database`（SCHEMAS 同）**；**LIKE 列头动态为 `Database (pattern)`**（如 `Database (d%)`、`Database (my_db)`）；无 LIKE 的 WHERE 列头仍 `Database`。
- **范围与形态**：R4 #27/#28 各 **7 行**（列头 Database；测试 d、d2、my-db + **其他/系统行 4 仅计数**）；#48 I_S.SCHEMATA 7 行（列头 SCHEMA_NAME）；**#49 `COUNT(*)` 为一行一列聚合值 `[[7]]`**（不是零行，更不是无行集）；#37 `%schema` 为**测试子集 0 + 其他/系统行 2**；#36–40 其他为过滤结果；#41–47 为无行集错误；**无行集 / 成功零行 / 过滤后空子集 / 聚合值**四类分开。
- **LIKE（测试子集）**：#29 `d%` 2；#30 `d` 1；#31 `my-db` 1；#32 `my_db` 1（**下划线通配匹配 `-`**）；#33 `my\_db` 0（**转义**；反斜线实传文本、受 SQL 模式影响）；#34 `D` 1（大小写按实际比较规则）；#35 `nosuch%` 0（其他行另计）。
- **WHERE**：`Database` 为保留字需反引号：#36 `` `Database`='d' `` 1；#37 `LIKE '%schema'` 测试 0 + 其他 2；#38 `LENGTH=1` 1；#39 `='D'` 1；#40 `1=0` 0。**#41 未引用 `Database` 1064（保留字）** 与 **#42 未知列 1054** 分开；#43 LIKE+WHERE 1064；#44 ORDER BY 1064；#45 LIMIT 1064；#46 FROM 1064；#47 LIKE 1 1064（均无行集）。
- **新设计（仅四库）**：只预置 **e23a、e23b、e23-x、e23_x**；先核 `LIKE 'e23%'` 恰 **4**、无同前缀干扰；SQL 注释不沿用打开表的 e23c；预检与收尾同一有序清单；测试键 4 与 I_S 双向差集、总数校验；LIKE `e23%` 4、`e23_` 2、`e23_x` 2（e23-x/e23_x）、`e23-x` 1、`e23\_x` 1、`E23A` 1；大小写命中写**适用条件**（记录系统/库排序规则，**不由 `lower_case_table_names` 单独推断**）；反斜线实传文本、SQL 模式（NO_BACKSLASH_ESCAPES）不符标不适用；错误负例用反引号或 `WHERE 1=1` 排除保留字。
- **库 B2/B3 仅脱敏**：B2：R4 #51–54/#56–59、supp #16–18（**#17/#18 与 B3 共享**）、partial #20–23；B3：partial2 #11–15/#17/#18（3896）、partial #10–16（1229）、supp #13–15/#17/#18、G2 batch4 #28/#33/#34/#37/#29/#30/#32/#36/#38（1238）；只保留引用/连接/诊断级别与代码/形状/缺口，**不还原账号/授权/身份/操作内容**。

## SHOW OPEN TABLES

- **四列**：`Database, Table, In_use, Name_locked`；FROM/IN db、LIKE（表名）、WHERE；`Database`/`Table` 需反引号；`FROM db.table`、裸 `db`、纯 LIKE+WHERE 均 1064；未知列 1054。
- **范围/归属**：B1 引用为 #12–14、#21–24、#38–39、#49–50 与 extra #6/#30；**#15–20 属 B2 引用（不在 B1）**；#25–26、#29–32 不在 step-map，**未计入背景**（#29–32 与 1192 不列作分支证据）。#12 无过滤 44 行（测试 d.t + 其他/系统 43）；extra #30 49 行（另一运行，测试 d.t + 其他 48）——**不同运行不硬判全局行数**；#13/#14 FROM/IN d 1 行 0,0；#21 FROM nosuchdb 0 行、#22 FROM d2 0 行（**空集不推不存在**）；#38 临时表 tmp1、#39 FROM d 1 行（临时表不显示）；#49 FLUSH、#50 0 行。
- **WHERE**：#16 未引用 Database 1064；#17 `In_use>0` 0；#18 `1=0` 0；#19 未知列 1054；#20 `LIKE 't%' WHERE Database='d'` 1064（**混入保留字，不单独证明纯 LIKE+WHERE**）；extra #7–12 值。新设计用 **纯 `SHOW OPEN TABLES LIKE 't%' WHERE 1=1` 1064** 及反引号过滤，负例与 SQL 一致。
- **B3 外部窗口**：映射内主运行 #27/#28 WRITE、#33/#34 释放、#35/#36 READ、#37 解锁 → In_use 1→0→1、Name_locked 均 0；extra 两 HANDLER 1→2、两关闭 1064 仍 2；#22 超时设置（值不展示）；#23 c3 超时 1205；#24 c1 **3**（超时后）、#25 c2 UNLOCK、#26 c1 **2**（解锁后）；**#23 超时来自 c3，#24/#26 为超时后 3 及解锁后 2，不能写成等待期间或已全释放**。新设计只在**外部已确认窗口**由观察连接只读采样（t0/W1–W6 七次），观察连接不是状态持有者；错过/超时/目录变化/缓存不稳定则未观察、不判定；不轮询/不等待/不生成锁；记录实际**非负 In_use**（不限 0/1）；1 为待观察候选，无独立时间/状态证明不推断释放。
- **B4 Name_locked**：#40 c2 BEGIN、#41 c2 SELECT、#42 锁等待超时设置（值不展示）、#43 DROP 1205、#45 RENAME 1205、#47 ROLLBACK；**#44/#46 为超时后、#48 为回滚后，均 0/0，不是在等待中采样**；0/0 不排除元数据锁；**等待本身不证明 Name_locked=1，不把等待等同持有名字锁**；新设计 t0/W1/W2 三次只读采样，Name_locked=1 仅待观察候选，无独立时间/状态证明即未观察；记录非负 In_use。
- **B5 仅脱敏**：G2 batch5 #28–38；形状 **#28 1 行×1 列、#29 1 行×1 列、#34 1 行×4 列、#38 成功零行（0 行×4 列），其余无行集**（不再有 1×11）；不还原账号/授权内容；不推断权限结论。
- **B6 句柄/目录**：#51/#52 `information_schema.OPEN_TABLES` 查询均 **1109**；#53 配置 3 列（值不回放）；extra #27 历史为 `TABLE_NAME LIKE '%OPEN%'` 返回空（与新增精确匹配分开）；#28 table_handles 聚合 **1 行×4 列**（TABLE、d、t、COUNT=3）；#29 明细 **3 行×6 列**：两标识列各一处 SQL NULL（同一行）、其余非空只给省略标记，最后两列各三处 SQL NULL；**具体标识不回放**；#28 计数 3 与 #29 三行不互证，也不与 In_use 互证。新设计：两库各给 `SHOW OPEN TABLES FROM e23a/e23b` 快照并按 (Database,Table) 对齐 `table_handles` 分组（限 `OBJECT_TYPE='TABLE'`、只投影键与 `COUNT(*)`，不读线程/事件标识）；负例用 **`SELECT COUNT(*) FROM information_schema.OPEN_TABLES WHERE OBJECT_SCHEMA='e23a'`（不用 SELECT *）** 1109 后跟正例；未采集/缺组与总数为零分开、非同一时点分别说明；不宣称与 In_use 等值；不新增线程/事件标识查询。

## 6 组只读设计

- **数据库 B1**：只预置 e23a、e23b、e23-x、e23_x（**不含 e23c**）；e23% 恰 4；预检与收尾同一有序 SCHEMATA 清单；DATABASES/SCHEMAS 同义；LIKE 动态列头；WHERE/错误/正例；COUNT 为一行一列聚合值；大小写/反斜线适用条件写明。
- **打开表 B1/B2/B3/B4/B6（五组同一预置）**：只预置 **e23a.t、e23b.t（同名普通表 t，BASE TABLE）与空库 e23c**；e23_nosuch 不存在；**e23% 仅三库**；e23c 存在且 0 表（目录核验，不只 SHOW 空集）；前后相同有序 **SCHEMATA 与 TABLES 清单**（含 TABLE_TYPE）、前缀计数、e23c 计数；目录核验后**两个表各一次只读 SELECT 预热**（含 B3/B4）；SHOW OPEN TABLES 为动态快照，两表是否仍驻留/缓存淘汰/目录差异分开记录；测试子集与系统/其他行分计；只用 SHOW、SELECT，不调用/不等待/不新建改删/不改锁/清缓存/配置/权限；逐句同连接一次 `SHOW WARNINGS`；负例后正例；异常复核并断开。
- B3/B4 的 `-- 独立场景` 不写“无并发”，改为“除约定外部状态外无其他干扰；观察连接不是状态持有者”；B3 七次、B4 三次 SHOW 前分别以 t0/W1 等独立注释标明外部已确认条件；错过窗口/超时/目录变化/缓存不稳定则不判定；不轮询、不等待、不产生锁/DDL。

## 关联阅读与版本

- [E22R1 例程状态 SHOW](../../docs/sql-8022/core/e22r1/README.md)、[E21R1 例程定义 SHOW](../../docs/sql-8022/core/e21r1/README.md)、[E18R1 库/视图定义 SHOW](../../docs/sql-8022/core/e18r1/README.md)、[E16R1 表/列元数据](../../docs/sql-8022/core/e16r1/README.md)、[D01bR1 DDL/视图](../../docs/sql-8022/core/d01br1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md)。
- 版本：8.0.22；SHOW DATABASES/SCHEMAS 单列与动态列头；COUNT 聚合值；SHOW OPEN TABLES 四列；1064/1054/1205/1109/1229/1238/3896 边界；SHOW OPEN TABLES 为动态缓存快照；table_handles 与 In_use 不保证等值；后续版本不纳入。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E23/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E23/audit_refs.py e23r1
python3 -B reviews/breadth-8022/core-loop/E23/design_review.py e23r1
python3 -B reviews/breadth-8022/core-loop/check.py E23R1
```

- `shasum`：E23 原件 **6/6 OK**，exit 0。
- `audit_refs.py e23r1`：**exit 0，无 inspect 项**；`PASS E23 9 observed, 138 refs, 136 distinct, 8 runs, none bound; #49 scalar 7, G2 #34 1x4 #38 0x4; extra #29 NULL counts 1/1/3/3, timeout snapshots checked`；`Screening only, review SQL and metadata independently 0 flags`。
- `design_review.py e23r1`：**exit 0**；`Screening flags 0 manual review required`。
- `check.py E23R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E23R1", "topics": 2, "branches": 9, "links": 38, "status": "structure_only", "files": 6, "evidence": {"observed": 9}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；9 observed 原级；全无绑定；6 组只读新增未执行文本；数据库 B2/B3、打开表 B5 仅脱敏历史/缺口。
- 不生成锁表/关表/清缓存/改名/删表/阻塞/配置操作；不等待；不把空集当不存在；不硬判全局行数/缓存保留；不把 0/0 排除元数据锁；不把等待当持有名字锁；不把超时后/解锁后/回滚后当等待中或已全释放；不把 table_handles 计数与 In_use 互证；不读线程/事件标识；不展示身份/账号/授权/调用/实例/配置原值/系统行明细；B2/B3/B5 不写操作；不复制手册；未提交推送；只新增 `breadth-work/e23r1/` 与 `handoff/e23r1.md`。
