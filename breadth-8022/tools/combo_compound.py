"""Bounded stored-program interactions. Send each routine body as one statement."""
if __package__:
    from .simple_cases import case, step
else:
    from simple_cases import case, step


def example(key, title, names, focus, steps, cleanup):
    topics = ['15.6-' + n for n in names.split()]
    nodes = {'LABELS':'statement-labels','DECLARE-VARIABLE':'declare-local-variable'}
    refs = ' '.join(nodes.get(n, n.lower()) for n in names.split())
    return case('reg-cp-'+key, title, topics, refs, focus, steps, cleanup,
                conditions='每个例程定义按一条完整语句发送，保留体内分号。会话变量仅用于本例的路径记录。')


def cursors():
    routine = """CREATE PROCEDURE sc_scan(OUT trace VARCHAR(100))
BEGIN
 DECLARE x INT;
 DECLARE y INT;
 DECLARE i INT DEFAULT 0;
 DECLARE dx,dy INT DEFAULT 0;
 DECLARE a CURSOR FOR SELECT id FROM sc_q WHERE k=1 ORDER BY id;
 DECLARE b CURSOR FOR SELECT id FROM sc_q WHERE k=2 ORDER BY id;
 SET trace='';
 OPEN a;
 OPEN b;
 BEGIN
   DECLARE CONTINUE HANDLER FOR NOT FOUND SET trace=CONCAT(trace,'N');
   SIGNAL SQLSTATE '02000';
 END;
 pairs: WHILE i<5 DO
   SET i=i+1;
   BEGIN
     DECLARE CONTINUE HANDLER FOR NOT FOUND SET dx=1;
     IF dx=0 THEN FETCH a INTO x; END IF;
   END;
   BEGIN
     DECLARE CONTINUE HANDLER FOR NOT FOUND SET dy=1;
     IF dy=0 THEN FETCH b INTO y; END IF;
   END;
   IF dx AND dy THEN LEAVE pairs; END IF;
   SET trace=CONCAT(trace,IF(dx,'-',x),IF(dy,'-',y));
 END WHILE pairs;
 CLOSE b;
 BEGIN
   DECLARE CONTINUE HANDLER FOR SQLSTATE '45000'
   BEGIN
     CLOSE a;
     OPEN a;
   END;
   SIGNAL SQLSTATE '45000';
 END;
 BEGIN
   DECLARE CONTINUE HANDLER FOR NOT FOUND SET x=-1;
   FETCH a INTO x;
 END;
 SET trace=CONCAT(trace,'/',x);
 CLOSE a;
END"""
    return example('dual-cursor','双游标先后耗尽与处理器内重开',
                   'FETCH DECLARE-CURSOR OPEN CLOSE DECLARE-HANDLER WHILE LEAVE SIGNAL',
                   '两游标分别由局部 NOT FOUND 标记控制。先发 02000，再交错提取，短侧以短横线填充。'
                   '显式异常处理器关闭并重开首游标，斜线后核首值。每次最多五轮。表清空后再调用。',
                   [step('CREATE TABLE sc_q(id INT PRIMARY KEY,k INT) ENGINE=InnoDB'),
                    step('INSERT INTO sc_q VALUES (1,1),(2,2),(3,1),(5,1)'),step(routine),
                    step('CALL sc_scan(@t)'),step('SELECT @t',[['N123-5-/1']]),
                    step('UPDATE sc_q SET k=3-k'),step('CALL sc_scan(@t)'),step('SELECT @t',[['N21-3-5/2']]),
                    step('DELETE FROM sc_q'),step('CALL sc_scan(@t)'),step('SELECT @t',[['N/-1']])],
                   ['DROP PROCEDURE sc_scan','DROP TABLE sc_q'])


def flow():
    routine = """CREATE FUNCTION sc_path(n INT) RETURNS VARCHAR(32) DETERMINISTIC NO SQL
BEGIN
 DECLARE i INT DEFAULT 0;
 DECLARE j INT DEFAULT 0;
 DECLARE k INT DEFAULT 0;
 DECLARE s VARCHAR(32) DEFAULT '';
 IF n IS NULL THEN RETURN NULL; END IF;
 outer_lp: LOOP
   SET i=i+1;
   IF i>n OR i>4 THEN LEAVE outer_lp; END IF;
   IF i=2 THEN ITERATE outer_lp; END IF;
   inner_block: BEGIN
     DECLARE v INT DEFAULT i*10;
     BEGIN DECLARE v INT DEFAULT 9; SET s=CONCAT(s,v); END;
     IF i=3 THEN LEAVE inner_block; END IF;
     SET s=CONCAT(s,v);
   END inner_block;
 END LOOP outer_lp;
 WHILE j<n AND j<4 DO SET j=j+1; END WHILE;
 rp: REPEAT
   SET k=k+1;
   IF k=1 THEN ITERATE rp; END IF;
 UNTIL k>=n OR k>=4 END REPEAT rp;
 RETURN CONCAT(s,'/',j,'/',k);
END"""
    return example('flow','嵌套同名变量与三种循环的边界',
                   'LOOP LABELS ITERATE LEAVE BEGIN-END DECLARE-VARIABLE IF WHILE REPEAT RETURN',
                   '函数内循环跳过第二轮，第三轮只退出内块。内变量 9 遮蔽外变量后应恢复。'
                   'REPEAT 首轮 ITERATE 跳过 UNTIL，故 n 为零仍执行两轮。LOOP 最多五轮，WHILE 与 REPEAT 最多四轮。',
                   [step(routine),step('SELECT sc_path(NULL),sc_path(-1),sc_path(0),sc_path(1)',[[None,'/0/2','/0/2','910/1/2']]),
                    step('SELECT sc_path(2),sc_path(3),sc_path(4),sc_path(999)',[['910/2/2','9109/3/3','9109940/4/4','9109940/4/4']])],
                   ['DROP FUNCTION sc_path'])


def nested():
    routine = """CREATE PROCEDURE sc_tx(IN v INT)
BEGIN
 DECLARE bad CONDITION FOR SQLSTATE '45000';
 DECLARE EXIT HANDLER FOR bad
 BEGIN
   GET STACKED DIAGNOSTICS CONDITION 1 @state_out=RETURNED_SQLSTATE,@err_out=MYSQL_ERRNO,@msg_out=MESSAGE_TEXT;
   ROLLBACK TO SAVEPOINT before_sc;
   SET @path=CONCAT(@path,'X');
 END;
 SET @path='';
 SAVEPOINT before_sc;
 INSERT INTO sc_rows VALUES (10);
 BEGIN
   DECLARE EXIT HANDLER FOR bad
   BEGIN
     INSERT INTO sc_rows VALUES (20);
     GET STACKED DIAGNOSTICS CONDITION 1 @err_in=MYSQL_ERRNO,@msg_in=MESSAGE_TEXT;
     SET @path=CONCAT(@path,'I');
     RESIGNAL SET MESSAGE_TEXT='outer';
   END;
   CASE
     WHEN v IS NULL THEN SIGNAL bad SET MYSQL_ERRNO=30001,MESSAGE_TEXT='null';
     WHEN v<0 THEN
       IF v=-1 THEN SIGNAL bad SET MYSQL_ERRNO=30002,MESSAGE_TEXT='minus'; END IF;
     ELSE SET @path='ok';
   END CASE;
   INSERT INTO sc_rows VALUES (30);
 END;
 SET @path=CONCAT(@path,'Y');
END"""
    steps = [step('CREATE TABLE sc_rows(id INT PRIMARY KEY) ENGINE=InnoDB'),step(routine),
             step('START TRANSACTION'),step('INSERT INTO sc_rows VALUES (1)')]
    read = 'SELECT id FROM sc_rows ORDER BY id'
    for arg, errno, msg in [('NULL',30001,'null'),('-1',30002,'minus')]:
        steps += [step('SET @err_in=NULL,@msg_in=NULL,@state_out=NULL,@err_out=NULL,@msg_out=NULL'),
                  step(f'CALL sc_tx({arg})'),
                  step('SELECT @path,@err_in,@msg_in,@state_out,@err_out,@msg_out',[['IX',errno,msg,'45000',errno,'outer']]),
                  step(read,[[1]])]
    steps += [step('CALL sc_tx(5)'),step('SELECT @path',[['okY']]),step(read,[[1],[10],[30]]),step('ROLLBACK'),step(read,[])]
    return example('stacked','CASE 与 IF 抛错、嵌套诊断和保存点回滚',
                   'GET-DIAGNOSTICS RESIGNAL SIGNAL DECLARE-CONDITION DECLARE-HANDLER CASE IF BEGIN-END',
                   '在事务中嵌套捕获两个不同错误。内层先写表再取 STACKED，改写消息后外层核原编号、状态及新消息。'
                   '局部回滚保留调用前的写入，正常路径继续，最后全事务回滚。',
                   steps,['DROP PROCEDURE sc_tx','DROP TABLE sc_rows'])


def trigger():
    routine = """CREATE TRIGGER sc_guard BEFORE INSERT ON sc_guarded FOR EACH ROW
BEGIN
 DECLARE bad CONDITION FOR SQLSTATE '45000';
 DECLARE EXIT HANDLER FOR bad
 BEGIN
   GET STACKED DIAGNOSTICS CONDITION 1 @reason=MESSAGE_TEXT;
   RESIGNAL SET MYSQL_ERRNO=30004,MESSAGE_TEXT='rejected';
 END;
 CASE WHEN NEW.v<0 THEN SIGNAL bad SET MESSAGE_TEXT='negative';
 ELSE SET NEW.v=NEW.v+1;
 END CASE;
END"""
    return example('trigger','触发器改写异常与多行写入回滚',
                   'RESIGNAL SIGNAL CASE DECLARE-HANDLER DECLARE-CONDITION GET-DIAGNOSTICS',
                   '触发器先改第一行，再拒绝第二行。核外层错误号、原始原因、多行语句整体撤销和事务内既有行。'
                   '重试后 COMMIT，核被改写的列值。',
                   [step('CREATE TABLE sc_guarded(id INT PRIMARY KEY,v INT) ENGINE=InnoDB'),step(routine),
                    step('START TRANSACTION'),step('SET @reason=NULL'),step('INSERT INTO sc_guarded VALUES (1,10)'),
                    step('INSERT INTO sc_guarded VALUES (2,20),(3,-1)',error=30004),
                    step('SELECT @reason',[['negative']]),step('SELECT * FROM sc_guarded ORDER BY id',[[1,11]]),
                    step('INSERT INTO sc_guarded VALUES (2,20),(3,30)'),step('COMMIT'),
                    step('SELECT * FROM sc_guarded ORDER BY id',[[1,11],[2,21],[3,31]])],
                   ['DROP TRIGGER sc_guard','DROP TABLE sc_guarded'])


def priority():
    routine = """CREATE PROCEDURE sc_priority(OUT s VARCHAR(32))
BEGIN
 DECLARE CONTINUE HANDLER FOR 1062 SET s=CONCAT(s,'E');
 DECLARE CONTINUE HANDLER FOR SQLSTATE '23000' SET s=CONCAT(s,'S');
 SET s='';
 BEGIN
   DECLARE EXIT HANDLER FOR SQLEXCEPTION SET s=CONCAT(s,'X');
   INSERT INTO sc_key VALUES (1);
   SET s=CONCAT(s,'!');
 END;
 INSERT INTO sc_key VALUES (1);
 BEGIN
   DECLARE CONTINUE HANDLER FOR SQLWARNING,NOT FOUND SET s=CONCAT(s,'W');
   SIGNAL SQLSTATE '01000';
   SIGNAL SQLSTATE '02000';
 END;
 SET s=CONCAT(s,'.');
END"""
    return example('priority','异常就近匹配、同层优先级与多条件处理器',
                   'DECLARE-HANDLER SIGNAL BEGIN-END',
                   '同一重复键在内层由宽泛 EXIT 捕获，退出后同层错误号处理器优先于 SQLSTATE。'
                   '随后由一个 CONTINUE 处理器分别处理警告与未找到。',
                   [step('CREATE TABLE sc_key(id INT PRIMARY KEY) ENGINE=InnoDB'),
                    step('INSERT INTO sc_key VALUES (1)'),step(routine),step('CALL sc_priority(@s)'),
                    step('SELECT @s',[['XEWW.']]),step('SELECT id FROM sc_key',[[1]])],
                   ['DROP PROCEDURE sc_priority','DROP TABLE sc_key'])


def cases():
    return [cursors(),flow(),nested(),trigger(),priority()]
