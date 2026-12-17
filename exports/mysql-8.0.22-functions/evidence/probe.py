from lab.mysql8022.instance import isolated_instance,sha256_file,resolve_basedir
import pymysql,json,sys,datetime,uuid,time,pathlib,re,hashlib
def probe(cases,out):
 assert len(cases)<550 and sha256_file(resolve_basedir()/'bin/mysqld')=='e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c'
 deadline=time.monotonic()+400
 with isolated_instance(extra_args=('--secure-file-priv=NULL',)) as server,server.connect(read_timeout=10,write_timeout=10) as db,db.cursor() as cur:
  cur.execute('SELECT VERSION(),@@version_comment,@@sql_mode,@@character_set_connection,@@server_uuid')
  env=cur.fetchone()
  assert env[0]=='8.0.22'
  data=dict(run_id=str(uuid.uuid4()),started=server.started_utc,mysqld_sha256=server.fingerprint['mysqld_sha256'],version=env[0],edition=env[1],sql_mode=env[2],charset=env[3],server_uuid=env[4],checks={})
  cur.execute("SELECT t.name FROM mysql.help_topic t JOIN mysql.help_category c ON c.help_category_id=t.help_category_id ORDER BY t.name")
  data['help']=[x[0] for x in cur.fetchall()]
  cur.execute("SELECT UDF_NAME FROM performance_schema.user_defined_functions ORDER BY UDF_NAME")
  data['loadable']=[x[0] for x in cur.fetchall()]
  for sql in ['CREATE DATABASE func_check','USE func_check','CREATE TABLE t (i INT DEFAULT 1, s VARCHAR(80), FULLTEXT(s))']:cur.execute(sql)
  for idx,(n,choices) in enumerate(cases.items()):
   assert time.monotonic()<deadline and len(choices)<=12
   obs=data['checks'][n]=[]
   for sql in choices:
    assert sql.startswith(('SELECT ','INSERT INTO t ')) and ';' not in sql
    try:cur.execute('PREPARE fn_check FROM %s',(sql,))
    except pymysql.MySQLError as e:
     obs.append(dict(sql=sql,errno=e.args[0],error=str(e.args[1])))
     if e.args[0] in (1305,):break
    else:
     cur.execute('SHOW WARNINGS')
     obs.append(dict(sql=sql,errno=0,warnings=cur.fetchall()))
     cur.execute('DEALLOCATE PREPARE fn_check')
     break
   if obs[-1]['errno']:print(n,obs[0]['errno'],obs[0]['error'][:110],flush=True)
  print('loadable',data['loadable'],flush=True)
 pathlib.Path(out).write_text(json.dumps(data,ensure_ascii=False,indent=1))
if __name__=='__main__':probe(json.loads(pathlib.Path(sys.argv[1]).read_text()),sys.argv[2])
