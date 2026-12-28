"""Object lifecycle checks on a private disposable server."""
if __package__:
    from .simple_cases import case, step
else:
    from simple_cases import case, step


def database():
    exists = "SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='sc_case_aux'"
    c = case('reg-database','建库、切换、条件创建与条件删除',
             ['15.1-CREATE-DATABASE','15.1-DROP-DATABASE','15.8-USE'],
             'create-database use drop-database',
             '用两个独立库确认 USE 生效。核对重建警告、删除后库名消失以及缺失对象的条件删除。',
             [step(exists,[[0]]),step('CREATE DATABASE sc_case_aux'),step(exists,[[1]]),
              step('CREATE DATABASE sc_case_aux',error=1007),
              step('CREATE DATABASE IF NOT EXISTS sc_case_aux'),
              step('SHOW WARNINGS',[['Note',1007,"Can\'t create database \'sc_case_aux\'; database exists"]]),
              step('USE sc_case_aux'),step('SELECT DATABASE()', [['sc_case_aux']]),
              step('USE sc_case_home'),step('SELECT DATABASE()',[['sc_case_home']]),
              step('DROP DATABASE sc_case_aux'),step(exists,[[0]]),
              step('DROP DATABASE IF EXISTS sc_case_aux'),step(exists,[[0]]),
              step('CREATE DATABASE IF NOT EXISTS sc_case_aux'),step(exists,[[1]]),
              step('DROP DATABASE IF EXISTS sc_case_aux'),step(exists,[[0]])],
             ['DROP DATABASE IF EXISTS sc_case_aux'],
             conditions='仅在本例独占的一次性实例运行，初始测试库为 sc_case_home，sc_case_aux 必须不存在。')
    return dict(c,checklist_ids=[1,2,3,4,5])


def routines():
    metadata = ("SELECT ROUTINE_TYPE,ROUTINE_NAME,ROUTINE_COMMENT FROM information_schema.ROUTINES "
                "WHERE ROUTINE_SCHEMA=DATABASE() ORDER BY ROUTINE_NAME")
    c = case('reg-routines','存储过程特征修改与函数调用',
             ['15.1-CREATE-PROCEDURE','15.1-ALTER-PROCEDURE','15.1-DROP-PROCEDURE','15.2-CALL',
              '15.1-CREATE-FUNCTION-STORED','15.1-DROP-FUNCTION-STORED'],
             'create-procedure alter-procedure drop-procedure call',
             '存储过程只改注释，前后用不同输入核 OUT 参数。函数核负数与 NULL。删除后分别核调用错误和元数据。',
             [step("CREATE PROCEDURE sc_p(IN v INT,OUT w INT) COMMENT 'first' SET w=v+1"),
              step('CALL sc_p(5,@w)'),step('SELECT @w',[[6]]),
              step(metadata,[['PROCEDURE','sc_p','first']]),
              step("ALTER PROCEDURE sc_p COMMENT 'second'"),
              step('CALL sc_p(-3,@w)'),step('SELECT @w',[[-2]]),
              step('CREATE FUNCTION sc_f(x INT) RETURNS INT DETERMINISTIC NO SQL RETURN x*2'),
              step('SELECT sc_f(-2),sc_f(NULL)',[[-4,None]]),
              step(metadata,[['FUNCTION','sc_f',''],['PROCEDURE','sc_p','second']]),
              step('DROP FUNCTION sc_f'),step('SELECT sc_f(2)',error=1305),
              step('DROP PROCEDURE sc_p'),step('CALL sc_p(3,@w)',error=1305),step(metadata,[])],
             ['DROP FUNCTION IF EXISTS sc_f','DROP PROCEDURE IF EXISTS sc_p'])
    return dict(c,checklist_ids=list(range(60,67)))


def triggers():
    audit = 'SELECT op,pid,v FROM sc_audit ORDER BY seq'
    events = [['I',1,10],['U',1,12],['D',1,12]]
    c = case('reg-triggers','三类触发器与自增列回读',
             ['15.1-CREATE-TRIGGER','15.1-DROP-TRIGGER','15.1-AUTO-INCREMENT'],
             'create-trigger drop-trigger create-table',
             '用自增键关联触发器日志。先查 NEW、OLD 与事件顺序，删触发器后再写入，核日志不再变化。',
             [step('CREATE TABLE sc_events(id INT AUTO_INCREMENT PRIMARY KEY,v INT) ENGINE=InnoDB'),
              step('CREATE TABLE sc_audit(seq INT AUTO_INCREMENT PRIMARY KEY,op CHAR(1),pid INT,v INT) ENGINE=InnoDB'),
              step("CREATE TRIGGER sc_i AFTER INSERT ON sc_events FOR EACH ROW INSERT INTO sc_audit(op,pid,v) VALUES ('I',NEW.id,NEW.v)"),
              step("CREATE TRIGGER sc_u AFTER UPDATE ON sc_events FOR EACH ROW INSERT INTO sc_audit(op,pid,v) VALUES ('U',NEW.id,NEW.v)"),
              step("CREATE TRIGGER sc_d AFTER DELETE ON sc_events FOR EACH ROW INSERT INTO sc_audit(op,pid,v) VALUES ('D',OLD.id,OLD.v)"),
              step('INSERT INTO sc_events(v) VALUES (10)'),step('SELECT LAST_INSERT_ID()',[[1]]),
              step('UPDATE sc_events SET v=v+2 WHERE id=1'),step('DELETE FROM sc_events WHERE id=1'),
              step(audit,events),step('DROP TRIGGER sc_i'),step('DROP TRIGGER sc_u'),step('DROP TRIGGER sc_d'),
              step("SELECT COUNT(*) FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE()",[[0]]),
              step('INSERT INTO sc_events(v) VALUES (5)'),step('SELECT LAST_INSERT_ID()',[[2]]),
              step('UPDATE sc_events SET v=7 WHERE id=2'),step('SELECT * FROM sc_events',[[2,7]]),
              step('DELETE FROM sc_events WHERE id=2'),step(audit,events)],
             ['DROP TABLE sc_audit','DROP TABLE sc_events'])
    return dict(c,checklist_ids=[56,57,58,59,67])


def cases():
    return [database(),routines(),triggers()]
