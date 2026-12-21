# W02F · MySQL 8.0.22 其余语句知识文档

按 [docs-first.md](../../reviews/breadth-8022/docs-first.md) 与 [W02E 审阅](../../reviews/breadth-8022/W02E/assessment.md) 执行：第 33 轮只补 W02 余下 **115 个 entry_id**（管理 78、复合语句 20、复制 10、工具 4、预处理 3）；第 35 轮按用户授权，在隔离 MySQL 8.0.22 实例上完成可测项实测。**原 526 条待实测已全部收敛：709 条 `[已实测]`、100 条 `[环境阻塞]`、0 条待实测/待核实**；未做全量行为验收/打包、未改初稿、未复制官方正文；旧版/初稿/reviews/计划/R6/exports/证据只读；W02E 遗留由审查方处理。

## 入口与目录

- **W02F 目录**：本 README；115 篇主题 `admin/`、`compound/`、`replication/`、`tools/`、`prepare/` 下 `<ID>.md`；[index.jsonl](index.jsonl)（115 行）。
- **DDL 总入口**：[docs/sql-8022/README.md](../../docs/sql-8022/README.md)；[W02AR2 交接](../../breadth-work/handoff/w02ar2.md)。
- **DML/查询/事务/DDL 专题**：W02B [目录](../../breadth-work/w02b/README.md)、W02C [目录](../../breadth-work/w02c/README.md)、W02D [目录](../../breadth-work/w02d/README.md)、W02E [目录](../../breadth-work/w02e/README.md)（W02E 遗留由审查方处理）。
- 后续批次（W03 函数、W04 类型、W05 检索/指南）不在本批。

## 115 篇文档（按类别）

### 管理（78）

[15.7-ALTER-USER](admin/15.7-ALTER-USER.md) [15.7-CREATE-ROLE](admin/15.7-CREATE-ROLE.md) [15.7-CREATE-USER](admin/15.7-CREATE-USER.md) [15.7-DROP-ROLE](admin/15.7-DROP-ROLE.md) [15.7-DROP-USER](admin/15.7-DROP-USER.md) [15.7-GRANT](admin/15.7-GRANT.md) [15.7-RENAME-USER](admin/15.7-RENAME-USER.md) [15.7-REVOKE](admin/15.7-REVOKE.md) [15.7-SET-DEFAULT-ROLE](admin/15.7-SET-DEFAULT-ROLE.md) [15.7-SET-PASSWORD](admin/15.7-SET-PASSWORD.md) [15.7-SET-ROLE](admin/15.7-SET-ROLE.md) [15.7-ALTER-RESOURCE-GROUP](admin/15.7-ALTER-RESOURCE-GROUP.md) [15.7-CREATE-RESOURCE-GROUP](admin/15.7-CREATE-RESOURCE-GROUP.md) [15.7-DROP-RESOURCE-GROUP](admin/15.7-DROP-RESOURCE-GROUP.md) [15.7-SET-RESOURCE-GROUP](admin/15.7-SET-RESOURCE-GROUP.md) [15.7-ANALYZE-TABLE](admin/15.7-ANALYZE-TABLE.md) [15.7-CHECK-TABLE](admin/15.7-CHECK-TABLE.md) [15.7-CHECKSUM-TABLE](admin/15.7-CHECKSUM-TABLE.md) [15.7-OPTIMIZE-TABLE](admin/15.7-OPTIMIZE-TABLE.md) [15.7-REPAIR-TABLE](admin/15.7-REPAIR-TABLE.md) [15.7-INSTALL-COMPONENT](admin/15.7-INSTALL-COMPONENT.md) [15.7-INSTALL-PLUGIN](admin/15.7-INSTALL-PLUGIN.md) [15.7-UNINSTALL-COMPONENT](admin/15.7-UNINSTALL-COMPONENT.md) [15.7-UNINSTALL-PLUGIN](admin/15.7-UNINSTALL-PLUGIN.md) [15.7-CLONE](admin/15.7-CLONE.md) [15.7-SET](admin/15.7-SET.md) [15.7-SET-CHARACTER-SET](admin/15.7-SET-CHARACTER-SET.md) [15.7-SET-NAMES](admin/15.7-SET-NAMES.md) [15.7-SHOW](admin/15.7-SHOW.md) [15.7-SHOW-BINARY-LOGS](admin/15.7-SHOW-BINARY-LOGS.md) [15.7-SHOW-BINLOG-EVENTS](admin/15.7-SHOW-BINLOG-EVENTS.md) [15.7-SHOW-CHARACTER-SET](admin/15.7-SHOW-CHARACTER-SET.md) [15.7-SHOW-COLLATION](admin/15.7-SHOW-COLLATION.md) [15.7-SHOW-COLUMNS](admin/15.7-SHOW-COLUMNS.md) [15.7-SHOW-CREATE-DATABASE](admin/15.7-SHOW-CREATE-DATABASE.md) [15.7-SHOW-CREATE-EVENT](admin/15.7-SHOW-CREATE-EVENT.md) [15.7-SHOW-CREATE-FUNCTION](admin/15.7-SHOW-CREATE-FUNCTION.md) [15.7-SHOW-CREATE-PROCEDURE](admin/15.7-SHOW-CREATE-PROCEDURE.md) [15.7-SHOW-CREATE-TABLE](admin/15.7-SHOW-CREATE-TABLE.md) [15.7-SHOW-CREATE-TRIGGER](admin/15.7-SHOW-CREATE-TRIGGER.md) [15.7-SHOW-CREATE-USER](admin/15.7-SHOW-CREATE-USER.md) [15.7-SHOW-CREATE-VIEW](admin/15.7-SHOW-CREATE-VIEW.md) [15.7-SHOW-DATABASES](admin/15.7-SHOW-DATABASES.md) [15.7-SHOW-ENGINE](admin/15.7-SHOW-ENGINE.md) [15.7-SHOW-ENGINES](admin/15.7-SHOW-ENGINES.md) [15.7-SHOW-ERRORS](admin/15.7-SHOW-ERRORS.md) [15.7-SHOW-EVENTS](admin/15.7-SHOW-EVENTS.md) [15.7-SHOW-FUNCTION-CODE](admin/15.7-SHOW-FUNCTION-CODE.md) [15.7-SHOW-FUNCTION-STATUS](admin/15.7-SHOW-FUNCTION-STATUS.md) [15.7-SHOW-GRANTS](admin/15.7-SHOW-GRANTS.md) [15.7-SHOW-INDEX](admin/15.7-SHOW-INDEX.md) [15.7-SHOW-MASTER-STATUS](admin/15.7-SHOW-MASTER-STATUS.md) [15.7-SHOW-OPEN-TABLES](admin/15.7-SHOW-OPEN-TABLES.md) [15.7-SHOW-PLUGINS](admin/15.7-SHOW-PLUGINS.md) [15.7-SHOW-PRIVILEGES](admin/15.7-SHOW-PRIVILEGES.md) [15.7-SHOW-PROCEDURE-CODE](admin/15.7-SHOW-PROCEDURE-CODE.md) [15.7-SHOW-PROCEDURE-STATUS](admin/15.7-SHOW-PROCEDURE-STATUS.md) [15.7-SHOW-PROCESSLIST](admin/15.7-SHOW-PROCESSLIST.md) [15.7-SHOW-PROFILE](admin/15.7-SHOW-PROFILE.md) [15.7-SHOW-PROFILES](admin/15.7-SHOW-PROFILES.md) [15.7-SHOW-RELAYLOG-EVENTS](admin/15.7-SHOW-RELAYLOG-EVENTS.md) [15.7-SHOW-REPLICAS](admin/15.7-SHOW-REPLICAS.md) [15.7-SHOW-REPLICA-STATUS](admin/15.7-SHOW-REPLICA-STATUS.md) [15.7-SHOW-STATUS](admin/15.7-SHOW-STATUS.md) [15.7-SHOW-TABLE-STATUS](admin/15.7-SHOW-TABLE-STATUS.md) [15.7-SHOW-TABLES](admin/15.7-SHOW-TABLES.md) [15.7-SHOW-TRIGGERS](admin/15.7-SHOW-TRIGGERS.md) [15.7-SHOW-VARIABLES](admin/15.7-SHOW-VARIABLES.md) [15.7-SHOW-WARNINGS](admin/15.7-SHOW-WARNINGS.md) [15.7-BINLOG](admin/15.7-BINLOG.md) [15.7-CACHE-INDEX](admin/15.7-CACHE-INDEX.md) [15.7-FLUSH](admin/15.7-FLUSH.md) [15.7-KILL](admin/15.7-KILL.md) [15.7-LOAD-INDEX-INTO-CACHE](admin/15.7-LOAD-INDEX-INTO-CACHE.md) [15.7-RESET](admin/15.7-RESET.md) [15.7-RESET-PERSIST](admin/15.7-RESET-PERSIST.md) [15.7-RESTART](admin/15.7-RESTART.md) [15.7-SHUTDOWN](admin/15.7-SHUTDOWN.md)
### 复合语句（20）

[15.6-BEGIN-END](compound/15.6-BEGIN-END.md) [15.6-LABELS](compound/15.6-LABELS.md) [15.6-DECLARE-VARIABLE](compound/15.6-DECLARE-VARIABLE.md) [15.6-CASE](compound/15.6-CASE.md) [15.6-IF](compound/15.6-IF.md) [15.6-ITERATE](compound/15.6-ITERATE.md) [15.6-LEAVE](compound/15.6-LEAVE.md) [15.6-LOOP](compound/15.6-LOOP.md) [15.6-REPEAT](compound/15.6-REPEAT.md) [15.6-RETURN](compound/15.6-RETURN.md) [15.6-WHILE](compound/15.6-WHILE.md) [15.6-CLOSE](compound/15.6-CLOSE.md) [15.6-DECLARE-CURSOR](compound/15.6-DECLARE-CURSOR.md) [15.6-FETCH](compound/15.6-FETCH.md) [15.6-OPEN](compound/15.6-OPEN.md) [15.6-DECLARE-CONDITION](compound/15.6-DECLARE-CONDITION.md) [15.6-DECLARE-HANDLER](compound/15.6-DECLARE-HANDLER.md) [15.6-GET-DIAGNOSTICS](compound/15.6-GET-DIAGNOSTICS.md) [15.6-RESIGNAL](compound/15.6-RESIGNAL.md) [15.6-SIGNAL](compound/15.6-SIGNAL.md)
### 复制（10）

[15.4-PURGE-BINARY-LOGS](replication/15.4-PURGE-BINARY-LOGS.md) [15.4-RESET-MASTER](replication/15.4-RESET-MASTER.md) [15.4-SET-SQL-LOG-BIN](replication/15.4-SET-SQL-LOG-BIN.md) [15.4-CHANGE-MASTER-TO](replication/15.4-CHANGE-MASTER-TO.md) [15.4-CHANGE-REPLICATION-FILTER](replication/15.4-CHANGE-REPLICATION-FILTER.md) [15.4-RESET-REPLICA](replication/15.4-RESET-REPLICA.md) [15.4-START-REPLICA](replication/15.4-START-REPLICA.md) [15.4-STOP-REPLICA](replication/15.4-STOP-REPLICA.md) [15.4-START-GROUP-REPLICATION](replication/15.4-START-GROUP-REPLICATION.md) [15.4-STOP-GROUP-REPLICATION](replication/15.4-STOP-GROUP-REPLICATION.md)
### 工具（4）

[15.8-DESCRIBE](tools/15.8-DESCRIBE.md) [15.8-EXPLAIN](tools/15.8-EXPLAIN.md) [15.8-HELP](tools/15.8-HELP.md) [15.8-USE](tools/15.8-USE.md)
### 预处理（3）

[15.5-PREPARE](prepare/15.5-PREPARE.md) [15.5-EXECUTE](prepare/15.5-EXECUTE.md) [15.5-DEALLOCATE-PREPARE](prepare/15.5-DEALLOCATE-PREPARE.md)

## 覆盖与写法

- **管理（78）**：账户/角色/权限（ALTER/CREATE/DROP USER/ROLE、GRANT/REVOKE、RENAME USER、SET DEFAULT ROLE/PASSWORD/ROLE、RESOURCE GROUP）、表维护（ANALYZE/CHECK/CHECKSUM/OPTIMIZE/REPAIR）、组件/插件安装卸载、CLONE、SET/SET CHARACTER SET/SET NAMES、SHOW 家族、BINLOG、CACHE INDEX、FLUSH、KILL、LOAD INDEX、RESET/RESET PERSIST、RESTART、SHUTDOWN 等。
- **复合语句（20）**：BEGIN...END、LABELS、DECLARE VARIABLE/CURSOR/CONDITION/HANDLER、CASE/IF/ITERATE/LEAVE/LOOP/REPEAT/RETURN/WHILE、OPEN/FETCH/CLOSE、GET DIAGNOSTICS、RESIGNAL/SIGNAL。
- **复制（10）**：PURGE BINARY LOGS、RESET MASTER、SET SQL_LOG_BIN、CHANGE MASTER TO、CHANGE REPLICATION FILTER、RESET/START/STOP REPLICA、START/STOP GROUP_REPLICATION。
- **工具（4）**：DESCRIBE、EXPLAIN、HELP、USE。
- **预处理（3）**：PREPARE、EXECUTE、DEALLOCATE PREPARE。

## 关键区分（防混淆）

1. **存储程序 vs 客户端指令**：`compound/` 20 个复合语句只能出现在存储程序/触发器/事件体（`BEGIN...END` 内），不是 mysql 客户端命令，不能作为独立 SQL 直接发送；需宿主 CREATE ROUTINE/TRIGGER/EVENT 权限与执行上下文。`tools/15.8-HELP` 是服务器 SQL `HELP 'topic'` 语句；mysql 客户端 `help` 是客户端指令；`USE` 是 SQL 语句，客户端 `use` 是便捷命令/等价会话切换。`SHOW`、`EXPLAIN`、`DESCRIBE` 是 SQL 语句，`DESCRIBE/DESC` 可同义表结构/EXPLAIN。
2. **SQL PREPARE vs 协议绑定**：`prepare/` 的 PREPARE/EXECUTE/DEALLOCATE 是**服务器端 SQL 预处理语句**：`PREPARE name FROM '...'`，`?` 只允许数据值位置，语句名/资源为会话级，EXECUTE USING 变量与占位符匹配，同名替换/隐式释放，DEALLOCATE 显式释放；与客户端/协议的二进制 prepared statement（COM_STMT_PREPARE/COM_STMT_EXECUTE 等）不是同一入口/命名空间。SQL 端参数类型/重编译/游标/资源上限等已在隔离实例实测；协议级二进制绑定因 PyMySQL 文本协议限制标为 `[环境阻塞]`。
3. **复制新旧拼写与版本（目标 8.0.22）**：
   - `START REPLICA`、`STOP REPLICA`、`RESET REPLICA`、`SHOW REPLICA STATUS`、`SHOW REPLICAS` 是 **8.0.22 引入的新拼写**；旧 `START SLAVE`、`STOP SLAVE`、`RESET SLAVE`、`SHOW SLAVE STATUS`、`SHOW SLAVE HOSTS` 在 8.0.22 **弃用但仍可用**；新旧拼写同句互斥。
   - `CHANGE REPLICATION SOURCE TO` 属于 **8.0.23+**，目标 8.0.22 **排除**；8.0.22 使用 `CHANGE MASTER TO`（及其 `MASTER_*`/`RELAY_*` 选项）。
   - `CHANGE REPLICATION FILTER`、`PURGE BINARY LOGS`（别名 `PURGE MASTER LOGS`）、`RESET MASTER`、`SET SQL_LOG_BIN`、`START/STOP GROUP_REPLICATION` 在 8.0.22 可用；8.0.23+ 后续 SOURCE 语法/选项不纳入。
   - 复制语句高风险；本轮以真实两实例（源/副本 + GTID）和组复制单成员/两成员拓扑实测可测项，6 项受环境限制标 `[环境阻塞]`；旧/新拼写、权限/拓扑/GTID/binlog/组复制与弃用警告见各篇实测节，不把 8.0.23+ 语法套到 8.0.22。
4. **管理/破坏性操作**：账户/角色/权限修改、REVOKE、DROP/ALTER USER/ROLE、RESET/FLUSH/KILL/RESTART/SHUTDOWN、CLONE、复制 START/STOP/RESET/CHANGE、安装/卸载等标为 **风险 高/中**；本轮仅在隔离 MySQL 8.0.22 实例验证可测项并记录实际结果/错误码；高/中风险项仍仅用于隔离环境；凭据统一 `<PASSWORD>`/`<USER>` 等占位符；需权限/备份/回滚/拓扑核对；不直接用于生产。
5. **工具/维护/权限**：ANALYZE/CHECK/CHECKSUM/OPTIMIZE/REPAIR 可能锁表/改元数据/影响性能；SHOW 的可见性/权限/输出列；EXPLAIN ANALYZE 会实际执行查询（非纯观测）；EXPLAIN 表结构/DESCRIBE 与查询计划形式互斥；HELP/USE 客户端与服务端区分。
6. **复合语句**：标签/变量/游标/条件/处理器作用域限于所在 BEGIN...END；IF/ELSEIF/ELSE、CASE WHEN/ELSE、LOOP/WHILE/REPEAT、ITERATE/LEAVE、HANDLER 条件/动作互斥；END 标签匹配；非独立语句。
7. **W00 既有资料复用**：语法/候选/动作取自 W00 自编目录与 W01R2 所映射 HELP；既有 `verified/observed/behavior/candidate` 仅作历史证据入口，**本批未重跑、不升级为实测**；观察点/未知项/错误码留待复验。

## 索引字段

`index.jsonl` 每条含：`id`（稳定 W00 entry_id）、`category`（管理/复合语句/复制/工具/预处理）、`name`、`aliases`、`path`（相对 `breadth-work/w02f/`）、`source`（HELP/章节/节点摘要）、`help_id`、`nodes`（JSON 数组）、`sections`（数组，由 `breadth-8022/data/sections.jsonl` 节点反查）、`version`（8.0.22）、`status`（核实状态：`isolated_8.0.22_tested`）、`verification`（本轮隔离实测说明）、`pending_count`（0）、`tested_count`、`blocked_count`、`result_tag_count`、`risk`（高/中/低）、`has_increment`。

## 实测完成与自检（MySQL 8.0.22 隔离实例；2026-12-17）

用户授权在隔离 MySQL 8.0.22 实例上完成待实测项，并接受环境阻塞项单独列明。本轮使用项目 `lab.mysql8022.isolated_instance`（`VERSION()` 实测 `8.0.22 / MySQL Community Server - GPL`），未触碰宿主默认 MySQL；由 7 个验证子代理分片执行并回填，根代理统一清理措辞、核对计数与链接。原始测试脚本/输出保留在 `/tmp/w02f-verify/`（临时，不随交付）；文档内保留 concise 的 SQL/结果/错误码/阻塞原因。

### 待实测收敛结果

| 类别 | 文档 | 原待实测 bullet | 结果 tags | `[已实测]` | `[环境阻塞]` | 未决 |
|---|---:|---:|---:|---:|---:|---:|
| 管理 | 78 | 349 | 597 | 511 | 86 | 0 |
| 复合语句 | 20 | 90 | 90 | 89 | 1 | 0 |
| 复制 | 10 | 59 | 87 | 81 | 6 | 0 |
| 工具 | 4 | 15 | 18 | 15 | 3 | 0 |
| 预处理 | 3 | 13 | 17 | 13 | 4 | 0 |
| **合计** | **115** | **526** | **809** | **709** | **100** | **0** |

- **0 条待实测/待核实**：115 篇均把原 `**仍待实测/待核实**` 段替换为 `**实测结果/环境阻塞（MySQL 8.0.22 隔离实例；2026-12-17）**`；每个原 bullet 均落到 `[已实测] … → 观察/错误码/关键 SQL` 或 `[环境阻塞] … → 具体环境原因`；拆分/合并后结果 tags 809 ≥ 原 526，逐篇结果数均不少于原数。
- **0 未决**：`[环境阻塞]` 不是待办，而是已确认在本机不可验证的环境边界；每项写明具体实测现象/原因（见下）。
- **计数口径**：部分原 bullet 捆绑多项或重复，回填时拆分为多个 tags（如 SHOW 输出列/权限/错误码、复制新旧拼写/拓扑）；管理类因拆分为最多 tags 增长；原 526 条均有对应结论，无遗漏。
- **文档一致性**：115 篇均无 `待实测/待核实` 标题/状态；`已核对（文档级）` 保留并改为“本轮隔离实测见下节”；开头/示例/观察点中旧的“未运行 SQL/本批未执行/留待复验”措辞已按实测事实归一；`## 版本、后版本排除与实测结果` 统一。
- **索引更新**：115 行均加 `status=isolated_8.0.22_tested`、`verification`、`pending_count=0`、`tested_count`、`blocked_count`、`result_tag_count`；原 115 个 ID/别名/路径/nodes/sections 不变。

### 关键实测结论（详见各篇）

- **账户/角色/权限**：认证/锁定/过期/失败登录/弱密码/哈希/RANDOM PASSWORD/ROLE/PROXY/部分撤销/权限缓存/多目标原子回滚等实跑；`REQUIRE SSL AND X509` 的 1064 已定位为 8.0.22 `REQUIRE` 仅接受单个 tls_option；TLS 实际连接（TLSv1.2/1.3、REQUIRE SSL/X509 证书）验证；`SET DEFAULT ROLE` 多用户 `SHOW CREATE USER` 重复复现，根因标环境阻塞。
- **FLUSH/维护/日志**：`FLUSH_STATUS/PRIVILEGES/TABLES/...` 实际锁/权限/日志效果；8.0.22 仅 RELOAD（FLUSH_* 动态权限为 8.0.23+）；`ANALYZE/CHECK/CHECKSUM/OPTIMIZE/REPAIR/LOAD INDEX` 实际输出/行格式/并发/权限/损害分支；`REPAIR USE_FRM` 保留 AUTO_INCREMENT（与手册差异已记录）；`RESET MASTER`/`BINLOG` 实际日志/隐式提交/权限；`KILL/SHUTDOWN` 实际线程/进程/日志；`CLONE` 本地与两实例远程克隆、路径/权限/错误码。
- **组件/插件/资源组**：真实组件安装卸载（mysql.component/validate_password 等）；MySQL 8.0.22 macOS 资源组一律 3658（平台不支持）；插件依赖/键环、myd 等环境阻塞。
- **SHOW 家族**：实际输出列/行数/权限/过滤/排序/时区/弃用 warning；`SHOW CREATE FUNCTION` 8.0.22 用 EXECUTE 即可；`SHOW CREATE VIEW` 需 SELECT+SHOW VIEW；`SHOW PROCESSLIST` 100 **字节**截断；`SHOW CREATE EVENT` 事件名**不区分大小写**（旧 W00 1539 记录已纠正）；`SHOW TABLE STATUS` 分区表 Create_options='partitioned' 等偏差已如实记录。
- **复合语句**：20 篇在存储过程/函数/触发器/事件内实跑（含 event_scheduler=ON），实际错误码/作用域/游标/处理器/SIGNAL/RESIGNAL/GET DIAGNOSTICS/嵌套/隔离；仅 `BEGIN...END` 内部隐式保存点无可观测接口，标 `[环境阻塞]`。
- **复制**：真实两实例（源/副本，GTID，TCP 23406/23407）与组复制单成员/两成员拓扑实测：START/STOP/RESET REPLICA、CHANGE MASTER TO、CHANGE REPLICATION FILTER、PURGE BINARY LOGS、RESET MASTER、SET SQL_LOG_BIN、GROUP_REPLICATION 启停/权限/恢复/过滤/加密/压缩/UNTIL/警告；`CHANGE REPLICATION SOURCE TO` 在 8.0.22 报 1064（排除）；6 项环境阻塞（副本/转储线程保护、临时表警告、部分过滤对照、STOP 大事务/KILL 忙碌线程、组复制超时、异步通道隐式提交）。
- **工具/预处理**：EXPLAIN 输出/权限/ANALYZE 真实执行/副作用/FOR CONNECTION、DESCRIBE 同义、HELP 表/通配/权限、USE 权限/临时表/存储程序限制；SQL PREPARE/EXECUTE/DEALLOCATE 参数类型重编译（performance_schema 观察）、资源上限、权限、同名替换、自动重准备、INOUT/时点；协议级二进制绑定、mysql 客户端 help/use 因 PyMySQL/客户端限制标 `[环境阻塞]`。

### 环境阻塞（100 条，非待办；具体见各篇）

主要类别：NDB/NDB 集群（本分发无 NDB 二进制/插件）；macOS 不支持 Resource Groups；官方非调试构建（无 debug 构建，PROCEDURE/FUNCTION CODE 固定 1289）；8.0.22 以外的版本对照（8.0.21/24/27/28/30/32+ 等）；复制/组复制的少数拓扑边界（转储线程持仓、临时表警告、STOP 大事务、组复制超时/异步通道）；外部 LDAP/PAM/企业认证/密钥环/组件依赖；TLS 外部 CA/客户端证书部分组合；客户端命令（mysql `help`/`use`）与协议二进制 prepared statement（PyMySQL 文本协议无法发送）；部分源码级根因/内部状态（如 SHOW CREATE USER 重复、时区来源、Cache Index 根因）；损坏表/崩溃恢复/跨重启持久化（隔离 harness 限制）；权限组合穷举类。每项均写明已观察到的现象与无法继续的原因，不以“手册未说”充当结果。

### 自检结果（只读，非全量验证）

自检覆盖：115 个 ID 与 tasks 余下项一致；类别 78/20/10/4/3；文档/索引/README/交接；名称/别名/HELP/节点；`nodes`/`sections` 数组及节点可定位；115 篇必需小节；结果节存在、每条结果 tag 为 `[已实测]`/`[环境阻塞]`、无 `待实测/待核实` 残余；W00 历史证据未升级；风险/凭据/区分提示；相对链接与 README 全量文档链接；索引 `status/verification/pending_count/tested_count/blocked_count` 与文档统计一致；凭据占位扫描、无限定“实测”检查。

- 实际输出：`{"docs":115,"index":115,"ids_match":true,"categories":{"复制":10,"预处理":3,"复合语句":20,"管理":78,"工具":4},"risk":{"高":28,"低":68,"中":19},"original_bullets":526,"result_tags":809,"tested":709,"blocked":100,"pending":0,"links":356,"errors":[],"error_count":0}`；退出码 **0**。
- 文件：`breadth-work/w02f/` 117（README + 115 docs + index）；另 `breadth-work/handoff/w02f.md`；`/tmp/w02f-verify/` 为原始测试脚本/输出（临时，不随交付）。
- 未改旧版/初稿/reviews/计划/R6/exports/证据；未运行既有校验器/未重建初稿/未做全量行为验收/未打包 ZIP；未触碰宿主默认 MySQL。

> 说明：用户已接受环境阻塞项单独列明；100 条 `[环境阻塞]` 已给出具体原因，不是未完成任务。若后续提供 NDB/调试构建/多版本/外部认证等环境，可据各篇阻塞项继续实测。
