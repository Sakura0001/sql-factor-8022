"""Finite Cartesian products with independently computed row / error oracles."""
from itertools import product
if __package__:
    from .simple_cases import case, step
else:
    from simple_cases import case, step

AXES = {
    'write': {'storage':['VIRTUAL','STORED'], 'collation':['utf8mb4_bin','utf8mb4_0900_ai_ci','utf8mb4_general_ci'],
              'operation':['IGNORE','ODKU','REPLACE'], 'input':['a','A ',None,'A']},
    'null': {'semijoin':['on','off'], 'materialization':['on','off'], 'index':['visible','invisible'],
             'input':['empty','null','values','mixed']},
    'trigger': {'type':['BINARY(4)','VARBINARY(4)','TINYINT'], 'storage':['VIRTUAL','STORED'],
                'event':['read','assign','update','delete']},
    'snapshot': {'isolation':['READ COMMITTED','REPEATABLE READ'],'change':['insert','update','delete'],
                 'end':['commit','rollback']},
}


def matrix_item(key, factors, title, topics, nodes, focus, steps, cleanup, conditions=''):
    dims = AXES[key]
    indices = '-'.join(str(dims[name].index(v)) for name,v in zip(dims,factors))
    c = case(f'reg-mx-{key}-{indices}', title, topics, nodes, focus, steps, cleanup,
             conditions=conditions, terms=['组合 '+key])
    c['matrix'] = key
    c['factors'] = dict(zip(dims,factors))
    return c


def write(storage, collation, operation, value):
    # Compare ASCII weights only. The three fixtures separate padding and case.
    same = value == 'A' or (value=='a' and collation!='utf8mb4_bin') or (
        value=='A ' and collation!='utf8mb4_0900_ai_ci')
    literal = 'NULL' if value is None else repr(value)
    sql = ('INSERT IGNORE' if operation=='IGNORE' else 'INSERT' if operation=='ODKU' else 'REPLACE')
    sql += f' INTO sc_w(id,k,n) VALUES(2,{literal},7)'
    if operation=='ODKU':
        sql += ' ON DUPLICATE KEY UPDATE n=n+7'
    seed = [[1,'41',3,6]]
    incoming = [2,None if value is None else value.encode().hex().upper(),7,14]
    if not same:
        rows, count, log = seed+[incoming],1,[['I',2]]
    elif operation=='IGNORE':
        rows, count, log = seed,0,[]
    elif operation=='ODKU':
        rows,count,log = [[1,'41',10,20]],2,[['U',1]]
    else:
        rows,count,log = [incoming],2,[['D',1],['I',2]]
    read = 'SELECT id,HEX(k),n,g FROM sc_w ORDER BY id'
    events = 'SELECT op,item FROM sc_trace ORDER BY seq'
    steps = [step(f'CREATE TABLE sc_w(id INT PRIMARY KEY,k VARCHAR(4) CHARACTER SET utf8mb4 COLLATE {collation} UNIQUE,'
                  f'n INT, g INT AS (n*2) {storage}, KEY ig(g)) ENGINE=InnoDB'),
             step('CREATE TABLE sc_trace(seq INT AUTO_INCREMENT PRIMARY KEY,op CHAR(1),item INT) ENGINE=InnoDB'),
             step("INSERT INTO sc_w(id,k,n) VALUES (1,'A',3)")]
    for event,ref in [('INSERT','NEW'),('UPDATE','NEW'),('DELETE','OLD')]:
        steps.append(step(f"CREATE TRIGGER sc_{event} AFTER {event} ON sc_w FOR EACH ROW "
                          f"INSERT INTO sc_trace(op,item) VALUES ('{event[0]}',{ref}.id)"))
    steps += [step('START TRANSACTION'),step('SAVEPOINT before_change'),
              dict(step(sql),expect_affected=count,expect_warning_codes=[1062] if same and operation=='IGNORE' else []),
              step(read,rows),step(events,log),
              step('SELECT id FROM sc_w FORCE INDEX (ig) WHERE g IN (14,20) ORDER BY id',[[r[0]] for r in rows if r[3]!=6]),
              step('ROLLBACK TO before_change'),step(read,seed),step(events,[]),
              step('SELECT id FROM sc_w FORCE INDEX (ig) WHERE g IN (14,20)',[]),step('COMMIT')]
    marker={'A ':'尾空格','A':'原值','a':'小写',None:'NULL'}[value]
    return matrix_item('write',(storage,collation,operation,value),f'唯一键 {operation} · {collation} · {storage} · {marker}',
        ['15.2-'+{'IGNORE':'INSERT-IGNORE','ODKU':'INSERT-ON-DUPLICATE-KEY-UPDATE','REPLACE':'REPLACE'}[operation],
         '15.1-GENERATED-COLUMN','15.1-CREATE-TRIGGER','15.3-ROLLBACK-TO-SAVEPOINT'],
        'insert replace create-trigger savepoint',
        '唯一键种子为大写 A。'+('本格预期冲突。' if same else '本格预期新增。')+
        '核键字节、生成列索引、影响行数、重复键警告和触发器事件。回到保存点后再查表、索引与日志。',
        steps,['DROP TABLE sc_w','DROP TABLE sc_trace'])


def nulls(semi, material, index, kind):
    right = {'empty':[], 'null':[None], 'values':[2,2,4],'mixed':[2,2,4,None]}[kind]
    source = [None,1,2,4]
    # In SQL the disjunction over an empty input is false, even for NULL.
    def truth(x):
        if not right:
            return 0
        if x is not None and x in right:
            return 1
        return None if x is None or None in right else 0
    expected = [[i,truth(x),None if truth(x) is None else 1-truth(x),
                 int(truth(x)==1),int(truth(x)!=1),int(x in right)] for i,x in enumerate(source,1)]
    predicates = ['l.v IN (SELECT v FROM sc_r)','l.v NOT IN (SELECT v FROM sc_r)',
                  'EXISTS (SELECT 1 FROM sc_r r WHERE r.v=l.v)','NOT EXISTS (SELECT 1 FROM sc_r r WHERE r.v=l.v)',
                  'EXISTS (SELECT 1 FROM sc_r r WHERE r.v <=> l.v)']
    steps=[step(f"SET SESSION optimizer_switch='semijoin={semi},materialization={material}'"),
           step('CREATE TABLE sc_l(id INT PRIMARY KEY,v INT) ENGINE=InnoDB'),
           step(f'CREATE TABLE sc_r(v INT, KEY iv(v) {index}) ENGINE=InnoDB'),
           step('INSERT INTO sc_l VALUES (1,NULL),(2,1),(3,2),(4,4)')]
    if right:
        steps.append(step('INSERT INTO sc_r VALUES '+','.join('(NULL)' if x is None else f'({x})' for x in right)))
    steps.append(step('SELECT id,'+', '.join(predicates)+' FROM sc_l l ORDER BY id',expected))
    for col,pred in enumerate(predicates,1):
        steps.append(step('SELECT id FROM sc_l l WHERE '+pred+' ORDER BY id',[[r[0]] for r in expected if r[col]==1]))
    return matrix_item('null',(semi,material,index,kind),
        f'空值与反连接 · {kind} · 半连接 {semi} · 物化 {material} · {index}',
        ['15.2-IN-SUBQUERY','15.2-EXISTS-SUBQUERY','15.2-SELECT-WHERE'],'subqueries exists-and-not-exists-subqueries',
        '外值为 NULL、1、2、4。比较 IN、NOT IN、EXISTS、NOT EXISTS、空安全相等的 EXISTS，分别核三值投影及保留主键。仅改变可选策略，不断言执行计划。',
        steps,['DROP TABLE sc_r','DROP TABLE sc_l'])


def trigger(kind,storage,event):
    numeric = kind=='TINYINT'
    def val(v):
        return int(v) if numeric else v.ljust(8,'0') if kind=='BINARY(4)' else v
    def show(col):
        return col if numeric else 'HEX('+col+')'
    a,b,c = ('5','6','1') if numeric else ('41','4344','51525354')
    first,second,third = (a,b,c) if numeric else tuple("X'"+v+"'" for v in (a,b,c))
    read=f"SELECT {show('b')},{show('g')} FROM sc_g"
    steps=[step(f'CREATE TABLE sc_g(id INT PRIMARY KEY,b {kind},g {kind} AS (b) {storage}) ENGINE=InnoDB'),
           step('SET @x=NULL,@y=NULL')]
    if event=='read':
        steps += [step("CREATE TRIGGER sc_b BEFORE INSERT ON sc_g FOR EACH ROW SET @x="+show('NEW.g')),
                  step("CREATE TRIGGER sc_a AFTER INSERT ON sc_g FOR EACH ROW SET @y="+show('NEW.g'))]
    if event=='assign':
        steps += [step(f'CREATE TRIGGER sc_bad AFTER INSERT ON sc_g FOR EACH ROW SET NEW.b={third}',error=1362),
                  step(f'CREATE TRIGGER sc_b BEFORE INSERT ON sc_g FOR EACH ROW BEGIN SET NEW.g={third}; SET @x='+show('NEW.g')+'; END')]
    steps.append(step('INSERT INTO sc_g(id,b) VALUES(1,'+first+')'))
    steps.append(step(read,[[val(a),val(a)]]))
    if event=='read':
        steps.append(step('SELECT @x,@y',[[val(a),val(a)]]))
    elif event=='assign':
        steps.append(step('SELECT @x',[[val(c)]]))
    elif event=='update':
        steps.extend([step('CREATE TRIGGER sc_u BEFORE UPDATE ON sc_g FOR EACH ROW BEGIN SET @x='+show('OLD.g')+'; SET @y='+show('NEW.g')+'; END'),
                      step('UPDATE sc_g SET b='+second+' WHERE id=1'),
                      step('SELECT @x,@y',[[val(a),val(b)]]),step(read,[[val(b),val(b)]])])
    else:
        steps += [step('CREATE TRIGGER sc_d BEFORE DELETE ON sc_g FOR EACH ROW SET @x='+show('OLD.g')),
                  step('START TRANSACTION'),step('DELETE FROM sc_g WHERE id=1'),step('SELECT @x',[[val(a)]]),
                  step(read,[]),step('ROLLBACK'),step(read,[[val(a),val(a)]])]
    return matrix_item('trigger',(kind,storage,event),f'生成列触发器 · {event} · {kind} · {storage}',
           ['15.1-CREATE-TRIGGER','15.1-GENERATED-COLUMN','13-'+kind.split('(')[0]],
           'create-trigger create-table-generated-columns',
           {'read':'对照 BEFORE 与 AFTER INSERT 读取的 NEW.g 和最终列值。',
            'assign':'先核 AFTER 写 NEW.b 被拒，再区分 BEFORE 内临时赋值与生成列最终计算值。',
            'update':'同一触发器记录 OLD.g 与 NEW.g，另核基列更新后的实际值。',
            'delete':'删除时记录 OLD.g，核空表和回滚恢复。'}[event]+'这是固定构建的历史分歧对照，不外推到其他版本。',
           steps,['DROP TABLE sc_g'])


def snapshot(level,change,end):
    original=[[1,10],[2,20]]
    sql,changed={'insert':('INSERT INTO sc_snap VALUES (3,30)',original+[[3,30]]),
                 'update':('UPDATE sc_snap SET v=99 WHERE id=2',[[1,10],[2,99]]),
                 'delete':('DELETE FROM sc_snap WHERE id=2',[[1,10]])}[change]
    actual=changed if end=='commit' else original
    visible=original if level=='REPEATABLE READ' else actual
    read='SELECT id,v FROM sc_snap WHERE id>=1 ORDER BY id'
    steps=[step('CREATE TABLE sc_snap(id INT PRIMARY KEY,v INT) ENGINE=InnoDB'),
           step('INSERT INTO sc_snap VALUES (1,10),(2,20)'),step('SET TRANSACTION ISOLATION LEVEL '+level),
           step('START TRANSACTION'),step(read,original),dict(step('START TRANSACTION'),conn='B'),
           dict(step(sql),conn='B',expect_affected=1),dict(step(read,changed),conn='B'),
           dict(step(end.upper()),conn='B'),step(read,visible),step(read+' FOR UPDATE',actual),
           step(read,visible),step('COMMIT'),step(read,actual)]
    for s in steps:
        s.setdefault('conn','A')
    c=matrix_item('snapshot',(level,change,end),f'快照及当前读 · {level} · {change} · {end}',
        ['15.3-SET-TRANSACTION','15.2-SELECT-LOCKING-READ','15.3-'+end.upper(),'15.2-'+change.upper()],
        'set-transaction commit select','A 先建立快照，B 独立写入。B 结束后对照 A 普通读、锁定读、再次普通读和提交后的可见行。',
        steps,['DROP TABLE sc_snap'])
    c['conditions']='两个独立会话在同一空测试库按步骤执行。InnoDB、自动提交，异常先回滚两侧。'
    return c


def cases():
    return [make(*args) for name,make in [('trigger',trigger),('snapshot',snapshot),('write',write),('null',nulls)]
            for args in product(*AXES[name].values())]
