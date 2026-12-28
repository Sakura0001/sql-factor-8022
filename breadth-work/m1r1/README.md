# MySQL 8.0.22 事务与表锁 M1R1：START TRANSACTION、COMMIT、ROLLBACK、SAVEPOINT、ROLLBACK TO、RELEASE、SET TRANSACTION、LOCK TABLES、UNLOCK TABLES（完整返修）

**任务标记**　`SQL8022-CORE-M1R1-9f04255e948f`（M1 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [M1 预检](../../reviews/breadth-8022/core-loop/M1/precheck.md) · [M1 首轮复核/八组返修](../../reviews/breadth-8022/core-loop/M1/assessment.md) · [本批交接](../handoff/m1r1.md)

本目录是 **M1 完整返修（M1R1）**：9 主题、49 原分支；按 `M1/step-map.jsonl` 真实 run/seq/conn 与绑定判据重写；仅 `bound=true` 标绑定；新对照有独立种子/A/B 连接/时序/事务状态/确定行值或错误/清理。**仅静态审查和文档；未运行 SQL/数据库、未执行锁测试、未做全局设置或受限操作、未改原件/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/m1/` 未改（`delivery.sha256` 13/13 OK）。

## 交付（仅 `breadth-work/m1r1/`）

- `README.md`
- 9 主题：`topics/15.3-START-TRANSACTION.md`、`COMMIT`、`ROLLBACK`、`SAVEPOINT`、`ROLLBACK-TO-SAVEPOINT`、`RELEASE-SAVEPOINT`、`SET-TRANSACTION`、`LOCK-TABLES`、`UNLOCK-TABLES`
- `index.jsonl`（9 行）、`branches.jsonl`（49 行）
- 交接：`breadth-work/handoff/m1r1.md`

## 计数与等级（与 M1 一致）

9 主题、49 分支：**33 pending**、4 observed、1 candidate、2 restricted、9 behavior（2 行集、7 错误无行集）；citation/criteria_steps 照录 W00；`step-map` 49 行/750 关联；仅 bound 标绑定；pending 原级保留并在 gap 写明缺哪项独立证据；candidate `RELEASE B6` 仅候选；restricted `LOCK B7`/`UNLOCK B3` 只索引/限制/不适用，不抄操作/不展开。

## 八组修正逐项结果

1. **START TRANSACTION**
   - 完整可执行种子 `CREATE TABLE t(id INT PRIMARY KEY,v INT) ENGINE=InnoDB; INSERT INTO t VALUES (1,10),(2,20); COMMIT;`；固定 RR。CONSISTENT SNAPSHOT 两组：A START 后 B 更新 id1=11 并提交、A 才首次普通 SELECT → 10（快照在 START）；A 先普通读（快照读时）再 B 提交 → 仍 10/新事务 11；非 RR 警告另列。
   - 只读事务前已建 `TEMPORARY TABLE tmp(x)` 与永久表 t 对照：tmp 可读/可写、t 写被拒；#29 互斥访问模式 1064；tx-basic #23/25/26 的 1792 不证明预建临时表不可写、#27 的 1146 是建表失败后果，均另列。
   - B4 绑定对齐：start-tx-br4 #11 BEFORE INSERT 触发器 `SET @x=NEW.a`，**不是存储过程 BEGIN**；#12 插入 75、#13 `SELECT @x` 同绑 errno=0 与 [[75]]；#5–10 两个存储过程分开；补嵌套 START 原事务结束/新事务回滚后行值。

2. **COMMIT / ROLLBACK**
   - 显式固定 `completion_type`、autocommit、独立新连接；RELEASE 后不使用旧连接 `SHOW WARNINGS`，从 B 新连接观察。
   - 修正结束子句：`COMMIT AND NO CHAIN RELEASE` **成功**（matrix #14），`COMMIT AND CHAIN RELEASE` 1064（#13）；`COMMIT RELEASE AND CHAIN` 1064（matrix2 #9）、`ROLLBACK AND NO CHAIN RELEASE` 成功（#11）；`ROLLBACK AND CHAIN RELEASE` 另列。AND CHAIN/NO CHAIN 用第二次写入后 ROLLBACK 的确定行值（如 id1=101/id2=200）。
   - 非事务表（MyISAM）给 1196 警告候选与两表残留（r 恢复 10、m 保留 101）；ROLLBACK 失效/非法逐句错误/行状态；不再用“按实际”替代判据。

3. **SAVEPOINT / 程序层级**
   - 所有函数/触发器 DDL 置于 START 前；savepoint #58–64 先建函数，再 START、`SAVEPOINT outer_sp`、调用 `f1()`（#61 只绑 [[1]]）、`ROLLBACK TO inner_sp` 1305（#62）、`ROLLBACK TO outer_sp` 成功（#63 观察）；函数内创建点不泄漏、外层对象分清，不凭空引用 s1；触发器必须有命中写入。
   - 重名覆盖独立重置，逐步行值/有效点集合；`sp3` #47 成功与 #48 1305 分开。

4. **ROLLBACK TO SAVEPOINT**
   - 修正 B1/B3：点前写 id1=11、点后写 id2=21 并确认命中，回滚到 s1 见 (1,11),(2,20)（只撤点后 id2；不是恢复 10）；整事务 ROLLBACK 再恢复 10/20。
   - B 竞争两行/未锁对照行（另加 id3），有界 `innodb_lock_wait_timeout`；行值恢复与锁是否释放分列（B 仍等待/重试按实际，不推断）；超时/回滚/释放后新事务复读；区分已存在行更新与新插入。

5. **RELEASE SAVEPOINT**
   - B2 对齐 savepoint-release #14（释放 s1 后再释放 1305）；B3 #28 在调用者检查 inner_sp 1305；B4 两组：先释放 b2 → b3/b2 1305、b1 成功、行仅 10；释放最早点后两次 1305、保留 20/21；对照释放最新点；保留 pending，不泛化。
   - B6 candidate 无证据，区别于 restricted；只给函数内释放/外层同名隔离候选，不设计复现、不升级。

6. **LOCK TABLES**
   - `LOCK TABLES t AS x READ` 后裸别名 `SELECT * FROM x`/原名 `t` 按 lock-tables-alias #8–10 预期 1100，**不标成功**；正例 `SELECT * FROM t AS x`；补建 t3，未锁访问 1100。
   - B5 仅绑 lock-tables-br5 #6 `CREATE TABLE t5(a INT)` 1100；不在 READ 锁下假设写会触发日志。视图直接锁 vs 仅锁基表分列；预建 log_t 与 trg_t，`LOCK TABLES t WRITE` 后命中插入，UNLOCK 后核源行/日志行/失败无副作用；无竞争基线、两类等待超时、恢复。

7. **UNLOCK TABLES**
   - 组1 无显式表锁：先写→UNLOCK→ROLLBACK，未提交值撤销（B 读 10），对照 lock-tables #66–70 计数 0。
   - 组2 先 `SET autocommit=0`，再 `LOCK TABLES t WRITE`，然后才写，UNLOCK→ROLLBACK，核 #59–65 计数 1（B 读 11）；不能以先写后 LOCK 证明 UNLOCK 提交；READ 对 READ 不作必然阻塞例；B4 仅锁作用域/历史，删除新申请实例级锁动作；B3/LOCK B7 仅引用。

8. **SET TRANSACTION**
   - #19 1568 仅针对已开事务的下一事务设置；#27–30 分别 1064 单列，不合并。
   - 四级隔离确定行/计数：RR #33–37 计数 4、4、5（A 二读 10）；RC #40–42 计数 5、6（A 二读 11）；SERIALIZABLE #46–48 首读 6、c2 写限时 1205（不预设 B 先提交），B 回滚、A 释放后 B 重试；RU/RC 用未提交写→读→撤销对照；B 可见性读独立新快照；双端清理/恢复；受限分支不扩写。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/M1/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/check.py M1R1
python3 -B reviews/phase2-8022/check_frozen.py
```

- `shasum`：M1 原件 **13/13 OK**，exit 0。
- `check.py M1R1`：**exit 0**，实际输出：
  ```json
  {"batch": "M1R1", "topics": 9, "branches": 49, "links": 76, "status": "structure_only", "files": 13, "evidence": {"pending": 33, "observed": 4, "behavior": 9, "error_no_rows": 7, "restricted": 2, "candidate": 1, "with_rows": 2}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 本批未运行数据库/锁测试/全局设置/受限操作；新对照为未验设计；33 pending、4 observed 保留；candidate B6 仅范围；2 restricted 仅限制/不适用。
- 锁等待/超时/元数据锁/断开重连/非事务表/completion_type/程序与触发器层级按原句与前提；不复制手册；未提交推送；只新增 `breadth-work/m1r1/` 与 `handoff/m1r1.md`。
