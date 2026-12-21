# 隐式提交与不可回滚（交叉页）

[W02D 目录](../README.md) · [索引](../index.jsonl) · MySQL 8.0.22 · 事务与锁 · ` W02D-IMPLICIT-COMMIT `

**稳定 ID**　`W02D-IMPLICIT-COMMIT`　**别名/检索词**　隐式提交、不可回滚、DDL 隐式提交、LOCK TABLES 隐式提交　**HELP**　—

> W02D 文档增补：自写规则、A/B 会话时间线、观察点与清理；**未运行数据库，不声明结果/等待时长/错误码/锁范围**。初稿保留 W00 用例/证据入口；本页不替代初稿。所有对照均设置有限超时并给出退出清理；不执行无界等待。

## 语法骨架

```sql
交叉专题：15.3.3 隐式提交语句、15.3.2 不可回滚语句、DDL/锁/事务控制例外；关联 15.3-COMMIT/ROLLBACK、15.1-ATOMIC-DDL、15.3-LOCK-TABLES、15.3-LOCK-INSTANCE-FOR-BACKUP。
```

## 规则与边界

- 隐式提交：DDL、账户管理、事务控制/锁语句（BEGIN/START TRANSACTION/LOCK TABLES/UNLOCK TABLES 在持有表锁时/SET autocommit=1 从 0 起）等；多数执行前后各隐式提交，事务控制/锁语句例外（前提交后不再提交）。
- 不可回滚：DDL 等无法用 ROLLBACK 撤销；原子 DDL 仅保证单条 DDL 原子性，不等于可把多条 DDL+DML 作为一个可回滚事务。
- LOCK TABLES 隐式提交；UNLOCK TABLES 仅在持有 LOCK TABLES 表锁时提交，FLUSH TABLES WITH READ LOCK 后 UNLOCK 不提交；其他隐式提交语句不释放显式表锁。
- 临时表 DDL 通常不隐式提交（15.3.3 清单）；备份锁 LOCK INSTANCE 与事务锁独立；`SET autocommit=1` 从 0→1 隐式提交。
- 事务不可嵌套：START TRANSACTION/BEGIN 会隐式提交当前事务；设计事务时避免 DDL 夹在中间。

## A/B 会话对照

### 对照 1：事务中无 DDL vs 插入 DDL（仅改是否 DDL）

**仅改变一个条件**：仅改变事务中是否执行 DDL

**初态与有限等待**：普通表 t 初值 (1,10)；A/A' 均 START TRANSACTION、UPDATE t、ROLLBACK；A 在 UPDATE 后执行 CREATE TABLE t_ic(id INT)。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
START TRANSACTION; UPDATE t SET v=20 WHERE id=1; ROLLBACK;

-- 会话 B
-- 会话 A'
START TRANSACTION; UPDATE t SET v=20 WHERE id=1; CREATE TABLE t_ic(id INT); ROLLBACK;
```

**手册规则/已写文档**：无 DDL：ROLLBACK 撤销 update；有 DDL：DDL 隐式提交前事务，ROLLBACK 无法撤销 update，DDL 自身也不可回滚。

**观察点（待验证；不预填结果）**：A/A'：t.v 最终值、t_ic 是否存在、ROLLBACK 后的警告/错误；不预设。

**退出清理**：DROP TABLE IF EXISTS t_ic；A/A' 结束；关闭会话。

### 对照 2：LOCK TABLES 前事务 vs LOCK TABLES 后事务（仅改 LOCK TABLES 前后）

**仅改变一个条件**：仅改变 LOCK TABLES 与未提交事务的先后

**初态与有限等待**：普通表 t 初值 (1,10)；A 在 START TRANSACTION+UPDATE 后 LOCK TABLES t READ；A' 先 LOCK TABLES 再 SET autocommit=0/UPDATE/COMMIT/UNLOCK。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
START TRANSACTION; UPDATE t SET v=20 WHERE id=1; LOCK TABLES t READ; UNLOCK TABLES; -- 观察 LOCK 是否隐式提交
SELECT v FROM t;

-- 会话 B
-- 会话 A'
SET autocommit=0; LOCK TABLES t WRITE; UPDATE t SET v=20 WHERE id=1; COMMIT; UNLOCK TABLES; SELECT v FROM t;
```

**手册规则/已写文档**：LOCK TABLES 隐式提交前事务（A 的 update 已提交）；A' 按推荐顺序 SET autocommit=0 + LOCK TABLES + DML + COMMIT + UNLOCK。

**观察点（待验证；不预填结果）**：A/A'：update 是否持久化、LOCK 后的事务/锁状态；观察 ROLLBACK 是否无效；不预设。

**退出清理**：A/A'：UNLOCK TABLES；ROLLBACK（若活动）；关闭会话。

### 对照 3：UNLOCK TABLES 的提交差异（仅改持锁来源）

**仅改变一个条件**：仅改变锁来自 LOCK TABLES 表锁还是 FLUSH TABLES WITH READ LOCK

**初态与有限等待**：普通表 t 初值 (1,10)；A 开启事务并 UPDATE（未提交）；A 分别 LOCK TABLES t READ 后 UNLOCK、或 FLUSH TABLES t WITH READ LOCK 后 UNLOCK。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
SET autocommit=0; UPDATE t SET v=20 WHERE id=1; LOCK TABLES t READ; UNLOCK TABLES; -- LOCK TABLES 已隐式提交
SELECT v FROM t;

-- 会话 B
-- 会话 A'
SET autocommit=0; UPDATE t SET v=20 WHERE id=1; FLUSH TABLES t WITH READ LOCK; UNLOCK TABLES; -- FLUSH 后 UNLOCK 不提交？
SELECT v FROM t;
```

**手册规则/已写文档**：UNLOCK TABLES 仅在持有 LOCK TABLES 表锁时提交；FLUSH TABLES WITH READ LOCK 的 UNLOCK 不提交；LOCK TABLES 自身隐式提交。

**观察点（待验证；不预填结果）**：A/A'：SELECT 的 v 与事务状态；观察 UNLOCK 是否提交；不预设结果。

**退出清理**：A/A'：ROLLBACK（如仍活动）；UNLOCK TABLES；关闭会话。

## 版本、排除与待核实

**版本/排除**：8.0.22；隐式提交/不可回滚规则见 15.3.3/15.3.2；原子 DDL 15.1.1；备份锁 15.3.5；无 8.0.23+ 专属事务语法；8.0.28 备份锁行为变化不套用于 8.0.22。

**未确认/待核实**：
- 具体语句清单/版本差异（DDL 原子性例外、临时表、复制/存储程序/触发器、备份锁 8.0.28）需逐项按 15.3.2/15.3.3 与目标版本核对；本页只给代表性对照，不宣称穷尽。
- DDL 隐式提交后事务边界/错误时提交行为需实测。

- 证据状态：`document_increment`；仅文档级；未运行 SQL；初稿/W00/R6 的 `behavior`/`observed` 入口按原条件回查，本页不升级。

## 来源定位

- 15.3.3（implicit-commit）；15.3.2（cannot-roll-back）；15.1.1（atomic-ddl）；15.3.6（lock-tables）；15.3.5（lock-instance-for-backup）；nodes implicit-commit,cannot-roll-back,commit,lock-tables,lock-instance-for-backup,atomic-ddl
- 本机参考：`breadth-8022/official/help-8.0.22.json`（HELP 无独立 HELP）、`breadth-8022/official/mysql-8.0.info.gz`、`breadth-8022/official/news-8-0-22.html`；章节号由 `breadth-8022/data/sections.jsonl` 的节点反查，未猜号；节点：1, 5, ., 3, ., 3, （, i, m, p, l, i, c, i, t, -, c, o, m, m, i, t, ）, ；, 1, 5, ., 3, ., 2, （, c, a, n, n, o, t, -, r, o, l, l, -, b, a, c, k, ）, ；, 1, 5, ., 1, ., 1, （, a, t, o, m, i, c, -, d, d, l, ）, ；, 1, 5, ., 3, ., 6, （, l, o, c, k, -, t, a, b, l, e, s, ）, ；, 1, 5, ., 3, ., 5, （, l, o, c, k, -, i, n, s, t, a, n, c, e, -, f, o, r, -, b, a, c, k, u, p, ）, ；, n, o, d, e, s,  , i, m, p, l, i, c, i, t, -, c, o, m, m, i, t, ,, c, a, n, n, o, t, -, r, o, l, l, -, b, a, c, k, ,, c, o, m, m, i, t, ,, l, o, c, k, -, t, a, b, l, e, s, ,, l, o, c, k, -, i, n, s, t, a, n, c, e, -, f, o, r, -, b, a, c, k, u, p, ,, a, t, o, m, i, c, -, d, d, l。
- 初稿：无独立初稿（W02D 交叉页；derived_from 见索引）。
