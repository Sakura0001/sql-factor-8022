"""Reading adapter for stored routine metadata, no routine execution."""
import json,re
from metadata_cases import read
DIGEST='98ca918d4413cd6201e2919a638789a141c7977fd2cff7661bdde8cd11326857'
F='15.7-SHOW-CREATE-FUNCTION'
P='15.7-SHOW-CREATE-PROCEDURE'
NOTES={F:'仅查询存储函数定义。六列以 Function 开头。R4 #36–41 实际查询过程，函数语法负例与函数缺库仍待验证。',
       P:'六列以 Procedure 开头。区分签名、创建环境和查看环境。无参过程的参数行数与无参函数的返回槽分开核对。'}
HISTORY={}
GAPS={k:'受限背景只保留引用、结果形状、空值及诊断。不能据此推导直接访问规则。' for k in (F+'#B2',P+'#B3')}
HOME=['# MySQL 8.0.22 · 存储函数与过程定义','',
      '[索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E21R1/assessment.md)','',
      '7 个观察分支，均无绑定判据。2 个运行、126 次引用、80 个不同步骤。5 组只读设计未执行。','']
CROSS=['## 三个来源如何对齐','',
 '用库、例程名称和类型做双向差集。R4 #59 限定 d 库，十列投影无库名。#60 和 #61 分别有十个过程和两个函数，十一列。十二键的安全类型、三项字符集或排序规则和注释有无均对应。定义不显示时区分 SQL NULL 和脱敏省略。','',
 'SHOW CREATE 与 ROUTINES 比 SQL_MODE。STATUS 的 Security_type 对 SECURITY_TYPE。SQL_DATA_ACCESS 从 ROUTINES 读，Modified 与 Created 仅在本次 STATUS 投影出现。预置样本为两函数、六过程，勿套用历史总数。','',
 'PARAMETERS 按 SPECIFIC_SCHEMA、SPECIFIC_NAME、ROUTINE_TYPE、ORDINAL_POSITION 核对。函数的返回槽和入参分开，过程没有返回槽。先核例程存在，再判断是否无参。','',
 '[存储例程](../e01r1/README.md) · [事件定义](../e20r1/README.md) · [触发器定义](../e19r1/README.md)']
RULE=('MySQL 8.0.22。每组专用新连接。隔离库 e21db、e21db2 完全可见，无并发，e21db2 无例程，e21_nosuch 不存在。'
      'e21db 仅有两个确定性函数和六个过程。f_min 无参返回 int。f_par 的 s 为 char(20)，返回 char(50)，两者预置 utf8mb4 和 utf8mb4_0900_ai_ci，安全类型 DEFINER，数据访问 CONTAINS SQL。'
      'p_min 是无参单句基准，p_cs 只改创建字符集和连接排序规则为 latin1 和 latin1_swedish_ci，p_sm 仅改创建模式为 ANSI_QUOTES。基准为 utf8mb4、utf8mb4_0900_ai_ci、严格模式且无 ANSI_QUOTES。'
      'p_par 有三个整数参数，依次为 IN a、OUT b、INOUT c。p_ch 无参、有注释，INVOKER 和 MODIFIES SQL DATA。p_blk 无参、有条件分支。三者均为复合体。'
      '先验不符停组。逐句立即核对同连接诊断，保存脱敏摘要。只读，不调用例程或回放定义，异常也须核前后有序清单并断开。')
SUMMARY={
 F:['R4 #20 无参返回 int，#21 为 s CHAR(20)，返回 char(50) CHARSET utf8mb4，两者均有 DETERMINISTIC。#22–24 为缺对象、错类型、内置名，不含缺库。六条 1064 均来自过程语句。G2 #10 大写命中，#17 同时有 ANSI_QUOTES 与 latin1。',
    GAPS[F+'#B2'],'R4 #21 对 #59 和 #61。f_par 的安全类型为 DEFINER，数据访问为 CONTAINS SQL。#59 无参数投影。'],
 P:['R4 #11、12、18 返回相同。#15 三种参数方向，#16 有注释、INVOKER 和 MODIFIES SQL DATA，#17 有条件分支。#36–41 六条 1064 与函数 B1 共享，仍属过程。G2 #24 为删除后观察。',
    'R4 #27 的 latin1 与库排序规则分列。#31 是 ANSI_QUOTES 和 utf8mb4，不能与另一运行的函数样本合并判定。#28 和 #32 不在本分支引用中。',
    GAPS[P+'#B3'],'R4 #16 对 #59 和 #60。p_ch 的安全类型为 INVOKER，数据访问为 MODIFIES SQL DATA。五个无参过程及三行参数为新设计。']}
def history(root,sid,i,hist):
    out=[SUMMARY[sid][i-1]]
    def dump(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
    for ref in hist['steps']:
        f,n=ref['run'],ref['seq']
        x=read(root/'sprint8022'/f)[n]
        assert not ref['bound'] and x['conn']==ref['conn']
        diag=None if x['warnings'] is None else [w[:2] for w in x['warnings']]
        prefix=f"\x60{f}#{n}\x60({x['conn']}) 未绑定 errno={x['errno']} 诊断={dump(diag)}"
        rows=x['rows']
        cols=x['columns'] or []
        if f'{sid}#B{i}' in GAPS or ('/R4/' in f and n in (33,34,35)):
            info=' 无行集' if rows is None else f' 脱敏形状={len(rows)}×{len(cols)}'
            if rows and len(cols)==6:
                assert cols[0] in ('Procedure','Function')
                info+=' '+cols[0]+(' 定义列 SQL NULL' if rows[0][2] is None else ' 定义列非 NULL，值省略')
            out.append(prefix+info)
            continue
        sql=x['sql'].strip()
        label=sql if sql.upper().startswith('SHOW ') else sql.split()[0].upper()
        def safe(col,value):
            if col.upper()=='DEFINER':return '省略'
            if col.upper() in ('COMMENT','ROUTINE_COMMENT'):return bool(value)
            if col in ('Create Function','Create Procedure') and value is not None:
                return {'复合体':bool(re.search(r'\bBEGIN\b',value)),'双引号':'"' in value,
                        '特征':[w for w in ('DETERMINISTIC','MODIFIES SQL DATA','SQL SECURITY INVOKER','COMMENT','CHARSET utf8mb4') if w in value]}
            return value
        if rows is None:info='无行集'
        else:
            subset=rows
            if '/R4/' in f and n in (59,60,61):
                col=0 if n==59 else 1
                subset=[row for row in rows if row[col] in ('f_min','f_par','p_min','p_par','p_blk','p_ch','p_sm','p_cs')]
            info=f' 原始行数={len(rows)} 省略受限行={len(rows)-len(subset)} 列='+dump(cols)+' 行摘要='+dump([[safe(c,v) for c,v in zip(cols,row)] for row in subset])
        out.append(prefix+f' \x60\x60 {label} \x60\x60 '+info)
    return '；'.join(out)
def revise(sid,line):
    if '\n' in line:return '\n'.join(revise(sid,v) for v in line.split('\n'))
    if line.startswith('-- CREATE '):return '-- 使用预置隔离库及例程。' if 'DATABASE' in line else '-- 仅读取元数据。'
    if line.startswith('-- USE '):return '-- 当前库为 d。'
    if line.startswith('| 权限 |'):return '| 权限 | 仅前提 | 受限样本 | 无直接判据 | SQL NULL 与省略值分开 |'
    if any(k in line for k in GAPS):return line.split(' · ')[0]+' · observed · 受限历史只保留形状与诊断'
    if '权限分支用 DEFINER' in line:return NOTES[sid]
    if any(v in line for v in ('用仅 EXECUTE','与 DEFINER 存储过程','只有 EXECUTE','的放行条件','ROUTINE-only','root-only','仅 EXECUTE、')):
        return ('- ' if line.startswith('-') else '')+'权限仅作前提。受限观察不推断实际访问规则。'
    if sid==F:
        if '库不存在时不是' in line:return '- 函数缺库 1305 为候选，R4 #14 仅查过程。'
        if '实测 SHOW CREATE FUNCTION 不接受' in line:return '- IF NOT EXISTS 等语法负例的 1064 为预测。R4 #36–41 为过程负例。'
        line=(line.replace('库不存在也报 1305 FUNCTION x does not exist','缺库 1305 为待验证预测')
              .replace('库不存在（1305）','库不存在（预测 1305）').replace('无名称（1064）','无名称（预测 1064）')
              .replace('实测函数名不区分大小写','G2 样本观察').replace(' DETERMINISTIC RETURN 1',' DETERMINISTIC'))
    return (line.replace('、p_def（DEFINER=u7）','').replace('过程名不区分大小写，与事件名不同','R4 #18 大写命中，事件名另核')
        .replace('已实测（G3）','G2/g2-batch3 观察').replace('与 CREATE 时的书写顺序无关','限本次样本')
        .replace('错误码 1305/1064','错误候选 1305/1064，证据按分支回查'))
def cases(sid,branches,count):
    result=[NOTES[sid],'定义、列表和参数均以库名、例程名及类型核对。']
    for i in range(1,count+1):
        key=f'{sid}#B{i}'
        if key in GAPS:
            result.append(None)
            continue
        head,sql=branches[key]['next_check'].split('\x60\x60\x60sql\n')
        sql='\n'.join(x for x in sql.splitlines() if not x.startswith('-- 独立场景'))
        if sid==F and i==3:
            head=head.replace('p_ch 对照（过程）：INVOKER、MODIFIES SQL DATA；','过程 p_ch 另见过程 B4，本组只查函数；')
        if sid==P and i==4:
            head=head.replace('f_par 对照（函数）：DEFINER、CONTAINS SQL；','函数 f_par 另见函数 B3，本组只查过程；')
        result.append(head+'\x60\x60\x60sql\n'+sql)
    return result
