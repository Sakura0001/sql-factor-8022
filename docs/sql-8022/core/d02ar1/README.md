# MySQL 8.0.22 核心因子 D02a：INSERT、INSERT IGNORE、INSERT ON DUPLICATE KEY UPDATE、INSERT SELECT、INSERT SET、REPLACE

> 文档复核版，保留历史判据。新增对照尚未在 MySQL 8.0.22 执行。

**任务标记**　`SQL8022-CORE-D02aR1-6f8abf41377f`（D02a 首轮返修；完整替代件）

[核心因子审查报告](../../../../reviews/breadth-8022/core-20261221/README.md) · [逐主题 CSV](../../../../reviews/breadth-8022/core-20261221/topics.csv) · [D02a 验收准备](../../../../reviews/breadth-8022/core-loop/D02a/precheck.md) · [D02a 首轮复核/七组返修](../../../../reviews/breadth-8022/core-loop/D02a/assessment.md) · [本批交接](../../../../breadth-work/handoff/d02ar1.md)

本目录是 **D02a 首轮返修（D02aR1）完整替代件**：按 PLAN 执行 **D02a 六项**：`INSERT`、`INSERT IGNORE`、`INSERT ON DUPLICATE KEY UPDATE`、`INSERT SELECT`、`INSERT SET`、`REPLACE`。**仅静态审查和文档；未运行 SQL/数据库、未执行页内示例、未改原件/证据/审查/调度/阅读版、未复制手册正文、未提交推送；原件 `breadth-work/d02a/` 未改（`delivery.sha256` 10/10 OK）。**

## 交付文件（仅 `breadth-work/d02ar1/`）

- `README.md`
- 6 主题：`topics/15.2-INSERT.md`、`15.2-INSERT-IGNORE.md`、`15.2-INSERT-ON-DUPLICATE-KEY-UPDATE.md`、`15.2-INSERT-SELECT.md`、`15.2-INSERT-SET.md`、`15.2-REPLACE.md`
- `index.jsonl`（6 行）、`branches.jsonl`（**70 行**）
- 交接：`breadth-work/handoff/d02a.md`

## 计数与证据分类

| 主题 | 稳定 ID | 原分支 | 仅成功码 |
|---|---|---:|---:|
| [INSERT](topics/15.2-INSERT.md) | `15.2-INSERT` | 13 | 5 |
| [INSERT IGNORE](topics/15.2-INSERT-IGNORE.md) | `15.2-INSERT-IGNORE` | 9 | 6 |
| [INSERT ON DUPLICATE KEY UPDATE](topics/15.2-INSERT-ON-DUPLICATE-KEY-UPDATE.md) | `15.2-INSERT-ON-DUPLICATE-KEY-UPDATE` | 14 | 8 |
| [INSERT SELECT](topics/15.2-INSERT-SELECT.md) | `15.2-INSERT-SELECT` | 12 | 2 |
| [INSERT SET](topics/15.2-INSERT-SET.md) | `15.2-INSERT-SET` | 9 | 4 |
| [REPLACE](topics/15.2-REPLACE.md) | `15.2-REPLACE` | 13 | 7 |
| **合计** |  | **70** | **32** |

- 69 behavior：23 含预期行、**32 仅成功码**、14 含错误码无行集；另有 1 candidate（INSERT B9）。无 observed/restricted。
- 32 仅成功码：INSERT B2/B4/B10/B11/B12；INSERT IGNORE B2/B5/B6/B7/B8/B9；ODKU B1/B2/B4/B5/B9/B11/B12/B14；INSERT SELECT B3/B12；INSERT SET B5/B6/B7/B9；REPLACE B1/B3/B4/B5/B10/B12/B13。全部 `scope` 标“仅绑定成功码”，`gap` 说明不外推，`next_check` 给出行/影响行数/警告/日志/自增补证。
- 风险：REPLACE 高（删除+插入、级联、触发器/自增副作用）；INSERT、INSERT IGNORE、ODKU、INSERT SELECT、INSERT SET 中。全部 `document_checked`（静态核对，非行为验收）。

## D02aR1 七组必修落实（摘要）

1. **INSERT SET**：E/insert-set#24 `INSERT SET id=1` 省略无默认 NOT NULL 列绑定 **1364**；显式 `v=NULL` 1048 另设严格对照；B5 的 R1 #27 仅成功；相同 InnoDB 表结构两会话固定/恢复 sql_mode；`dft(v DEFAULT 7)` 真实默认另表；T1 两独立库/独立回读；B8 `one` 无自增列，不推断自增。
2. **INSERT SELECT**：S3 保留“目标已有全部键”全冲突负对照；另以 `seq` 为主键、src `(1,1,10),(2,1,99),(3,2,20)`、dst 仅 `(2,200)`，B 只对调前两条值：A 得 `(1,10),(2,200)`、B 得 `(1,99),(2,200)`（各新增 1 行）；B5 #13 为 `IN (1,2)`、#14 仅 COUNT=3；B9 #21–22 源含 101、dst2 属 CTE 分支；#23 EXCEPT 1064 单列。
3. **ODKU**：B12 空 tu（R1 #13 空表；#61 成功；#62 `(1,2),(2,2),(3,3)`）；预插 `(1,1),(2,2)` 对照按 v=v+1 得 `(1,3),(2,3),(3,3)`；O1 B2 为 `v=VALUES(v)`（新增/同值另列）；B3 R2 #5–6 为成功 + `[[1,11],[2,20]]`；B8 #70 `SELECT VALUES(v) FROM u LIMIT 1` 单行 NULL、#71 `SELECT VALUES(1)` 1064（弃用 vs 语法错误）；B10 另设旧值不同初态；B11 child FK 在 pid；B13 #64 1062 与 #65–66 IGNORE 分列；B5 日志含 OLD/NEW。
4. **REPLACE**：B2 非仅成功码：`dv(id PK,v DEFAULT 5)`、`REPLACE SET id=1,v=v+1`→`(1,6)`（r2-replace#3–5）；B3 双唯一键归 B3；B1 先核 `(1,10),(2,20)` 再 `(1,99),(2,20)`；B6 一列 `par(id PK)` 用 `REPLACE INTO par VALUES (1)` 核 1451，CASCADE/SET NULL 用两列独立初态；B8 派生表成功/行、临时表 1137、直接子查询 1093 分开；B9 文件仅前提/历史。
5. **INSERT**：B4 用 `d1(i,f,dec1,y)`（非日期表），#17 仅成功、#18 观察 `(20,2020)`，日期扩展另列未验；B7 有行集 `(1,11),(2,12)`（#19–21，非仅成功），不证明优先调度，与 B10–12 分开；B12 给 `itlog(seq,ev,id,v)` + BI/AI 触发器定义；B13 固定 InnoDB/MyISAM、预置命中键后核回滚/部分写入。
6. **INSERT IGNORE**：G1/G2/G3 诊断紧接目标语句（先读响应/SHOW WARNINGS 再读表）；历史 R2 #5–9（两行/三行/1062）与 #11–15（空集/(1,1)/1748）分列，独立新例种子/顺序不同；B5 R1 #15 仅成功、#18 才观察 id=3；固定/恢复自增步长/偏移、记录引擎/自增模式，不把 3 当无条件判据。
7. **全批一致性**：删除伪系统变量 连接能力 CLIENT_FOUND_ROWS（握手/驱动配置），改为连接握手/驱动配置的开/关/未知；影响行数从目标响应取、SHOW WARNINGS 紧接目标语句、再读表；ROW_COUNT() 用独立等价初态；所有自增固定数值列前提；触发器日志按 seq 记录 OLD/NEW；每主题替换为特有版本/排除项；README、主题、index.gaps、branches 同步，ID/citation/criteria_steps/等级不变。

## 针对 D02a precheck 的重点核对

1. **INSERT**：B5 生成列 `gc AS(v*2) STORED`—`(1,5,DEFAULT)` 得 `(1,5,10)`、`(2,6)` 得 `(2,6,12)`、显式 `(3,7,99)` 3105 无行、`INSERT IGNORE (4,8,99)` 仍 3105；B6 分区 p0 行/越界 1748/IGNORE 行；B12 触发器日志必须读日志表；B13 固定 InnoDB/MyISAM 独立初态核多行冲突的整句回滚/部分写入；B1/B7 影响行数/警告/行；B3 1048、B8 1062；B9 candidate 仅引用（批量行/语句大小上限）。
2. **IGNORE**：B1 重复键 0 行/1062 警告；B2 严格 NULL 写 0/警告；B3/B6 分区 IGNORE 仍不写越界行、查实际分区行；B4 3105 不可忽略（仍错误无行）；B5 冲突消耗自增（历史后续 id=3）；B7 FK 忽略仍 0 行/警告；B8 同句重复保留首个 `(1,10),(2,30)`；B9 `'abc'`→0/警告；逐项固定/恢复 sql_mode、读影响行数/警告/行。
3. **ODKU**：B1 `v=v+1` 用旧值（`(1,11)`）；B2 `v=VALUES(v)`（`(1,50)`）；B3 历史 `u2(id,v UNIQUE)` `(1,20)` 命中两旧行按实际索引/输入独立判读；B4 自增空洞（后续 id=3）；B5 四触发器日志 BI/AI 首插、BI/BU/AU 更新；B6 INSERT SELECT/别名；B8 `VALUES(1)` 1064 与 `VALUES(v)` 行为分列；B9 派生表别名；B10 `AS new` 别名/版本（`(2,25,200)` 与 SET `(3,34,300)` 历史）；B7/B11 改父键 1451 vs CASCADE；B12 多行同句 `(1,2),(2,2),(3,3)`；B13 二次冲突 1062 与 IGNORE 行；B14 复合唯一键；**CLIENT_FOUND_ROWS 连接能力未采集，影响行数按响应/标缺口，不写死**。
4. **INSERT SELECT**：B2/B8/B10 逐句 1064（TABLE 后 AS、TABLE 分区、WITH...INSERT、EXCEPT/INTERSECT）与 `INSERT INTO ... WITH` 成功对照；B5/B9 COUNT=3 不能证明胜出行，含冲突用唯一 `seq` + 源 `ORDER BY seq`、两次独立初态反转输入；B1/B3/B6 基础/自读/自增；B7 分区实际行；B4 1048；B11 1136；B12 ORDER BY DESC LIMIT 1 仅 `(3,30)`；临时表/普通表/自读/派生表分开。
5. **INSERT SET**：B2 从左到右（`a=15,b=a*2` 得 `(15,30)`；`a=b*2,b=15` 得 `(NULL,15)`）；B3/B5 严格/非严格可比初态切换（严格缺 NOT NULL 1048；非严格写实际默认/0/警告并读回）；B6 生成列 `(1,5,10)`/3105；B7 视图+底层基表都查 `(10,10)`；B8 1062 原行不变；B9 `(5,7,'x')` 与自增记录；B1 默认 `(1,1,'x')`；B4 分区 p0/1748。
6. **REPLACE**：B3 双唯一键 `(1,20)` 命中两旧行只留 `(1,20)`，独立初态 `(1,99)` 仅命中 id=1 留 `(1,99),(2,20)`；B4 自增删除+插入推进（`(2,1)`、后 `(3,5)`）；B5 四触发器日志首插 BI/AI、替换 BI/BD/AD/AI；B6 RESTRICT 1451 父子不变；B10 CASCADE 子 0 行、SET NULL 子 pid NULL；B8 派生表替换 `(1,110),(2,120)`；B11 直接子查询 1093 vs B8 临时表 1137；B9 LOAD DATA/XML REPLACE 仅文件环境前提/历史行范围，不写文件生成步骤；B12 `(3,30,'x')`；B13 同句重复仅 `(4,2,'b')`；B7 生成列/分区实际行与 1748。
7. **诊断/观察**：受影响行数从目标语句响应取，**紧接着读 SHOW WARNINGS**；不在两者之间执行其它查询；若需 `ROW_COUNT()`/额外读取另开等价初态；`CLIENT_FOUND_ROWS` 为连接能力，未采集时标缺口；每例固定初态、记录实际行/影响行数/警告/日志/自增/清理；不把成功码当一行写入/无空洞/无警告。

## 证据与判据规则

- `branch_id`、`citation`、`criteria_steps` 逐行照录 W00；70 行无增删/重复；`scope` 区分行集/错误/仅成功码/候选；`gap` 记 unknown 与限制；`next_check` 可独立判定（对象/初态/动作/行/影响行数/警告/日志/自增/清理）。
- 本批未运行数据库；历史证据不是新实测；页内 SQL 是待验证设计；补充用例标独立预期/未验，不升级证据；不复制手册正文。
- 版本 8.0.22；8.0.46 手册含后续内容不直接采用；`EXCEPT/INTERSECT` 形态、`WITH` 位置、`AS new` 别名、`VALUES()` 上下文、`VALUES` 弃用等按分支与版本说明。