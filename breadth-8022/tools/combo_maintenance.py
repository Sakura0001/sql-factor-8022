"""Isolated table maintenance, metadata and diagnostics tests on MySQL 8.0.22."""
if __package__:
    from .simple_cases import case, step
else:
    from simple_cases import case, step


def maintenance(key,title,topics,nodes,focus,steps,cleanup=()):
    return case('reg-mt-'+key,title,topics,nodes,focus,steps,cleanup,
                conditions='本例专用空库固定为 sc_mt_home。表按 DDL 显式选用引擎。使用目标构建的英文诊断。')


def msg(table,operation,kind='status',text='OK'):
    return ['sc_mt_home.'+table,operation,kind,text]


def histogram():
    read = """SELECT HISTOGRAM->>'$."histogram-type"',JSON_LENGTH(HISTOGRAM,'$.buckets'),
CAST(HISTOGRAM->>'$."null-values"' AS DECIMAL(5,2))=0.25
FROM information_schema.COLUMN_STATISTICS
WHERE SCHEMA_NAME=DATABASE() AND TABLE_NAME='sc_hist' AND COLUMN_NAME='v'"""
    update = 'ANALYZE TABLE sc_hist UPDATE HISTOGRAM ON v WITH '
    created = [msg('sc_hist','histogram','status',"Histogram statistics created for column 'v'.")]
    remove = 'ANALYZE LOCAL TABLE sc_hist DROP HISTOGRAM ON v'
    return maintenance('hist','直方图桶数、重复值与空值比例',
        ['15.7-ANALYZE-TABLE','15.7-CHECK-TABLE'],'analyze-table optimizer-statistics check-table',
        '八行含两个 NULL、三个不同非空值。逐次比较三桶、越界与一桶，错误后核原统计，删除后区分结果行错误和语句错误。',
        [step('CREATE TABLE sc_hist(id INT PRIMARY KEY,v INT) ENGINE=InnoDB'),
         step('INSERT INTO sc_hist VALUES (1,NULL),(2,10),(3,20),(4,30),(5,30),(6,30),(7,NULL),(8,20)'),
         step('ANALYZE LOCAL TABLE sc_hist',[msg('sc_hist','analyze')]),
         step(update+'3 BUCKETS',created),step(read,[['singleton',3,1]]),
         step(update+'1025 BUCKETS',error=1690),step(read,[['singleton',3,1]]),
         step(update+'1 BUCKETS',created),step(read,[['equi-height',1,1]]),
         step(remove,[msg('sc_hist','histogram','status',"Histogram statistics removed for column 'v'.")]),
         step(read,[]),step(remove,[msg('sc_hist','histogram','Error',"No histogram statistics found for column 'v'.")]),
         step('CHECK TABLE sc_hist, sc_absent',[msg('sc_hist','check'),
              msg('sc_absent','check','Error',"Table 'sc_mt_home.sc_absent' doesn't exist"),
              msg('sc_absent','check','status','Operation failed')]),
         step('SELECT COUNT(*),COUNT(v),COUNT(DISTINCT v) FROM sc_hist',[[8,6,3]])],
        ['DROP TABLE sc_hist'])


def cache():
    return maintenance('preload','索引预载、失效键名与自增零值',
        ['15.7-CACHE-INDEX','15.7-LOAD-INDEX-INTO-CACHE','15.7-CHECK-TABLE','15.7-REPAIR-TABLE','15.1-AUTO-INCREMENT'],
        'cache-index load-index check-table repair-table',
        'MyISAM 保留显式零值，检查警告后改键复查。元数据与强制索引访问区分旧键、新键和从未存在的键。在原名恰为唯一前缀、多键共用前缀、精确名三种状态下比较预载和强制索引访问。成功消息不能证明缓存驻留。',
        [step("SET SESSION sql_mode=CONCAT_WS(',',@@sql_mode,'NO_AUTO_VALUE_ON_ZERO')"),
         step('CREATE TABLE sc_k(id INT AUTO_INCREMENT PRIMARY KEY,v INT,INDEX ix(v)) ENGINE=MyISAM'),
         step('INSERT INTO sc_k VALUES (0,7),(1,7),(2,8)'),
         step('CHECK TABLE sc_k',[msg('sc_k','check','warning','Found row where the auto_increment column has the value 0'),
                                 msg('sc_k','check')]),
         step('UPDATE sc_k SET id=3 WHERE id=0'),step('CHECK TABLE sc_k',[msg('sc_k','check')]),
         step('CACHE INDEX sc_k INDEX(ix) IN default',[msg('sc_k','assign_to_keycache')]),
         step('LOAD INDEX INTO CACHE sc_k KEY(ix) IGNORE LEAVES',[msg('sc_k','preload_keys')]),
         step('ALTER TABLE sc_k RENAME INDEX ix TO ix_new'),
         step('LOAD INDEX INTO CACHE sc_k KEY(ix)',[msg('sc_k','preload_keys')]),
         step("SELECT INDEX_NAME,COLUMN_NAME FROM information_schema.STATISTICS "
              "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='sc_k' AND INDEX_NAME<>'PRIMARY'",[['ix_new','v']]),
         step('SELECT id FROM sc_k FORCE INDEX(ix) WHERE v=7 ORDER BY id',[[1],[3]]),
         step('SELECT id FROM sc_k FORCE INDEX(ix_new) WHERE v=7 ORDER BY id',[[1],[3]]),
         step('SELECT id FROM sc_k FORCE INDEX(never_key) WHERE v=7 ORDER BY id',error=1176),
         step('LOAD INDEX INTO CACHE sc_k KEY(never_key)',[msg('sc_k','preload_keys','Error',"Key 'never_key' doesn't exist in table 'sc_k'"),
                                                          msg('sc_k','preload_keys','status','Operation failed')]),
         step('LOAD INDEX INTO CACHE sc_k INDEX(ix_new)',[msg('sc_k','preload_keys')]),
         step('LOAD INDEX INTO CACHE sc_k KEY(ix_ne)',[msg('sc_k','preload_keys')]),
         step('SELECT id FROM sc_k FORCE INDEX(ix_ne) WHERE v=7 ORDER BY id',[[1],[3]]),
         step('ALTER TABLE sc_k ADD INDEX ix_next(v,id)'),
         step("SELECT DISTINCT INDEX_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() "
              "AND TABLE_NAME='sc_k' AND INDEX_NAME<>'PRIMARY' ORDER BY INDEX_NAME",[['ix_new'],['ix_next']]),
         step('LOAD INDEX INTO CACHE sc_k KEY(ix)',[msg('sc_k','preload_keys','Error',"Key 'ix' doesn't exist in table 'sc_k'"),
                                                   msg('sc_k','preload_keys','status','Operation failed')]),
         step('SELECT id FROM sc_k FORCE INDEX(ix) WHERE v=7 ORDER BY id',error=1176),
         step('LOAD INDEX INTO CACHE sc_k INDEX(ix_new)',[msg('sc_k','preload_keys')]),
         step('ALTER TABLE sc_k DROP INDEX ix_next'),
         step('SELECT id FROM sc_k FORCE INDEX(ix) WHERE v=7 ORDER BY id',[[1],[3]]),
         step('REPAIR LOCAL TABLE sc_k QUICK',[msg('sc_k','repair')]),
         step('SELECT id FROM sc_k FORCE INDEX(ix_new) WHERE v=7 ORDER BY id',[[1],[3]]),
         step('SELECT id,v FROM sc_k ORDER BY id',[[1,7],[2,8],[3,7]])],
        ['DROP TABLE sc_k'])


def optimize():
    g="SELECT id,v,g FROM sc_opt ORDER BY id"
    rows=[[1,4,8],[2,None,None]]
    return maintenance('rebuild','重建后生成列索引和自增水位',
        ['15.7-OPTIMIZE-TABLE','15.7-CHECKSUM-TABLE','15.7-CHECK-TABLE','15.7-REPAIR-TABLE',
         '15.1-GENERATED-COLUMN','15.1-AUTO-INCREMENT'],'optimize-table checksum-table check-table repair-table',
        '删除最大自增行后对照重建前后数据、生成列索引和下一次分配。单独确认 InnoDB 的 QUICK 校验值和 REPAIR 提示。',
        [step('CREATE TABLE sc_opt(id INT AUTO_INCREMENT PRIMARY KEY,v INT,g INT AS (v*2) VIRTUAL,KEY ix(g)) ENGINE=InnoDB'),
         step('INSERT INTO sc_opt(v) VALUES (4),(NULL),(5)'),step('DELETE FROM sc_opt WHERE id=3'),
         step(g,rows),step('CHECKSUM TABLE sc_opt QUICK',[['sc_mt_home.sc_opt',None]]),
         step('REPAIR TABLE sc_opt',[msg('sc_opt','repair','note',"The storage engine for the table doesn't support repair")]),
         step('OPTIMIZE LOCAL TABLE sc_opt',[msg('sc_opt','optimize','note','Table does not support optimize, doing recreate + analyze instead'),
                                            msg('sc_opt','optimize')]),
         step('CHECK TABLE sc_opt EXTENDED',[msg('sc_opt','check')]),step(g,rows),
         step('INSERT INTO sc_opt(v) VALUES (4)'),step('SELECT LAST_INSERT_ID()',[[4]]),
         step('SELECT id FROM sc_opt FORCE INDEX(ix) WHERE g=8 ORDER BY id',[[1],[4]]),step(g,rows+[[4,4,8]])],
        ['DROP TABLE sc_opt'])


def metadata():
    cols=[['id','int','NO','PRI',None,''],['v1','int','YES','',None,''],['v2','int','YES','',None,'']]
    return maintenance('metadata','USE 失败、通配列过滤与元数据一致性',
        ['15.8-USE','15.8-DESCRIBE','15.7-SHOW','15.8-HELP'],'use describe show-columns help',
        '切换不存在的库后检查当前库与原表解析。比较列名通配、WHERE 和精确名，改名后检查旧列空集与不存在表错误。HELP 只核无匹配和缺参。',
        [step('CREATE TABLE sc_meta(id INT PRIMARY KEY,v1 INT,v2 INT) ENGINE=InnoDB'),
         step('USE sc_mt_absent',error=1049),step("SELECT DATABASE(),SCHEMA()",[['sc_mt_home','sc_mt_home']]),
         step('DESCRIBE sc_meta',cols),step("DESC sc_meta 'v_'",cols[1:]),
         step("SHOW COLUMNS FROM sc_meta WHERE Field LIKE 'v_'",cols[1:]),
         step("SHOW COLUMNS FROM sc_meta LIKE 'v%' WHERE Field='v1'",error=1064),
         step('ALTER TABLE sc_meta RENAME COLUMN v1 TO score'),
         step('DESCRIBE sc_meta v1',[]),step("SHOW COLUMNS FROM sc_meta LIKE 'v_'",cols[-1:]),
         step('DESC sc_meta score',[['score','int','YES','',None,'']]),
         step('DESCRIBE sc_absent',error=1146),step("HELP 'scmtunmatchedtopic'",[]),step('HELP',error=1064)],
        ['DROP TABLE sc_meta'])


def code():
    return maintenance('code','例程代码入口与实际调用分离',
        ['15.7-SHOW-FUNCTION-CODE','15.7-SHOW-PROCEDURE-CODE','15.2-CALL','15.7-SHOW-PROFILE','15.7-SHOW-PROFILES'],
        'show-function-code show-procedure-code show-profile show-profiles call',
        '非调试构建中对照存在、缺失与不合法代码请求。用 OUT 变量核真实调用。剖析保持关闭，仅核空历史与未知编号。',
        [step('SELECT @@session.profiling',[[0]]),step('SHOW PROFILES',[]),
         step('SHOW PROFILE FOR QUERY 999',[]),
         step('CREATE FUNCTION sc_mf(n INT) RETURNS INT DETERMINISTIC NO SQL RETURN n+1'),
         step('CREATE PROCEDURE sc_mp(OUT n INT) SET n=sc_mf(7)'),
         step('SHOW FUNCTION CODE sc_mf',error=1289),step('SHOW PROCEDURE CODE sc_mp',error=1289),
         step("SHOW PROCEDURE CODE sc_mp LIKE 'x'",error=1064),
         step('CALL sc_mp(@mt)'),step('SELECT @mt,sc_mf(-2)',[[8,-1]]),
         step('DROP PROCEDURE sc_mp'),step('DROP FUNCTION sc_mf'),
         step('SHOW PROCEDURE CODE sc_mp',error=1289),step('SHOW FUNCTION CODE sc_mf',error=1289),
         step('CALL sc_mp(@mt)',error=1305)],
        ['DROP PROCEDURE IF EXISTS sc_mp','DROP FUNCTION IF EXISTS sc_mf'])


def cases():
    return [histogram(),cache(),optimize(),metadata(),code()]
