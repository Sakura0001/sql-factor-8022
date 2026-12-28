# MySQL 8.0.22 核心因子 D01b：ALTER TABLE PARTITION、FOREIGN KEY、CREATE/ALTER/DROP VIEW、CREATE/DROP TRIGGER

**任务标记**　`SQL8022-CORE-D01b-83b8a33d0362`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [逐主题 CSV](../../reviews/breadth-8022/core-20261221/topics.csv) · [D01b 验收准备](../../reviews/breadth-8022/core-loop/D01b/precheck.md) · [本批交接](../handoff/d01b.md)

本批按 `reviews/breadth-8022/core-loop/PLAN.md` 的“DeepSeek 每批交付约定”执行 **D01b 七项**：`ALTER TABLE PARTITION`、`FOREIGN KEY`、`CREATE VIEW`、`ALTER VIEW`、`DROP VIEW`、`CREATE TRIGGER`、`DROP TRIGGER`，并附**分区、外键、视图**三个专题。**只做静态审查和文档，未运行 SQL/数据库、未执行页内示例、未改旧稿/证据/审查/调度、不提交推送、不复制手册正文。**

## 交付文件（仅 `breadth-work/d01b/`）

- `README.md`（本文件）
- `topics/15.1-ALTER-TABLE-PARTITION.md`、`topics/15.1-FOREIGN-KEY.md`、`topics/15.1-CREATE-VIEW.md`、`topics/15.1-ALTER-VIEW.md`、`topics/15.1-DROP-VIEW.md`、`topics/15.1-CREATE-TRIGGER.md`、`topics/15.1-DROP-TRIGGER.md`
- `partitioning.md`、`foreign-keys.md`、`views.md`（交叉专题，不新增 statement ID）
- `index.jsonl`（7 行；稳定 ID/name/category/aliases/path/version/nodes/sections/risk/status/gaps）
- `branches.jsonl`（**59 行**；branch_id/citation/scope/gap/next_check/criteria_steps，citation 与 criteria 照录 W00）
- 交接：`breadth-work/handoff/d01b.md`

## 总体计数与证据分类

| 主题 | 稳定 ID | 原分支 | 仅成功码 |
|---|---|---:|---:|
| [ALTER TABLE PARTITION](topics/15.1-ALTER-TABLE-PARTITION.md) | `15.1-ALTER-TABLE-PARTITION` | 11 | 8 |
| [FOREIGN KEY](topics/15.1-FOREIGN-KEY.md) | `15.1-FOREIGN-KEY` | 12 | 2 |
| [CREATE VIEW](topics/15.1-CREATE-VIEW.md) | `15.1-CREATE-VIEW` | 9 | 5 |
| [ALTER VIEW](topics/15.1-ALTER-VIEW.md) | `15.1-ALTER-VIEW` | 7 | 5 |
| [DROP VIEW](topics/15.1-DROP-VIEW.md) | `15.1-DROP-VIEW` | 5 | 5 |
| [CREATE TRIGGER](topics/15.1-CREATE-TRIGGER.md) | `15.1-CREATE-TRIGGER` | 7 | 0 |
| [DROP TRIGGER](topics/15.1-DROP-TRIGGER.md) | `15.1-DROP-TRIGGER` | 8 | 0 |
| **合计** |  | **59** | **25** |

- **47 behavior**：14 个绑定预期行（含混合错误/行/成功步骤），25 个只绑定成功码，8 个含错误码但无预期行。
- **11 observed**：`ALTER TABLE PARTITION#B8`、`FOREIGN KEY#B5`、`CREATE TRIGGER#B2/B4/B6/B7`、`DROP TRIGGER#B1/B2/B3/B4/B6`。
- **1 restricted**：`FOREIGN KEY#B9`（CTAS 含外键导致服务端崩溃的引用记录；只标引用范围，不写复现方案、不作常规候选）。
- 风险：`ALTER TABLE PARTITION`、`FOREIGN KEY`、`DROP VIEW`、`CREATE TRIGGER`、`DROP TRIGGER` 为**高**（数据丢失/级联/依赖/副作用）；`CREATE VIEW`、`ALTER VIEW` 为**中**。状态：全部 `document_checked`（静态文档核对，不是行为验收）。
- **25 个仅成功码分支**：
  - `ALTER TABLE PARTITION`：B1 B2 B3 B4 B7 B9 B10 B11
  - `FOREIGN KEY`：B1 B12
  - `CREATE VIEW`：B1 B2 B3 B5 B9
  - `ALTER VIEW`：B1 B2 B3 B5 B6
  - `DROP VIEW`：B1 B2 B3 B4 B5
  - 这些分支在 `scope` 明确写“仅绑定成功码”，`gap` 说明成功码不证明结构/元数据/行/日志/失败残留，`next_check` 给出独立检查；各主题页有专项案例。

## 针对 D01b 验收准备的重点修正/设计

1. **分区维护（B1–B4/B7/B9–B11 仅成功码）**：每个动作使用**每分区可区分种子行**（如 p0=(1,1985)、p1=(2,1992)、p2=(3,1996;4,1998)、p3=(5,2000;6,2001)）；分别核对维护前后 `I_S.PARTITIONS` 定义、每分区主键集合、全表行数与失败残留。`DROP/TRUNCATE` 的丢失是预期效果，先记录再执行；`REORGANIZE` 按新边界核对重分布；`B9/B10/B11` 分别独立初态核对；`B8` 只保留 observed 引用（DISCARD 后 1814、IMPORT 1812；完整导出-导入闭环不构造）。
2. **交换两侧种子**：`t1` 的 p0 放 `(1,1985)`、p1 放 `(2,1992)`，`nt` 放 `(9,1980)`；交换后逐侧/逐分区核对 `t1` 与 `nt` 行集互换、总行数不变，再换回；越界 1737、结构 1736、缺分区 1735、缺表 1146、INSTANT 列 1731/1736 失败后查两侧不变；`WITHOUT VALIDATION` 单独观察，不当默认。
3. **外键 B12**：`foreign-key-new.json#11` 仅断言建表成功；独立初态 p1–p4 各 `(1)`（被引用）与 `(2)`（不受影响），c1–c4 各 `(1)` 与对照 `(2)`；逐项核对 CASCADE/SET NULL/RESTRICT/NO ACTION、更新与删除、未引用行保留、1451 后不变、事务 ROLLBACK 后父子完全恢复。
4. **B4/B5/B9/B10/B11 外键**：B3 依赖负例逐项（3780/1822/1239/1170/3733/1215/1506/MyISAM/SET DEFAULT 分歧）；B4 复合 FK 默认 MATCH SIMPLE 部分 NULL；B5 observed 的 MATCH FULL/PARTIAL/SIMPLE 仅观察；B6 foreign_key_checks/3730/1553/3776；B7 级联不激活子表触发器（目标行与日志行分开）；B9 restricted 仅引用 `M/ctas-fk-crash-min.json#8`/`variant#5`，不写复现。
5. **CREATE VIEW B3**：`repl-create-view.json#32` 仅 UPDATE v_min 成功；补视图与基表更新前后值、兄弟行不变、INSERT/DELETE 映射；**B8** 带 CHECK OPTION 聚合视图 1368 与无 CHECK OPTION 聚合视图（成功、`IS_UPDATABLE=NO`、UPDATE 1288）分开，不混为一条；B4 用 LOCAL 放行/CASCADED 拒绝的两层独立初态。
6. **ALTER VIEW B4**：第 23 步 1368 之前，v1 是第 12 步设置的 `ALGORITHM=TEMPTABLE`（非可更新）且第 19 步带列别名 `(x,y)`；第 24 步 `CHECK_OPTION=NONE, IS_UPDATABLE=NO`、第 25 步 INSERT 报 1471；须先固定该前置，并另立 updatable MERGE 视图 CASCADED/LOCAL 成功初态、下层自带 CHECK OPTION 初态；B6 用 `va(a<2)/vb(LOCAL→CASCADED)`，先 LOCAL 放行 `(5,50)`，ALTER 后 CASCADED 预期 1369。
7. **DROP VIEW B1/B4 共用证据**：二者 `criteria_steps` 都是 `repl-drop-view.json#10`；B1 无依赖、B4 有 v2 依赖，**不能声称两次独立验证**；删除后分别查 v1/v2 存在、`SELECT v2` 1356、`SHOW CREATE v2` 可读、`CHECK TABLE v2`、基表 t 两行不变；B3 的 RESTRICT/CASCADE 在依赖视图上的语义（手册称忽略）需独立初态，不把 CASCADE 当级联删除。
8. **CREATE TRIGGER B1**：绑定 `B/create-trigger.json#10` 的行集 `(1,11)`；用无触发器（v=10、日志空）/BEFORE（v=11、日志空）/AFTER（v=11、日志新增）三组对照，目标行与日志行分开；B5 用 TRUNCATE（日志 delete=0）、REPLACE（delete+insert）、ODKU（insert+update 10→70）、DROP TABLE（触发器消失）分别核对日志行；B4 生成列赋值历史接受但静默忽略，保留分歧。
9. **DROP TRIGGER B5**：`trigger-tx.json#7=(1,7)`、`#9=空集`；时序为 START TRANSACTION→INSERT→(1,7)→ROLLBACK→空；再 START TRANSACTION→INSERT→(2,7)→DROP TRIGGER（DDL 隐式提交）→ROLLBACK 仍保留 (2,7)；再 INSERT (3,100) 不再变 7、TRIGGERS=0；不能只看 DROP 成功。
10. **受限/observed**：B9 只标引用范围；B8 分区表空间仅 observed；MATCH/触发器生成列/FOUTO/LOAD DATA 等 observed 不升级；不构造文件级/CTAS 崩溃复现。

## 证据与判据规则

- `branch_id`、`citation`、`criteria_steps` 逐行照录 W00 `catalog.jsonl` 与 `claim_review.criteria_steps`（缺省空数组）；59 行无增删、无重复。
- `scope`：仅成功码只写“仅绑定成功码”；错误码分支只证明指定错误；有行/元数据绑定的写明期望行/字段；observed 写明“只作观察，不升级”；restricted 写明引用范围。
- `gap`：分支 unknown + 观察/成功码/受限限制；无 unknown 的也记录独立复验要求，不写“无缺口即通过”。
- `next_check`：可独立判定的初态/动作/断言/查询/失败残留/清理；关键分支给出可区分种子行与前后元数据/行集/日志；不只写“再跑一次”。
- 版本：目标 8.0.22；不把 8.0.46 手册/后续版本行为当 8.0.22；8.0.23+ 新语法不纳入。
- 历史：本批未运行数据库；W00/R1/R2/R3/R4/R6 等步骤/期望是历史证据，不是本批新实测；页内 SQL 是待验证设计，不能直接当已通过。

## 自检与缺口

- 结构校验：`python3 -B reviews/breadth-8022/core-loop/check.py D01b` 实际输出：
  ```json
  {"batch": "D01b", "topics": 7, "branches": 59, "links": 118, "status": "structure_only", "files": 14, "evidence": {"behavior": 47, "with_rows": 14, "observed": 11, "success_only": 25, "error_no_rows": 8, "restricted": 1}}
  ```
  exit **0**；7 个主题、59 个分支、118 个本地链接、14 个文件（含交接），citation/criteria 与 W00 一致，证据分类与 queue/precheck 基线一致（47 behavior / 14 with_rows / 25 success_only / 8 error_no_rows / 11 observed / 1 restricted）。
- 人工/只读核对：59 分支 citation/criteria 与 W00 完全一致；25 成功码清单与 queue/precheck 分类一致；B1/B4 DROP VIEW 共用 #10 已显式说明；B12/B4/B8/B3/触发器/删除触发器重点用例含独立初态、可区分种子和失败残留。
- 主要缺口：并发/锁/元数据锁（分区 DDL、交换、删除视图/触发器）；多级级联/自引用/触发器交互；B9 restricted 与 B8 表空间闭环；B4/B6 下层自带 CHECK OPTION 的 LOCAL 语义；B5/B7/B8 仅给定初态；B1–B4/B7/B9–B11、B1/B12、B1/B2/B3/B5/B9、B1/B2/B3/B5/B6、B1–B5 VIEW 等仅成功码分支均待后续隔离验证；逐项见各页 `缺口` 与 `branches.jsonl`。
