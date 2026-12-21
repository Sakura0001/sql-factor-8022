# AUTOCOMMIT 与事务生命周期（交叉页）

[W02D 目录](../README.md) · [索引](../index.jsonl) · MySQL 8.0.22 · 事务与锁 · ` W02D-AUTOCOMMIT `

**稳定 ID**　`W02D-AUTOCOMMIT`　**别名/检索词**　autocommit、事务生命周期、START TRANSACTION/COMMIT/ROLLBACK、SESSION 事务　**HELP**　—

> W02D 文档增补：自写规则、A/B 会话时间线、观察点与清理；**未运行数据库，不声明结果/等待时长/错误码/锁范围**。初稿保留 W00 用例/证据入口；本页不替代初稿。所有对照均设置有限超时并给出退出清理；不执行无界等待。

## 语法骨架

```sql
交叉专题（非新语句）：autocommit、事务启动/结束（START TRANSACTION/COMMIT/ROLLBACK/BEGIN）、隐式提交、会话变量与退出；关联 15.3-START-TRANSACTION/COMMIT/ROLLBACK/SET-TRANSACTION/15.3.3。
```

## 规则与边界

- autocommit=1（默认）：每条语句自动提交；autocommit=0：后续语句在事务中，需 COMMIT/ROLLBACK；SET autocommit=1 若从 0 变 1 会隐式提交当前事务。
- START TRANSACTION/BEGIN 开启新事务，并隐式提交当前事务；事务不可嵌套；COMMIT/ROLLBACK 结束；DDL/LOCK TABLES/START TRANSACTION 等隐式提交规则见 15.3.3。
- autocommit 与 READ ONLY/READ WRITE/ISOLATION 独立：SET TRANSACTION 设特性，autocommit 决定是否自动提交；临时表 DDL 不隐式提交（按 15.3.3 清单）。
- 会话断开：未提交事务回滚（服务器行为，按文档）；显式表锁/备份锁/保存点/临时表生命周期随连接；退出前清理。

## A/B 会话对照

### 对照 1：autocommit=1 vs START TRANSACTION 显式开启

**仅改变一个条件**：仅改变开启事务方式（隐式自动提交 vs 显式 START TRANSACTION）

**初态与有限等待**：普通表 t 初值 (1,10)；autocommit=1；A 分别执行 UPDATE 后 ROLLBACK；B 观察。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
UPDATE t SET v=20 WHERE id=1; ROLLBACK; SELECT v FROM t WHERE id=1;

-- 会话 B
-- 会话 A'
START TRANSACTION; UPDATE t SET v=20 WHERE id=1; ROLLBACK; SELECT v FROM t WHERE id=1;
```

**手册规则/已写文档**：autocommit=1 下 UPDATE 已自动提交，ROLLBACK 无可撤销；START TRANSACTION 下 ROLLBACK 撤销。

**观察点（待验证；不预填结果）**：A/A'：SELECT 的 v 值；记录 affected 行数/警告；不预设。

**退出清理**：A/A' 无事务需结束；关闭会话。

### 对照 2：SET autocommit=0 vs START TRANSACTION（事务边界）

**仅改变一个条件**：仅改变事务模式（autocommit=0 vs autocommit=1 + START TRANSACTION）

**初态与有限等待**：普通表 t 初值 (1,10)；A 分别用 autocommit=0 与 START TRANSACTION 执行两条 UPDATE 后 ROLLBACK。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
SET autocommit=0; UPDATE t SET v=11 WHERE id=1; UPDATE t SET v=22 WHERE id=2; ROLLBACK; SELECT v FROM t;

-- 会话 B
-- 会话 A'
SET autocommit=1; START TRANSACTION; UPDATE t SET v=11 WHERE id=1; UPDATE t SET v=22 WHERE id=2; ROLLBACK; SELECT v FROM t;
```

**手册规则/已写文档**：autocommit=0 每个语句在事务内直到 COMMIT/ROLLBACK；START TRANSACTION 同样；注意 SET autocommit=1 从 0 切换会隐式提交当前事务（若在事务中）。

**观察点（待验证；不预填结果）**：对比 A/A' 两条 UPDATE 是否都被回滚；另测在 autocommit=0 未提交时 `SET autocommit=1` 是否隐式提交（手册规则；观察）。

**退出清理**：A/A'：ROLLBACK；若 autocommit=0 残留则 SET autocommit=1；关闭会话。

### 对照 3：DDL 中间 vs 无 DDL（隐式提交）

**仅改变一个条件**：仅改变事务中是否执行 DDL

**初态与有限等待**：普通表 t 初值 (1,10)；autocommit=0/START TRANSACTION；A 更新后 DDL 再 ROLLBACK；A' 只更新再 ROLLBACK。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
START TRANSACTION; UPDATE t SET v=20 WHERE id=1; CREATE TABLE t_auto(id INT); ROLLBACK;

-- 会话 B
-- 会话 A'
START TRANSACTION; UPDATE t SET v=20 WHERE id=1; ROLLBACK;
```

**手册规则/已写文档**：DDL 隐式提交前事务；ROLLBACK 无法撤销；其他语句在 DDL 后处于新事务（或根据 autocommit）。

**观察点（待验证；不预填结果）**：A/A'：t.v 最终值、t_auto 是否存在、ROLLBACK 的影响；不预设。

**退出清理**：DROP TABLE IF EXISTS t_auto；ROLLBACK；关闭会话。

## 版本、排除与待核实

**版本/排除**：8.0.22；autocommit/START TRANSACTION/COMMIT/ROLLBACK 8.0；SET autocommit 从 0→1 隐式提交规则见 15.3.3；无 8.0.23+ 专属语法。

**未确认/待核实**：
- autocommit 与 LOCK TABLES/UNLOCK/备份锁/临时表/存储程序/触发器/复制组合细节留 W02D 后续实测；不预填。
- 会话断开回滚/自动重连行为需按连接层，不属 SQL 语法。

- 证据状态：`document_increment`；仅文档级；未运行 SQL；初稿/W00/R6 的 `behavior`/`observed` 入口按原条件回查，本页不升级。

## 来源定位

- 17.7.2.2（innodb-autocommit-commit-rollback）；15.3.1（commit）；15.3.3（implicit-commit）；15.3.7（set-transaction）；nodes commit,implicit-commit,set-transaction,innodb-autocommit-commit-rollback
- 本机参考：`breadth-8022/official/help-8.0.22.json`（HELP 无独立 HELP）、`breadth-8022/official/mysql-8.0.info.gz`、`breadth-8022/official/news-8-0-22.html`；章节号由 `breadth-8022/data/sections.jsonl` 的节点反查，未猜号；节点：1, 7, ., 7, ., 2, ., 2, （, i, n, n, o, d, b, -, a, u, t, o, c, o, m, m, i, t, -, c, o, m, m, i, t, -, r, o, l, l, b, a, c, k, ）, ；, 1, 5, ., 3, ., 1, （, c, o, m, m, i, t, ）, ；, 1, 5, ., 3, ., 3, （, i, m, p, l, i, c, i, t, -, c, o, m, m, i, t, ）, ；, 1, 5, ., 3, ., 7, （, s, e, t, -, t, r, a, n, s, a, c, t, i, o, n, ）, ；, n, o, d, e, s,  , c, o, m, m, i, t, ,, i, m, p, l, i, c, i, t, -, c, o, m, m, i, t, ,, s, e, t, -, t, r, a, n, s, a, c, t, i, o, n, ,, i, n, n, o, d, b, -, a, u, t, o, c, o, m, m, i, t, -, c, o, m, m, i, t, -, r, o, l, l, b, a, c, k。
- 初稿：无独立初稿（W02D 交叉页；derived_from 见索引）。
