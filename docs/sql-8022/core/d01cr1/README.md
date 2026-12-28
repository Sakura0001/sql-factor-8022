# MySQL 8.0.22 核心因子 D01cR1：库表生命周期与原子 DDL（首轮返修）

> 文档复核版，保留历史判据。新增对照尚未在 MySQL 8.0.22 执行。

**任务标记**　`SQL8022-CORE-D01cR1-b2cd92797d15`（D01c 首轮返修；完整替代件）

[核心因子审查报告](../../../../reviews/breadth-8022/core-20261221/README.md) · [逐主题 CSV](../../../../reviews/breadth-8022/core-20261221/topics.csv) · [D01c 验收准备](../../../../reviews/breadth-8022/core-loop/D01c/precheck.md) · [D01c 首轮复核/六组返修](../../../../reviews/breadth-8022/core-loop/D01c/assessment.md) · [本批交接](../../../../breadth-work/handoff/d01cr1.md)

本目录是 **D01c 首轮返修（D01cR1）完整替代件**：10 主题、78 原分支；固定原 branch_id/citation/criteria_steps，不把补充用例记为已测。**仅静态审查和文档；未运行 SQL/数据库、未执行页内 SQL、未改原件/原证据/审查/调度/阅读版、未扩写受限项、未复制手册正文、未提交推送。** 原件 `breadth-work/d01c/` 保持不变（`delivery.sha256` 校验 14/14）。

## 交付文件（仅 `breadth-work/d01cr1/`）

- `README.md`
- 10 主题：`topics/15.1-ALTER-DATABASE.md`、`15.1-ATOMIC-DDL.md`、`15.1-CREATE-DATABASE.md`、`15.1-CREATE-TABLE-LIKE.md`、`15.1-CREATE-TABLE-SELECT.md`、`15.1-CREATE-TEMPORARY-TABLE.md`、`15.1-DROP-DATABASE.md`、`15.1-DROP-TABLE.md`、`15.1-RENAME-TABLE.md`、`15.1-TRUNCATE-TABLE.md`
- `index.jsonl`（10 行）、`branches.jsonl`（78 行）
- 交接：`breadth-work/handoff/d01cr1.md`

## 计数与等级（与 D01c 一致）

- 10 主题、78 分支：56 behavior（14 行集、**21 仅成功码**、21 错误无行集）、16 observed、4 candidate、2 restricted；citation/criteria_steps 照录 W00，无增删；25→21 仅成功码、16 observed、4 candidate、2 restricted 等级未变。
- 风险：ALTER DATABASE、ATOMIC DDL、CREATE TABLE SELECT、CREATE TEMPORARY TABLE、DROP DATABASE、DROP TABLE、RENAME TABLE、TRUNCATE TABLE 高；CREATE DATABASE、CREATE TABLE LIKE 中。全部 `document_checked`（静态核对，非行为验收）。

## 六组返修逐项结果

### 1. ALTER / CREATE DATABASE

- **A1 新列继承改正**：已建表 `t` 仍 latin1 表默认，`ALTER TABLE t ADD COLUMN c2 VARCHAR(10)` 未显式指定 → **c2 随表默认 latin1**（不是库默认 utf8mb4）；`c3 VARCHAR(10) CHARACTER SET utf8mb4` 显式对照；**新建表 `t_new`** 才继承库默认 utf8mb4。分别读 `SCHEMATA`、`TABLES.TABLE_COLLATION`、`COLUMNS` 与原行。A1 标题改“错误码 3503 + 默认字符集/已有列/新表对照”；B5 仍只绑定 R1/B-admin/alter-database-br5 #3 的 3503。A1 清理实际创建的 d1；A2 先 `CREATE TABLE d1.t1` 再开 READ ONLY；A3 的 1046 用未选库独立连接（`DATABASE()` NULL）；B1–B4/B6 observed 保留。
- **CREATE C1/C2**：d2/d3/d3b 未显式加密 → 按环境默认 `@@default_table_encryption` 判读，不写死 NO；d7 显式 N/d8 显式 Y 保留。C2 的 3185 限无 keyring 且满足建库前提，核对 R2/readback/database #10、#11、#13；锁表对照改用独立测试表 `lock_tbl`（历史 1192 来自 `mysql.db`，不把系统库锁定写成普通路径），并记录实际结果、解锁后再重试/清理。C3 observed/candidate 保留；C1 先记录 `@@` 环境。

### 2. 临时表与原子 DDL

- **M1 双会话历史改正**：历史 B/create-temporary-table #13–17 已用 c2：c2 查 tt 得 1146 → c2 自建两列 tt 并读 `(10,20)`；c1 仍读 2 行；不是“未用第二连接”。M1 明确两会话 `USE d01c_tmp1`、时序与会话标签；B2 区分 **#20 c2 查普通 base=3**、**#23 c1 DROP 遮蔽表后 3** 与 **#19 c1 SELECT 遮蔽表空行集**；断连自动删除仍标未验。
- **M2**：历史 #41–46 未向 tt_tx 插行，3/0 不能证明临时行回滚；保留历史 3/0，另加独立写 `7` 的 InnoDB 对照，回滚前 base=4/tt_tx=1，回滚后 base=3/tt_tx 对象仍在但 0 行，区分对象存续与行回滚。
- **M3**：固定并恢复 `@@SESSION.innodb_strict_mode`；同会话直接 `SHOW CREATE TABLE`/`SELECT` 目标临时表预期 1146，**不用 SHOW TABLES 或 I_S.TABLES 判断临时表残留**。
- **ATOMIC**：T4 按 implicit-commit 区分 **DROP TEMPORARY TABLE 不隐式提交**（普通 InnoDB 哨兵行 (1) 保留、(2) 随 ROLLBACK 回滚）与 **对象不可回滚**（tt 不恢复），并以普通表 TRUNCATE 隐式提交作对照；T2 明确 #9 只执行 `DROP TABLE m1,m3`，`t1` 另立独立初态，逐对象先判存在再读行；T3 账户分支只留前提（已有 ua、ub 不存在）与历史 1396，**不提供创建通配主机账户、读取 mysql.user 的常规步骤**；B8 candidate 仍仅引用。

### 3. LIKE 与 CTAS

- **L1/L2**：重新给出合法建表——显式 `CONSTRAINT chk_c CHECK(c>0)`、`CONSTRAINT uq_c UNIQUE(c)`、`fk_src`、生成列 `gv AS(c+1) VIRTUAL`/`gs AS(c*2) STORED`、生成列索引 `k_gv/k_gs` 及前缀/降序索引；L1 要求生成列索引复制；L2 同时读源表与副本的 TABLE_CONSTRAINTS/CHECK_CONSTRAINTS（源 `chk_c/fk_src/PRIMARY/uq_c`，副本 `new1_chk_1/PRIMARY/uq_c` 无 FK）与行；注明历史 `repl-create-table-like#6` 的 gv 取自 `b IS NOT NULL`，与本设计 c+1 分列，不混用历史行。
- **S1**：保留 B/create-table-select#10 的历史绑定行（后两列 1、a，gv 取自 b IS NOT NULL）；本设计 gv=c+1/gs=c*2 的 6/10、8/14 标为独立预期，不当作 #10 绑定；补无歧义成功覆盖 `ct2ok`（显式 BIGINT a、VARCHAR b、主键 a、索引 k，源 `SELECT id AS a,b`，核列序/类型/行）。
- **S2**：引入唯一顺序列 `seq`，源 `SELECT ... ORDER BY seq`；独立初态 A `(1,a),(1,b)`、反转初态 B `(1,b),(1,a)`，核对 IGNORE 保留首条、REPLACE 保留最后一条的胜出行；明确目标 `SELECT ... ORDER BY` 不能控制输入顺序；每目标操作后**立即** `SHOW WARNINGS` 再查行；#28 仍只绑 1062；B6 restricted 仅引用 `M/ctas-fk-crash-min.json#8`、`variant#5`。

### 4. DROP DATABASE / TABLE

- **DROP DATABASE**：D1 拆 **B7a（#2–12：有表库 r4ddl_a/空库 r4ddl_empty）** 与 **B7b（含表/视图/例程/事件扩展对象另列；事件禁用 `event_scheduler=OFF`/DISABLE）**；D3 B3 补 `CREATE TABLE d6.t6(a INT)` 与哨兵行；清理解锁后。B8 1008 vs IF EXISTS Note 分列；B5 candidate 仅引用。
- **DROP TABLE**：D1 逐对象**先查 TABLES 存在/引擎再读行**；D2 拆独立初态 1（`DROP TABLE p` 3730 + 单条 `DROP TABLE c,p`）与独立初态 2（先 `DROP TABLE c` 再 `DROP TABLE p`）；D4 分清普通 `DROP TABLE v`/`nodb.t` **errno 1051** 与 `DROP TABLE IF EXISTS v`/`nodb.t` **成功 + Note 1051**（v 仍在/无对象），每项后立即 SHOW WARNINGS 再查对象；B9 只绑 `drop-table-new#7` 成功；B8 candidate 仅引用。

### 5. RENAME / TRUNCATE

- **RENAME R1**：给 p1/p2/tmp/a/x 确切列/索引/自增定义，限定 `d01c_ren1`/`d01c_ren2` 两库；检查新旧名、中间名 tmp2、行、索引、AUTO_INCREMENT。**R2**：统一用 99（`(3,99)` 1452、`(4,1)` 成功），先建已被引用种子 `(2,1)` 并保留 `(1,NULL)`；B4 为 `repl-rename-table#48` 与 `repl-rename-supp#9` 两个成功码；显式命名 `ck_chk_1` 与真正省略名 CHECK 分表、分初态记录改名结果；约束名冲突 unknown。
- **TRUNCATE Q1**：不以缓存 `TABLES.AUTO_INCREMENT` 推断下一 id；记录 `@@auto_increment_increment/offset/information_schema_stats_expiry`，设 expiry=0 仅作观察，实际插入读回下一 id（t/te）；Q3 明确 `repl-truncate-table#32` 与 `#35` **均 1701**；TRUNCATE chi 后 fk_cp 约束仍在（插非法子行 1452 可判）；成功截断父表在独立初态先 `DROP FOREIGN KEY fk_cp`；自引用 #38 独立观察；B5 restricted 仅引用锁/HANDLER/并发范围。

### 6. 16 个 observed 分支全部重写 next_check

对 ALTER B1/B2/B3/B4/B6、ATOMIC B2/B5/B9、CREATE B6/B7/B8、DROP DB B1/B2/B3/B4/B6 共 16 条逐条写清对象/会话/初态/单因素操作/检查字段/可判定预期或未决区分/清理；无适用环境的只给前提与可审阅范围（如 B4 加密需 keyring 前提、B7 仅 lctn=2、DROP DB B1 文件级目录前提）。不再出现“重放判据 无，断言其显式预期”模板。同步到主题页分支复核、`branches.jsonl` 与 `index.jsonl` gaps。

## 一致性

- 主题正文、专题、README、`index.jsonl` gaps、`branches.jsonl` scope/gap/next_check 按六组同步；10 主题/78 分支/21 仅成功码/14 行集/21 错误无行集/16 observed/4 candidate/2 restricted 与原等级一致；citation/criteria_steps 未改；补充用例标独立预期/未验。
- 原件 `breadth-work/d01c/` 未改（`delivery.sha256` 14/14 OK）。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/D01c/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/check.py D01cR1
python3 -B reviews/phase2-8022/check_frozen.py
```

- `shasum`：D01c 原件 **14/14 OK**，exit 0。
- `check.py D01cR1`：**exit 0**，实际输出：
  ```json
  {"batch": "D01cR1", "topics": 10, "branches": 78, "links": 95, "status": "structure_only", "files": 14, "evidence": {"behavior": 56, "success_only": 21, "error_no_rows": 21, "restricted": 2, "with_rows": 14, "candidate": 4, "observed": 16}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 本批未运行数据库；所有独立预期/补充设计需后续隔离验证；21 个仅成功码未实测；candidate（ATOMIC B8、CREATE DATABASE B5、DROP DATABASE B5、DROP TABLE B8）与 restricted（CTAS B6、TRUNCATE B5）未升级、未设计复现。
- 并发/锁、崩溃恢复/中途停止、非特权权限、断连自动删除（probe 无法关闭连接）、跨文件系统重命名、非 InnoDB 原子边界、mysql/information_schema 边界、物理文件清理等保留为缺口。
- 未提交推送；只新增 `breadth-work/d01cr1/` 与 `handoff/d01cr1.md`。

建库 B8、删库 B3 的独立对照均在事务内写入第二行，建表在事务前完成。历史记录和新预期分列。
