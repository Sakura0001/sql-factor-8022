"""Fixed examples only on a new private MySQL instance, no input SQL from other agents."""
import sys,json,datetime,time
from contextlib import closing
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from lab.mysql8022.instance import isolated_instance
from lab.mysql8022.integrity import QUALIFIED
from pymysql import MySQLError
out=[]
with isolated_instance(extra_args=['--secure-file-priv=NULL']) as inst:
 if inst.fingerprint['mysqld_sha256'] not in QUALIFIED:raise ValueError('build')
 with closing(inst.connect(read_timeout=6,write_timeout=6)) as conn,conn.cursor() as c:
    c.execute('SELECT VERSION(),@@skip_networking,@@socket,@@sql_mode')
    v,n,s,m=c.fetchone()
    if (v,n,s)!=('8.0.22',1,str(inst.socket)):raise ValueError('server')
    start=time.monotonic()
    for sql in ['CREATE DATABASE r2review', 'USE r2review', 'CREATE TABLE z(a TINYINT(3) ZEROFILL)', 'INSERT INTO z VALUES (5),(127)', "SELECT a, CAST(a AS CHAR), CONCAT(a,''), CAST(a+0 AS CHAR) FROM z ORDER BY a", 'SELECT a,CAST(a AS CHAR) FROM (SELECT a FROM z UNION SELECT a FROM z) AS u ORDER BY a', 'INSERT INTO z VALUES(-1)', 'CREATE TABLE d52(a DECIMAL(5,2))', 'INSERT INTO d52 VALUES (1.005),(1.004),(-1.005)', 'SELECT a FROM d52 ORDER BY a', 'INSERT INTO d52 VALUES (999.995)', 'CREATE TABLE t1(a INT, b INT, c INT AS (a+b))', 'INSERT INTO t1(a,b) VALUES (1,2)', 'SELECT a,b,c FROM t1 ORDER BY a', 'CREATE TABLE t17(a INT, g INT AS (a+1) VIRTUAL, INDEX idx_g (g))', 'INSERT INTO t1(a,b) VALUES (3,4)', 'UPDATE t1 SET a=10 WHERE b=2', 'SELECT a,b,c FROM t1 ORDER BY b', "INSERT INTO ch_mb(a) VALUES ('你好世界')"]:
      if time.monotonic()-start>60:raise TimeoutError()
      rec=dict(sql=sql)
      try:
        c.execute(sql)
        rec.update(rows=c.fetchall() if c.description else None,errno=0)
      except MySQLError as e:rec.update(errno=e.args[0],message=e.args[1])
      c.execute('SHOW WARNINGS')
      rec['warnings']=c.fetchall()
      out.append(rec)
print(json.dumps(dict(version=v,build=inst.fingerprint['mysqld_sha256'],skip_networking=n,mode=m,started=inst.started_utc,steps=out),ensure_ascii=False,indent=2,default=str))
