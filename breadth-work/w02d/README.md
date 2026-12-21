# W02D · MySQL 8.0.22 事务与锁知识文档

按 [docs-first.md](../../reviews/breadth-8022/docs-first.md) 与 [W02C 简评](../../reviews/breadth-8022/W02C/assessment.md) 执行：第 31 轮只补事务与锁专题。**文档优先、验证后置**；未运行数据库、未做全量验证/打包、未改初稿、未复制官方正文；旧版/初稿/reviews/计划/R6/exports/证据只读；W02C 遗留由审查方处理。

## 入口

- **W02D 目录**：本 README；22 篇文档 `dml/<ID>.md`（17 个 tasks.jsonl 事务与锁稳定 ID + 5 个交叉页 `W02D-AUTOCOMMIT`、`W02D-ISOLATION-SNAPSHOT`、`W02D-IMPLICIT-COMMIT`、`W02D-XA-STATES`、`W02D-LOCKING-OVERVIEW`）；[index.jsonl](index.jsonl)。
- **DDL**：[SQL 知识文档总目录](../../docs/sql-8022/README.md)（47 DDL）；[W02AR2 交接](../../breadth-work/handoff/w02ar2.md)。
- **DML/查询**：W02B [目录](../../breadth-work/w02b/README.md)、W02C [目录](../../breadth-work/w02c/README.md)；**事务与锁初稿**：[docs/sql-8022/tx/](../../docs/sql-8022/tx/)（只读，本批不覆盖）。
- 后续：W02E（DDL 专题）、W02F（其余语句）不在本批；W02C 遗留由审查方处理。

## 22 篇文档

| 主题 | 稳定 ID | 别名/检索词 | 类型 |
|---|---|---|---|
| [START TRANSACTION](dml/15.3-START-TRANSACTION.md) | `15.3-START-TRANSACTION` | BEGIN、BEGIN WORK、事务 | 专题 |
| [COMMIT](dml/15.3-COMMIT.md) | `15.3-COMMIT` | — | 专题 |
| [ROLLBACK](dml/15.3-ROLLBACK.md) | `15.3-ROLLBACK` | — | 专题 |
| [SAVEPOINT](dml/15.3-SAVEPOINT.md) | `15.3-SAVEPOINT` | — | 专题 |
| [ROLLBACK TO SAVEPOINT](dml/15.3-ROLLBACK-TO-SAVEPOINT.md) | `15.3-ROLLBACK-TO-SAVEPOINT` | ROLLBACK TO | 专题 |
| [RELEASE SAVEPOINT](dml/15.3-RELEASE-SAVEPOINT.md) | `15.3-RELEASE-SAVEPOINT` | — | 专题 |
| [LOCK INSTANCE FOR BACKUP](dml/15.3-LOCK-INSTANCE-FOR-BACKUP.md) | `15.3-LOCK-INSTANCE-FOR-BACKUP` | — | 专题 |
| [UNLOCK INSTANCE](dml/15.3-UNLOCK-INSTANCE.md) | `15.3-UNLOCK-INSTANCE` | — | 专题 |
| [LOCK TABLES](dml/15.3-LOCK-TABLES.md) | `15.3-LOCK-TABLES` | LOCK TABLE | 专题 |
| [UNLOCK TABLES](dml/15.3-UNLOCK-TABLES.md) | `15.3-UNLOCK-TABLES` | UNLOCK TABLE | 专题 |
| [SET TRANSACTION](dml/15.3-SET-TRANSACTION.md) | `15.3-SET-TRANSACTION` | — | 专题 |
| [XA START](dml/15.3-XA-START.md) | `15.3-XA-START` | XA BEGIN | 专题 |
| [XA END](dml/15.3-XA-END.md) | `15.3-XA-END` | — | 专题 |
| [XA PREPARE](dml/15.3-XA-PREPARE.md) | `15.3-XA-PREPARE` | — | 专题 |
| [XA RECOVER](dml/15.3-XA-RECOVER.md) | `15.3-XA-RECOVER` | — | 专题 |
| [XA COMMIT](dml/15.3-XA-COMMIT.md) | `15.3-XA-COMMIT` | — | 专题 |
| [XA ROLLBACK](dml/15.3-XA-ROLLBACK.md) | `15.3-XA-ROLLBACK` | — | 专题 |
| [AUTOCOMMIT 与事务生命周期（交叉页）](dml/W02D-AUTOCOMMIT.md) | `W02D-AUTOCOMMIT` | autocommit、事务生命周期、START TRANSACTION/COMMIT/ROLLBACK、SESSION 事务 | 交叉页 |
| [隔离级别、快照与锁定读（交叉页）](dml/W02D-ISOLATION-SNAPSHOT.md) | `W02D-ISOLATION-SNAPSHOT` | 隔离级别、快照、一致性读、READ ONLY、READ WRITE、NOWAIT、SKIP LOCKED | 交叉页 |
| [隐式提交与不可回滚（交叉页）](dml/W02D-IMPLICIT-COMMIT.md) | `W02D-IMPLICIT-COMMIT` | 隐式提交、不可回滚、DDL 隐式提交、LOCK TABLES 隐式提交 | 交叉页 |
| [XA 状态机与限制（交叉页）](dml/W02D-XA-STATES.md) | `W02D-XA-STATES` | XA 状态、ACTIVE、IDLE、PREPARED、ONE PHASE、XA RECOVER | 交叉页 |
| [锁总览：行锁/表锁/元数据锁/备份锁（交叉页）](dml/W02D-LOCKING-OVERVIEW.md) | `W02D-LOCKING-OVERVIEW` | 行锁、表锁、元数据锁、备份锁、死锁、锁超时 | 交叉页 |

## 覆盖与写法

- **17 个既有稳定 ID**：`15.3-START-TRANSACTION`、`COMMIT`、`ROLLBACK`、`SAVEPOINT`、`ROLLBACK-TO-SAVEPOINT`、`RELEASE-SAVEPOINT`、`LOCK-INSTANCE-FOR-BACKUP`、`UNLOCK-INSTANCE`、`LOCK-TABLES`、`UNLOCK-TABLES`、`SET-TRANSACTION`、`XA-START`、`XA-END`、`XA-PREPARE`、`XA-RECOVER`、`XA-COMMIT`、`XA-ROLLBACK`。
- **5 个交叉页**（非新 SQL 语句，`derived_from` 关联既有 ID）：
  - `W02D-AUTOCOMMIT`：autocommit、事务启动/结束、会话/事务边界、`SET autocommit=1` 隐式提交、DDL 夹入事务。
  - `W02D-ISOLATION-SNAPSHOT`：隔离级别（RR 默认/RC/RU/SERIALIZABLE）、一致性非锁定读快照、`WITH CONSISTENT SNAPSHOT`、普通读 vs 锁定读、NOWAIT/SKIP LOCKED、READ ONLY/READ WRITE。
  - `W02D-IMPLICIT-COMMIT`：隐式提交语句、不可回滚/原子 DDL 区分、LOCK TABLES/UNLOCK TABLES 提交边界、FLUSH TABLES WITH READ LOCK 差异、备份锁。
  - `W02D-XA-STATES`：ACTIVE→IDLE→PREPARED→COMMIT/ROLLBACK、IDLE ONE PHASE、XA RECOVER 只列 PREPARED、JOIN/RESUME/SUSPEND 无效果、XA 限制。
  - `W02D-LOCKING-OVERVIEW`：InnoDB 行锁/表锁/元数据锁/备份锁的层次与交互、锁定读、NOWAIT/SKIP LOCKED、死锁/超时、清理。
- **每篇结构**：`## 语法骨架`、`## 规则与边界`、`## A/B 会话对照`、`## 版本、排除与待核实`、`## 来源定位`。
- **A/B 时间线**：每组给初态与有限等待（两会话先 `SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5;`，单次等待不超过 5s；NOWAIT 立即失败、SKIP LOCKED 跳过；不使用无界等待）；分“会话 A”“会话 B”代码块，列观察点与退出清理（ROLLBACK/UNLOCK TABLES/UNLOCK INSTANCE/XA ROLLBACK/关闭会话/删除测试表）。
- **仅改变一个条件**：每组 A/B 只改变一个条件（如 isolation、COMMIT/ROLLBACK、READ/WRITE、是否 START TRANSACTION、是否 DDL、是否带 NOWAIT/SKIP LOCKED、锁类型、是否 PREPARE/ONE PHASE 等）；明确“手册规则/已写文档”与“待验证观察点”，不把逻辑推断写成实测。
- **章节号**：从 `breadth-8022/data/sections.jsonl` 反查节点得章节（如 `commit`→15.3.1、`implicit-commit`→15.3.3、`savepoint`→15.3.4、`lock-instance-for-backup`→15.3.5、`lock-tables`→15.3.6、`set-transaction`→15.3.7、`xa-states`→15.3.8.2、`innodb-transaction-isolation-levels`→17.7.2.1、`innodb-consistent-read`→17.7.2.3、`innodb-locking-reads`→17.7.2.4、`metadata-locking`→10.11.4 等），不猜号。
- **版本**：目标 8.0.22；`NOWAIT/SKIP LOCKED` 8.0 可用；`WITH CONSISTENT SNAPSHOT`/`READ ONLY` 8.0；XA 仅 InnoDB；手册提到 8.0.28 备份锁行为变化，不套用于 8.0.22；8.0.23+ 不可见列等不影响本批事务语法；INTERSECT/EXCEPT 8.0.31+ 与事务无关。后版本/晚版内容只在版本条目标注/排除，不混作 8.0.22 结论。
- **证据分层**：全部 `document_increment`，文档级；未运行 SQL，不声明等待时长/错误码/锁范围/affected 行数；初稿/W00/R6 既有 `behavior`/`observed` 入口按原条件回查，不升级。

## 来源与核对边界

- 本机只读参考：`breadth-8022/official/help-8.0.22.json`（HELP 553–562；XA/UNLOCK 无独立 HELP 时用 nodes/章节）、`mysql-8.0.info.gz`（8.0 系列，覆盖到 8.0.46）、`news-8-0-22.html`、`reviews/breadth-8022/tasks.jsonl`、W00 自编目录、`docs/sql-8022/tx/` 初稿、`breadth-8022/data/sections.jsonl`（章节号）。未把 HELP/手册正文复制进交付物。
- 手册 8.0.46 内容（如 8.0.28 备份锁行为变化）与目标 8.0.22 区分；未知/待核实显式保留；本批不运行数据库、不做全量验证/不打包。

## 缺口/待核实

1. **锁范围/等待结果**：行锁/间隙/next-key/插入意向、S/IX 等锁模式、表锁/MDL/备份锁交互、锁等待超时错误码/等待时长、死锁检测牺牲者、`data_locks`/`data_lock_waits` 输出——仅给 A/B 与观察点，未实测。
2. **隔离/快照**：RR/RC/RU/SERIALIZABLE 实际可见性、快照建立时点（首次读 vs WITH CONSISTENT SNAPSHOT）、半一致性读、锁定读与一致性读组合、`SET TRANSACTION` 在活动事务/全局范围的行为未验证。
3. **XA**：ACTIVE/IDLE/PREPARED 的错误状态、ONE PHASE 边界、XA RECOVER 权限/输出、PREPARED 锁/崩溃恢复/外部 TM、XA 与复制/binlog、清理超时未验证。
4. **隐式提交/不可回滚**：15.3.3 完整语句清单、临时表 DDL 例外、LOCK TABLES/UNLOCK TABLES/FLUSH TABLES WITH READ LOCK 与事务/备份锁组合、DDL 原子性与复制/存储程序未逐项验证；本页只给代表性对照，不宣称穷尽。
5. **备份锁**：8.0.22 与 8.0.28 行为差异、与 FLUSH/临时表/备份工具/复制组合、lock_wait_timeout 超时/错误未实测；不预填。
6. **会话/连接层**：断开回滚、自动重连丢锁/丢事务、权限（BACKUP_ADMIN/XA_RECOVER_ADMIN/LOCK TABLES）、表锁与存储程序/触发器/外键交互留后续。
7. **W02C 遗留**：由审查方处理；本批不返修 W02C。
8. **未覆盖/委托**：性能模式锁表、sys 视图、InnoDB 死锁日志/监控、复制/备份/NDB、锁升级、优化器/执行计划、W02E/W02F；引用初稿/W00/后续批次。

## 结构自检（非全量验证）

本批只做入口/相对链接/索引路径/章节号抽查（见交接实际命令与退出码）；不运行数据库、不跑既有校验器、不重建初稿、不打包。
