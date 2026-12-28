# MySQL 8.0.22 存储例程与 CALL（E01R1 完整返修）

**任务标记**　`SQL8022-CORE-E01R1-4135a34ddb1c`（E01 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E01 预检](../../reviews/breadth-8022/core-loop/E01/precheck.md) · [E01 首轮复核/八组返修](../../reviews/breadth-8022/core-loop/E01/assessment.md) · [逐条 findings](../../reviews/breadth-8022/core-loop/E01/findings.jsonl) · [本批交接](../handoff/e01r1.md)

本目录是 **E01 完整返修（E01R1）**：7 主题、49 原分支；按 `E01/step-map.jsonl` 与 `criterion.errno`/`criterion.rows` 重写分支 scope/next_check；正文与 next_check 分开写原判据与独立对照；仅 `criteria_steps` 标绑定；保留 26 behavior/20 observed/3 candidate 原级。**仅静态文档；未运行 SQL/数据库、未执行 CALL、未做受限操作、未改权限/全局设置/日志信任/组件、未改旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/e01/` 未改（`delivery.sha256` 11/11 OK）。

## 交付（仅 `breadth-work/e01r1/`）

- `README.md`
- 7 主题：`topics/15.1-CREATE-PROCEDURE.md`、`15.1-ALTER-PROCEDURE.md`、`15.1-DROP-PROCEDURE.md`、`15.1-CREATE-FUNCTION-STORED.md`、`15.1-ALTER-FUNCTION.md`、`15.1-DROP-FUNCTION-STORED.md`、`15.2-CALL.md`
- `index.jsonl`（7 行）、`branches.jsonl`（49 行）
- 交接：`breadth-work/handoff/e01r1.md`

## 修正总览（28 项错误/51 项行集被写成成功）

- 逐条按 `step-map` 的 `criterion.errno`/`criterion.rows` 及原 run 的 `expect_errno`/`expect_rows` 重建：24 个受影响分支、79 处失真（28 错误 + 51 行集）已改为明确 `errno=…; rows=…`；`audit_refs.py` 复核 **exit 0，misleading_success 空、affected_branches 0**。
- `scope` 列每个 criteria 步骤的 run#seq、SQL 与实际 errno/rows；`next_check` 单独给独立初态/完整 SQL/读回/预期/清理；不堆叠跨运行历史 SQL、不用“按实际/成功/失败”代替预期；新设计不升级证据。
- 观察分支按原 run 核具体值/错误；candidate 仅范围。

## 八组修正逐项结果

1. **全批**：`criterion.errno/rows` 与原始 `expect_errno/expect_rows` 对齐；同名 run 区分（`B/create-procedure.json` vs `R2/ddl/create-procedure.json`）；scope 明示错误码/结果列/值或仅成功码边界；敏感字段只列稳定部分/引用；next_check 独立种子/SQL/读回/预期/清理；不把文档新设计当实测。
2. **CREATE PROCEDURE**：`SQL_DATA_ACCESS`（非 `DATA_ACCESS`）；#3–8 依次创建/ROUTINES/定义/CALL [[1]]/重名 1304/限定名；#46 IF NOT EXISTS 在 8.0.22 为 1064；#56–57 为 1318、1414；`p_io` 先 `SET @io=7` 再传 5，读回 10、12 和新行 (5,12)；字符集固定客户端字节/HEX/排序；缺表过程创建→CALL 1146→补表后成功分开。
3. **ALTER PROCEDURE**：C2 #42 空特征成功、#48 CALL 得 1；C2/gaps2 #6–9 重复 COMMENT 后读 b、CONTAINS SQL→NO SQL 后读 NO SQL；R4 #12–14 multi/DEFINER/MODIFIES SQL DATA 并 CALL p(9)=9；#15/#22 1305、#16/18/19 1064、#17/20/21 原定义/结果；不改无参后引用旧结果。
4. **DROP PROCEDURE**：各自独立 p1/p3/q；去掉 `DROP PROCEDURE IF EXISTS q,p` 拼接（原运行每条单对象）；C #46–50 仅观察删除 p3 后回滚仍计数 0；DML 哨兵新增对照：A 更新 11 后删 p3 回滚，B 新读 11，不删直接回滚读 10；R4 #11/21/22/24 各 1305，#12/14/23 成功与 Note 分开。
5. **CREATE FUNCTION (STORED)**：用 `SELECT f()`；B #16–19 BINARY(4) 得 41000000/4、DECIMAL 得 1.23+Note 1265；#36 直接结果集 1415 与合法标量子查询分开；#37/38 1422、#39 1314 仅观察、#40 OUT 1064、#44 重名 1304；R2/readback/functions #6/7/9/11 =100、1264、2、7；B2/routines-events #12–13 缺表 1146、#14–15 SET 返回 a、#16–20 非严格 127/-128+1264、严格错误分列。
6. **ALTER FUNCTION**：C #18 空特征成功、#19 缺失 1305、#34–35 重复注释取 b；C2 #51 DETERMINISTIC/ #52 改返回与主体均 1064、#53 仍得 1；用 SHOW CREATE FUNCTION f1、SELECT f1() 和原元数据核验，不写 CALL 1。
7. **DROP FUNCTION (STORED)**：C #35–38 f3 返回 3、视图 v3、DROP 成功、读视图 1356；按单对象区分命名空间，删混合列表；R4 #16 是 LOWER 的 1305（非 ABS）；该边界及未注册可加载函数仅列历史，不加载/卸载/不对真实内置名做新操作。
8. **CALL**：r2-call #3–4 初态两行；#8–11 定义 `p(OUT ver, INOUT incr)`、`@inc=10`，CALL 只绑成功，读回 42、11；#13/14 插 3 后三行；call-errors #16 `pout_err(@y)` 1644；r1-call #15 两行 `(1,10),(2,20)`、#19 只绑第一结果集 [[1]]；#20/24 仅成功码，#21/23/25/28 分别观察 99、2、6、(1,11)；#29/30 为 1318、1414；新例给完整定义/参数/触发器实际插入；ROW_COUNT 单独重置且紧接 CALL，不先查警告；过程未显式释放时同会话 `EXECUTE sp1` 得 42、显式释放后 1243（对照 M2R1）；交叉表不混例程初态/值。

## 跨主题对照（以已核 M1R1/M2R1 为边界）

| 对照点 | E01R1 | M1R1/M2R1 边界 | 独立初态/预期/清理 |
|---|---|---|---|
| 动态 SQL 显式释放 vs 未释放 | 过程内 PREPARE 未释放时同会话 `EXECUTE sp1` 得 42；显式 `DEALLOCATE` 后 1243 | M2R1：释放后 1243、上限≠数量、`Com_stmt_reprepare` | 种子 t/过程；调用者 EXECUTE 42 vs 1243；清理语句/过程 |
| 调用后诊断 | CALL 后立即 SHOW WARNINGS；handler/嵌套/触发器副作用不能由成功码替代（B8/B9） | M2R1：各组重触发、上限/总数/CALL 四条、sql_notes、工具附加 | 种子过程/表；CALL 后同连接 SHOW WARNINGS/COUNT；恢复变量 |
| CALL 输出参数 | OUT/INOUT 初值 `@inc=10`→42、11；`@out=-99`；OUT 非变量 1414 | M2R1：SELECT INTO 哨兵/1172/1222/3954 | `p(OUT,INOUT)`；调用后读变量；失败后旧值；清理 |
| 事务中写回滚 | CALL 内 INSERT 三行；DROP PROCEDURE 在显式事务中隐式提交（B 读 11，不删回滚读 10） | M1R1：ROLLBACK/COMMIT/DDL 隐式提交、B 快照 | 种子 t(1,10)；START/UPDATE 11/DROP/ROLLBACK；B 读 11/10；清理 |
| 例程 DDL 隐式提交 | CREATE/ALTER/DROP 例程在事务中隐式提交；CALL 内写回滚按 M1R1 | M1R1：隐式提交/保存点/RELEASE | 独立种子/过程；START/UPDATE/DROP/ROLLBACK；过程不存在；清理 |
| 调用成功 vs 后续读值 | B1 两拼法 [[1]]；B2 成功码与 42/11 分开；B5 成功码+三行；B7 #19 仅第一结果集 [[1]] | M2R1：CALL 后诊断、ROW_COUNT 候选紧接目标调用 | 各例独立过程/表/变量；读结果集/行/变量/定义；失败后旧定义；清理 |

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E01/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E01/audit_refs.py breadth-work/e01r1/branches.jsonl
python3 -B reviews/breadth-8022/core-loop/check.py E01R1
```

- `shasum`：E01 原件 **11/11 OK**，exit 0。
- `audit_refs.py`：**exit 0**；`misleading_success={}`、`affected_branches=0`；tally 仍 51 rows/28 error/24 success/311 reference。
- `check.py E01R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E01R1", "topics": 7, "branches": 49, "links": 75, "status": "structure_only", "files": 11, "evidence": {"observed": 20, "behavior": 26, "error_no_rows": 7, "with_rows": 17, "candidate": 3, "success_only": 2}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 未运行数据库/未执行 CALL/未做受限操作；新对照为未验设计；26 behavior/20 observed/3 candidate 原级；observed 仅参考、candidate 仅范围。
- 日志/信任/权限/可加载函数仅历史前提；LOWER 内置边界仅历史引用、不新操作真实内置名；ROW_COUNT 候选不升级；不复制手册；未提交推送；只新增 `breadth-work/e01r1/` 与 `handoff/e01r1.md`。
