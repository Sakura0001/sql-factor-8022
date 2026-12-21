# XA 状态机与限制（交叉页）

[W02D 目录](../README.md) · [索引](../index.jsonl) · MySQL 8.0.22 · 事务与锁 · ` W02D-XA-STATES `

**稳定 ID**　`W02D-XA-STATES`　**别名/检索词**　XA 状态、ACTIVE、IDLE、PREPARED、ONE PHASE、XA RECOVER　**HELP**　—

> W02D 文档增补：自写规则、A/B 会话时间线、观察点与清理；**未运行数据库，不声明结果/等待时长/错误码/锁范围**。初稿保留 W00 用例/证据入口；本页不替代初稿。所有对照均设置有限超时并给出退出清理；不执行无界等待。

## 语法骨架

```sql
交叉专题：XA 状态机 ACTIVE→IDLE→PREPARED→COMMIT/ROLLBACK；ONE PHASE 从 IDLE 直接提交；XA RECOVER 只列 PREPARED；XA 限制（InnoDB、JOIN/RESUME、SUSPEND 无效果、BQUAL 唯一性、binlog 两段）。关联 6 个 XA 主题。
```

## 规则与边界

- 状态：XA START→ACTIVE；XA END→IDLE；XA PREPARE→PREPARED；XA COMMIT/ROLLBACK 终止；XA COMMIT ... ONE PHASE 从 IDLE 直接终止（跳过 PREPARED）；XA RECOVER 只列 PREPARED。
- XA END SUSPEND [FOR MIGRATE]、XA START JOIN/RESUME 被识别但无效果（文档/15.3.8.3）；ACTIVE 不能直接 PREPARE（需 END）；IDLE/PREPARED 可 ROLLBACK；错误状态按文档。
- XA 仅支持 InnoDB；外部 XA/TM 与内部 XA/RM；一个 XA 事务可跨会话 COMMIT/ROLLBACK（凭 xid）；PREPARED 占锁/资源直到终止；BQUAL 每事务需不同。
- 与普通事务区别：XA 不使用 START TRANSACTION/COMMIT；普通 ROLLBACK 不回滚 XA；XA 写 binlog 两段；XA RECOVER 权限（XA_RECOVER_ADMIN）与清理。

## A/B 会话对照

### 对照 1：PREPARE 分支 vs ONE PHASE 分支（仅改结束路径）

**仅改变一个条件**：仅改变 IDLE 后 PREPARE/COMMIT 还是 COMMIT ONE PHASE

**初态与有限等待**：普通表 t；autocommit=1；A 启动 XA 并 INSERT；B 观察 XA RECOVER；xid 唯一。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
XA START 'w02d_s1'; INSERT INTO t VALUES (1,10); XA END 'w02d_s1'; XA PREPARE 'w02d_s1'; -- 停在 PREPARED
-- 会话 B
XA RECOVER;

-- 会话 B
-- 会话 A'
XA START 'w02d_s2'; INSERT INTO t VALUES (2,20); XA END 'w02d_s2'; XA COMMIT 'w02d_s2' ONE PHASE; -- 终止
-- 会话 B
XA RECOVER;
```

**手册规则/已写文档**：PREPARE 停在 PREPARED、RECOVER 可见；ONE PHASE 终止、RECOVER 不可见；A 未终止时锁/可见性按隔离。

**观察点（待验证；不预填结果）**：B：RECOVER 是否只列 s1；A/B：t 行/锁；记录结果，不预设。

**退出清理**：A: XA COMMIT/ROLLBACK 'w02d_s1'; B 无事务；关闭会话。

### 对照 2：XA END 后 IDLE vs PREPARED（仅改是否 PREPARE）

**仅改变一个条件**：仅改变 END 后是否执行 XA PREPARE

**初态与有限等待**：普通表 t；A 启动/插入/END；A 不 PREPARE（IDLE）vs A' PREPARE；B RECOVER。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
XA START 'w02d_s3'; INSERT INTO t VALUES (3,30); XA END 'w02d_s3'; -- IDLE
-- 会话 B
XA RECOVER;

-- 会话 B
-- 会话 A'
XA START 'w02d_s4'; INSERT INTO t VALUES (4,40); XA END 'w02d_s4'; XA PREPARE 'w02d_s4'; -- PREPARED
-- 会话 B
XA RECOVER;
```

**手册规则/已写文档**：XA RECOVER 只列 PREPARED；IDLE 不列但事务仍活动，需 XA ROLLBACK/COMMIT ONE PHASE 清理。

**观察点（待验证；不预填结果）**：B：RECOVER 是否只列 s4；A 的 s3 如何清理；不预设。

**退出清理**：A: XA ROLLBACK 'w02d_s3'（IDLE）；A': XA COMMIT/ROLLBACK 'w02d_s4'；B 无事务；关闭会话。

### 对照 3：JOIN/RESUME 与 SUSPEND 的语法无效果（仅改是否带这些子句）

**仅改变一个条件**：仅改变 XA START JOIN/RESUME 或 XA END SUSPEND

**初态与有限等待**：普通表 t；无其他同名 XA；autocommit=1；A/A' 分别带/不带 JOIN/RESUME、SUSPEND FOR MIGRATE。

两会话均先 SET SESSION innodb_lock_wait_timeout=5; SET SESSION lock_wait_timeout=5; 单次等待不超过 5s；不使用无界等待。

```sql
-- 会话 A
-- 会话 A
XA START 'w02d_s5'; INSERT INTO t VALUES (5,50); XA END 'w02d_s5' SUSPEND FOR MIGRATE; XA ROLLBACK 'w02d_s5';

-- 会话 B
-- 会话 A'
XA START 'w02d_s6' JOIN; INSERT INTO t VALUES (6,60); XA END 'w02d_s6'; XA ROLLBACK 'w02d_s6';
```

**手册规则/已写文档**：JOIN/RESUME/SUSPEND 被识别但无效果（文档）；不应期待迁移/加入/恢复行为；状态仍按普通 XA START/END。

**观察点（待验证；不预填结果）**：A/A'：是否都成功进入 IDLE/ROLLBACK；无迁移/加入效果；记录结果，不预设。

**退出清理**：A/A' XA ROLLBACK；若遗留 XA RECOVER 后清理；关闭会话。

## 版本、排除与待核实

**版本/排除**：8.0.22；XA 8.0；XA 仅 InnoDB；JOIN/RESUME、SUSPEND 无效果；XA RECOVER 只列 PREPARED；无 8.0.23+ 专属语法。

**未确认/待核实**：
- XA 状态错误/崩溃恢复/跨实例外部 TM/复制/binlog/锁/权限/超时留后续实测；不预填。
- XA 状态机与错误状态（如 ACTIVE 直接 COMMIT、重复 PREPARE）未在本页断言具体错误。

- 证据状态：`document_increment`；仅文档级；未运行 SQL；初稿/W00/R6 的 `behavior`/`observed` 入口按原条件回查，本页不升级。

## 来源定位

- 15.3.8（xa）；15.3.8.1（xa-statements）；15.3.8.2（xa-states）；15.3.8.3（xa-restrictions）；nodes xa,xa-statements,xa-states,xa-restrictions
- 本机参考：`breadth-8022/official/help-8.0.22.json`（HELP 无独立 HELP）、`breadth-8022/official/mysql-8.0.info.gz`、`breadth-8022/official/news-8-0-22.html`；章节号由 `breadth-8022/data/sections.jsonl` 的节点反查，未猜号；节点：1, 5, ., 3, ., 8, （, x, a, ）, ；, 1, 5, ., 3, ., 8, ., 1, （, x, a, -, s, t, a, t, e, m, e, n, t, s, ）, ；, 1, 5, ., 3, ., 8, ., 2, （, x, a, -, s, t, a, t, e, s, ）, ；, 1, 5, ., 3, ., 8, ., 3, （, x, a, -, r, e, s, t, r, i, c, t, i, o, n, s, ）, ；, n, o, d, e, s,  , x, a, ,, x, a, -, s, t, a, t, e, m, e, n, t, s, ,, x, a, -, s, t, a, t, e, s, ,, x, a, -, r, e, s, t, r, i, c, t, i, o, n, s。
- 初稿：无独立初稿（W02D 交叉页；derived_from 见索引）。
