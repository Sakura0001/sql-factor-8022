# MySQL 8.0.22 XA START（含 BEGIN 别名）与 XA END（E12R1 完整返修）

**任务标记**　`SQL8022-CORE-E12R1-50c637e68d74`（E12 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E12 预检](../../reviews/breadth-8022/core-loop/E12/precheck.md) · [E12 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E12/assessment.md) · [本批交接](../handoff/e12r1.md)

本目录是 **E12 完整返修（E12R1）**：2 主题、10 原分支；历史逐条保留并仅作历史；新增对照为正文与 `next_check` 同步的未执行 SQL 文本；保留 **5 pending/5 observed、全部无绑定**。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不扩写断连/进程/实例级操作；不批量处置 RECOVER。** 原件 `breadth-work/e12/` 未改（`delivery.sha256` 6/6 OK）。

## 交付（仅 `breadth-work/e12r1/`）

- `README.md`
- 2 主题：`topics/15.3-XA-START.md`、`topics/15.3-XA-END.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**10 行**）
- 交接：`breadth-work/handoff/e12r1.md`

## 计数与保留

- 10 分支：5 pending（XA START B1/B2；XA END B1/B2/B5）、5 observed（XA START B3/B4/B5；XA END B3/B4）；全部无绑定、`criteria_steps=[]`；7 run/192 关联/137 去重步；逐条历史表保留 run/conn/seq/SQL/errno/rows/warnings、原分级与原引用；4 条空结果（rows=[]）与含诊断引用保留；历史与原分支断言不升级。

## 五项修正结果

1. **xid 必填**：两页语法改为 `XA {START|BEGIN} xid [JOIN|RESUME]`、`XA END xid [SUSPEND [FOR MIGRATE]]`，`xid: gtrid [, bqual [, formatID]]`，**gtrid 必填、bqual/formatID 依次可选**；删除 `[xid]` 可选写法；**可写形式与 8.0.22 实测 1398 分列**；xa-basic #27–32 无 RESUME（RESUME 另引 xa-recover2），#28 仅上下文、不单独断言自动提交/可见性；START B5 64 字节 bqual 成功与最大 formatID 成功注明为 B2 旁证（来源 xa-xid-forms/xa-formatid-max），不改 B5 步骤；区分 xa-basic #44–45 无活动分支、#32 回滚与 END B3 新设 ACTIVE 错配（后者预期列**待验**，不预填 1399）；不把 1397 泛化到所有未知 XID。
2. **START B2/B3 建表与双连接**：B2 先 `CREATE TABLE e12db.e12_t` + 初态核查在 XA 外，再逐例独占 XID/读回/残留检查；B3 删除未落地 INSERT 与相关表清理，仅保留 XA 状态对照。B2 补 c1/c2 同 gtrid/formatID、不同 bqual 固定时序：c1 `e12_gx,e12_bx,7`、c2 `e12_gx,e12_by,7`；RECOVER 按无序集合核两行及 bqual 长度/字节；各自原连接 ROLLBACK 决议。
3. **END 读回与阶段**：END B1 新增独立观察者 c2（autocommit=1、READ COMMITTED、无旧快照、无 XA），在 END 后、PREPARE 后、COMMIT/ROLLBACK 后分别按键读回，与 c1 状态/RECOVER 分列；END B3 ACTIVE 内 DDL 为专设负例（与 XA 外正常建表区分，检查 e12_ddl 不存在及意外成功残留）；END B5 的 p3/p4 补 c2 按键读回；START B1 的 BEGIN 别名不改变决议方式（同 END→PREPARE→COMMIT），ONE PHASE 另列组；START B5 formatID 对照固定 gtrid/bqual，仅在已结束独立组间改目标因子。
4. **XID/环境/状态收尾**：各组只在独占隔离环境使用本组保留的新 XID，列实际字面量/字节/连接/未决集合/状态；不使用 `e12_*`/`e12_l*` 统称或未列完整清单；RECOVER 空集不排除 ACTIVE/IDLE；正常/异常写清 ACTIVE/IDLE/PREPARED/已决/本地事务分路收尾；先确认归属/当前状态/前一语句返回；意外成功或失败停原路径，状态不明只记录；不批量 RECOVER/不操作不明 XID；清理仅限本组成功创建且确认归属对象并核残留。
5. **诊断与读回顺序**：全文与 next 同步；每个 XA/INSERT/CREATE/DROP/ROLLBACK/START TRANSACTION 目标后同连接立即 `SHOW WARNINGS`，再独立读回；补齐 14 处 RECOVER、3 处 CONVERT XID 及初始化语句的即时诊断；普通初始化/读回（非诊断目标）标注；历史无诊断不补造；保留原表格式/引用/等级。

## 跨主题对照（XA 状态、XID 字节、事务/诊断）

| 对照点 | E12R1 XA START/END | 已核边界（链接） | 观测项/缺口 |
|---|---|---|---|
| XA 状态机 | xid 必填；START/BEGIN 与 END 的 ACTIVE/IDLE/PREPARED 阶段；重复 START/END、ACTIVE 错配、PREPARE 后状态；ONE PHASE 位置 | [M1R1](../../docs/sql-8022/core/m1r1/README.md)、[E11R1 备份锁](../../docs/sql-8022/core/e11r1/README.md)、[M2R1](../../docs/sql-8022/core/m2r1/README.md) | 仅历史+未执行对照；失败 START/END 不假定开始/结束；现场状态不误当 XID 非法；不批量 RECOVER |
| XID 字节与显示 | gtrid/bqual 64/65；formatID -1/4294967295；文本/十六进制/位字面量/三段；双连接不同 bqual；RECOVER 原始 vs CONVERT | [M2R1](../../docs/sql-8022/core/m2r1/README.md)、[E10 ALTER INSTANCE](../../docs/sql-8022/core/e10/README.md)、[E08R1 SERVER 定义](../../docs/sql-8022/core/e08r1/README.md) | 不泛化未知 XID 错误；不由两端推断全范围；历史 RECOVER 行原样保留；不批量处置 |
| 本地事务/诊断 | 本地事务中 XA START 1400；XA 中 START TRANSACTION 1399；同连接两方向；c2 观察者按键读回；每目标 SHOW WARNINGS 后读回 | M1R1、M2R1、E11R1、E10 | 同连接不冒充跨连接；读回与 c1 状态/RECOVER 分列；不涉及断连/进程/实例级 |

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E12/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E12/audit_refs.py e12r1
python3 -B reviews/breadth-8022/core-loop/check.py E12R1
```

- `shasum`：E12 原件 **6/6 OK**，exit 0。
- `audit_refs.py e12r1`：**exit 0，无 inspect 项**；`PASS map: 10 branches, 0 criteria, 192 refs, 137 steps, 7 runs, empty rows / diagnostics refs 4 36`；`historical field flags {}`（历史表/引用/诊断码/空集字段无遗漏）。
- `check.py E12R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E12R1", "topics": 2, "branches": 10, "links": 34, "status": "structure_only", "files": 6, "evidence": {"pending": 5, "observed": 5}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；5 pending/5 observed 原级；全部无绑定；新增对照为未执行文本。
- 不把现场状态误当 XID 非法；不把失败 START/END 当已开始/已结束；不泛化 1397/1399；不把同连接当跨连接；不跨运行拼接；不批量处置 RECOVER；不涉及断连/进程/实例级；不复制手册；未提交推送；只新增 `breadth-work/e12r1/` 与 `handoff/e12r1.md`。
