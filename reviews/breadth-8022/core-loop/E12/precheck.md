# E12 · MySQL 8.0.22 XA START / BEGIN 与 XA END 的静态预检

[计划](../PLAN.md) · [逐分支引用表](step-map.jsonl)。两个主题各 5 分支。7 个运行共 192 条分支关联，去重 137 步，5 pending、5 observed，全部无分支绑定。仅核现有资料，不操作实例、会话或 XA，所有新增对照均为未执行的文本。

1. 正文与 scope 按原分支列出所有 run、seq、conn、errno 和关键行值。可按连续区间压缩同文件同连接的相同结果，范围不得跨越遗漏步骤，不得吞掉错误或读回。相同步骤跨分支保留。原运行的单步断言不升级分支等级。上下文与原引用分开，禁止拼接不同运行。
2. 注意现场状态。F1/xa-recover2 #35–36 返回 1399，前置 #31–34 同一 c1 已准备另一 XID，不能据此断言 X'0078FF' 非法。F2/xa-supp #8–20 里 c1 与 c2 各持不同 bqual，#19 观察两行，#20 也有 c1 已准备的背景，不能归为独立重复 XID 验证。F1/xa-basic #61–67 两个方向分别为 1400、1399。相同连接不能冒充跨连接。区分重复 START、重复 END、未知 XID、已 PREPARE、ACTIVE 时隐式提交和本地事务。
3. 区分语法可写与实际返回。F1/xa-basic #34–36 的 BEGIN 别名单列。JOIN、RESUME、SUSPEND、SUSPEND FOR MIGRATE 要列状态和具体返回。xa-recover2 #5–23 里失败后仍有普通 END 或 START 的对照。xa-basic #27–32 中 #28 不属于该组引用，失败后不能假定 XA 已开始。xa-states #4–11、14–25 注意 ONE PHASE 在不同阶段及各自后续读回。术语和版本以 8.0.22 为准，后续版本行为不要倒灌。
4. XID 按字节拆分 gtrid、bqual、formatID，区分文本、十六进制、位字面量和 RECOVER 的原始与 CONVERT XID 显示。xa-basic #68–71 为 64/65 字节，xa-xid-forms #20–24 的 bqual 为 64 字节，xa-recover #42 为 65。xa-formatid-max #4–9 的 4294967295 与 xa-recover #41 的负值分开；不得从两点推断全部范围已验证。列出目标分支相关的行值和长度，空集须据原 rows 确认，不能把单纯的 errno=0 当空集。
5. 每个分支正文和 next_check 给可独立解释的单因素 SQL 对照，写清初态、专用连接、标识字节、每步状态、预期和异常分支。仅供后续隔离验证。使用专用空环境及独占新 XID、InnoDB 表和唯一行，不得对不明 XID 操作。DDL 在 XA 外。先记目标返回码、行及同连接即时诊断，再独立按键读回。区分 END、PREPARE、最终决议和行可见性。正常与意外结果按已知状态收尾，未确认状态或归属时停止并报告，禁止批量处置 RECOVER 结果。权限只列前提。不扩写断连、进程或实例级操作。
