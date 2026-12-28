# MySQL 8.0.22 事务与表锁 M1：START TRANSACTION、COMMIT、ROLLBACK、SAVEPOINT、ROLLBACK TO、RELEASE、SET TRANSACTION、LOCK TABLES、UNLOCK TABLES

**任务标记**　`SQL8022-CORE-M1-1dce2dcff176`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [M1 预检](../../reviews/breadth-8022/core-loop/M1/precheck.md) · [本批交接](../handoff/m1.md)

本批按 PLAN 执行 **M1 九项**：`START TRANSACTION`、`COMMIT`、`ROLLBACK`、`SAVEPOINT`、`ROLLBACK TO SAVEPOINT`、`RELEASE SAVEPOINT`、`SET TRANSACTION`、`LOCK TABLES`、`UNLOCK TABLES`。**只做静态审查和文档，未运行 SQL/数据库、未执行锁测试、未做全局设置或受限操作、未改旧稿/证据/审查/调度/阅读版、未复制手册正文、未提交推送。**

## 交付（仅 `breadth-work/m1/`）

- `README.md`
- 9 主题：`topics/15.3-START-TRANSACTION.md`、`COMMIT`、`ROLLBACK`、`SAVEPOINT`、`ROLLBACK-TO-SAVEPOINT`、`RELEASE-SAVEPOINT`、`SET-TRANSACTION`、`LOCK-TABLES`、`UNLOCK-TABLES`
- `index.jsonl`（9 行）、`branches.jsonl`（**49 行**）
- 交接：`breadth-work/handoff/m1.md`

## 计数与等级（按预检保留）

- 9 主题、49 分支：**33 pending**、4 observed、1 candidate、2 restricted、9 behavior（2 行集、7 错误无行集）；citation/criteria_steps 照录 W00；`M1/step-map.jsonl` 49 行/750 关联对照；仅 `bound=true` 标绑定，其余历史参考仅 run#seq/conn，不作 next_check。
- pending 全部保留原等级并在 `gap` 写明缺少哪项独立证据；observed 仅历史参考，独立预期在 next_check；candidate `RELEASE B6` 仅候选范围、无步骤、不设计复现；restricted `LOCK TABLES B7`（会话终止/表锁释放）、`UNLOCK TABLES B3`（隐式 UNLOCK 时机）只写索引、限制、不适用原因，**不抄写操作、不展开复现**。
- 风险：START TRANSACTION/COMMIT/ROLLBACK/SET TRANSACTION/LOCK TABLES/UNLOCK TABLES 高；SAVEPOINT/ROLLBACK TO/RELEASE 中。全部 `document_checked`（静态，非行为验收）。

## 九主题核对要点

1. **START TRANSACTION**：B1/B2/B3/B5 pending；B4 仅绑 `SELECT @x`=[[75]] 与成功码。设计固定 A/B、autocommit=1、种子 t=(1,10),(2,20)：未提交对 B 不可见；READ ONLY 写拒绝/READ WRITE 可写；CONSISTENT SNAPSHOT 在 START 时建快照（B 提交后 A 首读旧值、新事务读新值）；存储程序 BEGIN/START 层级与 @x=75；受限组合逐句按 8.0.22 实际错误/警告。
2. **COMMIT**：B1–B4 pending、B5 observed。A 未提交 B 不可见→COMMIT 后 B 新读可见/未改行不变；AND CHAIN 新事务可回滚后续、NO CHAIN 按 autocommit；RELEASE 提交并释放/重连读已提交；非法结束子句逐句实际错误；B5 隐式提交后 COMMIT 无旧事务可撤、B 读已提交，对照 ROLLBACK。
3. **ROLLBACK**：B1–B4、B5 pending。InnoDB 修改/插入回滚恢复、B 不可见；MyISAM 更新保留（非事务表不可回滚）；AND CHAIN/NO CHAIN 与 autocommit=0/1；RELEASE 回滚并释放/重连读回 10、NO RELEASE 原连接仍可查；失效/非法逐句错误与行状态；不用原连接做已断开后续。
4. **SAVEPOINT**：B1–B4 pending；B5 仅绑 `SELECT f1()`=[[1]]。按时间轴列行值与有效保存点：s1 前保留/s1 后撤销；同名覆盖后回到后点；反引号/连字符标识符边界；autocommit=1 无显式事务按实际；程序/触发器内层保存点不泄漏、外层 s1 仍有效；锁释放另列。
5. **ROLLBACK TO SAVEPOINT**：B1/B3 pending；B2/B4/B5 仅各绑 1305。回滚到 s1 保留 s1、整事务 ROLLBACK 再撤；1305（不存在/已释放/程序内层/autocommit 无事务）逐句；B3 B 竞争等待与 A ROLLBACK TO 后锁是否保留另列（不从行值推断）。
6. **RELEASE SAVEPOINT**：B1/B4/B5 pending；B2/B3 各绑 1305；B6 candidate。RELEASE 不撤销行、只删保存点及之后保存点；ROLLBACK 整事务仍撤；不提交/不回滚（B 仍读旧、ROLLBACK 恢复）；B2/B3 1305 与事务/行状态；B6 仅候选。
7. **SET TRANSACTION**：B1/B4/B5 pending；B3 仅绑活跃事务内 1568；B2/B6 observed。仅下一事务/会话默认/全局前提分开；四级隔离同一时间线：A 首读 10、B 更新 11 并提交、A 二读（RU/RC 见 11、RR 见 10、SERIALIZABLE 按实际/阻塞顺序，不互等）；READ ONLY 与 START READ WRITE 覆盖；SESSION/GLOBAL 原值记录恢复、不全局修改。
8. **LOCK TABLES**：B1–B4/B6 pending；B5 仅绑 `CREATE TABLE t5(a INT)`=1100（不替代双连接判据）；B7 restricted。READ/WRITE 与 B 竞争等待/UNLOCK 重试；别名 `t AS x`；多表/未列对象 t3；START/UPDATE 后 LOCK 前隐式提交/事务锁释放（B 读 13）；1100 原句；视图/触发器隐式锁；会话终止/表锁释放仅限制/不适用。
9. **UNLOCK TABLES**：B1/B2/B4 pending；B5 observed；B3 restricted。有显式表锁 UNLOCK 后 B 重试成功；有/无显式锁时 UNLOCK 与隐式提交边界（START+UPDATE 未提交，UNLOCK 是否提交/报错，B 读 10 或 12 按实际）；UNLOCK 与其他锁释放分开；B5 有/无锁对照；隐式 UNLOCK 时机仅限制。

## 诊断/清理/一致性

- 每个新对照有独立种子、A/B 连接、时序、事务状态、具体行/错误/不变量、响应后同连接紧接 `SHOW WARNINGS`、双端清理与变量恢复；区分一致性读/当前读/竞争写；限时与客户端总上限；成功/错误/超时后显式 ROLLBACK/UNLOCK，释放后新事务重试；不执行锁测试/全局设置/受限操作。
- 9 主题、README、index.gaps、branches scope/gap/next_check 同步；33 pending/4 observed/1 candidate/2 restricted 原级保留；citation/criteria_steps 未改；仅 bound 标绑定；历史参考不作 next_check；不复制手册。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py M1
```

```json
{"batch": "M1", "topics": 9, "branches": 49, "links": 75, "status": "structure_only", "files": 13, "evidence": {"pending": 33, "restricted": 2, "observed": 4, "behavior": 9, "with_rows": 2, "error_no_rows": 7, "candidate": 1}}
```

`check.py` exit **0**；9 ID、49 分支、citation/criteria、nodes/sections、75 本地链接全部通过；证据分类与 queue/precheck 一致（33 pending / 2 restricted / 4 observed / 1 candidate / 9 behavior：2 行集、7 错误无行集）。

## 遗留

- 本批未运行数据库/未做锁测试/未做全局设置或受限操作；所有新对照为未验设计；33 pending 保留；4 observed 保留；candidate B6 仅范围；2 restricted 仅限制/不适用，不展开。
- 无并发需求分支已说明单连接/无竞争理由；锁等待/超时/元数据锁/客户端超时/断开重连/非事务表/completion_type 等按原句与前提；不复制手册。
- 未提交推送；只新增 `breadth-work/m1/` 与 `handoff/m1.md`。
