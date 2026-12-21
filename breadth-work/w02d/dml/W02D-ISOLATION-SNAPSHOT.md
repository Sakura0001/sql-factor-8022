# 隔离级别、快照与锁定读（交叉页）

[W02D 目录](../README.md) · [索引](../index.jsonl) · MySQL 8.0.22 · 事务与锁 · ` W02D-ISOLATION-SNAPSHOT `

**稳定 ID**　`W02D-ISOLATION-SNAPSHOT`　**别名/检索词**　隔离级别、快照、一致性读、READ ONLY、READ WRITE、NOWAIT、SKIP LOCKED　**HELP**　—

> W02D 文档增补：自写规则、A/B 会话时间线、观察点与清理；**未运行数据库，不声明结果/等待时长/错误码/锁范围**。初稿保留 W00 用例/证据入口；本页不替代初稿。所有对照均设置有限超时并给出退出清理；不执行无界等待。

## 语法骨架

```sql
交叉专题：隔离级别（REPEATABLE READ 默认/READ COMMITTED/READ UNCOMMITTED/SERIALIZABLE）、一致性非锁定读快照、锁定读与 NOWAIT/SKIP LOCKED、READ ONLY/READ WRITE；关联 15.3-SET-TRANSACTION、15.2-SELECT 锁定读、15.3-START-TRANSACTION。
```

## 规则与边界

- InnoDB 隔离级别：RR 默认（事务内一致性快照，首次一致性读建立）；RC 每条一致性读看最新已提交；RU 可读未提交；SERIALIZABLE 锁定读/共享锁行为按文档。
- 一致性非锁定读（普通 SELECT）用快照；锁定读（FOR UPDATE/FOR SHARE）读最新并加锁；两者可读到的版本不同。
- 快照/可见性受事务启动、首次读、autocommit、commit 时点影响；WITH CONSISTENT SNAPSHOT 启动即建快照；不要用当前读和快照读混谈。
- 锁定读：FOR UPDATE/FOR SHARE、OF、NOWAIT/SKIP LOCKED（仅 FOR UPDATE/FOR SHARE 支持）；表锁/元数据锁/备份锁另见 LOCKING-OVERVIEW；W02D 仅给 A/B 与观察点，不预填。
- READ ONLY 禁止写非临时表；READ WRITE 默认；SET TRANSACTION 作用域（下一事务/SESSION/GLOBAL）；版本目标 8.0.22。

## A/B 会话对照

### 对照 1：RR vs RC 一致性读（仅改隔离级别）

**仅改变一个条件**：仅改变隔离级别（RR vs RC）

**初态与有限等待**：普通表 t(id,v) 初值 (1,10)；A 开启事务并先 SELECT；B 更新 id=1 并提交；A 再 SELECT；A/B 设置 innodb_lock_wait_timeout=5 防锁等待；仅一致性读，无锁。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ; START TRANSACTION; SELECT v FROM t WHERE id=1;
-- 会话 B
UPDATE t SET v=20 WHERE id=1; COMMIT;
-- 会话 A
SELECT v FROM t WHERE id=1; COMMIT;

-- 会话 B
-- 会话 A'
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED; START TRANSACTION; SELECT v FROM t WHERE id=1;
-- 会话 B
UPDATE t SET v=20 WHERE id=1; COMMIT;
-- 会话 A'
SELECT v FROM t WHERE id=1; COMMIT;
```

**手册规则/已写文档**：RR 事务内一致性读快照通常在首次一致性读建立，后续读同一快照；RC 每次一致性读取最新已提交；B 提交后两者第二次读可能不同。

**观察点（待验证；不预填结果）**：A/A'：两次 SELECT 的 v（10/20 或 10/10 等）；记录时间线/隔离设置；不预设结果。

**退出清理**：A/A' COMMIT；B 无事务；恢复会话隔离（新会话默认）；关闭会话。

### 对照 2：一致性读 vs 锁定读（仅改 SELECT 是否加锁）

**仅改变一个条件**：仅改变 SELECT 是否 FOR UPDATE/FOR SHARE

**初态与有限等待**：普通表 t(id,v) 初值 (1,10)；A 开启事务先读；B 更新 id=1（未提交）；A 分别用普通 SELECT 与 FOR SHARE 读；B 提交；A 再读/提交；锁等待设 5s。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
START TRANSACTION; SELECT v FROM t WHERE id=1; -- 普通一致性读
-- 会话 B
START TRANSACTION; UPDATE t SET v=20 WHERE id=1; -- 不提交
-- 会话 A
SELECT v FROM t WHERE id=1; COMMIT;

-- 会话 B
-- 会话 A'
START TRANSACTION; SELECT v FROM t WHERE id=1 FOR SHARE; -- 锁定读
-- 会话 B'
START TRANSACTION; UPDATE t SET v=20 WHERE id=1; -- B' 可能等待 A' 的共享锁
-- 会话 A'
COMMIT;
```

**手册规则/已写文档**：普通 SELECT 为一致性非锁定读；FOR SHARE 为锁定读，可能阻塞 B 的 UPDATE；A 的普通读可见旧快照；等待受 innodb_lock_wait_timeout/或 B timeout 限制。

**观察点（待验证；不预填结果）**：A/A'：B 的 UPDATE 是否等待/超时（5s）；A 两次读 v；锁定读 vs 普通读的锁/阻塞；不预设。

**退出清理**：A/A' COMMIT/ROLLBACK；B/B' ROLLBACK（若活动）；关闭会话；确保无锁残留。

### 对照 3：NOWAIT vs SKIP LOCKED（仅改锁定读等待策略）

**仅改变一个条件**：仅改变 FOR UPDATE 后的 NOWAIT/SKIP LOCKED

**初态与有限等待**：普通表 t(id INT PRIMARY KEY, v INT) 插入 (1,10),(2,20),(3,30)；A 先锁 id=1；B 用 FOR UPDATE NOWAIT 或 SKIP LOCKED 取多行；等待上限 5s。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
START TRANSACTION; SELECT * FROM t WHERE id=1 FOR UPDATE; -- 持锁
-- 会话 B
SELECT * FROM t WHERE id IN (1,2) ORDER BY id FOR UPDATE NOWAIT;

-- 会话 B
-- 会话 A
START TRANSACTION; SELECT * FROM t WHERE id=1 FOR UPDATE; -- 持锁
-- 会话 B
SELECT * FROM t WHERE id IN (1,2) ORDER BY id FOR UPDATE SKIP LOCKED;
```

**手册规则/已写文档**：NOWAIT 遇锁立即失败；SKIP LOCKED 跳过已锁行、取后续未锁行；两者互斥；与普通 FOR UPDATE 等待不同。

**观察点（待验证；不预填结果）**：B：NOWAIT 是否立即报错；SKIP LOCKED 返回哪些 id（可能只 2）；A 观察锁；不预设具体错误码/结果。

**退出清理**：A: ROLLBACK；B: ROLLBACK（若事务）；关闭会话；确保锁释放。

### 对照 4：WITH CONSISTENT SNAPSHOT vs 普通 START TRANSACTION

**仅改变一个条件**：仅改变是否带 WITH CONSISTENT SNAPSHOT

**初态与有限等待**：普通表 t 初值 (1,10)；A 启动事务；B 在 A 首次 SELECT 前更新并提交；A 比较启动带/不带 WITH CONSISTENT SNAPSHOT 后首次读。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
START TRANSACTION WITH CONSISTENT SNAPSHOT; -- A 启动，暂不读
-- 会话 B
UPDATE t SET v=20 WHERE id=1; COMMIT;
-- 会话 A
SELECT v FROM t WHERE id=1; COMMIT;

-- 会话 B
-- 会话 A'
START TRANSACTION; -- 普通启动，暂不读
-- 会话 B
UPDATE t SET v=20 WHERE id=1; COMMIT;
-- 会话 A'
SELECT v FROM t WHERE id=1; COMMIT;
```

**手册规则/已写文档**：WITH CONSISTENT SNAPSHOT 在启动时建立快照；普通事务快照在首次一致性读时建立（InnoDB）；B 提交发生在两者启动/首次读之间，读值可能不同。

**观察点（待验证；不预填结果）**：A/A'：首次 SELECT 的 v（10 或 20）；观察 B 提交时点；不预设结果。

**退出清理**：A/A' COMMIT；B 无事务；关闭会话。

## 版本、排除与待核实

**版本/排除**：8.0.22；隔离级别/一致性读/锁定读为 8.0 语义；NOWAIT/SKIP LOCKED 8.0 可用；WITH CONSISTENT SNAPSHOT 8.0；无 8.0.23+ 专属语法。

**未确认/待核实**：
- 实际锁范围/间隙锁/next-key/死锁/超时/锁等待输出、RR/RC 快照时点、SERIALIZABLE/READ UNCOMMITTED 行为、半一致性读等留 W02D 后续实测；不预填。
- 持久化统计/优化器重写可能影响执行计划，不属语法。

- 证据状态：`document_increment`；仅文档级；未运行 SQL；初稿/W00/R6 的 `behavior`/`observed` 入口按原条件回查，本页不升级。

## 来源定位

- 17.7.2.1（innodb-transaction-isolation-levels）；17.7.2.3（innodb-consistent-read）；17.7.2.4（innodb-locking-reads）；15.3.7（set-transaction）；15.2.13（select 锁定读）；nodes select,innodb-transaction-isolation-levels,innodb-consistent-read,innodb-locking-reads,set-transaction
- 本机参考：`breadth-8022/official/help-8.0.22.json`（HELP 无独立 HELP）、`breadth-8022/official/mysql-8.0.info.gz`、`breadth-8022/official/news-8-0-22.html`；章节号由 `breadth-8022/data/sections.jsonl` 的节点反查，未猜号；节点：1, 7, ., 7, ., 2, ., 1, （, i, n, n, o, d, b, -, t, r, a, n, s, a, c, t, i, o, n, -, i, s, o, l, a, t, i, o, n, -, l, e, v, e, l, s, ）, ；, 1, 7, ., 7, ., 2, ., 3, （, i, n, n, o, d, b, -, c, o, n, s, i, s, t, e, n, t, -, r, e, a, d, ）, ；, 1, 7, ., 7, ., 2, ., 4, （, i, n, n, o, d, b, -, l, o, c, k, i, n, g, -, r, e, a, d, s, ）, ；, 1, 5, ., 3, ., 7, （, s, e, t, -, t, r, a, n, s, a, c, t, i, o, n, ）, ；, 1, 5, ., 2, ., 1, 3, （, s, e, l, e, c, t,  , 锁, 定, 读, ）, ；, n, o, d, e, s,  , s, e, l, e, c, t, ,, i, n, n, o, d, b, -, t, r, a, n, s, a, c, t, i, o, n, -, i, s, o, l, a, t, i, o, n, -, l, e, v, e, l, s, ,, i, n, n, o, d, b, -, c, o, n, s, i, s, t, e, n, t, -, r, e, a, d, ,, i, n, n, o, d, b, -, l, o, c, k, i, n, g, -, r, e, a, d, s, ,, s, e, t, -, t, r, a, n, s, a, c, t, i, o, n。
- 初稿：无独立初稿（W02D 交叉页；derived_from 见索引）。
