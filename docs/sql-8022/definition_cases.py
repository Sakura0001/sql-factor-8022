"""Static reading adapter for SHOW CREATE DATABASE and SHOW CREATE VIEW."""
import json,re
from metadata_cases import read

DIGEST='a75a479a16776bbe6e1b2def09efb31886d54d57145a48efa1d1ebfbff2d6768'
D='15.7-SHOW-CREATE-DATABASE'
V='15.7-SHOW-CREATE-VIEW'
NOTES={
 D:'库定义返回 Database 和 Create Database。区分库名、默认属性、引用和版本注释。IF NOT EXISTS 影响返回文本，缺库仍观察到 1049。未验证定义回放。',
 V:'视图定义返回 View、Create View、character_set_client、collation_connection。区分创建时环境和查看时模式。依赖失效后分别判断 SHOW 的警告与 SELECT 的错误。'}
GAPS={V+'#B3':'受限历史仅保留引用、诊断级别及代码、结果形状。权限边界未验证，无新增操作。'}
HISTORY={}
HOME=['# MySQL 8.0.22 · 库和视图定义','',
      '[索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E18R1/assessment.md)','',
      '8 个分支均为观察，未绑定判据。5 个运行，89 次引用、88 个不同步骤。7 组独立设计未运行。','']
CROSS=['## 速查与字段对账','',
 '库 B1 看语法、别名和大小写，B2 查默认属性，B3 查引用开关，B4 查缺库。按库名核双向差集，定义中的字符集和排序规则对 DEFAULT_CHARACTER_SET_NAME 和 DEFAULT_COLLATION_NAME。记录 COLLATE 是否显式出现。加密 Y/N 对 DEFAULT_ENCRYPTION 的 YES/NO。CATALOG_NAME 和 SQL_PATH 仅作元数据背景。另比较 SCHEMATA_EXTENSIONS.OPTIONS 的只读标志。','',
 '视图 B1 查缺对象、类型错误与失效依赖，B2 查 ANSI 模式，B3 为权限缺口，B4 查三组视图属性。按库、视图名核两侧差集。对照创建时的字符集、排序规则、可见的安全类型和检查选项。算法单看 SHOW，可更新标记单看 VIEWS。省略身份，不回放定义。','',
 '[库定义](../../ddl/15.1-CREATE-DATABASE.md) · [修改库](../../ddl/15.1-ALTER-DATABASE.md) · [视图](../d01br1/README.md) · [表和列](../e16r1/README.md) · [字符集](../e15r1/README.md)']
RULE=('MySQL 8.0.22。每组使用专用新连接，限定预置隔离库，无并发变更，库名和对象完整可见。确认缺库确实不存在。'
      '引用符示例以非 ANSI_QUOTES 初态为前提，视图基线另要求 sql_quote_show_create=1。不符合时跳过相关对照。'
      '记录各条原始结果的脱敏摘要与列头，立即同连接读取一次诊断。只在保存成功后改变会话设置。任一次改动成功后即使后续失败也须恢复原值并核对，失败另记。'
      '异常时停止并按实际归属先清视图再清表，跳过已删对象，断开专用连接。不得回放输出定义。')
SUMMARY={
 D:['R4 #8、9 输出相同，#10、11 多 IF NOT EXISTS 版本注释。#26 在 lower_case_table_names=2 下返回 D。系统对象省略细节。',
    'R4 #8 显示 utf8mb4 和 utf8mb4_0900_ai_ci，#15 的 latin1 未显示 COLLATE。#32 是修改后的快照。G2 #96 的只读普通注释与 #97 的 OPTIONS 对照，不跨运行拼接。',
    'R4 #24 普通名无引号。G2 #101、103 的连字符名均保留必要引用。',
    'R4 #35、36 为已删除名称的历史。#39 仅保留列表形状。新对照只读。'],
 V:['R4 #54–56 分别为 1146、1049、1347。#63 是 SHOW CREATE TABLE 查视图。G2 #16 保留 latin1 创建上下文。#26 成功伴随 Warning 1356，#27 查询报 Error 1356。',
    'R4 #71 和 #73 都有 concat 表达式，标识符引用和显示属性不同。#72 是显式切换模式。前导注释只对比 #74 和 #75。',
    GAPS[V+'#B3'],
    'R4/show-create-trigger-view #53 同时归入 B1 和 B4。#76 原投影七列，展示时移除身份列。R4/show-create-table #63 的 SQL_SECURITY 是错列，返回 1054。']}
def revise(sid,line):
    if 'SHOW VIEW+SELECT 齐全' in line or '与 DEFINER 存储过程组合' in line or '用仅 SELECT 与' in line:
        return ('- ' if line.startswith('-') else '')+'权限仅列前提，受限历史不推导直接访问规则。'
    if line.startswith('| 权限 |'):
        return '| 权限 | 仅前提 | 脱敏历史 | 1142 | 未绑定权限判据 |'
    if '15.7-SHOW-CREATE-VIEW#B3' in line:
        return '- \x60\x60 15.7-SHOW-CREATE-VIEW#B3 \x60\x60 · \x60\x60 observed \x60\x60 · 受限历史，仅保留诊断与形状'
    return (line.replace('权限分支用 DEFINER 过程间接验证；非默认字符集会话未测','权限仅列前提，G2 #16 有 latin1 创建样本')
            .replace('输出可回放','回放未验证').replace('已实测（G3）','G2/g2-batch3 观察').replace('已实测（G4）','G2/g2-batch4 观察')
            .replace('属性原样保留在输出文本里','结合查看时模式核对可见属性')
            .replace('只改字符集后 COLLATE 消失','R4 #20 的 latin1 定义未显示 COLLATE'))
def fields(body):
    # Expose only the structural tokens needed for the comparisons.
    out={}
    for label,rx in [('字符集',r'CHARACTER SET (\w+)'),('排序规则',r'COLLATE (\w+)'),('默认加密',r"ENCRYPTION='([YN])'"),('算法',r'ALGORITHM=(\w+)'),('安全类型',r'SQL SECURITY (\w+)'),('检查',r'WITH (\w+) CHECK OPTION')]:
        hit=re.search(rx,body)
        if hit:out[label]=hit[1]
    out['标识符引用']='双引号' if '"' in body else '反引号' if '\x60' in body.split(' VIEW ')[-1] else '无'
    out['版本注释']=re.findall(r'/\*!(\d+)',body)
    for value in ('IF NOT EXISTS','READ ONLY = 1','concat('):
        if value in body:out[value]=True
    return out
def history(root,sid,i,hist):
    parts=[SUMMARY[sid][i-1]]
    def dump(obj):return json.dumps(obj,ensure_ascii=False,separators=(',',':'))
    for ref in hist['steps']:
        f,n=ref['run'],ref['seq']
        x=read(root/'sprint8022'/f)[n]
        assert not ref['bound'] and x['conn']==ref['conn']
        prefix=f"\x60{f}#{n}\x60({x['conn']}) 未绑定 errno={x['errno']} 诊断={dump([w[:2] for w in x['warnings']])}"
        rows=x['rows']
        cols=x['columns'] or []
        if (sid==V and i==3) or (f.endswith('/show-create-database.json') and n in (37,38,39)):
            parts.append(prefix+(' 无行集' if rows is None else f' 脱敏形状={len(rows)}×{len(cols)}'))
            continue
        label=x['sql']
        if 'DEFINER' in label.upper():
            label='视图元数据投影，省略身份'
        if rows is None:
            info='无行集'
        else:
            safe=[[fields(v) if c in ('Create Database','Create View') else v for c,v in zip(cols,row) if c.upper()!='DEFINER'] for row in rows]
            info='列='+dump([c for c in cols if c.upper()!='DEFINER'])+' 行摘要='+dump(safe)
        parts.append(prefix+f' \x60\x60 {label} \x60\x60 '+info)
    return '；'.join(parts)
def cases(sid,branches,count):
    result=[NOTES[sid],'库级只比较预置名称和属性，不创建、修改或删除库。' if sid==D else '先核两个专用库均为空，初始对象数为 0。']
    diag='\nSHOW WARNINGS;'
    for i in range(1,count+1):
        if sid==V and i==3:
            result.append(None)
            continue
        head,sql=branches[f'{sid}#B{i}']['next_check'].split('\x60\x60\x60sql\n')
        sql='\n'.join(x for x in sql.splitlines() if not x.startswith('-- 独立场景'))
        if sid==D and i==1:
            head=head.replace('COLLATE 若与默认不同才显示（省略时按默认规则，不要求必现）','记录 COLLATE 的显示或省略，按 B2 核实际排序规则，不从是否为默认值推断显示方式')
            anchor='SHOW CREATE DATABASE IF NOT EXISTS e18db;'+diag
            sql=sql.replace(anchor,anchor+'\nSHOW CREATE SCHEMA IF NOT EXISTS e18db;'+diag)
            sql=sql.replace('SHOW CREATE DATABASE e18db WHERE 1=1;'+diag,'SHOW CREATE DATABASE e18db WHERE 1=1;'+diag+'\nSHOW CREATE DATABASE e18db;'+diag)
        if sid==D and i==2:
            sql=sql.replace('SELECT SCHEMA_NAME, DEFAULT_CHARACTER_SET_NAME','SELECT CATALOG_NAME, SCHEMA_NAME, DEFAULT_CHARACTER_SET_NAME').replace('SELECT SCHEMA_NAME, OPTIONS','SELECT CATALOG_NAME, SCHEMA_NAME, OPTIONS')
            head=head.replace('OPTIONS 为空串','OPTIONS 按实际记录，R4 #33 为空串')
        if sid==D and i==3:
            head=head.replace('原值未保存/设置失败则标不适用并记录恢复失败，不声称已恢复','原值未保存时不修改。已有改动时按保存值恢复并核实')
        if sid==V and i==1:
            anchor='SHOW CREATE VIEW e18db.v;'+diag
            sql=sql.replace(anchor,anchor+'\nSHOW CREATE VIEW v;'+diag+'\nSHOW CREATE VIEW V;'+diag,1)
            sql=sql.replace('SELECT * FROM e18db.v_dep;','SELECT id FROM e18db.v_dep ORDER BY id;')
            head+='比较限定名和未限定名。大写 V 依赖 lower_case_table_names，若区分大小写且仅存在 v，则预测 1146。引用开关只对普通标识符核变化。失效前后使用同一投影。\n'
        if sid==V and i==2:
            head=head.replace('原模式非 ANSI_QUOTES 才适用','原模式非 ANSI_QUOTES 且引用开关为 1 才核对两种输出引号')
        if sid==V and i==4:
            sql=sql.replace('SELECT id,a FROM e18db.v;','SELECT id,a FROM e18db.v ORDER BY id;')
            head=head.replace('SHOW 可直接比 ALGORITHM/SECURITY/CHECK 摘要，IS_UPDATABLE 为 I_S 独有','SHOW 与六列投影对比安全类型和检查选项。ALGORITHM 仅查 SHOW，IS_UPDATABLE 仅查 I_S')
        result.append(head+'\x60\x60\x60sql\n'+sql)
    return result
