# D 组调度说明

[64 张场景卡生成器](recovery.py) 只返回设计数据，导入和调用均不连库。H001–H064 各用独立初态。没有目标 Debug 包的执行证据。不要把卡内的调度文字粘进 SQL 客户端批量运行。

**先跑 H001–H008。** 同一点做重建空载、合法写、旧键拒绝、主键拒绝四轮，再将旧键失败、行锁、元数据锁分别叠加到新增唯一键。一个 1062 必须有具体会话、语句、键名和时间，不可从最终返回码倒推发生过内部重复。

|编号|具体风险|需要另备的能力|
|---|---|---|
|H001–H008|写侧重复被传递到 DDL，写会话错误状态污染下一条，等待锁被误判为重复|H007 需可观察行锁，H008 需看到 D 升级 MDL|
|H009–H015|同名索引掩盖数据冲突，DDL 回退后只剩半套结构，句柄复用，旧行缺省值|H014 以同连接 PREPARE / EXECUTE 代替文本发送，H015 需即时加列|
|H016–H025|取消和发布竞态，前一任务的等待或临时对象污染重试|支持定向取消本例 D，以及有界等待和释放|
|H026–H030|未提交回滚、确认丢失、旧请求重放、重准备|H030 在 D 启动前预编译写请求|
|H031–H035|首次检查和重检间移交键，冲突项未清空或误清空|可写的重检点，能区分任务、键和第几次检查|
|H036–H048|容量超限与冲突混淆，热点、残留和日志配置|独占隔离实例，预设低配额副本按需使用|
|H049–H055|主备进度差，前缀键依赖，重试或接管|专用主备，H054–H055 另需人工独占环境|
|H056–H064|重建、回放、切换、提交决定与重启跨阶段|仅人工、独占、可丢弃且有恢复方案的实例|

## 发起前和放行后

D 为改表连接，W1、W2 为写连接，O 观察。每个连接核对本轮库名、连接号和构建版本，使用自动提交，显式事务除外。用主计划的阶段映射和唯一信号，关闭本轮自动重连与语句重试。每条卡先读完 steps，提前完成其中明示的 DDL 前操作。H008 需先设置 D 的元数据锁超时，H014 的 ddl 字段只标示预编译的原始语句。H030 先预编译，再发 D。其余按各卡在指定点执行。

- BUILD、REPLAY 均要证实允许并发写。REPLAY 要在对应增量被消费**之前**停住。若 D 已持排他 MDL，不等写返回，立即放行并记未命中。H023、H063 专门在 FINAL 观察异步排队。
- W1 或 W2 被新键提前拦截、未收到提交确认或修正 UPDATE 影响行数不等于 1 时，停止依赖成功写入的后续步骤，先放开本例屏障再查账。特殊任务写等待也要区分于 D 暂停导致的阻塞。若真实提交集合与前提不符，按实际结果另记分支。
- SPLIT 需要确认第一个批次的键事件、后续可写检查点以及第二批或重检事件。只有 D 暂停或 W1 和 W2 两次提交均不足以证明跨批。H031 在第一次判重前修正，作为 H032、H033 的反向对照。若分支没有可写重检阶段，记录能力缺口。H025、H034、H062 需要额外的阶段证据。
- 单个写请求限 5 秒，采样限 50 次、周期 100 毫秒，观察业务等待最多 30 秒，DDL 限 120 秒。若主计划更严格取较小值。超时、停止信号和控制端异常都停止发新请求，释放本轮所有暂停点，撤销本轮未提交事务，只处理本轮任务。不得全局清除其他会话的调试信号。
- 终态证据用新连接采集。若语句收到预期错误，先在原连接留取 SQLSTATE、键、错误文本和警告，显式事务按卡继续或回滚。若 D 只有异步任务号，另查服务端唯一终态。未决任务禁止再次提交。回滚、重试、完成后分开记录三份快照。H028 和 H029 只在账本中模拟确认丢失，真实服务端确认另留证据。

## 取消与锁追踪

在 D 上先查连接号并保留任务号。O 用以下查询核本轮库的锁，按返回连接号对照本轮四个连接。没有采集权限或检测项时由平台阶段日志取证。H007 阻塞时可并行观察请求与阻塞事务。

```sql
SELECT th.PROCESSLIST_ID, m.OBJECT_NAME, m.LOCK_TYPE, m.LOCK_STATUS
FROM performance_schema.metadata_locks m
JOIN performance_schema.threads th ON th.THREAD_ID=m.OWNER_THREAD_ID
WHERE m.OBJECT_SCHEMA=DATABASE() AND m.OBJECT_NAME='t'
ORDER BY th.PROCESSLIST_ID, m.LOCK_STATUS;

SELECT req.PROCESSLIST_ID AS waiter, blk.PROCESSLIST_ID AS blocker
FROM performance_schema.data_lock_waits w
JOIN performance_schema.threads req ON req.THREAD_ID=w.REQUESTING_THREAD_ID
JOIN performance_schema.threads blk ON blk.THREAD_ID=w.BLOCKING_THREAD_ID
JOIN performance_schema.data_locks l
  ON l.ENGINE=w.ENGINE AND l.ENGINE_LOCK_ID=w.REQUESTING_ENGINE_LOCK_ID
WHERE l.OBJECT_SCHEMA=DATABASE() AND l.OBJECT_NAME='t';
```

确认连接仍在执行本例 DDL 且无复用风险，O 才通过产品的任务取消接口对该任务发一次取消。原生语句级取消可在本轮专用连接上用 `KILL QUERY <本轮D的十进制连接号>`，不允许用连接号猜测任务，不允许批量取消。服务端取消回执与任务终止分开记。若取消请求排在发布之后，按已发布定义验收并标注未命中。若调试点必须先放行才可响应取消，O 先异步提交取消再放开本例屏障，不同步等待相互阻塞的两方。

## 行与索引的独立核验

每格先执行 check_sql，按已提交明细比对完整行与重数。一般初态为 `(1,10,100,'one')`、`(2,20,200,'two')`。3 的载荷为 dup，9 为 marker，除非卡内另写。拒绝写和回滚写不得留下数据。H012 成功后已删除 ua，不再强制该索引。H015 核额外列 gen。H036–H041 比对编号集合与完整载荷。

已发布 ub 后在新会话运行以下探针，保留两个实际访问计划。两个计划没有分别走目标键时，数据可比，物理路径仍未证实。H051 的 100 只属于 3，其他案例以实际提交记录判断拥有者。

```sql
EXPLAIN SELECT id,b,v FROM t FORCE INDEX (ub) WHERE b=100;
EXPLAIN SELECT id,b,v FROM t FORCE INDEX (PRIMARY) WHERE b=100;
SELECT id,b,v FROM t FORCE INDEX (ub) WHERE b=100 ORDER BY id;
SELECT id,b,v FROM t FORCE INDEX (PRIMARY) WHERE b=100 ORDER BY id;
START TRANSACTION;
INSERT INTO t(id,a,b,v) VALUES (7,70,100,'probe');
ROLLBACK;
```

探针 7 在 b=100 仍存在时应被 ub 拒绝，错误后也单独执行 ROLLBACK。仅在 ub、iv 应同时存在的场景，另对 iv 与 PRIMARY 各执行 `EXPLAIN SELECT id,v FROM t FORCE INDEX(iv) WHERE v='one'` 和对应查询，比对完整结果。失败或取消后原 ua 应存在，可用独立事务尝试 `INSERT INTO t(id,a,b,v) VALUES (8,20,800,'probe')` 后回滚。确认临时对象、业务锁和原任务清除后才重试。成功后做一次无冲突写回滚，确认没有持续阻断。

## 限量负载与日志

H036–H041 每批 100 个宽键，最多 16 批、1,600 行、每秒 4 批。先读取 `SELECT @@innodb_online_alter_log_max_size,@@innodb_sort_buffer_size`。比较相同批数的合法写入与暂重修正，记录目标索引日志的实际水位、文件扩展与错误来源。资源充足但未跨限时只记录已测水位。需要验证临界值时使用事先配好低配额的一次性实例，禁止在共享实例动态调低上限或填满磁盘。容量分支可能影响未提交事务，逐批确认 committed、rolled back、unknown。H042–H046 每秒至多 4 次，最多 16 次，分别记冲突通道与正常标记时延。若调试点超时预算不足以完成注入，保持原有上限并记部分完成。H047 的移除索引仅限本例刚刚创建的 ub。H048 仅比较已预配的合法环境，不读取或更换密钥材料。

参考 [MySQL 在线 DDL 空间要求](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-space-requirements.html)、[失败条件](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-failure-conditions.html)和[并发回放限制](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-limitations.html)。上游可能在回放过程中拒绝中间重复，目标产品若承诺按最终态判断，按该承诺验收。

## 主备与手工恢复

H049–H055 只用专用、无过滤、无其他写入的复制环境，先确认目标库参与复制。源端读取 `SELECT @@GLOBAL.gtid_mode,@@SESSION.binlog_format,@@GLOBAL.gtid_executed`。GTID 开启时，在全部本轮提交与任务终态之后保存源端执行集合，副本用绑定参数调用 `SELECT WAIT_FOR_EXECUTED_GTID_SET(?,10)`，参数为该集合。仅返回 0 才进入同一提交边界的读回，返回 1 标记追平超时。未开启 GTID 使用平台等价提交位点。保留副本通道错误、应用工作线程与重试证据，不能只取延迟秒数。H052 首次拒绝与修正重试各留一份独立追平快照。副本读回期间不发业务写。参照 [MySQL GTID 函数](https://dev.mysql.com/doc/refman/8.0/en/gtid-functions.html)。

H054–H064 属于单独人工操作。H054 仅对本例专用副本的指定事务使用一次测试构建支持的可重试返回，缺能力时不做。H055–H064 涉及切换或受控中断，存在服务不可用和未提交数据丢失风险。必须在一次性、可还原、无其他任务的独占副本执行。预先做好快照，确认持久化策略、目标实例、原写端隔离能力、预案和操作人。每格最多一次干预，恢复观察最多 5 分钟，失败即停止，不循环重启。正常关闭、异常中断和业务任务取消的证据不得合并。若中断退出前服务端已越过预期点，另记实际阶段。恢复后先对账，未确认提交不得盲重发。

- 记录最早恢复快照。核原任务标识、已持久化决定、索引定义、锁、可见行及重放进度。受控恢复若按产品契约继续原任务，核重复执行和最终约束。若回退，先验证旧表可用，待终态确认后再修复数据。
- H057、H060 的持续重复只在原任务确认回退后以 `UPDATE t SET b=300 WHERE id=3 AND b=100` 修复，确认恰一行后按原 DDL 新提一次。其他恢复格只在原任务回退且最终数据唯一时重提一次，已成功的 H064 单独做重名对照。保留前后两次快照。
- 最后按本轮归属证明清理专库和辅助表 digit，撤销本例调试点并关闭连接。切换演练按平台预案恢复拓扑，未决问题保留证据后销毁一次性环境，禁止在共享实例手工删数据文件。

## 预检边界

本地固定 MySQL 8.0.22，禁用网络，每条使用独立空库。64 条初态、串行 DDL 与读回 SQL 完成检查。H009、H013、H014、H047 另核预期拒绝及修正后再发。H030 复用预编译句柄，H036 检查一批宽键 SQL，H053 检查前缀键拒绝及移交。未执行产品 Debug 调度、定向取消、异常恢复、限量负载矩阵和主备实验。卡内历史编号为线索或衍生条件，不表示复现上游缺陷。

