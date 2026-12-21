"""Read W02F examples and bind section numbers by node, never by array position."""
import json
import re

# Scope of the document check only. No SQL outcome is implied.
REVIEWED = {
    '15.1-CREATE-TABLE': ('分区和列数边界', 'partitioning-limitations column-count-limit'),
    '15.1-FOREIGN-KEY': ('父表权限和受限记录', 'create-table-foreign-keys'),
    '15.1-CREATE-VIEW': ('建视图和替换视图的权限', 'create-view'),
    '15.2-INSERT': ('写入与冲突更新的权限', 'insert'),
    '15.2-UPDATE': ('分区与别名顺序', 'join update'),
    '15.2-UPDATE-MULTI-TABLE': ('分区与别名顺序', 'join update'),
    '15.2-SELECT-WINDOW': ('默认帧和 B2 证据范围', 'window-functions-frames'),
    '15.2-SELECT-LOCKING-READ': ('8.0.22 锁定读权限', 'innodb-locking-reads'),
    '15.2-IN-SUBQUERY': ('标量 NOT IN 的 NULL 与空集', 'all-subqueries'),
}
SCOPE = {
    '15.1-CREATE-INDEX#B1': 'B/create-index.json 第 83 步只断言重名错误 1061。首次创建与元数据另查。',
    '15.2-SELECT-WINDOW#B2': 'R1/B-query/window-unknown-name.json 第 6 步只断言未定义窗口错误 3579。正例等价性待验证。',
    '15.2-INSERT-ON-DUPLICATE-KEY-UPDATE#B1': 'R1/E-dml/r1-insert-odku.json 第 18 步只断言成功码。行值和影响行数须另设断言。',
}

def permission(key, module):
    # Review prompts for the chosen path, never a complete grant matrix.
    if module == 'DQL':
        if key == 'SELECT-LOCKING-READ':
            return '8.0.22 起 FOR SHARE 只需 SELECT。FOR UPDATE 还需 DELETE、LOCK TABLES、UPDATE 至少一项。用显式事务观察锁释放。'
        if key == 'SELECT-INTO':
            return '核对源列读取权限。文件输出另核 FILE、服务器目录与 secure_file_priv，变量赋值不走文件路径。'
        return '访问表时核对所读列的 SELECT。若嵌入写语句或调用例程，另核外层操作和例程权限。'
    if module == 'DML':
        if key.startswith('INSERT'):
            return '核对目标 INSERT 和来源 SELECT。冲突更新另核被改列 UPDATE 及只读列 SELECT。'
        if key.startswith(('UPDATE','DELETE')):
            return '逐表核对目标 '+key.split('-')[0]+' 和只读列 SELECT。先确认匹配行与实际修改范围。'
        return {
            'CALL':'核对例程 EXECUTE、SQL SECURITY 和例程体访问对象的权限。',
            'DO':'逐个检查表达式引用的对象与函数调用权限，留意函数副作用。',
            'HANDLER':'核对目标表 SELECT 和同一会话内句柄的生命周期。',
            'REPLACE':'核对目标 INSERT、DELETE 和来源读取权限，检查唯一键冲突时的删除影响。',
            'IMPORT-TABLE':'核对目标建表权限、FILE 和服务器可访问的文件目录。',
            'LOAD-DATA':'核对 INSERT 和 REPLACE 路径的 DELETE。区分服务端 FILE 与 LOCAL 的客户端文件访问。',
            'LOAD-XML':'核对 INSERT、冲突处理和文件访问权限。区分 LOCAL 与服务端读取。',
        }[key]
    if key == 'FOREIGN-KEY':
        return '核对子表建表或改表权限。建立外键还需父表 REFERENCES。'
    if key == 'CREATE-VIEW':
        return '核对 CREATE VIEW、投影列权限和其他引用列的 SELECT。OR REPLACE 还需 DROP，另核 DEFINER。'
    if key in ('CREATE-INDEX','DROP-INDEX'):
        return '核对目标表 INDEX。内联定义和 ALTER 入口按宿主语句另核。'
    if key in ('GENERATED-COLUMN','AUTO-INCREMENT','CHECK','ATOMIC-DDL'):
        return '按宿主 DDL 核对目标对象的创建或变更权限，写入对照另核 DML 权限。'
    if key in ('CREATE-TABLE-LIKE','CREATE-TABLE-SELECT'):
        return '分别核对目标建表和源表读取权限，涉及写入时另核目标 INSERT。'
    if key in ('ALTER-TABLE','ALTER-TABLE-PARTITION','RENAME-TABLE'):
        return '核对原表变更权限，逐项确认新表名、数据迁移及分区维护所需权限。'
    if key == 'CREATE-TEMPORARY-TABLE':
        return '核对目标库 CREATE TEMPORARY TABLES，并确认临时表所属会话。'
    if key in ('CREATE-TRIGGER','DROP-TRIGGER'):
        return '核对目标表 TRIGGER、定义者与触发体访问的对象。'
    return '按 '+key.replace('-', ' ')+' 对应手册核对目标对象与作用域所需权限，具体授权组合待核实。'

def metadata(row, module, sections, other):
    sid = row['id']
    key = sid.split('-', 1)[1]
    gaps = list(dict.fromkeys(row['omissions']))
    if sid in other:
        risk = other[sid]['risk']
        if other[sid]['blocked_count']:
            gaps.append(f"W02F 自报 {other[sid]['blocked_count']} 项环境阻塞，未独立验证。")
    elif module == 'DDL':
        risk = '高' if key.startswith(('DROP-', 'ALTER-', 'RENAME-', 'TRUNCATE-')) or key in (
            'FOREIGN-KEY','CREATE-TABLE-SELECT','CREATE-FUNCTION-LOADABLE','CREATE-EVENT','CREATE-SERVER') else '中'
    elif module == 'DML':
        risk = '中' if key.startswith('INSERT') or key in ('HANDLER','DO') else '高'
    elif module == 'DQL':
        risk = '高' if key in ('SELECT-INTO','SCALAR-SUBQUERY','VALUES') else (
            '中' if key in ('SELECT-LOCKING-READ','WITH-RECURSIVE') else '低')
    else:
        risk = '高' if key.startswith(('XA-', 'LOCK-')) else '中'
    scope, nodes = REVIEWED.get(sid, ('',''))
    return dict(module=module, risk=risk, gaps=gaps, status='document_checked' if scope else 'document_draft',
                checked_scope=scope, checked_sections={n:sections[n] for n in nodes.split()},
                permission_precheck=permission(key,module) if module in ('DDL','DML','DQL') else None,
                branch_notes={b['branch_id']:SCOPE[b['branch_id']] for b in row['branches'] if b['branch_id'] in SCOPE})

def preflight(meta):
    if not meta['permission_precheck']:
        return []
    note = {'高':'仅在可丢弃的隔离环境评估，受限用例排除出普通回归。',
            '中':'先确认写入、锁或资源影响及清理方式。','低':'按只读示例评估，组合其他语句后重新判断。'}
    out = ['## 风险与权限前提','',f"**{meta['module']} · {meta['risk']}风险**　{note[meta['risk']]}",
           '',meta['permission_precheck'],'']
    if meta['checked_scope']:
        refs = ' · '.join(f'[{sec} {node}](https://dev.mysql.com/doc/refman/8.0/en/{node}.html)'
                          for node,sec in meta['checked_sections'].items())
        out += ['文档已抽查　'+meta['checked_scope']+'。其余内容仍为初稿。','',refs,'']
    return out

def option_text(value):
    # The W00 option schema has no per-option proof binding. Preserve negative wording.
    value = re.sub(r'(?<![未待无])(?:已)?实测', 'W00 记录（未重跑）', value)
    return re.sub(r'(?<=[一-龥])W00 记录', ' W00 记录', value)

def gap_text(value):
    value = option_text(value)
    if '已由 B2 验证' in value and '；' not in value:
        return '待核对 W00 的 B2 记录与具体判据是否一致。'+value.split('已由')[0]
    if '已由 B2 验证' in value or '已验证' in value:
        value = '；'.join(part for part in value.split('；') if '已由 B2 验证' not in part and '已验证' not in part) or value.split('，但')[-1]
    return value

GROUPS = {'复制':'replication','预处理':'prepare','复合语句':'compound','管理':'admin','工具':'tools'}

NOTES = {
    '15.5-PREPARE': '8.0.22 起参数类型通常在准备时确定，重新准备时可变化。参数标记只能放在值位置。比较 SELECT ? + 1 与含引号的问号，区分数据和标识符。',
    '15.5-EXECUTE': 'USING 传入当前会话用户变量，数量须与参数标记一致。对照类型转换、重新准备和参数个数不匹配，不能假设类型不同必失败。',
    '15.5-DEALLOCATE-PREPARE': '分别观察显式释放、同名重新准备失败以及断线后的句柄。区分 SQL 语句名和原生协议的 statement ID。',
    '15.6-SIGNAL': '可在顶层单独发 SIGNAL SQLSTATE \'45000\'。命名条件另需处于声明作用域。对比顶层信号和处理器捕获。',
    '15.6-GET-DIAGNOSTICS': 'GET CURRENT DIAGNOSTICS 可在处理器外及顶层使用。GET STACKED DIAGNOSTICS 仅限活动的条件处理器。信息项必须有接收变量。',
    '15.6-RESIGNAL': '依赖活动的条件处理器。比较直接传播和修改 MESSAGE_TEXT，另测没有活动处理器的反例。',
    '15.6-RETURN': 'RETURN 用于存储函数，RETURNS 声明返回类型。DETERMINISTIC 是例子的选择。另核二进制日志、函数特征与权限限制。',
    '15.4-CHANGE-MASTER-TO': '8.0.22 使用 CHANGE MASTER TO。CHANGE REPLICATION SOURCE TO 从 8.0.23 起使用。不要按 SOURCE 前缀整体排除选项，SOURCE_CONNECTION_AUTO_FAILOVER 在 8.0.22 已引入。',
    '15.4-START-REPLICA': '8.0.22 使用 START REPLICA，保留弃用别名 START SLAVE。UNTIL 可用文件位置或 GTID 等条件，文件位置在目标版本用 MASTER_LOG_FILE 和 MASTER_LOG_POS。',
    '15.8-EXPLAIN': 'EXPLAIN ANALYZE 会实际执行被分析的语句。8.0.22 仅支持 TREE 输出。要查看普通计划可用 EXPLAIN FORMAT=JSON SELECT 1。不要将 ANALYZE 当作无副作用的预览。',
    '15.8-DESCRIBE': 'DESCRIBE 和 DESC 也可用于解释查询。若使用 ANALYZE，须按实际执行评估影响。',
    '15.7-SET': '区分用户变量、系统变量、程序局部变量。检查会话、全局与持久化范围，切勿在共用环境尝试持久化变更。'
}
CONTEXT = {
    '复制':'仅限隔离拓扑。先区分源端、副本、通道和线程状态。涉及清理日志、重置状态或重配连接时有丢失数据或复制中断风险。',
    '管理':'先核对象、权限、作用范围与对其他会话的影响。账户、服务、组件和持久化变更只作示意。查询结果可能包含敏感配置，回传前脱敏。',
    '复合语句':'先确定合法宿主和声明作用域。DELIMITER 属于客户端命令。SIGNAL 与 GET CURRENT DIAGNOSTICS 可单独发送，不能把这个例外推广到控制流片段。',
    '预处理':'SQL 级预处理在同一连接内按名称引用。不能将这些例子视为原生协议参数绑定的验证。',
    '工具':'检查当前库、对象可见性和权限，区分查看元数据、生成计划与实际执行。'
}

def load(root, rows):
    base = root/'breadth-work/w02f'
    if not (base/'index.jsonl').is_file():
        return {}
    lookup = {r['node']:r['section'] for r in map(json.loads,(root/'breadth-8022/data/sections.jsonl').read_text().splitlines())}
    old = {r['id']:r for r in rows if r['kind']=='statement' and r['category'] in GROUPS}
    result = {}
    # W02F changed after the original reading review. Keep the accepted examples
    # fixed until the deferred statement groups are individually reviewed.
    examples = json.loads((root/'reviews/breadth-8022/W02F/reading-examples-1825.json').read_text())
    assert set(examples)==set(old)
    for row in map(json.loads,(base/'index.jsonl').read_text().splitlines()):
        key = row['id']
        entry = old[key]
        assert key not in result and row['version']==entry['target']=='8.0.22'
        assert row['category']==entry['category'] and row['aliases']==entry['aliases']
        assert row['path']==GROUPS[row['category']]+'/'+key+'.md'
        example=examples[key]
        if key=='15.6-GET-DIAGNOSTICS':
            entry['form']='GET [CURRENT | STACKED] DIAGNOSTICS target = {NUMBER | ROW_COUNT} [, ...]\nGET [CURRENT | STACKED] DIAGNOSTICS CONDITION condition_number target = item [, ...]'
            example="-- 在同一会话中，紧跟待诊断语句\nGET CURRENT DIAGNOSTICS @n = NUMBER, @rc = ROW_COUNT;\n-- 仅当 @n > 0 时读取第一条条件\nGET CURRENT DIAGNOSTICS CONDITION 1 @msg = MESSAGE_TEXT;"
        if key=='15.4-START-REPLICA':
            entry['version_limits']=[v.replace('UNTIL 只支持 MASTER_LOG_FILE/MASTER_LOG_POS','UNTIL 指定源日志文件位置使用 MASTER_LOG_FILE/MASTER_LOG_POS') for v in entry['version_limits']]
        sections={node:lookup[node] for node in row['nodes']}
        assert set(sections.values())==set(row['sections'])
        item=dict(source='breadth-work/w02f/'+row['path'],sections=sections,status='document_only',
                  context=CONTEXT[row['category']],observation=NOTES.get(key,entry['check']),example=example,
                  example_source='reviews/breadth-8022/W02F/reading-examples-1825.json',
                  risk=row['risk'],blocked_count=row['blocked_count'])
        result[key]=item
    assert set(result)==set(old)
    return result

def render(item):
    return ['## 使用条件与示例','',item['context'],'',item['observation'],'',
            '以下是 W02F 的文档示例或审阅后的改写，含准备条件、占位符或反例。未执行，请勿批量运行。','',
            '```text',item['example'],'```','','手册定位　'+' · '.join(f"[{section} {name}](https://dev.mysql.com/doc/refman/8.0/en/{name}.html)" for name,section in item['sections'].items()),'']
