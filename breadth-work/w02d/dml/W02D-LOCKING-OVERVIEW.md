# 锁总览：行锁/表锁/元数据锁/备份锁（交叉页）

[W02D 目录](../README.md) · [索引](../index.jsonl) · MySQL 8.0.22 · 事务与锁 · ` W02D-LOCKING-OVERVIEW `

**稳定 ID**　`W02D-LOCKING-OVERVIEW`　**别名/检索词**　行锁、表锁、元数据锁、备份锁、死锁、锁超时　**HELP**　—

> W02D 文档增补：自写规则、A/B 会话时间线、观察点与清理；**未运行数据库，不声明结果/等待时长/错误码/锁范围**。初稿保留 W00 用例/证据入口；本页不替代初稿。所有对照均设置有限超时并给出退出清理；不执行无界等待。

## 语法骨架

```sql
交叉专题：InnoDB 行锁/间隙/next-key、表锁（LOCK TABLES）、元数据锁、备份锁、锁定读（FOR UPDATE/SHARE、NOWAIT/SKIP LOCKED）、死锁/超时；关联 15.3-LOCK-TABLES、15.3-LOCK-INSTANCE-FOR-BACKUP、15.2-SELECT-LOCKING-READ、17.7.1/17.7.3/17.7.5/10.11.4。
```

## 规则与边界

- 层次：InnoDB 行级锁（共享 S/排他 X、记录/间隙/next-key、意向锁）用于事务并发；LOCK TABLES 显式表锁；元数据锁（MDL）保护对象定义；备份锁（实例级）保护一致性备份；彼此不同层，不能互相替代。
- 锁定读 FOR UPDATE/FOR SHARE 读最新并加行锁；普通 SELECT 一致性非锁定读不加行锁；NOWAIT/SKIP LOCKED 仅 FOR UPDATE/FOR SHARE 支持，互斥。
- 表锁：LOCK TABLES READ/WRITE 阻塞其他会话写/读写；LOCK TABLES 隐式提交；UNLOCK TABLES 释表锁；MDL 可由 DDL/长事务阻塞；备份锁阻断文件/维护类 DDL但允许 DML。
- 超时与死锁：innodb_lock_wait_timeout 控制 InnoDB 行锁等待；lock_wait_timeout 控制 MDL/表锁/备份锁等待；死锁检测回滚牺牲事务（按文档）；必须设置有限超时并清理，不无界等待。
- 版本：8.0.22 无 8.0.28 备份锁行为变更；NOWAIT/SKIP LOCKED 8.0 可用；8.0.22 暂不把 XA/复制/性能模式细目当行为结论。

## A/B 会话对照

### 对照 1：普通 SELECT vs FOR UPDATE 对并发写（仅改是否锁定读）

**仅改变一个条件**：仅改变 SELECT 是否加 FOR UPDATE

**初态与有限等待**：普通表 t(id PRIMARY KEY,v) 初值 (1,10)；A 事务读；B 事务更新同一行；两会话 innodb_lock_wait_timeout=5；B 等待有限。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
START TRANSACTION; SELECT v FROM t WHERE id=1; -- 普通一致性读
-- 会话 B
START TRANSACTION; UPDATE t SET v=20 WHERE id=1; -- 不提交
-- 会话 A
COMMIT;

-- 会话 B
-- 会话 A'
START TRANSACTION; SELECT v FROM t WHERE id=1 FOR UPDATE; -- 持 X 锁
-- 会话 B'
START TRANSACTION; UPDATE t SET v=20 WHERE id=1; -- 等 A' 释放
-- 会话 A'
COMMIT;
```

**手册规则/已写文档**：普通 SELECT 不加行锁，B 的 UPDATE 不需等 A；FOR UPDATE 使 B 等待 A'；等待受 innodb_lock_wait_timeout=5 限制。

**观察点（待验证；不预填结果）**：A/A'：B 的 UPDATE 等待/超时/成功；A 读到的 v；记录 data_locks/data_lock_waits（如有权限）；不预设。

**退出清理**：A/A' COMMIT；B/B' ROLLBACK（如仍在等待/活动）；关闭会话；确保无锁残留。

### 对照 2：NOWAIT vs SKIP LOCKED（仅改等待策略）

**仅改变一个条件**：仅改变 FOR UPDATE 后的 NOWAIT/SKIP LOCKED

**初态与有限等待**：普通表 t(id PK,v) 插入 (1,10),(2,20),(3,30)；A 锁 id=1；B 用 NOWAIT 或 SKIP LOCKED 取 id IN (1,2,3)；等待上限 5s。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
START TRANSACTION; SELECT * FROM t WHERE id=1 FOR UPDATE; -- 持锁
-- 会话 B
SELECT * FROM t WHERE id IN (1,2,3) ORDER BY id FOR UPDATE NOWAIT;

-- 会话 B
-- 会话 A
START TRANSACTION; SELECT * FROM t WHERE id=1 FOR UPDATE;
-- 会话 B
SELECT * FROM t WHERE id IN (1,2,3) ORDER BY id FOR UPDATE SKIP LOCKED;
```

**手册规则/已写文档**：NOWAIT 遇任一锁立即失败，不等待；SKIP LOCKED 跳过被锁行，返回未锁行；两者都不同于 FOR UPDATE 等待（上限 5s）。

**观察点（待验证；不预填结果）**：B：NOWAIT 是否报错；SKIP LOCKED 返回的 id（2/3，不保证顺序/集合按执行）；A 观察锁；不预设错误码/结果。

**退出清理**：A: ROLLBACK；B: ROLLBACK（若事务）；关闭会话；确保锁释放。

### 对照 3：LOCK TABLES 表锁 vs InnoDB 行锁（仅改锁类型）

**仅改变一个条件**：仅改变 A 持 LOCK TABLES t READ 还是事务内 FOR SHARE 行锁

**初态与有限等待**：普通表 t(id PK,v) 初值 (1,10)；A 分别用 LOCK TABLES t READ（显式表锁）或 START TRANSACTION+SELECT ... FOR SHARE（行锁）；B 尝试 UPDATE id=1 与 INSERT id=2；B lock_wait_timeout=5/innodb_lock_wait_timeout=5。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
SET autocommit=0; LOCK TABLES t READ; -- 表锁
-- 会话 B
SET SESSION lock_wait_timeout=5; UPDATE t SET v=20 WHERE id=1;

-- 会话 B
-- 会话 A'
START TRANSACTION; SELECT * FROM t WHERE id=1 FOR SHARE; -- 行锁
-- 会话 B'
SET SESSION innodb_lock_wait_timeout=5; UPDATE t SET v=20 WHERE id=1;
```

**手册规则/已写文档**：LOCK TABLES READ 阻塞 B 的写（表级）；FOR SHARE 只锁 id=1 行，B 更新 id=1 等待，插入 id=2 可能不被行锁阻塞；B 等待上限分别受 lock_wait_timeout/innodb_lock_wait_timeout。

**观察点（待验证；不预填结果）**：B/B'：UPDATE/INSERT 是否等待/超时；A 锁类型；观察 data_locks/表锁状态（如有权限）；不预设。

**退出清理**：A: UNLOCK TABLES; A': COMMIT；B/B': ROLLBACK（如活动）；关闭会话。

### 对照 4：备份锁 vs 普通表锁（仅改锁类型）

**仅改变一个条件**：仅改变 A 持 LOCK INSTANCE FOR BACKUP 还是 LOCK TABLES t WRITE

**初态与有限等待**：普通表 t(id,v)；A 分别持备份锁或表写锁；B 尝试 INSERT（DML）与 CREATE TABLE（DDL）；B lock_wait_timeout=5。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
LOCK INSTANCE FOR BACKUP; -- 备份锁
-- 会话 B
SET SESSION lock_wait_timeout=5; INSERT INTO t VALUES (2,20);

-- 会话 B
-- 会话 A'
SET autocommit=0; LOCK TABLES t WRITE; -- 表写锁
-- 会话 B'
SET SESSION lock_wait_timeout=5; INSERT INTO t VALUES (2,20);
```

**手册规则/已写文档**：备份锁允许 DML、阻断文件/维护 DDL；表写锁阻塞其他会话 DML/读，与备份锁层级不同；DDL 受 MDL/备份锁共同影响。

**观察点（待验证；不预填结果）**：B/B'：INSERT 是否被阻塞/超时；另测 CREATE TABLE（备份锁/表锁下 MDL）；观察错误/等待 5s；不预设。

**退出清理**：A: UNLOCK INSTANCE; A': UNLOCK TABLES; B/B': 如等待由 timeout 结束；DROP TABLE IF EXISTS t_ddl；关闭会话。

## 版本、排除与待核实

**版本/排除**：8.0.22；行锁/表锁/MDL/备份锁 8.0；NOWAIT/SKIP LOCKED 8.0 可用；8.0.28 备份锁行为变化不套用于 8.0.22；无 8.0.23+ 专属锁语法。

**未确认/待核实**：
- 具体锁模式（S/X、IS/IX、记录/间隙/next-key、插入意向）、锁范围/索引/隔离级别/死锁牺牲/超时错误码、MDL 与 DDL 队列、表锁与行锁交互、备份锁 8.0.22 与 8.0.28 差异、性能模式 output 留实测/后续；不预填。
- 不把逻辑锁冲突当必然等待；锁等待受索引/执行计划/隔离/超时影响。

- 证据状态：`document_increment`；仅文档级；未运行 SQL；初稿/W00/R6 的 `behavior`/`observed` 入口按原条件回查，本页不升级。

## 来源定位

- 17.7.1（innodb-locking）；17.7.2.4（innodb-locking-reads）；17.7.3（innodb-locks-set）；17.7.5（innodb-deadlocks）；10.11.4（metadata-locking）；15.3.5（lock-instance-for-backup）；15.3.6（lock-tables）；15.2.13（select 锁定读）；29.12.13.1/.2（data_locks/data_lock_waits）；nodes innodb-locking,innodb-locks-set,innodb-deadlocks,metadata-locking,innodb-locking-reads,lock-tables,lock-instance-for-backup
- 本机参考：`breadth-8022/official/help-8.0.22.json`（HELP 无独立 HELP）、`breadth-8022/official/mysql-8.0.info.gz`、`breadth-8022/official/news-8-0-22.html`；章节号由 `breadth-8022/data/sections.jsonl` 的节点反查，未猜号；节点：1, 7, ., 7, ., 1, （, i, n, n, o, d, b, -, l, o, c, k, i, n, g, ）, ；, 1, 7, ., 7, ., 2, ., 4, （, i, n, n, o, d, b, -, l, o, c, k, i, n, g, -, r, e, a, d, s, ）, ；, 1, 7, ., 7, ., 3, （, i, n, n, o, d, b, -, l, o, c, k, s, -, s, e, t, ）, ；, 1, 7, ., 7, ., 5, （, i, n, n, o, d, b, -, d, e, a, d, l, o, c, k, s, ）, ；, 1, 0, ., 1, 1, ., 4, （, m, e, t, a, d, a, t, a, -, l, o, c, k, i, n, g, ）, ；, 1, 5, ., 3, ., 5, （, l, o, c, k, -, i, n, s, t, a, n, c, e, -, f, o, r, -, b, a, c, k, u, p, ）, ；, 1, 5, ., 3, ., 6, （, l, o, c, k, -, t, a, b, l, e, s, ）, ；, 1, 5, ., 2, ., 1, 3, （, s, e, l, e, c, t,  , 锁, 定, 读, ）, ；, 2, 9, ., 1, 2, ., 1, 3, ., 1, /, ., 2, （, d, a, t, a, _, l, o, c, k, s, /, d, a, t, a, _, l, o, c, k, _, w, a, i, t, s, ）, ；, n, o, d, e, s,  , i, n, n, o, d, b, -, l, o, c, k, i, n, g, ,, i, n, n, o, d, b, -, l, o, c, k, s, -, s, e, t, ,, i, n, n, o, d, b, -, d, e, a, d, l, o, c, k, s, ,, m, e, t, a, d, a, t, a, -, l, o, c, k, i, n, g, ,, i, n, n, o, d, b, -, l, o, c, k, i, n, g, -, r, e, a, d, s, ,, l, o, c, k, -, t, a, b, l, e, s, ,, l, o, c, k, -, i, n, s, t, a, n, c, e, -, f, o, r, -, b, a, c, k, u, p。
- 初稿：无独立初稿（W02D 交叉页；derived_from 见索引）。
