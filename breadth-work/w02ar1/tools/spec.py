"""W02A authored, self-written DDL spec for MySQL 8.0.22. No manual/HELP body copied; docs only."""
TARGET='8.0.22'; BASE='manual 8.0 series through 8.0.46; target 8.0.22; HELP 8.0.22'
TOPIC_KIND={
 '15.1-ATOMIC-DDL':'concept','15.1-AUTO-INCREMENT':'clause','15.1-FOREIGN-KEY':'clause','15.1-CHECK':'clause','15.1-GENERATED-COLUMN':'clause',
 '15.1-CREATE-TEMPORARY-TABLE':'form','15.1-CREATE-TABLE-LIKE':'form','15.1-CREATE-TABLE-SELECT':'form','15.1-ALTER-TABLE-PARTITION':'form',
}
TOPIC_SUMMARY={
 '15.1-ATOMIC-DDL':'8.0 数据字典下的原子 DDL 特性：表类与非表类 DDL 的原子提交范围、引擎限制和隐式提交；不是单独 SQL 语句。',
 '15.1-ALTER-DATABASE':'修改数据库默认字符集、排序规则、加密与只读属性；可操作当前库或指定库。',
 '15.1-ALTER-EVENT':'修改已有事件的调度、完成策略、名称、启停、注释或执行体；只改指定子句。',
 '15.1-ALTER-FUNCTION':'修改存储函数的特性（注释、语言、确定性、数据访问、SQL SECURITY），不能改参数/返回类型/函数体。',
 '15.1-ALTER-INSTANCE':'实例级 InnoDB redo 日志启停、InnoDB/binlog 主密钥轮换、TLS 重载；RELOAD KEYRING 属 8.0.24 后版本。',
 '15.1-ALTER-LOGFILE-GROUP':'向 NDB 日志文件组追加一个 UNDO 文件并设置大小/等待/引擎；单条只能一个 ADD UNDOFILE。',
 '15.1-ALTER-PROCEDURE':'修改存储过程的特性，不能改参数或过程体。',
 '15.1-ALTER-SERVER':'修改 FEDERATED 使用的服务器定义选项（mysql.servers 行）；需要 SUPER，不写 binlog。',
 '15.1-ALTER-TABLE':'对表执行列、索引、约束、表选项、改名、字符集、算法/锁、分区及生成列等修改；可并列多个动作，支持原地/拷贝算法。',
 '15.1-ALTER-TABLE-PARTITION':'对已分区表进行增加、删除、重组、交换、合并、截断、维护等分区操作，或重分区/移除分区。',
 '15.1-ALTER-TABLESPACE':'修改通用/undo/NDB 表空间：增删数据文件、改名、自动扩展、undo 启停、加密与引擎属性。',
 '15.1-ALTER-VIEW':'在视图已存在时修改算法、DEFINER、SQL SECURITY、列名或 SELECT 定义及检查选项。',
 '15.1-CREATE-DATABASE':'创建数据库（SCHEMA 同义），设置默认字符集、排序规则与加密。',
 '15.1-CREATE-EVENT':'创建并调度事件：AT 或 EVERY 调度、起止时间、完成策略、启停、注释和执行体；需事件调度器开启。',
 '15.1-CREATE-FUNCTION-LOADABLE':'创建可加载函数：声明返回类型与 SONAME，注册到 mysql.func；需 plugin_dir 库文件和 INSERT 权限。',
 '15.1-CREATE-INDEX':'在建表之外创建索引：普通/唯一/全文/空间，键部分、前缀、表达式、排序、索引选项、算法与锁。',
 '15.1-CREATE-LOGFILE-GROUP':'创建 NDB 日志文件组，必须含一个 ADD UNDOFILE 与引擎；用于 NDB Cluster Disk Data。',
 '15.1-CREATE-PROCEDURE':'创建存储过程：参数模式 IN/OUT/INOUT、特性与例程体；IF NOT EXISTS 属 8.0.29 后版本。',
 '15.1-CREATE-FUNCTION-STORED':'创建存储函数：参数、RETURNS 类型、特性与含 RETURN 的例程体；15.1.14 仅为导航，语法权威在 15.1.17。',
 '15.1-CREATE-SERVER':'创建 FEDERATED 服务器定义：FOREIGN DATA WRAPPER 与 HOST/DATABASE/USER/PASSWORD/SOCKET/OWNER/PORT 选项。',
 '15.1-CREATE-SPATIAL-REFERENCE-SYSTEM':'创建空间参考系定义（SRID 与 NAME/DEFINITION/ORGANIZATION/DESCRIPTION）；OR REPLACE 或 IF NOT EXISTS 二选一。',
 '15.1-CREATE-TABLE':'创建基表/临时表：列定义与属性、索引与约束、外键/CHECK/生成列、表选项、分区，以及 LIKE 与 AS 查询形态。',
 '15.1-AUTO-INCREMENT':'自增列属性与表级初始值：整型/浮点列、必须索引、每表一个、NULL/0 语义、SQL mode 与引擎限制。',
 '15.1-CREATE-TEMPORARY-TABLE':'创建会话级临时表，支持定义、LIKE 与 AS 查询形态；临时表不参与普通崩溃恢复与部分 DDL 限制。',
 '15.1-CREATE-TABLE-LIKE':'按已有表结构创建新表（LIKE 或 (LIKE)），不复制数据；保留列/索引/生成列等结构信息。',
 '15.1-CREATE-TABLE-SELECT':'按查询结果建表并插入：AS SELECT/TABLE/VALUES，支持 IGNORE/REPLACE 与可选列定义；查询语义另见 15.2。',
 '15.1-FOREIGN-KEY':'外键约束定义：子表列引用父表列、MATCH、ON DELETE/ON UPDATE 动作；用于 CREATE/ALTER TABLE。',
 '15.1-CHECK':'表级/列级 CHECK 约束：CONSTRAINT 符号、表达式、ENFORCED/NOT ENFORCED；8.0.16 起强制执行。',
 '15.1-GENERATED-COLUMN':'生成列：VIRTUAL/STORED、GENERATED ALWAYS、表达式、索引/约束与使用限制；用于 CREATE/ALTER TABLE。',
 '15.1-CREATE-TABLESPACE':'创建通用/undo/NDB 表空间：数据文件、自动扩展、块大小、加密、NDB 文件组与大小选项。',
 '15.1-CREATE-TRIGGER':'创建触发器：BEFORE/AFTER × INSERT/UPDATE/DELETE、FOR EACH ROW、FOLLOWS/PRECEDES 顺序与触发器体；IF NOT EXISTS 属 8.0.29 后版本。',
 '15.1-CREATE-VIEW':'创建或替换视图：算法、DEFINER、SQL SECURITY、列名、SELECT 定义、WITH CHECK OPTION。',
 '15.1-DROP-DATABASE':'删除数据库及其全部表，支持 IF EXISTS 与 SCHEMA 同义词。',
 '15.1-DROP-EVENT':'删除事件，支持 IF EXISTS；事件立即停止并移除。',
 '15.1-DROP-FUNCTION-LOADABLE':'删除可加载函数（mysql.func 行）；15.1.26 仅为导航，语法权威在 15.7.4.2；与存储函数同名时按解析顺序处理。',
 '15.1-DROP-INDEX':'删除表上的索引，映射为 ALTER TABLE DROP INDEX；支持 ALGORITHM/LOCK 与 PRIMARY 索引名转义。',
 '15.1-DROP-LOGFILE-GROUP':'删除 NDB 日志文件组，必须指定引擎；删除前须先移除依赖它的表空间。',
 '15.1-DROP-PROCEDURE':'删除存储过程或存储函数，支持 IF EXISTS 与 SYSTEM_USER 权限检查；15.1.29 同时服务存储函数删除语法。',
 '15.1-DROP-FUNCTION-STORED':'删除存储函数；15.1.26 仅为导航，语法权威在 15.1.29（DROP PROCEDURE/FUNCTION）；与可加载函数同名时按解析顺序处理。',
 '15.1-DROP-SERVER':'删除 FEDERATED 服务器定义；SUPER 权限、隐式提交、不写 binlog。',
 '15.1-DROP-SPATIAL-REFERENCE-SYSTEM':'删除空间参考系定义；SRID 被列使用或 SRID 0 时不可删除，保留区间有告警。',
 '15.1-DROP-TABLE':'删除一个或多个表；支持 TEMPORARY、IF EXISTS、RESTRICT/CASCADE；原子 DDL 与隐式提交规则。',
 '15.1-DROP-TABLESPACE':'删除表空间；支持 UNDO、ENGINE；非空 InnoDB 表空间或未移除数据文件的 NDB 表空间不可删除。',
 '15.1-DROP-TRIGGER':'删除触发器；支持 IF EXISTS；删表会连带删除其触发器。',
 '15.1-DROP-VIEW':'删除一个或多个视图；支持 IF EXISTS 与 RESTRICT/CASCADE 兼容子句；原子失败。',
 '15.1-RENAME-TABLE':'重命名一个或多个表，可跨库、可交换；整句原子、从左到右执行；临时表与带触发器跨库有限制。',
 '15.1-TRUNCATE-TABLE':'清空表并重建，重置自增、绕过 ON DELETE 触发器、隐式提交；外键引用与视图有限制。',
}
# Cross-reference node -> DDL topics (for 23 cross nodes), and role notes.
CROSS_TOPICS={
 'choosing-types':['15.1-CREATE-TABLE','15.1-AUTO-INCREMENT'],
 'create-function-loadable':['15.1-CREATE-FUNCTION-LOADABLE'],
 'data-type-defaults':['15.1-CREATE-TABLE','15.1-AUTO-INCREMENT'],
 'drop-function-loadable':['15.1-DROP-FUNCTION-LOADABLE'],
 'events-configuration':['15.1-CREATE-EVENT','15.1-ALTER-EVENT'],
 'function-loading':['15.1-CREATE-FUNCTION-LOADABLE','15.1-DROP-FUNCTION-LOADABLE'],
 'grant':['15.1-CREATE-SERVER','15.1-ALTER-SERVER','15.1-DROP-SERVER','15.1-CREATE-TRIGGER','15.1-CREATE-VIEW','15.1-CREATE-SPATIAL-REFERENCE-SYSTEM','15.1-DROP-SPATIAL-REFERENCE-SYSTEM'],
 'identifier-length':['15.1-CREATE-TABLE','15.1-CREATE-INDEX','15.1-CREATE-DATABASE','15.1-CREATE-PROCEDURE','15.1-CREATE-FUNCTION-STORED','15.1-CREATE-TRIGGER','15.1-CREATE-VIEW','15.1-CREATE-SERVER'],
 'implicit-commit':['15.1-ALTER-DATABASE','15.1-ALTER-TABLE','15.1-ALTER-SERVER','15.1-DROP-SERVER','15.1-DROP-TABLE','15.1-DROP-TRIGGER','15.1-DROP-VIEW','15.1-RENAME-TABLE','15.1-TRUNCATE-TABLE'],
 'information-schema-events-table':['15.1-CREATE-EVENT','15.1-ALTER-EVENT','15.1-DROP-EVENT'],
 'information-schema-files-table':['15.1-CREATE-LOGFILE-GROUP','15.1-DROP-LOGFILE-GROUP','15.1-CREATE-TABLESPACE','15.1-ALTER-TABLESPACE'],
 'information-schema-st-geometry-columns-table':['15.1-DROP-SPATIAL-REFERENCE-SYSTEM'],
 'innodb-auto-increment-handling':['15.1-AUTO-INCREMENT','15.1-CREATE-TABLE'],
 'innodb-online-ddl-operations':['15.1-ALTER-TABLE','15.1-CREATE-INDEX','15.1-DROP-INDEX'],
 'innodb-undo-tablespaces':['15.1-CREATE-TABLESPACE','15.1-ALTER-TABLESPACE','15.1-DROP-TABLESPACE'],
 'invisible-indexes':['15.1-CREATE-INDEX','15.1-ALTER-TABLE'],
 'mysql-cluster-disk-data':['15.1-CREATE-LOGFILE-GROUP','15.1-ALTER-LOGFILE-GROUP','15.1-DROP-LOGFILE-GROUP','15.1-CREATE-TABLESPACE','15.1-DROP-TABLESPACE'],
 'partitioning-maintenance':['15.1-ALTER-TABLE-PARTITION'],
 'partitioning-management-exchange':['15.1-ALTER-TABLE-PARTITION'],
 'show-warnings':['15.1-DROP-TABLE','15.1-CREATE-TABLE'],
 'spatial-reference-systems':['15.1-CREATE-SPATIAL-REFERENCE-SYSTEM','15.1-DROP-SPATIAL-REFERENCE-SYSTEM'],
 'sql-mode':['15.1-CREATE-TABLE','15.1-AUTO-INCREMENT','15.1-ALTER-TABLE'],
 'views':['15.1-CREATE-VIEW','15.1-ALTER-VIEW','15.1-DROP-VIEW'],
}
# Node overrides: role / introduced / note
NODE_OVERRIDE={
 'sql-data-definition-statements':{'role':'index','note':'15.1 chapter root; navigation only'},
 'atomic-ddl':{'role':'concept','topics':['15.1-ATOMIC-DDL'],'note':'concept page; not a standalone statement'},
 'create-function':{'role':'navigation','topics':['15.1-CREATE-FUNCTION-STORED','15.1-CREATE-FUNCTION-LOADABLE'],'note':'15.1.14 only points to 15.1.17 and 15.7.4.1; not a syntax authority'},
 'drop-function':{'role':'navigation','topics':['15.1-DROP-FUNCTION-STORED','15.1-DROP-FUNCTION-LOADABLE'],'note':'15.1.26 only points to 15.1.29 and 15.7.4.2; not a syntax authority'},
 'create-table-files':{'role':'side_effect','topics':['15.1-CREATE-TABLE'],'note':'files created by CREATE TABLE; side-effect reference'},
 'silent-column-changes':{'role':'note','topics':['15.1-CREATE-TABLE'],'note':'silent column specification changes; comparison note'},
 'invisible-columns':{'role':'version_excluded','topics':['15.1-CREATE-TABLE','15.1-ALTER-TABLE'],'introduced':'8.0.23','note':'column VISIBLE/INVISIBLE is post-8.0.22; not supported in target'},
 'create-table-gipks':{'role':'version_excluded','topics':['15.1-CREATE-TABLE'],'introduced':'8.0.30','note':'generated invisible primary keys are post-8.0.22; not supported'},
 'create-table-ndb-comment-options':{'role':'environment_limited','topics':['15.1-CREATE-TABLE','15.1-ALTER-TABLE'],'note':'NDB only; BLOB_INLINE_SIZE 8.0.30+, TINYBLOB restriction 8.0.41+'},
 'alter-table-examples':{'role':'example','topics':['15.1-ALTER-TABLE'],'note':'examples page; not an independent syntax authority'},
 'alter-instance':{'role':'primary','topics':['15.1-ALTER-INSTANCE'],'later_mentions':['8.0.24'],'note':'RELOAD KEYRING 8.0.24+; other actions documented for 8.0.22'},
 'create-function-loadable':{'role':'primary','topics':['15.1-CREATE-FUNCTION-LOADABLE'],'note':'cross-section 15.7.4.1 is the loadable syntax authority'},
 'drop-function-loadable':{'role':'primary','topics':['15.1-DROP-FUNCTION-LOADABLE'],'note':'cross-section 15.7.4.2 is the loadable authority; W01R2 historical stored candidate is not stored syntax'},
 'create-trigger':{'role':'primary','topics':['15.1-CREATE-TRIGGER'],'later_mentions':['8.0.29'],'note':'IF NOT EXISTS 8.0.29+ excluded; other trigger syntax target'},
 'create-procedure':{'role':'primary','topics':['15.1-CREATE-PROCEDURE','15.1-CREATE-FUNCTION-STORED'],'later_mentions':['8.0.29'],'note':'shared syntax page for procedure and stored function; IF NOT EXISTS 8.0.29+ excluded'},
 'drop-procedure':{'role':'primary','topics':['15.1-DROP-PROCEDURE','15.1-DROP-FUNCTION-STORED'],'note':'shared DROP PROCEDURE/FUNCTION page for stored routines'},
}
# helper
def B(key, choice, name, tpl, node, **kw):
    d={'key':key,'choice':choice,'name':name,'template':tpl,'source_node':node,'kind':kw.pop('kind','option'),'pre':kw.pop('pre',None),'deps':kw.pop('deps',[]),'conflicts':kw.pop('conflicts',[]),'values':kw.pop('values',None),'default':kw.pop('default',None),'repeatable':kw.pop('repeatable',None),'order':kw.pop('order',None),'status':kw.pop('status','supported'),'introduced':kw.pop('introduced',None),'env':kw.pop('env',[]),'note':kw.pop('note','')}
    if kw: raise ValueError((key,kw))
    return d
BRANCHES={}
BRANCHES['15.1-ATOMIC-DDL']=[
 B('supported-table','atomic table DDL','原子表类 DDL：支持的引擎上整句提交/回滚','CREATE TABLE t_atomic (id INT) ENGINE=InnoDB', 'atomic-ddl', kind='concept', pre=['隔离实例','InnoDB 可用'], note='表类 DDL 的数据字典/引擎/binlog 原子性；非事务型 DDL'),
 B('supported-nontable','atomic non-table DDL','非表类 DDL 原子性：存储程序、触发器、视图、可加载函数、账户/角色与授权','CREATE VIEW v_atomic AS SELECT 1', 'atomic-ddl', kind='concept', pre=['具备对应 DDL 权限'], note='非表类对象范围；账户/角色与 GRANT/REVOKE 另见 15.7'),
 B('unsupported-engine','non-atomic engine','非 InnoDB 表类 DDL 不享原子性','CREATE TABLE t_mem (id INT) ENGINE=MEMORY', 'atomic-ddl', kind='concept', pre=['MEMORY 引擎可用'], note='非 InnoDB 表类 DDL 不保证原子回滚'),
 B('unsupported-install','non-atomic install/server','INSTALL/UNINSTALL PLUGIN/COMPONENT 与 SERVER DDL 不在原子 DDL 范围','CREATE SERVER s_atomic FOREIGN DATA WRAPPER mysql OPTIONS (HOST \'127.0.0.1\')', 'atomic-ddl', kind='concept', pre=['SUPER 权限','FEDERATED 可用'], note='与 15.7/15.1.18 的交叉限制；环境受限'),
 B('implicit-commit','implicit commit','DDL 隐式结束当前会话事务，原子 DDL 不等于事务型 DDL','CREATE DATABASE d_atomic', 'atomic-ddl', kind='concept', pre=['具备 CREATE 权限'], deps=['15.1-CREATE-DATABASE'], note='所有 DDL 的隐式提交规则见 15.3.3'),
]
BRANCHES['15.1-ALTER-DATABASE']=[
 B('charset','[DEFAULT] CHARACTER SET','修改默认字符集','ALTER DATABASE d CHARACTER SET utf8mb4', 'alter-database', values=['utf8mb4','utf8mb3','latin1'], note='字符集变化可能联动排序规则'),
 B('collate','[DEFAULT] COLLATE','修改默认排序规则','ALTER DATABASE d COLLATE utf8mb4_0900_ai_ci', 'alter-database', values=['utf8mb4_0900_ai_ci','utf8mb4_bin'], note='排序规则变化可能联动字符集'),
 B('encryption','[DEFAULT] ENCRYPTION','修改表空间加密默认值','ALTER DATABASE d ENCRYPTION = \'Y\'', 'alter-database', values=['Y','N'], note='需要密钥环环境'),
 B('readonly','READ ONLY','设置数据库只读状态','ALTER DATABASE d READ ONLY = 1', 'alter-database', values=['DEFAULT','0','1'], note='READ ONLY 为 8.0 属性；与默认库/权限相关'),
 B('omit-name','omit db_name','省略库名作用于当前默认库','ALTER DATABASE CHARACTER SET utf8mb4', 'alter-database', pre=['已 USE 某个数据库'], note='无默认库时报错'),
]
BRANCHES['15.1-ALTER-EVENT']=[
 B('schedule-at','ON SCHEDULE AT','修改为一次性时间点调度','ALTER EVENT e ON SCHEDULE AT CURRENT_TIMESTAMP + INTERVAL 1 DAY', 'alter-event', deps=['15.1-CREATE-EVENT'], note='只改指定子句'),
 B('schedule-every','ON SCHEDULE EVERY','修改为周期调度','ALTER EVENT e ON SCHEDULE EVERY 1 HOUR STARTS CURRENT_TIMESTAMP + INTERVAL 1 HOUR', 'alter-event', deps=['15.1-CREATE-EVENT']),
 B('completion','ON COMPLETION','修改完成后保留/不保留事件','ALTER EVENT e ON COMPLETION PRESERVE', 'alter-event', values=['PRESERVE','NOT PRESERVE'], note='与 CREATE EVENT 相同'),
 B('rename','RENAME TO','重命名事件','ALTER EVENT e RENAME TO e2', 'alter-event', pre=['旧库与新库 EVENT 权限'], note='跨库改名需两侧权限'),
 B('enable','ENABLE/DISABLE','启用或禁用事件','ALTER EVENT e DISABLE', 'alter-event', values=['ENABLE','DISABLE','DISABLE ON SLAVE'], note='DISABLE ON SLAVE 为 8.0.22 旧同步术语'),
 B('comment','COMMENT','修改事件注释','ALTER EVENT e COMMENT \'note\'', 'alter-event'),
 B('do','DO','替换事件执行体','ALTER EVENT e DO DELETE FROM t WHERE id < 0', 'alter-event', deps=['15.2-DELETE'], note='执行体语法另见 15.2/15.6'),
 B('definer','DEFINER','修改事件 DEFINER','ALTER DEFINER = CURRENT_USER EVENT e ENABLE', 'alter-event', note='DEFINER 位于 ALTER 与 EVENT 之间；DEFINER 可选且须先于 EVENT；成功执行者成为新 DEFINER'),
]
BRANCHES['15.1-ALTER-FUNCTION']=[
 B('comment','COMMENT','修改存储函数注释','ALTER FUNCTION f COMMENT \'note\'', 'alter-function', deps=['15.1-CREATE-FUNCTION-STORED']),
 B('language','LANGUAGE SQL','声明函数语言','ALTER FUNCTION f LANGUAGE SQL', 'alter-function'),
 B('deterministic','[NOT] DETERMINISTIC','修改确定性特性','ALTER FUNCTION f DETERMINISTIC', 'alter-function', values=['DETERMINISTIC','NOT DETERMINISTIC']),
 B('data-access','data access','修改数据访问声明','ALTER FUNCTION f READS SQL DATA', 'alter-function', values=['CONTAINS SQL','NO SQL','READS SQL DATA','MODIFIES SQL DATA']),
 B('security','SQL SECURITY','修改 SQL SECURITY','ALTER FUNCTION f SQL SECURITY INVOKER', 'alter-function', values=['DEFINER','INVOKER']),
 B('multiple','multiple characteristics','并列多个特性','ALTER FUNCTION f COMMENT \'note\' SQL SECURITY INVOKER', 'alter-function', note='不能改参数、返回类型或函数体；需 DROP 后重建'),
]
BRANCHES['15.1-ALTER-INSTANCE']=[
 B('redo-on','ENABLE INNODB REDO_LOG','启用 InnoDB redo 日志','ALTER INSTANCE ENABLE INNODB REDO_LOG', 'alter-instance', pre=['具备 SUPER/相应实例权限'], note='8.0.21 引入；8.0.22 可用'),
 B('redo-off','DISABLE INNODB REDO_LOG','禁用 InnoDB redo 日志','ALTER INSTANCE DISABLE INNODB REDO_LOG', 'alter-instance', pre=['具备 SUPER/相应实例权限'], note='仅临时维护场景；8.0.21 引入'),
 B('rotate-innodb','ROTATE INNODB MASTER KEY','轮换 InnoDB 主密钥','ALTER INSTANCE ROTATE INNODB MASTER KEY', 'alter-instance', pre=['密钥环已配置'], env=['keyring']),
 B('rotate-binlog','ROTATE BINLOG MASTER KEY','轮换 binlog 主密钥','ALTER INSTANCE ROTATE BINLOG MASTER KEY', 'alter-instance', pre=['binlog 加密环境'], env=['binlog_encryption']),
 B('reload-tls','RELOAD TLS','重载 TLS 证书/密钥','ALTER INSTANCE RELOAD TLS', 'alter-instance', pre=['TLS 配置可用'], env=['tls']),
 B('reload-tls-channel','FOR CHANNEL','仅重载指定 TLS 通道','ALTER INSTANCE RELOAD TLS FOR CHANNEL mysql_admin', 'alter-instance', values=['mysql_main','mysql_admin'], pre=['对应通道配置'], env=['tls']),
 B('no-rollback','NO ROLLBACK ON ERROR','TLS 重载失败时不回滚','ALTER INSTANCE RELOAD TLS NO ROLLBACK ON ERROR', 'alter-instance', env=['tls']),
 B('reload-keyring','RELOAD KEYRING','重载密钥环组件','ALTER INSTANCE RELOAD KEYRING', 'alter-instance', status='version_excluded', introduced='8.0.24', env=['keyring'], note='8.0.24 新增；8.0.22 不支持'),
]
BRANCHES['15.1-ALTER-LOGFILE-GROUP']=[
 B('add-undofile','ADD UNDOFILE','向日志文件组追加一个 UNDO 文件','ALTER LOGFILE GROUP lg ADD UNDOFILE \'undo2.log\' ENGINE=NDB', 'alter-logfile-group', pre=['NDB Cluster 可用','目标日志文件组已存在'], env=['ndb'], note='单条有且仅有一个 ADD UNDOFILE'),
 B('initial-size','INITIAL_SIZE','设置新增 UNDO 文件初始大小','ALTER LOGFILE GROUP lg ADD UNDOFILE \'undo2.log\' INITIAL_SIZE=64M ENGINE=NDB', 'alter-logfile-group', env=['ndb'], values=['字节数或 K/M/G 后缀']),
 B('wait','WAIT','等待操作完成再返回','ALTER LOGFILE GROUP lg ADD UNDOFILE \'undo2.log\' WAIT ENGINE=NDB', 'alter-logfile-group', env=['ndb']),
 B('engine','ENGINE','指定 NDB 引擎（必填）','ALTER LOGFILE GROUP lg ADD UNDOFILE \'undo2.log\' ENGINE=NDB', 'alter-logfile-group', env=['ndb'], values=['NDB','NDBCLUSTER'], note='当前没有 DROP UNDOFILE 子句'),
]
BRANCHES['15.1-ALTER-PROCEDURE']=[
 B('comment','COMMENT','修改存储过程注释','ALTER PROCEDURE p COMMENT \'note\'', 'alter-procedure', deps=['15.1-CREATE-PROCEDURE']),
 B('language','LANGUAGE SQL','声明过程语言','ALTER PROCEDURE p LANGUAGE SQL', 'alter-procedure'),
 B('deterministic','[NOT] DETERMINISTIC','修改确定性特性','ALTER PROCEDURE p NOT DETERMINISTIC', 'alter-procedure', values=['DETERMINISTIC','NOT DETERMINISTIC']),
 B('data-access','data access','修改数据访问声明','ALTER PROCEDURE p MODIFIES SQL DATA', 'alter-procedure', values=['CONTAINS SQL','NO SQL','READS SQL DATA','MODIFIES SQL DATA']),
 B('security','SQL SECURITY','修改 SQL SECURITY','ALTER PROCEDURE p SQL SECURITY DEFINER', 'alter-procedure', values=['DEFINER','INVOKER']),
 B('multiple','multiple characteristics','并列多个特性','ALTER PROCEDURE p COMMENT \'note\' SQL SECURITY INVOKER', 'alter-procedure', note='不能改参数或过程体'),
]
BRANCHES['15.1-ALTER-SERVER']=[
 B('host','HOST','修改主机名','ALTER SERVER s OPTIONS (HOST \'127.0.0.1\')', 'alter-server', pre=['SUPER 权限','FEDERATED 可用'], env=['federated']),
 B('database','DATABASE','修改默认数据库名','ALTER SERVER s OPTIONS (DATABASE \'db1\')', 'alter-server', env=['federated']),
 B('user','USER','修改连接用户名','ALTER SERVER s OPTIONS (USER \'u1\')', 'alter-server', env=['federated']),
 B('password','PASSWORD','修改连接密码','ALTER SERVER s OPTIONS (PASSWORD \'p1\')', 'alter-server', env=['federated']),
 B('socket','SOCKET','修改 Unix socket 路径','ALTER SERVER s OPTIONS (SOCKET \'/tmp/mysql.sock\')', 'alter-server', env=['federated']),
 B('owner','OWNER','修改所有者','ALTER SERVER s OPTIONS (OWNER \'root\')', 'alter-server', env=['federated']),
 B('port','PORT','修改端口号','ALTER SERVER s OPTIONS (PORT 3306)', 'alter-server', env=['federated']),
 B('options-multiple','multiple OPTIONS','并列多个服务器选项','ALTER SERVER s OPTIONS (HOST \'127.0.0.1\', PORT 3306)', 'alter-server', env=['federated'], repeatable='OPTIONS 内可多个 option'),
]
AT='ALTER TABLE t'
BRANCHES['15.1-ALTER-TABLE']=[
 B('add-column','ADD [COLUMN]','增加列','ALTER TABLE t ADD COLUMN c2 INT', 'alter-table', pre=['表 t 存在'], deps=['15.1-CREATE-TABLE'], note='可带 FIRST/AFTER 定位'),
 B('add-column-position','FIRST|AFTER','新增列指定位置','ALTER TABLE t ADD COLUMN c2 INT AFTER c1', 'alter-table', values=['FIRST','AFTER col'], note='位置影响列序；不能与生成列定义冲突'),
 B('add-columns-list','ADD [COLUMN] (...)','一次增加多列','ALTER TABLE t ADD COLUMN (c2 INT, c3 VARCHAR(10))', 'alter-table', note='MySQL 扩展允许括号多列'),
 B('add-index','ADD {INDEX|KEY}','增加普通索引','ALTER TABLE t ADD INDEX idx_c2 (c2)', 'alter-table', deps=['15.1-CREATE-INDEX']),
 B('add-fulltext','ADD FULLTEXT','增加全文索引','ALTER TABLE t ADD FULLTEXT INDEX ft_c2 (c2)', 'alter-table', deps=['15.1-CREATE-INDEX']),
 B('add-spatial','ADD SPATIAL','增加空间索引','ALTER TABLE t ADD SPATIAL INDEX sp_c2 (c2)', 'alter-table', deps=['15.1-CREATE-INDEX'], pre=['列声明 NOT NULL 且为空间类型'], env=['innodb_or_myisam']),
 B('add-primary','ADD PRIMARY KEY','增加主键','ALTER TABLE t ADD PRIMARY KEY (id)', 'alter-table', note='约束符号可省略；每表仅一个主键'),
 B('add-unique','ADD UNIQUE','增加唯一索引/约束','ALTER TABLE t ADD UNIQUE KEY uq_c2 (c2)', 'alter-table'),
 B('add-foreign','ADD FOREIGN KEY','增加外键约束','ALTER TABLE child ADD CONSTRAINT fk_child FOREIGN KEY (pid) REFERENCES parent(id)', 'alter-table', deps=['15.1-FOREIGN-KEY'], pre=['父表/子表存在且引擎支持'], env=['innodb_or_ndb']),
 B('add-check','ADD CHECK','增加 CHECK 约束','ALTER TABLE t ADD CONSTRAINT chk_c1 CHECK (c1 > 0)', 'alter-table', deps=['15.1-CHECK'], note='8.0.16 起强制执行'),
 B('drop-check','DROP CHECK|CONSTRAINT','删除 CHECK 约束','ALTER TABLE t DROP CHECK chk_c1', 'alter-table', deps=['15.1-CHECK']),
 B('alter-check','ALTER CHECK','切换 CHECK 强制/非强制','ALTER TABLE t ALTER CHECK chk_c1 NOT ENFORCED', 'alter-table', deps=['15.1-CHECK'], values=['ENFORCED','NOT ENFORCED']),
 B('drop-column','DROP [COLUMN]','删除列','ALTER TABLE t DROP COLUMN c2', 'alter-table', note='删除列会移除其索引/约束相关定义'),
 B('drop-index','DROP INDEX|KEY','删除索引','ALTER TABLE t DROP INDEX idx_c2', 'alter-table', deps=['15.1-DROP-INDEX']),
 B('drop-primary','DROP PRIMARY KEY','删除主键','ALTER TABLE t DROP PRIMARY KEY', 'alter-table', note='自增列主键删除受 AUTO_INCREMENT 索引要求约束'),
 B('drop-foreign','DROP FOREIGN KEY','删除外键约束','ALTER TABLE child DROP FOREIGN KEY fk_child', 'alter-table', deps=['15.1-FOREIGN-KEY']),
 B('alter-default','ALTER COLUMN SET DEFAULT','修改列默认值','ALTER TABLE t ALTER COLUMN c1 SET DEFAULT 0', 'alter-table'),
 B('drop-default','ALTER COLUMN DROP DEFAULT','删除列默认值','ALTER TABLE t ALTER COLUMN c1 DROP DEFAULT', 'alter-table'),
 B('set-visible','ALTER COLUMN SET VISIBLE/INVISIBLE','修改列可见性','ALTER TABLE t ALTER COLUMN c2 SET INVISIBLE', 'invisible-columns', status='version_excluded', introduced='8.0.23', note='不可见列 8.0.23 起；8.0.22 不支持；与不可见索引不同'),
 B('alter-index-visible','ALTER INDEX VISIBLE/INVISIBLE','修改索引可见性','ALTER TABLE t ALTER INDEX idx_c2 INVISIBLE', 'alter-table', note='不可见索引在 8.0.22 可用；与不可见列区分', deps=['15.1-CREATE-INDEX']),
 B('change-column','CHANGE [COLUMN]','改列名与定义','ALTER TABLE t CHANGE COLUMN c2 c2_new BIGINT', 'alter-table', note='可同时改列名、类型与属性'),
 B('modify-column','MODIFY [COLUMN]','改列定义不改名','ALTER TABLE t MODIFY COLUMN c2 BIGINT NOT NULL', 'alter-table'),
 B('rename-column','RENAME COLUMN','仅改列名','ALTER TABLE t RENAME COLUMN c2 TO c2_new', 'alter-table'),
 B('rename-index','RENAME INDEX|KEY','改索引名','ALTER TABLE t RENAME INDEX idx_c2 TO idx_c2_new', 'alter-table'),
 B('rename-table','RENAME [TO|AS]','重命名表','ALTER TABLE t RENAME TO t_new', 'alter-table', deps=['15.1-RENAME-TABLE']),
 B('charset-default','[DEFAULT] CHARACTER SET','改表默认字符集','ALTER TABLE t CHARACTER SET utf8mb4', 'alter-table'),
 B('collate-default','[DEFAULT] COLLATE','改表默认排序规则','ALTER TABLE t COLLATE utf8mb4_0900_ai_ci', 'alter-table'),
 B('convert-charset','CONVERT TO CHARACTER SET','转换表及列字符集','ALTER TABLE t CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci', 'alter-table', note='转换已有列数据；可能耗时并受索引长度限制'),
 B('enable-keys','ENABLE|DISABLE KEYS','启用/禁用非唯一索引更新','ALTER TABLE t DISABLE KEYS', 'alter-table', values=['ENABLE KEYS','DISABLE KEYS'], env=['myisam']),
 B('discard-tablespace','DISCARD TABLESPACE','丢弃表空间文件','ALTER TABLE t DISCARD TABLESPACE', 'alter-table', pre=['表空间可丢弃且表已锁定/无活动'], env=['innodb'], note='与 IMPORT TABLESPACE 成对使用'),
 B('import-tablespace','IMPORT TABLESPACE','导入表空间文件','ALTER TABLE t IMPORT TABLESPACE', 'alter-table', env=['innodb']),
 B('force','FORCE','强制重建表','ALTER TABLE t FORCE', 'alter-table'),
 B('order-by','ORDER BY','按列顺序重建表','ALTER TABLE t ORDER BY c1, c2', 'alter-table', note='顺序对后续查询可能变化；不作为排序保证'),
 B('validation','WITH|WITHOUT VALIDATION','控制外键/CHECK 校验','ALTER TABLE t WITH VALIDATION', 'alter-table', values=['WITH VALIDATION','WITHOUT VALIDATION'], note='NOT ENFORCED 约束可用 WITHOUT VALIDATION'),
 B('algorithm','ALGORITHM','选择 DDL 算法','ALTER TABLE t ALGORITHM=INPLACE ADD INDEX idx(c1)', 'alter-table', values=['DEFAULT','INSTANT','INPLACE','COPY'], deps=['innodb-online-ddl-operations'], note='可用算法依赖表结构与引擎'),
 B('lock','LOCK','选择 DDL 锁级别','ALTER TABLE t LOCK=NONE ADD INDEX idx(c1)', 'alter-table', values=['DEFAULT','NONE','SHARED','EXCLUSIVE'], deps=['innodb-online-ddl-operations'], note='LOCK 与 ALGORITHM 约束相互影响'),
 B('table-options','table_options','修改表选项','ALTER TABLE t ENGINE=InnoDB', 'alter-table', note='表选项见 CREATE TABLE 列表；部分需要拷贝'),
 B('no-op','empty alter_option','无动作的 ALTER TABLE','ALTER TABLE t', 'alter-table', pre=['表 t 存在'], note='合法空操作，主要用于算法/锁探针'),
 B('ndb-copy-check','NDB 8.0.27 copy check','NDB 复制式 ALTER 的并发写检查','ALTER TABLE t ENGINE=NDB', 'alter-table', status='version_excluded', introduced='8.0.27', env=['ndb'], note='手册描述 NDB 8.0.27+ 行为；8.0.22 不适用'),
 B('ndb-blob-inline','NDB BLOB_INLINE_SIZE comment','NDB 8.0.30+ 列注释内联大小','ALTER TABLE t CHANGE COLUMN b b BLOB COMMENT \'NDB_COLUMN=BLOB_INLINE_SIZE=4096\'', 'create-table-ndb-comment-options', status='version_excluded', introduced='8.0.30', env=['ndb'], note='8.0.30+ NDB 列注释选项；8.0.22 不支持'),
]
P='ALTER TABLE t '
BRANCHES['15.1-ALTER-TABLE-PARTITION']=[
 B('add-partition','ADD PARTITION','增加分区','ALTER TABLE t ADD PARTITION (PARTITION p3 VALUES LESS THAN (300))', 'alter-table-partition-operations', pre=['表已分区','分区定义适合当前分区方式'], deps=['15.1-CREATE-TABLE']),
 B('drop-partition','DROP PARTITION','删除分区及数据','ALTER TABLE t DROP PARTITION p3', 'alter-table-partition-operations'),
 B('discard-tablespace','DISCARD PARTITION TABLESPACE','丢弃分区表空间','ALTER TABLE t DISCARD PARTITION p1 TABLESPACE', 'alter-table-partition-operations', env=['innodb']),
 B('import-tablespace','IMPORT PARTITION TABLESPACE','导入分区表空间','ALTER TABLE t IMPORT PARTITION p1 TABLESPACE', 'alter-table-partition-operations', env=['innodb']),
 B('truncate-partition','TRUNCATE PARTITION','截断一个/全部分区','ALTER TABLE t TRUNCATE PARTITION p1', 'alter-table-partition-operations', values=['partition_names','ALL']),
 B('coalesce','COALESCE PARTITION','合并/减少 HASH/KEY 分区','ALTER TABLE t COALESCE PARTITION 1', 'alter-table-partition-operations', note='适用于 HASH/KEY 分区'),
 B('reorganize','REORGANIZE PARTITION','重组指定分区为新定义','ALTER TABLE t REORGANIZE PARTITION p0 INTO (PARTITION p0a VALUES LESS THAN (50), PARTITION p0b VALUES LESS THAN (100))', 'alter-table-partition-operations', note='用于拆分/合并 RANGE/LIST 分区'),
 B('exchange','EXCHANGE PARTITION','与非分区表交换分区数据','ALTER TABLE t EXCHANGE PARTITION p1 WITH TABLE t_stage WITH VALIDATION', 'alter-table-partition-operations', deps=['partitioning-management-exchange'], note='可带 WITH/WITHOUT VALIDATION；结构需兼容'),
 B('analyze','ANALYZE PARTITION','分析分区统计信息','ALTER TABLE t ANALYZE PARTITION p1', 'alter-table-partition-operations'),
 B('check','CHECK PARTITION','检查分区','ALTER TABLE t CHECK PARTITION p1', 'alter-table-partition-operations'),
 B('optimize','OPTIMIZE PARTITION','优化分区','ALTER TABLE t OPTIMIZE PARTITION p1', 'alter-table-partition-operations'),
 B('rebuild','REBUILD PARTITION','重建分区','ALTER TABLE t REBUILD PARTITION p1', 'alter-table-partition-operations'),
 B('repair','REPAIR PARTITION','修复分区','ALTER TABLE t REPAIR PARTITION p1', 'alter-table-partition-operations'),
 B('remove-partitioning','REMOVE PARTITIONING','移除分区定义','ALTER TABLE t REMOVE PARTITIONING', 'alter-table-partition-operations', note='删除分区结构但保留数据'),
 B('repartition','PARTITION BY','按新分区方案重分区','ALTER TABLE t PARTITION BY HASH(id) PARTITIONS 4', 'alter-table-partition-operations', deps=['15.1-CREATE-TABLE'], note='PARTITION BY 可置于其他 alter 规格之后，且必须最后'),
 B('partition-option-order','partition option order','分区子句须位于 alter 规格之后','ALTER TABLE t ADD COLUMN c2 INT, PARTITION BY HASH(id) PARTITIONS 4', 'alter-table-partition-operations', note='组合 ALTER 时的顺序限制'),
]
BRANCHES['15.1-ALTER-TABLESPACE']=[
 B('add-datafile-engine','ADD DATAFILE + ENGINE','增加 NDB 数据文件并指定引擎','ALTER TABLESPACE ts ADD DATAFILE \'ts2.dat\' INITIAL_SIZE=32M ENGINE=NDB', 'alter-tablespace', env=['ndb'], deps=['15.1-CREATE-TABLESPACE']),
 B('drop-datafile','DROP DATAFILE','删除 NDB 表空间数据文件','ALTER TABLESPACE ts DROP DATAFILE \'ts2.dat\' ENGINE=NDB', 'alter-tablespace', env=['ndb']),
 B('rename','RENAME TO','重命名表空间','ALTER TABLESPACE ts RENAME TO ts_new', 'alter-tablespace', note='ENGINE 属性/文件引用随表空间元数据更新'),
 B('autoextend','AUTOEXTEND_SIZE','设置自动扩展大小','ALTER TABLESPACE ts AUTOEXTEND_SIZE = \'8M\'', 'alter-tablespace', status='version_excluded', introduced='8.0.23', env=['innodb'], note='8.0.23 引入；8.0.22 不支持；大小须为 4MB 倍数'),
 B('set-active','SET ACTIVE/INACTIVE','启用/停用 undo 表空间','ALTER UNDO TABLESPACE ts_u SET INACTIVE', 'alter-tablespace', values=['ACTIVE','INACTIVE'], pre=['UNDO 关键字与 undo 表空间'], env=['innodb'], note='8.0.14 起；停用后仍可 truncate 等'),
 B('encryption','ENCRYPTION','修改表空间加密','ALTER TABLESPACE ts ENCRYPTION = \'Y\'', 'alter-tablespace', env=['innodb_keyring'], deps=['15.1-CREATE-TABLESPACE']),
 B('engine','ENGINE','修改/声明引擎（已弃用）','ALTER TABLESPACE ts ENGINE=InnoDB', 'alter-tablespace', env=['innodb_or_ndb'], note='ENGINE 语法已弃用；仍需引擎一致'),
 B('engine-attribute','ENGINE_ATTRIBUTE','设置引擎属性','ALTER TABLESPACE ts ENGINE_ATTRIBUTE = \'{"k":"v"}\'', 'alter-tablespace', note='保留给未来/引擎特定解释；8.0.21 起'),
]
BRANCHES['15.1-ALTER-VIEW']=[
 B('algorithm','ALGORITHM','修改视图算法','ALTER ALGORITHM = MERGE VIEW v AS SELECT 1 AS c', 'alter-view', values=['UNDEFINED','MERGE','TEMPTABLE']),
 B('definer','DEFINER','修改视图 DEFINER','ALTER DEFINER = CURRENT_USER VIEW v AS SELECT 1 AS c', 'alter-view'),
 B('security','SQL SECURITY','修改视图安全上下文','ALTER SQL SECURITY INVOKER VIEW v AS SELECT 1 AS c', 'alter-view', values=['DEFINER','INVOKER']),
 B('columns','column_list','修改视图列名列表','ALTER VIEW v (c) AS SELECT 1', 'alter-view'),
 B('select','AS select_statement','替换视图查询定义','ALTER VIEW v AS SELECT * FROM t', 'alter-view', deps=['15.1-CREATE-VIEW']),
 B('check-option','WITH CHECK OPTION','设置/修改检查选项','ALTER VIEW v AS SELECT * FROM t WHERE id > 0 WITH LOCAL CHECK OPTION', 'alter-view', values=['CASCADED','LOCAL'], note='视图须已存在；权限与创建相同'),
]
BRANCHES['15.1-CREATE-DATABASE']=[
 B('basic','CREATE DATABASE','创建数据库（基本形态）','CREATE DATABASE d1', 'create-database', pre=['具备 CREATE 权限']),
 B('if-not-exists','IF NOT EXISTS','库已存在时不报错','CREATE DATABASE IF NOT EXISTS d1', 'create-database'),
 B('schema','CREATE SCHEMA','SCHEMA 同义词','CREATE SCHEMA d1', 'create-database', note='CREATE SCHEMA 与 CREATE DATABASE 同义；不等同于 CREATE TABLE'),
 B('charset','CHARACTER SET','设置默认字符集','CREATE DATABASE d1 CHARACTER SET utf8mb4', 'create-database', values=['utf8mb4','utf8mb3','latin1']),
 B('collate','COLLATE','设置默认排序规则','CREATE DATABASE d1 COLLATE utf8mb4_0900_ai_ci', 'create-database', values=['utf8mb4_0900_ai_ci','utf8mb4_bin']),
 B('encryption','ENCRYPTION','设置数据库默认加密','CREATE DATABASE d1 ENCRYPTION = \'N\'', 'create-database', values=['Y','N'], env=['keyring']),
 B('multiple','multiple create_option','并列多个创建选项','CREATE DATABASE d1 CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci', 'create-database', repeatable='create_option 可多个、顺序不限'),
]
BRANCHES['15.1-CREATE-EVENT']=[
 B('at','ON SCHEDULE AT','一次性时间点调度','CREATE EVENT e ON SCHEDULE AT CURRENT_TIMESTAMP + INTERVAL 1 HOUR DO SELECT 1', 'create-event', pre=['EVENT 权限','事件调度器已开启'], env=['event_scheduler'], deps=['15.1-CREATE-DATABASE']),
 B('every','ON SCHEDULE EVERY','周期调度','CREATE EVENT e ON SCHEDULE EVERY 1 DAY DO SELECT 1', 'create-event', env=['event_scheduler'], deps=['15.1-CREATE-EVENT']),
 B('starts-ends','STARTS/ENDS','周期调度起止时间','CREATE EVENT e ON SCHEDULE EVERY 1 HOUR STARTS CURRENT_TIMESTAMP + INTERVAL 1 HOUR ENDS CURRENT_TIMESTAMP + INTERVAL 1 DAY DO SELECT 1', 'create-event', env=['event_scheduler']),
 B('completion','ON COMPLETION','完成后保留/不保留','CREATE EVENT e ON SCHEDULE AT CURRENT_TIMESTAMP + INTERVAL 1 HOUR ON COMPLETION PRESERVE DO SELECT 1', 'create-event', values=['PRESERVE','NOT PRESERVE'], env=['event_scheduler']),
 B('if-not-exists','IF NOT EXISTS','事件已存在时不报错','CREATE EVENT IF NOT EXISTS e ON SCHEDULE AT CURRENT_TIMESTAMP + INTERVAL 1 HOUR DO SELECT 1', 'create-event', env=['event_scheduler']),
 B('status','ENABLE/DISABLE','创建时启用/禁用/从库禁用','CREATE EVENT e ON SCHEDULE AT CURRENT_TIMESTAMP + INTERVAL 1 HOUR DISABLE DO SELECT 1', 'create-event', values=['ENABLE','DISABLE','DISABLE ON SLAVE'], env=['event_scheduler'], note='DISABLE ON SLAVE 为 8.0.22 旧同步术语'),
 B('definer','DEFINER','指定事件 DEFINER','CREATE DEFINER = CURRENT_USER EVENT e ON SCHEDULE AT CURRENT_TIMESTAMP + INTERVAL 1 HOUR DO SELECT 1', 'create-event', env=['event_scheduler']),
 B('comment','COMMENT','事件注释','CREATE EVENT e ON SCHEDULE AT CURRENT_TIMESTAMP + INTERVAL 1 HOUR COMMENT \'note\' DO SELECT 1', 'create-event', env=['event_scheduler']),
 B('body-compound','DO compound body','事件体为复合语句','CREATE EVENT e ON SCHEDULE AT CURRENT_TIMESTAMP + INTERVAL 1 HOUR DO BEGIN SELECT 1; END', 'create-event', env=['event_scheduler'], note='复合语句语法见 15.6'),
]
BRANCHES['15.1-CREATE-FUNCTION-LOADABLE']=[
 B('basic','CREATE FUNCTION ... SONAME','创建可加载函数（基本形态）','CREATE FUNCTION f_udf RETURNS STRING SONAME \'libudf.so\'', 'create-function-loadable', pre=['mysql 系统库 INSERT 权限','plugin_dir 下存在库文件'], env=['plugin_dir'], deps=['15.1-CREATE-FUNCTION-LOADABLE'], note='RETURNS 与 SONAME 在 8.0.22 均必需'),
 B('aggregate','AGGREGATE','创建可加载聚合函数','CREATE AGGREGATE FUNCTION f_agg RETURNS REAL SONAME \'libudf.so\'', 'create-function-loadable', env=['plugin_dir']),
 B('returns','RETURNS type','选择返回类型','CREATE FUNCTION f_udf RETURNS INTEGER SONAME \'libudf.so\'', 'create-function-loadable', values=['STRING','INTEGER','REAL','DECIMAL'], env=['plugin_dir'], note='DECIMAL 实际按字符串返回'),
 B('soname','SONAME','指定共享库名','CREATE FUNCTION f_udf RETURNS STRING SONAME \'libudf.so\'', 'create-function-loadable', env=['plugin_dir'], note='库文件位于 plugin_dir；升级需先 DROP 再 CREATE'),
 B('if-not-exists','IF NOT EXISTS','可加载函数已存在时不报错','CREATE FUNCTION IF NOT EXISTS f_udf RETURNS STRING SONAME \'libudf.so\'', 'create-function-loadable', status='version_excluded', introduced='8.0.29', env=['plugin_dir'], note='8.0.29 起支持；8.0.22 不支持'),
]
BRANCHES['15.1-CREATE-INDEX']=[
 B('basic','CREATE INDEX','创建普通索引','CREATE INDEX idx_c1 ON t (c1)', 'create-index', pre=['表 t 存在','INDEX/ALTER 权限'], deps=['15.1-CREATE-TABLE']),
 B('unique','UNIQUE','创建唯一索引','CREATE UNIQUE INDEX uq_c1 ON t (c1)', 'create-index'),
 B('fulltext','FULLTEXT','创建全文索引','CREATE FULLTEXT INDEX ft_c1 ON t (c1)', 'create-index', env=['innodb_or_myisam']),
 B('spatial','SPATIAL','创建空间索引','CREATE SPATIAL INDEX sp_g ON t (g)', 'create-index', pre=['列 NOT NULL 且为空间类型'], env=['innodb_or_myisam']),
 B('prefix','key_part prefix','为字符串列建前缀索引','CREATE INDEX idx_c1 ON t (c1(10))', 'create-index', values=['前缀长度','单位：字符/字节按类型'], note='前缀长度受索引键长限制'),
 B('expr','functional key part','表达式键部分','CREATE INDEX idx_expr ON t ((c1 + 1))', 'create-index', note='表达式键部分需额外括号；受确定性/类型规则约束'),
 B('order','ASC|DESC','键部分排序方向','CREATE INDEX idx_c1 ON t (c1 DESC)', 'create-index', values=['ASC','DESC'], note='8.0 支持降序索引；引擎支持有限'),
 B('using','USING BTREE|HASH','指定索引类型','CREATE INDEX idx_c1 ON t (c1) USING BTREE', 'create-index', values=['BTREE','HASH'], note='HASH 主要适用于 MEMORY/NDB'),
 B('key-block-size','KEY_BLOCK_SIZE','指定索引块大小','CREATE INDEX idx_c1 ON t (c1) KEY_BLOCK_SIZE = 8', 'create-index', env=['innodb_or_myisam']),
 B('parser','WITH PARSER','全文索引解析器','CREATE FULLTEXT INDEX ft_c1 ON t (c1) WITH PARSER ngram', 'create-index', env=['innodb_or_myisam'], note='解析器需已安装'),
 B('comment','COMMENT','索引注释','CREATE INDEX idx_c1 ON t (c1) COMMENT \'note\'', 'create-index'),
 B('visible','VISIBLE|INVISIBLE','索引可见性','CREATE INDEX idx_c1 ON t (c1) INVISIBLE', 'create-index', values=['VISIBLE','INVISIBLE'], note='不可见索引在 8.0.22 可用；不同于不可见列（8.0.23+）', deps=['invisible-indexes']),
 B('engine-attrs','ENGINE_ATTRIBUTE/SECONDARY_ENGINE_ATTRIBUTE','引擎属性字符串','CREATE INDEX idx_c1 ON t (c1) ENGINE_ATTRIBUTE = \'{"k":"v"}\'', 'create-index', note='引擎特定属性；语义由引擎定义'),
 B('algorithm','ALGORITHM','指定 DDL 算法','CREATE INDEX idx_c1 ON t (c1) ALGORITHM=INPLACE', 'create-index', values=['DEFAULT','INPLACE','COPY'], deps=['innodb-online-ddl-operations']),
 B('lock','LOCK','指定 DDL 锁','CREATE INDEX idx_c1 ON t (c1) LOCK=NONE', 'create-index', values=['DEFAULT','NONE','SHARED','EXCLUSIVE'], deps=['innodb-online-ddl-operations']),
]
BRANCHES['15.1-CREATE-LOGFILE-GROUP']=[
 B('basic','CREATE LOGFILE GROUP','创建日志文件组（基本形态）','CREATE LOGFILE GROUP lg ADD UNDOFILE \'undo.log\' ENGINE=NDB', 'create-logfile-group', pre=['NDB Cluster 可用','NDB 管理权限'], env=['ndb'], note='ADD UNDOFILE 必需且仅一次；ENGINE 必填'),
 B('initial-size','INITIAL_SIZE','设置 UNDO 文件初始大小','CREATE LOGFILE GROUP lg ADD UNDOFILE \'undo.log\' INITIAL_SIZE=64M ENGINE=NDB', 'create-logfile-group', env=['ndb'], values=['字节/K/M/G；默认 128M']),
 B('undo-buffer','UNDO_BUFFER_SIZE','设置 UNDO 缓冲大小','CREATE LOGFILE GROUP lg ADD UNDOFILE \'undo.log\' UNDO_BUFFER_SIZE=8M ENGINE=NDB', 'create-logfile-group', env=['ndb']),
 B('redo-buffer','REDO_BUFFER_SIZE','设置 REDO 缓冲大小','CREATE LOGFILE GROUP lg ADD UNDOFILE \'undo.log\' REDO_BUFFER_SIZE=8M ENGINE=NDB', 'create-logfile-group', env=['ndb']),
 B('nodegroup','NODEGROUP','归属节点组','CREATE LOGFILE GROUP lg ADD UNDOFILE \'undo.log\' NODEGROUP=0 ENGINE=NDB', 'create-logfile-group', env=['ndb']),
 B('wait','WAIT','等待创建完成','CREATE LOGFILE GROUP lg ADD UNDOFILE \'undo.log\' WAIT ENGINE=NDB', 'create-logfile-group', env=['ndb']),
 B('comment','COMMENT','日志文件组注释','CREATE LOGFILE GROUP lg ADD UNDOFILE \'undo.log\' COMMENT \'note\' ENGINE=NDB', 'create-logfile-group', env=['ndb']),
 B('engine','ENGINE','指定 NDB 引擎','CREATE LOGFILE GROUP lg ADD UNDOFILE \'undo.log\' ENGINE=NDBCLUSTER', 'create-logfile-group', env=['ndb'], values=['NDB','NDBCLUSTER']),
]
BRANCHES['15.1-CREATE-PROCEDURE']=[
 B('basic','CREATE PROCEDURE','创建存储过程','CREATE PROCEDURE p() SELECT 1', 'create-procedure', pre=['CREATE ROUTINE 权限'], note='参数括号必须存在；无参写 ()'),
 B('params-in','IN','IN 参数','CREATE PROCEDURE p(IN x INT) SELECT x', 'create-procedure'),
 B('params-out','OUT|INOUT','OUT/INOUT 参数','CREATE PROCEDURE p(OUT y INT) SET y = 1', 'create-procedure', values=['IN','OUT','INOUT'], note='OUT/INOUT 必须为变量；过程体复合语句见 15.6'),
 B('characteristics','characteristic','例程特性','CREATE PROCEDURE p() COMMENT \'note\' LANGUAGE SQL NOT DETERMINISTIC SQL SECURITY INVOKER SELECT 1', 'create-procedure', values=['COMMENT','LANGUAGE SQL','[NOT] DETERMINISTIC','CONTAINS/NO/READS/MODIFIES SQL','SQL SECURITY'], repeatable='多个 characteristic 可并列'),
 B('definer','DEFINER','指定 DEFINER','CREATE DEFINER = CURRENT_USER PROCEDURE p() SELECT 1', 'create-procedure'),
 B('body-compound','BEGIN...END body','复合语句过程体','CREATE PROCEDURE p() BEGIN SELECT 1; END', 'create-procedure', note='过程体语法见 15.6'),
 B('if-not-exists','IF NOT EXISTS','过程已存在时不报错','CREATE PROCEDURE IF NOT EXISTS p() SELECT 1', 'create-procedure', status='version_excluded', introduced='8.0.29', note='8.0.29 起；8.0.22 不支持'),
]
BRANCHES['15.1-CREATE-FUNCTION-STORED']=[
 B('basic','CREATE FUNCTION (stored)','创建存储函数','CREATE FUNCTION f() RETURNS INT DETERMINISTIC RETURN 1', 'create-procedure', pre=['CREATE ROUTINE 权限','RETURNS 与含 RETURN 的函数体'], note='15.1.14 仅导航；语法权威 15.1.17；RETURNS 必需'),
 B('param','func_parameter','函数参数（只能是 IN）','CREATE FUNCTION f(x INT) RETURNS INT DETERMINISTIC RETURN x + 1', 'create-procedure', values=['param_name type'], note='不允许 OUT/INOUT；参数类型为任意 MySQL 数据类型'),
 B('returns','RETURNS type','声明返回类型','CREATE FUNCTION f() RETURNS VARCHAR(20) DETERMINISTIC RETURN \'x\'', 'create-procedure'),
 B('characteristics','characteristic','函数特性','CREATE FUNCTION f() RETURNS INT DETERMINISTIC NO SQL SQL SECURITY INVOKER RETURN 1', 'create-procedure', repeatable='多个 characteristic 可并列'),
 B('return-body','RETURN expression','函数体必须包含 RETURN','CREATE FUNCTION f() RETURNS INT DETERMINISTIC RETURN (SELECT 1)', 'create-procedure', deps=['15.1-CREATE-FUNCTION-STORED']),
 B('body-compound','BEGIN...END body','复合语句函数体','CREATE FUNCTION f() RETURNS INT DETERMINISTIC BEGIN RETURN 1; END', 'create-procedure', note='函数体不得返回结果集；见 15.6'),
 B('if-not-exists','IF NOT EXISTS','存储函数已存在时不报错','CREATE FUNCTION IF NOT EXISTS f() RETURNS INT DETERMINISTIC RETURN 1', 'create-procedure', status='version_excluded', introduced='8.0.29', note='8.0.29 起；8.0.22 不支持'),
 B('nav-note','15.1.14 navigation','15.1.14 CREATE FUNCTION 仅导航','CREATE FUNCTION f() RETURNS INT DETERMINISTIC RETURN 1', 'create-function', kind='navigation', note='15.1.14 只有指向存储/可加载的说明，不是存储函数语法来源；保留旧链接仅作导航'),
]
BRANCHES['15.1-CREATE-SERVER']=[
 B('basic','CREATE SERVER','创建 FEDERATED 服务器定义','CREATE SERVER s FOREIGN DATA WRAPPER mysql OPTIONS (HOST \'127.0.0.1\', DATABASE \'db1\', USER \'u1\', PASSWORD \'p1\', PORT 3306)', 'create-server', pre=['SUPER 权限','FEDERATED 可用'], env=['federated']),
 B('host','HOST','主机名选项','CREATE SERVER s FOREIGN DATA WRAPPER mysql OPTIONS (HOST \'127.0.0.1\')', 'create-server', env=['federated']),
 B('database','DATABASE','默认数据库选项','CREATE SERVER s FOREIGN DATA WRAPPER mysql OPTIONS (DATABASE \'db1\')', 'create-server', env=['federated']),
 B('user','USER','用户名选项','CREATE SERVER s FOREIGN DATA WRAPPER mysql OPTIONS (USER \'u1\')', 'create-server', env=['federated']),
 B('password','PASSWORD','密码选项','CREATE SERVER s FOREIGN DATA WRAPPER mysql OPTIONS (PASSWORD \'p1\')', 'create-server', env=['federated']),
 B('socket','SOCKET','Unix socket 选项','CREATE SERVER s FOREIGN DATA WRAPPER mysql OPTIONS (SOCKET \'/tmp/mysql.sock\')', 'create-server', env=['federated']),
 B('owner','OWNER','所有者选项','CREATE SERVER s FOREIGN DATA WRAPPER mysql OPTIONS (OWNER \'root\')', 'create-server', env=['federated']),
 B('port','PORT','端口选项','CREATE SERVER s FOREIGN DATA WRAPPER mysql OPTIONS (PORT 3306)', 'create-server', env=['federated'], values=['数字字面量']),
 B('options-multiple','OPTIONS','并列多个选项','CREATE SERVER s FOREIGN DATA WRAPPER mysql OPTIONS (HOST \'127.0.0.1\', PORT 3306)', 'create-server', env=['federated'], repeatable='OPTIONS 内可多个 option'),
]
BRANCHES['15.1-CREATE-SPATIAL-REFERENCE-SYSTEM']=[
 B('create','CREATE SPATIAL REFERENCE SYSTEM','创建 SRID 定义','CREATE SPATIAL REFERENCE SYSTEM 4120 NAME \'srs1\' DEFINITION \'GEOGCS["srs1"]\'', 'create-spatial-reference-system', pre=['SUPER 权限'], note='SRID 为 32 位无符号整数；属性顺序任意且各一次'),
 B('or-replace','CREATE OR REPLACE','存在同 SRID 时替换','CREATE OR REPLACE SPATIAL REFERENCE SYSTEM 4120 NAME \'srs1\' DEFINITION \'GEOGCS["srs1"]\'', 'create-spatial-reference-system', note='若 SRID 正被列使用则替换报错'),
 B('if-not-exists','IF NOT EXISTS','SRID 已存在时不报错','CREATE SPATIAL REFERENCE SYSTEM IF NOT EXISTS 4120 NAME \'srs1\' DEFINITION \'GEOGCS["srs1"]\'', 'create-spatial-reference-system'),
 B('name','NAME','SRS 名称属性','CREATE SPATIAL REFERENCE SYSTEM 4120 NAME \'srs1\' DEFINITION \'GEOGCS["srs1"]\'', 'create-spatial-reference-system'),
 B('definition','DEFINITION','SRS 定义属性','CREATE SPATIAL REFERENCE SYSTEM 4120 NAME \'srs1\' DEFINITION \'GEOGCS["srs1"]\'', 'create-spatial-reference-system', deps=['spatial-reference-systems'], note='WKT 定义内容语法属 13.4.5'),
 B('organization','ORGANIZATION','组织与 ID 属性','CREATE SPATIAL REFERENCE SYSTEM 4120 NAME \'srs1\' DEFINITION \'GEOGCS["srs1"]\' ORGANIZATION \'EPSG\' IDENTIFIED BY 4326', 'create-spatial-reference-system'),
 B('description','DESCRIPTION','SRS 描述属性','CREATE SPATIAL REFERENCE SYSTEM 4120 NAME \'srs1\' DEFINITION \'GEOGCS["srs1"]\' DESCRIPTION \'note\'', 'create-spatial-reference-system'),
]
CT='CREATE TABLE t (id INT)'
BRANCHES['15.1-CREATE-TABLE']=[
 B('base','CREATE TABLE (...)', '创建基表（列定义形态）','CREATE TABLE t (id INT, c1 VARCHAR(20))', 'create-table', pre=['CREATE 权限','表不存在'], note='列定义、索引、约束可组合；数据类型的完整目录见 13'),
 B('if-not-exists','IF NOT EXISTS','表已存在时不报错','CREATE TABLE IF NOT EXISTS t (id INT)', 'create-table'),
 B('temporary','TEMPORARY','创建会话级临时表','CREATE TEMPORARY TABLE t_tmp (id INT)', 'create-temporary-table', deps=['15.1-CREATE-TEMPORARY-TABLE'], note='临时表与永久表同名时优先临时表；部分 DDL 限制不同'),
 B('like','LIKE old_tbl','按已有表结构建表','CREATE TABLE t_like LIKE t', 'create-table-like', deps=['15.1-CREATE-TABLE-LIKE'], note='不复制数据；保留列/索引/生成列等结构信息'),
 B('like-paren','(LIKE old_tbl)','括号形式的 LIKE','CREATE TABLE t_like (LIKE t)', 'create-table-like', deps=['15.1-CREATE-TABLE-LIKE']),
 B('as-select','AS SELECT','按 SELECT 结果建表并插入','CREATE TABLE t_sel AS SELECT id, c1 FROM t', 'create-table-select', deps=['15.1-CREATE-TABLE-SELECT','15.2-SELECT'], note='查询语义见 15.2；列名/类型由结果列推导'),
 B('as-table','AS TABLE','按 TABLE 语句结果建表','CREATE TABLE t_sel AS TABLE t', 'create-table-select', deps=['15.1-CREATE-TABLE-SELECT','15.2-TABLE']),
 B('as-values','AS VALUES','按 VALUES 结果建表','CREATE TABLE t_vals AS VALUES ROW(1), ROW(2)', 'create-table-select', deps=['15.1-CREATE-TABLE-SELECT','15.2-VALUES'], note='VALUES 作为查询源需别名/列名推导规则'),
 B('ignore-replace','IGNORE|REPLACE','CREATE TABLE SELECT 的冲突处理','CREATE TABLE t_sel IGNORE AS SELECT id FROM t', 'create-table-select', values=['IGNORE','REPLACE'], deps=['15.1-CREATE-TABLE-SELECT']),
 B('column-null','NULL|NOT NULL','列可空属性','CREATE TABLE t (id INT NOT NULL, c1 INT NULL)', 'create-table', values=['NULL','NOT NULL']),
 B('column-default','DEFAULT','列默认值','CREATE TABLE t (id INT DEFAULT 0)', 'create-table', note='可 DEFAULT (expr)；默认值与类型/SQL mode 规则相关，见 13.6/7.1.11'),
 B('column-auto-inc','AUTO_INCREMENT','自增列属性','CREATE TABLE t (id INT NOT NULL AUTO_INCREMENT PRIMARY KEY)', 'create-table', deps=['15.1-AUTO-INCREMENT'], note='需索引；每表最多一个；不能有 DEFAULT'),
 B('column-unique','UNIQUE','列级唯一','CREATE TABLE t (id INT UNIQUE)', 'create-table'),
 B('column-primary','PRIMARY KEY','列级主键','CREATE TABLE t (id INT PRIMARY KEY)', 'create-table'),
 B('column-comment','COMMENT','列注释','CREATE TABLE t (id INT COMMENT \'note\')', 'create-table', note='NDB 列注释另有 8.0.30+ 选项，见 NDB 分支'),
 B('column-charset','CHARACTER SET/COLLATE','列字符集与排序规则','CREATE TABLE t (c1 VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin)', 'create-table', note='仅字符串/文本类型适用'),
 B('column-check','CHECK','列级 CHECK','CREATE TABLE t (id INT CHECK (id > 0))', 'create-table-check-constraints', deps=['15.1-CHECK'], note='8.0.16 起强制执行'),
 B('column-generated','GENERATED ALWAYS AS','列级生成列','CREATE TABLE t (a INT, b INT GENERATED ALWAYS AS (a + 1) VIRTUAL)', 'create-table-generated-columns', deps=['15.1-GENERATED-COLUMN']),
 B('column-visible','VISIBLE|INVISIBLE','列可见性','CREATE TABLE t (id INT INVISIBLE)', 'invisible-columns', status='version_excluded', introduced='8.0.23', note='不可见列 8.0.23 起；8.0.22 不支持；与不可见索引不同'),
 B('index','INDEX|KEY','表级普通索引','CREATE TABLE t (id INT, INDEX idx_id (id))', 'create-table', deps=['15.1-CREATE-INDEX']),
 B('unique-index','UNIQUE INDEX|KEY','表级唯一索引','CREATE TABLE t (id INT, UNIQUE KEY uq_id (id))', 'create-table'),
 B('primary-index','PRIMARY KEY (table)','表级主键','CREATE TABLE t (id INT, PRIMARY KEY (id))', 'create-table'),
 B('fulltext-index','FULLTEXT INDEX|KEY','全文索引','CREATE TABLE t (c1 TEXT, FULLTEXT KEY ft_c1 (c1))', 'create-table', env=['innodb_or_myisam'], deps=['15.1-CREATE-INDEX']),
 B('spatial-index','SPATIAL INDEX|KEY','空间索引','CREATE TABLE t (g GEOMETRY NOT NULL, SPATIAL KEY sp_g (g))', 'create-table', env=['innodb_or_myisam'], deps=['15.1-CREATE-INDEX']),
 B('foreign-key','FOREIGN KEY ... REFERENCES','表级外键','CREATE TABLE child (id INT, pid INT, FOREIGN KEY (pid) REFERENCES parent(id))', 'create-table-foreign-keys', deps=['15.1-FOREIGN-KEY'], env=['innodb_or_ndb']),
 B('check-constraint','CHECK table constraint','表级 CHECK','CREATE TABLE t (id INT, CONSTRAINT chk_id CHECK (id > 0))', 'create-table-check-constraints', deps=['15.1-CHECK']),
 B('table-engine','ENGINE','表引擎选项','CREATE TABLE t (id INT) ENGINE=InnoDB', 'create-table', values=['InnoDB','MyISAM','MEMORY','NDB','CSV','ARCHIVE']),
 B('table-auto-inc','AUTO_INCREMENT','表级自增初值','CREATE TABLE t (id INT NOT NULL AUTO_INCREMENT PRIMARY KEY) AUTO_INCREMENT=100', 'create-table', deps=['15.1-AUTO-INCREMENT']),
 B('table-charset','[DEFAULT] CHARACTER SET','表默认字符集','CREATE TABLE t (c1 VARCHAR(20)) DEFAULT CHARACTER SET utf8mb4', 'create-table'),
 B('table-collate','[DEFAULT] COLLATE','表默认排序规则','CREATE TABLE t (c1 VARCHAR(20)) DEFAULT COLLATE utf8mb4_0900_ai_ci', 'create-table'),
 B('table-comment','COMMENT','表注释','CREATE TABLE t (id INT) COMMENT=\'note\'', 'create-table'),
 B('table-row-format','ROW_FORMAT','行格式','CREATE TABLE t (id INT) ROW_FORMAT=DYNAMIC', 'create-table', values=['DEFAULT','DYNAMIC','COMPACT','REDUNDANT','FIXED','COMPRESSED'], env=['innodb_or_myisam']),
 B('table-key-block','KEY_BLOCK_SIZE','表级索引块大小','CREATE TABLE t (id INT) KEY_BLOCK_SIZE=8', 'create-table', env=['innodb_or_myisam']),
 B('table-compression','COMPRESSION','表压缩','CREATE TABLE t (id INT) COMPRESSION=\'zlib\'', 'create-table', env=['innodb_or_ndb'], note='与 ROW_FORMAT=COMPRESSED 不同；引擎相关'),
 B('table-encryption','ENCRYPTION','表加密','CREATE TABLE t (id INT) ENCRYPTION=\'Y\'', 'create-table', env=['keyring']),
 B('table-tablespace','TABLESPACE','指定表空间','CREATE TABLE t (id INT) TABLESPACE ts1', 'create-table', env=['innodb'], deps=['15.1-CREATE-TABLESPACE']),
 B('table-stats','STATS_*','统计信息选项','CREATE TABLE t (id INT) STATS_PERSISTENT=0 STATS_AUTO_RECALC=1 STATS_SAMPLE_PAGES=20', 'create-table', values=['STATS_PERSISTENT','STATS_AUTO_RECALC','STATS_SAMPLE_PAGES']),
 B('table-dirs','DATA/INDEX DIRECTORY','数据/索引目录','CREATE TABLE t (id INT) DATA DIRECTORY=\'/data/mysql\'', 'create-table', env=['myisam_or_file_per_table'], note='路径受 secure_file_priv/引擎限制'),
 B('table-union','UNION','MERGE 表联合','CREATE TABLE t_m (id INT) ENGINE=MERGE UNION=(t1,t2)', 'create-table', env=['merge'], deps=['15.1-CREATE-TABLE']),
 B('table-insert-method','INSERT_METHOD','MERGE 表插入方式','CREATE TABLE t_m (id INT) ENGINE=MERGE UNION=(t1,t2) INSERT_METHOD=LAST', 'create-table', values=['NO','FIRST','LAST'], env=['merge']),
 B('table-checksum','CHECKSUM','表校验和选项','CREATE TABLE t (id INT) CHECKSUM=1', 'create-table', env=['myisam']),
 B('table-delay-key','DELAY_KEY_WRITE','延迟键写入','CREATE TABLE t (id INT) DELAY_KEY_WRITE=1', 'create-table', env=['myisam']),
 B('table-pack-keys','PACK_KEYS','索引键压缩','CREATE TABLE t (c1 CHAR(20)) PACK_KEYS=1', 'create-table', env=['myisam']),
 B('table-avg-row','AVG_ROW_LENGTH/MAX_ROWS/MIN_ROWS','行长度/行数提示','CREATE TABLE t (id INT) AVG_ROW_LENGTH=20 MAX_ROWS=1000 MIN_ROWS=10', 'create-table', env=['myisam_or_ndb']),
 B('table-autoextend','AUTOEXTEND_SIZE','表自动扩展大小','CREATE TABLE t (id INT) AUTOEXTEND_SIZE=8M', 'create-table', status='version_excluded', introduced='8.0.23', env=['innodb'], note='8.0.23 引入；8.0.22 不支持；须 4MB 倍数'),
 B('table-engine-attrs','ENGINE_ATTRIBUTE/SECONDARY_ENGINE_ATTRIBUTE','表引擎属性','CREATE TABLE t (id INT) ENGINE_ATTRIBUTE=\'{"k":"v"}\'', 'create-table', note='引擎特定属性；8.0.21 起'),
 B('partition','PARTITION BY','分区表定义','CREATE TABLE t (id INT) PARTITION BY HASH(id) PARTITIONS 4', 'create-table', deps=['15.1-ALTER-TABLE-PARTITION'], note='分区定义细目属 26.1/26.2；此处只覆盖主形态'),
 B('ndb-comment','NDB column comment','NDB 列注释选项','CREATE TABLE t (b BLOB COMMENT \'NDB_COLUMN=MAX_BLOB_PART_SIZE\') ENGINE=NDB', 'create-table-ndb-comment-options', env=['ndb'], note='NDB 专用；MAX_BLOB_PART_SIZE 可用；BLOB_INLINE_SIZE 属 8.0.30+'),
 B('ndb-blob-inline','NDB BLOB_INLINE_SIZE','NDB 列注释内联大小','CREATE TABLE t (b BLOB COMMENT \'NDB_COLUMN=BLOB_INLINE_SIZE=4096\') ENGINE=NDB', 'create-table-ndb-comment-options', status='version_excluded', introduced='8.0.30', env=['ndb'], note='8.0.30+；8.0.41+ 对 TINYBLOB 禁用；8.0.22 不支持'),
 B('gipk','GENERATED INVISIBLE PRIMARY KEY','NDB/InnoDB 隐式生成不可见主键','CREATE TABLE t (id INT) ENGINE=InnoDB', 'create-table-gipks', status='version_excluded', introduced='8.0.30', env=['innodb'], note='GIPK 8.0.30 引入；8.0.32 副本行为；8.0.22 不支持'),
 B('files','files created','CREATE TABLE 附属文件（.frm/.ibd 等）','CREATE TABLE t (id INT) ENGINE=InnoDB', 'create-table-files', kind='note', note='文件创建属副作用参考，不是语法选择'),
 B('silent','silent column changes','静默列规格变更','CREATE TABLE t (c1 VARCHAR(10))', 'silent-column-changes', kind='note', note='比较/注意事项；不单独作为语法选择'),
]
BRANCHES['15.1-AUTO-INCREMENT']=[
 B('column','AUTO_INCREMENT column','自增列声明','CREATE TABLE t (id INT NOT NULL AUTO_INCREMENT PRIMARY KEY)', 'create-table', deps=['15.1-CREATE-TABLE'], note='必须是索引列；每表至多一个；不能有 DEFAULT'),
 B('index-key','indexed','自增列必须被索引','CREATE TABLE t (id INT NOT NULL AUTO_INCREMENT, KEY idx_id (id))', 'create-table', deps=['15.1-CREATE-TABLE'], note='InnoDB 要求自增列是某索引第一列/唯一列；不要求 PRIMARY/UNIQUE'),
 B('insert-null-zero','NULL/0','写入 NULL/0 生成下一个值','INSERT INTO t (id) VALUES (NULL)', 'create-table', deps=['15.2-INSERT'], note='SQL mode NO_AUTO_VALUE_ON_ZERO 下 0 原样存储；见 7.1.11'),
 B('initial','table AUTO_INCREMENT','表级初始/下一值','CREATE TABLE t (id INT NOT NULL AUTO_INCREMENT PRIMARY KEY) AUTO_INCREMENT=100', 'create-table', deps=['15.1-CREATE-TABLE']),
 B('last-insert-id','LAST_INSERT_ID()','取回最近生成值','SELECT LAST_INSERT_ID()', 'create-table', deps=['14.15'], note='连接级函数，非 DDL 子句'),
 B('no-auto-zero','NO_AUTO_VALUE_ON_ZERO','0 不触发自增','SET sql_mode = \'NO_AUTO_VALUE_ON_ZERO\'', 'sql-mode', deps=['7.1.11'], note='SQL mode 依赖；见 7.1.11'),
 B('float-deprecated','FLOAT/DOUBLE AUTO_INCREMENT','浮点自增列（8.0.17 起弃用）','CREATE TABLE t (f DOUBLE NOT NULL AUTO_INCREMENT PRIMARY KEY)', 'create-table', note='8.0.22 仍接受但已弃用；不建议新用法'),
 B('myisam-second','MyISAM composite key','MyISAM 复合索引第二列自增','CREATE TABLE t (a INT, b INT NOT NULL AUTO_INCREMENT, PRIMARY KEY (a,b)) ENGINE=MyISAM', 'create-table', env=['myisam'], note='MyISAM 特有；InnoDB 不支持'),
 B('innodb-lock-mode','innodb_autoinc_lock_mode','InnoDB 自增锁模式','SELECT @@innodb_autoinc_lock_mode', 'innodb-auto-increment-handling', kind='dependency', env=['innodb'], note='0/1/2 模式影响并发与复制；属 17.6.1.6'),
 B('ndb','NDB auto increment','NDB 自增行为','CREATE TABLE t (id INT NOT NULL AUTO_INCREMENT PRIMARY KEY) ENGINE=NDB', 'create-table', env=['ndb'], note='NDB 表选项与批处理另见 25 章'),
]
BRANCHES['15.1-CREATE-TEMPORARY-TABLE']=[
 B('basic','CREATE TEMPORARY TABLE','创建临时表','CREATE TEMPORARY TABLE t_tmp (id INT)', 'create-temporary-table', pre=['CREATE TEMPORARY TABLES 权限'], note='会话级；断开连接自动删除'),
 B('if-not-exists','IF NOT EXISTS','临时表已存在时不报错','CREATE TEMPORARY TABLE IF NOT EXISTS t_tmp (id INT)', 'create-temporary-table'),
 B('like','LIKE','按已有表结构建临时表','CREATE TEMPORARY TABLE t_tmp LIKE t', 'create-temporary-table', deps=['15.1-CREATE-TABLE-LIKE']),
 B('as-select','AS SELECT','按查询结果建临时表','CREATE TEMPORARY TABLE t_tmp AS SELECT id FROM t', 'create-temporary-table', deps=['15.1-CREATE-TABLE-SELECT']),
 B('ignore-replace','IGNORE|REPLACE','查询建表冲突处理','CREATE TEMPORARY TABLE t_tmp IGNORE AS SELECT id FROM t', 'create-temporary-table', values=['IGNORE','REPLACE']),
 B('partition','PARTITION BY','临时表分区','CREATE TEMPORARY TABLE t_tmp (id INT) PARTITION BY HASH(id) PARTITIONS 2', 'create-temporary-table', note='临时表分区支持受引擎/限制影响'),
]
BRANCHES['15.1-CREATE-TABLE-LIKE']=[
 B('like','LIKE old_tbl','LIKE 形式','CREATE TABLE t_new LIKE t_old', 'create-table-like', deps=['15.1-CREATE-TABLE'], note='不复制数据；保留生成列/索引等结构'),
 B('like-paren','(LIKE old_tbl)','括号 LIKE 形式','CREATE TABLE t_new (LIKE t_old)', 'create-table-like'),
 B('temporary','TEMPORARY ... LIKE','创建临时表并复制结构','CREATE TEMPORARY TABLE t_new LIKE t_old', 'create-table-like', deps=['15.1-CREATE-TEMPORARY-TABLE']),
 B('if-not-exists','IF NOT EXISTS','表已存在时不报错','CREATE TABLE IF NOT EXISTS t_new LIKE t_old', 'create-table-like'),
]
BRANCHES['15.1-CREATE-TABLE-SELECT']=[
 B('as-select','AS SELECT','CREATE TABLE ... AS SELECT','CREATE TABLE t_new AS SELECT id FROM t', 'create-table-select', pre=['CREATE 权限','SELECT 权限'], deps=['15.2-SELECT'], note='查询语义归 15.2'),
 B('as-table','AS TABLE','使用 TABLE 语句作为查询源','CREATE TABLE t_new AS TABLE t', 'create-table-select', deps=['15.2-TABLE']),
 B('as-values','AS VALUES','使用 VALUES 作为查询源','CREATE TABLE t_new AS VALUES ROW(1), ROW(2)', 'create-table-select', deps=['15.2-VALUES'], note='VALUES 需可推导列名/别名'),
 B('column-list','(column_list)','显式列定义/列名','CREATE TABLE t_new (id INT) AS SELECT 1 AS id', 'create-table-select', note='显式列定义与查询结果列需兼容'),
 B('ignore','IGNORE','忽略可转成警告的冲突','CREATE TABLE t_new IGNORE AS SELECT id FROM t', 'create-table-select'),
 B('replace','REPLACE','用查询结果替换冲突行','CREATE TABLE t_new REPLACE AS SELECT id FROM t', 'create-table-select'),
 B('temporary','CREATE TEMPORARY ... AS','临时表 + AS 查询','CREATE TEMPORARY TABLE t_tmp AS SELECT id FROM t', 'create-table-select', deps=['15.1-CREATE-TEMPORARY-TABLE']),
 B('no-as','omit AS','省略 AS 关键字','CREATE TABLE t_new SELECT id FROM t', 'create-table-select', note='AS 可省略'),
]
BRANCHES['15.1-FOREIGN-KEY']=[
 B('basic','FOREIGN KEY ... REFERENCES','外键约束基本形态','CREATE TABLE child (pid INT, CONSTRAINT fk_pid FOREIGN KEY (pid) REFERENCES parent(id))', 'create-table-foreign-keys', pre=['父/子表存在且引擎支持'], env=['innodb_or_ndb'], deps=['15.1-CREATE-TABLE'], note='用于 CREATE/ALTER TABLE；外键用于子表'),
 B('constraint-symbol','[CONSTRAINT [symbol]]','命名外键约束','CREATE TABLE child (pid INT, CONSTRAINT fk_pid FOREIGN KEY (pid) REFERENCES parent(id))', 'create-table-foreign-keys', note='省略符号时自动命名'),
 B('index-name','[index_name]','外键索引名','CREATE TABLE child (pid INT, CONSTRAINT fk_pid FOREIGN KEY fk_idx (pid) REFERENCES parent(id))', 'create-table-foreign-keys', env=['innodb_or_ndb']),
 B('referenced-columns','REFERENCES tbl (cols)','引用父表列','CREATE TABLE child (pid INT, FOREIGN KEY (pid) REFERENCES parent(id))', 'create-table-foreign-keys', note='被引用列需有索引/唯一性条件'),
 B('match','MATCH FULL|PARTIAL|SIMPLE','MATCH 选项','CREATE TABLE child (pid INT, FOREIGN KEY (pid) REFERENCES parent(id) MATCH SIMPLE)', 'create-table-foreign-keys', values=['FULL','PARTIAL','SIMPLE'], note='MySQL 对 MATCH 实际处理有限；以手册限制为准'),
 B('on-delete-cascade','ON DELETE CASCADE','删除父行时级联删除子行','CREATE TABLE child (pid INT, FOREIGN KEY (pid) REFERENCES parent(id) ON DELETE CASCADE)', 'create-table-foreign-keys', env=['innodb_or_ndb']),
 B('on-delete-set-null','ON DELETE SET NULL','删除父行时子列置 NULL','CREATE TABLE child (pid INT, FOREIGN KEY (pid) REFERENCES parent(id) ON DELETE SET NULL)', 'create-table-foreign-keys', pre=['子列允许 NULL'], env=['innodb_or_ndb']),
 B('on-delete-restrict','ON DELETE RESTRICT|NO ACTION','删除父行时限制/无动作','CREATE TABLE child (pid INT, FOREIGN KEY (pid) REFERENCES parent(id) ON DELETE RESTRICT)', 'create-table-foreign-keys', values=['RESTRICT','NO ACTION','SET DEFAULT'], env=['innodb_or_ndb'], note='SET DEFAULT 被解析但引擎支持/限制以手册为准'),
 B('on-update-cascade','ON UPDATE CASCADE','更新父键时级联更新子键','CREATE TABLE child (pid INT, FOREIGN KEY (pid) REFERENCES parent(id) ON UPDATE CASCADE)', 'create-table-foreign-keys', env=['innodb_or_ndb']),
 B('on-update-set-null','ON UPDATE SET NULL','更新父键时子列置 NULL','CREATE TABLE child (pid INT, FOREIGN KEY (pid) REFERENCES parent(id) ON UPDATE SET NULL)', 'create-table-foreign-keys', pre=['子列允许 NULL'], env=['innodb_or_ndb']),
 B('actions-both','multiple actions','同时指定 ON DELETE/ON UPDATE','CREATE TABLE child (pid INT, FOREIGN KEY (pid) REFERENCES parent(id) ON DELETE CASCADE ON UPDATE CASCADE)', 'create-table-foreign-keys', env=['innodb_or_ndb']),
 B('alter-add','ALTER TABLE ADD FOREIGN KEY','在已有表上添加外键','ALTER TABLE child ADD CONSTRAINT fk_pid FOREIGN KEY (pid) REFERENCES parent(id)', 'create-table-foreign-keys', deps=['15.1-ALTER-TABLE'], env=['innodb_or_ndb']),
]
BRANCHES['15.1-CHECK']=[
 B('table-check','CHECK table constraint','表级 CHECK 约束','CREATE TABLE t (id INT, CONSTRAINT chk_id CHECK (id > 0))', 'create-table-check-constraints', deps=['15.1-CREATE-TABLE'], note='8.0.16 起强制执行；表达式结果 FALSE 违规，TRUE/UNKNOWN 通过'),
 B('column-check','CHECK column constraint','列级 CHECK 约束','CREATE TABLE t (id INT CHECK (id > 0))', 'create-table-check-constraints', deps=['15.1-CREATE-TABLE']),
 B('constraint-symbol','CONSTRAINT [symbol]','命名 CHECK 约束','CREATE TABLE t (id INT, CONSTRAINT chk_id CHECK (id > 0))', 'create-table-check-constraints', note='名称最长 64；省略时自动生成 <tbl>_chk_<n>'),
 B('enforced','ENFORCED','强制执行 CHECK','CREATE TABLE t (id INT, CONSTRAINT chk_id CHECK (id > 0) ENFORCED)', 'create-table-check-constraints', note='默认 ENFORCED'),
 B('not-enforced','NOT ENFORCED','不强制执行 CHECK','CREATE TABLE t (id INT, CONSTRAINT chk_id CHECK (id > 0) NOT ENFORCED)', 'create-table-check-constraints', note='仍保留约束元数据；CREATE/ALTER 可加，违反不阻止写入'),
 B('expr','CHECK (expr)','CHECK 布尔表达式','CREATE TABLE t (id INT, CONSTRAINT chk_id CHECK (id > 0 AND id < 100))', 'create-table-check-constraints', note='表达式限制/确定性规则以手册为准'),
 B('alter-add','ALTER TABLE ADD CHECK','在已有表上添加 CHECK','ALTER TABLE t ADD CONSTRAINT chk_id CHECK (id > 0)', 'create-table-check-constraints', deps=['15.1-ALTER-TABLE']),
 B('alter-enforced','ALTER CHECK ENFORCED','切换强制状态','ALTER TABLE t ALTER CHECK chk_id NOT ENFORCED', 'create-table-check-constraints', deps=['15.1-ALTER-TABLE']),
]
BRANCHES['15.1-GENERATED-COLUMN']=[
 B('virtual','VIRTUAL','虚拟生成列','CREATE TABLE t (a INT, b INT AS (a + 1) VIRTUAL)', 'create-table-generated-columns', deps=['15.1-CREATE-TABLE'], note='VIRTUAL 不存储，读取时计算；为默认类型'),
 B('stored','STORED','存储生成列','CREATE TABLE t (a INT, b INT AS (a + 1) STORED)', 'create-table-generated-columns', deps=['15.1-CREATE-TABLE'], note='STORED 在插入/更新时计算并存储'),
 B('default','default VIRTUAL','省略 VIRTUAL/STORED 时默认 VIRTUAL','CREATE TABLE t (a INT, b INT AS (a + 1))', 'create-table-generated-columns', default='VIRTUAL'),
 B('generated-always','GENERATED ALWAYS','显式 GENERATED ALWAYS','CREATE TABLE t (a INT, b INT GENERATED ALWAYS AS (a + 1) STORED)', 'create-table-generated-columns', note='GENERATED ALWAYS 可省略'),
 B('base-order','base columns','表达式可引用任意基列（不限定义顺序）','CREATE TABLE t (b INT AS (a + 1), a INT)', 'create-table-generated-columns', note='可引用任意基列；引用其他生成列时需在前面定义'),
 B('index-virtual','index on virtual','在虚拟生成列上建二级索引','CREATE TABLE t (a INT, b INT AS (a + 1) VIRTUAL, KEY idx_b (b))', 'create-table-secondary-indexes', deps=['15.1-CREATE-INDEX','15.1-ALTER-TABLE'], note='InnoDB 支持虚拟列二级索引；键长/行格式限制见 15.1.20.9'),
 B('unique-primary','UNIQUE/PRIMARY KEY','生成列上的唯一/主键约束','CREATE TABLE t (a INT, b INT AS (a + 1) STORED UNIQUE)', 'create-table-generated-columns', note='PRIMARY KEY/UNIQUE 可在列定义中声明；受索引限制'),
 B('not-null','NOT NULL','生成列 NOT NULL','CREATE TABLE t (a INT, b INT AS (a + 1) STORED NOT NULL)', 'create-table-generated-columns', note='8.0.22 中 TIMESTAMP 生成列 NOT NULL 时写入 NULL 报错'),
 B('insert-default','INSERT/UPDATE DEFAULT','显式写入生成列只允许 DEFAULT','INSERT INTO t (a, b) VALUES (1, DEFAULT)', 'create-table-generated-columns', deps=['15.2-INSERT'], note='显式写值/表达式报错；视图中的生成列只能赋 DEFAULT'),
 B('alter-add','ALTER TABLE ADD generated','在已有表上添加生成列','ALTER TABLE t ADD COLUMN b INT AS (a + 1) VIRTUAL', 'alter-table-generated-columns', deps=['15.1-ALTER-TABLE'], note='ALTER 生成列规则见 15.1.9.2'),
 B('alter-modify','ALTER TABLE MODIFY generated','修改生成列/类型/存储方式','ALTER TABLE t MODIFY COLUMN b INT AS (a + 2) STORED', 'alter-table-generated-columns', deps=['15.1-ALTER-TABLE'], note='部分修改受算法/数据转换限制'),
 B('restrictions','restrictions','生成列限制汇总','CREATE TABLE t (a INT, b INT AS (a + 1) VIRTUAL)', 'create-table-generated-columns', kind='note', note='不能用 AUTO_INCREMENT；不能以自增列为基列；禁用随机/非确定函数、变量、子查询、存储/可加载函数；外键不能引用虚拟生成列；触发器不能引用生成列'),
]
BRANCHES['15.1-CREATE-TABLESPACE']=[
 B('basic','CREATE TABLESPACE','创建 InnoDB 通用表空间','CREATE TABLESPACE ts1 ADD DATAFILE \'ts1.ibd\' ENGINE=InnoDB', 'create-tablespace', pre=['CREATE TABLESPACE 权限','InnoDB 可用'], env=['innodb']),
 B('undo','CREATE UNDO TABLESPACE','创建 undo 表空间','CREATE UNDO TABLESPACE ts_u ADD DATAFILE \'undo1.ibd\' ENGINE=InnoDB', 'create-tablespace', env=['innodb'], note='UNDO 表空间；支持 SET ACTIVE/INACTIVE（8.0.14+）'),
 B('add-datafile','ADD DATAFILE','指定数据文件','CREATE TABLESPACE ts1 ADD DATAFILE \'ts1.ibd\' ENGINE=InnoDB', 'create-tablespace', env=['innodb']),
 B('autoextend','AUTOEXTEND_SIZE (InnoDB effect)','InnoDB 自动扩展大小（8.0.23 起实际效果）','CREATE TABLESPACE ts1 ADD DATAFILE \'ts1.ibd\' AUTOEXTEND_SIZE=8M ENGINE=InnoDB', 'create-tablespace', status='version_excluded', introduced='8.0.23', env=['innodb'], note='8.0.23 起 InnoDB 生效；8.0.22 不支持该效果；须 4MB 倍数'),
 B('autoextend-ndb','AUTOEXTEND_SIZE (NDB clause)','NDB 语法中的 AUTOEXTEND_SIZE（8.0.22 可解析）','CREATE TABLESPACE ts_n USE LOGFILE GROUP lg AUTOEXTEND_SIZE=8M ENGINE=NDB', 'create-tablespace', status='parsed_ignored', env=['ndb'], note='HELP 517 在 NDB only 列出；8.0.22 可解析，InnoDB 实际效果 8.0.23 才有；本分支仅记语法位置，不声明 8.0.22 效果'),
 B('file-block-size','FILE_BLOCK_SIZE','InnoDB 文件块大小','CREATE TABLESPACE ts1 ADD DATAFILE \'ts1.ibd\' FILE_BLOCK_SIZE=8192 ENGINE=InnoDB', 'create-tablespace', env=['innodb'], note='InnoDB only；与页大小/压缩相关'),
 B('encryption','ENCRYPTION','表空间加密','CREATE TABLESPACE ts1 ADD DATAFILE \'ts1.ibd\' ENCRYPTION=\'Y\' ENGINE=InnoDB', 'create-tablespace', env=['innodb_keyring']),
 B('ndb-loggfile','USE LOGFILE GROUP','NDB 表空间绑定日志文件组','CREATE TABLESPACE ts_n USE LOGFILE GROUP lg EXTENT_SIZE=4M ENGINE=NDB', 'create-tablespace', env=['ndb'], deps=['15.1-CREATE-LOGFILE-GROUP'], note='NDB only；需已有日志文件组'),
 B('ndb-sizes','EXTENT/INITIAL/MAX/NODEGROUP','NDB 大小与节点组','CREATE TABLESPACE ts_n USE LOGFILE GROUP lg EXTENT_SIZE=4M INITIAL_SIZE=32M MAX_SIZE=128M NODEGROUP=0 ENGINE=NDB', 'create-tablespace', env=['ndb']),
 B('ndb-wait','WAIT','NDB 等待完成','CREATE TABLESPACE ts_n USE LOGFILE GROUP lg WAIT ENGINE=NDB', 'create-tablespace', env=['ndb']),
 B('ndb-comment','COMMENT','NDB 表空间注释','CREATE TABLESPACE ts_n USE LOGFILE GROUP lg COMMENT \'note\' ENGINE=NDB', 'create-tablespace', env=['ndb']),
 B('engine','ENGINE','指定 InnoDB 引擎','CREATE TABLESPACE ts1 ADD DATAFILE \'ts1.ibd\' ENGINE=InnoDB', 'create-tablespace', env=['innodb'], note='InnoDB 通用表空间；NDB 需同时 USE LOGFILE GROUP，见 engine-ndb'),
 B('engine-ndb','ENGINE=NDB + USE LOGFILE GROUP','NDB 表空间必须绑定日志文件组','CREATE TABLESPACE ts_n USE LOGFILE GROUP lg ENGINE=NDB', 'create-tablespace', env=['ndb'], deps=['15.1-CREATE-LOGFILE-GROUP'], note='NDB 分支必须含 USE LOGFILE GROUP；缺该子句时 ENGINE=NDB 不成立'),
 B('engine-attribute','ENGINE_ATTRIBUTE','引擎属性','CREATE TABLESPACE ts1 ADD DATAFILE \'ts1.ibd\' ENGINE_ATTRIBUTE=\'{"k":"v"}\' ENGINE=InnoDB', 'create-tablespace', note='保留给未来/引擎特定解释'),
]
BRANCHES['15.1-CREATE-TRIGGER']=[
 B('before-insert','BEFORE INSERT','插入前触发器','CREATE TRIGGER trg_bi BEFORE INSERT ON t FOR EACH ROW SET NEW.c1 = NEW.c1 + 0', 'create-trigger', pre=['TRIGGER 权限','表为永久表'], note='触发器不能建在 TEMPORARY 表或视图上'),
 B('after-insert','AFTER INSERT','插入后触发器','CREATE TRIGGER trg_ai AFTER INSERT ON t FOR EACH ROW SET @n = 1', 'create-trigger'),
 B('before-update','BEFORE UPDATE','更新前触发器','CREATE TRIGGER trg_bu BEFORE UPDATE ON t FOR EACH ROW SET NEW.c1 = OLD.c1', 'create-trigger'),
 B('after-update','AFTER UPDATE','更新后触发器','CREATE TRIGGER trg_au AFTER UPDATE ON t FOR EACH ROW SET @n = 1', 'create-trigger'),
 B('before-delete','BEFORE DELETE','删除前触发器','CREATE TRIGGER trg_bd BEFORE DELETE ON t FOR EACH ROW SET @n = OLD.id', 'create-trigger'),
 B('after-delete','AFTER DELETE','删除后触发器','CREATE TRIGGER trg_ad AFTER DELETE ON t FOR EACH ROW SET @n = 1', 'create-trigger'),
 B('order','FOLLOWS|PRECEDES','调整同表同事件触发器顺序','CREATE TRIGGER trg_bu2 BEFORE UPDATE ON t FOR EACH ROW FOLLOWS trg_bu SET NEW.c1 = NEW.c1', 'create-trigger', values=['FOLLOWS','PRECEDES'], note='顺序仅在同表同事件同时间点触发器间生效'),
 B('definer','DEFINER','指定 DEFINER','CREATE DEFINER = CURRENT_USER TRIGGER trg_bi BEFORE INSERT ON t FOR EACH ROW SET @n = 1', 'create-trigger'),
 B('body','trigger_body','单语句或 BEGIN...END 触发器体','CREATE TRIGGER trg_bi BEFORE INSERT ON t FOR EACH ROW BEGIN SET NEW.c1 = NEW.c1 + 0; END', 'create-trigger', note='复合语句语法见 15.6；不能返回结果集'),
 B('if-not-exists','IF NOT EXISTS','同名触发器已存在时不报错','CREATE TRIGGER IF NOT EXISTS trg_bi BEFORE INSERT ON t FOR EACH ROW SET @n = 1', 'create-trigger', status='version_excluded', introduced='8.0.29', note='8.0.29 起；8.0.22 不支持'),
]
BRANCHES['15.1-CREATE-VIEW']=[
 B('basic','CREATE VIEW','创建视图','CREATE VIEW v AS SELECT 1 AS c', 'create-view', pre=['CREATE VIEW 权限','SELECT 权限'], deps=['15.1-CREATE-DATABASE']),
 B('or-replace','OR REPLACE','视图存在时替换','CREATE OR REPLACE VIEW v AS SELECT 1 AS c', 'create-view'),
 B('algorithm','ALGORITHM','指定视图算法','CREATE ALGORITHM = MERGE VIEW v AS SELECT 1 AS c', 'create-view', values=['UNDEFINED','MERGE','TEMPTABLE']),
 B('definer','DEFINER','指定视图 DEFINER','CREATE DEFINER = CURRENT_USER VIEW v AS SELECT 1 AS c', 'create-view'),
 B('security','SQL SECURITY','视图安全上下文','CREATE SQL SECURITY INVOKER VIEW v AS SELECT 1 AS c', 'create-view', values=['DEFINER','INVOKER']),
 B('columns','column_list','显式视图列名','CREATE VIEW v (c) AS SELECT 1', 'create-view'),
 B('select','AS select_statement','视图查询定义','CREATE VIEW v AS SELECT * FROM t', 'create-view', deps=['15.2-SELECT'], note='8.0.19+ 可用 VALUES/TABLE 作为查询源'),
 B('check-cascaded','WITH CASCADED CHECK OPTION','级联检查选项','CREATE VIEW v AS SELECT * FROM t WHERE id > 0 WITH CASCADED CHECK OPTION', 'create-view', note='可省略 CASCADED 直接写 WITH CHECK OPTION'),
 B('check-local','WITH LOCAL CHECK OPTION','本地检查选项','CREATE VIEW v AS SELECT * FROM t WHERE id > 0 WITH LOCAL CHECK OPTION', 'create-view'),
]
BRANCHES['15.1-DROP-DATABASE']=[
 B('drop-database','DROP DATABASE','删除数据库及其所有表','DROP DATABASE d1', 'drop-database', pre=['DROP 权限'], deps=['15.1-CREATE-DATABASE']),
 B('drop-schema','DROP SCHEMA','SCHEMA 同义词','DROP SCHEMA d1', 'drop-database', note='与 DROP DATABASE 同义'),
 B('if-exists','IF EXISTS','库不存在时不报错','DROP DATABASE IF EXISTS d1', 'drop-database', note='不存在时产生 NOTE'),
]
BRANCHES['15.1-DROP-EVENT']=[
 B('drop-event','DROP EVENT','删除事件','DROP EVENT e', 'drop-event', pre=['EVENT 权限'], deps=['15.1-CREATE-EVENT'], note='立即停止并移除'),
 B('if-exists','IF EXISTS','事件不存在时不报错','DROP EVENT IF EXISTS e', 'drop-event'),
]
BRANCHES['15.1-DROP-FUNCTION-LOADABLE']=[
 B('drop-function','DROP FUNCTION (loadable)','删除可加载函数','DROP FUNCTION f_udf', 'drop-function-loadable', pre=['mysql 系统库 DELETE 权限'], deps=['15.1-CREATE-FUNCTION-LOADABLE'], note='删除 mysql.func 行；15.1.26 仅导航；不带库名限定'),
 B('if-exists','IF EXISTS','函数不存在时不报错','DROP FUNCTION IF EXISTS f_udf', 'drop-function-loadable'),
 B('resolve-order','resolve order','存储函数/可加载函数同名时解析顺序','DROP FUNCTION f_same', 'drop-function-loadable', note='服务器先按存储函数查找，找不到再按可加载处理；与存储函数两义相关'),
 B('nav-note','15.1.26 navigation','15.1.26 DROP FUNCTION 仅导航','DROP FUNCTION f_udf', 'drop-function', kind='navigation', note='15.1.26 只有指向存储/可加载的说明，不是可加载语法来源；语法权威 15.7.4.2'),
]
BRANCHES['15.1-DROP-INDEX']=[
 B('drop-index','DROP INDEX ... ON','删除索引','DROP INDEX idx_c1 ON t', 'drop-index', pre=['INDEX/ALTER 权限'], deps=['15.1-CREATE-INDEX'], note='映射为 ALTER TABLE DROP INDEX'),
 B('algorithm','ALGORITHM','指定算法','DROP INDEX idx_c1 ON t ALGORITHM=INPLACE', 'drop-index', values=['DEFAULT','INPLACE','COPY'], deps=['15.1-ALTER-TABLE']),
 B('lock','LOCK','指定锁','DROP INDEX idx_c1 ON t LOCK=NONE', 'drop-index', values=['DEFAULT','NONE','SHARED','EXCLUSIVE'], deps=['15.1-ALTER-TABLE']),
 B('primary','PRIMARY index name','删除主键（PRIMARY 需转义）','DROP INDEX `PRIMARY` ON t', 'drop-index', note='PRIMARY 为保留字，作为索引名须引用'),
]
BRANCHES['15.1-DROP-LOGFILE-GROUP']=[
 B('drop','DROP LOGFILE GROUP','删除 NDB 日志文件组','DROP LOGFILE GROUP lg ENGINE=NDB', 'drop-logfile-group', pre=['NDB Cluster 可用','日志文件组存在'], env=['ndb'], deps=['15.1-CREATE-LOGFILE-GROUP'], note='删除前须先删除使用该组的表空间'),
 B('engine','ENGINE','指定 NDB 引擎（必填）','DROP LOGFILE GROUP lg ENGINE=NDBCLUSTER', 'drop-logfile-group', env=['ndb'], values=['NDB','NDBCLUSTER']),
 B('dependency','dependency check','依赖表空间未清理时报错','DROP LOGFILE GROUP lg ENGINE=NDB', 'drop-logfile-group', env=['ndb'], deps=['15.1-DROP-TABLESPACE'], note='依赖检查；不是独立语法'),
]
BRANCHES['15.1-DROP-PROCEDURE']=[
 B('drop-procedure','DROP PROCEDURE','删除存储过程','DROP PROCEDURE p', 'drop-procedure', pre=['ALTER ROUTINE 权限'], deps=['15.1-CREATE-PROCEDURE']),
 B('if-exists','IF EXISTS','过程不存在时不报错','DROP PROCEDURE IF EXISTS p', 'drop-procedure'),
 B('stored-function','DROP FUNCTION (stored)','删除存储函数','DROP FUNCTION f', 'drop-procedure', deps=['15.1-CREATE-FUNCTION-STORED'], note='15.1.29 同时给出 DROP FUNCTION 存储函数形态；与可加载同名解析顺序见 15.1.26/15.7.4.2'),
 B('system-user','SYSTEM_USER check','DEFINER 含 SYSTEM_USER 时的删除权限','DROP PROCEDURE p', 'drop-procedure', kind='dependency', note='8.0.16 起：DEFINER 拥有 SYSTEM_USER 时删除者也需 SYSTEM_USER'),
]
BRANCHES['15.1-DROP-FUNCTION-STORED']=[
 B('drop-function','DROP FUNCTION (stored)','删除存储函数','DROP FUNCTION f', 'drop-procedure', pre=['ALTER ROUTINE 权限'], deps=['15.1-CREATE-FUNCTION-STORED'], note='语法权威在 15.1.29；15.1.26 仅导航'),
 B('if-exists','IF EXISTS','函数不存在时不报错','DROP FUNCTION IF EXISTS f', 'drop-procedure'),
 B('resolve-order','resolve order','与可加载函数同名时的解析顺序','DROP FUNCTION f_same', 'drop-procedure', kind='dependency', note='先按存储函数解析，找不到再按可加载函数；与 15.7.4.2 对应'),
 B('nav-note','15.1.26 navigation','15.1.26 DROP FUNCTION 仅导航','DROP FUNCTION f', 'drop-function', kind='navigation', note='15.1.26 不是存储函数语法来源；保留旧链接用于导航'),
]
BRANCHES['15.1-DROP-SERVER']=[
 B('drop','DROP SERVER','删除服务器定义','DROP SERVER s', 'drop-server', pre=['SUPER 权限'], env=['federated'], deps=['15.1-CREATE-SERVER'], note='删除 mysql.servers 行；隐式提交、不写 binlog'),
 B('if-exists','IF EXISTS','服务器定义不存在时不报错','DROP SERVER IF EXISTS s', 'drop-server', env=['federated']),
 B('federated-tables','FEDERATED tables','已创建 FEDERATED 表不受影响','DROP SERVER s', 'drop-server', kind='note', env=['federated'], note='已存在 FEDERATED 表的连接信息不回改；下次使用可能失败'),
]
BRANCHES['15.1-DROP-SPATIAL-REFERENCE-SYSTEM']=[
 B('drop','DROP SPATIAL REFERENCE SYSTEM','删除 SRS 定义','DROP SPATIAL REFERENCE SYSTEM 4120', 'drop-spatial-reference-system', pre=['SUPER 权限'], deps=['15.1-CREATE-SPATIAL-REFERENCE-SYSTEM']),
 B('if-exists','IF EXISTS','SRID 不存在时不报错','DROP SPATIAL REFERENCE SYSTEM IF EXISTS 4120', 'drop-spatial-reference-system'),
 B('in-use','SRID used by column','SRID 被列使用时不可删除','DROP SPATIAL REFERENCE SYSTEM 4120', 'drop-spatial-reference-system', kind='dependency', deps=['information-schema-st-geometry-columns-table'], note='检查 ST_GEOMETRY_COLUMNS；被使用则报错'),
 B('reserved','reserved SRID ranges','保留区间 SRID 的告警/限制','DROP SPATIAL REFERENCE SYSTEM 0', 'drop-spatial-reference-system', kind='note', note='SRID 0 不可删除；[0,32767]、[60000000,69999999]、[2000000000,2147483647] 保留区间有告警'),
]
BRANCHES['15.1-DROP-TABLE']=[
 B('drop-one','DROP TABLE','删除单表','DROP TABLE t', 'drop-table', pre=['DROP 权限']),
 B('drop-list','DROP TABLE t1,t2','删除多个表','DROP TABLE t1, t2', 'drop-table', note='列表按序处理；原子失败/IF EXISTS 行为见下'),
 B('if-exists','IF EXISTS','不存在表产生 NOTE 并继续','DROP TABLE IF EXISTS t1, t_missing', 'drop-table', note='不带 IF EXISTS 时一个不存在则整句失败'),
 B('temporary','DROP TEMPORARY TABLE','只删除当前会话临时表','DROP TEMPORARY TABLE t_tmp', 'drop-table', note='不隐式提交、不检查普通 DROP 权限；仅当前会话临时表'),
 B('restrict-cascade','RESTRICT|CASCADE','兼容解析子句','DROP TABLE t RESTRICT', 'drop-table', values=['RESTRICT','CASCADE'], note='两者被解析但无实际效果'),
 B('fk-parent','foreign key parent','被外键引用的父表删除','DROP TABLE parent', 'drop-table', kind='dependency', deps=['15.1-FOREIGN-KEY'], note='被引用父表删除报 3730；可把父子表放同一列表整体删除'),
 B('atomic','atomic DDL','多表 DROP 的原子性','DROP TABLE t1, t_missing', 'atomic-ddl', kind='dependency', deps=['15.1-ATOMIC-DDL'], note='8.0 原子 DDL；InnoDB 表类 DDL 整体提交/回滚'),
 B('implicit-commit','implicit commit','普通 DROP TABLE 隐式提交','DROP TABLE t', 'implicit-commit', kind='dependency', deps=['15.3.3'], note='DROP TEMPORARY TABLE 不隐式提交'),
 B('warnings','SHOW WARNINGS/ION','IF EXISTS 的 NOTE 观察','SHOW WARNINGS', 'show-warnings', kind='dependency', deps=['15.7.7.42'], note='观察 NOTE 1051；不是 DROP 语法选择'),
]
BRANCHES['15.1-DROP-TABLESPACE']=[
 B('drop','DROP TABLESPACE','删除表空间','DROP TABLESPACE ts1', 'drop-tablespace', pre=['DROP TABLESPACE 权限','表空间存在'], deps=['15.1-CREATE-TABLESPACE']),
 B('undo','DROP UNDO TABLESPACE','删除 undo 表空间','DROP UNDO TABLESPACE ts_u', 'drop-tablespace', env=['innodb'], note='undo 表空间必须用 UNDO 关键字且已清空'),
 B('engine','ENGINE','指定引擎','DROP TABLESPACE ts1 ENGINE=InnoDB', 'drop-tablespace', env=['innodb_or_ndb'], note='省略取 default_storage_engine；指定须与数据字典一致'),
 B('nonempty','non-empty InnoDB','InnoDB 通用表空间非空不可删','DROP TABLESPACE ts1', 'drop-tablespace', kind='dependency', env=['innodb'], note='先删除表空间内所有表'),
 B('ndb-datafiles','NDB datafiles','NDB 表空间须先移除数据文件','DROP TABLESPACE ts_n ENGINE=NDB', 'drop-tablespace', kind='dependency', env=['ndb'], deps=['15.1-ALTER-TABLESPACE'], note='先 ALTER TABLESPACE ... DROP DATAFILE'),
 B('undo-empty','empty undo','undo 表空间须已清空','DROP UNDO TABLESPACE ts_u', 'drop-tablespace', kind='dependency', env=['innodb'], deps=['15.1-ALTER-TABLESPACE'], note='先停用/清空 undo 表空间'),
]
BRANCHES['15.1-DROP-TRIGGER']=[
 B('drop','DROP TRIGGER','删除触发器','DROP TRIGGER trg_bi', 'drop-trigger', pre=['TRIGGER 权限'], deps=['15.1-CREATE-TRIGGER']),
 B('if-exists','IF EXISTS','触发器不存在时不报错','DROP TRIGGER IF EXISTS trg_bi', 'drop-trigger', note='不存在时产生 NOTE'),
 B('schema','[schema.]trigger','带库名限定删除','DROP TRIGGER d.trg_bi', 'drop-trigger'),
 B('table-drop','drop table cascade','删表连带删除触发器','DROP TABLE t', 'drop-trigger', kind='dependency', deps=['15.1-DROP-TABLE'], note='不属于 DROP TRIGGER 语法，但影响触发器生命周期'),
 B('implicit-commit','implicit commit','隐式提交','DROP TRIGGER trg_bi', 'implicit-commit', kind='dependency', deps=['15.3.3']),
]
BRANCHES['15.1-DROP-VIEW']=[
 B('drop-one','DROP VIEW','删除单个视图','DROP VIEW v', 'drop-view', pre=['DROP 权限'], deps=['15.1-CREATE-VIEW']),
 B('drop-list','DROP VIEW v1,v2','删除多个视图','DROP VIEW v1, v2', 'drop-view', note='任一个不存在时整句原子失败（无 IF EXISTS）'),
 B('if-exists','IF EXISTS','视图不存在时产生 NOTE','DROP VIEW IF EXISTS v1, v_missing', 'drop-view'),
 B('restrict-cascade','RESTRICT|CASCADE','兼容解析子句','DROP VIEW v RESTRICT', 'drop-view', values=['RESTRICT','CASCADE'], note='二选一；均被解析后忽略'),
 B('atomic','atomic DDL','多视图 DROP 的原子性','DROP VIEW v1, v_missing', 'atomic-ddl', kind='dependency', deps=['15.1-ATOMIC-DDL']),
]
BRANCHES['15.1-RENAME-TABLE']=[
 B('single','RENAME TABLE old TO new','重命名单表','RENAME TABLE t TO t_new', 'rename-table', pre=['旧表 ALTER/DROP 权限','新表 CREATE/INSERT 权限'], deps=['15.1-ALTER-TABLE']),
 B('multiple','multiple pairs','一次重命名多表','RENAME TABLE t1 TO t1_new, t2 TO t2_new', 'rename-table', note='从左到右执行；整句原子'),
 B('swap','swap names','交换两个表名','RENAME TABLE t1 TO t_tmp, t2 TO t1, t_tmp TO t2', 'rename-table', note='需临时名；从左到右执行；整句原子'),
 B('cross-db','cross database','跨库重命名','RENAME TABLE d1.t TO d2.t_new', 'rename-table', note='目标库需权限；带触发器跨库有额外限制'),
 B('target-exists','target exists','目标名已存在','RENAME TABLE t TO t_exists', 'rename-table', kind='dependency', note='目标名已存在报 1050；整句失败'),
 B('temporary','temporary table','临时表不能使用 RENAME TABLE','RENAME TABLE t_tmp TO t_tmp2', 'rename-table', kind='note', note='临时表用 ALTER TABLE ... RENAME；RENAME TABLE 不适用'),
 B('view','view rename','视图重命名限制','RENAME TABLE v TO v2', 'rename-table', kind='dependency', note='视图可改名但不能跨库；带触发器跨库报 1435'),
 B('metadata','metadata updates','自动更新约束名/外键定义','RENAME TABLE parent TO parent_new', 'rename-table', kind='note', note='自动生成约束名与指向被改名表的外键定义会更新；表级权限不迁移'),
]
BRANCHES['15.1-TRUNCATE-TABLE']=[
 B('truncate-table','TRUNCATE TABLE','清空表（完整关键字）','TRUNCATE TABLE t', 'truncate-table', pre=['DROP 权限'], note='逻辑上删表重建；隐式提交、不可回滚'),
 B('truncate-short','TRUNCATE','省略 TABLE 关键字','TRUNCATE t', 'truncate-table', note='TRUNCATE 可省略 TABLE；与 TRUNCATE() 函数不同'),
 B('single','single table','只能指定一个表','TRUNCATE TABLE t', 'truncate-table', kind='note', note='多个表报语法错误；没有 IF EXISTS'),
 B('auto-increment','reset AUTO_INCREMENT','重置自增起始值','TRUNCATE TABLE t', 'truncate-table', kind='note', deps=['15.1-AUTO-INCREMENT'], note='自增计数器重置到起始值；分区定义保留'),
 B('fk-restrict','foreign key restriction','被外键引用的表不能截断','TRUNCATE TABLE parent', 'truncate-table', kind='dependency', deps=['15.1-FOREIGN-KEY'], note='InnoDB/NDB 被引用表不能截断（自引用外键除外）'),
 B('partitions','partitioned table','截断分区表保留分区定义','TRUNCATE TABLE t_part', 'truncate-table', kind='note', deps=['15.1-ALTER-TABLE-PARTITION'], note='保留分区结构；NDB 行为见 26 章'),
 B('atomic','atomic DDL','支持原子 DDL 的引擎上截断原子提交','TRUNCATE TABLE t', 'atomic-ddl', kind='dependency', deps=['15.1-ATOMIC-DDL'], note='支持原子 DDL 的引擎（InnoDB）中断可整体提交/回滚'),
 B('no-trigger','no ON DELETE trigger','不触发 ON DELETE 触发器','TRUNCATE TABLE t', 'truncate-table', kind='note', note='不触发 ON DELETE 触发器；不能按 DML 回滚'),
 B('view','view target','对象为视图时报错','TRUNCATE TABLE v', 'truncate-table', kind='note', note='按表查找视图报 1146；不是可用语法'),
]
# ---- W02AR1 patch: corrections and added syntax choices ----
def _drop(entry, keys):
    BRANCHES[entry]=[b for b in BRANCHES[entry] if b['key'] not in keys]
def _get(entry,key):
    return next(b for b in BRANCHES[entry] if b['key']==key)
# 1. ALTER FUNCTION / PROCEDURE: deterministic is not in HELP 498/501 characteristics
_drop('15.1-ALTER-FUNCTION',['deterministic'])
_drop('15.1-ALTER-PROCEDURE',['deterministic'])
# 2. Event creation does not require scheduler to be enabled; only execution does.
for _e in ('15.1-CREATE-EVENT','15.1-ALTER-EVENT'):
    for _b in BRANCHES[_e]:
        _b['env']=[]; _b['pre']=['EVENT 权限（事件所在库）']; _b['note']=(_b['note']+'；事件执行需事件调度器开启，创建/修改本身不要求调度器已开启').strip('；')
# 3. ALTER TABLE: replace standalone validation with generated-column and exchange contexts
_drop('15.1-ALTER-TABLE',['validation'])
BRANCHES['15.1-ALTER-TABLE'] += [
 B('validation-generated-add','WITH[OUT] VALIDATION (ADD generated)','虚拟生成列 ADD 的验证控制','ALTER TABLE t ADD COLUMN b INT AS (a + 1) VIRTUAL WITH VALIDATION', 'alter-table-generated-columns', pre=['表 t 存在','ADD COLUMN 含 VIRTUAL 生成列'], kind='option', deps=['15.1-GENERATED-COLUMN'], conflicts=['15.1-ALTER-TABLE#validation-generated-add'], order='配合 ADD/CHANGE/MODIFY COLUMN；仅虚拟生成列', note='仅允许与 ADD COLUMN/CHANGE COLUMN/MODIFY COLUMN 的虚拟生成列一起使用；默认 WITHOUT VALIDATION；WITH 会拷贝表，越界/错误则失败'),
 B('validation-generated-change','WITH[OUT] VALIDATION (CHANGE generated)','虚拟生成列 CHANGE 的验证控制','ALTER TABLE t CHANGE COLUMN b b INT AS (a + 1) VIRTUAL WITHOUT VALIDATION', 'alter-table-generated-columns', pre=['表 t 存在','CHANGE COLUMN 含 VIRTUAL 生成列'], kind='option', deps=['15.1-GENERATED-COLUMN'], order='配合 CHANGE COLUMN；默认 WITHOUT VALIDATION', note='仅虚拟生成列 CHANGE 上下文；WITHOUT 为默认，可能原地操作且不校验；WITH 拷贝并校验'),
 B('validation-generated-modify','WITH[OUT] VALIDATION (MODIFY generated)','虚拟生成列 MODIFY 的验证控制','ALTER TABLE t MODIFY COLUMN b INT AS (a + 1) VIRTUAL WITH VALIDATION', 'alter-table-generated-columns', pre=['表 t 存在','MODIFY COLUMN 含 VIRTUAL 生成列'], kind='option', deps=['15.1-GENERATED-COLUMN'], order='配合 MODIFY COLUMN；默认 WITHOUT VALIDATION', note='仅虚拟生成列 MODIFY 上下文；WITH/WITHOUT 互斥'),
]
# 4. INSTANT lock restriction (8.0.22 manual: INSTANT only with LOCK=DEFAULT/omitted)
_get('15.1-ALTER-TABLE','algorithm')['note']='可选算法；INSTANT 仅允许默认锁（省略 LOCK 或 LOCK=DEFAULT）；NONE/SHARED/EXCLUSIVE 不适用于 INSTANT；NDB 不支持 INSTANT'
BRANCHES['15.1-ALTER-TABLE'].append(B('algorithm-instant','ALGORITHM=INSTANT','仅元数据修改的 INSTANT 算法','ALTER TABLE t ALGORITHM=INSTANT ADD COLUMN c2 INT', 'alter-table', pre=['表 t 存在','变更属于 INSTANT 支持的元数据操作'], kind='option', deps=['innodb-online-ddl-operations'], conflicts=['15.1-ALTER-TABLE#lock'], order='LOCK 省略或 DEFAULT', default='LOCK=DEFAULT', note='INSTANT 仅允许默认锁；不能与 LOCK=NONE/SHARED/EXCLUSIVE 组合；NDB 不支持'))
_get('15.1-ALTER-TABLE','lock')['note']='LOCK 与 ALGORITHM 相互约束；LOCK=NONE/SHARED/EXCLUSIVE 不能与 ALGORITHM=INSTANT 同用；默认 DEFAULT'
# 5. Foreign key MATCH / SET DEFAULT / NO ACTION semantics
_get('15.1-FOREIGN-KEY','on-delete-restrict')['values']=['RESTRICT','NO ACTION']; _get('15.1-FOREIGN-KEY','on-delete-restrict')['default']='NO ACTION'; _get('15.1-FOREIGN-KEY','on-delete-restrict')['note']='RESTRICT 立即拒绝；NO ACTION 为默认并被 MySQL 当作 RESTRICT（不支持延迟检查）'
_get('15.1-FOREIGN-KEY','match')['status']='parsed_ignored'; _get('15.1-FOREIGN-KEY','match')['default']='SIMPLE'; _get('15.1-FOREIGN-KEY','match')['conflicts']=['15.1-FOREIGN-KEY#on-delete-cascade','15.1-FOREIGN-KEY#on-delete-set-null','15.1-FOREIGN-KEY#on-delete-restrict','15.1-FOREIGN-KEY#on-update-cascade','15.1-FOREIGN-KEY#on-update-set-null','15.1-FOREIGN-KEY#actions-both']; _get('15.1-FOREIGN-KEY','match')['note']='MATCH FULL/PARTIAL/SIMPLE 被允许但不产生 MySQL 语义；使用 MATCH 会使同语句的 ON DELETE/ON UPDATE 被忽略，实际始终按 MATCH SIMPLE'
BRANCHES['15.1-FOREIGN-KEY'] += [
 B('on-update-restrict','ON UPDATE RESTRICT|NO ACTION','更新父键时限制/无动作','CREATE TABLE child (pid INT, FOREIGN KEY (pid) REFERENCES parent(id) ON UPDATE RESTRICT)', 'create-table-foreign-keys', pre=['父/子表存在','引擎支持外键'], env=['innodb_or_ndb'], values=['RESTRICT','NO ACTION'], default='NO ACTION', note='NO ACTION 为默认并等同 RESTRICT'),
 B('on-delete-set-default','ON DELETE SET DEFAULT','删除父行时置默认（被引擎拒绝）','CREATE TABLE child (pid INT, FOREIGN KEY (pid) REFERENCES parent(id) ON DELETE SET DEFAULT)', 'create-table-foreign-keys', status='engine_rejected', env=['innodb_or_ndb'], deps=['15.1-FOREIGN-KEY'], note='解析器识别；InnoDB/NDB 拒绝包含该子句的表定义'),
 B('on-update-set-default','ON UPDATE SET DEFAULT','更新父键时置默认（被引擎拒绝）','CREATE TABLE child (pid INT, FOREIGN KEY (pid) REFERENCES parent(id) ON UPDATE SET DEFAULT)', 'create-table-foreign-keys', status='engine_rejected', env=['innodb_or_ndb'], deps=['15.1-FOREIGN-KEY'], note='解析器识别；InnoDB/NDB 拒绝包含该子句的表定义'),
]
# 6. CREATE TABLE missing options and partition/subpartition forms
BRANCHES['15.1-CREATE-TABLE'] += [
 B('column-format','COLUMN_FORMAT','列存储格式（NDB/引擎相关）','CREATE TABLE t (id INT COLUMN_FORMAT FIXED)', 'create-table', pre=['表不存在','具备 CREATE 权限'], env=['ndb'], values=['FIXED','DYNAMIC','DEFAULT'], default='DEFAULT', note='HELP 515 column_definition；NDB 列格式；其他引擎可能忽略/拒绝'),
 B('column-storage','STORAGE','列存储介质（NDB 磁盘/内存）','CREATE TABLE t (id INT STORAGE DISK)', 'create-table', pre=['表不存在','具备 CREATE 权限'], env=['ndb'], values=['DISK','MEMORY'], note='HELP 515 column_definition；NDB Disk Data；与 TABLESPACE ... STORAGE 配合'),
 B('column-engine-attrs','ENGINE_ATTRIBUTE/SECONDARY_ENGINE_ATTRIBUTE (column)','列级引擎属性','CREATE TABLE t (id INT ENGINE_ATTRIBUTE=\'{"k":"v"}\')', 'create-table', pre=['表不存在','具备 CREATE 权限'], note='列级引擎特定属性字符串；语义由引擎定义'),
 B('connection','CONNECTION','FEDERATED 表连接串','CREATE TABLE t (id INT) ENGINE=FEDERATED CONNECTION=\'mysql://u:p@h/db/t\'', 'create-table', pre=['表不存在','FEDERATED 可用'], env=['federated'], note='FEDERATED 表的连接字符串；旧版本也可用 COMMENT'),
 B('password','PASSWORD','表选项 PASSWORD（未使用）','CREATE TABLE t (id INT) PASSWORD=\'x\'', 'create-table', pre=['表不存在','具备 CREATE 权限'], status='parsed_ignored', note='手册明确：PASSWORD 选项未被使用；仅为语法兼容'),
 B('start-transaction','START TRANSACTION','CREATE TABLE ... SELECT 的内部表选项','CREATE TABLE t (id INT) START TRANSACTION', 'create-table', pre=['表不存在','具备 CREATE 权限'], status='internal_only', order='仅限 CREATE TABLE ... SELECT 的内部 binlog 事务路径；后接 BINLOG/COMMIT/ROLLBACK', note='8.0.21 引入的内部选项；不是用户常规表选项；不能与普通后续语句混用'),
 B('tablespace-storage','TABLESPACE ... STORAGE','表空间与存储介质','CREATE TABLE t (id INT) TABLESPACE ts_n STORAGE DISK ENGINE=NDB', 'create-table', pre=['表不存在','表空间存在','NDB 可用'], env=['ndb','innodb'], values=['DISK','MEMORY'], deps=['15.1-CREATE-TABLESPACE'], note='HELP 515 table_option：TABLESPACE tablespace_name [STORAGE {DISK|MEMORY}]；NDB Disk Data/内存'),
 B('partition-linear','[LINEAR] HASH|KEY','线性/普通 HASH 或 KEY 分区','CREATE TABLE t (id INT) PARTITION BY LINEAR HASH(id) PARTITIONS 4', 'create-table', pre=['表不存在','分区列合法'], deps=['15.1-ALTER-TABLE-PARTITION'], values=['HASH','LINEAR HASH','KEY','LINEAR KEY'], note='HELP 515 partition_options；LINEAR HASH/KEY 用于分区线性散列'),
 B('partition-range-list','RANGE/LIST', 'RANGE/LIST 分区（含 COLUMNS）','CREATE TABLE t (id INT) PARTITION BY RANGE (id) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN MAXVALUE)', 'create-table', pre=['表不存在','分区列合法'], deps=['15.1-ALTER-TABLE-PARTITION'], values=['RANGE','RANGE COLUMNS','LIST','LIST COLUMNS'], note='HELP 515 partition_options；RANGE/LIST 定义细目委托 26 章'),
 B('partition-maxvalue','MAXVALUE','RANGE 分区上界 MAXVALUE','CREATE TABLE t (id INT) PARTITION BY RANGE (id) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN MAXVALUE)', 'create-table', pre=['表不存在','RANGE 分区'], deps=['15.1-ALTER-TABLE-PARTITION'], note='HELP 515 partition_definition：VALUES LESS THAN (expr|value_list|MAXVALUE)'),
 B('partition-subpartition','SUBPARTITION BY','子分区声明','CREATE TABLE t (id INT, d INT) PARTITION BY RANGE (id) SUBPARTITION BY HASH(d) SUBPARTITIONS 2 (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN MAXVALUE)', 'create-table', pre=['表不存在','主分区为 RANGE/LIST'], deps=['15.1-ALTER-TABLE-PARTITION'], values=['LINEAR HASH','LINEAR KEY','HASH','KEY'], note='HELP 515 partition_options：SUBPARTITION BY {LINEAR HASH/KEY} [SUBPARTITIONS num]'),
 B('partition-definition-options','partition_definition options','分区定义内 ENGINE/COMMENT/DATA DIRECTORY/MAX_ROWS/TABLESPACE 等','CREATE TABLE t (id INT) PARTITION BY RANGE (id) (PARTITION p0 VALUES LESS THAN (10) ENGINE=InnoDB COMMENT=\'p0\')', 'create-table', pre=['表不存在','分区定义合法'], deps=['15.1-ALTER-TABLE-PARTITION'], note='HELP 515 partition_definition：ENGINE/COMMENT/DATA DIRECTORY/INDEX DIRECTORY/MAX_ROWS/MIN_ROWS/TABLESPACE；完整分区细则委托 26 章'),
]
# 7. CREATE INDEX options: ensure secondary attribute is independently queryable
BRANCHES['15.1-CREATE-INDEX'] += [
 B('secondary-engine-attribute','SECONDARY_ENGINE_ATTRIBUTE','二级引擎属性','CREATE INDEX idx_c1 ON t (c1) SECONDARY_ENGINE_ATTRIBUTE=\'{"k":"v"}\'', 'create-index', pre=['表 t 存在','具备 INDEX/ALTER 权限'], note='索引级 SECONDARY_ENGINE_ATTRIBUTE；与 ENGINE_ATTRIBUTE 分开'),
 B('index-visible-values','VISIBLE|INVISIBLE values','索引可见性取值','CREATE INDEX idx_c1 ON t (c1) VISIBLE', 'create-index', pre=['表 t 存在','具备 INDEX/ALTER 权限'], values=['VISIBLE','INVISIBLE'], default='VISIBLE', note='不可见索引在 8.0.22 支持；与 8.0.23 不可见列不同'),
]
# 8. ALTER TABLE PARTITION: LINEAR/SUBPARTITION/MAXVALUE queryability
BRANCHES['15.1-ALTER-TABLE-PARTITION'] += [
 B('partition-linear','[LINEAR] HASH|KEY','重分区为线性/普通 HASH 或 KEY','ALTER TABLE t PARTITION BY LINEAR KEY(id) PARTITIONS 4', 'alter-table-partition-operations', pre=['表存在','分区列合法'], values=['HASH','LINEAR HASH','KEY','LINEAR KEY'], deps=['15.1-CREATE-TABLE'], note='PARTITION BY 必须位于其他 alter 规格之后且最后'),
 B('subpartition','SUBPARTITION BY','重分区含子分区','ALTER TABLE t PARTITION BY RANGE (id) SUBPARTITION BY HASH(d) SUBPARTITIONS 2 (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN MAXVALUE)', 'alter-table-partition-operations', pre=['表存在','分区列合法'], deps=['15.1-CREATE-TABLE'], note='子分区声明；完整分区细则委托 26 章'),
 B('maxvalue','MAXVALUE','RANGE 分区 MAXVALUE 上界','ALTER TABLE t PARTITION BY RANGE (id) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN MAXVALUE)', 'alter-table-partition-operations', pre=['表存在','RANGE 分区'], deps=['15.1-CREATE-TABLE'], note='MAXVALUE 作为最后一个 RANGE 分区上界'),
]
# 9. CREATE TABLESPACE autoextend-ndb: target 8.0.22 NDB clause accepted/ignored; InnoDB effect excluded
