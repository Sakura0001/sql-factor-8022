"""Build read-only SHOW DATABASES / SHOW OPEN TABLES examples."""
import json
from metadata_cases import read
DIGEST='f229def84d277a905c54422895aed2f5b0e4a5383dc93dc9a348b68d88a280da'
D='15.7-SHOW-DATABASES'
O='15.7-SHOW-OPEN-TABLES'
NOTES={
 D:'DATABASES 和 SCHEMAS 先比可见库名集合。LIKE 会改变列头。聚合的一行数值、成功零行和测试子集零行分别记录。',
 O:'FROM 或 IN 限定库。目录记录对象，打开表列表记录采样时可见的缓存状态。空结果不能证明对象不存在，0/0 不能排除元数据锁。'}
HISTORY={}
GAPS={k:'仅保留脱敏的历史类别、形状和诊断。可见范围作为前提，不据此推断权限，不新增操作。' for k in (D+'#B2',D+'#B3',O+'#B5')}
HOME=['# MySQL 8.0.22 · 库名与打开表','',
 '[主题索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E23R1/assessment.md)','',
 '8 个运行、138 次引用、136 个不同步骤。9 个观察分支均无绑定判据。6 组只读设计尚未执行。','']
CROSS=['## 如何判读空结果','',
 'R4 #37 返回两行，测试库子集为零。#40 返回零行。#48 列出七行，#49 是一行聚合值 7。比较库名时按集合、重复键和总数分别核验。','',
 'R5 主运行 #21、22 的缺库和空库查询都返回零行。先核 SCHEMATA，再核 TABLES 和两次缓存快照。环境变化时保留观测，不据此判断对象消失。','',
 '按 Database 和 Table 对齐测试键。采样前确认外部窗口，观察者不持锁。In_use、Name_locked 与表句柄计数分列，记录采样顺序。没有对应分组与聚合值为零的结果形状不同。','',
 '[表与列](../e16r1/README.md) · [库表定义](../e18r1/README.md) · [诊断信息](../m2r1/README.md)']
RULE=('每组使用独立的新会话，先确认 8.0.22、预置对象、完整可见性和环境。只读，逐句同连接立即查看诊断，诊断本身不递归。'
      '仅保留测试键及脱敏结果，其他行只计数。先验不满足停组，异常也须核对前后清单并断开。')
SUMMARY={
 D:['R4 #27、28、48 各七行，#49 一行一列，值为 7。#32 下划线匹配连字符，#33 转义后无行，#34 和 #39 大写命中仅限本样本。#41 未引用保留字 1064，#42 错列 1054。',
    'supp #17、18 与 B3 共享。'+GAPS[D+'#B2'],'supp #17、18 与 B2 共享，配置类错误无绑定。'+GAPS[D+'#B3']],
 O:['主运行 #12 共 44 行，extra #30 共 49 行。主运行 #38–39 未列临时表，#49–50 缓存变化后为空。#15–20 归 B2。',
    '主运行 #16、20 均含未引用的保留字。#20 无法单独检验 LIKE 与 WHERE 同用。使用 WHERE 1=1 的 1064 仅为预测。',
    '主运行 #28、34、36 观察到 1→0→1。extra #17、19 关闭失败，#23 由 c3 超时，#24、26 观察到 3→2。不能推断等待期间状态或全部释放。',
    '主运行 #44、46 在 c1 两次超时后，#48 在 c2 回滚后，三次均 0/0。没有等待时的样本。',
    GAPS[O+'#B5']+' #34 为 1×4，#38 为 0×4。',
    '主运行 #51、52 为 1109。extra #27 是模式过滤，新增设计为精确匹配。#28 一行计数 3，#29 三行六列，标识列各一处 SQL NULL，其余非空值省略。']}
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
        sql=x['sql'].strip()
        label=sql.split()[0].upper()+'（历史背景）'
        info='无行集' if rows is None else f'形状={len(rows)}×{len(cols)}'
        if f'{sid}#B{i}' not in GAPS:
            if sid==D:
                label=sql
                if rows is not None:
                    info+=' 列='+dump(cols)
                    if n==49:info+=' 聚合值='+dump(rows)
                    else:
                        tests=[v for v in rows if v[0] in ('d','d2','my-db')]
                        info+=f' 其他行={len(rows)-len(tests)} 测试子集='+dump(tests)
            elif sql.startswith('SHOW OPEN TABLES'):
                label=sql
                if rows is not None:
                    tests=[v for v in rows if v[:2]==['d','t']]
                    info+=f' 其他行={len(rows)-len(tests)} 测试子集='+dump(tests)
            elif i==6:
                if n==53:label='配置读取，值省略'
                elif n==29:
                    label='表句柄明细，标识列非空值省略'
                    info+=' 行摘要='+dump([[v if j not in (2,3) or v is None else '省略' for j,v in enumerate(row)] for row in rows])
                else:
                    label=sql
                    if n==28:info+=' 聚合值='+dump(rows)
            elif i==3 and n in (27,35):label='锁状态背景 '+('WRITE' if n==27 else 'READ')
        out.append(prefix+f' \x60\x60 {label} \x60\x60 '+info)
    return '；'.join(out)
def revise(sid,line):
    if '\n' in line:return '\n'.join(revise(sid,v) for v in line.split('\n'))
    if any(k in line for k in GAPS):return line.split(' · ')[0]+' · observed · 受限历史仅保留类别、形状和诊断'
    if line.startswith('- 打开 partial'):return '- 将精确匹配与下划线通配进行对照。'
    if line.startswith('- 与 GRANT'):return '- 先确认测试库可见范围，再核对库名集合。'
    if line.startswith('- 8.0.22 没有 sql_partial'):return '- 实例设置只作前提，不在本批推断其他配置下的结果。'
    if line.startswith('- 已确认 skip'):return '- 其他实例配置未纳入本次只读对照。'
    if line.startswith('- 未展开：完全'):return '- 可见范围受限时的结果仍待单独验证。'
    if line.startswith('- 已实测（G5）'):return '- 非测试库行只计数量。'
    if line.startswith('核对输出列名'):return '按实际列头、测试库集合、总数和每句诊断核对。'
    if line.startswith('-- CREATE DATABASE d2'):return '-- 比对两种同义语法的可见集合。'
    if line.startswith('-- CREATE DATABASE ' + chr(96)):return '-- 用连字符和下划线区分通配与精确匹配。'
    if line.startswith('-- USE '):return '-- FROM 显式限定库名。'
    if line.startswith('-- CREATE TABLE'):return '-- 测试表为普通表。'
    if line.startswith('-- SELECT *'):return '-- 驻留状态可能改变。'
    if line.startswith('-- CREATE DATABASE'):return '-- 预置隔离库，核对可见范围。'
    if line.startswith(('-- USE ','-- CREATE TABLE','-- SELECT *','-- 记录 @@')):return '-- 仅查已知对象的元数据。'
    if line.startswith('SHOW OPEN TABLES [FROM'):return 'SHOW OPEN TABLES [{FROM | IN} 库] [LIKE 模式 或 WHERE 条件]'
    if line.startswith('只列非临时表') or line.startswith('零权限') or line.startswith('核对输出列名'):return NOTES[sid]
    if line.startswith('| 权限'):return '| 权限 | 完整可见 | 范围变化 | 不可判断 | 只作前提 |'
    if line.startswith('| 实例变量'):return '| 环境 | 记录模式 | 字符集与排序规则 | 前提变化 | 不改配置 |'
    if line.startswith('| In_use 来源'):return '| In_use | 基线 | 多个句柄 | 超时后采样 | 不据计数推断等待状态 |'
    if line.startswith('| 表缓存状态'):return '| 表缓存状态 | 预热后 | 已淘汰 | 观察窗口变化 | 与目录对照 |'
    if line.startswith('- 在另一连接'):return '- 在外部已确认的窗口中独立采样。'
    if line.startswith('- FLUSH'):return '- 比较驻留和未驻留时的测试键。'
    if line.startswith('- 可与 LOCK'):return '- 分开记录使用计数和名字锁。'
    if line.startswith('- 持有 HANDLER'):return '- 历史失败只按映射内的错误引用核对。'
    if line.startswith('- Name_locked'):return '- 等待不证明 Name_locked=1，错过窗口记未观察。'
    if line.startswith('- 用五种'):return '- 在已知可见范围内比较两个同义写法。'
    if line.startswith('- 与 DEFINER'):return '- 按库名与 SCHEMATA 做双向差集。'
    if line.startswith('- 除非'):return '- 可见性作为独立前提。'
    if line.startswith('- 8.0.22 实测：带 LIKE'):return '- R4 #29–35 的 LIKE 列头随模式改变。'
    if line.startswith('- 8.0.22 实测：变量名'):return '- 记录模式及大小写条件，不更改实例配置。'
    if line.startswith('- 8.0.22 实测：仅例程'):return '- 身份相关记录仅保留脱敏形状。'
    if line.startswith('- 8.0.22 实测：partial'):return '- 相同前缀的非测试库会干扰计数。'
    if line.startswith(('- 8.0.22 实测：','- 已实测（G5）','- 已确认 skip','- 未展开：完全无')):return '- '+NOTES[sid]
    return line.replace('大小写不敏感','大小写按样本记录').replace('root 会话下的全部库','已知范围内可见的库')
def cases(sid,branches,count):
    setup=('四库场景只预置 e23a、e23b、e23-x、e23_x。'
           if sid==D else '三库场景仅有 e23a.t 和 e23b.t 两张普通表，e23c 为空库。无过滤时只看测试键，其他行另计。命中预期要求表可见、驻留且窗口稳定。')
    result=[NOTES[sid],setup+' 不存在 e23_nosuch，无同前缀干扰。']
    for i in range(1,count+1):
        key=f'{sid}#B{i}'
        if key in GAPS:
            result.append(None)
            continue
        head,sql=branches[key]['next_check'].split('\x60\x60\x60sql\n')
        sql='\n'.join(x for x in sql.splitlines() if not x.startswith('-- 独立场景'))
        def clean(s):
            return (s.replace('若仍 1/2 记录未全释放，不推断','若仍非零只记录差异，不推断外部释放状态')
                    .replace('若仍 1/2 记录未全释放、不推断','若仍非零只记录差异，不推断外部释放状态')
                    .replace('若仍 1 记录未释放、不推断','若仍为 1 只记录差异，不推断外部释放状态')
                    .replace('测试 2 + 其他；WHERE \x60Database\x60=e23a AND','测试 2，若出现非测试前缀干扰则停组；WHERE \x60Database\x60=e23a AND')
                    .replace('WHERE 用反引号 \x60Database\x60/\x60Table\x60/\x60Name_locked\x60/\x60In_use\x60','WHERE 中 Database 和 Table 加反引号，Name_locked 和 In_use 直接引用'))
        if sid==O and i in (1,2):head+='纯 LIKE 与 WHERE 同用的 1064 仅为候选。'
        if sid==O and i in (3,4):head+='观察者只在外部同步信号已确认后采样，错过窗口不重试。'
        if sid==O and i==6:head+='须已确认采集开启且可见，否则标为无法比较。两个查询不保证同一快照。'
        result.append(clean(head)+'\n\x60\x60\x60sql\n'+clean(sql))
    return result
