# MySQL 8.0.22 备份锁与解锁：LOCK INSTANCE FOR BACKUP、UNLOCK INSTANCE（E11）

**任务标记**　`SQL8022-CORE-E11-899319826d4e`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E11 预检](../../reviews/breadth-8022/core-loop/E11/precheck.md) · [本批交接](../handoff/e11.md)

本批按 dispatch 只做 **2 主题 10 分支**：`LOCK INSTANCE FOR BACKUP`（5）、`UNLOCK INSTANCE`（5）。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不提供会话终止操作或受限复现流程。**

## 交付（仅 `breadth-work/e11/`）

- `README.md`
- 2 主题：`topics/15.3-LOCK-INSTANCE-FOR-BACKUP.md`、`topics/15.3-UNLOCK-INSTANCE.md`
- `index.jsonl`（2 行）、`branches.jsonl`（**10 行**）
- 交接：`breadth-work/handoff/e11.md`

## 计数、判据与来源

- 10 分支：**5 pending**（LOCK B1/B3/B4、UNLOCK B1/B4）、**2 behavior**（LOCK B2、UNLOCK B2）、**2 candidate**（LOCK B5、UNLOCK B5）、**1 restricted**（UNLOCK B3）；5 run/80 关联/67 个不同步骤；保留原级/citation；隐藏账号、连接标识值与路径；不提供会话终止命令/连接号/复现/计划。
- **三个判据（仅此三处绑定）**：
  1. LOCK B2：`R1/B-admin/lock-instance-br2.json #9`——绑定 **errno=0 + 两行结果**（REPAIR：Error+超时类别行、status=Operation failed 行）；
  2. LOCK B2：`R1/B-admin/lock-instance-br2.json #10`——绑定 **errno=0 + 两行结果**（OPTIMIZE：同结构两行）；
  3. UNLOCK B2：`R1/B-admin/unlock-instance-br2.json #11`——只绑 **c2 的 errno=0**（#11 是仍持锁者 c2 创建普通表返回 0；不证明所有锁释放或表结构）。
- 其他步骤（含 F1 同类 REPAIR/OPTIMIZE、R1 #13 成功）仅观察、不升格；锁定/释放动作本身、普通 DDL 1205、维护语句 errno=0 与两行失败结果分开。

## 关键边界

- **语句返回 vs 维护结果**：普通表 DDL（CREATE/TRUNCATE/DROP/RENAME）被阻止为 **1205 锁等待超时**；REPAIR/OPTIMIZE 维护语句 **errno=0**，但结果两行分别为 Error+超时类别与 `status=Operation failed`——不是维护成功，也不能直接写成 1205。
- **持锁/非持锁连接**：逐步标明仍持锁者与实际尝试者；`c2` 释放不等于 `c1` 释放；非持有者执行释放返回 0 不等于持有者释放；LOCK B1 历史中 c2 释放后普通 DDL 仍 1205（c1 仍持锁）；UNLOCK B1 历史中 c2 非持有者释放 0 后 c1 仍持锁、c2 普通 DDL 仍 1205。
- **备份锁 vs 表锁**：`UNLOCK TABLES` 是表锁解锁，**不释放实例备份锁**；LOCK 历史 #34–36 中 c1 LOCK INSTANCE 后 c1 UNLOCK TABLES，c2 创建普通表仍 1205；UNLOCK B4 历史 #36 的 t5 与 #38 的 t6 是**不同目标名**，不能描述成同名重试。
- **事务**：LOCK B4 历史 c1 已持锁背景（#24–28）记录回滚后指定值计数 0；仅本路径，不推断所有事务语义；新设计/历史分开。
- **UNLOCK B2 诊断归属**：R1 #10 是 c1（已释放自身、非剩余锁持有者）创建 t5 超时 1205；#11 是仍持锁者 c2 创建 t2 返回 0（唯一绑定，仅 c2 errno=0）；#12 c2 释放 0；#13 c1 创建 t3 成功（不当作 #11 绑定）；F1 #10–15 双持有者场景另观察。
- **B3 restricted**：两个运行分别为备份锁场景（F1 unlock-instance #21–25）与表锁场景（F1 lock-tables-kill #9–14）的会话终止历史观察；只给脱敏范围/errno/摘要与未证问题；**不写终止命令、连接标识值/连接号、复现或操作计划**；不推断锁释放/恢复/连接状态一般规则。
- **候选**：LOCK B5 的 #32/#33 仅无锁状态下释放返回 0 的历史背景，**不是权限实证**；UNLOCK B5 无步骤，只列权限前提与缺口。
- 普通对照设计：独立自建对象、A/B 两连接（c1/c2）、权限前提、会话级短超时；每步先记目标实际返回，同连接即时诊断，再按名读回/残留；意外结果停组；清理只归本组成功创建且确认归属对象并复查按名计数 0；断言释放后可行时用**同一个原目标**。

## 跨主题对照（事务、表锁、诊断）

| 对照点 | E11 备份锁/解锁 | 已核边界（链接） | 观测项/缺口（不含会话终止） |
|---|---|---|---|
| 事务 | LOCK B4 历史 c1 持锁下事务回滚后指定值计数 0；新设计仅该路径；不推断所有事务语义 | [M1R1](../../docs/sql-8022/core/m1r1/README.md)：显式事务/回滚/行值；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：诊断时点；[E10 ALTER INSTANCE](../../docs/sql-8022/core/e10/README.md)：实例级操作边界 | 指定值计数 0 仅本路径；不推断 DDL/锁/所有事务；不执行 |
| 表锁 vs 实例备份锁 | UNLOCK TABLES 不释放实例备份锁（LOCK B4 / UNLOCK B4）；表锁场景会话终止（B3 lock-tables-kill）与备份锁场景分开；历史不同目标名不作同名重试 | [E08R1 SERVER 定义](../../docs/sql-8022/core/e08r1/README.md)：实例级对象/元数据；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：错误/诊断；[E10](../../docs/sql-8022/core/e10/README.md)：实例管理范围 | 区分表锁与实例锁；不同目标名不描述成同名重试；B3 仅限制边界；不执行 |
| 诊断与结果 | 普通 DDL 1205；REPAIR/OPTIMIZE 语句 errno=0 + 两行失败结果；R1 #11 仅 c2 errno=0；#13 成功不绑定；三处判据与其余观察分开 | [M2R1](../../docs/sql-8022/core/m2r1/README.md)：诊断/结果时序；[E08R1](../../docs/sql-8022/core/e08r1/README.md)：对象/元数据/实际生效分开；[E10](../../docs/sql-8022/core/e10/README.md)：实例级返回码/状态分开 | 记录语句返回、结果行、同连接诊断、按名读回；不把两行写成 1205/维护成功；不复制账号/连接标识值/路径；不推断未测 |

各主题页链接回本表；不链接未修订候选作为已核依据。

## 两主题核对要点

1. **LOCK INSTANCE FOR BACKUP（5）**
   - B1 pending（F1 #9–12、21–23 观察）：c1 持锁、c2 非持锁；c2 插入/计数（DML 可进行）；c2 持锁/释放后普通 DDL 仍 1205（c1 仍持锁）；c1 释放后同一目标重试成功；c2 释放不等于 c1 释放。
   - B2 behavior（R1 #9/#10 绑定 errno=0 + 两行；F1 同类观察）：c2 普通 DDL 1205；REPAIR/OPTIMIZE 语句 errno=0 + 两行（Error+超时类别/`status=Operation failed`）；释放后同一目标重试；不写成维护成功或直接 1205。
   - B3 pending（F1 #14/#15/#13 观察）：临时表 CREATE/INSERT 允许，需读回值（插入返回不证明行内容）；普通表 CREATE 1205；普通/临时表分开。
   - B4 pending（F1 #24–28、34–36 观察）：事务回滚后指定值计数 0（仅本路径）；UNLOCK TABLES 后 c2 仍 1205；c1 实例解锁后同一目标重试成功；不推断所有事务语义。
   - B5 candidate（F1 #32/#33 历史背景）：c1 无锁状态下两次释放 errno=0；仅背景、非权限实证；仅前提/缺口。
2. **UNLOCK INSTANCE（5）**
   - B1 pending（F1 lock-instance #29/#30/#32/#33、F1 unlock-instance #16–20 观察）：无锁释放 0；c2 非持有者释放 0 后 c1 仍持锁、c2 普通 DDL 1205；c1 原持有者释放后同一目标重试成功；历史 t4/t5 不同名不作同名重试。
   - B2 behavior（R1 #11 仅 c2 errno=0；F1 #10–15、#21–23、R1 #7–13 观察）：双持有者 c1/c2；c1 释放后 c1 尝试普通 DDL（c2 仍持锁）1205；**仍持锁者 c2 创建普通表返回 0（#11 绑定；仅 c2 返回，不证明所有锁释放/表结构）**；c2 释放；两持有者均释放后同一目标重试成功；#13 成功不作 #11 绑定。
   - B3 restricted（F1 unlock-instance #21–25、F1 lock-tables-kill #9–14）：两运行分别为备份锁/表锁场景；仅脱敏范围、errno/摘要与未证问题；不写终止命令/连接号/复现/计划；不推断一般规则。
   - B4 pending（F1 lock-instance #34–38 观察）：UNLOCK TABLES 后 c2 普通 DDL 1205（实例锁仍在）；c1 UNLOCK INSTANCE 后同一目标重试成功；表锁释放≠实例锁释放；历史 t5/t6 不同名不作同名重试。
   - B5 candidate（无步骤）：仅权限前提与缺口；不设计新操作。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E11
```

```json
{"batch": "E11", "topics": 2, "branches": 10, "links": 36, "status": "structure_only", "files": 6, "evidence": {"pending": 5, "behavior": 2, "with_rows": 1, "candidate": 2, "success_only": 1, "restricted": 1}}
```

`check.py` exit **0**；2 ID、10 分支、citation/criteria（仅 LOCK B2 #9/#10、UNLOCK B2 #11）、nodes/sections、36 本地链接全部通过；证据分类与预检一致（5 pending / 2 behavior / 2 candidate / 1 restricted；with_rows 1、success_only 1）。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；5 pending/2 behavior/2 candidate/1 restricted 原级；仅三个判据绑定；pending/candidate 为待验/前提，restricted 仅历史边界/缺口。
- 不推断会话终止一般规则；不写终止命令/连接号/复现/计划；不把维护结果写成 1205/成功；不把 c2 释放当 c1 释放；不把表锁解锁当实例锁释放；不把不同目标名当同名重试；不复制账号/连接标识值/路径；未提交推送；只新增 `breadth-work/e11/` 与 `handoff/e11.md`。
