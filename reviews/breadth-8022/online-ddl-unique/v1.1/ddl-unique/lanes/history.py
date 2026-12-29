"""v1.1. Generate ordered instructions only. No driver or server dependency."""
import json
from itertools import product
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]/'source/history'
REF = {r['case_id']:r for r in map(json.loads,(SRC/'cases.jsonl').read_text(encoding='utf8').splitlines())}
ONLINE = ', ALGORITHM=INPLACE, LOCK=NONE'
FORCE = 'ALTER TABLE t FORCE'+ONLINE
ADD = 'ALTER TABLE t ADD UNIQUE KEY ub(b)'+ONLINE
BASE = ['CREATE TABLE t(id INT PRIMARY KEY,a INT UNIQUE,b INT) ENGINE=InnoDB',
        'INSERT INTO t VALUES(1,10,100),(2,20,200)']
DUP = 'INSERT INTO t VALUES(3,30,100)'
FIX = 'UPDATE t SET b=300 WHERE id=3'
NET = '若承诺最终态判重，修正生效后应发布。记录提前拦截、等待或有界失败的契约分支。'
BAD = '若重复已提交且仍存在，禁止发布有效新键、丢行或无限等待。按 I/F/W/E 验失败方和期限。'
CLEAN = '保留全部已提交行，要求受支持的 DDL 成功，不能把业务端拒绝传给 A。'
MVI = '15.1-CREATE-INDEX#O6 15.1-CREATE-INDEX#B3'
GEN = '15.1-GENERATED-COLUMN#O3 15.1-GENERATED-COLUMN#B5'
ALT = '15.1-ALTER-TABLE#O5'
SHAPE = dict(solo='成员单键',first='租户在前',last='成员在前')
MOP = dict(collision='跨行部分重叠',repeat='行内重复元素',append='追加已占用元素',move='释放后移交',
           reuse='删除后复用',ignore='IGNORE 混合写',other='跨租户重叠',remove='清空数组')
END = dict(commit='提交',abort='整笔撤销',savepoint='撤销至保存点')
MODE = dict(force='强制重建',secondary='另建普通键')
DOC = "j->'$.a'"
COMMON = ['SHOW CREATE TABLE t','SHOW INDEX FROM t','SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id']
def SQL(s):
    return s['sql']

def steps(ref):
    return REF[ref]['steps']

def line(s):
    text=s['sql']
    if s['expect_errno']:
        text+=' 〔参考错误 '+str(s['expect_errno'])+'，保留诊断〕'
    if 'expect_warning_codes' in s:
        text+=' 〔成功，立即 SHOW WARNINGS 核 '+str(s['expect_warning_codes'])+'〕'
    if 'expect_rows' in s:
        text+=' 〔应得 '+json.dumps(s['expect_rows'],ensure_ascii=False)+'〕'
    return text

def pair(index, *preds):
    out=[]
    for pred in preds:
        for idx in ('PRIMARY',index):
            q=f'SELECT id FROM t FORCE INDEX({idx}) WHERE {pred} ORDER BY id'
            out += ['EXPLAIN '+q,q]
    return out

def member(nums, tenant=None):
    prefix='' if tenant is None else f'tenant={tenant} AND '
    return pair('um',*(f"{prefix}{n} MEMBER OF ({DOC})" for n in nums))

def mcheck(shape,nums=(1,2,3,4,5,6),other=False):
    sql=["SELECT t.id,t.tenant,x.pos,x.v FROM t FORCE INDEX(PRIMARY) JOIN JSON_TABLE(t.j,'$.a[*]' COLUMNS(pos FOR ORDINALITY,v INT PATH '$')) AS x ON TRUE ORDER BY t.id,x.pos"]
    sql+=member(nums,None if shape=='solo' else 7)
    if other and shape!='solo':
        sql+=member((2,3),8)
    return sql

def job(family, axes, title, lane, phase, req, us, cards, factors, setup, ddl, actions,
        expect, check, ref='', p0=False, retry='', cleanup='DROP TABLE t', raw=''):
    parts=axes.split()
    key='-'.join([family]+parts)
    algorithm=''
    if 'ALGORITHM=INPLACE' in ddl:
        algorithm=' 15.1-CREATE-INDEX#O14 15.1-CREATE-INDEX#O15' if ddl.startswith('CREATE') else ' 15.1-ALTER-TABLE#O7 15.1-ALTER-TABLE#O8'
    if 'ALGORITHM=COPY' in ddl or family=='HP':
        algorithm=' 15.1-CREATE-INDEX#O14' if ddl.startswith('CREATE') else ' 15.1-ALTER-TABLE#O7'
        if key=='HP-inplace': algorithm+=' 15.1-ALTER-TABLE#O8'
    original=' '.join(dict.fromkeys((factors+algorithm).split()))
    assert all(r in REF for r in ref.split()), ref
    assert setup and ddl and actions and check and expect
    plan=dict(任务=key,组=lane,级别='P0' if p0 else 'P1',族=family,取值=axes,阶段=phase,场景=us,
              标题=title,需求=req,因子卡=cards,原始选项或分支=original,原始条目=raw,参考例=ref,
              独立初态='; '.join(setup),会话A=ddl,
              调度=' ｜ '.join(f'{i}. {a}' for i,a in enumerate(actions,1)),
              终态与判据=expect,新会话核对='; '.join(COMMON+check),
              失败与重试=retry or '核旧定义、提交账和旧键有效性。排除非数据原因后在原状态同名重试一次，保留第一次结论。',
              清理=cleanup,目标状态='未执行')
    return plan

def mvi():
    for ref,example in REF.items():
        s=example['steps']
        if ref.startswith('build-'):
            _,shape,api,mode,state=ref.split('-')
            expected=s[3]['expect_errno']
            title='新增多值唯一键 · '+SHAPE[shape]+' · '+api+' / '+mode+' · '+dict(
                overlap='存量重复',cross='跨租户',repeated='行内重复',empty='空数组',missing='路径缺失',sqlnull='SQL NULL')[state]
            why={0:'发布后原三行逐值不变。',1062:'仅因存量重复建键失败，原三行不变。',
                 1846:'显式在线组合被拒，三行不变。不能将算法拒绝当成数据冲突。'}[expected]
            actions=['A 同步执行，8.0.22 参考返回 '+str(expected)+'。立即保存诊断和原定义对比。若分支不同按 HISTORY.md 分流。']
            actions+=['A '+line(x) for x in s[4:]]
            yield job('HB',ref[6:].replace('-',' '),title,'A','CONTROL','REQ04 REQ05',
                      'U14 U20 U29 U32' if state in ('sqlnull','empty','missing') else 'U14 U20 U32',
                      'M01 M04',MVI+(' '+ALT if api=='alter' else ' 15.1-CREATE-INDEX#O1'),
                      [SQL(x) for x in s[:3]],SQL(s[3]),actions,why+
                      ' 对照完成后 um 存在，1 仅归 id=1，id=4 不得写入。若按步骤清掉 3，最终只余 1、2。核成员重复时行重数仍为一。',
                      member((1,2,3)),ref,shape=='solo' and api=='alter' and (mode,state) in
                      [('default','overlap'),('online','empty'),('copy','empty')],
                      '按调度先查失败现场，再按记录执行清重及建键。默认建键是独立能力对照，原算法获支持时从相同干净初态再试原 DDL。')
        if ref.startswith('write-') and '-none-' not in ref:
            _,shape,mode,op,end=ref.split('-')
            split=next(i for i,x in enumerate(s) if x['conn']=='B')
            final=s[split]['expect_rows']
            owners={n:[i for i,t,a in final if n in json.loads(a)] for n in range(1,7)}
            factors=MVI+(' 15.1-ALTER-TABLE#O14' if mode=='force' else ' 15.1-ALTER-TABLE#B5')
            if op=='ignore': factors+=' 15.2-INSERT-IGNORE#O1'
            uses={'ignore':'U22','move':'U26 U27','reuse':'U27','other':'U28','remove':'U29','append':'U26'}.get(op,'U03')
            uses+=' '+dict(savepoint='U09',abort='U08',commit='U20')[end]
            actions=['B '+line(x) for x in s[3:split]]
            if op=='move':
                actions.insert(2,"B UPDATE t SET j=JSON_ARRAY_APPEND(j,'$.a',2) WHERE id=2 〔先核旧 um 拒绝 1062，原两行不变，确认事务仍有效〕")
            chk=mcheck(shape,other=op=='other')
            if mode=='secondary': chk+=pair('it','tenant=7','tenant=8')
            yield job('HW',ref[6:].replace('-',' '),'已有多值唯一键 · '+' / '.join(
                [SHAPE[shape],MODE[mode],MOP[op],END[end]]),'B','SCAN','REQ02 REQ05 REQ06',uses,
                'C06 M01 M02 M03',factors,[SQL(x) for x in s[:2]],SQL(s[2]),actions,
                CLEAN+' 按 id、tenant、数组核 '+str(final)+'。成员→全租户有序主键 '+str(owners)+
                '。复合键按上述行账再分租户核。空数组仍在基表，重复元素不重复返回主键。',chk,
                ref+' '+ref.replace('-'+mode+'-','-none-'),shape=='first' and
                (mode,op,end) in [('force','move','commit'),('secondary','collision','commit'),
                                 ('force','move','savepoint'),('secondary','remove','commit')])

def new_keys():
    for shape,api,action in product(SHAPE,['alter','create'],['fix','undo','keep','handoff']):
        ref=f'build-{shape}-{api}-online-overlap'
        s=steps(ref)
        q=SQL(s[2])
        fix="""UPDATE t SET j='{"a":[3,6]}' WHERE id=3"""
        act,final,us={
            'fix':(['B '+q,'C '+fix],NET+' 1=[1,2]、2=[4,5]、3=[3,6]。2 归 1，3 和 6 归 3。','U07 U12'),
            'undo':(['B START TRANSACTION','B '+q,'B ROLLBACK'],NET+' 仅 1=[1,2]、2=[4,5]。3 和 6 均空。','U08'),
            'keep':(['B '+q],BAD+' 1=[1,2]、2=[4,5]、3=[2,3]。2 有两个所有者。','U13 U43'),
            'handoff':(['B '+q,'C DELETE FROM t WHERE id=1'],NET+' 仅 2=[4,5]、3=[2,3]，成员 1 消失，2 归 3。','U11 U16')}[action]
        label=dict(fix='跨事务改键',undo='回滚',keep='持续重叠',handoff='删除旧主')[action]
        yield job('HN',f'{shape} {api} {action}','条件在线新增数组键 · '+SHAPE[shape]+' / '+api+' / '+label,
                  'A','SCAN','REQ03 REQ04 REQ05',us+' U32','M01 M04 C02',MVI+(' '+ALT if api=='alter' else ' 15.1-CREATE-INDEX#O1'),
                  list(map(SQL,s[:2])),SQL(s[3]),['O 先在独立轮确认该语法被接受且可并发写。仅 COPY 或 1846 均不能继续。']+act,
                  final+' 核对 tenant 均为 7。',mcheck(shape),ref,
                  retry='若 3 与 1 均已提交且仍重叠，在保留现场后执行 '+fix+'。核对无重复再原算法重试。')

def classics():
    for old,end in product(['plain','multi'],['commit','abort']):
        ref='write-solo-force-collision-commit'
        s=steps(ref)
        setup=[SQL(s[0]) if old=='multi' else SQL(steps('build-solo-alter-online-empty')[0]),SQL(s[1])]
        add="""INSERT INTO t VALUES(3,7,'{"a":[6]}')"""
        yield job('HC01',old+' '+end,'未占用主键与成员 · '+old+' / '+END[end],'D','SCAN','REQ01 REQ02',
                  'U02 U08' if end=='abort' else 'U02','C01'+(' M02' if old=='multi' else ''),
                  '15.1-ALTER-TABLE#O14'+(' '+MVI if old=='multi' else ''),setup,FORCE,
                  ["O 发起 A 前 SELECT id FROM t FORCE INDEX(PRIMARY) WHERE id=3 OR 6 MEMBER OF (j->'$.a') 〔空〕",
                   'O 异步发起 A，确认进入构建期','B START TRANSACTION','B '+add,'B '+('COMMIT' if end=='commit' else 'ROLLBACK')],
                  'A、B 均不应报重复，1、2 不变。'+('新增 3 且 6 仅归 3。' if end=='commit' else '无 3，6 无所有者。'),
                  member([6]) if old=='multi' else ["SELECT id FROM t WHERE 6 MEMBER OF (j->'$.a') ORDER BY id"],
                  ref if old=='multi' else '',end=='commit')
    for action in ['same','split','save','keep','old','clean','fixback','twice']:
        tx=['B START TRANSACTION','B SAVEPOINT p','B '+DUP]
        boundary='O 证明上一条已提交且对应日志单独进入回放，尚能写时进入下一批。否则本项 MISS。'
        actions,exp,u={
          'same':(tx+['B '+FIX,'B COMMIT'],NET+' 1、2、3，300 属于 3。','U07'),
          'split':(['B '+DUP,boundary,'C '+FIX],NET+' 1、2、3，300 属于 3。','U12 U40'),
          'save':(tx+['B ROLLBACK TO p','B COMMIT'],NET+' 仅 1、2。','U09'),
          'keep':(['B '+DUP],BAD+' 应有 1、2、3，100 属于 1、3。','U13'),
          'old':(['B INSERT INTO t VALUES(3,10,100) 〔旧 a 拒绝 1062〕','B INSERT INTO t VALUES(9,90,900)'],CLEAN+' 仅 1、2、9。','U05'),
          'clean':(['B INSERT INTO t VALUES(3,30,300)'],CLEAN+' 1、2、3，300 属于 3。','U02'),
          'fixback':(['B '+DUP,'C START TRANSACTION','C '+FIX,'C ROLLBACK'],BAD+' 应有 1、2、3，100 属于 1、3。','U08 U13'),
          'twice':(['B '+DUP,boundary,'C '+FIX,'C UPDATE t SET b=200 WHERE id=3'],BAD+' 1、2、3，100 归 1，200 归 2、3。','U13 U40')
        }[action]
        title=dict(same='同事务改正',split='跨批次改正',save='保存点撤销',keep='持续冲突',old='旧键先拒绝',
                   clean='无冲突写',fixback='撤销修正',twice='修正后撞第二行')[action]
        yield job('HC02',action,'回放判重 · '+title,'A','APPLY','REQ03 REQ04 REQ06',u,'C02',ALT,
                  BASE,ADD,actions,exp+' 1、2 原值不变。',pair('ub','b=100','b=200','b=300','b=900'),
                  p0=action in ('same','split','keep'),retry='仅当 3 的 b 仍冲突且 300 空闲，先 '+FIX+'。核对原约束，再原样重试。')
    for action,end in product(['same','replace','update'],['commit','abort']):
        act,exp=dict(same=(['B DELETE FROM t WHERE id=1','B INSERT INTO t VALUES(1,10,2)'],'1 的 v=2，10 仍归 1。'),
                     replace=(['B DELETE FROM t WHERE id=1','B INSERT INTO t VALUES(3,10,3)'],'仅 2、3，10 归 3。'),
                     update=(['B UPDATE t SET k=30 WHERE id=1'],'仅 1、2，10 空，30 归 1。'))[action]
        setup=['CREATE TABLE t(id INT PRIMARY KEY,k INT,v INT,UNIQUE KEY u1(k)) ENGINE=InnoDB',
               'INSERT INTO t VALUES(1,10,1),(2,20,1)']
        yield job('HC03',action+' '+end,'同列再加等价键 · '+dict(same='原主键重插',replace='换主键',update='原地改值')[action]+' / '+END[end],
                  'B','SCAN','REQ02 REQ03','U27 U35'+(' U08' if end=='abort' else ''),'C03 D15',ALT,setup,
                  'ALTER TABLE t ADD UNIQUE KEY u2(k)'+ONLINE,
                  ['B START TRANSACTION']+act+['B '+('COMMIT' if end=='commit' else 'ROLLBACK'),'O 放行 A 后立即由 A 执行 SHOW WARNINGS'],
                  '核等价定义是否获准。已发布则 u1、u2 归属完全相同，20 始终只归 2。'+(exp if end=='commit' else '恢复两原行，10 归 1，30 空。'),
                  pair('u1','k=10','k=20','k=30')+pair('u2','k=10','k=20','k=30'),'same-INSERT-hit',action=='replace')
    for (label,a,b),end in product([('tail','10','NULL'),('lead','NULL','10'),('both','NULL','NULL'),('full','10','20')],['abort','commit']):
        val=f'{a},{b}'
        conflict=label=='full' and end=='abort'
        yield job('HC04',label+' '+end,'删除未提交时第三方插入 ('+val+') / '+END[end],'C','APPLY',
                  'REQ04 REQ05 REQ06','U15 U29 U40','C04 D13',ALT,
                  ['CREATE TABLE t(id INT PRIMARY KEY,a INT,b INT) ENGINE=InnoDB',f'INSERT INTO t VALUES(1,{val})'],
                  'ALTER TABLE t ADD UNIQUE KEY u(a,b)'+ONLINE,
                  ['O 扫描后暂停 A','B START TRANSACTION','B DELETE FROM t WHERE id=1',
                   'O 放到第二个可写屏障，证明该删除已应用且未发布，不得仅凭回放开始',
                   f'C 异步自动提交 INSERT INTO t VALUES(3,{val})','O 确认 C 已提交后才结束 B。若 C 等待先解阻并记 MISS',
                   'B '+('ROLLBACK' if end=='abort' else 'COMMIT')],
                  ('保留 1、3。'+(BAD if conflict else '含 NULL，均可共存，建键应成功。') if end=='abort' else '仅余 3，建键成功。'),
                  pair('u',f'a <=> {a} AND b <=> {b}'),p0=end=='abort',
                  retry='如全非空冲突且两行均存，先 UPDATE t SET b=30 WHERE id=3。含 NULL 时保持数据原样。原 DDL 重试。')
    for kind,end in product(['VIRTUAL','STORED'],['commit','abort','p','q','keep']):
        seq=['B START TRANSACTION','B SAVEPOINT p']
        if end!='keep': seq+=['B UPDATE t SET n=NULL WHERE id=1','B SAVEPOINT q']
        seq+=['B UPDATE t SET n=7 WHERE id=2']
        if end in ('p','q'): seq+=['B ROLLBACK TO '+end]
        seq+=['B '+('ROLLBACK' if end=='abort' else 'COMMIT')]
        out=dict(commit='(NULL,7)',p='(7,9)',q='(NULL,9)',abort='(7,9)',keep='(7,7)')[end]
        yield job('HC05',kind+' '+end,'计算值释放再复用 · '+kind+' / '+dict(END,p='撤销到释放前',q='仅撤销复用',keep='不释放')[end],
                  'A','SCAN','REQ03 REQ05','U32 '+dict(p='U09',q='U09',abort='U08',keep='U13',commit='U27')[end],
                  'C05 D01',GEN+' '+ALT,
                  [f'CREATE TABLE t(id INT PRIMARY KEY,n INT,g INT GENERATED ALWAYS AS (ABS(n)) {kind}) ENGINE=InnoDB',
                   'INSERT INTO t(id,n) VALUES(1,-7),(2,9)'],'ALTER TABLE t ADD UNIQUE KEY ug(g)'+ONLINE,seq,
                  'id 1、2 的 g 依次为 '+out+'，各自等于 ABS(n)。'+(BAD if end=='keep' else CLEAN),
                  ['SELECT id,n,g,ABS(n) FROM t FORCE INDEX(PRIMARY) ORDER BY id']+pair('ug','g IS NULL','g=7','g=9'),
                  f'gen-{kind}-ABS-insert-1',kind=='VIRTUAL' and end in ('q','commit'),
                  retry='若两行计算值均为 7，先 UPDATE t SET n=9 WHERE id=2。按原算法重试。')
    for name in REF:
        if not name.startswith('wait-'): continue
        _,shape,iso,end=name.split('-')
        s=steps(name)
        acts=[('B ' if a['conn']=='A' else 'C ')+line(a) for a in s[2:10]]
        acts.insert(5,'O 下一步 C 异步发出，等待期间取证持锁方、um、事务与等待类型。C 首次请求限 1 秒，超时后确认已结束')
        yield job('HC06',' '.join([shape,iso,end]),'释放未提交成员时争用 · '+SHAPE[shape]+' / '+('RC' if iso=='REA' else 'RR')+' / '+end,
                  'C','SCAN','REQ02 REQ06','U15 U38 U42','C06 M16',MVI+' 15.1-ALTER-TABLE#O14',
                  list(map(SQL,s[:2])),FORCE,acts,
                  '首轮须证实等待 um 记录，排除元数据锁。第二次插入在 B 结束后独立提交。'+
                  ('仅 1=[1]、2=[4,5]、3=[2]。' if end=='COMMIT' else '复用被拒，1=[1,2]、2=[4,5]，无 3。')+CLEAN,
                  mcheck(shape),name,shape=='solo' and iso=='REP')

def side_effects():
    for shape,unique,state in product(SHAPE,['1','0'],['empty','absent','null']):
        ref=f'prefix-{shape}-{unique}-{state}'
        s=steps(ref)
        q=[]
        for hint in ['FORCE INDEX(PRIMARY)','','FORCE INDEX(um)']:
            for cols,tail in [('id',' ORDER BY id'),('COUNT(*)','')]:
                cmd=f'SELECT {cols} FROM t {hint} WHERE tenant=7'+tail
                q.extend(['EXPLAIN '+cmd,cmd])
        ins=SQL(s[2])
        yield job('HQ',f'{shape} {unique} {state}',SHAPE[shape]+('唯一' if unique=='1' else '普通')+' · '+dict(empty='空数组',absent='路径缺失',null='SQL NULL')[state]+' / 仅按租户读取',
                  'C','SCAN','REQ02 REQ05','U20 U29 U32','M05 M07',
                  MVI+' 15.1-ALTER-TABLE#O14',list(map(SQL,s[:2])),FORCE,
                  ['B '+ins,'O 核 B 已提交，A 处于重建中。无 DDL 对照也做相同读回'],
                  '应有 1、2、3 各一次，tenant=7 总数为 3。1、2 保持原数组，3 保持插入文档或 SQL NULL。'
                  '只按租户查询时不得按成员计数；不以 DISTINCT 掩盖重复。若无 DDL 已有差异，单列既有读路径问题。',
                  q+member((2,4)),ref+(f' natural-{shape}-{unique}-auto-rows' if state=='empty' else ''),
                  shape=='first' and state=='empty')
    for typ,pairing in product(['SIGNED','UNSIGNED'],['2-6','6-2','2-5','5-2']):
        ref=f'replace-{typ}-{pairing}'
        s=steps(ref)
        elems=pairing.replace('-',',')
        q="""REPLACE INTO t VALUES(3,7,'{"a":[%s]}')"""%elems
        win='仅 3，1、2 原行均消失，2、5 均归 3。' if '5' in elems else '仅 2、3，5 归 2，成员 2、6 归 3。'
        yield job('HR',typ+' '+pairing,'REPLACE 数组顺序 · '+typ+' ['+elems+']','B','SCAN',
                  'REQ02 REQ07','U24 U43','M10',MVI+' 15.2-REPLACE#O5 15.1-ALTER-TABLE#O14',
                  list(map(SQL,s[:2])),FORCE,['B '+q,'B 无论成功或报错，先留诊断，再查 SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id',
                  """C 确认 B 结束后独立提交 INSERT INTO t VALUES(9,7,'{"a":[9]}')"""],
                  '先做无 DDL 同序对照。若成功，除标记外'+win+' 若失败，原 1、2 及数组逐值不变，3 不可见。标记 9 一份。'
                  '未预期的 1032 单列 REVIEW 并核原子性；异常或提交未知按停止规则处理。#109544 官方判定 Not a Bug。',
                  mcheck('solo',(1,2,4,5,6,9)),ref,typ=='UNSIGNED' and '6' in elems)
    for shape,end in product(SHAPE,['commit','abort']):
        ref=f'upsert-{shape}-UNS-rebuild'
        s=steps(ref)
        seq=['B START TRANSACTION']+['B '+line(x) for x in s[3:7]]
        seq+=['B '+('COMMIT' if end=='commit' else 'ROLLBACK')]
        final='仅 1 在租户 7，2 归 1。' if end=='abort' else (
            '仅 1 转到租户 8，复用仍被拒。' if shape=='solo' else '1 转到租户 8，2 在租户 7，两租户各自持有成员 2。')
        yield job('HU',shape+' '+end,'冲突转更新改变租户 · '+SHAPE[shape]+' / '+END[end],
                  'B','SCAN','REQ02 REQ05','U23 U28','M15 M01',MVI+' 15.2-INSERT-ON-DUPLICATE-KEY-UPDATE#O1 15.1-ALTER-TABLE#O14',
                  list(map(SQL,s[:2])),SQL(s[2]),seq,final+' id=3 从未插入。1 的数组仍为 [1,2]。若有 2，其数组为 [3,2]。'+CLEAN,
                  mcheck(shape,other=True)+member([1],8),ref)
    for label in ['commit','abort']:
        setup=BASE+['CREATE TABLE src(id INT PRIMARY KEY) ENGINE=InnoDB','INSERT INTO src VALUES(1)']
        yield job('HD',label,'INSERT SET 与多表删除后换主 · '+END[label],'A','SCAN',
                  'REQ03 REQ06','U11 U27 U36','C02',ALT+' 15.2-INSERT-SET#B1 15.2-INSERT-SET#O1 15.2-DELETE-MULTI-TABLE#B2 15.2-DELETE-MULTI-TABLE#O1',setup,ADD,
                  ['B START TRANSACTION','B INSERT INTO t SET id=3,a=30,b=100',
                   'B DELETE x FROM t AS x JOIN src AS y ON x.id=y.id WHERE x.id=1 〔仅删除 1 行〕',
                   'B '+('COMMIT' if label=='commit' else 'ROLLBACK')],
                  NET+(' 仅 2、3，100 归 3。' if label=='commit' else ' 原 1、2，100 归 1。')+' src 仍仅有 1。',
                  ['SELECT id FROM src']+pair('ub','b=100','b=200'),cleanup='DROP TABLE src; DROP TABLE t')
    for instant,end in product(['instant','material'],['commit','abort']):
        setup=BASE+['ALTER TABLE t ADD COLUMN v INT DEFAULT 7, ALGORITHM=INSTANT','INSERT INTO t VALUES(4,40,400,8)']
        if instant=='material':
            setup=[BASE[0].replace('b INT)','b INT,v INT DEFAULT 7)'),BASE[1].replace('t VALUES','t(id,a,b) VALUES'),setup[3]]
        yield job('HI',instant+' '+end,'即时列历史行与显式值混排 · '+instant+' / '+END[end],
                  'D','SCAN','REQ02 REQ07','U03 U04 U08','',
                  '15.1-ALTER-TABLE#O14 15.1-ALTER-TABLE#O1'+(' 15.1-ALTER-TABLE#B2' if instant=='instant' else ''),setup,FORCE,
                  ['B START TRANSACTION','B UPDATE t SET v=17 WHERE id=1',
                   'B INSERT INTO t VALUES(3,10,300,11) 〔旧 a 拒绝 1062〕','B '+('COMMIT' if end=='commit' else 'ROLLBACK'),
                   'C INSERT INTO t(id,a,b) VALUES(9,90,900)'],
                  CLEAN+' 按 id=1、2、4、9，v='+('17' if end=='commit' else '7')+'、7、8、7。3 不存在，a=10 只归 1。核原列顺序/default 和实际重建。',
                  pair('a','a=10','a=90'),raw='8.0.22-F015 8.0.32-F005',p0=instant=='instant' and end=='abort')
    for mode in ['copy','inplace']:
        ddl='ALTER TABLE t ADD UNIQUE KEY ub(b), ALGORITHM=COPY' if mode=='copy' else ADD
        yield job('HP',mode,'同一预编译句柄 · '+mode+' 失败、清重、重提、同名冲突','D','CONTROL',
                  'REQ04 REQ07','U14 U43','R06',ALT+(' 15.1-ALTER-TABLE#O7' if mode=='copy' else ''),
                  BASE+[DUP,"PREPARE p FROM '"+ddl+"'"],'EXECUTE p',
                  ['A 在 PREPARE 的同一连接执行上列 EXECUTE p 〔存量重复，参考 1062〕',
                   'A SHOW INDEX FROM t 〔无 ub〕','A SELECT * FROM t ORDER BY id 〔1、2、3 均在〕','A '+FIX,
                   'A EXECUTE p 〔成功〕','A EXECUTE p 〔参考 1061，同名冲突〕','A DEALLOCATE PREPARE p',
                   'A ALTER TABLE t ADD INDEX ix(a,b), ALGORITHM=INPLACE, LOCK=NONE 〔核后继原地变更〕'],
                  '仅一个 ub 和一个 ix。1、2 保持，3 的 b=300。区分同名与数据重复。不得重用失败临时对象。',
                  pair('ub','b=100','b=300')+pair('ix','a=30 AND b=300'),'prepared-OR',mode=='inplace',
                  '按调度使用原句柄。PREPARE 被拒时记录能力，禁止用直发冒充。清理前关闭句柄。',
                  raw='8.0.29-F022' if mode=='copy' else '')
    for end in ['commit','abort']:
        setup=['CREATE TABLE p(id INT PRIMARY KEY) ENGINE=InnoDB','INSERT INTO p VALUES(1),(2)',
               'CREATE TABLE t(id INT PRIMARY KEY,pid INT,x INT,g INT AS (ABS(x)) VIRTUAL,UNIQUE KEY ug(g),FOREIGN KEY(pid) REFERENCES p(id) ON DELETE CASCADE) ENGINE=InnoDB',
               'INSERT INTO t(id,pid,x) VALUES(1,1,-7),(2,2,9)']
        yield job('HF',end,'父表级联删除后复用子表生成键 · '+END[end],'C','SCAN',
                  'REQ02 REQ05','U27 U32 U36','R02',GEN+' 15.1-ALTER-TABLE#B5',setup,
                  'ALTER TABLE t ADD INDEX ix(x)'+ONLINE,['B START TRANSACTION','B DELETE FROM p WHERE id=1',
                  'B INSERT INTO t(id,pid,x) VALUES(3,2,7)','B '+('COMMIT' if end=='commit' else 'ROLLBACK')],
                  CLEAN+(' 父仅 2，子 2、3，g=7 归 3。' if end=='commit' else ' 父子均为原 1、2，g=7 归 1。')+' g=9 仅归 2。',
                  ['SELECT id FROM p ORDER BY id']+pair('ug','g=7','g=9')+pair('ix','x=7','x=-7'),
                  'cascade-VIRTUAL-1',cleanup='DROP TABLE t; DROP TABLE p',raw='8.0.24-F027')
    for iso in ['RC','RR']:
        yield job('HL',iso,'旧唯一键报错后相邻区间合法插入 · '+iso,'C','SCAN','REQ02 REQ06',
                  'U03 U38','', '15.1-ALTER-TABLE#O14',BASE,FORCE,
                  ['O 暂不发 A，先设写入隔离级别',
                   'B SET SESSION TRANSACTION ISOLATION LEVEL '+('READ COMMITTED' if iso=='RC' else 'REPEATABLE READ'),
                   'C SET SESSION TRANSACTION ISOLATION LEVEL '+('READ COMMITTED' if iso=='RC' else 'REPEATABLE READ'),
                   'O 异步发起 A，确认进入构建期',
                   'B START TRANSACTION','B INSERT INTO t VALUES(3,10,300) 〔旧 a 拒绝 1062〕',
                   'C 异步自动提交 INSERT INTO t VALUES(4,15,400)','O 限 2 秒取锁对象、模式与阻塞方，勿等 C 才释放 B',
                   'B ROLLBACK','O 确认 C 提交，若 C 因 MDL 排队，先放行 A 并记 MISS'],
                  '1、2、4 各一份，3 不存在。对比无 DDL 时相邻区间锁等待，区分记录锁、间隙锁和元数据锁。无锁证据不判具体锁范围。'+CLEAN,
                  pair('a','a BETWEEN 10 AND 20'),raw='8.0.26-F036')

def cases():
    yield from classics()
    yield from mvi()
    yield from new_keys()
    yield from side_effects()
    yield from adjacent()


def adjacent():
    for kind,end in product(['VIRTUAL','STORED'],['commit','abort']):
        ref='jsoncolumn-UNSIGNED-'+kind
        s=steps(ref)
        setup=[SQL(s[0]).replace(',KEY um(', ',UNIQUE KEY um(')+' ENGINE=InnoDB',SQL(s[1])]
        release="UPDATE t SET j=JSON_SET(j,'$.a',JSON_ARRAY()) WHERE id=1"
        append=SQL(s[3])
        yield job('HV',kind+' '+end,'JSON 生成列上的多值唯一键 · '+kind+' / '+END[end],
                  'B','SCAN','REQ02 REQ05','U27 U32','M12 C06',GEN+' '+MVI+' 15.1-ALTER-TABLE#O14',
                  setup,FORCE,['B '+append+' 〔旧 um 拒绝 1062〕','B START TRANSACTION','B '+release,
                  'B '+append,'B '+('COMMIT' if end=='commit' else 'ROLLBACK')],
                  '先对照参考例普通索引与唯一索引，记录组合能否建立。'+CLEAN+' g 始终等于基列提取数组。'+
                  ('id 1 为空数组，1 仅归 2。' if end=='commit' else 'id 2 为空数组，1 仅归 1。'),
                  ["SELECT id,g,j->'$.a' FROM t FORCE INDEX(PRIMARY) ORDER BY id"]+pair('um','1 MEMBER OF (g)'),ref)
    for pk,op in product(['ASC','DESC'],['AND','OR']):
        ref=f'merge-{pk}-{op}-0'
        s=steps(ref)
        setup=[SQL(s[0])+' ENGINE=InnoDB',SQL(s[1])]
        keys=[r[0] for r in s[2]['expect_rows']]
        q=SQL(s[2]).replace('/*+ NO_INDEX_MERGE(t) */ ','').replace('FROM t ','FROM t FORCE INDEX(PRIMARY) ')
        yield job('HG',f'{pk} {op}','重建后主键重数 · '+pk+' / index_merge '+op,
                  'D','SCAN','REQ02 REQ05','U04 U20','R01','15.1-ALTER-TABLE#O14 15.2-SELECT-WHERE#O4',
                  setup,FORCE,['B INSERT INTO t VALUES(7,99,99) 〔主键拒绝 1062〕','B INSERT INTO t VALUES(81,1,2)'],
                  CLEAN+' 1–80 不变，新增 81 一份且不匹配谓词。三路有序主键均为 '+str(keys)+'。'
                  '对照无 DDL 轮。仅有 EXPLAIN 确认 index_merge 才能下该路径结论。',
                  ['EXPLAIN '+q,q,'EXPLAIN '+SQL(s[2])]+list(map(SQL,s[2:])),ref)
    for agg in ['SUM','GROUP_CONCAT']:
        ref='emptyps-'+agg
        prep=f"PREPARE ps FROM 'SELECT {agg}(id) FROM t WHERE b=?'"
        yield job('HS',agg,'旧句柄跨建键与保存点 · '+agg,'D','SCAN','REQ03 REQ06',
                  'U09 U20','R08 C02',ALT+' 15.2-SELECT-WHERE#O2',BASE,ADD,
                  ['O 暂不发 A，先由 C 预编译并取前两次结果','C '+prep,'C SET @x=300','C EXECUTE ps USING @x 〔NULL〕','C SET @x=100','C EXECUTE ps USING @x 〔1〕',
                   'O 此时才启动 A 并确认扫描','B START TRANSACTION','B SAVEPOINT p','B '+DUP,'B '+FIX,
                   'B ROLLBACK TO p','B COMMIT','O 放行 A 并等终态','C SET @x=300',
                   'C EXECUTE ps USING @x 〔NULL〕','C DEALLOCATE PREPARE ps'],
                  NET+' 仅原 1、2。旧句柄、直发和新连接应均为空聚合 NULL，不能沿用 1。另跑无 DDL 同序对照，区分既有聚合差异。',
                  [f'SELECT {agg}(id) FROM t FORCE INDEX(PRIMARY) WHERE b=300']+pair('ub','b=300','b=100'),ref)
    for mode in ['IGNORE','REPLACE']:
        # The input is bundled, two tab-delimited rows. Never enable LOCAL on the server.
        yield job('HJ',mode,'小批量导入与旧键冲突 · '+mode,'B','SCAN','REQ02 REQ06',
                  'U22' if mode=='IGNORE' else 'U24','',
                  '15.2-LOAD-DATA#O2 15.2-LOAD-DATA#O3 15.2-LOAD-DATA#O9 15.1-ALTER-TABLE#O14',BASE,FORCE,
                  ['O 仅限已支持 LOCAL 的受信测试连接，客户端工作目录为包根，文件两行、无表头。不可为本例开启全局开关',
                   "B LOAD DATA LOCAL INFILE 'source/load.tsv' "+mode+" INTO TABLE t (id,a,b)",'B SHOW WARNINGS'],
                  CLEAN+' 文件为 (3,10,300)、(4,40,400)。'+('应警告重复，保留 1、2、4，10 归 1。' if mode=='IGNORE' else '替换后仅 2、3、4，10 归 3。')+
                  ' 核行级诊断和影响行数与无 DDL 对照相同。',
                  pair('a','a=10','a=40'),raw='8.0.31-F009')
    for direction in ['ASC','DESC']:
        setup=['CREATE TABLE t(id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,k INT UNIQUE) ENGINE=InnoDB',
               'INSERT INTO t VALUES(1,10),(2,20)']
        ddl='ALTER TABLE t DROP PRIMARY KEY, ADD PRIMARY KEY(id '+direction+')'+ONLINE
        yield job('HK',direction,'替换自增主键顺序 · '+direction,'D','SCAN','REQ02 REQ05',
                  'U04 U20','','15.1-CREATE-TABLE#O7 15.1-CREATE-TABLE#O14',setup,ddl,
                  ['B INSERT INTO t(k) VALUES(10) 〔旧 k 拒绝 1062〕','B INSERT INTO t(k) VALUES(30)',
                   'B SELECT LAST_INSERT_ID() 〔记为 n〕'],
                  CLEAN+' 1、2 保留，k=30 只对应 n，n 不复用存活主键。允许自增跳号，核主键方向和下一次合法生成值。',
                  pair('k','k=10','k=30')+['SELECT id,k FROM t ORDER BY id DESC'],raw='8.0.41-F007')
    for reuse in ['replace','none']:
        yield job('HX',reuse,'删除版本清理与重建 · '+('释放后换主' if reuse=='replace' else '仅删除'),
                  'D','SCAN','REQ02 REQ06','U27 U37','','15.1-ALTER-TABLE#O14',BASE,FORCE,
                  ['O 暂不发 A，C 建快照后仍不访问 t','C SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ',
                   'C START TRANSACTION WITH CONSISTENT SNAPSHOT',
                   'B DELETE FROM t WHERE id=1 〔已提交〕','O 异步启动 A，确认扫描；C 未持有 t 的 MDL',
                   'C COMMIT 〔释放旧快照〕','O 仅用已有观测确认本表旧版本清理与重建重叠；仅全局计数变动不算命中',
                   'B '+('INSERT INTO t VALUES(3,10,300)' if reuse=='replace' else 'INSERT INTO t VALUES(3,30,300)')],
                  CLEAN+' 仅 2、3，旧 1 不得复活。10 '+('仅归 3。' if reuse=='replace' else '无所有者。'),
                  pair('a','a=10','a=20','a=30'),raw='8.0.41-F019')
