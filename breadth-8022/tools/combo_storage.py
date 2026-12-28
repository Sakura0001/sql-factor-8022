"""Storage metadata, dependency checks and server-side import boundaries."""
if __package__:
    from .simple_cases import case, step
else:
    from simple_cases import case, step


def space():
    owner = ("SELECT s.NAME,s.SPACE=@old FROM information_schema.INNODB_TABLES t "
             "JOIN information_schema.INNODB_TABLESPACES s ON t.SPACE=s.SPACE "
             "WHERE t.NAME=CONCAT(DATABASE(),'/sc_t')")
    inventory = "SELECT NAME FROM information_schema.INNODB_TABLESPACES WHERE NAME IN ('sc_ts','sc_ts2')"
    read = 'SELECT id,g FROM sc_t FORCE INDEX(ix) WHERE g>0 ORDER BY id'
    return case('reg-rare-storage','非空通用表空间改名、索引回读和移出',
                ['15.1-CREATE-TABLESPACE','15.1-ALTER-TABLESPACE','15.1-DROP-TABLESPACE','15.1-ALTER-TABLE'],
                'create-tablespace alter-tablespace drop-tablespace alter-table',
                '跟踪原空间编号和表归属。改名后拒绝删除非空空间，将表移出再删除，核生成列和索引仍可读。',
                [step(inventory,[]),step('CREATE TABLESPACE sc_ts ENGINE=InnoDB'),
                 step("SET @old=(SELECT SPACE FROM information_schema.INNODB_TABLESPACES WHERE NAME='sc_ts')"),
                 step('CREATE TABLE sc_t(id INT PRIMARY KEY,g INT AS (id+1) STORED,KEY ix(g)) TABLESPACE sc_ts ENGINE=InnoDB'),
                 step('INSERT INTO sc_t(id) VALUES(2),(5)'),step(owner,[['sc_ts',1]]),
                 step('ALTER TABLESPACE sc_ts RENAME TO sc_ts2'),step(owner,[['sc_ts2',1]]),
                 step('DROP TABLESPACE sc_ts2',error=3120),step(inventory,[['sc_ts2']]),step(read,[[2,3],[5,6]]),
                 step('ALTER TABLE sc_t TABLESPACE=innodb_file_per_table'),step('DROP TABLESPACE sc_ts2'),
                 step(inventory,[]),step(read,[[2,3],[5,6]])],['DROP TABLE sc_t'],
                conditions='仅在一次性实例验证独立测试空间，异常时随实例整体清理。')


def srs():
    wkt = ('GEOGCS["Greek",DATUM["Greek",SPHEROID["Bessel 1841",6377397.155,299.1528128,AUTHORITY["EPSG","7004"]],'
           'AUTHORITY["EPSG","6120"]],PRIMEM["Greenwich",0,AUTHORITY["EPSG","8901"]],'
           'UNIT["degree",0.017453292519943278,AUTHORITY["EPSG","9122"]],AXIS["Lat",NORTH],AXIS["Lon",EAST],AUTHORITY["EPSG","4120"]]')
    inventory="SELECT SRS_NAME FROM information_schema.ST_SPATIAL_REFERENCE_SYSTEMS WHERE SRS_ID=100000"
    remove='DROP SPATIAL REFERENCE SYSTEM IF EXISTS 100000'
    return case('reg-rare-srs','坐标系多表依赖、拷贝结构与条件删除',
                ['15.1-CREATE-SPATIAL-REFERENCE-SYSTEM','15.1-DROP-SPATIAL-REFERENCE-SYSTEM','15.1-CREATE-TABLE-LIKE'],
                'create-spatial-reference-system drop-spatial-reference-system create-table-like',
                '用 LIKE 复制受限几何列。移除原表后仍有副本引用，删除必须被拒。核副本坐标系和依赖解除后的目录状态。',
                [step(inventory,[]),step(f"CREATE SPATIAL REFERENCE SYSTEM 100000 NAME 'sc_ref' DEFINITION '{wkt}'"),
                 step('CREATE TABLE sc_geo(id INT PRIMARY KEY,pt POINT NOT NULL SRID 100000,SPATIAL KEY ip(pt)) ENGINE=InnoDB'),
                 step('CREATE TABLE sc_copy LIKE sc_geo'),step('DROP TABLE sc_geo'),
                 step("SELECT TABLE_NAME,COLUMN_NAME,SRS_ID FROM information_schema.ST_GEOMETRY_COLUMNS WHERE SRS_ID=100000",
                      [['sc_copy','pt',100000]]),step(remove,error=3716),step(inventory,[['sc_ref']]),
                 step("INSERT INTO sc_copy VALUES(1,ST_GeomFromText('POINT(1 2)',100000))"),
                 step('SELECT id,ST_SRID(pt),ST_AsText(pt) FROM sc_copy',[[1,100000,'POINT(1 2)']]),
                 step('DROP TABLE sc_copy'),step(remove),step(inventory,[])],
                ['DROP TABLE IF EXISTS sc_geo,sc_copy',remove],conditions='仅在初始无 SRID 100000 的一次性实例运行。')


def file_gate():
    read = 'SELECT id,n FROM sc_file ORDER BY id'
    initial = [[1,5]]
    return case('reg-rare-files','导入限制、重复键策略与失败残留',
                ['15.2-LOAD-DATA','15.2-LOAD-XML','15.2-IMPORT-TABLE'],'load-data load-xml import-table',
                '固定禁止服务端文件访问。对比 REPLACE、IGNORE 和通配符导入入口，逐次检查原行和目录。只核拒绝路径。',
                [step('SELECT @@secure_file_priv,@@secure_file_priv IS NULL',[['NULL',0]]),
                 step('CREATE TABLE sc_file(id INT PRIMARY KEY,n INT)'),step('INSERT INTO sc_file VALUES(1,5)'),
                 step("LOAD DATA INFILE 'sc_empty.csv' REPLACE INTO TABLE sc_file FIELDS TERMINATED BY ','",error=1290),
                 step(read,initial),step("LOAD XML INFILE 'sc_empty.xml' IGNORE INTO TABLE sc_file ROWS IDENTIFIED BY '<item>'",error=1290),
                 step(read,initial),step("IMPORT TABLE FROM 'sc_empty*.sdi'",error=1290),
                 step(read,initial),step('SHOW TABLES',[['sc_file']])],['DROP TABLE IF EXISTS sc_file'],
                conditions='要求 secure_file_priv=NULL，不提供真实文件。')


def server_definition():
    read = "SELECT Server_name,Db,Port FROM mysql.servers WHERE Server_name='sc_def'"
    create = "CREATE SERVER sc_def FOREIGN DATA WRAPPER mysql OPTIONS (HOST '127.0.0.1', DATABASE 'sc_old', PORT 3307)"
    return case('reg-rare-definition','外部服务器定义的重名、变更及删除',
                ['15.1-CREATE-SERVER','15.1-ALTER-SERVER','15.1-DROP-SERVER'],'create-server alter-server drop-server',
                '只核本地数据字典。重名失败后核原定义，修改库名后核端口保持，删除后再修改。没有远端连接或账号操作。',
                [step(read,[]),step(create),step(create,error=1476),step(read,[['sc_def','sc_old',3307]]),
                 step("ALTER SERVER sc_def OPTIONS (DATABASE 'sc_new')"),step(read,[['sc_def','sc_new',3307]]),
                 step('DROP SERVER sc_def'),step("ALTER SERVER sc_def OPTIONS (DATABASE 'sc_old')",error=1477),
                 step(read,[])],['DROP SERVER IF EXISTS sc_def'],conditions='仅在全新隔离实例测试定义。')


def unavailable():
    inventory = "SELECT COUNT(*) FROM information_schema.FILES WHERE LOGFILE_GROUP_NAME='sc_lg'"
    return case('reg-rare-engine','日志文件组引擎前提与实例语法边界',
                ['15.1-CREATE-LOGFILE-GROUP','15.1-ALTER-LOGFILE-GROUP','15.1-DROP-LOGFILE-GROUP','15.1-ALTER-INSTANCE'],
                'create-logfile-group alter-logfile-group drop-logfile-group alter-instance',
                '对照省略引擎与显式缺失引擎。仅检查拒绝路径和无文件组记录，另核目标版本无法解析的实例选项。',
                [step("SELECT COUNT(*) FROM information_schema.ENGINES WHERE ENGINE IN ('NDBCLUSTER','NDB')",[[0]]),
                 step(inventory,[[0]]),
                 step("CREATE LOGFILE GROUP sc_lg ADD UNDOFILE 'sc_g.dat' INITIAL_SIZE=1M",error=3658),
                 step("CREATE LOGFILE GROUP sc_lg ADD UNDOFILE 'sc_g.dat' INITIAL_SIZE=1M ENGINE=NDBCLUSTER",error=1286),
                 step("ALTER LOGFILE GROUP sc_lg ADD UNDOFILE 'sc_g2.dat' INITIAL_SIZE=1048575 ENGINE=NDBCLUSTER",error=1286),
                 step('DROP LOGFILE GROUP sc_lg ENGINE=NDBCLUSTER',error=1286),step(inventory,[[0]]),
                 step('ALTER INSTANCE RELOAD KEYRING',error=1064),step('SELECT VERSION()', [['8.0.22']])],
                conditions='仅在锁定的 8.0.22 无 NDB 发行版中测试。')


def loadable():
    inventory = "SELECT COUNT(*) FROM mysql.func WHERE name='sc_unregistered'"
    return case('reg-rare-loadable','可加载函数声明拒绝与存储函数名称复用',
                ['15.1-CREATE-FUNCTION-LOADABLE','15.1-DROP-FUNCTION-LOADABLE','15.1-DROP-FUNCTION-STORED'],
                'create-function-loadable drop-function-loadable drop-function',
                '使用缺少必要子句的声明和不存在的名称，核注册表未变。再创建同名存储函数并验证其独立生命周期。无共享库加载。',
                [step(inventory,[[0]]),step('CREATE FUNCTION sc_unregistered RETURNS INTEGER',error=1064),
                 step('CREATE AGGREGATE FUNCTION sc_unregistered RETURNS INTEGER',error=1064),
                 step('DROP FUNCTION sc_unregistered',error=1305),step(inventory,[[0]]),
                 step('CREATE FUNCTION sc_unregistered() RETURNS INT DETERMINISTIC RETURN 7'),
                 step('SELECT sc_unregistered()',[[7]]),step(inventory,[[0]]),step('DROP FUNCTION sc_unregistered'),
                 step('SELECT sc_unregistered()',error=1305),step(inventory,[[0]])],
                ['DROP FUNCTION IF EXISTS sc_unregistered'])


def cases():
    return [space(),srs(),file_gate(),server_definition(),unavailable(),loadable()]
