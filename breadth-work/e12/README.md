# MySQL 8.0.22 XA START（含 BEGIN 别名）与 XA END（E12）

**任务标记**　`SQL8022-CORE-E12-e38ae2ee8053`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E12 预检](../../reviews/breadth-8022/core-loop/E12/precheck.md) · [本批交接](../handoff/e12.md)

本批按 dispatch 只做 **2 主题 10 分支**：`XA START`（含 `BEGIN` 别名，5）、`XA END`（5）。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不扩写断连/进程/实例级操作；不批量处置 RECOVER。**

## 交付（仅 `breadth-work/e12/`）

- `README.md`
- 2 主题：`topics/15.3-XA-START.md`、`topics/15.3-XA-END.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**10 行**）
- 交接：`breadth-work/handoff/e12.md`

## 计数、等级与上下文

- 10 分支：**5 pending**（XA START B1/B2；XA END B1/B2/B5）、**5 observed**（XA START B3/B4/B5；XA END B3/B4）；**全部无绑定**，`criteria_steps=[]`；7 run/192 关联/137 个不同步骤；保留原级/citation；历史 scope/表按完整 run、conn、seq、errno、rows 与 warnings 列出；同步骤跨分支保留；空集按 `rows=[]` 确认。
- **上下文不能丢**：F1/xa-recover2 #35–36 的 1399 发生在同一 c1 已准备 g2,b1,9（#31–34）之后，不能断言 X'0078FF' 非法；F2/xa-supp #19 返回两行（gxby、gxbx），#20 发生在 c1 已准备 gx,bx,7 的背景，不能当独立重复 XID 验证；F1/xa-basic #27–32 的 JOIN/RESUME/SUSPEND 失败后不能假定 XA 已开始（#28 不在本分支引用，属普通自动提交背景）；#61–67 是同一连接上本地事务与 XA 的两方向，不冒充跨连接；#40–43 重复 START 1399 后 END/ROLLBACK。
- **不跨运行拼接**：历史按原 run 分列；新增对照为未执行文本，与历史分开。

## 关键边界

- **状态错误 vs XID 边界**：1399（XAER_RMFAIL）是现场状态错误（重复 START/END、本地事务与 XA 冲突、已 PREPARE、ACTIVE 错配、XA 内 DDL）；1397（XAER_NOTA）为未知 XID；1400（XAER_OUTSIDE）为本地事务中 XA START；1398（XAER_INVAL）为 JOIN/RESUME、SUSPEND/SUSPEND FOR MIGRATE 等不支持形式；1064 为长度/负 formatID 等语法/取值失败。**不把现场状态误当 XID 非法**。
- **XID 字节边界**：gtrid 64 字节成功、65 字节 1064；bqual 64 字节成功、65 字节 1064；formatID -1 为 1064、4294967295 成功；不由两个端点推断全部范围已验证。RECOVER 原始行与 CONVERT XID 显示分开（x1 vs 0x7831；g4+64 字节 bqual 行；formatID 4294967295）。
- **END/PREPARE/ONE PHASE 阶段**：END 后 ROLLBACK 行不可见；END→PREPARE→RECOVER→COMMIT 后可见；END 后 IDLE：COMMIT 无 ONE PHASE 1399、ROLLBACK 0；END 后 COMMIT ONE PHASE 0；ACTIVE 时或 PREPARE 后 COMMIT ONE PHASE 1399（PREPARE 后 RECOVER 可见，再 ROLLBACK 决议）；ONE PHASE 位置错误不当成功。
- **XA END 状态错误**：END 后重复 END 1399；ACTIVE 时 END 另一 XID 1399；XA 内 DDL 1399；PREPARE 后 END 1399；未知 XID 的 END/PREPARE 按会话状态记 1399，COMMIT/ROLLBACK 未知 XID 1397；失败 END 不假定进入 IDLE/PREPARED。
- **BEGIN 别名**：#34–36 单列，与 START 同流程（END、COMMIT ONE PHASE）；不把 BEGIN 当本地事务。
- **新增对照**：每个分支正文与 next_check 均给独立 SQL 文本（未执行）：隔离空库 e12db、专用 c1/c2、独占新 XID、InnoDB 表/唯一行、DDL 在 XA 外；写清初态、标识字节、每步状态、预期、异常分支；每目标先记返回码/行，同连接立即 `SHOW WARNINGS`，再按键读回；异常按已知状态收尾；未确认状态/归属停止并报告；不批量处置 RECOVER；不对不明 XID 操作；不涉及断连/进程/实例级操作。

## 跨主题对照（XA 状态、事务、诊断）

| 对照点 | E12 XA START/END | 已核边界（链接） | 观测项/缺口 |
|---|---|---|---|
| XA 状态机 | START/BEGIN 与 END 的 ACTIVE/IDLE/PREPARED 阶段；重复 START/END、ACTIVE 错配、PREPARE 后状态；ONE PHASE 位置 | [M1R1](../../docs/sql-8022/core/m1r1/README.md)：显式事务/回滚/行值；[E11R1 备份锁](../../docs/sql-8022/core/e11r1/README.md)：实例/表锁与事务边界；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：诊断/版本 | 仅历史返回与未执行对照；不把失败 START 当 XA 开始；不把现场状态当 XID 非法；不批量处置 RECOVER |
| XID 字节与显示 | gtrid/bqual 64/65；formatID -1/4294967295；文本/十六进制/位字面量/三段；RECOVER 原始 vs CONVERT | [M2R1](../../docs/sql-8022/core/m2r1/README.md)：元数据/诊断；[E10 ALTER INSTANCE](../../docs/sql-8022/core/e10/README.md)：实例级边界；[E08R1 SERVER 定义](../../docs/sql-8022/core/e08r1/README.md)：实例级对象/精确读回 | 不由两端推断全范围；历史 RECOVER 行原样保留；不批量处置；不跨连接 |
| 本地事务/诊断 | 本地事务中 XA START 1400；XA 中 START TRANSACTION 1399；同连接两方向；行可见性按 COMMIT/ROLLBACK 读回 | M1R1、M2R1、E11R1；[E10](../../docs/sql-8022/core/e10/README.md)：实例级操作边界 | 同连接不冒充跨连接；失败后按状态收尾；不涉及断连/进程/实例级 |

各主题页链接回本表；不链接未修订候选作为已核依据。

## 两主题核对要点

1. **XA START（5）**
   - B1 pending：START 基本（#6–13）、START+ONE PHASE（#21–26）、BEGIN 别名（#34–36）；含 RECOVER 空集与行可见性。
   - B2 pending：三段文本、X'7831'、b'01111000'、64 字节 bqual、formatID 4294967295；F2 两连接不同 bqual（#19 两行）、#20 已准备背景；RECOVER/CONVERT 显示分开。
   - B3 observed：JOIN/RESUME 1398；失败后 XA END 1399、ROLLBACK 1397；#28 不在引用；失败 END SUSPEND 后普通 END 成功；正常 START/END/ROLLBACK 对照。
   - B4 observed：#35–36 前已准备 g2,b1,9（现场 1399，不断言 X'0078FF' 非法）；#40–43 重复 START；#61–67 本地事务与 XA 两方向；F2 #20 背景。
   - B5 observed：64/65 字节 gtrid/bqual、formatID -1/4294967295；不由两端推断全部范围。
2. **XA END（5）**
   - B1 pending：END→ROLLBACK 不可见；END→PREPARE→RECOVER→COMMIT 可见；F2 #11 RECOVER 空集。
   - B2 pending：SUSPEND / SUSPEND FOR MIGRATE 1398；失败后普通 END 仍成功（#9、#16）。
   - B3 observed：重复 END 1399；ACTIVE 错配 END 1399；XA 内 DDL 1399；PREPARE 后 END 1399；未知 XID END/PREPARE 1399、COMMIT/ROLLBACK 1397；失败不假定 IDLE/PREPARED。
   - B4 observed：END 的 XID 形式与 START 对齐（文本三段、十六进制、位字面量、64 字节 bqual、formatID 4294967295）；RECOVER 原始/CONVERT 分开。
   - B5 pending：END 后 IDLE 动作（COMMIT 无 ONE PHASE 1399、ROLLBACK 0）；END 后 ONE PHASE 0；ACTIVE/PREPARE 后 ONE PHASE 1399；PREPARE 后 RECOVER 可见、ROLLBACK 决议。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E12
```

```json
{"batch": "E12", "topics": 2, "branches": 10, "links": 34, "status": "structure_only", "files": 6, "evidence": {"pending": 5, "observed": 5}}
```

`check.py` exit **0**；2 ID、10 分支、citation/criteria（全空）、nodes/sections、34 本地链接全部通过；证据分类与预检一致（5 pending / 5 observed；无绑定）。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；5 pending/5 observed 原级；全部无绑定；新增对照为未执行文本。
- 不把现场状态误当 XID 非法；不把失败 START/END 当已开始/已结束；不把同连接当跨连接；不跨运行拼接；不由两端推断全范围；不批量处置 RECOVER；不涉及断连/进程/实例级；不复制手册；未提交推送；只新增 `breadth-work/e12/` 与 `handoff/e12.md`。
