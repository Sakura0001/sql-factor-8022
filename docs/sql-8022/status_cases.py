"""Reviewed SHOW TABLE STATUS examples and scoped, redacted historical data."""
import json
from metadata_cases import read

DIGEST='62c045892ecefb5e15243f6b4946fc2ba4107676c7cc0eea9c6caee79e0d71cf'
T='15.7-SHOW-TABLE-STATUS'
NOTES={T:'按库名与 Name 对账。Rows 和 Auto_increment 可能滞后，按独立 COUNT、MAX 和主键集核对实际数据。5 分支均为历史观察，无绑定判据。'}
HISTORY={}
GAPS={T+'#B5':'仅脱敏结果形状，不能从两次调用推断直接查询的权限规则。无新设计。'}
RULE=('MySQL 8.0.22。每组预置两个独占空库，可完整查看元数据，确认缺库确实不存在。预检库数 2、缺库数和对象数均为 0。'
      '专用新会话、无活动事务、无并发写入。记录实际引擎和环境。不符预期停组，只清理本组成功创建的对象，先视图后表，临时表另核。'
      '每句先记返回、列名、完整行或错误，再在同连接立即取一次诊断。负例后另读回。结束核空库并断开。')
FIELDS=[
 ('Name','TABLE_NAME','同库内的对象键，另核重复与缺失'),
 ('Engine','ENGINE','存储引擎，v1 的值为 SQL NULL'),
 ('Version','VERSION','格式字段，不能用作服务器版本号'),
 ('Row_format','ROW_FORMAT','实际行格式，压缩设置另核'),
 ('Rows','TABLE_ROWS','InnoDB 估计行数，和实际计数分列'),
 ('Avg_row_length','AVG_ROW_LENGTH','平均行长，记录采样时点'),
 ('Data_length','DATA_LENGTH','数据长度，按引擎解释'),
 ('Max_data_length','MAX_DATA_LENGTH','最大数据长度，按引擎解释'),
 ('Index_length','INDEX_LENGTH','索引长度，按引擎解释'),
 ('Data_free','DATA_FREE','空闲空间，不固定为零'),
 ('Auto_increment','AUTO_INCREMENT','报告的下一自增值，可能滞后'),
 ('Create_time','CREATE_TIME','创建时间，记录会话时区'),
 ('Update_time','UPDATE_TIME','更新时间，可空或滞后'),
 ('Check_time','CHECK_TIME','检查时间，可空，核检查前后'),
 ('Collation','TABLE_COLLATION','表默认排序规则，另核列级设置'),
 ('Checksum','CHECKSUM','元数据校验和，与 CHECKSUM TABLE 分开读'),
 ('Create_options','CREATE_OPTIONS','建表选项，配合实际行格式检查'),
 ('Comment','TABLE_COMMENT','注释，v1 样本为 VIEW')]
HOME=['# MySQL 8.0.22 · SHOW TABLE STATUS','',
      '[主题](index.jsonl) · [分支与历史](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E17R1/assessment.md)','',
      'B1 查库、视图、分区与临时表，B2 看 LIKE 与 WHERE，B3 对照统计缓存，B4 对照写入、截断、分析与校验和。B5 仅保留脱敏缺口。4 组新设计未执行。','']
CROSS=['## 按输出顺序核对 18 列','','| SHOW | INFORMATION_SCHEMA.TABLES | 检查范围 |','|---|---|---|',
       *[f'| {k} | {v} | {note} |' for k,v,note in FIELDS],'',
       '按库和对象名分组。先报重复键，再算两侧独有键，最后核同键属性，区分 SQL NULL、空串和 0。统计和时间另记会话、采样条件及前后变化。视图列入两侧。临时表在创建连接直接核查。分区行按库、表及分区名单独比，禁止将分区值与表级值相加。','',
       '[表与列元数据](../e16r1/README.md) · [视图和分区](../d01br1/README.md) · [截断与自增](../d01cr1/topics/15.1-TRUNCATE-TABLE.md)']
SUMMARY=[
 'R5/show-table-status #48、49 键集合相同，均有 v1。#49 只取了 13 列。#55 的字段清单含 VERSION，仅补充上下文，不计入映射。#52 有三个分区。系统元数据只记形状。',
 'R5 主运行 #23 有八行。extra #20 和 #21 分别观察 Rows 未加和加反引号的结果，不能据前者否定 WHERE。',
 'R5 extra #7、10 实际计数和最大值由 3/3 变为 1/1。#11、13 的 Rows 和 Auto_increment 从 3/4 到 1/2。G2 #73 到 #76 之间还有写入与 ANALYZE，不能单独归因于设置。',
 'R5 主运行 #38、40、42、44、46 展示值均为 3/4。#58 校验结果为 0，#59 的 Checksum 为 SQL NULL。G2 #66、67、69 各返回一行，其中 Rows 为 0。',
 GAPS[T+'#B5']]
def history(root,sid,i,hist):
    parts=[SUMMARY[i-1]]
    def dump(x):
        return json.dumps(x,ensure_ascii=False,separators=(',',':'))
    for ref in hist['steps']:
        f,n=ref['run'],ref['seq']
        x=read(root/'sprint8022'/f)[n]
        assert not ref['bound'] and x['conn']==ref['conn']
        prefix=f"\x60{f}#{n}\x60({x['conn']}) 未绑定 errno={x['errno']}"
        rows=x['rows']
        if i==5 or f.endswith('/env-baseline.json') or (f.endswith('/show-table-status.json') and n in (50,51)):
            info='仅保留定位' if rows is None else f'脱敏行数={len(rows)}'
            parts.append(prefix+' '+info)
            continue
        info='无行集' if rows is None else f"列={dump(x['columns'])} 行={dump(rows)}"
        parts.append(prefix+f" 诊断={dump([w[:2] for w in x['warnings']])} \x60\x60 {x['sql']} \x60\x60 "+info)
    return '；'.join(parts)
def revise(sid,line):
    if line=='SHOW TABLE STATUS [FROM 库] [LIKE 模式 或 WHERE 条件]':
        return "SHOW TABLE STATUS [{FROM | IN} db_name] [LIKE 'pattern' | WHERE expr]"
    if '按调用者的表权限' in line or '按表权限过滤行' in line:
        return '- B5 只有脱敏结果形状，权限边界未核。'
    if 'ANALYZE TABLE 会刷新' in line or 'ANALYZE 后 Rows 从' in line:
        return '- G2 #73 到 #76 的 Rows 从 100 变为 200，期间发生插入和 ANALYZE，未隔离单一影响。'
    if '实测 SHOW TABLE STATUS FROM information_schema' in line:
        return '- 系统对象仅保留结果形状，统计字段不在本批判据内。'
    return (line.replace('非 root 账户','权限前提与脱敏缺口')
            .replace('已实测（G6）','G2 样本观察').replace('8.0.22 实测：MyISAM','8.0.22 样本观察：MyISAM')
            .replace('视图行除 Name/Create_time/Comment 外为 NULL','视图按实际列检查 Engine 和 Comment')
            .replace('对照（同名列）','对照（按列映射）'))
def cases(sid,branches,count):
    out=[NOTES[sid],'独立设计，预期均须实测。']
    for i in range(1,5):
        s=branches[f'{sid}#B{i}']['next_check']
        h,sql=s.split('\x60\x60\x60sql\n')
        sql='\n'.join(x for x in sql.splitlines() if not x.startswith('-- 独立场景'))
        if i==2:
            h=h.replace('t_innodb,t_myisam,t_1,t_comp（4）','t_innodb,t_myisam,t_1,tx1,t_comp（5）')
            h+=('下划线匹配任意单个字符，tx1 的 x 也匹配。反斜线对照先核转义模式。'
                '记录两边按 Name 筛选的集合，检查缺失与多出项，统计变化另列。'
                '要求引擎和表空间支持压缩，先核实际行格式。创建失败则停组并清理，不能继续断言五表。若仅行格式退化，压缩特例标不适用。\n')
            sql=sql.replace('@@collation_server;', '@@collation_server, @@character_set_connection, @@collation_connection;')
        if i in (3,4):
            h+='计数与 MAX 的具体预期限定全新表从 1 开始，步长及偏移均为 1，初始键集为 1、2、3。先核环境和首批实际 id，不符则停止该对照。TRUNCATE 后重新生成的首个 id 预期为 1，缓存的 Auto_increment 另记。\n'
            sql=sql.replace('@@collation_server;','@@collation_server, @@auto_increment_increment, @@auto_increment_offset;')
            tab='t' if i==3 else 't_innodb'
            insert=f"INSERT INTO e17db.{tab}(v) VALUES ('a'),('b'),('c');\nSHOW WARNINGS;"
            assert insert in sql
            sql=sql.replace(insert,insert+f'\nSELECT id FROM e17db.{tab} ORDER BY id;\nSHOW WARNINGS;')
        if i==3:
            sql=sql.replace('SELECT @@information_schema_stats_expiry, @@innodb_stats_persistent','SELECT @saved_expiry, @@information_schema_stats_expiry, @@innodb_stats_persistent')
            h+='若已成功修改一次，即使后续设置或读回失败，也应按已保存的原值尝试恢复并核对。恢复异常单独记录，断开连接，不复用。\n'
        if i==4:
            h=h.replace('MAX=4（按自增前提记录）','MAX=1（按自增前提核对）')
        out.append(h+'\x60\x60\x60sql\n'+sql)
    return out+[None]
