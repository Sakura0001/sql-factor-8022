import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CAND=ROOT/'phase2-work/candidate-b01/sprint8022'
steps=[]
def add(label,sql,expect_errno=0,expect_rows=None):
 s={'label':label,'sql':sql,'expect_errno':expect_errno}
 if expect_rows is not None: s['expect_rows']=expect_rows
 steps.append(s)
add('setup.db','CREATE DATABASE x06')
add('setup.use','USE x06')
add('setup.names','SET NAMES utf8mb4')
add('strict.mode',"SET SESSION sql_mode='STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION'")
add('strict.mode.read','SELECT @@sql_mode',expect_rows=[['STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION']])
# strict INSERT
add('insert.strict.create','CREATE TABLE x06_insert_strict(id INT PRIMARY KEY, v VARBINARY(4)) ENGINE=InnoDB')
add('insert.strict.base',"INSERT INTO x06_insert_strict VALUES (1, X'41')")
add('insert.strict.pre','SELECT id, HEX(v), OCTET_LENGTH(v), v IS NULL FROM x06_insert_strict ORDER BY id',expect_rows=[[1,'41',1,0]])
add('insert.strict.action',"INSERT INTO x06_insert_strict VALUES (2, X'4142434445')",expect_errno=1406)
add('insert.strict.post','SELECT id, HEX(v), OCTET_LENGTH(v), v IS NULL FROM x06_insert_strict ORDER BY id',expect_rows=[[1,'41',1,0]])
# strict UPDATE
add('update.strict.create','CREATE TABLE x06_update_strict(id INT PRIMARY KEY, v VARBINARY(4)) ENGINE=InnoDB')
add('update.strict.base',"INSERT INTO x06_update_strict VALUES (1, X'4142')")
add('update.strict.pre','SELECT id, HEX(v), OCTET_LENGTH(v), v IS NULL FROM x06_update_strict ORDER BY id',expect_rows=[[1,'4142',2,0]])
add('update.strict.action',"UPDATE x06_update_strict SET v=X'4142434445' WHERE id=1",expect_errno=1406)
add('update.strict.post','SELECT id, HEX(v), OCTET_LENGTH(v), v IS NULL FROM x06_update_strict ORDER BY id',expect_rows=[[1,'4142',2,0]])
# strict INSERT IGNORE
add('ignore.strict.create','CREATE TABLE x06_ignore_strict(id INT PRIMARY KEY, v VARBINARY(4)) ENGINE=InnoDB')
add('ignore.strict.base',"INSERT INTO x06_ignore_strict VALUES (1, X'41')")
add('ignore.strict.pre','SELECT id, HEX(v), OCTET_LENGTH(v), v IS NULL FROM x06_ignore_strict ORDER BY id',expect_rows=[[1,'41',1,0]])
add('ignore.strict.action',"INSERT IGNORE INTO x06_ignore_strict VALUES (2, X'4142434445')",expect_errno=0)
add('ignore.strict.post','SELECT id, HEX(v), OCTET_LENGTH(v), v IS NULL FROM x06_ignore_strict ORDER BY id',expect_rows=[[1,'41',1,0],[2,'41424344',4,0]])
# empty mode
add('empty.mode',"SET SESSION sql_mode=''")
add('empty.mode.read','SELECT @@sql_mode',expect_rows=[['']])
# empty INSERT
add('insert.empty.create','CREATE TABLE x06_insert_empty(id INT PRIMARY KEY, v VARBINARY(4)) ENGINE=InnoDB')
add('insert.empty.base',"INSERT INTO x06_insert_empty VALUES (1, X'41')")
add('insert.empty.pre','SELECT id, HEX(v), OCTET_LENGTH(v), v IS NULL FROM x06_insert_empty ORDER BY id',expect_rows=[[1,'41',1,0]])
add('insert.empty.action',"INSERT INTO x06_insert_empty VALUES (2, X'4142434445')",expect_errno=0)
add('insert.empty.post','SELECT id, HEX(v), OCTET_LENGTH(v), v IS NULL FROM x06_insert_empty ORDER BY id',expect_rows=[[1,'41',1,0],[2,'41424344',4,0]])
# empty UPDATE
add('update.empty.create','CREATE TABLE x06_update_empty(id INT PRIMARY KEY, v VARBINARY(4)) ENGINE=InnoDB')
add('update.empty.base',"INSERT INTO x06_update_empty VALUES (1, X'4142')")
add('update.empty.pre','SELECT id, HEX(v), OCTET_LENGTH(v), v IS NULL FROM x06_update_empty ORDER BY id',expect_rows=[[1,'4142',2,0]])
add('update.empty.action',"UPDATE x06_update_empty SET v=X'4142434445' WHERE id=1",expect_errno=0)
add('update.empty.post','SELECT id, HEX(v), OCTET_LENGTH(v), v IS NULL FROM x06_update_empty ORDER BY id',expect_rows=[[1,'41424344',4,0]])
# empty INSERT IGNORE
add('ignore.empty.create','CREATE TABLE x06_ignore_empty(id INT PRIMARY KEY, v VARBINARY(4)) ENGINE=InnoDB')
add('ignore.empty.base',"INSERT INTO x06_ignore_empty VALUES (1, X'41')")
add('ignore.empty.pre','SELECT id, HEX(v), OCTET_LENGTH(v), v IS NULL FROM x06_ignore_empty ORDER BY id',expect_rows=[[1,'41',1,0]])
add('ignore.empty.action',"INSERT IGNORE INTO x06_ignore_empty VALUES (2, X'4142434445')",expect_errno=0)
add('ignore.empty.post','SELECT id, HEX(v), OCTET_LENGTH(v), v IS NULL FROM x06_ignore_empty ORDER BY id',expect_rows=[[1,'41',1,0],[2,'41424344',4,0]])
add('cleanup.drop','DROP DATABASE x06')
spec={'label':'B01 X06/Q10 VARBINARY(4) overlong: strict vs empty sql_mode x INSERT/UPDATE/INSERT IGNORE','connect':{'autocommit':True},'steps':steps}
(CAND/'phase2/evidence/specs/x06-overlong.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n')
criteria={'spec':'phase2/evidence/specs/x06-overlong.json','target':'8.0.22','build':'e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c',
 'value_hex':'4142434445','column':'VARBINARY(4)','modes':{'strict':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','empty':''},
 'expected':{
  'insert.strict.action':{'errno':1406,'post_rows':[[1,'41',1,0]],'warnings_include':[1406]},
  'update.strict.action':{'errno':1406,'post_rows':[[1,'4142',2,0]],'warnings_include':[1406]},
  'ignore.strict.action':{'errno':0,'post_rows':[[1,'41',1,0],[2,'41424344',4,0]],'warnings_include':[1265]},
  'insert.empty.action':{'errno':0,'post_rows':[[1,'41',1,0],[2,'41424344',4,0]],'warnings_include':[1265]},
  'update.empty.action':{'errno':0,'post_rows':[[1,'41424344',4,0]],'warnings_include':[1265]},
  'ignore.empty.action':{'errno':0,'post_rows':[[1,'41',1,0],[2,'41424344',4,0]],'warnings_include':[1265]}},
 'semantics':'Strict INSERT/UPDATE reject with 1406 and leave rows unchanged; strict INSERT IGNORE and all empty-mode operations succeed with warning 1265 and truncate to 41424344.',
 'cleanup':'DROP DATABASE x06 at the end; probe instance is disposable and network-disabled.'}
(CAND/'phase2/evidence/specs/x06-overlong-criteria.json').write_text(json.dumps(criteria,ensure_ascii=False,indent=2)+'\n')
print('steps',len(steps))
