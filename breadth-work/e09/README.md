# MySQL 8.0.22 可加载函数 DDL：CREATE、DROP FUNCTION (LOADABLE)（E09）

**任务标记**　`SQL8022-CORE-E09-a908d7050560`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E09 预检](../../reviews/breadth-8022/core-loop/E09/precheck.md) · [本批交接](../handoff/e09.md)

本批按 dispatch 只做 **2 主题 8 分支**：`CREATE FUNCTION (LOADABLE)`（5）、`DROP FUNCTION (LOADABLE)`（3）。**仅静态文档；未运行 SQL/数据库、未执行加载/调用/注册/卸载、未访问库文件或服务、未执行受限操作、未改权限/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。**

## 交付（仅 `breadth-work/e09/`）

- `README.md`
- 2 主题：`topics/15.1-CREATE-FUNCTION-LOADABLE.md`、`topics/15.1-DROP-FUNCTION-LOADABLE.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**8 行**）
- 交接：`breadth-work/handoff/e09.md`

## 计数、绑定与脱敏

- 8 原分支：**2 behavior**（CREATE B1、B2）、**3 observed**（CREATE B3、B5；DROP B1）、**3 candidate**（CREATE B4；DROP B2、B3）；**仅两处错误码绑定**：`B/create-function-loadable.json #6` → **1126**（B1）、`#10` → **1064**（B2）；`criteria_steps` 照录 W00；4 run/33 关联/30 个不同步骤；scope/历史表逐步列完整 run 相对路径、conn、seq、实际 errno 与返回摘要/判据边界。
- **受限操作只列条件、历史摘要与缺口**：不执行加载/调用/注册/卸载/环境配置；不访问库文件/服务；**不写复现脚本、库文件路径、库名、账号、函数实参或完整报错正文**；语法用 `text` 抽象占位；历史 SQL 中 `SONAME`、函数名、实参、测试库、错误正文均脱敏；`plugin_dir` 只记变量观察，不展示值；`performance_schema.user_defined_functions` 不展示条目；`mysql.func` 只记计数。
- **区分存储函数与可加载函数**：存储函数（`RETURNS 〔类型〕` + `RETURN/body`、`I_S.ROUTINES`/`SHOW FUNCTION STATUS`）与可加载函数（`SONAME`、`mysql.func`/`performance_schema.user_defined_functions`）分开；B2 的 #20/#21 是存储例程视角，不替代可加载函数清单；B5 的 #46 存储函数成功、#47 与存储函数同名+SONAME 的 1126，均不推出可加载函数创建成功或同名冲突规则。

## 跨主题对照（存储例程、名称解析、元数据）

| 对照点 | E09 可加载函数 | 已核边界（链接） | 观测项/缺口（不含受限操作） |
|---|---|---|---|
| 存储例程 vs 可加载函数 | CREATE B1 普通/AGGREGATE、返回类型、解析/加载；B2 语法与内置同名；B3 聚合/普通；B5 名称长度/库引用/存储函数同名；DROP B1 缺失/IF EXISTS | [E01R1 存储过程/存储函数](../../docs/sql-8022/core/e01r1/README.md)：CREATE/ALTER/DROP 存储例程、调用与元数据；[E08R1 SERVER 定义](../../docs/sql-8022/core/e08r1/README.md)：实例级定义/元数据/权限前提；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：DDL/事务边界 | 存储函数成功/存储例程空结果不等于可加载函数成功/清单；只做文档对照；不执行加载/调用/注册/卸载 |
| 名称解析 | B2 IF NOT EXISTS（8.0.22 1064）与内置同名（1585）分开；B5 长名（1126/1059）、与存储函数同名（1126）；B3 聚合/普通多因素不推单因素；DROP 缺失 vs IF EXISTS；B2/B3 候选只列前提 | [E01R1](../../docs/sql-8022/core/e01r1/README.md)：对象命名/同名类别/缺失与 IF EXISTS；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：名称解析/错误与版本边界；[E08R1](../../docs/sql-8022/core/e08r1/README.md)：实例级命名空间/精确读回 | 同码不推成功或单因素；内置名/IF NOT EXISTS 分开；与存储函数同名不推冲突规则；名称长度/库引用形式；候选仅前提/缺口 |
| 元数据 | B1 #17 `mysql.func` 计数 0 与 #18 `performance_schema.user_defined_functions` 返回清单行（非计数、不展示条目）；B2 #20/#21 存储例程视角（空/0）；DROP B1 #43 `mysql.func` 计数 0 与 #44 `performance_schema` 计数 5 的来源/范围不同 | [M2R1](../../docs/sql-8022/core/m2r1/README.md)：元数据/诊断/`SHOW WARNINGS` 时序；[E08R1](../../docs/sql-8022/core/e08r1/README.md)：对象/元数据/实际生效分开；[E01R1](../../docs/sql-8022/core/e01r1/README.md)：成功码/读值分开 | 计数 vs 清单行、不同表/范围分开；不能据计数断言创建/删除成功；C 的 Note 1305 不借给 C2（C2 未观察显式诊断）；不展示条目/路径/账号/实参/完整报错 |

各主题页链接回本表；不链接未修订候选作为已核依据。

## 两主题核对要点

1. **CREATE FUNCTION (LOADABLE)（5）**
   - B1（仅 #6→1126 绑定）：#7 AGGREGATE+INTEGER、#8 DECIMAL、#9 REAL、#16 同最小均 1126 仅观察；解析通过/加载失败不细推原因；#17 `mysql.func` 计数 0 与 #18 `performance_schema.user_defined_functions` 返回清单行（非计数、不展示条目）分开；#19 调用未注册 1305；不断言成功路径。
   - B2（仅 #10→1064 绑定）：IF NOT EXISTS 语法 1064；#11 VARCHAR、#12 缺 SONAME、#13 缺 RETURNS、#15 IF NOT EXISTS+内置名 1064 观察；#14 内置同名 1585 观察；#17 复用不升格；#20 `SHOW FUNCTION STATUS` 空集、#21 `I_S.ROUTINES` 计数 0 是存储例程视角，不替代可加载清单。
   - B3 observed：聚合/普通声明均 1126（复用 #7/#6，无绑定）；多因素同时改变不推单因素因果。B4 candidate：成功注册仅前提/缺口（库文件已安装、受信任环境、UDF 权限、版本/架构；观测元数据/调用/冲突；不设计复现）。
   - B5 observed：`plugin_dir` 配置观察（值省略）；长名 1126、更长名 1059、绝对/相对库引用 1124；#46 存储函数成功不属可加载创建；#47 与存储函数同名+SONAME 1126 不推同名冲突规则；不展示路径/库名/实参/报错正文。
2. **DROP FUNCTION (LOADABLE)（3）**
   - B1 observed：C 缺失名 1305 与 C2 限定缺失名 1305 分开；C 的 IF EXISTS 0 与独立 `SHOW WARNINGS` Note 1305 分开（仅 C，不借给 C2）；C2 IF EXISTS 0 未观察显式诊断；`mysql.func` 计数 0 与 `performance_schema.user_defined_functions` 计数 5 对象/范围不同，不能断言删除已存在对象。
   - B2/B3 candidate：B2 已注册可加载函数的 DROP 仅前提/未验（存在性、缺失/IF EXISTS、诊断、计数前后、卸载影响）；B3 组件/插件自动安装函数仅前提/未验（所有权、生命周期、能否直接 DROP、版本/权限）；不执行 DROP/卸载/安装、不访问库文件/服务。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E09
```

```json
{"batch": "E09", "topics": 2, "branches": 8, "links": 36, "status": "structure_only", "files": 6, "evidence": {"observed": 3, "candidate": 3, "behavior": 2, "error_no_rows": 2}}
```

`check.py` exit **0**；2 ID、8 分支、citation/criteria（B1 #6、B2 #10）、nodes/sections、36 本地链接全部通过；证据分类与预检一致（2 behavior / 3 observed / 3 candidate；2 错误无行集）。

## 遗留

- 未运行数据库/未执行加载/调用/注册/卸载/受限操作、未访问库文件/服务；新例为未来观测项/前提/缺口；2 behavior/3 observed/3 candidate 原级保留；仅两处错误码绑定。
- 不推断成功注册/卸载/组件/插件/实际加载；不把存储函数或存储例程视角当可加载函数结论；不复制路径/账号/库名/实参/完整报错；不写复现脚本/库操作；不复制手册；未提交推送；只新增 `breadth-work/e09/` 与 `handoff/e09.md`。
