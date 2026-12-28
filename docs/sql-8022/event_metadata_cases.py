"""Read-only event metadata comparisons for MySQL 8.0.22."""
import json,re
from metadata_cases import read
DIGEST='26c47ee7276f6ab4900cfe5b1274e6ba57421b80533d9810235b47f26a43c5d1'
C='15.7-SHOW-CREATE-EVENT'
L='15.7-SHOW-EVENTS'
NOTES={C:'定义返回七列。以限定库名或当前库确定归属，分别核事件名、创建环境、时区、调度与当前状态。大小写对照待验证。',
       L:'列表返回十五列。区分缺库成功空集、存在空库、过滤无匹配、语法错误与无默认库。按事件名过滤。'}
HISTORY={}
GAPS={C+'#B3':'受限历史仅列连接、诊断与形状。权限只作前提，未验证直接访问。'}
HOME=['# MySQL 8.0.22 · 事件定义与列表','',
      '[索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E20R1/assessment.md)','',
      '8 个分支，6 个观察，列表 B3 和 B4 为候选。4 个运行、60 次引用、57 个不同步骤，均无绑定判据。7 组只读设计均未执行。','']
CROSS=['## 比较同一事件','',
 '按 (EVENT_SCHEMA, EVENT_NAME) 核对列表 (Db, Name)，双向比较缺项。定义只返回 Event 名，库由限定名或当前库确定。定义的 sql_mode 对 SQL_MODE。列表 Type、Execute at、Interval value、Interval field、Starts、Ends、Status 对 EVENT_TYPE、EXECUTE_AT、INTERVAL_VALUE、INTERVAL_FIELD、STARTS、ENDS、STATUS。ON_COMPLETION 只与定义里的策略摘要对照。列表与新投影各十五列，列名和含义不同。','',
 '三个来源均核时区、客户端字符集、连接排序规则与库排序规则。按列名对齐，时间基准未确定时保留原值。区分事件状态、调度器开关与执行记录。省略身份、实例和正文。','',
 'G1 仅 e1、e2。R4 的五个事件包含 e_def，只有 e_min 启用。新样本把 e_def 换成 e_pres，五个均禁用。G2 的删除记录另查。','',
 '[事件 DDL](../e04r1/README.md) · [触发器元数据](../e19r1/README.md) · [库定义](../e18r1/README.md)']
RULE=('MySQL 8.0.22。每组专用新连接，预置全可见的隔离库 e20db 和 e20db2，两库无表，无并发变更，确认 e20_nosuch 缺失。'
      'e20db2 无事件。e20db 的五个事件均 DISABLED。e_min 和 e_pres 每天一次，仅 e_pres 为 PRESERVE。'
      'e_blk 为一次性复合体，计划在事件时区 2030-01-01 00:00:00，要求观察时尚未到期。e_cs 和 e_sm 每小时一次，前者以 latin1 和 latin1_swedish_ci 创建，后者创建模式为 ANSI_QUOTES。'
      '周期事件均有 STARTS、无 ENDS。先核配置和两库清单，不符停组。每句后同连接立即读取一次诊断，保留脱敏结果。正常或异常收尾都要复核同一清单，记录变化并断开。不回放定义，不修改事件或调度器。')
SUMMARY={
 C:['R4/show-create-event #6、7 两种限定方式返回相同，#8–10 观察到 1539。另一次运行 R4/show-create-routine #62 缺少同会话存在性对照。G2 #28、30 的保留策略与显式删除前后分列。',
    'R4 #20 的 latin1 与库排序规则分开。#24 在 ANSI_QUOTES 下查看，不能推断切换后的引号样式。',
    GAPS[C+'#B3'],
    'R4 #6、12 为状态变更前后。#35 十五列与 #36 八列按名称对齐，五键的状态和三项字符集或排序规则一致。#36 未投影时间与 SQL_MODE，不能据此判断。'],
 L:['G1/admin #41–47 各为 2、2、2、2、1、1、2 行。','G1 #48 成功返回零行，#49–51 为语法错误。','无历史。无默认库 1046 仅为预测。','无历史。未执行是单独的初始条件。']}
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
        if (sid==C and i==3) or (f.endswith('/show-create-event.json') and n in (10,26,27,28)):
            out.append(prefix+(' 无行集' if rows is None else f' 脱敏形状={len(rows)}×{len(cols)}'))
            continue
        sql=x['sql'].strip()
        label=sql if sql.upper().startswith(('SHOW CREATE EVENT','SHOW EVENTS')) else sql.split()[0].upper()
        def safe(col,value):
            if col.upper() in ('DEFINER','EVENT_DEFINITION','ORIGINATOR'):return '省略'
            if col=='Create Event':
                return {'状态':re.findall(r'\b(?:DISABLE|ENABLE)\b',value),'策略':re.findall(r'ON COMPLETION ((?:NOT )?PRESERVE)',value),
                        '复合体':'BEGIN' in value,'双引号':'"' in value}
            return value
        info='无行集' if rows is None else '列='+dump(cols)+' 行摘要='+dump([[safe(c,v) for c,v in zip(cols,row)] for row in rows])
        out.append(prefix+f' \x60\x60 {label} \x60\x60 '+info)
    return '；'.join(out)
def revise(sid,line):
    if '\n' in line:
        return '\n'.join(revise(sid,part) for part in line.split('\n'))
    if line.startswith('| 权限 |'):return '| 权限 | EVENT 仅列前提 | 受限历史 | 缺口 | 不判断检查顺序 |'
    if line.startswith('-- USE d'):return '-- 当前库为 d。'
    if line.startswith('-- CREATE EVENT'):return '-- 预置禁用事件 '+line.split()[3]+'，不重演创建。'
    if line.startswith(('-- CREATE DATABASE','-- CREATE TABLE')):return '-- 使用预置隔离库。' if 'DATABASE' in line else '-- 仅读取元数据。'
    if '15.7-SHOW-CREATE-EVENT#B3' in line:return line.split(' · ')[0]+' · observed · 受限背景仅保留诊断和形状'
    if '事件名区分大小写，与' in line:return '- 跨运行的 1539 不能证明大小写差异。以 B1 同会话比较为准。'
    if any(w in line for w in ('与 DEFINER 存储过程','实测无 EVENT 权限','权限的 DEFINER 过程')):
        return ('- ' if line.startswith('-') else '')+'权限仅作前提。受限观察不能推断直接访问结果。'
    return (line.replace('、DEFINER 为其他用户','').replace('DEFINER/调度/状态/主体','调度、状态和主体结构摘要').replace('事件名区分大小写，过程名不区分','大小写待验证').replace('事件名区分大小写','大小写待验证')
         .replace('权限分支用 DEFINER 过程间接验证','权限仅列前提').replace('把事件名改大写与换成不存在的库比较 1539','先后查询原名、大写名、原名。缺库 1539 单独记录')
         .replace('；权限不足报 1044 而不是 1142','。1044 仅见于受限背景').replace('；EVENT ON db.* 权限足以读取定义（无需 DEFINER）','')
         .replace('未用非 root 测试','仅列前提').replace('root + 默认库 d','默认库 d')
         .replace('未创建 ONE TIME/ENABLED/ON COMPLETION PRESERVE 事件观察输出差异','列表 B4 无绑定。R4 #35 有一次性和启用事件样本，PRESERVE 另看定义侧')
         .replace('未对照 information_schema.EVENTS','列表分支无独立对账判据，另见定义 B4 的 #35 与 #36')
         .replace('已实测（G3）','G2/g2-batch3 观察').replace('本实例 --default-time-zone=+00:00，显示 +00:00','R4 定义样本显示 +00:00')
         .replace('在本实例默认 ON','在 R4 #5 为 ON').replace('且 Create Event 文本里的标识符用双引号','。R4 #24 同模式查看时见双引号')
         .replace('同一事件先看创建时状态再 ALTER ENABLE 后复看','对照 R4 #6 与 #12 的事件状态，仅读历史')
         .replace('换 latin1 与 ANSI_QUOTES 会话各建一个事件比较字符集与 sql_mode 列','比较预置的 latin1 与 ANSI_QUOTES 样本'))
def cases(sid,branches,count):
    result=[NOTES[sid],'按库和事件名比较，不能跨运行拼接环境。']
    for i in range(1,count+1):
        key=f'{sid}#B{i}'
        if key in GAPS:
            result.append(None)
            continue
        head,sql=branches[key]['next_check'].split('\x60\x60\x60sql\n')
        sql='\n'.join(x for x in sql.splitlines() if not x.startswith('-- 独立场景'))
        if sid==C and i==1:
            head=head.replace('e20db.e_pres、e20db.e_blk（结构=复合体）同形','e20db.e_pres（单句）、e20db.e_blk（复合体）也返回七列')
        if sid==C and i==2:
            head=(head.replace(' 且定义双引号风格','').replace('当前会话为默认 utf8mb4','当前会话预设 utf8mb4').replace('定义摘要按双引号风格实际记录','记录查看时的引用样式')
                .replace('不由当前模式改写','不预判当前模式的影响')
                .replace('SELECT DATABASE(), @@collation_database','SELECT DATABASE()\x60 与后续的 \x60@@collation_database'))
        if sid==C and i==4:
            head=head.replace('以当前库归属','以限定名确定归属')
        result.append(head+'\x60\x60\x60sql\n'+sql)
    return result
