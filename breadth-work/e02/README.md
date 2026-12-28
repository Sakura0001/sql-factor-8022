# MySQL 8.0.22 DML 三主题：DO、HANDLER、INSERT DELAYED（E02）

**任务标记**　`SQL8022-CORE-E02-3f5e0545cbbc`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E02 预检](../../reviews/breadth-8022/core-loop/E02/precheck.md) · [E01R1 例程/CALL](../e01r1/README.md) · [M1R1 事务](../m1r1/README.md) · [M2R1 诊断](../m2r1/README.md) · [本批交接](../handoff/e02.md)

本批按 dispatch 只做 **3 主题 29 分支**：`DO`、`HANDLER`、`INSERT DELAYED`（`IMPORT TABLE`、`LOAD XML` 留后批）。**仅静态文档；未运行 SQL/数据库、未执行 CALL/锁操作/受限操作、未改权限/全局设置/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。**

## 交付（仅 `breadth-work/e02/`）

- `README.md`
- 3 主题：`topics/15.2-DO.md`、`topics/15.2-HANDLER.md`、`topics/15.2-INSERT-DELAYED.md`
- `index.jsonl`（3 行）、`branches.jsonl`（**29 行**）
- 交接：`breadth-work/handoff/e02.md`

## 计数与等级

29 分支：**28 behavior、1 observed**（DO B5 ROW_COUNT）；无 pending/candidate/restricted。`criteria_steps` 照录 W00；`step-map` 11 run/275 关联（227 未绑定）；48 项绑定中 20 项含行集、13 项纯错误、15 项仅成功；仅 criteria 标绑定；`warnings` 不作绑定；`criterion.expect_errno/expect_rows` 原值写入 scope/next（空数组=已判空集，缺字段不默认成功）。

## 跨主题对照

| 对照点 | E02（本批） | 已核边界 | 独立初态/预期/清理 |
|---|---|---|---|
| CALL 诊断时点 | `DO` 无结果集但可有警告/副作用；`DO 1+1` 后 ROW_COUNT 必须紧接目标、不预插查询（B5 observed）；`DO CAST('x' AS DATE)` 警告仅观察 | **E01R1 CALL**：成功码与后续读值/行/诊断分开；CALL 后立即 SHOW WARNINGS，handler/嵌套/触发器副作用不能由成功码替代；**M2R1 SHOW WARNINGS**：每组重触发、上限/总数/CALL 四条、工具附加区分 | 种子 t/过程；`DO` 后立即读变量/ROW_COUNT 或 SHOW WARNINGS；CALL 后读变量/结果集/行；每句独立重置；清理过程/表/会话变量 |
| 事务读可见性 | HANDLER B8：InnoDB 表 t 四行，A 打开句柄；B `START; INSERT (5,50,500)` 未提交；A `READ PRIMARY LAST` 仍 (4,30,400)；B ROLLBACK 后仍 (4,30,400)；另 B COMMIT 对照、A 关闭重开读 | **M1R1**：未提交修改对 B 不可见、COMMIT 后可见、ROLLBACK 恢复；DDL 隐式提交；**E01R1**：CALL/DROP 在事务中的隐式提交与 DML 哨兵 | A/B 两连接、种子 t；B 未提交/A 读旧/回滚/提交；关闭重开；读回行、句柄状态、诊断；清理 B 事务/句柄/表 |
| INSERT 冲突更新 | INSERT DELAYED B7：`base(1,10)`；`INSERT DELAYED INTO base VALUES (1,99) ON DUPLICATE KEY UPDATE v=v+1` 成功→(1,11)；另 REPLACE 另核、批量行、缺表/优先级 1064 | **E01R1 CALL B5**：过程内 INSERT 3 后表三行（成功码与三行分开）；**M1R1**：写入回滚/隐式提交与 B 快照；**M2R1**：错误/诊断与 `SHOW WARNINGS` | 种子 base 插 (1,10)；重复键更新前后读 (1,10)→(1,11)；不带 DELAYED 对照；REPLACE 另核；不把 MyISAM 当可回滚；SHOW WARNINGS 紧跟；清理 |

各主题页“跨主题对照”链接回本表；不重建受限/跨用户/真实账号/本机路径；不复制历史定义者/敏感值。

## 三主题核对要点

1. **DO 9 分支**：B1 无结果集/无行变化；B2 `DO @a:=1+1`→2、`LAST_INSERT_ID(7)`→7、多表达式；B3 `DO CAST('x' AS DATE)` 成功+警告（1292 仅观察）；B4 非法形状 `DO`/`DO id FROM t`/`DO *`/`DO 1 FROM t`/`SELECT (DO 1)`/`SELECT 1 WHERE DO 1` 各错误（1064/1096）；B5 observed：`DO 1+1; SET rc=ROW_COUNT()` 过程后 `@rc=0`，ROW_COUNT 紧接目标、客户端自动查询另核；B6 空列表 1064、多表达式成功；B7 `SELECT fdo()`=42（criteria #22 仅绑 rows=[[42]]）与 BEFORE INSERT 触发器真正命中；B8 `GET_LOCK('e2lock',0)`=1、`DO RELEASE_LOCK` 成功、`IS_FREE_LOCK`=1、`DO 1/0, CAST('x' AS UNSIGNED)` 成功+警告；锁仅本组/独立会话/零等待/兜底释放；B9 `DO (SELECT v FROM t)` 多行 1242、聚合/单行成功。
2. **HANDLER 12 分支**：每组完整表/引擎/索引/种子/连接/别名；B1 OPEN→FIRST→NEXT→CLOSE 与未打开 1109（#40 仅绑 1109，回查前一步）；B2 等值/前缀/范围/过滤/主键（r2-handler #14–18）；B3 `PRIMARY LAST` (4,30,400)；B4 `LIMIT 2`/`LIMIT 1,2`/`WHERE id>2`/`NEXT WHERE id>3` 四行；B5 `OPEN AS h` vs 限定库 OPEN/READ（1109/1064）；B6 视图 1347 不外推引擎；B7 OPEN 后 DDL/TRUNCATE 1109（#59 回查前一步）；B8 双连接未提交写/回滚/提交/关闭重开（#28/#30 同绑 (4,30,400)）；B9 `<=`/`<`/`LIMIT 0`/未打开 1109（空集与错误分开）；B10 仅 FLUSH+READ LOCK 成功，不证明 NEXT/状态、不扩写锁管理；B11 缺表 1146 与缺键 1176 分开；B12 末行后 NEXT 空集。
3. **INSERT DELAYED 8 分支**：8.0.22 关键字接受/传统异步语义被忽略，3005 警告仅观察；B1 成功+mi 行 (1,10)；B2 优先级在 DELAYED 前（LOW/HIGH DELAYED）1064；B3 缺表 1146；B4 临时表成功 + `REPLACE DELAYED` 另核 (1,10)→(1,999)；B5 视图 dv→基表 base (1,10)；B6 优先级在 DELAYED 后（DELAYED LOW/HIGH）1064（与 B2 区分）；B7 已有冲突键 `ON DUPLICATE KEY UPDATE v=v+1` 得 (1,11)；B8 批量两行；每组给不带 DELAYED 独立对照，SHOW WARNINGS 紧跟目标，非事务引擎不当可回滚。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E02
```

```json
{"batch": "E02", "topics": 3, "branches": 29, "links": 36, "status": "structure_only", "files": 7, "evidence": {"behavior": 28, "success_only": 10, "error_no_rows": 10, "observed": 1, "with_rows": 8}}
```

`check.py` exit **0**；3 ID、29 分支、citation/criteria、nodes/sections、36 本地链接全部通过；证据分类与预检一致（28 behavior / 1 observed；8 行集、10 错误无行集、10 仅成功）。

## 遗留

- 本批未运行数据库/未执行 CALL/锁/受限操作；新对照为未验设计；observed 原级保留；DO B5 ROW_COUNT 仅历史参考+独立设计。
- 传统异步语义/3005 警告/优先级两种顺序/非事务引擎/视图/临时表/缺表/冲突/批量按原 run；HANDLER 1347 不外推引擎；B10 不证明 NEXT/状态、不扩写锁管理；不复制手册；未提交推送；只新增 `breadth-work/e02/` 与 `handoff/e02.md`。
