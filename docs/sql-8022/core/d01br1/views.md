# 视图专题：两层逐层检查（LOCAL/CASCADED/下层自带选项）、依赖与删除

> 文档复核版，保留历史判据。新增对照尚未在 MySQL 8.0.22 执行。

[本批 README](README.md) · [索引](index.jsonl) · [CREATE VIEW](topics/15.1-CREATE-VIEW.md) · [ALTER VIEW](topics/15.1-ALTER-VIEW.md) · [DROP VIEW](topics/15.1-DROP-VIEW.md) · [DDL 场景](../../ddl-scenarios.md)

**专题 ID**　`D01b-VIEWS`（交叉专题，不计入 7 个 statement ID / 不新增 index 行）　**版本**　8.0.22　**风险**　中/高　**证据等级**　文档核对 + 本地手册 + 历史绑定/观察；未运行 SQL

> 本专题把视图的“定义/可更新性/CHECK OPTION 逐层递归/依赖失效/删除”串起来；未运行 SQL。CREATE/ALTER/DROP VIEW 中大量分支只绑定成功码，**不能以视图创建/修改/删除成功推出元数据或基表行正确**；B4 的 1368 有特定前置状态（TEMPTABLE 非可更新），不能泛化。

## 1. 两层视图与逐层检查（手册 `view-check-option` 27.5.4；8.0.22 未测单列）

本地官方手册 `view-check-option` 规则：**LOCAL 先查本层 WHERE，然后递归到下层视图，并按下层自己的声明应用同样规则**；CASCADED 递归时给下层临时加上 `WITH CASCADED CHECK OPTION`；下层无 CHECK OPTION 时，其 WHERE 不被检查（但 LOCAL 仍递归，只是下层没有检查可施加）。**这是两层视图（下层 v_low + 上层 v_high），不是三层**；v_low/v_high 是两个视图对象，不是三个层级。

上层 `a>0`、下层 `a>10`，分别建三个**独立空库/独立初态**（不要在同一视图上反复 ALTER 后比较）：

| 独立初态 | 下层声明 | 上层声明 | a=5 的手册预期 | a=15 正例 |
|---|---|---|---|---|
| c1 `d01b_vw_c1` | `v_low AS SELECT id,a FROM t WHERE a>10`（**无** CHECK OPTION） | `v_high AS SELECT id,a FROM v_low WHERE a>0 WITH LOCAL CHECK OPTION` | **写入成功**；基表 t 有 (3,5)；但下层 WHERE a>10 过滤它，`v_low`/`v_high` 均不可见 | 写入成功；t、v_low、v_high 均可见 (4,15) |
| c2 `d01b_vw_c2` | 同 c1 无 CHECK OPTION | `v_high ... WITH CASCADED CHECK OPTION` | **1369 拒绝**；基表无 (3,5) | 写入成功；t、v_low、v_high 均可见 |
| c3 `d01b_vw_c3` | `v_low ... WHERE a>10 WITH CHECK OPTION`（**自带**） | `v_high ... WITH LOCAL CHECK OPTION` | **1369 拒绝**（LOCAL 递归到下层，下层自带 CHECK OPTION 检查 a>10；与手册 v1/v2 示例一致）；基表无 (3,5) | 写入成功；t、v_low、v_high 均可见 |

```sql
-- 每个初态：t(id INT PRIMARY KEY, a INT), 插入 (1,10),(2,20)
-- c1 的 v_low 无 CHECK OPTION；c2/c3 分别按上表建 v_low；再建各自 v_high
INSERT INTO v_high VALUES (3,5);     -- c1 成功但不可见；c2/c3 1369
INSERT INTO v_high VALUES (4,15);    -- 三组都应成功
SELECT * FROM t; SELECT * FROM v_low; SELECT * FROM v_high;  -- 各层+基表都查；区分“写入但不可见”与“未写入”
SELECT TABLE_NAME, CHECK_OPTION, IS_UPDATABLE FROM information_schema.VIEWS
WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('v_low','v_high');
```
**独立预期**：c1 a=5 写入但视图不可见、a=15 各层/基表可见；c2、c3 a=5 1369、无基表行；c2/c3 a=15 各层/基表可见；CHECK_OPTION 读回（无检查处 NONE；自带处 CASCADED；上层 LOCAL/CASCADED 各自值）；失败行不得写入基表。**8.0.22 上三组为返修新增独立设计，未实测**；不能把历史 `alter-view-check-option` 中下层无检查且条件均被违反的 1369 当逐层差异证据。

## 2. 单层 CHECK OPTION 与不可更新组合

- 可更新单层 `v AS SELECT id,a FROM t WHERE a>5 WITH CHECK OPTION`：默认 CASCADED，`IS_UPDATABLE=YES`；`INSERT (5,20)` 成功、`INSERT (6,5)` 1369、`UPDATE SET a=5` 1369；基表仅新增合法行。
- **B8 原 #65 形态是 GROUP BY 聚合**：`CREATE VIEW v_grp AS SELECT a,COUNT(*) AS c FROM vt GROUP BY a WITH CHECK OPTION` → 1368、无视图残留；**简化聚合** `SELECT COUNT(*) AS c ... WITH CHECK OPTION` 的 1368 单独记录；**无检查选项路径** `v_grp_nc`/`v_agg_nc` 创建成功、`IS_UPDATABLE=NO`、UPDATE 1288、基表行不变；不把三者混为一条。
- **ALTER B4 的 1368 前置**：历史第 12 步使 v1 `ALGORITHM=TEMPTABLE`，第 19 步带列别名 `(x,y)`；第 23 步 `ALTER VIEW ... WITH CASCADED CHECK OPTION` 才 1368；第 24 步 `CHECK_OPTION=NONE, IS_UPDATABLE=NO`；第 25 步 `INSERT v1` 报 1471（不是 1369）。独立复现须先固定 TEMPTABLE；另立可更新 MERGE 视图的 CASCADED/LOCAL 成功初态（ALTER A3a/A3b/A3c）。

## 3. 定义冻结、依赖与 B6（补齐初态）

**独立初态 `d01b_vw_dep`**（依赖段对象全部定义；为可执行，t 使用 a/b/s 四列）：
```sql
CREATE TABLE t(id INT PRIMARY KEY, a INT, b VARCHAR(10), s VARCHAR(20));
INSERT INTO t VALUES (1,10,'x','a'),(2,20,'y','b');
CREATE VIEW v_min AS SELECT id,a FROM t;
CREATE VIEW v1 AS SELECT id,a,b FROM t;
CREATE VIEW v2 AS SELECT * FROM v1;
```
**动作**：
```sql
ALTER TABLE t ADD COLUMN extra INT;       -- v_min 仍正常（定义冻结）
SELECT id,a FROM v_min ORDER BY id;
CREATE VIEW v_s AS SELECT id,s FROM t;
ALTER TABLE t DROP COLUMN s;
SELECT id,s FROM v_s;                     -- 1356
CHECK TABLE v_min;                        -- OK
ALTER VIEW v1 AS SELECT id FROM t;        -- 父视图列集改变
SELECT * FROM v2;                         -- 1356；v2 仍保留、SHOW CREATE v2 仍可读
ALTER TABLE t DROP COLUMN a;              -- v1/v2 亦将因 a 失效（独立观察，按需）
```
- 基表增列不破坏已有视图；删除被引用列或改父视图列集后，依赖视图保留定义但查询 1356；`CHECK TABLE` 报 Error/Corrupt（历史观察，独立核）；重建同名底层视图/表后上层是否自动恢复未测。
- **B6（A4）**：`vt(a,b)` 插 `(1,10),(2,20)`；`va AS SELECT a,b FROM vt WHERE a<2`；`vb AS SELECT a,b FROM va WHERE a>0 WITH LOCAL CHECK OPTION`；**第一次** `INSERT vb (5,50)` 成功（LOCAL 不查 va 的 a<2），随后按 A4 `DELETE FROM vt WHERE a=5` 清理；再 `ALTER VIEW vb ... WITH CASCADED CHECK OPTION`；第二次 `INSERT vb (5,50)` 预期 1369、基表无 a=5、CHECK_OPTION=CASCADED。第一次成功与第二次拒绝分开记录。
- **A3c**：三组独立初态按 §1；c1 写入但视图不可见，c2/c3 拒绝；a=15 正例各层/基表都查。

## 4. 删除与依赖（DROP VIEW）

- **B1/B4 共用 `repl-drop-view.json#10`**：第 7 步已建 `v2 AS SELECT id FROM v1 WHERE a>10`，第 10 步 `DROP VIEW v1` 是**有依赖时**删除；不能声称两次独立验证，也不能把第 10 步当无依赖场景。删除后逐项查 `I_S.VIEWS`（v2 仍在）、`SELECT v2` 1356、`SHOW CREATE v2` 可读、`CHECK TABLE v2` Error/Corrupt、基表 t 行保留；再 DROP v2。
- **无依赖路径另设初态**（`d01b_d1solo`，仅 `v_solo`，不标成 #10 场景）：`DROP VIEW v_solo` 成功后 VIEWS 0、基表行保留。
- `DROP VIEW ma, mb` 只删列表；`DROP VIEW mc, nosuch` 报 1051 后**立即**回读 VIEWS 确认 mc 仍在（列表失败不部分删除；若 mc 消失即记录失败），再做 `DROP VIEW IF EXISTS`；`DROP VIEW IF EXISTS t` 仍 1347（表）；`nodb.v` 1051；缺名称 1064；`RESTRICT`/`CASCADE` 被接受、连用 1064；依赖场景下 CASCADE 是否永不级联删除需独立初态验证（手册称忽略，历史未覆盖完整闭环）。
- 失败后查 VIEWS/依赖视图/基表行；重建同名底层视图后上层是否恢复未测。

## 5. 缺口

- CREATE/ALTER/DROP VIEW 共 15 个仅成功码分支需独立核对元数据/行；B4 1368 前置、B6 下层条件/下层自带选项、B8 无检查选项路径、B7 命名/列别名边界、DROP B1/B4 共用证据、CASCADE 依赖闭环均为重点；DEFINER/INVOKER 多用户权限、OR REPLACE 依赖影响、EXPLAIN 计划差异未测；不复制手册正文。
