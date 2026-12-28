# MySQL 8.0.22 日志文件组 DDL：CREATE、ALTER、DROP LOGFILE GROUP（E07R1 完整返修）

**任务标记**　`SQL8022-CORE-E07R1-3226ba234a51`（E07 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E07 预检](../../reviews/breadth-8022/core-loop/E07/precheck.md) · [E07 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E07/assessment.md) · [本批交接](../handoff/e07r1.md)

本目录是 **E07 完整返修（E07R1）**：3 主题、12 原分支；历史只在 scope/历史表（完整 run 相对路径、conn、seq 与实际结果）；`next_check` 只写无 NDB 隔离环境的文档对照（全部待验，只写预期）；保留 2 behavior/2 observed/8 candidate 与**仅 3 项错误码绑定**；不把无 NDB 实例失败推成 NDB 行为。**仅静态文档；未运行 SQL/数据库、未执行数据文件/引擎或受限操作、未改权限/引擎/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/e07/` 未改（`delivery.sha256` 7/7 OK）。

## 交付（仅 `breadth-work/e07r1/`）

- `README.md`
- 3 主题：`topics/15.1-CREATE-LOGFILE-GROUP.md`、`topics/15.1-ALTER-LOGFILE-GROUP.md`、`topics/15.1-DROP-LOGFILE-GROUP.md`
- `index.jsonl`（3 行）、`branches.jsonl`（**12 行**）
- 交接：`breadth-work/handoff/e07r1.md`

## 计数与绑定范围

12 分支：2 behavior（CREATE B2、B3）、2 observed（CREATE B4、B6）、8 candidate（CREATE B1/B5；ALTER B1–B3；DROP B1–B3）；**仅 3 项错误码绑定**：`B/create-logfile-group.json #4、#14` → 3658（B2 省略 ENGINE）；`#11` → 1064（B3 重复 ADD UNDOFILE）；`criteria_steps` 照录 W00；`step-map` 2 run/22 关联（20 个不同步骤）；scope/历史表给完整 run/conn/seq/实际结果；**B4 的 #4/#13 无绑定，不沿用 B2 的 #4；B3 缺 UNDOFILE 仅观察。**

## 两个运行分开（不改写历史）

- **`work/evidence/B/create-logfile-group.json`**：#17 的 `SELECT ENGINE,SUPPORT FROM information_schema.ENGINES WHERE ENGINE IN ('NDB','NDBCLUSTER','InnoDB')` 只筛选三种引擎，结果仅 InnoDB DEFAULT，**不能说整张 ENGINES 仅一个引擎**；#16 的 FILES 总数 6；#2/#3 的基线不属于本批 22 条关联，仅可标额外背景；#5/#6/#15 的 0 是计数值。
- **`work/evidence/B2/admin-objects.json`**：#26 只查默认引擎；#31 只查四个指定组名的记录数为 0，**没有总数前后对照或完整引擎清单**；不把这些移作 B6 的历史结论；#29 保留 `ENGINE='NDB'` 的引号。
- 新例不混用两运行：B2（CREATE）只引用自身 scope 步骤；B6 独立安排五组，每组先查三引擎范围与目标名称 FILES 计数 0，再执行单个目标、立即 `SHOW WARNINGS;`、再查同名称 FILES 计数 0；不拿 B2 运行的 #26/#31 当 B6 结论。

## 五项修正逐项结果

1. **分开 B 与 B2 运行**：README/交接/主题不再跨运行混写；`ENGINES` 结论限定为三种引擎筛选范围；FILES 总数/零值只作计数/额外背景；#29 引号保留；B4 #4/#13 不沿用 B2 绑定。
2. **历史判据 vs 未执行文档**：所有新命名样本均标**待验，只写预期**，不称绑定/新观察；历史原值与等级只在 scope/历史表；B #7/#8 是 DROP，不给 DROP 分支增加绑定；B3 缺 UNDOFILE 的 1064 仅观察；删除缺口中错套的 #4/#13 通用说明。
3. **补齐独立检查**：CREATE B2/B3/B4/B6 分别有 **2/2/1/5 个文档对照**；每组先核默认引擎与三引擎范围内无 NDB、目标名称/文件名未占用、目标名称 FILES 计数 0；单个目标后同连接立即 `SHOW WARNINGS;`，再查同名称 FILES 计数 0（不保留无基线总数比较）；每组给明确 SQL；B6 五组均显式读回；B6 第二容量组补全 `e07_lg_cap2`/`e07_cap2.dat` 完整 CREATE；多属性同时变更不推断单因素/容量上限；意外成功停组；读回仅约束可见元数据，不证明物理文件/资源状态。
4. **候选初态**：CREATE B1 要求名称空闲；B5 区分（a）假设已存在同名组时的重名/冲突前后 FILES 与对象元数据、（b）其他命名空间冲突；ALTER B1/B2/B3 分开已有组 32M、已有组 1048575、缺失组；DROP B1/B2/B3 分开存在性、NDB 表空间依赖、与 ALTER 的关系；所有候选只列前提/待核问题，不设计真实 NDB 资源操作；候选 next 无资源 SQL。
5. **完整替代件**：三主题/README/index/branches/交接一致；仅静态编写；未执行 SQL/资源操作；保留原版；`audit_refs.py` 与 `inspect_examples.py` 复核结果见下。

## 跨主题对照（生命周期、错误阶段、元数据）

| 对照点 | E07R1 LOGFILE GROUP | 已核边界（链接） | 独立初态/观察点/清理 |
|---|---|---|---|
| 生命周期 | CREATE B2 两组（省略 ENGINE/显式 InnoDB，均待验 3658）；B3 两组（重复 ADD UNDOFILE 待验 1064、缺 UNDOFILE 待验 1064 仅历史观察背景）；B4 一组（3658 不证明选项）；B6 五组（NDB/NDBCLUSTER/两容量组/InnoDB）；B1 正常 NDB、B5 重名仅候选；ALTER 三候选分开已有组 32M、1048575、缺失组；DROP 三候选分开存在性、NDB 表空间依赖、与 ALTER 关系 | [E01R1 例程 DDL](../../docs/sql-8022/core/e01r1/README.md)：对象创建/ALTER/DROP、缺失/IF EXISTS、依赖；[E06R1 表空间 DDL](../../docs/sql-8022/core/e06r1/README.md)：表空间生命周期/3120/3510、实例对象依赖；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：DDL/事务边界 | 无 NDB、默认 InnoDB 隔离空环境；组名/测试文件名先核未占用；只做文档对照/不创建真实资源；意外成功停组；不操作已有对象；不写真实路径/文件 |
| 错误阶段 | 无 NDB 下新例待验预期：NDB/NDBCLUSTER/容量组→1286（引擎未安装；不验证容量边界/NDB 行为）；省略 ENGINE/InnoDB→3658（引擎不适用；不证明持久化/文件/幂等/选项忽略或生效）；重复/缺 UNDOFILE→1064（语法）；历史仅 3 项绑定；ALTER/DROP 无历史、不给确定错误码 | [M2R1](../../docs/sql-8022/core/m2r1/README.md)：错误/警告/诊断、版本边界；[E01R1](../../docs/sql-8022/core/e01r1/README.md)：创建/调用阶段分开；[E06R1](../../docs/sql-8022/core/e06r1/README.md)：1054/3121/3980/3185 各归因 | 每组单目标后同连接 SHOW WARNINGS→读同名称 FILES/三引擎范围/对象；不把 NDB 失败推成 NDB 行为；容量/选项/NDB 语义/ALTER/DROP 仅缺口；不构造真实资源 |
| 元数据 | `I_S.FILES` 目标名称计数 0/总行数只观察；`I_S.ENGINES` 只查三引擎范围，结果仅 InnoDB DEFAULT；B run 的 #2/#3/#16/#17 与 B2 run 的 #26/#29/#31 分开；读回仅约束可见元数据，不证明物理文件/资源状态 | [M2R1](../../docs/sql-8022/core/m2r1/README.md)：元数据/诊断；[E06R1](../../docs/sql-8022/core/e06r1/README.md)：对象/元数据/实际生效分开；[E01R1](../../docs/sql-8022/core/e01r1/README.md)：成功码/读值分开 | 目标后立即 SHOW WARNINGS；查同名称 FILES 计数；三引擎范围查询；不把元数据缺失当无物理文件/无资源唯一证明；不构造真实资源；清理无对象 |

各主题页链接回本表；不链接未修订候选作为已核依据。

## 三主题核对要点

1. **CREATE LOGFILE GROUP（6）**：B2/B3 behavior；B4/B6 observed；B1/B5 candidate。B2 两组（e07_lg_omit/e07_lg_innodb）、B3 两组（e07_lg_dup/e07_lg_nofile）、B4 一组（e07_lg_opt）、B6 五组（e07_lg_ndb/e07_lg_ndbc/e07_lg_cap/e07_lg_cap2/e07_lg_inno）均有每组前置、单目标、立即 SHOW WARNINGS、同名称 FILES 计数 0、待验预期与意外成功停组；B6 组4 完整含 `e07_lg_cap2`/`e07_cap2.dat` 及多属性；B6 五组引擎/容量/InnoDB 不推断 NDB 行为/容量上限/单因素；B1/B5 仅条件与待核问题。
2. **ALTER LOGFILE GROUP（3，全 candidate）**：B1 已有组 + 32M；B2 已有组 + 1048575 容量边界；B3 缺失组；三者分开；仅条件/观察点/缺口，不从 CREATE 借判据，不执行、不操作已有对象。
3. **DROP LOGFILE GROUP（3，全 candidate）**：B1 存在性；B2 NDB 表空间依赖（区分解除依赖与更改日志文件组，不混普通 InnoDB 表空间依赖）；B3 与 ALTER 的关系；仅条件/观察点/缺口，不执行、不设计资源删除。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E07/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E07/audit_refs.py breadth-work/e07r1/branches.jsonl
python3 -B reviews/breadth-8022/core-loop/E07/inspect_examples.py breadth-work/e07r1/branches.jsonl
python3 -B reviews/breadth-8022/core-loop/check.py E07R1
```

- `shasum`：E07 原件 **7/7 OK**，exit 0。
- `audit_refs.py`：**exit 0，无 inspect 项**；12 branches、22 references、19 reference/3 error、2 runs、0 bindings。
- `inspect_examples.py`：**exit 0**；B2/B3/B4/B6 分别 2/2/1/5 组、SHOW WARNINGS 逐组、同名称 FILES 计数查询逐组、无“绑定/新观察/仅观察”新样本标签、B6 容量组2 完整含 e07_lg_cap2；候选无“无既有组”初态。
- `check.py E07R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E07R1", "topics": 3, "branches": 12, "links": 49, "status": "structure_only", "files": 7, "evidence": {"candidate": 8, "behavior": 2, "error_no_rows": 2, "observed": 2}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 未运行数据库/未执行数据文件/引擎/受限操作；新例为无 NDB 隔离环境的未验文档对照；2 behavior/2 observed/8 candidate 原级保留；仅 3 项错误码绑定。
- 不创建真实 NDB/日志文件组/表空间/文件；不操作已有对象；NDB 行为/容量/选项/ALTER/DROP 均无 NDB 证据、仅缺口；不把无 NDB 失败推成 NDB 行为；不复制手册；未提交推送；只新增 `breadth-work/e07r1/` 与 `handoff/e07r1.md`。
