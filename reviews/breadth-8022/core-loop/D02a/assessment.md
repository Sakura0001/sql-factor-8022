# D02a 第 53 轮独立复核 · MySQL 8.0.22

**结构通过，内容需返修，未接入阅读版。** [交接](../../../../breadth-work/handoff/d02a.md)、[10 份文件摘要](delivery.sha256)、[检查](check.log)一致。6 个主题、70 个分支、67 个链接，冻结基线 1394/1394。69 条 behavior 分为 23 条有行集、32 条仅成功码、14 条含错误无行集。INSERT B9 仍是候选。以下行号相对 [原稿](../../../../breadth-work/d02a/README.md) 的主题页。仅静态核对 sprint8022/work/evidence 既有记录，未运行 SQL。

## D02aR1 必修

1. **INSERT SET**。第 15、54、84、90、119 行和 README 第 38 行、index.gaps、B3 next_check、交接相互矛盾。E/insert-set.json 第 24 步省略无默认 NOT NULL 列，仅绑定 **1364**。显式写 NULL 的 1048 另设严格模式对照，不能套到缺列。B5 的 R1/E-dml/r1-insert-set 第 27 步仅成功码。以相同 InnoDB 表结构在两个独立会话分别固定并恢复 sql_mode，查错误、警告和实际行。显式 DEFAULT 7 用另一张真实带默认值的表。T1 拆开两个独立回读或同表累计两行，不在清空后要求两行。B8 的 one 没有自增列，去掉自增推断。
2. **INSERT SELECT**。第 97–105 行 S3 两组目标表已有所有键，反转输入永远不改变目标。保留全冲突作为负对照。另以 seq 为主键，源 (1,1,10),(2,1,99),(3,2,20)，目标仅有 (2,200)。按源 ORDER BY seq，B 组只对调前两条的值，分别预期 (1,10) 或 (1,99) 加原有 (2,200)，各新增 1 行。每组独立初态，查警告和全行。历史 R1/E-dml/r1-insert-select 第 13 步实际为 IN (1,2)，第 14 步只绑定计数 3。第 21–22 步写 dst3 TABLE src，源含第 10 步加入的 101，dst2 属于第 18–20 步 CTE。分别写清。第 23 步 EXCEPT 的 1064 与其他形式单列，保留 8.0.22 版本范围。
3. **冲突更新**。第 113 行及 B12 next_check 预插两行后却按空表计算。R1/E-dml/r1-insert-odku 第 13 步建空 tu，第 61 步仅成功，第 62 步观察到 (1,2),(2,2),(3,3)。改回空表。另以预插 (1,1),(2,2) 为对照，按 v=v+1 应得 (1,3),(2,3),(3,3)。O1 的 B2 是 v=VALUES(v)，新增和同值另列。B3 的 R2 第 5–6 步是一条成功加一个两行结果，勿泛化唯一键选择。B8 第 70 步 SELECT VALUES(v) FROM u LIMIT 1 返回单行 NULL，第 71 步 SELECT VALUES(1) 才是 1064。区分弃用与语法错误。B10 另用旧值不同的初态使别名更新可观察。B11 明确子表外键在 pid。B13 第 64 步 1062，65–66 的 IGNORE 单列。
4. **REPLACE**。第 72–86 行 B2 并非仅成功码。R2/dml-rest/r2-replace 第 3–5 步建 dv(id INT PRIMARY KEY,v INT DEFAULT 5)，REPLACE INTO dv SET id=1,v=v+1，绑定成功与 (1,6)。重写 B2 next_check，双唯一键归 B3，补 u2b 建表。B1 同值替换后先核 (1,10),(2,20)，第二次才变成 (1,99),(2,20)。第 112 行 B6 一列 par 却插两值，无法验证外键。按 R1/E-dml/r1-replace 第 9、48 步用一列及 REPLACE INTO par VALUES (1) 核 1451，CASCADE 等两列另起初态。第 60–62 步派生表成功及行集、临时表 1137 与直接子查询 1093 分开。B9 文件只保留前提和历史。
5. **INSERT**。第 71–81 行 B4 误用日期表。R1/E-dml/r1-insert 第 5 步为 d1(i INT,f FLOAT,dec1 DECIMAL(10,2),y YEAR)，第 17 步仅绑定成功，18 观察 i=20,y=2020。日期扩展另列未验。第 111–117 行 B7 的第 19–21 步绑定两次成功和 (1,11),(2,12)，非仅成功，不能证明优先调度。与 B10–12 分开。B12 给能实际记录 BI/AI 顺序与值的日志表和触发器定义。B13 分开 InnoDB 和 MyISAM，预置命中键，按引擎核失败残留。
6. **INSERT IGNORE**。G1 第 73–75 行、G3 第 99–101 行把 SHOW WARNINGS 放到查询之后。G2 也不得先读表再读诊断。R2/dml-rest/r2-insert-ignore 第 5–9 步包含两行、三行和 1062，第 11–15 步含空集、(1,1) 和 1748，独立新例的种子及顺序不同，明确分列。B5 的 R1 第 15 步仅成功，第 18 步才观察到后续 id=3。固定并恢复自增步长与偏移，记录引擎和自增模式。不要把该数值当作无条件判据。
7. **全批一致性**。逐页删除伪系统变量 @@CLIENT_FOUND_ROWS，按连接握手或驱动配置区分开、关、未知。影响行数从目标响应读，SHOW WARNINGS 紧接目标语句，再读表。冲突更新 O1 第 76 行同样修正。ROW_COUNT() 用独立等价初态。所有包含自增固定数值的例子列明前提。触发器日志须能按序核对 OLD/NEW。用每主题特有的语法、排除项和来源替换相同的“8.0.23+ 新语法等”占位句。逐项核对 [预检表](precheck.md) 与原判据，特别检查 B7、B2 等摘要分组。同步 README、主题页、index.gaps、各分支 scope/gap/next_check、交接，禁止改动原 ID、citation、criteria_steps 和冻结证据。

## 复验

完整替代件放 breadth-work/d02ar1/，最后写 breadth-work/handoff/d02ar1.md。审查方复验原件摘要、check.py D02aR1、冻结基线及以上七组语义。通过后再接入阅读版。原件无需回退。
