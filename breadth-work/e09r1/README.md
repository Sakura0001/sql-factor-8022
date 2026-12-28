# MySQL 8.0.22 可加载函数 DDL：CREATE、DROP FUNCTION (LOADABLE)（E09R1 完整返修）

**任务标记**　`SQL8022-CORE-E09R1-7255299efd21`（E09 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E09 预检](../../reviews/breadth-8022/core-loop/E09/precheck.md) · [E09 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E09/assessment.md) · [本批交接](../handoff/e09r1.md)

本目录是 **E09 完整返修（E09R1）**：2 主题、8 原分支；历史只在 scope/历史表（完整 run 相对路径、conn、seq、实际 errno、摘要与判据边界）；`next_check` 仅未来观测项/前提/缺口，不含受限操作；保留 2 behavior/3 observed/3 candidate；**仅 CREATE B1 的 #6→1126、B2 的 #10→1064 两处错误码绑定**。**仅静态文档；未运行 SQL/数据库、未执行加载/调用/注册/卸载、未访问库文件或服务、未改权限/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/e09/` 未改（`delivery.sha256` 6/6 OK）。

## 交付（仅 `breadth-work/e09r1/`）

- `README.md`
- 2 主题：`topics/15.1-CREATE-FUNCTION-LOADABLE.md`、`topics/15.1-DROP-FUNCTION-LOADABLE.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**8 行**）
- 交接：`breadth-work/handoff/e09r1.md`

## 计数、绑定与脱敏

- 8 原分支：2 behavior（CREATE B1、B2）、3 observed（CREATE B3、B5；DROP B1）、3 candidate（CREATE B4；DROP B2、B3）；4 run/33 关联/30 个不同步骤；**仅 #6→1126、#10→1064 两处错误码绑定**；B3 复用 #6 但**无绑定、仅观察**；`criteria_steps` 照录 W00；不复制路径、账号、库文件名、函数实参或完整报错；语法用 `text` 抽象占位、不拼可运行库操作；历史 `SONAME`/函数名/实参/测试库/报错正文均脱敏；`plugin_dir` 值省略、`performance_schema` 不展示条目、`mysql.func` 只记计数。
- 受限项只列前提、历史摘要与缺口；不写复现脚本、库名、路径、账号；不访问库文件、不执行加载/注销/调用/注册。

## 五项修正逐项结果

1. **按分支绑定**：B1 仅 #6 写 `绑定 errno=1126`；B2 仅 #10 写 `绑定 errno=1064`；不绑定阶段、原因、行或元数据；B3 两步（#7/#6）仅观察、无绑定，正文/scope/gap 移除“仅绑定错误码”；B5、DROP B1 的 gap 与文内去掉错套的 #6/#10。
2. **核实历史差异**：B #6 与 #7 库引用相同，函数名、普通/聚合、返回类型同时改变（不推单因素）；#16 是空库引用，与 #6 非空引用分开；不再写“解析失败与加载失败均 1126”；#10 IF NOT EXISTS 在 8.0.22 报 1064（按阅读页版本资料标注 **8.0.29+** 才支持）；#11–13 分开；#14 与 #15 同一内置名、后者另带 IF NOT EXISTS；B2 #42/#43 标识符分别 64/65 字符→1126/1059；#46 是存储函数、#47 不是成功注册或冲突规则证据。
3. **元数据范围**：B #17 与 #18 均**无 WHERE**；#17 是 `mysql.func` 全表计数 0、返回一行；#18 是 `performance_schema.user_defined_functions` 全表按名称排序的名称/返回类型两列、返回 5 行；#20 指定库 `SHOW FUNCTION STATUS` 空集；#21 仅按库筛选 `I_S.ROUTINES`（未限定函数类型）返回一行计数 0；C #43/#44 也是全表计数 0、5（无 WHERE），不能断言目标被移除；不抄条目/库名。
4. **诊断归属**：DROP B1：C #40、C2 #81 为 1305 错误；C #41、C2 #82 都是 errno=0 且**该步 warnings 附带 Note 1305**（逐步写全；C2 无独立诊断步骤不等于无附带 Note）；仅 C #42 有独立 `SHOW WARNINGS` 返回一行 Note 1305（不借给 C2）；C 非限定名、C2 库限定名（名称解析对照，不证明可加载函数注销）；C #43/#44 全表计数 0/5 范围不同，不能断言目标被移除；将“D 运行”改为 **C**；文档规则/历史现象/候选前提分开。
5. **一致性和边界**：README/两页/branches/交接一致；历史 run 相对路径保留；表内无悬空反引号；抽象语法、逐步摘要、观测缺口；无路径/账号/库文件名/实参/完整报错；未改原版。

## 跨主题对照（存储例程、名称解析、元数据）

| 对照点 | E09R1 可加载函数 | 已核边界（链接） | 观测项/缺口（不含受限操作） |
|---|---|---|---|
| 存储例程 vs 可加载函数 | CREATE B1 普通/AGGREGATE、库引用空/非空、返回类型；B2 版本语法/内置名；B3 两步观察；B5 标识符长度/引用形式/存储函数同名；DROP B1 缺失/IF EXISTS/诊断 | [E01R1 存储过程/存储函数](../../docs/sql-8022/core/e01r1/README.md)：CREATE/ALTER/DROP 存储例程、调用与元数据；[E08R1 SERVER 定义](../../docs/sql-8022/core/e08r1/README.md)：实例级定义/元数据/权限前提；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：DDL/事务边界 | B5 #46 存储函数成功、#47 同名+SONAME 1126 不推可加载函数成功/冲突规则；B2 #20/#21 存储例程视角不替代可加载清单；不执行加载/调用/注册/卸载 |
| 名称解析 | B2 IF NOT EXISTS（8.0.22 1064；版本资料 8.0.29+）与内置同名 1585 分开；B5 64/65 字符→1126/1059；B3 多因素不推单因素；DROP 缺失/IF EXISTS；C 非限定 vs C2 库限定仅名称解析对照 | [E01R1](../../docs/sql-8022/core/e01r1/README.md)：命名/同名类别/缺失与 IF EXISTS；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：错误/版本边界；[E08R1](../../docs/sql-8022/core/e08r1/README.md)：实例级命名空间/精确读回 | 同码不推成功/阶段/单因素；#14/#15 不单归因内置名；#42/#43 64/65 字符分开；C2 名称解析不证明注销；候选仅前提/缺口 |
| 元数据与诊断 | B #17 `mysql.func` 全表计数 0（一行）与 #18 `performance_schema.user_defined_functions` 全表 5 行（无 WHERE）；#20 指定库空集、#21 按库计数 0 一行；C #43/#44 全表 0/5；C #41/C2 #82 附带 Note 1305、仅 C #42 独立诊断 | [M2R1](../../docs/sql-8022/core/m2r1/README.md)：元数据/诊断/`SHOW WARNINGS` 时序；[E08R1](../../docs/sql-8022/core/e08r1/README.md)：对象/元数据/实际生效分开；[E01R1](../../docs/sql-8022/core/e01r1/README.md)：成功码/读值分开 | 计数 vs 清单行、无 WHERE、不同表/范围分开；附带 Note 与独立诊断分开；C 的 Note 不借给 C2；不展示条目/路径/账号/实参/完整报错 |

各主题页链接回本表；不链接未修订候选作为已核依据。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E09/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E09/audit_refs.py e09r1
python3 -B reviews/breadth-8022/core-loop/check.py E09R1
```

- `shasum`：E09 原件 **6/6 OK**，exit 0。
- `audit_refs.py e09r1`：**exit 0，无 inspect 项**；`PASS source mapping only: 8 branches, 33 references, 30 steps, 4 runs, 2 bound errors, 3 observed and 3 candidates`；`B #6/#7 same library reference, #16 empty reference, #17 count=0, #18 five rows; B2 #42/43 lengths 64/65; C #41 and C2 #82 both Note 1305, C #42 independent confirmation`；无 sensitive/executable text 提示。
- `check.py E09R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E09R1", "topics": 2, "branches": 8, "links": 37, "status": "structure_only", "files": 6, "evidence": {"behavior": 2, "error_no_rows": 2, "observed": 3, "candidate": 3}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 未运行数据库/未执行加载/调用/注册/卸载/受限操作、未访问库文件/服务；新例为未来观测项/前提/缺口；2 behavior/3 observed/3 candidate 原级保留；仅两处错误码绑定。
- 不推断成功注册/卸载/组件/插件/实际加载；不把存储函数或存储例程视角当可加载函数结论；不复制路径/账号/库名/实参/完整报错；不写复现脚本/库操作；不复制手册；未提交推送；只新增 `breadth-work/e09r1/` 与 `handoff/e09r1.md`。
