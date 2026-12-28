"""Render existing evidence and unexecuted tests without configuration or status values."""
import json,re
from metadata_cases import read
DIGEST='574f07b4f940d318f1e5d6a065c06567707c3299162c03a4764b2dc171127c39'
S='15.7-SHOW-STATUS'
V='15.7-SHOW-VARIABLES'
NOTES={S:'按名称比较默认、SESSION、LOCAL、GLOBAL 四种写法。状态计数会受采样和诊断影响。SHOW 与性能模式表分别记录，不能默认数量相等。',
       V:'SHOW SESSION 可见不保证可以使用 @@SESSION 读取。B3 保留 pending。B7 仅 R6/show-variables #22 的 LIMIT 1 绑定错误码 1064。'}
HISTORY={}
GAPS={k:'仅保留脱敏的形状和诊断。已知可见范围作为前提，不推断权限，不新增操作。' for k in (S+'#B5',V+'#B8')}
HOME=['# MySQL 8.0.22 · 状态量和系统变量','',
 '[主题索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E24R1/assessment.md)','',
 '5 个运行，134 个不同步骤。11 observed、1 pending、1 behavior。新增 11 组只读设计未执行。','']
CROSS=['## 结果如何比较','',
 'SHOW STATUS 的 R5 #5、6、8 各有 401 个名称，集合相同。#7 有 396 个，会话侧独有 5 个。#42、43 是另两次查询，各返回一行，聚合值依次为 226、231。不能将前一组的差集作为后一组的判据。','',
 'SHOW VARIABLES 的 R6 第二个运行中，#37 只投影名称，#38 还包含值，575 个名称相同。#39 全局列表有 553 个名称，会话独有 22 个。先查重、记录缺键，再按名称对齐。受限四键的对照仅描述局部范围。','',
 'R6 第一个运行的 #21、22、23、24、44 均有原始错误码检查。只有 #22 在分支目录绑定。无结果集、成功零行、SQL NULL 和一行计数 0 分列。','',
 '[会话和诊断](../m2r1/README.md) · [打开表](../e23r1/README.md)']
RULE=('仅限 MySQL 8.0.22 隔离会话，确认采集已启用、目标键可见和无外部环境变化。除双会话组外每组只用一个专用会话。'
      '先核版本、转义模式和前后有序键清单，先验不满足停组。每条非诊断语句同连接立即查看诊断。'
      '按名称去重和比对，另记缺失、空值与动态变化。仅保存非敏感名称、长度、等价性和计数，异常也须复核并断开。')
SUMMARY={
 S:['R5 默认、SESSION、LOCAL 之间没有名称差集，SESSION 对 GLOBAL 独有 5，反向 0。性能模式另计。',
    'R5 #16 是错列，#17–19 为语法错误。#47 转义下划线和 #48 大写模式各有一行。',
    'R5 #30 的 174 行中含 Com_select。#33 会话值较 #30 小且非零，#34 全局值较 #31 大。仅记录相对变化。',
    '两种宽模式各命中 5、6 行。#37、38 的下划线是通配符，两次均零行。不能推断复制状态。',GAPS[S+'#B5']],
 V:['第一个运行 #4、5 是一行聚合。第二个运行 #37 和 #38 名称相同，#38 相对 #39 独有 22，反向 0。',
    '第一运行 #10、11 各 74 行。第二运行 #27–30 依次为 1、0、1、1 行，注意下划线及转义。',
    '保留 pending。#21 的错列错误码在原运行匹配，未绑定本分支。两个条件命中只适用于对应的键和取值。',
    '第二运行 #4、7、8 为 A 组，#6、14、20、22 为 B 组，#18、19、21 为 C 组。#8 是 c2 SESSION。#13 只记背景，不能推断重连。R3/set-variable #43、44 读会话 max_connections 得到 1238，仅作旁证。',
    '两次 3090 来自历史设置。两个运行可比长度均为 363，无法推出任意长度均不截断。初始化内容省略。',
    '两次 1287 来自历史设置。#41 查询零行，#42 聚合为零。#43 和 G2 #40 同一模式，默认与全局范围分开。',
    '原运行有四个错误码判据，仅 LIMIT 1 绑定到 B7。未知变量表达式的错误和 SHOW 的空集分开。',GAPS[V+'#B8']]}
def history(root,sid,i,hist):
    out=[SUMMARY[sid][i-1]]
    def dump(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
    for ref in hist['steps']:
        f,n=ref['run'],ref['seq']
        x=read(root/'sprint8022'/f)[n]
        assert ref['bound']==(f.endswith('/show-variables.json') and n==22) and x['conn']==ref['conn']
        diag=None if x['warnings'] is None else [w[:2] for w in x['warnings']]
        tag='目录绑定' if ref['bound'] else '未绑定'
        prefix=f"\x60{f}#{n}\x60({x['conn']}) {tag} errno={x['errno']} 诊断={dump(diag)}"
        rows=x['rows']
        cols=x['columns'] or []
        sql=x['sql'].strip()
        label='历史背景'
        info='无行集' if rows is None else f'形状={len(rows)}×{len(cols)}'
        if x.get('expect_errno') is not None:
            assert x['errno_ok'] and x['expect_errno']==x['errno']
            info+=' 原运行错误码匹配'
        if f'{sid}#B{i}' not in GAPS:
            if sql.startswith('SHOW ') and 'init_connect' not in sql:
                label=sql
                if rows is not None:info+=' 列='+dump(cols)
            elif sql.startswith('SELECT COUNT('):
                label='聚合查询'
                if rows is not None:info+=' 一行计数='+dump(rows)
            elif i==7 and sid==V:label='未知系统变量表达式'
            elif sql.startswith('SELECT '):label='只读投影'
            elif sql.startswith(('INSERT ','FLUSH ','SET ')):label='历史变更'
        out.append(prefix+f' \x60\x60 {label} \x60\x60 '+info)
    return '；'.join(out)
def revise(sid,line):
    if '\n' in line:return '\n'.join(revise(sid,v) for v in line.split('\n'))
    if any(k in line for k in GAPS):return line.split(' · ')[0]+' · observed · 受限历史仅列形状和诊断'
    if line.startswith('- [') and '不需要任何权限' in line:return line.replace('不需要任何权限，只需能连接','可见性按当前环境另核').replace('不需要任何权限','权限只作前提')
    if line.startswith('-- CREATE DATABASE'):return '-- 确认可见范围。'
    if line.startswith('-- USE '):return '-- 同一会话观察。'
    if line.startswith('-- CREATE TABLE'):return '-- 不保存状态原值。'
    if line.startswith('-- root'):return '-- 使用专用隔离会话。'
    if line.startswith('-- 无额外过滤'):return '-- 仅查询非敏感测试键。'
    if line=='SHOW VARIABLES':return "SHOW VARIABLES WHERE Variable_name = 'autocommit';"
    if line=='SHOW STATUS':return "SHOW STATUS WHERE Variable_name = 'Com_select';"
    if line.startswith('默认作用域为 SESSION') or '无需任何权限' in line:return NOTES[sid]
    if line.startswith('- 不需要任何权限'):return '- 预先确认可见范围。'
    if line.startswith('- 先改会话') or line.startswith('- 可与 SET'):return '- 只比较两条已知连接的会话与全局观测。' if '先改' in line else '- 变量范围与读取接口分别核验。'
    if line.startswith('- 执行工作负载'):return '- 分开采样前后两次会话与全局计数。'
    if line.startswith('- 可与 FLUSH'):return '- 查看 R5 #30–34 的历史变化，采样也可能影响计数。'
    if line.startswith('- 可与 SHOW PROCESSLIST'):return '- 分开标注采样时点与名称集合。'
    if line.startswith('- 8.0.22 同时保留'):return '- 两组 LIKE 模式都有命中，不能据名称推断替代关系。'
    if line.startswith('| 计数状态'):return '| 计数状态 | 采样前 | 采样后 | 检查干扰 | 无固定增量 |'
    if line.startswith('| 观察面'):return '| 观察面 | SHOW | 性能模式 | 缺失视图 | 按来源分别计算 |'
    if line.startswith('| 连接与时序'):return '| 连接与时序 | 单连接 | 两个预置连接 | 预检失败 | 每个连接独立收尾 |'
    if line.startswith('| 显示宽度限制'):return '| 显示宽度限制 | 比较长度 | 363 仅为样本长度 | 8.0.22 | 15.7.7.41 |'
    if line.startswith('| 取值与长度'):return '| 取值与长度 | 字符长度 | 长值 | 丢失或空值 | 不回放原值 |'
    if line.startswith('- 命名 key cache'):return '- 结构化变量的零行与聚合值 0 分开核对。'
    if line.startswith('- 未逐行比对'):return '- 第二运行的 #37、38 名称集合已核对，值未逐项验证。'
    if line.startswith('输出列名 Variable_name') or line.startswith('记录 Variable_name'):return '比较列头、名称差集、缺键、聚合数与错误码，值只记等价性或长度。'
    if line.startswith('- 8.0.22 实测：') or line.startswith('- 已实测') or line.startswith('已实测'):
        lead='- ' if line.startswith('- ') else ''
        if '权限' in line:return lead+'受限样本仅记录形状，不推断其他连接的可见性。'
        if 'init_connect' in line:return lead+'初始化内容仅作脱敏背景，显示边界待另核。'
        if '363' in line:return lead+'历史长度 363 不代表所有长度都能完整显示。'
        if '1287' in line:return lead+('G2 #39' if 'default.' in line else 'R6 #40')+' 历史设置出现 1287。'
        return lead+SUMMARY[sid][0]
    if V+'#B6' in line:return line.split(' · ')[0]+' · observed · 结构化变量与聚合计数'
    return line.replace('SHOW [GLOBAL|SESSION] STATUS','SHOW [GLOBAL|SESSION|LOCAL] STATUS').replace('LIKE 精确','WHERE 等值').replace('LIKE 前缀与精确模式','LIKE 前缀与转义模式')
def cases(sid,branches,count):
    result=[NOTES[sid],'限定测试键，不以局部结果推断全量。']
    for i in range(1,count+1):
        key=f'{sid}#B{i}'
        if key in GAPS:
            result.append(None)
            continue
        head,sql=branches[key]['next_check'].split('\x60\x60\x60sql\n')
        sql='\n'.join(x for x in sql.splitlines() if not x.startswith('-- 独立'))
        if i==1:
            head=re.sub(r'（历史 (?:5|22|0)）','',head)
            head+=' 历史名称差集来自 SHOW。性能模式按自身结果另算。'
            sql=sql.replace('COUNT(DISTINCT VARIABLE_NAME)','COUNT(DISTINCT LOWER(VARIABLE_NAME))')
            sql=sql.replace('AND VARIABLE_NAME NOT IN (SELECT VARIABLE_NAME FROM','AND LOWER(VARIABLE_NAME) NOT IN (SELECT LOWER(VARIABLE_NAME) FROM')
        if sid==S and i==3:head=head.replace('历史 174','原 SHOW 历史 174')+' 同时记录诊断查询对采样的干扰。'
        if sid==V and i==4:
            for name in ('sort_buffer_size','max_connections','innodb_buffer_pool_size'):
                sql=sql.replace("VARIABLES LIKE '"+name+"'","VARIABLES WHERE Variable_name = '"+name+"'")
            head=head.replace('同五项','相同检查')
        if sid==V and i==3:head+=' 派生条件为 NULL 时另记，不强制命中。'
        if sid==V and i==7:head+=' 仅原步骤 #22 绑定，所有新增对照均未执行。'
        result.append(head+'\n\x60\x60\x60sql\n'+sql)
    return result
