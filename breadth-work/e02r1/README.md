# MySQL 8.0.22 DML 三主题：DO、HANDLER、INSERT DELAYED（E02R1 完整返修）

**任务标记**　`SQL8022-CORE-E02R1-b09d39ce7336`（E02 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E02 预检](../../reviews/breadth-8022/core-loop/E02/precheck.md) · [E02 首轮复核/七组返修](../../reviews/breadth-8022/core-loop/E02/assessment.md) · [本批交接](../handoff/e02r1.md)

本目录是 **E02 完整返修（E02R1）**：3 主题、29 原分支；历史只放 scope 与历史表（完整 run 相对路径/conn/seq/绑定类型与值）；`next_check` 为独立新设计（不混 run#seq/历史清单/通用每句查警告）；仅 `criteria_steps` 标绑定；保留 28 behavior/1 observed 原级。**仅静态文档；未运行 SQL/数据库、未执行 CALL/锁/受限操作、未改权限/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/e02/` 未改（`delivery.sha256` 7/7 OK）。

## 交付（仅 `breadth-work/e02r1/`）

- `README.md`
- 3 主题：`topics/15.2-DO.md`、`topics/15.2-HANDLER.md`、`topics/15.2-INSERT-DELAYED.md`
- `index.jsonl`（3 行）、`branches.jsonl`（**29 行**）
- 交接：`breadth-work/handoff/e02r1.md`

## 计数与证据边界

29 分支：28 behavior、1 observed（DO B5）；`criteria_steps` 照录 W00；`step-map` 11 run/275 关联：227 观察、48 绑定（20 行集、13 纯错误、15 仅成功）；`criterion.expect_errno/expect_rows` 原值写入 scope/历史表；空数组=已判空集；缺字段不默认成功；`warnings` 不绑定。`audit_refs.py` 复核 **exit 0、无 inspect 项**（无 history_in_next、missing_full_scope_path、administrative_action、short_ddl、typo）。

## 七组修正逐项结果

1. **全批**：scope 逐条写完整 run 相对路径、conn、seq、绑定类型/值；未绑定明写观察；历史只在 scope/历史表；`next_check` 只写独立新设计（无 run#seq/历史列表/通用每句查警告）；表/索引/别名完整，七处 `id PK` 改有效 DDL；SQL 一行一条、操作不在 `--` 后；只清理本组对象/会话；新设计未验。
2. **DO**：B2/B3/B5 拆分独立组：赋值后看 1287、日期转换后看 1292 各为观察，另测合法日期/变量值（@a=2、2020-01-01 成功）；`DO 1+1` 后 ROW_COUNT 不跨语句判定：过程 `pdrc` 内 `SET rc=ROW_COUNT()`→@rc=0，直接无自动查询新对照预期 0；B7 #22 只绑 42，触发器加 `@trg_hit=NEW.id` 命中标记与无触发器 dt2 对照；B8 区分 GET_LOCK/DO RELEASE_LOCK/IS_FREE_LOCK，锁名 `e02r1_lock_a` 仅本组、零等待、拿不到即停、只在本连接释放；B9 多行 1242。
3. **HANDLER B1–B5**：每组独立 OPEN/定位/读/CLOSE，完整 HANDLER 语句；B1 关闭后报 1109（不再把 NEXT/CLOSE 藏注释）；B2/B4 给 r2-handler #14–18、r1-handler #21–24 精确行集；B5 别名 `OPEN AS h` 与限定名 `HANDLER d.t OPEN` 分两组，关闭后再开不复用名称。
4. **HANDLER B6/B7**：m 改 **MEMORY**（非 MyISAM）；1347 仅视图，MEMORY `m OPEN` 为 1031 观察；B7 改 ALTER TABLE t ADD COLUMN c INT 后 COUNT 4、READ NEXT 1109（#59 仅绑 1109），TRUNCATE 组另开；DDL 后重开核列 c/行数；去掉 DROP 归因。
5. **HANDLER B8–B12**：B8 A 打开、B 未提交插入 (5,50,500)、A 读 (4,30,400)、B 回滚、A 再读 (4,30,400)；另组 B 提交、A 结束旧快照/关闭重开读 (5,50,500)；B9 用 hn/k_ik，`< (2)`/`LIMIT 0` 空集；B10 从新用例移除刷新加锁/解锁，只引历史（#40/#49 仅成功码；#42/#46 观察 (1,10)、#50 观察 1192 不混时点）与缺口；B11 1146 与 1176（t 已打开）分开；B12 末行后空集。
6. **INSERT DELAYED**：每组重置并给完整 CREATE TABLE/CREATE TEMPORARY TABLE（tmp 不指定/不推断引擎）/CREATE VIEW/装载；REPLACE 先预置 mi (1,10)，#14 只绑成功、#16–17 观察 (1,999)；#18 成功与 #19 base 行分开；#25 更新成功与 #26 (1,11) 分开；#29 与 #30 两行分开；两种优先级顺序（LOW/HIGH 在 DELAYED 前 vs DELAYED 后）各自区分绑定/观察；逐组给去 DELAYED 真实对照 SQL/行值；3005 观察，缺表最终 1146。
7. **README 跨主题**：缺表 1146 与优先级 1064 不混；CALL 中普通 DML 可回滚，不笼统写 CALL 隐式提交；DROP PROCEDURE 使先前写入提交单列；事务写清谁写谁读/旧快照；链接已核 `docs/sql-8022/core/e01r1`、`m1r1`、`m2r1` 阅读版，不链接未修订候选。

## 跨主题对照（链接已核阅读版）

| 对照点 | E02R1 | 已核边界（链接） | 独立初态/预期/清理 |
|---|---|---|---|
| CALL 诊断时点 | `DO` 无结果集但可有警告/副作用；`DO 1+1` 后 ROW_COUNT 紧接目标、不跨语句；`DO CAST('x' AS DATE)` 1292 仅观察 | [E01R1 CALL](../../docs/sql-8022/core/e01r1/README.md)：成功码/读值/行/诊断分开、CALL 后 SHOW WARNINGS；[M2R1 SHOW WARNINGS](../../docs/sql-8022/core/m2r1/README.md)：重触发/上限/总数/工具附加 | 种子 t/过程；DO 后立即读变量/ROW_COUNT 或 SHOW WARNINGS；CALL 后读变量/结果集/行；每句独立组；清理 |
| 事务读可见性 | HANDLER B8：A 打开；B `START; INSERT (5,50,500)` 未提交；A `READ PRIMARY LAST` (4,30,400)；B ROLLBACK；A 再读 (4,30,400)；另组 B 提交、A 结束旧快照/关闭重开读 (5,50,500) | [M1R1](../../docs/sql-8022/core/m1r1/README.md)：未提交不可见/ROLLBACK/COMMIT/DDL 隐式提交；[E01R1](../../docs/sql-8022/core/e01r1/README.md)：DROP PROCEDURE 隐式提交（不是 CALL 隐式提交） | A/B 两连接、种子 t；谁写谁读、旧快照；未提交/回滚/提交/关闭重开；读行、句柄状态；清理 B 事务/句柄/表 |
| INSERT 冲突更新 | INSERT DELAYED B7：base 预置 (1,10)；`INSERT DELAYED ... ON DUPLICATE KEY UPDATE v=v+1` 成功→(1,11)；REPLACE 另核→(1,99)；去 DELAYED 对照同 (1,11) | [E01R1 CALL B5](../../docs/sql-8022/core/e01r1/README.md)：过程内 INSERT 3 后三行、成功码与行分开；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：写入回滚/隐式提交；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：诊断 | base 插 (1,10)；重复键更新前后 (1,10)→(1,11)；REPLACE (1,99)；不带 DELAYED 对照；SHOW WARNINGS 紧跟；清理/重置 |

## 三主题核对要点

1. **DO**：B1 无结果/行；B2 赋值 2、LAST_INSERT_ID=7、1287 观察；B3 1292 观察+合法日期；B4 1064/1096；B5 过程 @rc=0 与直接新对照 0；B6 空列表 1064；B7 fdo()=42 + 触发器 @trg_hit=1/无触发器对照；B8 GET_LOCK=1→DO RELEASE_LOCK→IS_FREE=1 + 警告组；B9 1242。
2. **HANDLER**：B1 打开→FIRST→NEXT→CLOSE→1109；B2 五行；B3 LAST/PREV；B4 翻页/过滤；B5 别名/限定名两组；B6 视图 1347、MEMORY 1031；B7 ALTER/TRUNCATE→1109 + 重开核列/行数；B8 未提交/回滚/提交/关闭重开；B9 hn/k_ik 空集/1109；B10 只历史/缺口；B11 1146/1176；B12 空集。
3. **INSERT DELAYED**：B1 成功+行/3005 观察+去 DELAYED 对照；B2 两序 1064+对照；B3 1146；B4 tmp 成功+REPLACE 预置 (1,10)→(1,999)；B5 视图/基表+对照；B6 两序 1064+对照；B7 预置 (1,10)+ON DUP KEY→(1,11)+对照/REPLACE；B8 批量两行+对照；每组重置。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E02/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E02/audit_refs.py breadth-work/e02r1/branches.jsonl
python3 -B reviews/breadth-8022/core-loop/check.py E02R1
```

- `shasum`：E02 原件 **7/7 OK**，exit 0。
- `audit_refs.py`：**exit 0**，无 `inspect` 项（references 227 / rows 20 / error 13 / success 15；无 history_in_next、missing_full_scope_path、administrative_action、short_ddl、typo）。
- `check.py E02R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E02R1", "topics": 3, "branches": 29, "links": 50, "status": "structure_only", "files": 7, "evidence": {"behavior": 28, "success_only": 10, "error_no_rows": 10, "with_rows": 8, "observed": 1}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 未运行数据库/未执行 CALL/锁/受限操作；新设计为未验对照；observed 原级保留；3005/1287/1292 仅观察。
- 传统异步/优先级两序/非事务引擎/视图/MEMORY/临时表/缺表/冲突/批量按原 run；B10 只历史/缺口；不执行锁管理；不复制手册；未提交推送；只新增 `breadth-work/e02r1/` 与 `handoff/e02r1.md`。
