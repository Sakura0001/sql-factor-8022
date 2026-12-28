"""Static reading adapter for SHOW CREATE TRIGGER and SHOW TRIGGERS."""
import json,re
from metadata_cases import read
DIGEST='77e4aeeccfa3734dc6b0601da946da49fec2acf6d3c66b30131ee2c3c9afbece'
C='15.7-SHOW-CREATE-TRIGGER'
L='15.7-SHOW-TRIGGERS'
NOTES={C:'按库与触发器名查七列定义。分开观察创建环境、查看环境和动作顺序。定义只比结构，不回放。',
       L:'按库查十一列列表。LIKE 按表名筛选，WHERE 按输出列筛选。区分空集、缺库、无默认库和语法错误。'}
HISTORY={}
GAPS={k:'受限背景只保留引用、诊断和形状。权限及系统对象可见性未独立验证，无新增操作。' for k in (C+'#B4',L+'#B7',L+'#B8')}
HOME=['# MySQL 8.0.22 · 触发器定义与列表','',
      '[索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E19R1/assessment.md)','',
      '13 个分支，10 项观察，2 项待核，1 项仅绑定历史错误码。8 个运行、132 次引用、130 个不同步骤。10 组设计均未执行。','']
CROSS=['## 速查与字段对账','',
 '以 TRIGGER_SCHEMA 和 TRIGGER_NAME 对齐定义、列表与 information_schema.TRIGGERS。列表的 Table、Event、Timing 对应 EVENT_OBJECT_TABLE、EVENT_MANIPULATION、ACTION_TIMING。同表同事件同时机才比较 ACTION_ORDER。定义与列表另核 sql_mode、字符集、连接与库排序规则。定义与动作正文仅核摘要，省略身份。','',
 'R6/show-triggers3 的 #16 列表显示前一日 20:04:40.480000，#17 定义显示次日 09:04:40.480000。保留原值，先确认时间基准，再比较同一时刻。小数显示位数不决定存储精度。','',
 '[触发器](../../ddl/15.1-CREATE-TRIGGER.md) · [视图与触发器](../d01br1/README.md) · [表和列](../e16r1/README.md) · [库和视图定义](../e18r1/README.md)']
RULE=('MySQL 8.0.22。各组专用新连接，预置两个完全可见的隔离空库 e19db、e19db2，确认 e19_nosuch 不存在，无并发变更。'
      '每条语句保留脱敏结果和紧随其后的同连接诊断。负例后核恢复，其余异常停组。仅在成功保存设置后改变会话，已变更项即使遇错也要恢复并读回，失败单列。'
      '按本组实际创建对象先清触发器再清表，核空后关闭全部连接。禁止回放定义。')
SUMMARY={
 C:['R4 #21 设置快照，#27–36 区分名称、缺对象、缺库和错误语法。观察不提升为判据。',
    'R4/show-databases-supp #21、22 返回定义中未见顺序子句。#24 以 ACTION_ORDER 核 trg4、trg1、trg3。新算式为独立设计。',
    'R4 #43 在 ANSI_QUOTES 下观察到双引号。历史更新事件与新插入事件分开，恢复后的引用样式待核。',
    GAPS[C+'#B4'],
    'R4/show-create-trigger-supp #16、25 与 #18、24 的 09:14:39.66 和 01:14:39.66 分开记录。G2 #33、36、39 定义时间不变，#34、37 的元数据随偏移变化。'],
 L:['列表保留列序，隐去动作和身份。历史输出不判定新设计中的变量值。','LIKE 按表名比较，区分空匹配、全匹配及大小写前提。',
    '过滤集合依赖对象和比较环境，仍为 pending。','R6/show-triggers3 #10、13、17、21 定义值相同，#12、16、20 列表按会话显示。固定值来源未验证。',
    '无默认库的 1046 属于运行级记录，未绑定本分支。仍为 pending。','仅 R6/show-triggers #32 的 c1 绑定 errno=1064。ORDER BY Trigger 还含未引用标识符，不据此单独归因。',
    GAPS[L+'#B7'],GAPS[L+'#B8']]}
def history(root,sid,i,hist):
    parts=[SUMMARY[sid][i-1]]
    def dump(obj):return json.dumps(obj,ensure_ascii=False,separators=(',',':'))
    for ref in hist['steps']:
        f,n=ref['run'],ref['seq']
        x=read(root/'sprint8022'/f)[n]
        assert x['conn']==ref['conn']
        prefix=f"\x60{f}#{n}\x60({x['conn']}) "+('仅绑定错误码' if ref['bound'] else '未绑定')+f" errno={x['errno']} 诊断={dump(None if x['warnings'] is None else [w[:2] for w in x['warnings']])}"
        rows=x['rows']
        cols=x['columns'] or []
        if (f'{sid}#B{i}' in GAPS or 'g2-batch7' in f or ('show-create-trigger-view' in f and n in (45,46)) or
            ('show-triggers.json' in f and n==28) or ('show-triggers2.json' in f and n==30) or
            any('@localhost' in c for c in cols)):
            parts.append(prefix+(' 无行集' if rows is None else f' 脱敏形状={len(rows)}×{len(cols)}'))
            continue
        sql=x['sql'].strip()
        label=next((t for t in ('SHOW CREATE TRIGGER','SHOW TRIGGERS','CREATE TRIGGER','CREATE TABLE','SELECT','SET','DROP TRIGGER','USE','SHOW') if sql.upper().startswith(t)),'上下文')
        if label.startswith('SHOW TRIGGERS') and not re.search(r'DEFINER|@|\bsys\b',sql,re.I):
            label=sql
        if rows is None:info='无行集'
        else:
            info='列='+dump(cols)
            if 'show-create-trigger-supp' in f and n==17:
                rows=rows[:1]
                info+=' 仅列首条测试记录，省略两条系统记录'
            def safe(c,v):
                if c.upper() in ('DEFINER','STATEMENT'):return '省略'
                if c=='SQL Original Statement':
                    return {'顺序词':re.findall('FOLLOWS|PRECEDES',v),'双引号':'"' in v}
                return v
            info+=' 行摘要='+dump([[safe(c,v) for c,v in zip(cols,row)] for row in rows])
        parts.append(prefix+f' \x60\x60 {label} \x60\x60 '+info)
    return '；'.join(parts)
def revise(sid,line):
    if line.startswith('| 权限 |'):return '| 权限 | 仅前提 | 受限历史 | 暂缺 | 不推断检查顺序 |'
    if any(x in line for x in ('用无 TRIGGER','与 DEFINER','无 TRIGGER 权限时报','TRIGGER ON d.t','只持 t1','只有 USAGE','系统触发器','@localhost')):
        if '#B' in line:return line.split(' · ')[0]+' · observed · 受限历史仅保留形状与诊断'
        return ('- ' if line.startswith('-') else '')+'权限仅作前提，受限样本不推断权限边界。'
    if '已定位为显示时区不同' in line or '（固定使用系统时区' in line:
        return ('- ' if line.startswith('-') else '')+'历史中定义时间保持不变，I_S 随会话变化，固定值来源待核。'
    return (re.sub('相差一个系统时区偏移（.*?）','显示差异见 B5',line)
        .replace('相差系统时区偏移','显示存在差异').replace('固定为系统时区','在样本中保持不变').replace('固定系统时区','在样本中保持不变')
        .replace('权限分支用 DEFINER 过程间接验证','权限仅作前提').replace('trg_def（DEFINER=u21）','受限历史已省略身份')
        .replace('probe 只能以 root 连接，未实测','仅列前提').replace('已实测（G3）','G2/g2-batch3 观察')
        .replace('且文本里标识符用双引号','。R4 #43 同模式查看见双引号').replace('必须加反引号','默认引用方式下用反引号'))
def cases(sid,branches,count):
    result=[NOTES[sid],'每组预检两库和目标名。创建环境对照要求起始模式不含 ANSI_QUOTES，初始字符集与 latin1 不同，改动前保存并读回。']
    diag='\nSHOW WARNINGS;'
    for i in range(1,count+1):
        key=f'{sid}#B{i}'
        if key in GAPS:
            result.append(None)
            continue
        head,sql=branches[key]['next_check'].split('\x60\x60\x60sql\n')
        sql='\n'.join(x for x in sql.splitlines() if not x.startswith('-- 独立场景'))
        if sid==C and i==1:
            sql=sql.replace('INSERT INTO e19db.t(a) VALUES (10);','INSERT INTO e19db.t(id,a) VALUES (1,10);')
        if sid==C and i==2:
            head=head.replace('t/t2/q','t/t2')
            anchor='ORDER BY TRIGGER_SCHEMA, ACTION_ORDER;'+diag+'\nSHOW CREATE TRIGGER '
            sql=sql.replace(anchor+'trg_x;',anchor+'e19db.trg1;')
        if sid==C and i==3:
            first='INSERT INTO e19db.t(id,a) VALUES (1,5);'+diag+'\nSELECT id, a FROM e19db.t;'+diag
            assert sql.count(first)==1
            second=first.replace('(1,5)','(2,5)').replace('FROM e19db.t;','FROM e19db.t ORDER BY id;')
            anchor="SET SESSION sql_mode = 'ANSI_QUOTES';"
            sql=sql.replace(first,second).replace(anchor,first+'\n'+anchor)
            head=(head.replace('显式插入 id=1,a=5 预期 (1,6)','显式指定两个主键').replace('切 sql_mode','仅 trg_lat 时插入 (1,5) → (1,6)。切 sql_mode')
                .replace('定义摘要为双引号风格','记录双引号使用情况').replace('定义保持创建风格','另核当前引用样式')
                .replace('插入 (1,5) → (1,6)；','两个 BEFORE INSERT 同时存在时插入 (2,5)，预期 (1,6)、(2,8)；'))
        result.append(head+'\x60\x60\x60sql\n'+sql)
    return result
