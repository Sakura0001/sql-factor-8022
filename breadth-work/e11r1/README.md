# MySQL 8.0.22 备份锁与解锁：LOCK INSTANCE FOR BACKUP、UNLOCK INSTANCE（E11R1 完整返修）

**任务标记**　`SQL8022-CORE-E11R1-80854826aaba`（E11 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E11 预检](../../reviews/breadth-8022/core-loop/E11/precheck.md) · [E11 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E11/assessment.md) · [本批交接](../handoff/e11r1.md)

本目录是 **E11 完整返修（E11R1）**：2 主题、10 原分支；历史只在 scope/历史表（完整 run 相对路径、conn、seq、errno、必要结果与判据范围）；`next_check` 含七个普通分支的独立双连接 SQL 文本（均未执行）；保留 5 pending/2 behavior/2 candidate/1 restricted 与**仅三处判据绑定**。**仅静态文档；未运行 SQL/数据库、未执行实例操作、未改权限/配置/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送；不扩写会话终止方案。** 原件 `breadth-work/e11/` 未改（`delivery.sha256` 6/6 OK）。

## 交付（仅 `breadth-work/e11r1/`）

- `README.md`
- 2 主题：`topics/15.3-LOCK-INSTANCE-FOR-BACKUP.md`、`topics/15.3-UNLOCK-INSTANCE.md`
- `index.jsonl`（2 行）、`branches.jsonl`（10 行）
- 交接：`breadth-work/handoff/e11r1.md`

## 计数、分支与三个判据

- 10 分支：**5 pending**（LOCK B1/B3/B4、UNLOCK B1/B4）、**2 behavior**（LOCK B2、UNLOCK B2）、**2 candidate**（LOCK B5、UNLOCK B5）、**1 restricted**（UNLOCK B3）；5 run/80 关联/67 个不同步骤；隐藏账号/连接标识值/路径。
- **LOCK B3 是普通表与临时表对照（pending），不是 restricted；仅 UNLOCK B3 restricted。**
- **仅三处判据绑定**：
  1. LOCK B2 `R1/B-admin/lock-instance-br2.json #9`：c2 **errno=0 + 两行四列** `[['d.t','repair','Error','Lock wait timeout exceeded; try restarting transaction'],['d.t','repair','status','Operation failed']]`；
  2. LOCK B2 `#10`：c2 **errno=0 + 两行四列** `[['d.t','optimize','Error','Lock wait timeout exceeded; try restarting transaction'],['d.t','optimize','status','Operation failed']]`；
  3. UNLOCK B2 `R1/B-admin/unlock-instance-br2.json #11`：只绑仍持锁者 c2 的 **errno=0**（#11 为 c2 创建普通表 t2 返回 0；不证明所有锁释放/表结构）。
- F1 #17/#18 同类维护行仅观察；R1 #13 成功不绑定；历史观察与七个普通分支的待验 SQL 设计分开；历史无诊断不补造。

## 五项修正结果

1. **分支与历史上下文**：LOCK B3 标为普通/临时表对照（pending），仅 UNLOCK B3 restricted；LOCK B5 保留 #32/#33 历史背景（非权限实证）；UNLOCK B5 无步骤仅前提/缺口；LOCK B4 历史明确 F1 #10 c1 已持锁，#24–28 事务内 #26 为**再次申请**、#28 仅指定值 5 计数 0；普通首次申请见 B1；B4 新设计组1明确“已持锁后再次申请”与首次申请差异；标题/摘要/表头/scope/next 一致。
2. **维护判据原值**：两行四列原值完整保留于 scope 与主题表；`d.t`、`repair`/`optimize`、`Error`、`Lock wait timeout exceeded; try restarting transaction`、`status`、`Operation failed` 均保留；不简成“超时类别”；F1 同类仅观察；普通 DDL 写清 held/actor/具体操作，不笼统断言 1205；UNLOCK B2 R1 #10 已释放 c1 超时、#11 只绑仍持锁 c2、#13 另一目标成功观察。
3. **七个普通分支独立 SQL**：LOCK B1–B4、UNLOCK B1/B2/B4 在正文“七个普通分支独立设计”及各分支 next_check 均给独立双连接 SQL 文本（明确未执行）；含隔离空测试库 e11r1db、专用 c1/c2、权限前提、autocommit=1、InnoDB、初始行、固定顺序、每步执行者/当前持锁者/目标/预期；B2 维护/截断/删除/改名各有确定对象与改名目标预检；释放前后固定同一发起连接与同一失败目标（B2 new、B3 new、B4 new、UNLOCK B2 new、UNLOCK B4 new），持锁者成功对照用另一名称（UNLOCK B2 hold）；UNLOCK B1 组3 的 ok 预检并明确与组2 new **不同目标**、不再称同一目标。
4. **会话等待上限与即时诊断**：每组 A/B 各自保存原 `@@SESSION.lock_wait_timeout`/`@@SESSION.autocommit`，会话级设短值/1 并核验，正常与异常路径恢复并确认；禁止全局设置；每个目标先记录实际返回码与完整结果行，再由同连接立即 `SHOW WARNINGS`，随后才 SELECT/读回；LOCK B4、UNLOCK B1/B2/B4 已补齐；历史无诊断不补造。
5. **清理、残留与异常退出**：预期超时先诊断再核未建成/原表行未变/改名前后名；成功后按库名表名核结构/行；临时表以 B 的临时命名空间与直接读回为准；意外结果停组，处理未结束事务与双方实际持锁，确认释放后清理；仅清本组成功创建且确认归属对象（含意外创建成功/改名成功），复查按名计数 0；A/B 各自恢复设置；无法确认则停止并记录残留；不无条件删除预存对象。

## 关键边界（历史与设计）

- **返回码 vs 维护结果**：普通表 DDL 被阻止为 1205（须写 held/actor/操作）；REPAIR/OPTIMIZE 语句 errno=0 但两行四列为 Error+超时原文与 status=Operation failed；不写成维护成功，不直接写成 1205。
- **持锁/非持锁**：LOCK B1 c2 释放不等于 c1 释放；UNLOCK B1 c2 非持有者释放 0 后 c1 仍持锁、c2 普通 DDL 1205；UNLOCK B2 双持有者：c1 释放后 c1 建 t5 超时 1205（c2 仍持锁），仍持锁者 c2 建 t2 返回 0（#11 绑定，仅 c2 返回），c2 释放后 c1 建 t3 成功（#13 不绑定）。
- **表锁 vs 实例锁**：`UNLOCK TABLES` 不释放实例备份锁；LOCK B4 / UNLOCK B4 历史 #36 仍 1205；UNLOCK B4 历史 #36 t5 与 #38 t6 不同目标名，不作同名重试；新设计同一目标 new 重试。
- **事务**：LOCK B4 历史 c1 已持锁背景、事务内再次申请后回滚，仅指定值 5 计数 0；不推断所有事务语义；新设计组1显式区分首次/再次申请。
- **B3 restricted**：仅 UNLOCK B3；备份锁场景（F1 unlock-instance #21–25）与表锁场景（F1 lock-tables-kill #9–14）分开；只留脱敏历史范围/errno/摘要/未证问题；不写终止命令/连接标识值/连接号/复现/操作计划。

## 跨主题对照（事务、表锁、诊断）

| 对照点 | E11R1 备份锁/解锁 | 已核边界（链接） | 观测项/缺口（不含会话终止） |
|---|---|---|---|
| 事务 | LOCK B4 指定值 5 计数 0 仅本路径；新设计组1已持锁后再次申请与首次申请区分；不推断所有事务语义 | [M1R1](../../docs/sql-8022/core/m1r1/README.md)：显式事务/回滚/行值；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：诊断时点；[E10 ALTER INSTANCE](../../docs/sql-8022/core/e10/README.md)：实例级操作边界 | 指定值计数 0 仅本路径；不推断所有事务；不执行 |
| 表锁 vs 实例备份锁 | UNLOCK TABLES 不释放实例备份锁（LOCK B4 / UNLOCK B4）；表锁场景会话终止（B3 lock-tables-kill）与备份锁场景分开；历史不同目标名不作同名重试 | [E08R1 SERVER 定义](../../docs/sql-8022/core/e08r1/README.md)：实例级对象/元数据；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：错误/诊断；[E10](../../docs/sql-8022/core/e10/README.md)：实例管理范围 | 区分表锁与实例锁；不同目标名不描述成同名重试；B3 仅受限边界；不执行 |
| 诊断与结果 | 普通 DDL 1205（写 held/actor/操作）；REPAIR/OPTIMIZE 语句 errno=0 + 两行四列原值；R1 #11 仅 c2 errno=0；#13 不绑定；三处判据与其余观察分开 | [M2R1](../../docs/sql-8022/core/m2r1/README.md)：诊断/结果时序；[E08R1](../../docs/sql-8022/core/e08r1/README.md)：对象/元数据/实际生效分开；[E10](../../docs/sql-8022/core/e10/README.md)：实例级返回码/状态分开 | 目标返回→同连接 SHOW WARNINGS→读回；完整结果行；不把两行写成 1205/成功；不复制账号/连接标识值/路径 |

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E11/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E11/audit_refs.py e11r1
python3 -B reviews/breadth-8022/core-loop/check.py E11R1
```

- `shasum`：E11 原件 **6/6 OK**，exit 0。
- `audit_refs.py e11r1`：**exit 0，无 inspect 项**；`PASS source map: 10 branches, 80 refs, 67 distinct steps, 5 runs, 2 row+errno and 1 errno-only bindings`；`PASS branch identities and grades only. Review individual diagnostic timing, scope and ownership separately.`
- `check.py E11R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E11R1", "topics": 2, "branches": 10, "links": 37, "status": "structure_only", "files": 6, "evidence": {"pending": 5, "behavior": 2, "success_only": 1, "restricted": 1, "candidate": 2, "with_rows": 1}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 仅静态文档；未运行 SQL/数据库/实例操作；5 pending/2 behavior/2 candidate/1 restricted 原级；仅三处绑定；pending/candidate 为待验/前提，restricted 仅历史边界/缺口。
- 不推断会话终止一般规则；不写终止命令/连接号/复现/计划；不把维护结果写成 1205/成功；不把 c2 释放当 c1 释放；不把表锁解锁当实例锁释放；不把不同目标名当同名重试；不复制账号/连接标识值/路径；不复制手册；未提交推送；只新增 `breadth-work/e11r1/` 与 `handoff/e11r1.md`。
