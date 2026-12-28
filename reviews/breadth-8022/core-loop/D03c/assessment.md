# 第 61 轮 D03c · MySQL 8.0.22 独立审查

**未通过内容验收，未合入。** [原交接](../../../../breadth-work/handoff/d03c.md)、[10 文件清单](delivery.sha256)、[结构与冻结](check.log)一致。6 主题、41 分支、52 个链接，冻结 1394/1394。逐条反查[步骤表](step-map.jsonl)和 23 个原运行，408 条关联中 78 条绑定、330 条观察。11 个 behavior 分支有行集，4 个只有错误，26 个 observed。TABLE B4 是有绑定步骤的 observed。未执行 SQL、锁测试、导出或交付脚本。

## D03cR1 七组修正

1. SELECT-INTO 第 38–51 行与 B1–B6。当前 v=10 只有一行，不能触发 1172。保留原三行并补 (4,10)，使 B6 的 COUNT(*)=4 成立，或逐例独立建表。历史 r2-select-into 初态另列，第三行 v=10。#6 绑定成功码，1329 是 warnings 观察，#7 绑定 -99，#8 只绑 1172，禁止断言错误后 @m 未变，#9 为 1222。B3 select-into-nested #7 是子查询内 SELECT INTO 的 3954，与 TABLE 无关。独立给三列三变量、唯一排序和 LIMIT 1 的 TABLE 成功读回。每次响应后先 SHOW WARNINGS 再读变量。B5 文件边界只列 FILE、secure_file_priv、已存在文件、格式和行数限制、历史 run/seq 与 errno。删除正文、历史表及 JSON 中的绝对路径和实际导出操作，不得把历史导出作为新动作。
2. PARENTHESIZED-QUERY-EXPRESSIONS 第 38–55 行和 B2/B3。种子 t1=1,2,3 与 t2=2,4，局部前 2 行和前 1 行 UNION 后仅 1、2，UNION ALL 才为 1、2、2。两边不截断时 UNION 仅 1、2、3、4，ALL 才有两个 2。pqe-basics 等历史 #17 的另一初态不得平移。无最终排序的 LIMIT 与 OFFSET 不固定取值，补最终唯一排序。B4 #20 的 1235 是绑定，#21 的 1235 仅观察。B5 重复 INTO 3953 和后续语法 1064 分开。B6 补完整外层 SELECT。
3. TABLE 第 38–53 行和所有主题的第 28 行。删除“IN (TABLE ...) 与标量 TABLE 非法”通用模板。table-union #41 单行单列 tone 得 42。独立建单列单行、单列多行、双列三组。标量单行得值，多行核 1242，列数不符才是 1241，合法单列 IN 给保留行。定义缺失的 t1row、t3，B3 对当前种子给四个不同二元组。B4 保留 observed，但 table-statement #12 同绑 expect_errno=0 及三行含重复的 expect_rows，删除 scope 中的“无 bound”，不证明锁效果。
4. TABLE B5。pqe-explain-routine-locking #56、57 为 c2 开事务并持锁，#58 是 c1 SELECT NOWAIT 的 3572，#59 为 c2 回滚。全为观察。next_check 写成“同事务”错误。另写明确双连接新例，各自 START TRANSACTION，先无竞争基线，c2 TABLE 全表持锁后 c1 命中主键时 NOWAIT 失败，另组普通等待限时，回滚竞争端再释放持锁端，新事务复读。说明未命中对照，不将全表已锁的另一行称为未锁，另用独立表或新场景。固定隔离、超时、复原。只作文字设计。
5. SET-OPERATIONS B1–B6。正文只建 t1(x) 和 t2(a)，B2 却投影 y、b，B3 混用首块列名，B4 无序 LIMIT 1 断言 4（当前种子根本无 4）。统一种子或分组重置，给完整 SQL。当前混合类型按三个不同值和五行 ALL 核，列名取首块，类型综合两块。单独核全局别名、序号、限定列错误、分页与 1234。#47 多行 INTO 后的 #48 仅观察。B5 #29 的 1242 不归到集合运算符，保留现有版本排除。
6. VALUES 第 43–59 行及 B2、B3、B8。删除问号占位。values-order #3、4 都绑定 2、1、3，#5 绑定单行 2。#6、8 为 1、2、3，#7 为 (3,7),(2,8),(1,9)。sprint8022/tools/probe.py 第 353 行按列表直接相等比较，原判据包括顺序。语义上的升降序预期、历史结果、是否绑定分开，不能从历史推出普遍排序保证。普通 LIMIT 2 不是 #3–5，给对应来源或标新例。写入补未命中行，回滚后保留它。直接多行 VALUES 与 IN 的差异只引用。
7. DUAL 的 WHERE 别名、星号和组合错误按原句保留。第 51 行需说明已存在库 d 且无实体表。补聚合空输入与 HAVING、联合查询、插入的完整种子、读回及回滚。六主题统一核对正文、索引与 next_check。不得把原步骤 SQL 列表包在“独立环境逐项执行”中。26 个 observed 均须给独立结果或可判定不变量，含负例的条件。保留原 citation、criteria_steps 和所有原件，文档用独立目录完整替代，按[预检](precheck.md)复查。
