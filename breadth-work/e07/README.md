# MySQL 8.0.22 日志文件组 DDL：CREATE、ALTER、DROP LOGFILE GROUP（E07）

**任务标记**　`SQL8022-CORE-E07-7c09e3e5fc9e`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E07 预检](../../reviews/breadth-8022/core-loop/E07/precheck.md) · [本批交接](../handoff/e07.md)

本批按 dispatch 只做 **3 主题 12 分支**：`CREATE LOGFILE GROUP`（6）、`ALTER LOGFILE GROUP`（3）、`DROP LOGFILE GROUP`（3）。**仅静态文档；未运行 SQL/数据库、未执行数据文件/引擎或受限操作、未改权限/引擎/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。**

## 交付（仅 `breadth-work/e07/`）

- `README.md`
- 3 主题：`topics/15.1-CREATE-LOGFILE-GROUP.md`、`topics/15.1-ALTER-LOGFILE-GROUP.md`、`topics/15.1-DROP-LOGFILE-GROUP.md`
- `index.jsonl`（3 行）、`branches.jsonl`（**12 行**）
- 交接：`breadth-work/handoff/e07.md`

## 计数与证据

12 分支：**2 behavior**（CREATE B2、B3）、**2 observed**（CREATE B4、B6）、**8 candidate**（CREATE B1/B5；ALTER B1–B3；DROP B1–B3）；**仅 3 项错误码绑定**（`B/create-logfile-group.json #4、#14` → 3658；`#11` → 1064）；`step-map` 2 run/22 关联对应 20 个不同步骤；`criteria_steps` 照录 W00；scope/历史表给完整 run 相对路径、conn、seq 与实际结果；**不把原步骤自带断言当本分支绑定**；`B2/admin-objects #26–31` 仅 B6 观察。

## 环境与原则（全批）

- 只考虑**无 NDB、默认 InnoDB 的独立空测试环境**下的文档对照；不执行 SQL/数据库/数据文件/引擎操作；不创建/修改/删除真实日志文件组、表空间或数据文件；不操作现有对象；不写真实路径/账号；权限仅前提。
- 特源/系统对象/文件/引擎配置只列历史、语法、适用条件与缺口；**不把无 NDB 实例的失败推成 NDB 行为**；区分**引擎未安装 1286**、**引擎不适用 3658**、**语法失败 1064**、**实际 NDB 行为缺口**。
- 意外成功即停组、不继续依赖步骤；每条目标后立即 `SHOW WARNINGS`，再读 I_S.FILES/ENGINES/对象计数；SQL 语法图用 `text`，历史与未运行对照分开。

## 跨主题对照（生命周期、错误阶段、元数据）

| 对照点 | E07 LOGFILE GROUP | 已核边界（链接） | 独立初态/观察点/清理 |
|---|---|---|---|
| 生命周期（CREATE/ALTER/DROP） | CREATE B2 省略 ENGINE 3658、显式 InnoDB 观察 3658；B3 重复 ADD UNDOFILE 1064（绑定）/缺 UNDOFILE 1064（观察）；B4 选项组 3658；B6 NDB/NDBCLUSTER 1286、容量字面量 1286、InnoDB 3658；B1 正常 NDB/B5 重名仅候选；ALTER/DROP 全部无历史，只列对象存在性/名称/引擎/参数/依赖/观察点 | [E01R1 例程 DDL](../../docs/sql-8022/core/e01r1/README.md)：对象创建/ALTER/DROP、缺失/IF EXISTS、依赖；[E06R1 表空间 DDL](../../docs/sql-8022/core/e06r1/README.md)：表空间生命周期/3120/3510、实例对象依赖；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：DDL/事务边界 | 无 NDB、默认 InnoDB 隔离空环境；组名/测试文件名先核未占用；只做文档对照/不创建真实资源；意外成功停组；不操作现有对象；不写删库/文件操作 |
| 错误阶段 | 无 NDB：NDB/NDBCLUSTER → **1286**（引擎未安装）；省略 ENGINE/`ENGINE=InnoDB` → **3658**（引擎不适用；仅 #4/#14 绑定，InnoDB 为观察）；重复 ADD UNDOFILE/缺 UNDOFILE → **1064**（语法；仅 #11 绑定，缺 UNDOFILE 观察）；3658 不证明持久化/文件状态/幂等/选项忽略或生效；1286 不验证容量边界/NDB 行为；ALTER/DROP 不给确定错误码 | [M2R1](../../docs/sql-8022/core/m2r1/README.md)：错误/警告/诊断时序、版本边界；[E01R1](../../docs/sql-8022/core/e01r1/README.md)：创建/调用阶段分开；[E06R1](../../docs/sql-8022/core/e06r1/README.md)：1054/3121/3980/3185 各归因 | 每条目标后立即 SHOW WARNINGS→读 FILES/ENGINES/对象；FILES 行数只作观察、不据此声称无物理文件；不把 NDB 失败推成 NDB 行为；容量/选项/NDB 语义缺口保留 |
| 元数据 | `I_S.FILES`（LOGFILE_GROUP_NAME/FILE_NAME 等）与 `I_S.ENGINES`：历史 #2/#3/#5/#6/#15–17、B2/admin #31 只观察；无 NDB 时 `ENGINES` 仅 InnoDB DEFAULT；`FILES WHERE LOGFILE_GROUP_NAME=...` 0 行/总行数不变仅表示未见记录，不等于无物理文件；B6 容量/引擎对照 | [M2R1](../../docs/sql-8022/core/m2r1/README.md)：元数据/诊断；[E06R1](../../docs/sql-8022/core/e06r1/README.md)：对象/元数据/实际生效分开；[E01R1](../../docs/sql-8022/core/e01r1/README.md)：成功码/读值分开 | 目标后同连接 SHOW WARNINGS；读 I_S.FILES 精确组名、总计数、I_S.ENGINES 行；不把元数据缺失当无文件/无资源的唯一证明；不构造真实资源；清理无对象 |

各主题页链接回本表；不链接未修订候选作为已核依据。

## 三主题核对要点

1. **CREATE LOGFILE GROUP（6）**
   - B2 behavior（绑定 #4/#14）：无 NDB 下省略 ENGINE → 3658；显式 `ENGINE=InnoDB` 为观察（历史 #30 亦 3658，但不作本分支绑定）；#5/#6/#15–17 的 FILES 计数只观察，不据此声称未生成物理文件；3658 不证明持久化/幂等。
   - B3 behavior（绑定 #11）：重复 ADD UNDOFILE → 1064；缺 UNDOFILE（#12）1064 仅观察；无 FILES/对象新增；意外成功停组。
   - B4 observed：`INITIAL_SIZE/UNDO_BUFFER_SIZE/REDO_BUFFER_SIZE/NODEGROUP/WAIT/COMMENT` 选项组在无 NDB 下 3658；不能证明选项被忽略或生效；NDB 语义缺口。
   - B6 observed：`ENGINE=NDB`/`ENGINE=NDBCLUSTER` 1286；容量字面量（`INITIAL_SIZE=1048576`、`UNDO_BUFFER_SIZE=629145600`、`INITIAL_SIZE=1M/UNDO_BUFFER_SIZE=600M/REDO_BUFFER_SIZE=4M/NODEGROUP=1/WAIT/COMMENT`）因引擎未安装均 1286，不能验证容量边界；`ENGINE=InnoDB` 3658；`I_S.ENGINES` 仅 InnoDB。
   - B1 正常 NDB、B5 重名冲突仅 candidate：只列 NDB/管理节点/文件/资源/命名空间条件与待查结果，不设计真实资源、不升级。
2. **ALTER LOGFILE GROUP（3，全 candidate）**：B1 已存在组 + `INITIAL_SIZE=32M` + `ENGINE=NDBCLUSTER`；B2 `INITIAL_SIZE=1048575` 容量边界；B3 目标 `nosuch` 不存在；均不从 CREATE 借判据，只列对象存在性/名称/引擎/适用参数/依赖/观察点与缺口；本批不执行、不操作现有对象。
3. **DROP LOGFILE GROUP（3，全 candidate）**：B1 已有 `lg_3` + `ENGINE=NDBCLUSTER`；B2 先解除 NDB 表空间依赖再 DROP LOGFILE GROUP（区分解除依赖与更改日志文件组；不混普通 InnoDB 表空间依赖）；B3 DROP 与 ALTER 的对象/依赖关系；均无历史/无判据，只列条件/观察点/缺口；本批不执行、不设计资源删除。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E07
```

```json
{"batch": "E07", "topics": 3, "branches": 12, "links": 48, "status": "structure_only", "files": 7, "evidence": {"candidate": 8, "behavior": 2, "error_no_rows": 2, "observed": 2}}
```

`check.py` exit **0**；3 ID、12 分支、citation/criteria、nodes/sections、48 本地链接全部通过；证据分类与预检一致（2 behavior / 2 observed / 8 candidate；仅 3 项绑定）。

## 遗留

- 未运行数据库/未执行数据文件/引擎/受限操作；新例为无 NDB 隔离环境的未验文档对照；2 behavior/2 observed/8 candidate 原级保留；仅 3 项错误码绑定。
- 不创建真实 NDB/日志文件组/表空间/文件；不操作现有对象；NDB 行为/容量/选项/ALTER/DROP 均无 NDB 证据、仅缺口；不把无 NDB 失败推成 NDB 行为；不复制手册；未提交推送；只新增 `breadth-work/e07/` 与 `handoff/e07.md`。
