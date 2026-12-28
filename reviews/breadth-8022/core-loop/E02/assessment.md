# 第 69 轮 E02 · MySQL 8.0.22 文档审查

**内容未通过，保留原件，不接入阅读版。** [交接](../../../../breadth-work/handoff/e02.md)、[七件摘要](delivery.sha256)、[检查日志](check.log)。结构检查 3 主题 29 分支、36 链接，冻结 1394/1394 未变。[步骤核验](audit_refs.py)核对 W00 与 11 个原始运行，共 275 条关联。227 条只定位，20 条含行集，13 条纯错误，15 条仅成功。28 behavior 与 1 observed 的等级及 criteria_steps 一致。结构通过不能覆盖以下内容问题。本轮只读静态资料，未执行候选脚本或 SQL。

## E02R1 完整替代件要求

1. 所有主题。28 条 next_check 混入历史判据列表，scope 用文件名省略路径。把历史放在 scope 和历史表，逐条写 step-map 的完整 run 相对路径、conn、seq、绑定类型和值。无判据明写观察。新设计 next_check 只写独立操作与独立预期，不加 run#seq、历史清单或通用的每句都查警告。允许引用本主题明确命名的公共初态，但表、索引和别名要完整。七处 id PK 等简写改为有效 DDL。SQL 代码块一行一条，操作不能藏在 -- 后，不把 READ、OPEN 等片段当完整语句。清理只列本组对象和会话。新设计均未验证。
2. DO B2/B3/B5。正文第 51 行统一插入 SHOW WARNINGS 与紧接 ROW_COUNT 冲突。分独立组，赋值后查看 1287、日期转换后查看 1292 各属观察，另测同模式合法日期和变量值。修正 RL1-do 拼写。对照 E/do-basic #18–19 的日期转换后 -1 和 R1/E-dml/r1-do #5、19–20 过程内取 ROW_COUNT 后 @rc=0，不能跨语句判定因果。另给完整 CREATE PROCEDURE pdrc、CALL 与读出，以及无自动查询条件下 DO 1+1 后立即读 ROW_COUNT 的新对照及预期。B7 #22 只绑 42，#23–24 只观察插入，增加可辨识触发器命中标记与无触发器对照。B8 区分 #25、26、27，避免固定锁名碰撞，拿不到锁就停该组，零等待，限本连接清理。B9 #29 为 1242。
3. HANDLER B1–B5。正文第 41 行把 NEXT 和 CLOSE 藏进注释，按原样执行无法得到第 42 行的 1109。E/handler-basic #39 关闭后 #40 才报错。每组独立打开、定位、读、关闭，使用完整 HANDLER 语句，主键标识符加反引号。B2 与 B4 给出 r2-handler #14–18 和 r1-handler #21–24 精确行集，B5 分别核别名与限定名，不能在未关闭时复用名称。
4. HANDLER B6/B7。第 38、49–50 行将 m 写作 MyISAM。E/handler-basic #7 为 MEMORY，#53 的 1347 只针对视图，#54 对 m 的 1031 为观察。#55–59 是 OPEN、FIRST、ALTER TABLE t ADD COLUMN c INT、COUNT 4、READ NEXT 报 1109，仅 #59 绑定。#61–63 是另一次打开后 TRUNCATE、READ FIRST 1109，仅观察。去掉归因于 DROP 的写法，补 DDL 后重开、核列和行数。
5. HANDLER B8–B12。A 打开，B 在事务中写 (5,50,500)，A 读主键末行，B 回滚，A 再读。#28 和 #30 只绑定 (4,30,400)。另组改 B 提交并使 A 结束旧快照、关闭再打开，预期末行 (5,50,500)。B9 用 hn 与 k_ik，不混用 t，#33、35 是空行集。B10 从新用例中移除刷新加锁、解锁指令，仅列已有历史和缺口。r1-handler #40、49 仅绑成功，#42、46 观察 (1,10)，#50 观察 1192，不能混作同一时点。B11 #52 为 1146，#53 观察 1176 时 t 已打开。B12 #56 绑定空集。
6. INSERT DELAYED。第 38–51 行建表不完整，REPLACE 缺可信预置，B5 与 B7 共享种子易重键。明确每组重置，给完整 CREATE TEMPORARY TABLE、CREATE VIEW、建表与装载。R1/E-dml/r1-insert-delayed #5 的临时表未指定引擎，不推断为 MyISAM。#14 只绑成功，#16–17 是 mi 上 REPLACE 的观察，先保证已有 (1,10)。#18 成功与 #19 基表行分开，#25 更新 v=v+1 成功与 #26 的 (1,11) 分开，#29 与 #30 两行分开。E/insert-delayed #23、24 及 R1 #22、23 两种顺序各自区分绑定和观察。逐组补去 DELAYED 后的真实对照 SQL 与行值，不能只重复“另核”。3005 是诊断观察，缺表最终错误 1146。
7. README 第 24–26 行。改正缺表与优先级混写 1064。CALL 中的普通 DML 可做回滚对照，勿笼统写 CALL 隐式提交。区分 DROP PROCEDURE 使先前写入提交的例子。事务明确谁写谁读、连接是否有旧快照。链接已核 docs/sql-8022/core/e01r1、m1r1、m2r1 下的阅读版，勿链接未修订候选作为已核依据。

按[预检](precheck.md)保留全部 ID 和原判据。交接后审查方复跑 check.py E02R1 和 python3 -B reviews/breadth-8022/core-loop/E02/audit_refs.py breadth-work/e02r1/branches.jsonl，再按以上分支核正文和新例。只需返修上述三主题。
