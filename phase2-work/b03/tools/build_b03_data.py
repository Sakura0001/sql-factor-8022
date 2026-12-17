"""Build B03 X03/X04/X05/X07-X16 records/facts/criteria from double 8.0.22 runs; preserve B02R2."""
import json, copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; CAND=ROOT/'phase2-work/candidate-b03/sprint8022'; BASE=ROOT/'phase2-work/candidate-b02r2/sprint8022'
P=CAND/'phase2'; BUILD='e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c'; TARGET='8.0.22'
SHARED=['setup.db','setup.use','setup.names','setup.sqlmode']
CARDS=['X03','X04','X05','X07','X08','X09','X10','X11','X12','X13','X14','X15','X16']
DEPS={'X03':['F-SUBSTRING'],'X04':['X03'],'X05':['X03'],'X07':['C00'],'X08':['F-COUNT'],'X09':['F-ROW_NUMBER','F-RANK','F-SUM'],'X10':['S02'],'X11':['S02'],'X12':['X03'],'X13':['S02'],'X14':['S02'],'X15':['F-JSON_EXTRACT'],'X16':['F-DATE_ADD','F-ROUND']}
R6={'X03':['15.1-GENERATED-COLUMN','15.2-INSERT','15.2-UPDATE'],'X04':['15.1-CREATE-TRIGGER','15.1-GENERATED-COLUMN'],'X05':['15.1-CREATE-INDEX','15.1-GENERATED-COLUMN','15.2-SELECT-WHERE'],'X07':['13-VARCHAR','15.1-CREATE-INDEX','15.2-SELECT-GROUP-BY'],'X08':['13-VARBINARY','15.2-SELECT-GROUP-BY','15.2-SELECT'],'X09':['15.2-SELECT-WINDOW','15.2-SELECT-ORDER-BY-LIMIT'],'X10':['15.2-IN-SUBQUERY','15.2-EXISTS-SUBQUERY','15.2-SELECT-WHERE'],'X11':['15.2-INSERT-ON-DUPLICATE-KEY-UPDATE','15.2-REPLACE','15.1-CREATE-TRIGGER'],'X12':['15.1-FOREIGN-KEY','15.1-GENERATED-COLUMN','15.2-UPDATE'],'X13':['15.1-ALTER-TABLE','15.1-CREATE-TEMPORARY-TABLE','15.3-ROLLBACK','15.3-COMMIT'],'X14':['15.5-PREPARE','15.5-EXECUTE','15.5-DEALLOCATE-PREPARE'],'X15':['13-JSON','15.1-GENERATED-COLUMN','15.2-SELECT'],'X16':['13-DATE','13-DECIMAL','15.2-UPDATE']}
def read(p): return json.loads(Path(p).read_text())
def lines(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def wr_json(p,o): Path(p).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def wr_lines(p,rows): Path(p).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows))
# specs/runs
SPECS={'g1':'phase2/evidence/specs/p2-b03-group1.json','g2':'phase2/evidence/specs/p2-b03-group2.json','g3':'phase2/evidence/specs/p2-b03-group3.json','x07':'phase2/evidence/specs/p2-b02-c00.json'}
SPEC={k:read(CAND/v) for k,v in SPECS.items()}
RUNS={}
for stem,key in [('p2-b03-group1','g1'),('p2-b03-group2','g2'),('p2-b03-group3','g3'),('p2-b02-c00','x07')]:
 for side in 'ab':
  rel=f'phase2/evidence/runs/{stem}-{side}.json'; d=read(CAND/rel); RUNS[f'{key}-{side}']={'path':rel,'run':d,'labels':{s['label']:s['seq'] for s in d['steps']}}
WARN={('g1','setup.sqlmode'):([['Warning',3135]],1),('g2','setup.sqlmode'):([['Warning',3135]],1),('g3','setup.sqlmode'):([['Warning',3135]],1),('x07','setup.sqlmode'):([['Warning',3135]],1)}
def expected(key,labels):
 out={}
 for lab in labels:
  st=next(x for x in SPEC[key]['steps'] if x['label']==lab)
  e={'sql':st['sql'],'errno':st.get('expect_errno',0)}
  if 'expect_rows' in st: e['rows']=st['expect_rows']
  if (key,lab) in WARN:
   w,c=WARN[(key,lab)]; e['warnings']=w; e['warning_count']=c
  out[lab]=e
 return out
# fact definitions: card -> list of (slug, labels, statement, specific_conditions, gap)
F={
'X03':[
 ('definition-insert',['x03.ddl','x03.seed','x03.read_insert','x03.direct'],"普通列 o、VIRTUAL gv、STORED gs 及直接 SUBSTRING(o,1,3) 在插入后均得 'abc'：建表/插入/读回分步；DDL 后读回 gv=gs=o='abc'，直接 SUBSTRING('abcdef',1,3)='abc'。",{'table':'t_x03(id,a,o,gv VIRTUAL,gs STORED)','rows':'1 行'},'未测其他表达式、类型与索引；更新阶段见 X03.update。'),
 ('update',['x03.ddl','x03.seed','x03.update','x03.read_update'],"把源列 a/o 由 'abcdef' 改为 'xyz123' 后读回：gv=gs='xyz'、o='xyz123'、a='xyz123'、SUBSTRING(o,1,3)='xyz'；VIRTUAL 与 STORED 随源列更新。",{'table':'t_x03(id,a,o,gv VIRTUAL,gs STORED)','rows':'更新后 1 行'},'未测删除/多行/表达式变更。')],
'X04':[
 ('before-new-b',['x04.ddl','x04.trg_bi','x04.trg_ai','x04.insert','x04.read'],"BEFORE INSERT 触发器读 NEW.b：插入 b=5 后 @bi_b=5、落表 g=10；AFTER INSERT 读 NEW.b/NEW.g 为 5/10；基列对照成立。",{'table':'t_x04(id,b,g STORED AS b*2)','trigger':'tr_x04_bi(BEFORE INSERT, NEW.b); tr_x04_ai(AFTER INSERT, NEW.b/NEW.g)'},'历史 NEW.g 冲突见 conflict_notes，不并入本事实。'),
 ('after-new-g',['x04.ddl','x04.trg_bi','x04.trg_ai','x04.insert','x04.read'],"AFTER INSERT 触发器读 NEW.g：插入 b=5 后 @ai_g=10、@ai_b=5、落表 g=10；BEFORE 基列 @bi_b=5 作对照。",{'table':'t_x04(id,b,g STORED AS b*2)','trigger':'tr_x04_ai(AFTER INSERT, NEW.g)'},'BEFORE 读 NEW.g 历史冲突未升级，仅见 conflict_notes。')],
'X05':[
 ('baseline-query',['x05.ddl','x05.seed','x05.q_gv','x05.q_gs','x05.q_expr'],"有 VIRTUAL/STORED 生成列及二级索引 i_gv/i_gs 时，gv=4、gs=4、等价表达式 b*2=4 均命中 id=2；定义/种子/三种谓词分步。",{'table':'t_x05(id,b,gv VIRTUAL,gs STORED, KEY i_gv(gv), KEY i_gs(gs))','rows':'(1,1),(2,2),(3,3)'},'执行计划仅作观察（x05.explain），不作为命中判据；未测更多表达式改写。'),
 ('update-read',['x05.ddl','x05.seed','x05.q_gv','x05.update','x05.after'],"把 id=2 的 b 由 2 改为 5 后读回 gv=gs=10；索引列随生成列更新；原谓词/新谓词命中由更新后值决定。",{'table':'t_x05(id,b,gv VIRTUAL,gs STORED, KEY i_gv(gv), KEY i_gs(gs))','rows':'更新后 3 行'},'未记录 EXPLAIN 变化；未测无索引对照的执行计划。')],
'X12':[
 ('ordinary-restrict',['x12.p1_ddl','x12.c1_ddl','x12.p1_seed','x12.c1_seed','x12.c1_del','x12.c1_upd','x12.c1_rows'],"普通子列 pid 外键到父 p1(id)，ON DELETE/UPDATE RESTRICT：删除父 id=1 报 1451、更新父 id 报 1451；父/子仍各 1 行。",{'tables':'p1(id PK); c1(id PK, pid FK p1(id) RESTRICT/RESTRICT)','rows':'p1 1 行、c1 1 行'},'未测 CASCADE/SET NULL 普通列。'),
 ('stored-parent-cascade',['x12.p2_ddl','x12.c2_ddl','x12.p2_seed','x12.c2_seed','x12.c2_rows_before','x12.c2_del','x12.c2_rows_after'],"父表 p2 的 STORED 生成列 g=id*2 带 UNIQUE，子 c2.g 外键引用 ON DELETE/UPDATE CASCADE；删除父 id=1 级联删除子 g=2，父/子由 1/1 变 0/0。",{'tables':'p2(id PK, g STORED UNIQUE); c2(id PK, g FK p2(g) CASCADE/CASCADE)','rows':'删除前 1/1，删除后 0/0'},'未测更新父键级联。'),
 ('stored-child-fk',['x12.p3_ddl','x12.c3_ddl','x12.p3_seed','x12.c3_seed','x12.c3_rows'],"子表 c3 的 STORED 生成列 gp=pid 可建普通外键到 p3(id) 并写入：p3 1 行、c3 1 行且 gp=1。",{'tables':'p3(id PK); c3(id PK, pid, gp STORED FK p3(id))','rows':'1/1'},'未测更新/删除动作。'),
 ('virtual-fk-rejected',['x12.p3_ddl','x12.c4_ddl'],"子表 c4 的 VIRTUAL 生成列 gv=pid 建外键到 p3(id) 被拒绝，errno 3733；不沿用为成功前置。",{'tables':'p3(id PK); c4(id PK, pid, gv VIRTUAL FK p3(id))'},'未测其他虚拟生成列外键位置。')],
'X15':[
 ('missing-jsonnull',['x15.ddl','x15.seed','x15.read'],"JSON 生成列与投影：行 2 JSON null（a/b 均 null）投影与 gv/gs 均 IS NULL=0、JSON_TYPE='NULL'；行 3 缺 a、b='y' 则 a/gv IS NULL=1、JSON_TYPE NULL，b/gs 正常 STRING。",{'table':'t_x15(id,j JSON,gv JSON VIRTUAL,gs JSON STORED)','rows':'5 行'},'仅测简单路径 $.a/$.b；未测数组/通配符/非法路径。'),
 ('string-numeric',['x15.ddl','x15.seed','x15.read'],"行 1 a=1（INTEGER）b='x'（STRING），投影与 gv/gs 类型一致且 IS NULL=0；行 4 a='z'（STRING）、缺 b 则 gs IS NULL=1、JSON_TYPE NULL。",{'table':'t_x15(id,j JSON,gv JSON VIRTUAL,gs JSON STORED)','rows':'5 行'},'未测 JSON 对象/数组/嵌套路径。'),
 ('sql-null',['x15.ddl','x15.seed','x15.read'],"行 5 j=NULL（SQL NULL）：$.a/$.b 投影与 gv/gs 均 IS NULL=1、JSON_TYPE NULL；与行 2 JSON null 区分。",{'table':'t_x15(id,j JSON,gv JSON VIRTUAL,gs JSON STORED)','rows':'5 行'},'未测其他 SQL NULL 生成列表达式。')],
'X07':[
 ('compare',['gen.ddl','gen.seed','gen.compare','bin4.ddl','bin4.seed','bin4.compare','ai.ddl','ai.seed','ai.compare'],"同字符集 utf8mb4 三规则比较：utf8mb4_general_ci 与 utf8mb4_0900_ai_ci 将 A/a 视为相等但 PAD/NO PAD 使 A 与 A  不同；utf8mb4_bin 区分 a 但 PAD SPACE 使 A/A  相等。",{'collations':'utf8mb4_general_ci, utf8mb4_bin, utf8mb4_0900_ai_ci','seed':"('A'),('a'),('A '),('A  '),('B')"},'仅测这三个 utf8mb4 规则；不外推其他规则。'),
 ('unique',['gen.unique.ddl','gen.unique.i1','gen.unique.i2','gen.unique.i3','bin4.unique.ddl','bin4.unique.i1','bin4.unique.i2','bin4.unique.i3','ai.unique.ddl','ai.unique.i1','ai.unique.i2','ai.unique.i3'],"唯一键：general_ci PAD+CI 下 a  与 A 均 1062；bin PAD+CS 下 a  成功、A 1062；0900_ai_ci NO PAD+CI 下 a  成功、A 1062（大小写冲突仍在）。",{'unique':'VARCHAR(20) UNIQUE 各规则','inserts':"'A','a ','A'"},'仅三规则、三写入；未测更多值。'),
 ('group',['gen.ddl','gen.seed','gen.group','bin4.ddl','bin4.seed','bin4.group','ai.ddl','ai.seed','ai.group'],"GROUP BY：general_ci 为 4/1；bin 为 3/1/1（A 与尾空格合并、a 单独、B 单独）；0900_ai_ci 为 2/1/1/1（A/a 合并、A  与 A   各自、B 单独）。",{'collations':'utf8mb4_general_ci, utf8mb4_bin, utf8mb4_0900_ai_ci','seed':"('A'),('a'),('A '),('A  '),('B')"},'仅三规则；未测重音与其他字符集。')],
'X08':[
 ('total-null',['x08.ddl','x08.seed','x08.total','x08.nulls'],"种子 6 行含 NULL/空串/尾零/重复：COUNT(*)=6、COUNT(b)=5、COUNT(DISTINCT b)=4、COUNT(v)=4、COUNT(DISTINCT v)=3；b NULL=1、v NULL=2（由 COUNT(*)-COUNT(列)）。",{'table':'t_x08(id,b VARBINARY(5),v VARCHAR(5))','seed':"X'4100'×2, NULL, X'', X'00', X'4120'"},'仅一张小表；未测多列 DISTINCT/HAVING。'),
 ('group',['x08.ddl','x08.seed','x08.group'],"按 b 分组：NULL 组 COUNT(*)=1/COUNT(b)=0；空串 1/1；X'00' 1/1；X'4100' 2/2；X'4120' 1/1；每组 DISTINCT b 为 0/1/1/1/1。",{'table':'t_x08(id,b VARBINARY(5),v VARCHAR(5))','seed':'6 行'},'未测更多分组/排序键。'),
 ('empty',['x08.empty_ddl','x08.empty'],"空表 t_x08e 的 COUNT(*)=0、COUNT(b)=0、COUNT(DISTINCT b)=0。",{'table':'t_x08e(id INT, b VARBINARY(5))'},'未测全 NULL 空表组合（由 total 覆盖）。')],
'X09':[
 ('baseline',['x09.ddl','x09.seed','x09.baseline'],"同种子分区 A/B：ROW_NUMBER 用 PARTITION BY grp ORDER BY val,id，RANK 用 PARTITION BY grp ORDER BY val；A val1 两行 RANK=1、ROW_NUMBER 1/2，val2 RANK=3；B NULL RANK=1、val2 两行 RANK=2、ROW_NUMBER 2/3。",{'table':'t_x09(id,grp,val)','seed':"A:1,1,2; B:NULL,2,2"},'未测降序/多列排序；无稳定键情形另见 invariant。'),
 ('invariant',['x09.ddl','x09.seed','x09.invariant'],"去掉稳定键、仅 ORDER BY val 时，ROW_NUMBER 并列分配不确定；不变量：A val1 两行 min=1,max=2；A val2 min=max=3；B NULL min=max=1；B val2 两行 min=2,max=3。",{'table':'t_x09(id,grp,val)','seed':'6 行'},'仅组内 min/max 不变量；未证具体并列分配。'),
 ('rows-range',['x09.ddl','x09.seed','x09.rows_range'],"累计 SUM 的 ROWS 与 RANGE：A 行 id1/id2 的 ROWS=1/2、RANGE 均为 2（同 peers），id3 为 4/4；B NULL 行均 NULL；B val2 两行 ROWS=2/4、RANGE 均 4。",{'table':'t_x09(id,grp,val)','window':'SUM(val) OVER (PARTITION BY grp ORDER BY val ROWS/RANGE UNBOUNDED PRECEDING TO CURRENT ROW)'},'仅此种子与默认窗口；未测其他帧/降序。')],
'X10':[
 ('projection',['x10.o_ddl','x10.i_ddl','x10.seed_o','x10.seed_i','x10.proj'],"外层/内层含 NULL：id1/2 的 IN=1/NOT IN=0/EXISTS=1/NOT EXISTS=0；id3 v=NULL 的 IN/NOT IN 为 NULL、EXISTS=0/NOT EXISTS=1；id4 v=3 无匹配且内层含 NULL，IN 与 NOT IN 均为 NULL、EXISTS=0/NOT EXISTS=1。",{'tables':'t_o(id,v): 1,2,NULL,3; t_i(v): 1,2,NULL'},'仅三值投影；WHERE 主键集见 where-sets。'),
 ('where-sets',['x10.o_ddl','x10.i_ddl','x10.seed_o','x10.seed_i','x10.in_ids','x10.notin_ids','x10.exists_ids','x10.notexists_ids'],"WHERE 主键集：IN→{1,2}；NOT IN→空集（内层 NULL 使无行通过）；EXISTS→{1,2}；NOT EXISTS→{3,4}。",{'tables':'t_o/t_i 含 NULL','where_sets':'IN 1,2; NOT IN ∅; EXISTS 1,2; NOT EXISTS 3,4'},'未测其他相关子查询写法。'),
 ('empty',['x10.o_ddl','x10.i_ddl','x10.seed_o','x10.seed_i','x10.ie_ddl','x10.empty_in','x10.empty_notin','x10.empty_exists','x10.empty_notexists'],"空内层 t_ie：IN→∅、EXISTS→∅；NOT IN 与 NOT EXISTS 均返回全部 {1,2,3,4}（含外层 NULL 行）。",{'tables':'t_o/t_i; t_ie 空表','empty_sets':'IN ∅; NOT IN 1,2,3,4; EXISTS ∅; NOT EXISTS 1,2,3,4'},'仅空集对照；未测内层投影含 NULL 的其它组合。')],
'X11':[
 ('pk-odku',['x11.ddl','x11.log_ddl','x11.trg_ai','x11.trg_au','x11.trg_ad','x11.seed','x11.log_clear','x11.pk_odku','x11.pk_read','x11.pk_log'],"主键冲突 ODKU：(1,'z','pk') 更新 id=1 为 z/pk；行集 (1,z,pk),(2,b,old2),(3,c,old3)；触发器日志一条 update（old 1/a/old1→new 1/z/pk）。",{'table':'t_x11(id PK,u UNIQUE,v); log_x11','trigger':'AFTER INSERT/UPDATE/DELETE 记录事件'},'仅本表/本 ODKU 写法；未测多行 ODKU。'),
 ('unique-odku',['x11.ddl','x11.log_ddl','x11.trg_ai','x11.trg_au','x11.trg_ad','x11.seed','x11.log_clear','x11.pk_odku','x11.log_clear2','x11.uq_odku','x11.uq_read','x11.uq_log'],"唯一键冲突 ODKU：(4,'b','uq') 命中 row2.u='b'，只更新 row2.v='uq'、id 保持 2；行集 (1,z,pk),(2,b,uq),(3,c,old3)；日志一条 update（2/b/old2→2/b/uq）。",{'table':'t_x11(id PK,u UNIQUE,v); log_x11','conflict':'u=b 唯一键'},'仅本表；未测固定冲突顺序。'),
 ('dual-odku',['x11.ddl','x11.log_ddl','x11.trg_ai','x11.trg_au','x11.trg_ad','x11.seed','x11.log_clear','x11.pk_odku','x11.log_clear2','x11.uq_odku','x11.log_clear3','x11.dual_odku','x11.dual_read','x11.dual_log'],"双冲突 ODKU：(1,'b','both') 同时命中 PK id=1 与 UNIQUE u='b'；本表只更新 row1，v 由 pk 变 both、u 保持 z，row2 不变；日志一条 update（1/z/pk→1/z/both）；只涉及一行更新。",{'table':'t_x11(id PK,u UNIQUE,v); log_x11','conflict':'PK id=1 + UNIQUE u=b','rows':'row1 updated, row2 unchanged'},'仅本 schema/本语句；不外推所有索引固定选择顺序。'),
 ('replace',['x11.ddl','x11.log_ddl','x11.trg_ai','x11.trg_au','x11.trg_ad','x11.seed','x11.log_clear','x11.pk_odku','x11.log_clear2','x11.uq_odku','x11.log_clear3','x11.dual_odku','x11.log_clear4','x11.replace','x11.replace_read','x11.replace_log'],"双冲突 REPLACE：(1,'b','rep') 删除 row1（PK）与 row2（UNIQUE u=b）两行，再插入 (1,b,rep)；最终 (1,b,rep),(3,c,old3)；日志 delete(1/z/both)、delete(2/b/uq)、insert(1/b/rep)。",{'table':'t_x11(id PK,u UNIQUE,v); log_x11','conflict':'PK id=1 + UNIQUE u=b','affected':'2 行删除 + 1 行插入'},'仅本 schema/本语句；未外推 REPLACE 对所有索引的固定顺序。')],
'X13':[
 ('baseline-rollback',['setup.use_c2','x13.ddl','x13.seed','x13.base_start','x13.base_upd','x13.base_c2','x13.base_rollback','x13.base_c2_after'],"无 DDL 对照：c1 事务内把 v 10→11，c2 读到 10；c1 ROLLBACK 后 c2 仍读 10。",{'connections':'c1 事务; c2 autocommit=true 读','autocommit':'c1/c2 初始 true，c1 显式 START TRANSACTION'},'仅 READ COMMITTED 默认隔离与单行更新；未测其他隔离级别。'),
 ('ordinary-ddl',['setup.use_c2','x13.ddl','x13.seed','x13.base_start','x13.base_upd','x13.base_rollback','x13.ord_start','x13.ord_upd','x13.ord_ddl','x13.ord_c2','x13.ord_rollback','x13.ord_c2_after'],"普通 DDL：c1 事务内 v 10→12 后 ALTER TABLE ADD COLUMN（隐式提交）；c2 读到 12 与新列 note=NULL；c1 ROLLBACK 后 c2 仍读 12/None。",{'connections':'c1 DDL; c2 读','ddl':'ALTER TABLE t_x13 ADD COLUMN note VARCHAR(5)'},'仅普通表 ALTER ADD COLUMN；未测 DROP/索引 DDL 等。'),
 ('temp-ddl',['setup.use_c2','x13.ddl','x13.seed','x13.base_start','x13.base_upd','x13.base_rollback','x13.ord_start','x13.ord_upd','x13.ord_ddl','x13.ord_rollback','x13.tmp_start','x13.tmp_upd','x13.tmp_ddl','x13.tmp_c2','x13.tmp_rollback','x13.tmp_c2_after','x13.tmp_c1_obj','x13.tmp_c1_cnt','x13.tmp_c2_obj','x13.tmp_drop'],"临时表 DDL：c1 事务内 v 12→13 后 CREATE TEMPORARY TABLE（不隐式提交）；c2 仍读 12；c1 ROLLBACK 后 c2 仍读 12；c1 能插入/读临时表 1 行，c2 查询临时表报 1146；DROP TEMPORARY 清理。",{'connections':'c1 事务+临时表; c2 读','ddl':'CREATE TEMPORARY TABLE tmp_x13(id INT)'},'仅单连接临时表；未测其他临时 DDL 或提交行为。')],
'X14':[
 ('null-text',['x14.prepare','x14.set_null','x14.exec_null','x14.set_text','x14.exec_text'],"SQL PREPARE 绑定 NULL：IS NULL=1、CAST/HEX 均 NULL；绑定文本 '12'：IS NULL=0、CAST='12'、HEX='3132'。",{'prepare':"s_x14: SELECT ? IS NULL, CAST(? AS CHAR), HEX(?)",'bindings':"NULL; '12'"},'仅 SQL 级 PREPARE；客户端原生协议绑定留白。'),
 ('numeric',['x14.prepare','x14.set_num','x14.exec_num'],"绑定数值 12：IS NULL=0、CAST='12'、HEX='C'（数值十六进制，非文本 3132）。",{'prepare':'s_x14','binding':'12'},'仅整数 12；未测 DECIMAL/浮点。'),
 ('binary-explicit',['x14.prepare','x14.set_bin','x14.exec_bin','x14.explicit'],"绑定二进制 X'41'：CAST='A'、HEX(?)= '0'（与显式 HEX(X'41')='41'/HEX(CAST('12' AS CHAR))='3132' 对照）；显式转换列给出 NULL/'12'/'12'/'A'/NULL/'3132'/'3132'/'41'。",{'prepare':'s_x14','binding':"X'41'",'explicit':'CAST/HEX 对照'},'仅 SQL 级；未测二进制参数的其他表达式。'),
 ('release',['x14.prepare','x14.dealloc','x14.exec_after'],"DEALLOCATE 后再次 EXECUTE 报 1243；释放后句柄不可用。",{'prepare':'s_x14','release':'DEALLOCATE PREPARE s_x14'},'未测重新 PREPARE 同名句柄。')],
'X16':[
 ('date-path',['x16.date_ddl','x16.date_func','x16.date_ins','x16.date_read','x16.date_upd','x16.date_read2'],"DATE_ADD 月末/小时：函数输出 2020-02-29/2020-02-01 00:30:00；写回 DATE/DATETIME 列后读回一致；再写 2021-01-31+1M 得 2021-02-28。",{'table':'t_x16_date(id,d DATE,dt DATETIME)','function':'DATE_ADD 月末/小时'},'仅此日期/单位；未测 TIME/时区/非法日期。'),
 ('round-path',['x16.num_ddl','x16.num_func','x16.num_ins','x16.num_read','x16.num_upd','x16.num_read2'],"ROUND 函数输出：ROUND(2.5) CAST='3'、ROUND(2.5e0) CAST='2'、ROUND(2.675e0,2) CAST='2.68'；写回 DECIMAL(10,2)/INT 后 3.00/2；再写 ROUND(2.675e0,2) 得 2.68；本组 action warnings/warning_count=0。",{'table':'t_x16_num(id,d DECIMAL(10,2),n INT)','function':'ROUND 半值/近似'},'仅本构建近似舍入；未测 FLOAT/D=±30/溢出与告警。')],
}
MANUAL={
 'X03':('https://dev.mysql.com/doc/refman/8.0/en/create-table-generated-columns.html','13.1.20.8 CREATE TABLE and Generated Columns'),
 'X04':('https://dev.mysql.com/doc/refman/8.0/en/triggers.html','25.3 Using Triggers'),
 'X05':('https://dev.mysql.com/doc/refman/8.0/en/create-index.html','13.1.27 CREATE INDEX Statement'),
 'X07':('https://dev.mysql.com/doc/refman/8.0/en/charset-collations.html','12.8 Character Set and Collation Support'),
 'X08':('https://dev.mysql.com/doc/refman/8.0/en/aggregate-functions.html','14.19.1 Aggregate Function Descriptions'),
 'X09':('https://dev.mysql.com/doc/refman/8.0/en/window-function-descriptions.html','14.20.1 Window Function Descriptions'),
 'X10':('https://dev.mysql.com/doc/refman/8.0/en/subqueries.html','15.2.15 Subqueries'),
 'X11':('https://dev.mysql.com/doc/refman/8.0/en/insert-on-duplicate.html','15.2.7.2 INSERT ... ON DUPLICATE KEY UPDATE Statement'),
 'X12':('https://dev.mysql.com/doc/refman/8.0/en/create-table-foreign-keys.html','13.1.20.5 FOREIGN KEY Constraints'),
 'X13':('https://dev.mysql.com/doc/refman/8.0/en/implicit-commit.html','15.3.3 Statements That Cause an Implicit Commit'),
 'X14':('https://dev.mysql.com/doc/refman/8.0/en/sql-prepared-statements.html','15.5 Prepared Statements'),
 'X15':('https://dev.mysql.com/doc/refman/8.0/en/json.html','11.5 The JSON Data Type'),
 'X16':('https://dev.mysql.com/doc/refman/8.0/en/date-and-time-functions.html','14.7 Date and Time Functions'),
}
SUMMARY={
 'X03':'生成列 VIRTUAL/STORED 与普通列/直接 SUBSTRING 的定义、插入和更新后读回。',
 'X04':'BEFORE 读 NEW.b 与 AFTER 读 NEW.g 的触发读回；NEW.g 历史冲突单列未升级。',
 'X05':'生成列 VIRTUAL/STORED 索引与等价表达式谓词命中、更新读回；计划仅观察。',
 'X07':'同字符集 utf8mb4 三规则比较/唯一/分组对照；不外推其他规则。',
 'X08':'空表/全 NULL/空串/尾零/重复的 COUNT/DISTINCT/分组。',
 'X09':'并列/NULL/分区下 ROW_NUMBER/RANK 与 ROWS/RANGE 累计 SUM。',
 'X10':'内外 NULL 与空集的 IN/NOT IN/EXISTS 投影三值与 WHERE 主键集。',
 'X11':'PK、UNIQUE、双冲突下 ODKU/REPLACE 的行、目标与触发器日志。',
 'X12':'普通列/存储生成列/虚拟生成列的父子外键、RESTRICT/CASCADE 与 3733 拒绝。',
 'X13':'无 DDL、普通 DDL、临时表 DDL 下的事务可见性与对象生命周期。',
 'X14':'SQL PREPARE 绑定 NULL/文本/数值/二进制与显式转换、释放。',
 'X15':'JSON 缺失路径、JSON null、字符串/数值、SQL NULL 的投影与生成列。',
 'X16':'DATE_ADD 月末与 ROUND 半值的函数输出、写回列转换与诊断。',
}
CONFLICT={
 'X04':["历史冲突：clm.O-trigger-read-new-gen.new-g-allowed（8.0.22，BEFORE INSERT 读 NEW.g 的建触发器/插入成功，与基列 NEW.b 对照）；本轮 x04c.* 新跑 create/insert/read 作为单列观察，未升级为行为结论。历史冲突与基列对照分开；G2 Q06 只按 X04 事实与冲突记录回答。"],
 'X05':["执行计划 x05.explain 仅作为观察，不用于证明索引命中；命中行集合由 q_gv/q_gs/q_expr 的 SELECT 结果判定。"],
}
OBS_NOTES={
 'X11':["双冲突顺序仅对本表/本语句记录：PK id=1 与 UNIQUE u=b 同时匹配时 ODKU 只更新 row1，REPLACE 删除 row1/row2 后插入；不外推所有索引固定顺序。"],
 'X13':["c2 在两条连接均 autocommit=true 的默认隔离下读取；c1 显式 START TRANSACTION；普通 DDL 隐式提交、临时表 DDL 不隐式提交；temp 表生命周期限 c1。"],
 'X14':["SQL 级 PREPARE 与客户端原生协议绑定分开；原生协议绑定留白。"],
}
# load base
base_recs=lines(BASE/'phase2/records.jsonl'); bind=read(BASE/'phase2/fact-bindings.json')
recs=base_recs; new_recs=[]; new_facts={}; new_rf={}; crit={'g1':{},'g2':{},'g3':{},'x07':{}}
for card in CARDS:
 rid='P2-'+card; facts=[]; fids=[]
 key='x07' if card=='X07' else ('g1' if card in ('X03','X04','X05','X12','X15') else ('g2' if card in ('X08','X09','X10') else 'g3'))
 for slug,labels,stmt,specific,gap in F[card]:
  fid=f'{rid}.{slug}'; all_labels=(SHARED+labels) if card!='X13' else (SHARED+labels)
  # shared setup already includes setup.db/use/names/sqlmode; X13 adds setup.use_c2 in labels
  if card=='X13': all_labels=SHARED+['setup.use_c2']+[l for l in labels if l!='setup.use_c2']
  cond={'target':TARGET,'session':'SET NAMES utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','shared_steps':SHARED+(['setup.use_c2'] if card=='X13' else [])}
  cond.update(specific)
  ev=[]
  for side in 'ab':
   rk=key+'-'+side; run=RUNS[rk]; seqs=[run['labels'][l] for l in all_labels]
   ev.append({'source':'p2_run','path':run['path'],'spec':SPECS[key],'run_id':run['run']['run_id'],'step_labels':all_labels,'seqs':seqs,'criteria_path':f'phase2/evidence/specs/p2-b03-{key}-criteria.json','criteria_case':fid,'role':'run-'+side})
  facts.append({'fact_id':fid,'statement':stmt,'conditions':cond,'citation':'behavior','evidence':ev,'citable':True,'gaps':gap}); fids.append(fid)
  new_facts[fid]={'record_id':rid,'citation':'behavior','statement':stmt,'conditions':cond,'evidence':ev}
  crit[key][fid]={'steps':expected(key,all_labels),'conditions':cond}
 runkey=key
 rec={'schema':'p2-b03-record/1','id':rid,'kind':'scenario','name':card,'aliases':[card]+fids,'category':'场景','target':TARGET,'build':BUILD,'citation':'behavior','status':'verified','citable':True,
      'manual':{'url':MANUAL[card][0],'section':MANUAL[card][1],'version':'8.0.22','note':'官方语法/版本核对；8.0.22 行为以双跑实测为准。'},
      'syntax':card,'objects':[],'inputs':[],'task_ids':[card],'related_task_ids':DEPS[card],'factor_ids':[],'factor_type_scope':[],'r6_entry_ids':R6[card],'r6_branch_ids':[],'deep_claim_ids':[],'deep_factor_ids':[],'deep_claim_packages':[],'related_deep_claim_ids':[],'related_deep_factor_ids':[],
      'summary':SUMMARY[card],'gaps':[g for _,_,_,_,g in F[card]],'links':{},'facts':facts,
      'sources':{'runs':sorted({e['path'] for f in facts for e in f['evidence']}),'specs':[SPECS[key]],'criteria':[f'phase2/evidence/specs/p2-b03-{key}-criteria.json'],'r6_work':[f'sprint8022/work/{x}.json' for x in R6[card]]}}
 if card in CONFLICT: rec['conflict_notes']=CONFLICT[card]
 if card in OBS_NOTES: rec['observations']=OBS_NOTES[card]
 new_recs.append(rec); new_rf[rid]=fids
recs=base_recs+new_recs
for r in recs: r['schema']='p2-b03-record/1'
wr_lines(P/'records.jsonl',recs)
bind=dict(bind); bind['authored_from']='A03/B01/B02R2 records preserved; B03 new 13 scenario cards X03/X04/X05/X07-X16 from three new 8.0.22 double-run specs and reused C00 runs; G2 acceptance card separate.'
bind['facts']={**bind['facts'],**new_facts}; bind['record_facts']={**bind['record_facts'],**new_rf}
wr_json(P/'fact-bindings.json',bind)
for key,stem in [('g1','group1'),('g2','group2'),('g3','group3'),('x07','x07')]:
 data={'target':TARGET,'build':BUILD,'spec':SPECS[key],'note':'B03 independent criteria: shared setup + scenario baseline/change/readback steps; expected SQL/errno/rows/warnings from frozen spec; conditions compared to fact binding.','cases':crit[key]}
 wr_json(P/f'evidence/specs/p2-b03-{key}-criteria.json',data)
for key,stem in [('g1','group1'),('g2','group2'),('g3','group3'),('x07','x07')]:
 data={'target':TARGET,'build':BUILD,'spec':SPECS[key],'note':'B03 independent criteria: shared setup + scenario baseline/change/readback steps; expected SQL/errno/rows/warnings from frozen spec and known diagnostic; conditions compared to fact binding.','cases':crit[key]}
 wr_json(P/f'evidence/specs/p2-b03-{key}-criteria.json',data)
print(json.dumps({'records':len(recs),'x_records':len(new_recs),'facts':len(bind['facts']),'x_facts':len(new_facts),'criteria':{k:len(v) for k,v in crit.items()}},ensure_ascii=False))
