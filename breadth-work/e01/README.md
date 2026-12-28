# MySQL 8.0.22 存储过程、存储函数的建改删与 CALL（E01）

**任务标记**　`SQL8022-CORE-E01-721423b13196`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E01 预检](../../reviews/breadth-8022/core-loop/E01/precheck.md) · [跨批复核 M2R1](../m2r1/README.md) · [本批交接](../handoff/e01.md)

本批按 dispatch `topic_ids` 只做 **7 主题 49 分支**：`CREATE PROCEDURE`、`ALTER PROCEDURE`、`DROP PROCEDURE`、`CREATE FUNCTION (STORED)`、`ALTER FUNCTION`、`DROP FUNCTION (STORED)`、`CALL`。**仅静态文档；未运行 SQL/数据库、未执行 CALL、未做受限操作、未改权限/全局设置/日志信任/组件、未改旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。**

## 交付（仅 `breadth-work/e01/`）

- `README.md`
- 7 主题：`topics/15.1-CREATE-PROCEDURE.md`、`15.1-ALTER-PROCEDURE.md`、`15.1-DROP-PROCEDURE.md`、`15.1-CREATE-FUNCTION-STORED.md`、`15.1-ALTER-FUNCTION.md`、`15.1-DROP-FUNCTION-STORED.md`、`15.2-CALL.md`
- `index.jsonl`（7 行）、`branches.jsonl`（**49 行**）
- 交接：`breadth-work/handoff/e01.md`

## 计数与等级

49 分支：26 behavior、20 observed、3 candidate（`DROP PROCEDURE B3` automatic_sp_privileges、`DROP FUNCTION B3` 同名可加载函数、`CALL B6` ROW_COUNT）；无 pending/restricted。`criteria_steps` 照录 W00（103 项：51 行集、28 纯错误、24 仅成功）；`step-map` 18 run/414 关联仅定位，不整页复制；仅 criteria 标绑定；observed/candidate 保留原级。**调用成功与后续读值/行/诊断分开**；新对照为未验设计，每例独立种子/连接/完整 SQL/预期/清理。

## 跨主题对照

以已核 M1R1（事务与表锁）与 M2R1（会话、诊断、预处理、计划）为边界：

| 对照点 | E01（本批） | M2R1 边界 | M1R1 边界 | 独立初态/预期/清理 |
|---|---|---|---|---|
| 动态 SQL 显式释放 vs 未释放 | 过程内 `PREPARE`/`EXECUTE`/`DEALLOCATE` 不自动泄漏；调用者执行 1243（`DEALLOCATE B5`） | `PREPARE/EXECUTE/DEALLOCATE`：释放后 1243、上限≠数量、`Com_stmt_reprepare` | — | 种子 t；过程内显式释放→调用者 1243；未释放在调用者按实际；清理过程/语句 |
| 调用后诊断 | `CALL` 后立即 `SHOW WARNINGS`；handler/嵌套/触发器副作用不能由成功码替代（`CALL B8/B9`） | `SHOW WARNINGS` 每组重触发、上限/总数/CALL 四条、sql_notes、工具附加 | — | 种子过程/表；CALL 后同连接 SHOW WARNINGS/COUNT；错误无结果集；恢复变量 |
| CALL 输出参数 | OUT/INOUT 初值/调用/读出 42、11；`@out=-99`；多行 INTO 1172；OUT 非变量 1414 | `SELECT ... INTO` 变量：零行哨兵、1172/1222/3954 | — | 过程 p_io/p_out；`SET @out=-99,@inout=7`；CALL 后读变量；失败后核旧值；清理 |
| 事务中写回滚 | `CALL` 内 INSERT 行；`DROP PROCEDURE` 在显式事务中隐式提交（B2 DML 哨兵/ROLLBACK/B 读） | — | `ROLLBACK`/`COMMIT`/DDL 隐式提交；未提交对 B 不可见 | 种子 t(1,10)；START/UPDATE 11/DROP/ROLLBACK；B 新快照读 11；恢复/清理 |
| 例程 DDL 隐式提交 | `CREATE/ALTER/DROP PROCEDURE/FUNCTION` 在事务中隐式提交；`CALL` 事务内写回滚仍按 M1R1 | — | 隐式提交与 ROLLBACK 边界；`SAVEPOINT`/`RELEASE` | 独立种子 t、过程 p；START/UPDATE/DROP/ROLLBACK；B 读 11、过程不存在；清理 |
| 调用成功 vs 后续读值 | B1 两种拼法 [[1]]；B5 成功码 #13 与三行 #14 分开；B7 #19 仅 [[1]] 不代表多结果集取尽；B2 成功码 #10 与 42、11 不混 | CALL 后诊断与 `ROW_COUNT` 候选须紧接目标调用、禁止预插查询 | 行集/锁/事务状态分离 | 各例独立过程/表/变量；CALL 后读结果集/行/变量/定义；失败后旧定义；清理 |

各主题页“跨主题对照”链接回本表；不重建受限/跨用户场景、不用真实账号/密码/机器路径。

## 七主题核对要点

1. **CREATE PROCEDURE**：固定完整表种子/默认库/连接/sql_mode/字符集；`p_min` 最小单语句、`p_io` IN/OUT/INOUT、特征/体/命名；B1 CALL [[1]]、ROUTINES/SHOW CREATE、重名 1304；B7 创建时缺表成功、CALL 1146、建表后成功（创建/调用分开）。
2. **ALTER PROCEDURE**：仅改特征；B2 改体 `SELECT 2` 负例、B3 缺失、B4 空特征、B5 重复 COMMENT 按原 run；B6/B7 criteria 核 COMMENT/SQL SECURITY/数据访问、缺失/IF EXISTS/改体/改参数边界；失败后旧定义。
3. **DROP PROCEDURE**：B1 存在删除→1305；B2 显式事务内 DROP 隐式提交：DML 哨兵 UPDATE 11、ROLLBACK、B 新快照读 11、过程已删；B4 IF EXISTS 存在/缺失与 Note；B5 混合 `q,p` 存在/缺失对象状态；B6 限定名/同名函数保留/缺失；B3 candidate 仅前提。
4. **CREATE FUNCTION (STORED)**：最小返回/特征默认与显式值/返回转换/NULL；体限制（结果集/COMMIT/DDL/USE/缺 RETURN）按原 run；参数/子查询；B7 主体缺表创建成功、调用 1146、建表后成功；SET 返回/非严格溢出按原 run；日志/信任/权限仅前提，不加载组件。
5. **ALTER FUNCTION**：B1 COMMENT；B2 `RETURN 2` 负例；B3 缺失 1305/建后成功；B4 空特征；B5 DETERMINISTIC 变更核 SHOW CREATE/值；不把过程结果套函数。
6. **DROP FUNCTION (STORED)**：B1 存在删除→1305；B2 视图依赖下 DROP/调用前后；B4 IF EXISTS；B5 存在/缺失/混合对象状态；B6 内置函数/未注册可加载名/同名过程边界；B3 candidate 仅前提，不加载组件/不改权限。
7. **CALL**：B1 `CALL p0`/`p0()` 各 [[1]]；B2 OUT/INOUT 42/11 与成功码分列；B3 SIGNAL 1644；B4 结果集；B5 成功码+三行；B7 两条 SELECT/仅绑 [[1]] 不代表取尽多结果集；B8 handler/表行/变量；B9 嵌套 INOUT/BEFORE 触发器 CALL；B10 1318；B11 1414；B6 ROW_COUNT 候选紧接目标调用、不预插查询。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E01
```

```json
{"batch": "E01", "topics": 7, "branches": 49, "links": 74, "status": "structure_only", "files": 11, "evidence": {"observed": 20, "behavior": 26, "error_no_rows": 7, "candidate": 3, "with_rows": 17, "success_only": 2}}
```

`check.py` exit **0**；7 ID、49 分支、citation/criteria、nodes/sections、74 本地链接全部通过；证据分类与预检一致（26 behavior / 20 observed / 3 candidate；17 行集、7 错误无行集、2 仅成功）。

## 遗留

- 本批未运行数据库/未执行 CALL/未做受限操作；新对照为未验设计；observed/candidate 原级保留。
- 日志/信任/权限/可加载函数仅历史前提；ROW_COUNT 候选不升级；视图依赖/嵌套/触发器/多结果集按原 run；不复制手册；未提交推送；只新增 `breadth-work/e01/` 与 `handoff/e01.md`。
