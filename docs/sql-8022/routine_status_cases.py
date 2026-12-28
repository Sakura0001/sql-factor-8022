"""Read-only reference summaries for SHOW routine status."""
import json
from metadata_cases import read
DIGEST='93da4da3ea96ea1bc940346b2c7251933b9823827483bdcacb7166b44c9c9172'
F='15.7-SHOW-FUNCTION-STATUS'
P='15.7-SHOW-PROCEDURE-STATUS'
NOTES={F:'无库名过滤时按 Db 分桶，默认库不能限定结果。函数 ORDER BY 为候选，LIMIT 的历史错误只在过程 B1 的交叉引用中。',
 P:'R5 #43 按 Type=FUNCTION 过滤过程列表得到零行。过程 IN、LIMIT、错列未验，不能将函数 LIMIT 结果移给过程。'}
HISTORY={}
GAPS={k:'仅保留受限历史的连接、诊断与形状，无权限判据，不新增操作。' for k in (F+'#B5',P+'#B3',P+'#B4')}
HOME=['# MySQL 8.0.22 · 存储函数与过程状态','',
 '[索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E22R1/assessment.md)','',
 '4 个运行、141 次引用、129 个不同步骤。9 个观察分支均无判据，6 组新设计未执行。','']
CROSS=['## 按库、名称和类型核对','',
 'R5/routines-code-status #24、40 各返回 28 行。扣除 22 和 26 行系统记录后，分别有 6 个函数、2 个过程。#31 至 #45–46 的 f1 注释从空变为非空，创建和修改时间仍为 01:02:06。以 #46 覆盖 f1 后，#47 的 8 行 9 列投影与八个键的安全类型、字符集、两项排序规则、注释状态一致。该投影没有时间列。','',
 '新对照为七个函数和三个过程。先核重复键及两侧差集，再比属性。Created 对 CREATED，Modified 对 LAST_ALTERED，Comment 只比 NULL、空串、非空。旧时间不换算。同一秒内的变更可能无法用时间区分。','',
 '已观察 1064 的组合包括两侧 FROM、LIKE 与 WHERE 同用，以及函数 IN、函数 LIMIT 和过程 ORDER BY。函数错列为 1054。其余语法和错误预测须另验。','',
 '[例程定义](../e21r1/README.md) · [存储例程](../e01r1/README.md) · [事件元数据](../e20r1/README.md)']
RULE=('仅限 MySQL 8.0.22，预置 e22db 有函数 f1、f2、f_x、fAx、f space、f_lat 和过程 p1、p2，e22db2 只有函数 f1 和过程 p1。'
 '只有 e22db.f2 为 INVOKER，其余为 DEFINER。只有 e22db 的 f1 和 p1 有非空注释且 Modified 晚于 Created，其余注释为空串且时间相等。'
 '创建客户端和连接排序规则为 utf8mb4、utf8mb4_0900_ai_ci，仅 f_lat 为 latin1、latin1_swedish_ci。十个对象的库排序规则均为 utf8mb4_0900_ai_ci。'
 '缺库 e22_nosuch 和缺对象 f_del、p_del 均未预置。缺失不能证明删除。'
 '专用新会话、完整可见、无并发。先核版本、环境及有序清单，不符停组。SHOW 中身份与注释原值不保存，非测试行只计数量。'
 '每条非诊断语句立即同连接查看诊断，预期错误后核正例，意外结果也要复核清单并断开。仅读取，不调用或变更例程。')
SUMMARY={
 F:['#24 测试 6，系统 22。#49 切库后仍匹配测试 5、系统 4。#36、37 均 1064。','R5 #25–29 为 9、1、2、9、0 行。#26 只中 f_x，#27 还有 fAx。G2 #76、77 大小写均命中。不能据此确定比较排序规则。',
    '#30 限 d 库 5 行。#34 23 行含系统 22 行。错列 #33、38 为 1054。','#31 与 #45–46 同秒改变注释。#47 是 8×9，不含时间。#51–52 删除后空集。extra #7、13 是函数，#10、11、35 为过程背景。G2 #80 跨秒。',GAPS[F+'#B5']],
 P:['#40、41 分别有 26、21 行系统记录。#43 为过程空集。extra #37 是过程 ORDER BY，#38 是函数 LIMIT。',
    'extra #7 的函数为 01:09:50 至 51 秒，#11 的过程为 51 至 52 秒，#13 的函数为 50 至 52 秒。#29–31 为库删除前后的过程查询。',GAPS[P+'#B3']+' extra #24 为 5×11，#34 是 6×11。',GAPS[P+'#B4']]}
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
        if f'{sid}#B{i}' in GAPS:
            info=' 无行集' if rows is None else f' 脱敏形状={len(rows)}×{len(cols)}'
            out.append(prefix+info)
            continue
        sql=x['sql'].strip()
        label=sql if sql.upper().startswith(('SHOW FUNCTION STATUS','SHOW PROCEDURE STATUS')) else sql.split()[0].upper()+'（历史背景）'
        if rows is None:info='无行集'
        else:
            info=f' 形状={len(rows)}×{len(cols)}'
            if cols and cols[0] in ('Db','ROUTINE_SCHEMA'):
                tests=[v for v in rows if v[0] in ('d','d2','db_bin')]
                info+=f' 测试行={len(tests)} 其他行={len(rows)-len(tests)}'
                if '/R5/routines-code-status' in f or '/R5/routines-status-extra' in f and n not in (24,):
                    def safe(c,v):
                        if c.upper()=='DEFINER':return '省略'
                        if c.upper() in ('ROUTINE_COMMENT','COMMENT'):return None if v is None else bool(v)
                        return v
                    info+=' 列='+dump(cols)+' 行摘要='+dump([[safe(c,v) for c,v in zip(cols,t)] for t in tests])
                elif n==80 and f.endswith('batch4.json'):
                    info+=' 修改与创建时间='+dump(tests[0][4:6])
        out.append(prefix+f' \x60\x60 {label} \x60\x60 '+info)
    return '；'.join(out)
def revise(sid,line):
    if '\n' in line:return '\n'.join(revise(sid,v) for v in line.split('\n'))
    if line.startswith('-- CREATE '):return '-- 使用预置隔离库。' if 'DATABASE' in line else '-- 仅查看元数据。'
    if line.startswith('-- USE '):return '-- 默认库不限制列表。'
    if any(k in line for k in GAPS):return line.split(' · ')[0]+' · observed · 受限历史仅保留形状和诊断'
    if line.startswith('没有 FROM/IN'):return '用 WHERE Db 限定库，LIKE 与 WHERE 互斥。权限仅作可见范围前提。'
    if line.startswith('| 对象状态'):return '| 对象状态 | 已存在 | 同秒变化与跨秒变化 | 缺失对象 | 缺失本身无法证明删除 |'
    if line.startswith('- 与 SHOW ') and '互斥' in line:return '- 两种列表分开查询。R5 #43 筛选过程的 Type=FUNCTION 得到空集。'
    if line.startswith('- ALTER '):return '- 对照已有同秒与跨秒样本的时间和注释状态。'
    if '无对象权限' in line and line.startswith('- 8.0.22'):return '- LIKE 大小写仅按本批样本记录。库排序规则不能单独确定匹配结果。'
    if '已实测（G5）' in line and 'Database Collation' in line:return '- G2/g2-batch5 #80 按库和库排序规则筛选出 16 行。'
    if line.startswith('- 手册 15.7.7.28 要求') or '无对象权限' in line or 'SHOW_ROUTINE/' in line:return '- 权限只作可见性前提，受限记录不推导访问规则。'
    if line.startswith('- 已实测'):return '- '+NOTES[sid] if 'sleep' in line else '- G2 历史观察见本批分支表。'
    if line.startswith('| LIKE '):return "| LIKE 'pattern' | 按名称筛选 | 比较大小写、百分号、下划线与转义。先记录模式和实际匹配键 | 8.0.22 | 15.7.7.28 |"
    if line.startswith('记录 11'):return '比较 11 列列名、测试键、时间与诊断。省略身份和注释原值。'+NOTES[sid]
    if sid==P:line=line.replace('等列名报 1054','等错列预测 1054，未验')
    return line.replace('匹配按 Name 列排序规则','记录实际匹配键').replace('实例上全部存储','可见的存储')
def cases(sid,branches,count):
    result=[NOTES[sid],'按库名、名称和类型核对。']
    for i in range(1,count+1):
        key=f'{sid}#B{i}'
        if key in GAPS:
            result.append(None)
            continue
        head,sql=branches[key]['next_check'].split('\x60\x60\x60sql\n')
        sql='\n'.join(x for x in sql.splitlines() if not x.startswith('-- 独立场景'))
        head=head.replace('当前投影不能检验注释有无，故用','使用').replace('当前投影不能检验注释有无；','').replace('f1 注释跨秒','e22db.f1 注释跨秒')
        if sid==F and i==2:
            head+=r"以 SQL 文本直接传送 f\_x（一个反斜线），先核模式。NO_BACKSLASH_ESCAPES 状态和大小写结果分别记录，不满足不区分大小写的前提时单列实际集合。"
        if sid==P and i==1:head+='大写 P% 的三行预期以不区分大小写为前提。错列预测 1054，IN 和 LIMIT 预测 1064，均未验。'
        if sid==F and i==1:head+='ORDER BY 预测 1064，尚未验证。'
        result.append(head+'\n\x60\x60\x60sql\n'+sql)
    return result
