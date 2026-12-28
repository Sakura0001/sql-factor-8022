# D01b 第 49 轮文档审查 · 2026-12-26

**结论为返修**。原会话与[交接](../../../../breadth-work/handoff/d01b.md)一致。[14 文件摘要](delivery.sha256)和[结构检查](check.log)通过，7 主题、3 专题、59 分支、118 链接，冻结 1394/1394。47 个 behavior 中有行集判据 14 个，含错误码无行集 8 个，仅成功码 25 个（分区 8、外键 2、建改删视图各 5）。11 个 observed、1 个 restricted 保留。以下为静态复核，未运行 SQL。原件不接入阅读版，核心进度保持 7/79。

## D01bR1 五组必修

位置均相对 [D01b 原件](../../../../breadth-work/d01b/README.md)。同一问题须同步主题、专题、README、index 的 gaps、branches 的 scope/gap/next_check 及交接。固定原分支 ID、citation、criteria_steps，避免把补充用例记为已测。

1. **外键动作矩阵与回滚**。[外键专题](../../../../breadth-work/d01b/foreign-keys.md)第 28–30 行和 branches 第 23 行 B12 把子表已引用的 2 当作未引用键，删后还要求原子行保留。以 F2 为准，四张父表各 1、2、3，四张子表各引用 1、2。操作只命中 1，保护 2，另删未引用 3。每个更新、删除、回滚对照都从相同独立初态开始，明确 WHERE、ON UPDATE 和 ON DELETE。回滚前后都查父子表，特别是 c2 被置空后恢复。R1/E-ddl/foreign-key-new 第 11 步只证明建 c1 成功。显式 par_ind 与省略索引的自动创建对照分列。
2. **外键 SQL 和反例可达性**。[FOREIGN KEY](../../../../breadth-work/d01b/topics/15.1-FOREIGN-KEY.md) F1 第 71–77 行 pid 与 parent_id 不一致，补确切表定义。F3 第 126–127 行 m_child 只有 pid 却写入 (1,99)，会先遇列数不符。改用单值 99，确保父行确实缺失，显式确认 MyISAM 可用、实际引擎及读回值。F4 第 135、143 行父键 2 初始化后又插一次，移除重复，否则先撞主键。F5 交代 par_ind 和 fk_sym 初态。F6 第 183–193 行 SQL 块内省略号、PK、FK 简写替换为具体定义，命名边界可用生成规则加长度断言并移出 SQL 块。分开记录 SET DEFAULT 的手册限制、历史建表与真实动作，不升级 B9。
3. **分区语法与判据**。[P1](../../../../breadth-work/d01b/topics/15.1-ALTER-TABLE-PARTITION.md)第 69 行每个 RANGE 定义缺 PARTITION。表无主键，称作可区分 id 和行值即可。P2 增加对 p2a、p2b 各自回读。专题第 30–37 行补正确 ADD PARTITION 括号及定义，去分区后统计 PARTITION_NAME IS NOT NULL，保留裁剪和实际归属两套观察。B5 的 R1/E-ddl/repl-alter-table-exchange-partition 第 7–9 步绑定交换及两侧行集，第 23 步绑定 1736。第 13 个绑定步骤以内没有 1731。另查 repl-alter-table-partition-combos 第 26–27 步的不同初态，1731 只能另列，修掉末尾反写与“1731/1736”混用。
4. **视图逐层检查和对象状态**。[views.md](../../../../breadth-work/d01b/views.md)第 9、18、25、41–47 行及 ALTER A3c 对下层自带检查的描述与本地官方 mysql-8.0.info.gz 节点 view-check-option 第 27.5.4 节冲突。LOCAL 仍按下层自己的声明递归。用独立初态比较下层无检查+上层 LOCAL、下层无检查+上层 CASCADED、下层自带检查+上层 LOCAL。上层 a>0、下层 a>10 时，a=5 的手册预期分别为写入但视图不可见、拒绝、拒绝。另设 15 正例，各层和基表都查，8.0.22 未测单列。专题的两层并列上层别写成三层，B6 第一次成功写入后按 A4 清理再测第二次，补依赖段缺少的 s、v_min、v1、v2。CREATE V3 将 INSERT t=... 改成合法 SQL，保留 B3 第 32 步仅成功码。V4 的 B8 第 65 步实为 GROUP BY 聚合，简化版和无检查路径单列。ALTER B4 第 12、19、23–25 步前置和 1368/1471 区分正确。DROP D1 的 B1/B4 共用 repl-drop-view 第 10 步，当时第 7 步已建 v2。无依赖路径另设初态，不得标成第 10 步实际场景。D2 在 mc 删除失败后、IF EXISTS 之前立即核残留。
5. **触发器初态和可判定日志**。CREATE T1 的 B/create-trigger 第 10 步仅有 (1,11)，带 (9,10) 的新场景不能称精确复现。T2 初态与动作只插一次。T5 给出可生成 update 10->70 的触发器体和带主键的日志表，在 DROP 前逐步读取目标与日志，对照 R2/readback/trigger 第 14–15、18–21、23 步。保留 8.0.22 对 IF NOT EXISTS 的版本边界。DROP R2 与 R4/drop-trigger/trigger-tx 第 7、9、12、15、19 步的行集相符。R3 在无限定名删除前显式 USE d01b_r3，明确日志表自增键与写入列，否则可能先删除真正目标。

## 复查

完整替代件放 breadth-work/d01br1/，新交接写 breadth-work/handoff/d01br1.md。执行方仅静态审查。验收方从仓库根执行下列检查后，逐项按上述初态、操作、查询和原判据复核，不以结构通过代替内容验收。

```sh
r=reviews/breadth-8022/core-loop
shasum -a 256 -c "$r/D01b/delivery.sha256"
python3 -B "$r/check.py" D01bR1
python3 -B reviews/phase2-8022/check_frozen.py
```
