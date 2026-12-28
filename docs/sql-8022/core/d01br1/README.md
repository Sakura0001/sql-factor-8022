# MySQL 8.0.22 核心因子 D01bR1：ALTER TABLE PARTITION、FOREIGN KEY、CREATE/ALTER/DROP VIEW、CREATE/DROP TRIGGER（首轮返修）

> 文档复核版，保留历史判据。新增对照尚未在 MySQL 8.0.22 执行。

**任务标记**　`SQL8022-CORE-D01bR1-d65647a0ed10`（D01b 首轮返修；完整替代件）

[核心因子审查报告](../../../../reviews/breadth-8022/core-20261221/README.md) · [逐主题 CSV](../../../../reviews/breadth-8022/core-20261221/topics.csv) · [D01b 验收准备](../../../../reviews/breadth-8022/core-loop/D01b/precheck.md) · [D01b 首轮审查/五组返修](../../../../reviews/breadth-8022/core-loop/D01b/assessment.md) · [本批交接](../../../../breadth-work/handoff/d01br1.md)

本目录是 **D01b 首轮返修（D01bR1）完整替代件**：7 个主题、3 个专题、59 个原分支；固定原 branch_id/citation/criteria_steps，不把补充用例记为已测。**仅静态审查和文档；未运行 SQL/数据库、未执行页内 SQL、未改原件/原证据/审查/调度、未扩写受限项、未提交推送、未复制手册正文。** 原件 `breadth-work/d01b/` 保持不变（`delivery.sha256` 校验 14/14）。

## 交付文件（仅 `breadth-work/d01br1/`）

- `README.md`
- 7 篇主题：`topics/15.1-ALTER-TABLE-PARTITION.md`、`topics/15.1-FOREIGN-KEY.md`、`topics/15.1-CREATE-VIEW.md`、`topics/15.1-ALTER-VIEW.md`、`topics/15.1-DROP-VIEW.md`、`topics/15.1-CREATE-TRIGGER.md`、`topics/15.1-DROP-TRIGGER.md`
- 3 个专题：`partitioning.md`、`foreign-keys.md`、`views.md`（交叉专题，不新增 statement ID）
- `index.jsonl`（7 行）、`branches.jsonl`（59 行）
- 交接：`breadth-work/handoff/d01br1.md`

## 计数与证据分类（与 D01b 一致）

- 7 主题：ALTER TABLE PARTITION 11、FOREIGN KEY 12、CREATE VIEW 9、ALTER VIEW 7、DROP VIEW 7、CREATE TRIGGER 7、DROP TRIGGER 8；共 **59 分支**。
- 47 behavior：14 个含预期行、**25 个仅成功码**（分区 B1–B4/B7/B9–B11 8 个；外键 B1/B12 2 个；建/改/删视图各 5 个）、8 个含错误码无预期行。
- 11 observed：分区 B8、外键 B5、CREATE TRIGGER B2/B4/B6/B7、DROP TRIGGER B1/B2/B3/B4/B6。
- 1 restricted：FOREIGN KEY B9（仅引用范围，不写复现、不升级）。
- 风险：分区/外键/DROP VIEW/CREATE TRIGGER/DROP TRIGGER 高；CREATE/ALTER VIEW 中。全部 `document_checked`（静态文档核对，非行为验收）。

## 五组返修逐项结果

### 1. 外键动作矩阵与回滚（B12、F2、foreign-keys.md）

- **修正 B12 未引用键**：`foreign-keys.md` 动作矩阵和 `branches.jsonl` B12 不再把被引用的 2 当未引用键。共享初态改为 **p1–p4 各 `(1),(2),(3)`；c1–c4 各引用 1 与 2；父 3 未被引用**；明确约束 c1 `ON UPDATE CASCADE ON DELETE CASCADE`、c2 `ON UPDATE SET NULL ON DELETE SET NULL`、c3 `ON UPDATE RESTRICT ON DELETE RESTRICT`、c4 `ON UPDATE NO ACTION ON DELETE NO ACTION`；c2 pid 可空。
- **每个更新/删除/回滚子项从相同独立初态开始**：F2 拆为 F2a 更新（`UPDATE ... WHERE id=1`）、F2b 删除（`DELETE ... WHERE id=1`；b5 另删未引用父 3）、F2c 回滚；开头声明每项重建/回滚恢复，不连续叠加。回滚前后都查父/子表，**尤其 c2 的 1 被置 NULL 后恢复为 1**；1451 失败后查父/子不变；保护 pid=2 对照行。
- **B12 判据边界**：`criteria_steps` 仍仅 `foreign-key-new.json#11`（c1 建表成功）；scope/gap 明确只证明建表成功；scope 不称已证明动作/回滚。
- **显式 par_ind 与自动创建分列**：F1 建 `child` 显式 `INDEX par_ind(pid)` 与 `child_auto` 省略索引（自动生成 pid 索引）并分别核对；B1 的 next_check 同步；B12 动作矩阵不混用。

### 2. 外键 SQL 和反例可达性（F1/F3/F4/F5/F6）

- **F1 pid 一致**：所有子表列统一为 `pid`；`UPDATE child SET pid=99 WHERE id=1`；初始 `INSERT INTO parent VALUES...`、`INSERT INTO child...` 均为合法 SQL。
- **F3 MyISAM 单列 99**：`m_child(pid INT)` 单列，写 `99`（父表无 99）；`SHOW CREATE`/`TABLES.ENGINE` 确认 MyISAM、`KEY_COLUMN_USAGE` 无 FK；读回 99。**SET DEFAULT 三分**：①手册限制；②8.0.22 InnoDB 历史建表成功；③历史删除父键 30 报 1451、子键仍为 30，F3 改用键 1 待验；不升级 B9。
- **F4 去重复父键**：`parent` 初态已 `(1),(2)`，动作不再 `INSERT parent VALUES (2)`；`c_match` 插 `(1,1)` 后删父 1。
- **F5 初态显式**：`child(..., INDEX par_ind(pid), CONSTRAINT fk_child ...)` 与 `child3(..., CONSTRAINT fk_sym ...)`；`DROP INDEX par_ind` 1553、`DROP FOREIGN KEY fk_sym` 后约束计数 0。
- **F6 具体定义**：SQL 块去掉省略号/PK/FK 简写；B7/B8/B10/B11 全部写成具体 DDL；64/65 字符名用真实字面量（`f*64`/`f*65`、`k*64`/`k*65`），生成规则和 `CHAR_LENGTH` 断言移出 SQL 块；B9 restricted 仅引用 `M/ctas-fk-crash-min.json#8`、`ctas-fk-crash-variant.json#5`，不扩写。
- 同步 `index.jsonl` 外键 gaps 与 `branches.jsonl` B1/B3/B12。

### 3. 分区语法与判据（P1/P2/P3、partitioning.md、B5）

- **P1 语法/主键**：RANGE 定义改为 `(PARTITION p0 VALUES LESS THAN (...), ...)`；表无主键，改称“可区分 id 与行值”，不再写“每分区主键集合”。
- **P2 回读**：REORGANIZE 后增加 `SELECT * FROM t1 PARTITION(p2a)`/`PARTITION(p2b)`，要求 p2a 仅 `(3,1996)`、p2b 仅 `(4,1998)`，不只看全表。
- **专题**：补正确 `ALTER TABLE t ADD PARTITION (PARTITION p4 VALUES LESS THAN (2005))`；去分区后明确用 `SELECT COUNT(*) ... WHERE PARTITION_NAME IS NOT NULL`；裁剪/计划观察与 `SELECT ... PARTITION` 实际归属两套观察分开。
- **B5 证据**：`criteria_steps` 仍 13 步；第 7–9 步绑定交换与两侧行集、第 23 步绑定 1736；**13 步内没有 1731**。1731 仅来自 `repl-alter-table-partition-combos` 第 26–27 步的独立初态（分区表 `pe(id)` 先 `ADD COLUMN c INT, ALGORITHM=INSTANT`，再建匹配 `ex(id,c)`，`EXCHANGE p0 WITH ex` 与 `WITHOUT VALIDATION` 均 1731）；B5 的 scope/gap/next、P3、专题与 README 全部改为“1736 绑定 / 1731 另列”，消除 1731 与 1736 的混用。

### 4. 视图逐层检查和对象状态（views.md、A3c、B6、V3/V4、D1/D2）

- **LOCAL 递归规则**：按本地官方手册 `view-check-option`（27.5.4）：LOCAL 查本层 WHERE 后**递归到下层并按层自己的声明应用规则**；CASCADED 递归时给下层临时加 CASCADED；下层无 CHECK OPTION 时其 WHERE 不检查。专题改为**两层**（下层+上层，不写三层），三组独立初态：
  - 下层无检查 + 上层 LOCAL：a=5 **写入成功但视图不可见**（基表有、v_low/v_high 无）；a=15 各层/基表可见。
  - 下层无检查 + 上层 CASCADED：a=5 **1369**；a=15 各层/基表可见。
  - 下层自带检查 + 上层 LOCAL：a=5 **1369**（LOCAL 递归到下层，下层自带 CHECK OPTION 生效）；a=15 各层/基表可见。
  - 8.0.22 未测单列；不把历史简单 1369 当逐层证据。
- **A3c** 重写为上述三组独立初态；ALTER B4 的 1368 前置保持（TEMPTABLE + 列别名；1368 后 1471）；B6 保留 A4：第一次 LOCAL 写入 `(5,50)` 成功→按 A4 `DELETE vt WHERE a=5` 清理→ALTER CASCADED→第二次 `(5,50)` 1369。
- **依赖段补齐**：专题给出 `t(id,a,b,s)`、`v_min`、`v1(id,a,b)`、`v2` 的完整初态，再执行 ADD/DROP COLUMN、v_s 1356、ALTER v1→v2 1356。
- **V3 合法 SQL**：初态改 `INSERT INTO t VALUES (1,10),(2,20),(3,30);`；B3 仅 #32 成功码的边界保留。
- **V4 B8**：绑定形态明确为 `GROUP BY` 聚合 + CHECK OPTION（原 #65 → 1368）；简化聚合 + CHECK OPTION 的 1368 单列；无检查选项 `v_grp_nc`/`v_agg_nc` 成功、`IS_UPDATABLE=NO`、UPDATE 1288 单列。
- **DROP D1**：明确 `repl-drop-view#7` 已建 v2，`#10` 是**有依赖**删除；B1/B4 共用，无依赖路径另设 `d01b_d1solo` 初态，不标成 #10 实际场景；B1 的 scope/gap/next 修正。
- **DROP D2**：`DROP VIEW mc, nosuch` 1051 后、IF EXISTS 之前**立即回读 VIEWS** 确认 mc 仍在；B2 的 next_check 同步。

### 5. 触发器初态和可判定日志（T1/T2/T3/T5、R2/R3）

- **T1 三张独立表**：`t_plain` 无触发器 `(1,10)`/log 空；`t_before` BEFORE 后目标表恰为 `(1,11)`（只有这一行，对应 B1 绑定；不再混入 `(9,10)` 新场景）；`t_after` BEFORE+AFTER 后 `(1,11)` 且 log `(1,'after')`；三表/log 分别查。B1 的 next_check 同步。
- **T2 只插一次**：初态只建触发器、不插行；动作仅一次 `INSERT INTO t VALUES (1,1)`。**T3** 明确 `IF NOT EXISTS` 1064 为 8.0.22 边界（后续版本不纳入）。
- **T5 可判定日志**：`t(id INT PRIMARY KEY,v INT)`、`log_t(seq INT NOT NULL AUTO_INCREMENT PRIMARY KEY,n INT,tag VARCHAR(20))`、明确三个触发器体（update 写 `CONCAT('update ',OLD.v,'->',NEW.v)`）；在 DROP 前逐步读取目标与日志：TRUNCATE 后 delete=0；TRUNCATE log_t；插 `(1,10),(2,10)`；REPLACE `(1,50)` 后 delete n=1=1、insert n=1=2；ODKU `(2,60)->v=70` 后 insert n=2=2、update n=2=1 且 `update 10->70`；DROP 后 TRIGGERS=0；对应 R2/readback/trigger 第 14–15、18–21、23 步。
- **R2** 与 `trigger-tx` 第 7、9、12、15、19 步行集完全对应（(1,7)→空→(2,7)→DROP 后 (2,7)→(2,7),(3,100)）。
- **R3**：初态明确 `d01b_r3b.t(id INT PRIMARY KEY AUTO_INCREMENT,a INT)`、`log(id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,a INT)`、触发器写 `NEW.a+100`；无限定删除前先 `USE d01b_r3;` 并在删除前后核对 r3b 的 TRIGGERS 行，避免误删真正目标；1360/正确限定/再插入不新增日志；DROP TABLE 连带/视图 1360/IF EXISTS 逐项。

## 一致性

- 主题、3 专题、README、`index.jsonl` gaps、`branches.jsonl` scope/gap/next_check 已按五组同步；59 个 `branch_id`、`citation`、`criteria_steps` 与 W00 完全一致（`check.py` 验证）。
- 25 个仅成功码清单未变；14 行集/8 错误无行集/11 observed/1 restricted 未变；未新增/删除分支，未升级 observed/restricted；补充用例均标独立预期/未验。
- 原件 `breadth-work/d01b/` 与 `handoff/d01b.md` 未改。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/D01b/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/check.py D01bR1
python3 -B reviews/phase2-8022/check_frozen.py
```

实际结果：

- `shasum`：D01b 原件 14/14 **OK**（`delivery.sha256` 全部通过，exit 0）。
- `check.py D01bR1`：**exit 0**，实际输出：
  ```json
  {"batch": "D01bR1", "topics": 7, "branches": 59, "links": 106, "status": "structure_only", "files": 14, "evidence": {"behavior": 47, "success_only": 25, "with_rows": 14, "error_no_rows": 8, "observed": 11, "restricted": 1}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留/阻塞

- 本批未运行数据库；全部独立预期（F2 四类动作/回滚、A3c 三组 LOCAL/CASCADED、T1 三表、T5 日志、分区维护/交换、视图/触发器时序等）需后续隔离验证；25 个仅成功码分支均未实测。
- 并发/锁/元数据锁、多级级联/自引用/触发器交互、B9 restricted 安全边界、B8 表空间闭环、B6 开关后删父表、F6 生成列级联顺序、视图 DEFINER/INVOKER 多用户、EXPLAIN 差异等继续保留为缺口；不扩写受限/文件级复现。
- 原件/原证据/审查/调度/阅读版未改；本批只新增 `breadth-work/d01br1/` 与 `breadth-work/handoff/d01br1.md`；未提交推送。
