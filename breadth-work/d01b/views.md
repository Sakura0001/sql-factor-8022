# 视图专题：逐层检查（LOCAL/CASCADED/下层自带选项）、依赖与删除

[本批 README](README.md) · [索引](index.jsonl) · [CREATE VIEW](topics/15.1-CREATE-VIEW.md) · [ALTER VIEW](topics/15.1-ALTER-VIEW.md) · [DROP VIEW](topics/15.1-DROP-VIEW.md) · [DDL 场景](../../docs/sql-8022/ddl-scenarios.md)

**专题 ID**　`D01b-VIEWS`（交叉专题，不计入 7 个 statement ID / 不新增 index 行）　**版本**　8.0.22　**风险**　中/高　**证据等级**　文档核对 + 历史绑定/观察；未运行 SQL

> 本专题把视图的“定义/可更新性/CHECK OPTION 逐层检查/依赖失效/删除”串起来；未运行 SQL。CREATE/ALTER/DROP VIEW 中大量分支只绑定成功码，**不能以视图创建/修改/删除成功推出元数据或基表行正确**；B4 的 1368 有特定前置状态（TEMPTABLE 非可更新），不能泛化。

## 1. 三层视图与逐层检查（独立初态）

```sql
CREATE DATABASE d01b_vw;
USE d01b_vw;
CREATE TABLE t(id INT PRIMARY KEY, a INT);
INSERT INTO t VALUES (1,10),(2,20);
-- 下层自带 CHECK OPTION：只允许 a>10
CREATE VIEW v_low AS SELECT id,a FROM t WHERE a>10 WITH CHECK OPTION;
-- 上层：LOCAL 只查本层；CASCADED 还查下层
CREATE VIEW v_high_local AS SELECT id,a FROM v_low WHERE a>0 WITH LOCAL CHECK OPTION;
CREATE VIEW v_high_casc  AS SELECT id,a FROM v_low WHERE a>0 WITH CASCADED CHECK OPTION;
```
**独立初态**：分别建 `d01b_vw_local` / `d01b_vw_casc`（各自空库+同种子），不要在同一视图上反复 ALTER 后比较。
**预期**（按手册语义；下层自带 CHECK OPTION 与 LOCAL 的组合为 precheck 要求但历史未构造，须独立验证并单独记录）：
- `v_high_casc`：`INSERT (3,5)` 预期 1369（下层 a>10 不满足；CASCADED 检查下层）；`INSERT (4,15)` 成功。
- `v_high_local`：上层自身 `a>0` 对 `(3,5)` 通过；下层 `v_low` 自带 CHECK OPTION 在 LOCAL 下是否额外强制（手册/历史未明确）→ **待验证点**，不预设成功/1369；`INSERT (4,15)` 两层都满足，预期成功。
- 基表 `t` 只应出现两层均允许的行；失败行不得写入；`CHECK_OPTION` 读回：v_low/v_high_casc=`CASCADED`，v_high_local=`LOCAL`。

## 2. 单层 CHECK OPTION 与不可更新组合

- 可更新单层视图 `v AS SELECT id,a FROM t WHERE a>5 WITH CHECK OPTION`：默认 CASCADED，`IS_UPDATABLE=YES`；`INSERT (5,20)` 成功、`INSERT (6,5)` 1369、`UPDATE SET a=5` 1369；基表仅新增合法行。
- 不可更新组合：`SELECT COUNT(*)...`/`DISTINCT`/`GROUP BY`/`UNION`/`TEMPTABLE` **带** CHECK OPTION 预期 1368（B8 绑定聚合+CHECK OPTION）；**不带** CHECK OPTION 的聚合视图创建成功、`IS_UPDATABLE=NO`、UPDATE 报 1288（须单独核，不能用 1368 覆盖该路径）。
- **ALTER B4 的 1368 前置**：历史第 12 步使 v1 `ALGORITHM=TEMPTABLE`，第 19 步带列别名 `(x,y)`；第 23 步 `ALTER VIEW ... WITH CASCADED CHECK OPTION` 才 1368；第 24 步 `CHECK_OPTION=NONE, IS_UPDATABLE=NO`；第 25 步 `INSERT v1` 报 1471（不是 1369）。独立复现须先固定 TEMPTABLE；另立可更新 MERGE 视图的 CASCADED/LOCAL 成功初态（见 ALTER A3a/A3b/A3c）。

## 3. 定义冻结、依赖与逐层失效

```sql
ALTER TABLE t ADD COLUMN extra INT;  -- v_min 仍正常，定义冻结
CREATE VIEW v_s AS SELECT id,s FROM t; ALTER TABLE t DROP COLUMN s;
SELECT id,s FROM v_s;                -- 1356；CHECK TABLE v_min 仍 OK
ALTER VIEW v1 AS SELECT id FROM t;   -- 使依赖 v2 失效
SELECT * FROM v2;                     -- 1356；SHOW CREATE VIEW v2 仍可读
```
- 基表增列不破坏已有视图；删除被引用列/改父视图列集后，依赖视图保留定义但查询 1356；`CHECK TABLE` 报 Error/Corrupt（按历史观察独立核）；重建同名底层视图/表是否自动恢复上层未测，不预设。
- **B6 ALTER 下层条件**：`va AS SELECT a,b FROM vt WHERE a<2`；`vb ... LOCAL` 下 `INSERT (5,50)` 成功（LOCAL 不查 va）；`ALTER VIEW vb ... CASCADED` 后 `INSERT (5,50)` 预期 1369；核对基表无 a=5。
- 独立初态：LOCAL、CASCADED、下层自带 CHECK OPTION 三组分别建库；不把历史 `alter-view-check-option` 中“下层无检查选项且两层条件均违反”的 1369 当逐层差异证据。

## 4. 删除与依赖（DROP VIEW）

- **B1/B4 共用 `repl-drop-view.json#10`**：第 10 步只绑定 DROP v1 成功；B1 无依赖、B4 有 v2 依赖。**不能声称两次独立验证**；删除后逐项查 `I_S.VIEWS`（v2 仍在）、`SELECT v2` 1356、`SHOW CREATE v2` 可读、`CHECK TABLE v2` Error/Corrupt、基表 t 行保留；再 DROP v2。
- `DROP VIEW ma, mb` 只删列表；`DROP VIEW mc, nosuch` 1051 后不得部分删除（历史观察，独立核）；`IF EXISTS` 对不存在视图幂等；`DROP VIEW IF EXISTS t` 仍 1347（表）；`nodb.v` 1051；`DROP VIEW` 缺名 1064；`RESTRICT`/`CASCADE` 被接受、连用 1064；依赖场景下 CASCADE 是否永不级联删除需独立验证（手册称忽略，历史未覆盖完整闭环）。
- 失败后查 VIEWS/依赖视图/基表行；重建同名底层视图后上层是否恢复未测。

## 5. 缺口

- CREATE/ALTER/DROP VIEW 共 15 个仅成功码分支需独立核对元数据/行；B4 1368 前置、B6 下层条件/下层自带选项、B8 无检查选项路径、B7 命名/列别名边界、DROP B1/B4 共用证据、CASCADE 依赖闭环均为重点；DEFINER/INVOKER 多用户权限、OR REPLACE 依赖影响、EXPLAIN 计划差异未测；不复制手册正文。
