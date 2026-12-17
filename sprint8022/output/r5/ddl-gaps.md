# R5 DDL 无 behavior 条目收口报告

范围：R4 复核后仍无 behavior 的 11 个 DDL 条目（15.1-*）。本报告只整理现有 work/证据与 8.0.22 用法，不新增执行、不新增证据、不修改其他文件。

口径：`behavior_status` 均以 R4 `focus.json` 的 `no_behavior` 与 `output/r4/coverage-gaps.tsv` 为准；work 文件内分支虽可能标 `observed`/`verified`，但当前未形成 behavior 结论。证据路径相对 `sprint8022` 根目录；focus 引用 `../reviews/deepseek-loop/R4-43bca79e4a29/focus.json`。章节目录、手册链接和分支候选均不是测试结果。

结论速览：8 项已有本语句的直接安全执行/拒绝或语法证据（ALTER INSTANCE、ALTER TABLESPACE、CREATE SERVER、CREATE TABLESPACE、DROP FUNCTION (LOADABLE)、DROP SERVER、DROP SPATIAL REFERENCE SYSTEM、DROP TABLESPACE）；DROP LOGFILE GROUP 仅有本语句的引擎门/缺 ENGINE 拒绝（1286/3658）；ALTER LOGFILE GROUP 与 ALTER SERVER 为本语句纯文档候选（ALTER LOGFILE GROUP 仅有相邻 CREATE/DROP LOGFILE GROUP 引擎门拒绝可参考）。

## 条目明细

### 15.1-ALTER-INSTANCE ALTER INSTANCE

- **ID / 名称**：15.1-ALTER-INSTANCE / ALTER INSTANCE
- **8.0.22 用法（语法骨架）**：ALTER INSTANCE {ENABLE | DISABLE} INNODB REDO_LOG | ROTATE INNODB MASTER KEY | ROTATE BINLOG MASTER KEY | RELOAD TLS [FOR CHANNEL {mysql_main | mysql_admin}] [NO ROLLBACK ON ERROR]。RELOAD KEYRING 自 8.0.24 起，不列入 8.0.22；RELOAD TLS 与 NO ROLLBACK ON ERROR 的引入版本手册未标注，按 8.0.22 实测：裸 RELOAD TLS 可成功。
- **主要变化方向**：动作=ENABLE/DISABLE INNODB REDO_LOG、ROTATE INNODB MASTER KEY、ROTATE BINLOG MASTER KEY、RELOAD TLS（含 FOR CHANNEL 与 NO ROLLBACK ON ERROR）；依赖=keyring、binlog_encryption=ON、TLS 证书、对应权限；并发=与 DML/CREATE TABLE ... ENCRYPTION 并发、独占备份锁；复制=是否写 binlog/在副本执行。
- **前置条件**：按动作区分：ROTATE INNODB MASTER KEY 需已安装并初始化的 keyring、ENCRYPTION_KEY_ADMIN 或 SUPER；ROTATE BINLOG MASTER KEY 需 binlog_encryption=ON、keyring、BINLOG_ENCRYPTION_ADMIN 或 SUPER；RELOAD TLS 需 CONNECTION_ADMIN 与 TLS 配置；ENABLE/DISABLE INNODB REDO_LOG 自 8.0.21 可用、需独占备份锁且仅宜用于向新实例灌数据。
- **已有安全证据支撑的边界（实际结果/错误码）**：C2 seq 39 RELOAD KEYRING→1064 语法错误（8.0.22 版本拒绝）；seq 40 RELOAD TLS→0（默认配置，未证上下文/证书重载）；seq 41 ROTATE INNODB MASTER KEY 无 keyring→3185；seq 47/48 DISABLE/ENABLE INNODB REDO_LOG→均 0（未读 Innodb_redo_log_enabled，未做崩溃恢复）。ROTATE BINLOG MASTER KEY、FOR CHANNEL、NO ROLLBACK ON ERROR、权限分支未测。
- **未测原因 / 环境限制**：隔离实例无 keyring、无 binlog_encryption、无 TLS 证书/连接验证；关闭 redo 后强制停机/崩溃恢复有数据损坏风险，按约定不执行；全程 root（localhost）未测非特权权限；未读 redo 状态变量；未验证 binlog 写入与复制效果。
- **证据路径 / 步骤**：work/evidence/C2/alter-table-instance-gates.json seq 39,40,41,47,48；分支来源 work/15.1-ALTER-INSTANCE.json；R4 output/r4/coverage-gaps.tsv；focus.json no_behavior。
- **behavior 状态**：无 behavior（focus.json no_behavior；现有证据为局部 observed，未形成行为结论）

### 15.1-ALTER-LOGFILE-GROUP ALTER LOGFILE GROUP

- **ID / 名称**：15.1-ALTER-LOGFILE-GROUP / ALTER LOGFILE GROUP
- **8.0.22 用法（语法骨架）**：ALTER LOGFILE GROUP logfile_group ADD UNDOFILE 'file_name' [INITIAL_SIZE [=] size] [WAIT] ENGINE [=] engine_name。ENGINE 必填且仅接受 NDB/NDBCLUSTER；一条语句仅一个 ADD UNDOFILE，当前无 DROP UNDOFILE；仅 NDB Cluster Disk Data。
- **主要变化方向**：INITIAL_SIZE=省略（默认 128MB）/32M/1G/1048576/4294967296 及 1048575 边界；ENGINE=NDBCLUSTER/NDB/InnoDB/省略；子句=单个 ADD UNDOFILE/带 WAIT/两个 ADD UNDOFILE/省略 ADD UNDOFILE；对象=已存在日志文件组/不存在/同名 Disk Data 对象；变更后=FILES 每数据节点一行、部分节点失败。
- **前置条件**：NDB Cluster Disk Data 环境；日志文件组已由 CREATE LOGFILE GROUP 创建；执行者有相应权限；UNDO 文件名在 Disk Data 对象共享命名空间内唯一；INITIAL_SIZE 最小 1048576（1MB）、默认 134217728（128MB）、32 位系统上限 4294967296（4GB）。
- **已有安全证据支撑的边界（实际结果/错误码）**：本语句无执行证据。相邻且非本条结果的安全拒绝只见 CREATE/DROP LOGFILE GROUP：CREATE LOGFILE GROUP ... 省略 ENGINE（默认 InnoDB）或 ENGINE=InnoDB→3658（伴 1178）；ENGINE=NDB/NDBCLUSTER→1286；两个 ADD UNDOFILE→1064；缺少 ADD UNDOFILE→1064（B/create-logfile-group.json seq 4,9,10,11,12）。
- **未测原因 / 环境限制**：隔离实例无 NDB/NDBCLUSTER 存储引擎，无法创建或定位日志文件组；未验证 FILES 每数据节点行、INITIAL_SIZE 边界、WAIT、命名冲突、依赖顺序与具体错误码；需真实 NDB Cluster。
- **证据路径 / 步骤**：仅文档候选：work/15.1-ALTER-LOGFILE-GROUP.json（手册 15.1.6/15.1.16/25.6.11/28.3.15）；本语句无执行步骤；相邻 CREATE/DROP 引擎门证据 work/evidence/B/create-logfile-group.json seq 4,7,8,9,10,11,12（非 ALTER 结果）；R4 output/r4/coverage-gaps.tsv。
- **behavior 状态**：无 behavior（focus.json no_behavior；纯文档候选，仅有相邻语句的引擎门拒绝证据）

### 15.1-ALTER-SERVER ALTER SERVER

- **ID / 名称**：15.1-ALTER-SERVER / ALTER SERVER
- **8.0.22 用法（语法骨架）**：ALTER SERVER server_name OPTIONS (option [, option] ...)；option 取自 {HOST | DATABASE | USER | PASSWORD | SOCKET | OWNER} 'string' 与 PORT n。更新 mysql.servers 对应行；需要 SUPER；隐式提交；不写 binlog；不属于原子 DDL。
- **主要变化方向**：OPTIONS 键=HOST/DATABASE/USER/PASSWORD/SOCKET/OWNER/PORT 及多键；合并=只改指定键且其余保留（文档候选）、重复键、未知键、键名大小写；对象=存在/不存在/大小写不同/超 64 字符/带引号；端口=0..9999、10000、-1、字符串；事务=显式事务内隐式提交、不写 binlog；依赖=FEDERATED 表连接行为。
- **前置条件**：目标 server 已由 CREATE SERVER 创建于 mysql.servers；执行者有 SUPER；只改本地元数据、不建立远端连接；语句造成隐式提交且不写 binlog；不属于原子 DDL；字符选项值最长 64 字符，PORT 手册范围 0..9999。
- **已有安全证据支撑的边界（实际结果/错误码）**：无本语句执行证据（现有证据全量扫描 ALTER SERVER 零命中）。OPTIONS 只更新指定键、其余键保留、重复键/未知键、不存在 server_name 的错误码、隐式提交与 binlog 均仅为文档候选；相邻 CREATE SERVER 证据只证明 mysql.servers 列写入与长度/重名等行为，不能代替 ALTER SERVER 结果。
- **未测原因 / 环境限制**：按 R4 任务分工仅做文档整理，未在隔离实例执行；FEDERATED 远端连接依赖外部环境；权限分支、超长名称、大小写、带引号名称、错误码、隐式提交与二进制日志均未测。
- **证据路径 / 步骤**：仅文档候选：work/15.1-ALTER-SERVER.json（手册 15.1.8/15.1.18/15.3.3/15.1.1）；无执行步骤；相邻 CREATE SERVER 证据 work/evidence/B/create-server.json 与 work/evidence/B2/admin-objects.json 不构成本条结果；R4 output/r4/coverage-gaps.tsv。
- **behavior 状态**：无 behavior（focus.json no_behavior；纯文档候选，无执行证据）

### 15.1-ALTER-TABLESPACE ALTER TABLESPACE

- **ID / 名称**：15.1-ALTER-TABLESPACE / ALTER TABLESPACE
- **8.0.22 用法（语法骨架）**：ALTER [UNDO] TABLESPACE tablespace_name {RENAME TO new_name | ENCRYPTION [=] {'Y'|'N'} | ADD DATAFILE 'file_name' [INITIAL_SIZE [=] size] [WAIT] | DROP DATAFILE 'file_name' | SET {ACTIVE|INACTIVE} | ENGINE [=] engine_name（已弃用） | ENGINE_ATTRIBUTE [=] 'string'}。ADD/DROP DATAFILE 仅 NDB，SET ACTIVE/INACTIVE 需 UNDO。AUTOEXTEND_SIZE 按手册 8.0.23 才引入，不列入 8.0.22 正向骨架；8.0.22 实测语句未报语法错误而是 3185（无 keyring），语义未证。
- **主要变化方向**：子句=RENAME TO、ENCRYPTION、UNDO SET ACTIVE/INACTIVE、NDB ADD/DROP DATAFILE、ENGINE_ATTRIBUTE、ENGINE；对象=InnoDB 通用/UNDO/mysql 系统/NDB；依赖=keyring、表空间内有表、权限、LOCK TABLES/FLUSH TABLES WITH READ LOCK；并发=排他元数据锁阻塞 DDL；版本=AUTOEXTEND_SIZE（手册 8.0.23，8.0.22 仅见 3185）。
- **前置条件**：按子句区分：RENAME 需表空间存在、CREATE TABLESPACE 权限，且不能与 LOCK TABLES 或 FLUSH TABLES WITH READ LOCK 同时生效；ENCRYPTION 需 keyring、table_encryption_privilege_check 打开时的 TABLE_ENCRYPTION_ADMIN、表空间内表的库默认加密一致；SET ACTIVE/INACTIVE 需 UNDO；ADD/DROP DATAFILE 仅 NDB Cluster；ENGINE 须与数据字典一致；ENGINE_ATTRIBUTE 须合法 JSON 或空串。
- **已有安全证据支撑的边界（实际结果/错误码）**：C2 seq 42 创建通用表空间 ts1；seq 44 RENAME TO ts2→0（空表空间，未验证表归属）；seq 46 DROP TABLESPACE ts2→0；seq 45 实际执行 ALTER TABLESPACE ts2 ENCRYPTION='N' 无 keyring→3185（伴 1533/1030），work B3 分支动作写 'Y' 但引用步骤为 'N'，'Y' 与 keyring 语义未测；seq 43 AUTOEXTEND_SIZE=4M 无 keyring→3185（伴 1533/1030）而非 1064，按手册仍属 8.0.23 功能，8.0.22 语义未证。UNDO SET、NDB ADD/DROP DATAFILE、ENGINE_ATTRIBUTE、带表改名、并发/锁与权限均未测。
- **未测原因 / 环境限制**：隔离实例无 keyring；无 NDB 引擎；undo SET ACTIVE/INACTIVE 与 purge 依赖实例 undo 配置且涉及系统对象；未验证带表通用表空间改名后的表归属；未测并发 DDL/MDL、LOCK TABLES/FTWRL；全程 root 未测权限；AUTOEXTEND_SIZE 版本语义不清且需 keyring 实例复核。
- **证据路径 / 步骤**：work/evidence/C2/alter-table-instance-gates.json seq 42,43,44,45,46；分支来源 work/15.1-ALTER-TABLESPACE.json；R4 output/r4/coverage-gaps.tsv；focus.json no_behavior。
- **behavior 状态**：无 behavior（focus.json no_behavior；已有局部 observed 证据；AUTOEXTEND_SIZE 不作 8.0.22 正例）

### 15.1-CREATE-SERVER CREATE SERVER

- **ID / 名称**：15.1-CREATE-SERVER / CREATE SERVER
- **8.0.22 用法（语法骨架）**：CREATE SERVER server_name FOREIGN DATA WRAPPER wrapper_name OPTIONS (option [, option] ...)；option={HOST | DATABASE | USER | PASSWORD | SOCKET | OWNER} 'string' | PORT n。FOREIGN DATA WRAPPER 与 OPTIONS 必需；服务器名全局、不区分大小写、最长 64 字符；字符串选项超长静默截断；只写 mysql.servers 元数据；需 SUPER；隐式提交；不写 binlog；非原子 DDL。
- **主要变化方向**：属性=HOST/DATABASE/USER/PASSWORD/SOCKET/OWNER/PORT 及省略/默认空串/空值；长度=64/65 字符静默截断；名字=重名、大小写、带引号、65 字符；包装器=mysql/带引号/其它/缺失；选项=重复键（后值覆盖）、未知键、PORT 10000/-1/字符串；事务=活动事务中隐式提交；生命周期=CREATE→DROP SERVER。
- **前置条件**：执行者有 SUPER；FOREIGN DATA WRAPPER 与 OPTIONS 必需；服务器名不区分大小写且全局唯一；选项用占位符、不触发任何外部连接；FEDERATED 表实际使用需引擎支持（本实例 SUPPORT=NO）。
- **已有安全证据支撑的边界（实际结果/错误码）**：B/create-server.json：seq 4-15 基本创建与列写入（省略属性为空串/Port=0、SOCKET 落 Socket、OWNER 落 Owner、PASSWORD 明文）；seq 16/17 重名与大小写同名→1476；seq 18-21 服务器名与 USER 65 字符静默截断为 64；seq 23/24 PORT -1 与字符串→1064，seq 22 PORT 10000 被接受并写入 10000；seq 25 缺 OPTIONS、seq 26 缺 FOREIGN DATA WRAPPER、seq 28 未知选项→1064；seq 27 非 mysql wrapper 被接受；seq 29 省略 HOST 可用；seq 32 FEDERATED SUPPORT=NO；seq 33-35 DROP SERVER 成功与再次删除→1477。B2 seq 3-16：默认空串/0、带引号 name/wrapper 可建、重复 HOST 后值覆盖、全空值可建、事务内 INSERT 后 CREATE SERVER 再 ROLLBACK 行仍在（隐式提交）。
- **未测原因 / 环境限制**：FEDERATED 表与跨实例连接未测（引擎 SUPPORT=NO 且属外部环境）；log_bin=1 下不写 binlog 未验证；OWNER 对连接归属无效果仅据手册；截断后与已有同名服务器冲突未测；ALTER SERVER 未测；全程 root 未测权限分支。
- **证据路径 / 步骤**：work/evidence/B/create-server.json seq 4-36；work/evidence/B2/admin-objects.json seq 3-16；分支来源 work/15.1-CREATE-SERVER.json；R4 output/r4/coverage-gaps.tsv；focus.json no_behavior。
- **behavior 状态**：无 behavior（focus.json no_behavior；已有局部 observed 证据；FEDERATED 使用仍为候选）

### 15.1-CREATE-TABLESPACE CREATE TABLESPACE

- **ID / 名称**：15.1-CREATE-TABLESPACE / CREATE TABLESPACE
- **8.0.22 用法（语法骨架）**：CREATE [UNDO] TABLESPACE tablespace_name [ADD DATAFILE 'file_name'] [FILE_BLOCK_SIZE = value] [ENCRYPTION [=] {'Y'|'N'}] [USE LOGFILE GROUP logfile_group] [EXTENT_SIZE [=] n] [INITIAL_SIZE [=] n] [MAX_SIZE [=] n] [NODEGROUP [=] id] [WAIT] [COMMENT [=] 'string'] [ENGINE [=] engine_name] [ENGINE_ATTRIBUTE [=] 'string']。AUTOEXTEND_SIZE 按手册 8.0.23 才生效，不列入 8.0.22 正向骨架；8.0.22 实测语句可被接受并建成表空间，但 INNODB_TABLESPACES 无该列（1054）。InnoDB 文件名须 .ibd，UNDO 需 ADD DATAFILE；NDB 专用选项在 8.0.22 语法中存在。
- **主要变化方向**：类型=InnoDB 通用/UNDO/NDB；文件=省略（隐式 UUID）/显式 .ibd/无扩展名/外部路径；选项=FILE_BLOCK_SIZE、ENCRYPTION、ENGINE、ENGINE_ATTRIBUTE、AUTOEXTEND_SIZE（版本边界）、NDB 专用选项；命名=重名/含斜杠字符串/innodb_ 前缀/64/65 字符/带引号；生命周期=创建/建表放入/非空删除/删除空/删除不存在。
- **前置条件**：MySQL 8.0.22 标准版 InnoDB；文件在实例数据目录或 innodb_directories 内；ENCRYPTION 需 keyring；InnoDB 仅支持单数据文件且文件名须带 .ibd；UNDO 需 ADD DATAFILE；表空间名不能含 / 或以 innodb_ 开头、最长 64；NDB 分支需 NDB 引擎与已存在日志文件组。
- **已有安全证据支撑的边界（实际结果/错误码）**：B/create-tablespace.json：seq 5-7 省略 ADD DATAFILE 建 General 表空间并隐式生成 UUID .ibd；seq 8-9 显式文件可建；seq 10 无 .ibd 扩展名→3121；seq 11-12 FILE_BLOCK_SIZE=8192→ROW_FORMAT=Compressed、FILE_SIZE=57344，seq 13 查 FILE_BLOCK_SIZE 列→1054；seq 14 ENCRYPTION='N' 可建，seq 15 'Y'→3185；seq 16 ENGINE=InnoDB 可建，seq 17 ENGINE=NDB→1286；seq 18-20 AUTOEXTEND_SIZE=4M 被接受但无该元数据列→1054；seq 21 合法 JSON 可建，seq 22 非法 JSON→3980；seq 23-25 UNDO 带数据文件可建且 SPACE_TYPE=Undo，省略 ADD DATAFILE→1064；seq 26 重名→1813；seq 27 引号字符串 'ts/slash'→1064；seq 28 innodb_ 前缀→3119；seq 29 64 字符可建、seq 30 65 字符→1059；seq 31-32 NDB 专用选项在 InnoDB 被接受并建成；seq 33 SHOW CREATE TABLESPACE→1064；seq 34-37 建表放入并写入；seq 38 非空删除→3120；seq 39-42 删表后删除成功、再删→3510。B2 seq 22-25 反引号名 ts_quoted 与裸名 ts_q2 均可建。NDB 未测。
- **未测原因 / 环境限制**：隔离实例无 NDB 引擎；未指定外部路径、未验证 innodb_directories；无 keyring 未测加密表空间；UNDO 实际使用与回收未验证；未验证存储层 I/O 与文件残留；未测临时通用表空间；特殊字符表空间名后续引用未测；AUTOEXTEND_SIZE 在 8.0.22 的真实语义不可观察；全程 root 未测权限。
- **证据路径 / 步骤**：work/evidence/B/create-tablespace.json seq 4-44；work/evidence/B2/admin-objects.json seq 22-25；分支来源 work/15.1-CREATE-TABLESPACE.json；R4 output/r4/coverage-gaps.tsv；focus.json no_behavior。
- **behavior 状态**：无 behavior（focus.json no_behavior；已有局部 observed 证据）

### 15.1-DROP-FUNCTION-LOADABLE DROP FUNCTION (LOADABLE)

- **ID / 名称**：15.1-DROP-FUNCTION-LOADABLE / DROP FUNCTION (LOADABLE)
- **8.0.22 用法（语法骨架）**：DROP FUNCTION [IF EXISTS] function_name（可加载函数形式，不带库名限定；解析时先按存储函数查找，找不到再按可加载函数处理）。删除 mysql.func 注册行并从 performance_schema.user_defined_functions 移除；需要 mysql 系统库 DELETE 权限；组件/插件自动安装的函数不能由此删除。
- **主要变化方向**：来源=mysql.func 注册/组件或插件自带/同名存储函数/未注册；保护=IF EXISTS；名称=不带库名/带库名；闭环=CREATE FUNCTION ... SONAME 后 DROP、重启后不再加载；权限=mysql 库 DELETE 权限不足。
- **前置条件**：真实可加载函数需已用 CREATE FUNCTION ... SONAME 注册到 mysql.func 且共享库存在；执行者有 mysql 系统库 DELETE 权限；可加载函数名不带库名；组件/插件自动安装函数只能随组件卸载删除。
- **已有安全证据支撑的边界（实际结果/错误码）**：C/drop-event-routines.json seq 40 DROP FUNCTION nosuch_udf→1305『FUNCTION d.nosuch_udf does not exist』；seq 41 IF EXISTS→0 并产生 Note 1305；seq 42 SHOW WARNINGS 同为 Note 1305；seq 43 mysql.func 0 行；seq 44 performance_schema.user_defined_functions 5 行（组件自带函数存在）。C2/ddl-object-gaps.json seq 81 DROP FUNCTION d.nosuch→1305、seq 82 IF EXISTS→0 且 Note 1305（带库名）。
- **未测原因 / 环境限制**：隔离实例无可用 UDF 共享库，无法执行 CREATE FUNCTION ... SONAME 注册后删除的闭环；未对组件自带函数执行 DROP（避免破坏组件）；未测 mysql 库 DELETE 权限不足（全程 root）；未测删除后重启不再加载；未测与存储函数同名时的解析差异；未验证真实 mysql.func 行删除。
- **证据路径 / 步骤**：work/evidence/C/drop-event-routines.json seq 40-44；work/evidence/C2/ddl-object-gaps.json seq 81-82；分支来源 work/15.1-DROP-FUNCTION-LOADABLE.json；R4 output/r4/coverage-gaps.tsv；focus.json no_behavior。
- **behavior 状态**：无 behavior（focus.json no_behavior；仅未注册名与 IF EXISTS 的局部验证）

### 15.1-DROP-LOGFILE-GROUP DROP LOGFILE GROUP

- **ID / 名称**：15.1-DROP-LOGFILE-GROUP / DROP LOGFILE GROUP
- **8.0.22 用法（语法骨架）**：DROP LOGFILE GROUP logfile_group ENGINE [=] engine_name。ENGINE 必填且仅接受 NDB/NDBCLUSTER；仅用于 NDB Cluster Disk Data；删除前必须先删除所有使用该日志文件组的表空间。
- **主要变化方向**：依赖=无表空间使用/仍有表空间使用/表空间已删但文件残留；目标=存在/不存在/含多个 UNDO 文件；ENGINE=NDBCLUSTER/NDB/省略/InnoDB/大小写混写；生命周期=先 ALTER 添加多个 UNDO 文件再删除、CREATE→DROP 顺序。
- **前置条件**：NDB Cluster Disk Data 环境；日志文件组已用 CREATE LOGFILE GROUP 创建；删除前必须已删除所有依赖它的表空间；ENGINE 子句必填且仅 NDB/NDBCLUSTER。
- **已有安全证据支撑的边界（实际结果/错误码）**：本语句仅见安全拒绝：B/create-logfile-group.json seq 7 DROP LOGFILE GROUP lg1 ENGINE = NDB→1286『Unknown storage engine 'NDB'』；seq 8 DROP LOGFILE GROUP lg1（缺 ENGINE）→3658『Feature LOGFILE GROUP is unsupported (by InnoDB).』并伴 1178。未执行成功删除、不存在组、仍有依赖表空间时拒绝、ENGINE=InnoDB 直接写法或 FILES 清理。
- **未测原因 / 环境限制**：隔离实例无 NDB 引擎，无法创建日志文件组与依赖表空间；未验证删除顺序、依赖错误码、多节点部分失败、组内多个 UNDO 文件随组删除及 FILES 记录清理。
- **证据路径 / 步骤**：直接拒绝证据 work/evidence/B/create-logfile-group.json seq 7,8（另 seq 4,9-14 为 CREATE 的引擎门）；分支来源 work/15.1-DROP-LOGFILE-GROUP.json（三条分支均 candidate）；R4 output/r4/coverage-gaps.tsv；focus.json no_behavior。
- **behavior 状态**：无 behavior（focus.json no_behavior；仅有 1286/3658 拒绝，成功删除语义仍为文档候选）

### 15.1-DROP-SERVER DROP SERVER

- **ID / 名称**：15.1-DROP-SERVER / DROP SERVER
- **8.0.22 用法（语法骨架）**：DROP SERVER [IF EXISTS] server_name。删除 mysql.servers 中对应行；需要 SUPER；造成隐式提交；不写 binlog；不属于原子 DDL；按手册删除 server 定义不影响已创建的 FEDERATED 表。
- **主要变化方向**：存在性=存在/不存在/IF EXISTS/大小写不同/超 64 字符；依赖=未被引用/被 FEDERATED 表引用；事务=显式事务内隐式提交、不写 binlog/副本；生命周期=删除后同名重建、连续两次删除。
- **前置条件**：目标 server 定义已存在；执行者有 SUPER；只操作本地 mysql.servers 元数据、不建立远端连接；隐式提交且不写 binlog；非原子 DDL。
- **已有安全证据支撑的边界（实际结果/错误码）**：现有证据直接覆盖基本删除：B/create-server.json seq 33 DROP SERVER s_min→0；seq 34 mysql.servers 中 s_min 行数 0；seq 35 再次 DROP SERVER s_min→1477『The foreign server name you are trying to reference does not exist. Data source error: s_min』；seq 36 服务器总数 10。IF EXISTS 告警级别、超长/大小写名称、权限分支、隐式提交与 binlog、FEDERATED 表依赖均未测。
- **未测原因 / 环境限制**：按 R4 分工未对 DROP SERVER 单独展开；FEDERATED 表依赖行为需可用外部引擎（本实例 SUPPORT=NO）与外部环境；实例 log_bin=0 未验证不写 binlog；全程 root 未测非 SUPER 权限；未测 IF EXISTS 告警级别。
- **证据路径 / 步骤**：直接执行证据 work/evidence/B/create-server.json seq 33-36（work/15.1-DROP-SERVER.json 本身未引用，分支仍标 candidate）；R4 output/r4/coverage-gaps.tsv；focus.json no_behavior。
- **behavior 状态**：无 behavior（focus.json no_behavior；已有基本删除与 1477 的局部 observed 证据）

### 15.1-DROP-SPATIAL-REFERENCE-SYSTEM DROP SPATIAL REFERENCE SYSTEM

- **ID / 名称**：15.1-DROP-SPATIAL-REFERENCE-SYSTEM / DROP SPATIAL REFERENCE SYSTEM
- **8.0.22 用法（语法骨架）**：DROP SPATIAL REFERENCE SYSTEM [IF EXISTS] srid；srid 为 32 位无符号整数。从数据字典删除 SRS 定义；需要 SUPER；SRID 不存在报错，IF EXISTS 时改为 Warning 3519；被列引用时报错；SRID 0 不可删除；保留区间删除带告警。
- **主要变化方向**：依赖=无列引用/有列引用/删列后/改列 SRID；目标=自定义/系统/保留区间/不存在；取值=普通整数/4294967295/4294967296/-1/字符串/缺参数；保护=IF EXISTS；元数据=ST_SPATIAL_REFERENCE_SYSTEMS 与 ST_GEOMETRY_COLUMNS 查询。
- **前置条件**：目标 SRS 存在且未被任何几何列引用；执行者有 SUPER；SRID 为 32 位无符号整数；SRID 0 不可删除；IF EXISTS 不能绕过列依赖 3716；被引用时需先删除依赖列或改列 SRID（后者未测）。
- **已有安全证据支撑的边界（实际结果/错误码）**：C/drop-spatial-reference-system.json：seq 5/7 不存在→3548；seq 8 IF EXISTS→0 且 Warning 3519（seq 9 SHOW WARNINGS 确认）；seq 10/11 SRID 0→3714（含 IF EXISTS）；seq 12 删除系统 SRS 4326→0 且 Warning 3715（EPSG 保留区间）；seq 23 -1→1064；seq 24 4294967296→1690；seq 25 4294967295→3548；seq 27 2000000000→3548；seq 31 字符串→1064；seq 32 缺参数→1064。C/drop-srs-column-dependency.json seq 7/8 被列引用 SRID 4120→3716（IF EXISTS 同样报错）、seq 13 删列后删除成功且 Warning 3715，seq 14 SRS 计数 0。C/drop-srs-custom.json seq 3 自定义 SRS 创建成功、seq 7/8 被引用→3716、seq 11 删列后→0、seq 13 同 SRID 重建成功、seq 14 重复创建→3712、seq 15 再删→0。
- **未测原因 / 环境限制**：未测非 SUPER 权限分支（全程 root）；未测修改列 SRID 后再删除（只测删列后）；系统 SRS 删除仅在一次性隔离实例进行，属破坏性操作不应在非隔离环境复现；简化 WKT 多次报 3517，CREATE SRS 的完整 DEFINITION 语法细节未系统覆盖；部分元数据列清单来自未保存为 run 的 SHOW COLUMNS。
- **证据路径 / 步骤**：work/evidence/C/drop-spatial-reference-system.json seq 5-32；work/evidence/C/drop-srs-column-dependency.json seq 3-18；work/evidence/C/drop-srs-custom.json seq 3-16；分支来源 work/15.1-DROP-SPATIAL-REFERENCE-SYSTEM.json；R4 output/r4/coverage-gaps.tsv；focus.json no_behavior。
- **behavior 状态**：无 behavior（focus.json no_behavior；已有局部 observed/verified 证据，但未形成行为结论）

### 15.1-DROP-TABLESPACE DROP TABLESPACE

- **ID / 名称**：15.1-DROP-TABLESPACE / DROP TABLESPACE
- **8.0.22 用法（语法骨架）**：DROP [UNDO] TABLESPACE tablespace_name [ENGINE [=] engine_name]。表空间名区分大小写；ENGINE 已弃用，省略时取默认引擎，指定时须与数据字典一致；InnoDB 通用表空间须为空；UNDO 表空间须用 DROP UNDO TABLESPACE 且须已清空；一条语句只能删一个表空间；NDB 表空间须先 DROP DATAFILE。
- **主要变化方向**：空间类型=InnoDB 通用/UNDO/NDB/系统；依赖=空/有表/未清空 undo/DROP DATABASE 后残留；ENGINE 子句=省略/InnoDB/等号两侧空格/NDB/MyISAM；名称=一致/大小写不同/不存在/保留名/默认 undo 名；语法=一次删多个表空间。
- **前置条件**：目标表空间存在；InnoDB 通用表空间须为空（先删其中表）；UNDO 表空间必须使用 DROP UNDO TABLESPACE 且须已清空；ENGINE 须与数据字典一致；表空间名区分大小写；一条语句仅一个表空间；NDB 需先移除数据文件。
- **已有安全证据支撑的边界（实际结果/错误码）**：S2/drop-tablespace.json：seq 3/5/7 非空删除→3120 且表数据保留（seq 13 计数 2）；seq 8/9 ENGINE=NDB/MyISAM 与字典不符→3642；seq 10 名称大小写 TS1→3510；seq 11 不存在→3510；seq 12 innodb_system→3119；seq 15 空表空间带 ENGINE=InnoDB→0 且 Warning 1681 弃用；seq 16 元数据消失；seq 22-27 DROP DATABASE 后表空间仍在、随后 DROP→0；seq 28/29/30 不存在的 undo 名→3510；seq 31-32 自建 undo_s2（SPACE_TYPE=Undo）；seq 33 漏 UNDO→3119；seq 34/35 未清空 DROP UNDO→1529 且 warning 3120，失败后仍在（seq 39）；seq 37 ENGINE=InnoDB 带空格→0 且 1681；seq 38 一次删两个→1064。C2 seq 42/44/46 空通用表空间经 RENAME 后 DROP→0。
- **未测原因 / 环境限制**：无 NDB 引擎未测 NDB 删除与 DROP DATAFILE 前置；undo SET INACTIVE 后等待 purge 清空再成功删除的链路未跑通（仅验证未清空被拒）；未测表空间内 truncate/drop 后磁盘空间复用；未测 DROP 时并发 MDL/会话；未测非 root 权限；未验证 DROP DATABASE 后磁盘文件残留大小。
- **证据路径 / 步骤**：work/evidence/S2/drop-tablespace.json seq 3-39；work/evidence/C2/alter-table-instance-gates.json seq 42,44,46；分支来源 work/15.1-DROP-TABLESPACE.json；R4 output/r4/coverage-gaps.tsv；focus.json no_behavior。
- **behavior 状态**：无 behavior（focus.json no_behavior；已有局部 observed/verified 证据，NDB 与 undo purge 未测）

