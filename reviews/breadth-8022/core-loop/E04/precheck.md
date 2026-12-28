# E04 · MySQL 8.0.22 事件 DDL 文档

只做 dispatch.json 三个 ID，CREATE EVENT 8、ALTER EVENT 7、DROP EVENT 6，共 21 个 W00 分支。按[计划](../PLAN.md)保留 5 behavior、15 observed、1 candidate，原样保留 criteria_steps。[步骤表](step-map.jsonl)共 9 个运行 165 条关联，126 条未绑定，39 项绑定中 12 项含行集、13 项纯错误、14 项仅成功。用 criterion.expect_errno、criterion.expect_rows，部分同时存在，保留两者。scope 给相对路径、conn、seq、具体值和范围。R2/readback/event #7 两行第二列已脱敏，不得抄录原账号。未绑定仅观察，警告单列。next_check 使用独立完整的初态和 SQL，写具体预期、诊断时点、读回和清理，不堆历史清单。

1. 本轮只静态文档，不运行数据库或调度。新例仅在已有 event_scheduler=OFF 的假设下设计，固定未来时点、会话时区、记录时间基准和具备的权限。不得启用调度器或修改全局、权限和系统时间。命名使用独立空测试库中的新对象。区分 SHOW CREATE EVENT、information_schema.EVENTS 中 STATUS、全局调度器状态、实际运行和日志副作用，禁止据元数据声称已执行。不写真实账号、路径、凭据，受限项只留边界。
2. CREATE EVENT 逐项核一次、周期、开始与结束、完成保留、默认值、过去时间、重名及大小写、缺子句、单位和表达式、时区和注释长度。B/create-event #29 只绑计数 0，#25、42 为 1537，#32–33 为 1064，#34、38、39 为 1235，#41 名称过长 1059，不套给 COMMENT。R2/readback/event #5–9 依次建两个事件，#7 两行 ENABLED，#8 日志表 0，#9 事件数 2。缺表定义不证明事件执行。补实际可判的跨时区观察，比较同一时刻而非不同 NOW()。
3. ALTER EVENT 先建同名对象，再改状态、调度、主体与名称。保持其他条件，列前后元数据、缺失和重名时旧对象状态、跨库前提。alter-event-br4 #6–7 只绑定缺对象 1539，不能推导复合间隔在有效对象上的结果。嵌套 DDL 区分定义与执行，勿扩展调度。
4. DROP EVENT 区分 ENABLED、DISABLED 与调度器 OFF、限定名、缺失与 IF EXISTS、同名表。R4/ddl/drop-event #2、7、9、11、12 和 #21、24、25 的成功码和行值都要保留，#13、15、18 为 1539。#14、16 成功不证明 Note。调度器开启时删除仅候选，不能设计开关动作。README 给跨主题创建、改名、删除的独立状态对照，关联已核存储例程、诊断和事务。仅列本组清理，不复制手册，最后写交接即停。
