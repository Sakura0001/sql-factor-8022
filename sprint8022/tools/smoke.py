"""Read-only inputs. Execute fixed examples on a disposable, networking-disabled 8.0.22 server only."""
import sys,json,time,uuid,hashlib,datetime
from pathlib import Path
from contextlib import closing
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE.parent))
from lab.mysql8022.instance import isolated_instance
from lab.mysql8022.integrity import QUALIFIED
import pymysql
def require(ok,msg):
    if not ok: raise ValueError(msg)
def norm(x):
    if isinstance(x,bytes):return {"hex":x.hex()}
    if isinstance(x,(tuple,list)):return [norm(y) for y in x]
    if x is None or type(x) in (int,float,str):return x
    return str(x)
def run():
    series=[]
    rid='smoke-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:6]
    until=time.monotonic()+180
    with isolated_instance(extra_args=['--secure-file-priv=NULL']) as inst:
        sha=inst.fingerprint['mysqld_sha256']
        require(sha in QUALIFIED,'build')
        with closing(inst.connect(read_timeout=8,write_timeout=8)) as db, db.cursor() as cur:
            cur.execute('SELECT VERSION(),@@skip_networking,@@socket,@@sql_mode,@@character_set_connection,@@time_zone')
            env=cur.fetchone()
            require(env[:3]==('8.0.22',1,str(inst.socket)),'instance')
            cur.execute('CREATE DATABASE factor_week DEFAULT CHARACTER SET utf8mb4')
            cur.execute('USE factor_week')
            cur.execute("SELECT c.name, t.name FROM mysql.help_topic t JOIN mysql.help_category c USING(help_category_id) ORDER BY 1,2")
            help_names=norm(cur.fetchall())
            def step(name,sql,expected=None,errno=0):
                require(time.monotonic()<until,'timeout')
                rec={'seq':len(series)+1,'topic':name,'sql':sql,'expected_errno':errno,'expected_rows':expected}
                try:
                    cur.execute(sql)
                    rec.update(errno=0,affected=cur.rowcount,rows=norm(cur.fetchall()) if cur.description else None,
                        columns=[c[0] for c in cur.description or []])
                except pymysql.MySQLError as e:
                    rec.update(errno=e.args[0],message=str(e.args[1]),rows=None)
                cur.execute("SHOW WARNINGS")
                rec['diagnostics']=norm(cur.fetchall())
                series.append(rec)
                require(rec['errno']==errno and (expected is None or expected==rec['rows']),rec)
                return rec
            numeric='TINYINT SMALLINT MEDIUMINT INT BIGINT DECIMAL FLOAT DOUBLE BIT'.split()
            geo=dict(GEOMETRY='POINT(1 2)',POINT='POINT(1 2)',LINESTRING='LINESTRING(0 0,1 2)',POLYGON='POLYGON((0 0,2 0,0 2,0 0))',
                MULTIPOINT='MULTIPOINT(0 0,1 2)',MULTILINESTRING='MULTILINESTRING((0 0,1 2))',MULTIPOLYGON='MULTIPOLYGON(((0 0,2 0,0 2,0 0)))',GEOMETRYCOLLECTION='GEOMETRYCOLLECTION(POINT(1 2))')
            values={k:'1' for k in numeric}
            values.update(DATE="'2024-02-29'",DATETIME="'2024-02-29 12:34:56'",TIMESTAMP="'2024-02-29 12:34:56'",TIME="'12:34:56'",YEAR='2024',JSON='JSON_OBJECT("k",1)')
            values.update({k:"'a'" for k in 'CHAR VARCHAR BINARY VARBINARY TINYBLOB BLOB MEDIUMBLOB LONGBLOB TINYTEXT TEXT MEDIUMTEXT LONGTEXT ENUM SET'.split()})
            values.update({k:f"ST_GeomFromText('{v}')" for k,v in geo.items()})
            require(len(values)==37,'types')
            for k,value in values.items():
                decl=k+('(4)' if k in ('BINARY','VARBINARY','CHAR','VARCHAR') else "('a','b')" if k in ('ENUM','SET') else '')
                step('type:'+k,'CREATE TABLE sample (v '+decl+' NULL) ENGINE=InnoDB')
                step('type:'+k,'INSERT INTO sample(v) VALUES ('+value+'),(NULL)')
                step('type:'+k,'SELECT COUNT(*),COUNT(v) FROM sample',[[2,1]])
                col='ST_AsText(v)' if k in geo else 'HEX(v)' if k in ('BINARY','VARBINARY','BIT') or k.endswith('BLOB') else 'CAST(v AS CHAR)'
                step('type:'+k,'SELECT '+col+' FROM sample WHERE v IS NOT NULL')
                step('type:'+k,'DROP TABLE sample')
            for text in ['BOOL','BOOLEAN','INT1','INT2','INT3','INT4','INT8','INTEGER','MIDDLEINT','DEC','NUMERIC','FIXED','FLOAT4','FLOAT8','REAL','DOUBLE PRECISION','NCHAR(2)','NVARCHAR(2)','NATIONAL CHAR(2)','NATIONAL VARCHAR(2)','CHARACTER(2)','CHARACTER VARYING(2)','LONG VARCHAR','LONG VARBINARY','LONG','GEOMCOLLECTION','SERIAL','CHAR(2) BYTE','NATIONAL CHARACTER(2)','CHAR VARYING(2)','VARCHARACTER(2)','NATIONAL CHAR VARYING(2)','NATIONAL CHARACTER VARYING(2)','NCHAR VARYING(2)','NCHAR VARCHAR(2)']:
                step('alias:'+text,'CREATE TABLE a (v '+text+') ENGINE=InnoDB')
                step('alias:'+text,"SELECT DATA_TYPE,COLUMN_TYPE,CHARACTER_SET_NAME FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='a' AND column_name='v'")
                step('alias:'+text,'DROP TABLE a')
            for name,sql,want in [
                ('CREATE DATABASE','CREATE DATABASE extra_db',None),
                ('ALTER DATABASE','ALTER DATABASE extra_db CHARACTER SET latin1',None),
                ('USE','USE extra_db',None),
                ('SELECT','SELECT DATABASE(),@@character_set_database',[['extra_db','latin1']]),
                ('USE','USE factor_week',None),
                ('DROP DATABASE','DROP DATABASE extra_db',None),
                ('CREATE EVENT',"CREATE EVENT ev ON SCHEDULE EVERY 1 DAY DISABLE DO SET @n=1",None),
                ('ALTER EVENT',"ALTER EVENT ev COMMENT 'demo'",None),
                ('DROP EVENT','DROP EVENT ev',None),
                ('CREATE FUNCTION (STORED)','CREATE FUNCTION inc_n(n INT) RETURNS INT DETERMINISTIC NO SQL RETURN n+1',None),
                ('ALTER FUNCTION',"ALTER FUNCTION inc_n COMMENT 'demo'",None),
                ('SELECT','SELECT inc_n(2)',[[3]]),
                ('DROP FUNCTION (STORED)','DROP FUNCTION inc_n',None),
                ('CREATE TEMPORARY TABLE','CREATE TEMPORARY TABLE tt(x INT)',None),
                ('DROP TABLE','DROP TEMPORARY TABLE tt',None),
                ('CREATE TABLE','CREATE TABLE h(k INT PRIMARY KEY) ENGINE=MyISAM',None),
                ('INSERT','INSERT INTO h VALUES (9)',None),
                ('HANDLER','HANDLER h OPEN',None),
                ('HANDLER','HANDLER h READ FIRST',[[9]]),
                ('HANDLER','HANDLER h CLOSE',None),
                ('DROP TABLE','DROP TABLE h',None),
                ('PARENTHESIZED QUERY EXPRESSIONS','(SELECT 1)',[[1]]),
                ('SHOW REPLICAS','SHOW REPLICAS',[]),
                ('SHOW REPLICA STATUS','SHOW REPLICA STATUS',[]),
                ('SHOW SLAVE HOSTS','SHOW SLAVE HOSTS',[]),
                ('SHOW SLAVE STATUS','SHOW SLAVE STATUS',[]),
                ('CREATE TABLE','CREATE TABLE t(id INT PRIMARY KEY, v INT NOT NULL) ENGINE=InnoDB',None),
                ('INSERT','INSERT INTO t VALUES (1,10),(2,20)',None),
                ('INSERT','INSERT INTO t SET id=3,v=30',None),
                ('INSERT','INSERT INTO t SELECT id+3,v+1 FROM t WHERE id=1',None),
                ('INSERT','INSERT INTO t VALUES (1,9) ON DUPLICATE KEY UPDATE v=v+1',None),
                ('UPDATE','UPDATE t SET v=v+2 WHERE id=2',None),
                ('REPLACE','REPLACE INTO t VALUES (3,33)',None),
                ('SELECT','SELECT * FROM t ORDER BY id',[[1,11],[2,22],[3,33],[4,11]]),
                ('DELETE','DELETE FROM t WHERE id=4',None),
                ('TABLE','TABLE t ORDER BY id',[[1,11],[2,22],[3,33]]),
                ('VALUES','VALUES ROW(1,2), ROW(3,4)',[[1,2],[3,4]]),
                ('WITH','WITH q AS (SELECT v FROM t WHERE id<3) SELECT COUNT(*) FROM q',[[2]]),
                ('UNION','SELECT 1 UNION SELECT 1',[[1]]),
                ('UNION','SELECT 1 UNION ALL SELECT 1',[[1],[1]]),
                ('DO','DO 1+1',None),
                ('START TRANSACTION','START TRANSACTION',None),
                ('SAVEPOINT','SAVEPOINT s',None),
                ('UPDATE','UPDATE t SET v=0',None),
                ('ROLLBACK TO SAVEPOINT','ROLLBACK TO SAVEPOINT s',None),
                ('RELEASE SAVEPOINT','RELEASE SAVEPOINT s',None),
                ('COMMIT','COMMIT',None),
                ('SELECT','SELECT v FROM t ORDER BY id',[[11],[22],[33]]),
                ('PREPARE',"PREPARE st FROM 'SELECT v FROM t WHERE id=?'",None),
                ('SET','SET @x=2',None),
                ('EXECUTE','EXECUTE st USING @x',[[22]]),
                ('DEALLOCATE PREPARE','DEALLOCATE PREPARE st',None),
                ('ALTER TABLE','ALTER TABLE t ADD COLUMN g INT AS (v+1) STORED',None),
                ('SELECT','SELECT g FROM t ORDER BY id',[[12],[23],[34]]),
                ('CREATE INDEX','CREATE INDEX ix ON t(g)',None),
                ('DROP INDEX','DROP INDEX ix ON t',None),
                ('CREATE VIEW','CREATE VIEW vw AS SELECT id FROM t',None),
                ('ALTER VIEW','ALTER VIEW vw AS SELECT id FROM t WHERE v>20',None),
                ('SELECT','SELECT * FROM vw ORDER BY id',[[2],[3]]),
                ('DROP VIEW','DROP VIEW vw',None),
                ('CREATE TRIGGER','CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET NEW.v=NEW.v+1',None),
                ('INSERT','INSERT INTO t(id,v) VALUES(4,40)',None),
                ('SELECT','SELECT v,g FROM t WHERE id=4',[[41,42]]),
                ('DROP TRIGGER','DROP TRIGGER tr',None),
                ('CREATE PROCEDURE','CREATE PROCEDURE p(IN n INT) SET @out_v=n+1',None),
                ('ALTER PROCEDURE',"ALTER PROCEDURE p COMMENT 'demo'",None),
                ('CALL','CALL p(4)',None),
                ('SELECT','SELECT @out_v',[[5]]),
                ('DROP PROCEDURE','DROP PROCEDURE p',None),
                ('WITH RECURSIVE','WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM r WHERE n<3) SELECT SUM(n)+0e0 FROM r',[[6.0]]),
                ('INSERT SELECT','INSERT INTO t(id,v) SELECT 5,50',None),
                ('INSERT ON DUPLICATE KEY UPDATE','INSERT INTO t(id,v) VALUES(5,50) ON DUPLICATE KEY UPDATE v=v+1',None),
                ('SELECT','SELECT v FROM t WHERE id=5',[[51]]),
                ('SELECT INTO','SELECT v INTO @r FROM t WHERE id=5',None),
                ('SELECT','SELECT @r',[[51]]),
                ('JOIN','SELECT a.id FROM t a JOIN t b ON a.id=b.id WHERE a.id=1',[[1]]),
                ('SELECT WINDOW','SELECT id,ROW_NUMBER() OVER(ORDER BY id) FROM t ORDER BY id LIMIT 2',[[1,1],[2,2]]),
                ('RENAME TABLE','RENAME TABLE t TO t2',None),
                ('TRUNCATE TABLE','TRUNCATE TABLE t2',None),
                ('SELECT','SELECT COUNT(*) FROM t2',[[0]]),
                ('DROP TABLE','DROP TABLE t2',None)
            ]: step(name,sql,want)
            for name in ('EXCEPT','INTERSECT'): step('excluded:'+name,'SELECT 1 '+name+' SELECT 2',errno=1064)
    out=BASE/'samples'/rid
    out.mkdir(parents=True,exist_ok=False)
    doc=dict(run_id=rid,version=env[0],build=sha,network_off=env[1],sql_mode=env[3],charset=env[4],time_zone=env[5],schema='factor_week',driver='PyMySQL',autocommit=True,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),steps=series)
    (out/'steps.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
    (out/'help_names.json').write_text(json.dumps(help_names,ensure_ascii=False,indent=1)+'\n')
    print(rid,len(series),len(help_names))
if __name__=='__main__':run()
