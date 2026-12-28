"""E16R1. Only render existing observations and unexecuted examples."""
import json
from functools import lru_cache

DIGEST='704ff70d171ce7d16e7084520345f65c99c709b5e4f1cbb6a81d2409c21ab827'
T='15.7-SHOW-TABLES'
C='15.7-SHOW-COLUMNS'
NOTES={
 T:'普通输出按动态列头取名，FULL 多 Table_type。按对象名核集合，另外检查行数与重复。临时表须在创建连接证明存在。仅 B6 和 B7 各有一个历史错误码判据。',
 C:'对比 Field、Type、Null、Key、Default、Extra。FULL 在 Type 后插入 Collation，末尾追加 Privileges 和 Comment。扩展内部列单列，用户不可见列从 8.0.23 起另论。无绑定判据。'}
HOME=['# MySQL 8.0.22 · 表与列元数据','',
 '2 主题 12 分支。8 observed、2 pending、2 behavior。11 组独立设计未执行。权限只作前提。','',
 '[主题](index.jsonl) · [分支和历史步骤](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E16R1/assessment.md)','',
 '查对象先看 TABLES B1，模式与条件看 B2–B3，库名与特殊对象看 B4–B5，无默认库与语法负例看 B6–B7。列的限定名、输出修饰、过滤和对象差异依次见 COLUMNS B1–B4，权限缺口见 B5。','']
CROSS=['## 交叉核对','',
 '固定库和可见范围，用对象名关联 TABLE_NAME，FULL 类型对 TABLE_TYPE。列按库、表、Field 关联 COLUMN_NAME。以 ORDINAL_POSITION 核用户列顺序。Type 对 COLUMN_TYPE，Null 对 IS_NULLABLE，Key 对 COLUMN_KEY，Default 对 COLUMN_DEFAULT，Extra 对 EXTRA。FULL 另核 COLLATION_NAME 和 COLUMN_COMMENT。权限值省略。保留 SQL NULL、空串和文本 NULL 的差异。先报两侧独有键、重复键，再报同键属性差。过滤先从完整列表算命中集。视图按投影核对，临时表和引擎内部列另取证。行数、空间等统计不作相等依据。','',
 '[表定义](../../ddl/15.1-CREATE-TABLE.md) · [视图与分区](../d01br1/README.md) · [字符集与排序规则](../e15r1/README.md)']
RULE=('MySQL 8.0.22。每组预置 e16db、e16db2 两个专用可见空库，元数据完整可见，无并发变更。预检库数须为 2、对象数为 0。'
      '负例所用 nosuchdb、nosuchtbl 和 NOSUCHFUNC 必须确认不存在，仅不可见不足以证明不存在。默认库核 e16db，TABLES B6 的 c1 除外。'
      '大小写、转义、类型名和返回列头先按环境核实，历史大小写计数以原配置为限。所有新预期均未绑定。每句保存原返回及列头，紧接同连接读一次诊断。'
      '预期错误后核下一独立读回，其他异常停止并仅清理本组成功创建的对象，分别核两库残留为 0，最后关闭专用连接。')
HISTORY={}
GAPS={C+'#B5':'仅保留脱敏历史。过程调用与直接查询的可见范围尚未系统核对，不设计权限操作。'}
SUMMARY={
 T:['R6/show-tables #12、13 均为六行，后者多类型列。#34、35 不足以独立证明临时表存在。',
    'R6/show-tables #19–25 分别有 5、5、3、2、1、0、6 行。结合实际名称、转义和 lower_case_table_names 解读。',
    '动态表名列和 FULL 类型列分别匹配。同名对象在不同运行中须重建各自初态。',
    'show-tables3 #18 的 FROM D 返回 Tables_in_d，不能用传入名直接拼列头。',
    '普通命名表不能证明失败 ALTER 遗留的内部对象可见。',
    '仅 show-tables #41 c2 绑定 1046。#42 未绑定。权限范围未核。',
    '仅 show-tables #38 c1 绑定 1064。#39 未绑定。#29 含 LIMIT，不能据此排除 WHERE。'],
 C:['R4/show-columns #9、10 都为八行六列。另库同名表按限定名分开。',
    'R4/show-columns #11–14 分别为 8×9、10×6、10×9 和 1064。#37–39 无主键样本另看。G2 的 MyISAM 对照只限对应定义，不能推广到所有引擎。',
    '各运行的谓词在其原表上观察，不能直接用来预测新表的匹配数。',
    'R4/show-columns #40 的 q 为 int，Null 为 YES，Key 为空串，Default 为 SQL NULL，Extra 为文本 NULL。新临时表须另核。',
    GAPS[C+'#B5']]}
def revise(sid,line):
    if line.startswith(('- 已实测（G7）','- 用列级权限账号','- 与 DEFINER','| 权限 |')):
        return '- 可见范围需要独立前提，本批没有绑定权限判据。' if not line.startswith('|') else '| 权限 | 仅前提 | 历史脱敏 | 缺口 | 不推断实际授权 |'
    if line.startswith('- 已实测（G2）：MyISAM'):
        return '- G2 的 MyISAM 样本未追加内部列，InnoDB 样本另核。'
    return (line.replace('权限分支用 DEFINER 过程间接验证','权限只保留脱敏历史')
            .replace('表名列比较不区分大小写，Table_type 区分大小写','分别核对两列的大小写行为，仅限原配置')
            .replace('列名匹配大小写不敏感','原样本的列名匹配不区分大小写')
            .replace('无主键表再加 DB_ROW_ID','原无主键且无合适唯一键样本再加 DB_ROW_ID'))
@lru_cache(None)
def read(path):
    return {x['seq']:x for x in json.loads(path.read_text())['steps']}
def history(root,sid,i,hist):
    parts=[SUMMARY[sid][i-1]]
    def encode(x):
        return json.dumps(x,ensure_ascii=False,separators=(',',':'))
    for ref in hist['steps']:
        run,n=ref['run'],ref['seq']
        s=read(root/'sprint8022'/run)[n]
        assert s['conn']==ref['conn']
        kind='仅绑定错误码' if ref['bound'] else '未绑定'
        prefix=f"\x60{run}#{n}\x60({s['conn']}) {kind} errno={s['errno']}"
        if (sid==C and i==5) or 'priv' in run or 'batch7' in run or 'privileges' in s['sql'].lower():
            parts.append(prefix+'（其余省略）')
            continue
        cols=s['columns'] or []
        rows=s['rows']
        if 'Privileges' in cols:
            rows=[['〔省略〕' if c=='Privileges' else v for c,v in zip(cols,row)] for row in rows]
        data='无行集' if rows is None else f'列={encode(cols)} 行={encode(rows)}'
        parts.append(prefix+f" 诊断级别和代码={encode([w[:2] for w in s['warnings']])} \x60\x60 {s['sql']} \x60\x60 "+data)
    return '；'.join(parts)
def cases(sid,branches,count):
    out=[NOTES[sid],'每个分支单独初始化，预期只针对该分支的表定义。']
    diag='SHOW WARNINGS;'
    for i in range(1,count+1):
        if sid==C and i==5:
            out.append(None)
            continue
        s=branches[f'{sid}#B{i}']['next_check']
        s=(s.replace('IS NULL 命中 id,c（2）','IS NULL 命中 id,b,c（3）')
           .replace("='YES' 命中 b（1）","='YES' 命中 b,c（2）")
           .replace("='' 命中 a,c（2）","='' 命中 a,b,c（3）")
           .replace('b VARCHAR(20) COLLATE','b VARCHAR(20) CHARACTER SET utf8mb4 COLLATE')
           .replace('Extra 为文本 NULL（**新表按实际记录；历史 #40 仅作对照，不直接套用**）','Extra 独立记录，不套用历史 #40')
           .replace('仅绑定错误码','历史 #41 仅绑定错误码').replace('仅绑定 errno=1064','历史 #38 仅绑定 errno=1064')
           .replace('=T1 1','原配置下 =T1 1').replace('预置含 x 表','预置仅含 x 表'))
        head,block=s.split('\x60\x60\x60sql\n')
        lines=block.split('\x60\x60\x60')[0].strip().splitlines()
        # Keep one diagnostic per instruction, also for independent reads.
        result=[]
        def add(line):
            result.extend([line,diag])
        first=True
        for line in lines:
            if line==diag or not line.strip() or line.startswith('-- 独立场景'):continue
            if line.startswith('--'):
                result.append(line)
                continue
            if line.startswith('DROP ') and first:
                if sid==C:
                    add("SELECT TABLE_SCHEMA, TABLE_NAME, ORDINAL_POSITION, COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_KEY, COLUMN_DEFAULT, EXTRA, COLLATION_NAME, COLUMN_COMMENT FROM information_schema.COLUMNS WHERE TABLE_SCHEMA IN ('e16db','e16db2') ORDER BY TABLE_SCHEMA,TABLE_NAME,ORDINAL_POSITION;")
                else:
                    add("SELECT TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE FROM information_schema.TABLES WHERE TABLE_SCHEMA IN ('e16db','e16db2') ORDER BY TABLE_SCHEMA,TABLE_NAME;")
                first=False
            if 'FROM \x60e16db-2\x60' in line:
                add("SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA='e16db-2';")
                result.append('-- 只有预置库可见且仅含 x 时执行下一对语句，否则跳过。')
            add(line)
            if line.startswith('SELECT COUNT(*) FROM information_schema.SCHEMATA') and 'nosuchdb' in s:
                add("SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='nosuchdb';")
            if line=='DROP TEMPORARY TABLE e16db.tmp1;':
                result.append('-- 同连接预期 1146，核实临时表已清理。')
                add('SHOW CREATE TABLE e16db.tmp1;')
        assert not first
        add("SELECT TABLE_SCHEMA,TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA IN ('e16db','e16db2');")
        if sid==T and i==3:
            head+='恒真时核 t1 和 v1，FULL 分别为 BASE TABLE 和 VIEW。大小写计数限与历史配置相同的环境。\n'
        if sid==C and i==3:
            head+='对照用户列 id、a、b、c，按 Field 匹配，另核顺序。Key 为空串与 Default 为 SQL NULL 分开判读。\n'
        out.append(head+'\x60\x60\x60sql\n'+'\n'.join(result)+'\n\x60\x60\x60')
    return out
