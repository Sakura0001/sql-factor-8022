"""Render the W00 statement catalog with reviewed W02 document supplements offline."""
import core_notes
import query_review
import subquery_review
import set_review
import mechanism_review
import extension_review
import query_pairs
import tx_notes
import ddl_topics
import statement_notes
import simple_reading
import combo_review
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'breadth-8022/tools'))
try:
    import expectations
finally:
    sys.path.pop(0)
query_cases=query_pairs.collect(ROOT)
tx_cases=tx_notes.collect(ROOT)
crosscut={'15.2-INSERT-SELECT','15.2-UPDATE','15.2-DELETE','15.2-DERIVED-TABLE','15.2-WITH','15.1-CREATE-TEMPORARY-TABLE'}
source = ROOT / 'breadth-8022/data/catalog.jsonl'
groups = {'DDL':'ddl', 'DML':'dml', '事务与锁':'tx'}
rows = [json.loads(line) for line in source.read_text(encoding='utf8').splitlines()]
catalog = rows
# A name inventory for model lookup while W03 signature notes are pending.
function_names=[]
for r in rows:
    if r['kind']!='function':
        continue
    assert r['target']=='8.0.22' and r['verification']=='prepare_only'
    assert not r['prepare']['executed'] and r['prepare']['prepare_errno']==0
    function_names.append({**{k:r[k] for k in ('id','name','category','target','help_id','manual_nodes')},
                           'search_terms':r['aliases'], 'status':'prepare_only',
                           'source':'breadth-8022/data/catalog.jsonl',
                           'manual_url':r['prepare']['manual_url']})
other=statement_notes.load(ROOT,rows)
if other:
    groups.update(statement_notes.GROUPS)
rows = [r for r in rows if r['kind']=='statement' and r['category'] in groups]
topics = {
    'SELECT 与连接': 'SELECT SELECT-INTO JOIN SELECT-WHERE SELECT-GROUP-BY SELECT-WINDOW SELECT-ORDER-BY-LIMIT SELECT-LOCKING-READ DUAL PARENTHESIZED-QUERY-EXPRESSIONS SET-OPERATIONS UNION TABLE VALUES WITH WITH-RECURSIVE',
    '子查询': 'SUBQUERIES SCALAR-SUBQUERY ROW-SUBQUERY IN-SUBQUERY QUANTIFIED-SUBQUERY EXISTS-SUBQUERY CORRELATED-SUBQUERY DERIVED-TABLE LATERAL-DERIVED-TABLE INSERT-SELECT',
    '事务与锁': 'START-TRANSACTION SET-TRANSACTION COMMIT ROLLBACK SAVEPOINT SELECT-LOCKING-READ LOCK-TABLES XA-START ATOMIC-DDL',
    '索引': 'CREATE-INDEX DROP-INDEX CREATE-TABLE ALTER-TABLE GENERATED-COLUMN',
    '分区': 'ALTER-TABLE-PARTITION CREATE-TABLE ALTER-TABLE INSERT UPDATE DELETE',
    '外键': 'FOREIGN-KEY CREATE-TABLE ALTER-TABLE CREATE-INDEX TRUNCATE-TABLE',
    '视图': 'CREATE-VIEW ALTER-VIEW DROP-VIEW SELECT',
    '相关对象': 'CHECK GENERATED-COLUMN CREATE-TEMPORARY-TABLE CREATE-TRIGGER DROP-TRIGGER CREATE-TABLESPACE'
}

if other:
    topics.update({
        '复制与通道':'CHANGE-MASTER-TO START-REPLICA STOP-REPLICA RESET-REPLICA SHOW-REPLICA-STATUS SHOW-REPLICAS',
        '预处理':'PREPARE EXECUTE DEALLOCATE-PREPARE',
        '程序与诊断':'BEGIN-END DECLARE-CURSOR DECLARE-HANDLER SIGNAL RESIGNAL GET-DIAGNOSTICS RETURN',
        '管理与工具':'SET SET-NAMES SHOW SHOW-WARNINGS EXPLAIN DESCRIBE HELP USE'
    })

def join(v):
    if isinstance(v,list):
        return '、'.join(map(str,v)) or '—'
    return str(v) if v is not None else '—'

def table(v):
    return join(v).replace('|',r'\|').replace('\n',' ')

def code(v):
    return '`` '+str(v).replace('\n',' ')+' ``'

def save(name,lines):
    path=HERE/name
    path.parent.mkdir(exist_ok=True)
    data=('\n'.join(lines).rstrip()+'\n').encode('utf8')
    if not path.exists() or path.read_bytes()!=data:
        path.write_bytes(data)

def link(r,prefix=''):
    return f"[{r['name']}]({prefix}{r['path']})"

ddl_source = ROOT/'breadth-work/w02ar2/data/branches.jsonl'
ddl={}
labels={'supported':'文档列出，未复测','version_excluded':'目标版本排除','parsed_ignored':'解析后忽略','engine_rejected':'引擎拒绝','internal_only':'内部专用','unsupported':'不支持'}
if ddl_source.exists():
    raw=ddl_source.read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    for line in raw.splitlines():
        b=json.loads(line)
        assert b['target']=='8.0.22'
        ddl.setdefault(b['entry_id'],[]).append(b)
    assert set(ddl)=={r['id'] for r in rows if r['category']=='DDL'}

def supplement(r):
    items=ddl.get(r['id'],[])
    if not items:
        return []
    out=['## DDL 写法增补','','来源为 W02AR2 工作稿。这里按手册整理用法和受限例子，状态来自文档判断。示例含占位符与负例，不能整段执行。','']
    for b in sorted(items,key=lambda item:item['status']!='supported'):
        out += ['### '+b['name'],'',
                '**'+labels.get(b['status'],'待核实')+'** · '+code(b['id'])+' · '+b['source_section']+' '+code(b['source_node']),'']
        if b['template']:
            out += [code(b['template']),'']
        for key,label in [('preconditions','前提'),('values','取值'),('default','默认'),('order','顺序'),('environment','适用环境'),('note','说明')]:
            if b.get(key) not in (None,[], ''):
                out.append('- '+label+'　'+join(b[key]))
        out+=['']
    return out

dml_root=ROOT/'breadth-work/w02b'
dml={}
if (dml_root/'index.jsonl').is_file():
    for line in (dml_root/'index.jsonl').read_text(encoding='utf8').splitlines():
        item=json.loads(line)
        if item['category']!='DML':
            continue
        assert item['version']=='8.0.22' and item['path']==f"dml/{item['id']}.md"
        dml[item['id']]=item
    assert set(dml)=={r['id'] for r in rows if r['category']=='DML'}

dml_notes={
    '15.2-UPDATE-MULTI-TABLE':'多表 UPDATE 可以在表引用上选择 PARTITION，不支持 ORDER BY 和 LIMIT。不要依赖多表赋值顺序。参见手册 update。',
    '15.2-DELETE-MULTI-TABLE':'多表 DELETE 可以在 FROM 的表引用上指定分区，每张表至多一处。不能使用 ORDER BY 和 LIMIT。参见手册 delete。',
    '15.2-INSERT-ON-DUPLICATE-KEY-UPDATE':'VALUES 或 SET 之后的行别名从 8.0.19 开始可用。8.0.20 起弃用的是更新表达式中的 VALUES(col)。参见手册 insert-on-duplicate。',
    '15.2-INSERT-SELECT':'普通表可以同时作为插入目标和外层 SELECT 的 FROM 表。注意目标表出现在子查询中的限制，以及临时表不能在同一语句中重复打开。参见手册 insert-select。',
    '15.2-UPDATE':'示例中若使用读取目标表的 CTE，需要另核实物化与合并条件，不保证能执行。',
    '15.2-DELETE':'示例中若使用读取目标表的 CTE，需要另核实物化与合并条件，不保证能执行。'
}
def dml_examples(r):
    item=dml.get(r['id'])
    if not item:
        return []
    body=(dml_root/item['path']).read_text(encoding='utf8')
    snippet=body.split('## 自写例子',1)[1].split('## 版本与待核实',1)[0].strip()
    assert snippet.startswith('```sql') and snippet.endswith('```')
    out=['## DML 写法对照','',
         '选自 W02B 的自编例子。各行可能需要不同表结构或会话条件，包含写操作和边界候选。尚未复测，请勿整段执行。','']
    if r['id'] in dml_notes:
        out+=['**使用条件**　'+dml_notes[r['id']],'']
    return out+[snippet,'']

def reviewed_core():
    result={}
    for batch,count in [('D01aR1',7),('D01bR1',7),('D01cR1',10),('D02aR1',6),('D02bR1',5),('D03aR1',7),('D03bR1',12),('D03cR1',6),('M1R1',9),('M2R1',10),('E01R1',7),('E02R1',3),('E03R1',2),('E04R1',3),('E05R1',2),('E06R1',3),('E07R1',3),('E08R1',3),('E09R1',2),('E10',1),('E11R1',2),('E12R1',2),('E13R1',2),('E14R1',2),('E15R1',3),('E16R1',2),('E17R1',1),('E18R1',2),('E19R1',2),('E20R1',2),('E21R1',2),('E22R1',2),('E23R1',2),('E24R1',2),('E25R2',2)]:
        review='reviews/breadth-8022/core-loop/'+batch
        folder='breadth-work/'+batch.lower()
        manifest=(ROOT/review/'delivery.sha256').read_text().splitlines()
        for line in manifest:
            expected,path=line.split('  ',1)
            if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=expected:
                raise ValueError(f'{batch} 交付已变更，需重新审查 {path}')
        if batch in ('E01R1','E02R1','E03R1','E04R1','E05R1','E06R1','E07R1','E08R1','E09R1','E10','E11R1','E12R1','E13R1','E14R1','E15R1','E16R1','E17R1','E18R1','E19R1','E20R1','E21R1','E22R1','E23R1','E24R1','E25R2'):
            folder=extension_review.render(ROOT,folder,[line.split('  ',1)[1] for line in manifest])
        elif batch in ('M1R1','M2R1'):
            folder=mechanism_review.render(ROOT,folder,[line.split('  ',1)[1] for line in manifest])
        elif batch=='D03cR1':
            folder=set_review.render(ROOT,folder,[line.split('  ',1)[1] for line in manifest])
        elif batch=='D03bR1':
            folder=subquery_review.render(ROOT,folder,[line.split('  ',1)[1] for line in manifest])
        elif batch=='D03aR1':
            folder=query_review.render(ROOT,folder,[line.split('  ',1)[1] for line in manifest])
        elif batch in ('D01bR1','D01cR1','D02aR1','D02bR1'):
            folder=core_notes.render(ROOT,folder,[line.split('  ',1)[1] for line in manifest])
        entries=(ROOT/folder/'index.jsonl').read_text().splitlines()
        assert len(entries)==count
        for item in map(json.loads,entries):
            sid=item['id']
            assert item['version']=='8.0.22' and sid not in result
            note={
                '15.1-CREATE-INDEX':'I3 的 t2 用 `CREATE TABLE t2(id INT PRIMARY KEY,b VARCHAR(3000) CHARACTER SET utf8mb4) ENGINE=InnoDB ROW_FORMAT=DYNAMIC`。先核页大小、SQL 模式与实际键长上限。768/769 仅用于 3072 字节上限的对照。B8 只绑定第 23 步成功码，第 24 步 1071 单列。',
                '15.1-AUTO-INCREMENT':'N4 首次写入前保存会话的自增步长和偏移，均设为 1，再按例切换，结束恢复原值。N5 对无 `KEY(b)` 且建表成功的各表，另向 a 列写入 (1),(1),(2)，按 a,b 排序回读两列，不预设分组编号。',
                '15.1-CHECK':'K2 按表核对约束名集合与规范化表达式，保留原记录中的标识符反引号。'
            }.get(sid,'仅按分支引用已绑定的判据，精简用例须独立核验。')
            feature='indexes.md' if batch=='D01aR1' else core_notes.FEATURES.get(sid)
            note=query_review.NOTES.get(sid,core_notes.NOTES.get(sid,note))
            note=set_review.NOTES.get(sid,subquery_review.NOTES.get(sid,note))
            note=mechanism_review.NOTES.get(sid,note)
            note=extension_review.NOTES.get(sid,note)
            result[sid]=dict(batch=batch,status='document_checked',conditions=note,
                topic_path=folder+'/'+item['path'],branches_path=folder+'/branches.jsonl',
                review_path=review+'/assessment.md',gaps=item['gaps'])
            if feature:
                result[sid]['feature_path']=folder+'/'+feature
    return result

core=reviewed_core()
index={}
for r in rows:
    assert r['target']=='8.0.22' and r['id'] not in index
    r['path']=groups[r['category']]+'/'+r['id']+'.md'
    index[r['id']]=r
cards={r['id'].split('-',1)[1]:r for r in rows}
assert core.keys()<=index.keys()
assert len(cards)==len(index)
ddl_context=ddl_topics.collect(ROOT,HERE,index)
sections={x['node']:x['section'] for x in map(json.loads,(ROOT/'breadth-8022/data/sections.jsonl').read_text().splitlines())}
metadata={}
supplement_refs = simple_reading.build(save, sections, catalog)
core.update(combo_review.render(catalog, core, supplement_refs))
for fn in function_names:
    if fn['id'] in supplement_refs:
        fn['simple_cases'] = supplement_refs[fn['id']]
for r in rows:
    sid=r['id']
    simple_reading.revise_gaps(r)
    expectations.revise(r)
    module='DQL' if sid in query_cases else r['category']
    if sid=='15.2-TABLE':
        r['limits']='自 8.0.19 引入。返回全部可见列，同层不支持 WHERE。单列左值与多列来源核 1241，行构造另核列数。标量单列多行核 1242。不可见列自 8.0.23 起。FOR UPDATE 按 B4、B5 区分行集与竞争。'
    if sid=='15.2-DUAL':
        r['limits']='DUAL 占位不能与实体表逗号连接或 JOIN。表名未加反引号的 CREATE TABLE dual(id INT) 观察到 1064。SELECT * FROM DUAL 报 1096。WHERE 真假与 NULL 见 B7。'
    if sid=='15.2-VALUES':
        r['limits']='VALUES 自 8.0.19。LIMIT 自 8.0.21 生效。8.0.22 的直接排序样本与外层排序结果不同，见 B8。区分同层非法 WHERE 和派生表外层条件。'
    if sid=='15.2-CORRELATED-SUBQUERY':
        r['limits']=r['limits'].split('8.0.22 实例有开关')[0]+'8.0.22 的开关判据不能证明计划改写。'
    if sid=='15.2-IN-SUBQUERY':
        r['limits']=r['limits'].split('多行 VALUES')[0]+'直接多行 VALUES 有异常观察，见 B4，不外推。'
    if sid=='15.2-SCALAR-SUBQUERY':
        r['limits']=r['limits'].split('多行 VALUES')[0]+'多行 VALUES 的异常记录只作历史引用。'
    if sid in ('15.2-UPDATE','15.2-UPDATE-MULTI-TABLE'):
        r['form']=r['form'].replace('[[AS] a] [PARTITION (p)]','[PARTITION (p)] [[AS] a]')
    if sid in ('15.1-CREATE-TABLE-SELECT','15.1-FOREIGN-KEY'):
        ref='15.1-FOREIGN-KEY#B9 / 15.1-CREATE-TABLE-SELECT#B6'
        r['omissions']=[f'含外键的 CTAS 已有受限记录 {ref}，不能外推到其他配置，排除出普通回归。'
                        if x.startswith('含外键的 CTAS 无证据文件') else x for x in r['omissions']
                        if not x.endswith('已由 B2 验证')]
    if sid=='15.2-SELECT-WINDOW':
        r['omissions']=['窗口与 DISTINCT 的先后已有 B8 记录，结果集独立判据待核实。'
                        if 'SELECT DISTINCT' in x else x for x in r['omissions']]
    if sid=='15.2-SELECT-LOCKING-READ':
        r['omissions']=['FOR SHARE 权限已核文档，受限账户的实际结果待核实。'
                        if 'FOR SHARE 的权限' in x else x for x in r['omissions']]
    if sid=='15.1-CREATE-TABLE':
        r['omissions']=['服务器 4096 列、InnoDB 1017 列和行大小限制的组合仅列为静态候选。'
                        if x.startswith('4096 列') else x for x in r['omissions']]
    meta=metadata[sid]=statement_notes.metadata(r,module,sections,other)
    if sid in extension_review.engine_cases.NOTES:
        other[sid]['reviewed_example']=extension_review.engine_cases.revise(sid,other[sid]['example'])
        other[sid]['example_scope']='example 为 W02F 兼容快照。优先读 reviewed_example 和 core_review，新增只读设计未执行。'
        meta['gaps']=core[sid]['gaps']
    if sid in extension_review.variable_status_cases.NOTES:
        other[sid]['reviewed_example']=extension_review.variable_status_cases.revise(sid,other[sid]['example'])
        other[sid]['example_scope']='example 为 W02F 兼容快照。优先读 reviewed_example 和 core_review，新增只读设计未执行。'
        meta['gaps']=[extension_review.variable_status_cases.revise(sid,g) for g in meta['gaps']]
    if sid in extension_review.database_cache_cases.NOTES:
        other[sid]['reviewed_example']=extension_review.database_cache_cases.revise(sid,other[sid]['example'])
        other[sid]['example_scope']='example 为 W02F 兼容快照。优先读 reviewed_example 和 core_review，新增只读设计未执行。'
        meta['gaps']=[extension_review.database_cache_cases.revise(sid,g) for g in meta['gaps']]
    if sid in extension_review.routine_status_cases.NOTES:
        other[sid]['reviewed_example']=extension_review.routine_status_cases.revise(sid,other[sid]['example'])
        other[sid]['example_scope']='example 为 W02F 兼容快照。优先读 reviewed_example 和 core_review，新增只读设计未执行。'
        meta['gaps']=[extension_review.routine_status_cases.revise(sid,g) for g in meta['gaps']]
    if sid in extension_review.routine_metadata_cases.NOTES:
        other[sid]['reviewed_example']=extension_review.routine_metadata_cases.revise(sid,other[sid]['example'])
        other[sid]['example_scope']='example 为 W02F 兼容快照。优先读 reviewed_example 和 core_review，新增只读设计未执行。'
        meta['gaps']=[extension_review.routine_metadata_cases.revise(sid,g) for g in meta['gaps']]
    if sid in extension_review.event_metadata_cases.NOTES:
        other[sid]['reviewed_example']=extension_review.event_metadata_cases.revise(sid,other[sid]['example'])
        other[sid]['example_scope']='example 为原始 W02F 兼容快照。请读 reviewed_example 和 core_review，仅作只读设计，未执行。'
        meta['gaps']=[extension_review.event_metadata_cases.revise(sid,g) for g in meta['gaps']]
    if sid in extension_review.trigger_metadata_cases.NOTES:
        meta['gaps']=[extension_review.trigger_metadata_cases.revise(sid,g) for g in meta['gaps']]
    if sid in extension_review.definition_cases.NOTES:
        meta['gaps']=[extension_review.definition_cases.revise(sid,g) for g in meta['gaps']]
    if sid in extension_review.status_cases.NOTES:
        meta['gaps']=[extension_review.status_cases.revise(sid,g) for g in meta['gaps']]
    if sid in extension_review.metadata_cases.NOTES:
        meta['gaps']=[extension_review.metadata_cases.revise(sid,g) for g in meta['gaps']]
    if sid in extension_review.charset_cases.NOTES:
        meta['gaps']=[extension_review.charset_cases.revise(sid,g) for g in meta['gaps']]
    if sid in extension_review.xa_finish_cases.NOTES:
        meta['gaps']=[extension_review.xa_finish_cases.revise(sid,g) for g in meta['gaps']]
    if sid in extension_review.xa_prepare_cases.NOTES:
        meta['gaps']=[extension_review.xa_prepare_cases.revise(sid,g) for g in meta['gaps']]
    if sid in extension_review.xa_entry_cases.NOTES:
        meta['gaps']=[extension_review.xa_entry_cases.revise(sid,g) for g in meta['gaps']]
    if sid in extension_review.backup_cases.NOTES:
        meta['gaps']=[extension_review.backup_cases.revise(sid,g) for g in meta['gaps']]
    if sid in extension_review.instance_cases.NOTES:
        meta['gaps']=['5 个历史步骤只有返回码，未绑定状态判据' if g=='未实测任何动作' else g for g in meta['gaps']]
    if sid in extension_review.tablespace_cases.NOTES:
        meta['gaps']=['已有部分历史观察，未绑定独立判据' if g in ('未实测任何分支','ALTER TABLESPACE 未测') else g for g in meta['gaps']]
    if meta['permission_precheck']:
        meta['gaps']=list(dict.fromkeys(statement_notes.gap_text(x) for x in meta['gaps']))
    out=[f"# {r['name']}",'',f"[主题目录](../README.md) · MySQL 8.0.22 · {r['category']} · {code(r['id'])}",'',
         '文档初稿，整理自 W00。以下是语法示意和测试候选，包含反例。本文未重新执行 SQL，已有行为证据须按具体分支回查。','']
    out+=statement_notes.preflight(meta)
    if sid in simple_reading.readbacks:
        meta['readback_review'] = simple_reading.readbacks[sid]
        out += ['## 历史回读审查', '',
                '按[回读审查表](../../../reviews/breadth-8022/readback-review/README.md)的序号查初态与证据。原分支判据不变。', '']
        for item in meta['readback_review']:
            label = {'A':'可复用','L':'有限','X':'无法判别'}[item['rating']]
            out.append(f"- {item['branch_id'].split('#')[1]} · {label} · [第 {item['id']} 对](../../../reviews/breadth-8022/readback-review/readbacks.jsonl#L{item['id']}) · {item['scope']}")
        out.append('')
    if sid in supplement_refs:
        meta['simple_cases'] = supplement_refs[sid]
        links = [f"[{c['title']}](../../../{c['path']})" for c in supplement_refs[sid]]
        out += ['## 补充用例','']
        if len(links)>12:
            out += [f'<details><summary>展开 {len(links)} 组用例</summary>', '', *['- '+link for link in links], '', '</details>', '']
        else:
            out += [' · '.join(links),'']
    if sid in core:
        ctx=meta['core_review']=core[sid]
        refs=[('对照用例','topic_path'),('分支判据','branches_path'),('审查说明','review_path')]
        if 'feature_path' in ctx:
            refs.insert(2,('关联专题','feature_path'))
        out+=['## 核心用例与证据范围','',' · '.join(f'[{label}](../../../{ctx[key]})' for label,key in refs),
              '',ctx['conditions'],'']
    if r['id'] in other:
        out+=['**引用范围**　选项、错误码与用例等级沿用旧资料，仅供定位。新增示例为文档候选，行为须按分支核对原证据。','']
    if r['aliases']:
        out += ['别名与检索词　'+join(r['aliases']),'']
    rel=[link(index[k],'../') for k in r['related'] if k in index and k!=r['id']]
    if rel:
        out+=['相关主题　'+' · '.join(rel),'']
    out+=['## 基本写法','','```text',r['form'],'```','',r['limits'],'']
    if r['options']:
        out+=['## 选项与条件','','| 选项 | 作用 | 取值或条件 | 版本 | 出处 |','|---|---|---|---|---|']
        for o in r['options']:
            out.append('| '+' | '.join(statement_notes.option_text(table(o[k])) for k in ('item','meaning','range','version','source'))+' |')
        out+=['']
    for label,key in [('写法变换','variants'),('可组合项','combinable'),('互斥与限制','exclusive'),('版本注意事项','version_limits')]:
        if r[key]:
            out+=['## '+label,'']+['- '+join(v) for v in r[key]]+['']
    if r['exclusions']:
        out+=['## 目标版本排除项','']+[f"- {x['feature']}（{x['introduced']}） {x['note']}" for x in r['exclusions']]+['']
    if r['factors']:
        out+=['## 测试因子候选','','| 维度 | 常规 | 边界 | 异常候选 | 备注 |','|---|---|---|---|---|']
        for f in r['factors']:
            out.append('| '+' | '.join(table(f[k]) for k in ('axis','normal','boundary','abnormal','note'))+' |')
        out+=['']
    if r['id'] in crosscut:
        out+=['关联场景　[同表写入、子查询与物化](../dml-subqueries.md)','']
    if r['id'] in other:
        out+=statement_notes.render(other[r['id']])
    if r['id'] in ddl_context:
        out+=['## DDL 专题对照','']
        for item in ddl_context[r['id']]:
            out+=[f"- [{item['name']}](../{item['path']})　{item['observation']}"]
        out+=['']
    if r['id'] in tx_cases:
        tx=tx_cases[r['id']]
        out+=['## 事务观察步骤','',tx['observation'],'',f"[双会话对照与清理](../{tx['path']}) · 文档候选，未执行。",'']
    out+=query_pairs.render(query_cases.get(r['id']))
    out+=supplement(r)
    out+=dml_examples(r)
    out+=['## 用例入口','','以下片段依赖各自前置条件，含负例及可能修改数据的操作。分支标记沿用原记录，仅供定位。','']
    for b in r['branches']:
        if b['branch_id'] in meta['branch_notes']:
            out+=['- '+code(b['branch_id'])+' · 原分支标签 '+code(b['citation'])+' · '+meta['branch_notes'][b['branch_id']],
                  '  - 对照候选（不由上述判据完整支持）　'+code(b['action'])]
            continue
        if meta['permission_precheck'] and b['citation']=='restricted':
            out+=['- '+code(b['branch_id'])+' · '+code('restricted')+' · 受限记录，仅回查，排除出普通回归。']
            continue
        if r['id'] in other:
            out+=['- '+code(b['branch_id'])+' · '+code(b['citation'])+' · '+join(b['subject'])]
            continue
        condition = r.get('branch_notes', {}).get(b['branch_id'], b['preconditions'])
        out+=['- '+code(b['branch_id'])+' · '+code(b['citation'])+' · '+code(b['action']), '  - 前提　'+join(condition)]
    out+=['','## 观察点与待补项','',r['check'],'']
    if meta['permission_precheck']:
        out+=['### 缺口清单','']+['- '+v for v in meta['gaps']]
    else:
        out+=['- '+join(v) for v in r['omissions']]
    out+=['','## 来源与回查','']
    if sid in expectations.SOURCES:
        title, node = expectations.SOURCES[sid]
        out.append(f'- [{title}](https://dev.mysql.com/doc/refman/8.0/en/{node}.html)　适用条件与测试预期')
    for m in r['manual']:
        ref=f"[{m['section']}]({m['url']})" if m.get('url') else m['section']
        out+=['- '+ref+'　'+m['topic']]
    if r['help_id'] is not None:
        out+=['- MySQL 8.0.22 HELP　'+str(r['help_id'])+' '+str(r['help_topic'])]
    out+=['','从项目根查询本地资料。手册覆盖 8.0 系列，引用时核对小版本。','','```sh',f"python3 -B breadth-8022/lookup.py --kind statement '{r['id']}'",f"python3 -B sprint8022/lookup.py --branch '{r['branches'][0]['branch_id']}' --proof",'```']
    # Keep the original catalog intact. Clarify conditions in the reading copy.
    fixes = {
        '15.1-CREATE-TABLE': {
            '列数上限 4096、分区上限 1024':'服务器列数上限 4096，InnoDB 至多 1017 列，另受行大小限制。非 NDB 每表最多 8192 个分区（含子分区）',
            '用户自定义分区上限 1024':'非 NDB 单表分区上限 8192',
            '上限 1024 个分区':'非 NDB 单表上限 8192 个分区',
            '列数硬上限 4096':'服务器上限 4096 列，InnoDB 上限 1017 列，实际可更低',
            '4096 列上限（未测）':'InnoDB 1018 列、服务器 4097 列（静态候选）',
            '64 字符表名/列名/索引名、表注释':'InnoDB 1016/1017 列（静态候选）、64 字符表名/列名/索引名、表注释',
        },
        '15.2-SELECT-WINDOW': {
            '默认 RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW':'省略帧时，窗口内无 ORDER BY 则覆盖整个分区，有 ORDER BY 则从分区起点到当前行的最后一个同值行（RANGE）。仅适用于使用帧的函数',
        },
        '15.2-IN-SUBQUERY': {
            '右侧含 NULL 时 NOT IN 恒为空集':'固定单列右集含 NULL 时，标量 NOT IN 命中为 FALSE，未命中为 UNKNOWN，作为唯一 WHERE 条件不保留行。右集为空时即使左值为 NULL 也为 TRUE。行构造另判',
            '左侧 NULL 不会被选中':'区分标量 IN 与 NOT IN，右集为空时单测左侧 NULL',
            '含 NULL 的 NOT IN 恒为空集':'标量 NOT IN 对含 NULL 的固定右集不产生 TRUE，分别记录真值和过滤结果',
            'TABLE 来源要求单列':'标量左值要求 TABLE 来源单列，行构造另核列数',
        },
        '15.2-ROW-SUBQUERY': {
            '行构造与字面量行比较在优化器中等价于逐列 AND':'普通行等值比较可以拆为逐列等值 AND，不要把这一规则套用于大小比较'
        },
        '15.2-SELECT': {
            '非限定 * 不能与其他投影项混用': '未限定的 `*` 与其他投影项混用可能报语法错误。对照 `SELECT id, *` 与 `SELECT *, id` 的位置差异，建议显式写 `t.*`',
            '非限定 * 与其他项混用': '`SELECT id, * FROM t`',
            '* 与其他项混用需限定': '与其他项混用时优先写 `t.*`'
        },
        '15.2-SUBQUERIES': {
            '不能同时修改并查询同一张表': '通常不能在子查询直接读取被修改的目标表。派生表物化且未被合并时有例外，见 15.2.15.12',
            '写语句的目标表不能在子查询中出现': '区分直接引用和实际物化的派生表'
        }
    }
    if r['id']=='15.6-RETURN':
        fixes[r['id']]={'函数需要声明 RETURNS 类型与 DETERMINISTIC':'本例声明 RETURNS 类型并选用 DETERMINISTIC'}
    if r['id'] in ('15.1-CREATE-VIEW','15.1-ALTER-VIEW'):
        fixes[r['id']]={x:'LOCAL 检查本层并保留下层自身的检查规则'
                        for x in ('LOCAL 只检查本层','LOCAL 只校验本层','LOCAL 只校验本视图')}
    for i,line in enumerate(out):
        for before,after in fixes.get(r['id'],{}).items():
            line=line.replace(before,after)
        if sid in ('15.1-CREATE-TABLE-SELECT','15.1-FOREIGN-KEY'):
            line=line.replace('本轮实测导致实例崩溃','有历史受限记录，禁止作为普通用例').replace('实测导致实例崩溃','受限记录').replace('本轮实测在未开二进制日志时会导致服务器崩溃','未开二进制日志的受限记录不外推')
        if meta['permission_precheck']:
            line=statement_notes.option_text(line.replace('本轮实测','实测'))
        out[i]=line.replace('本轮实测','原记录实测').replace('本轮验证','原记录验证')
    if sid=='15.2-TABLE':
        out=[line.replace('WHERE/GROUP BY/多表/表达式子查询不支持','同层 WHERE、GROUP BY 受限，标量 TABLE 另按 B2 的行列数判断') for line in out]
    if sid=='15.2-VALUES':
        out=[line.replace('语法接受但不解析排序','样本接受语法但返回源顺序').replace('被解析但不排序','样本返回源顺序').replace('不被解析为排序','的样本返回源顺序') for line in out]
    if sid in extension_review.tablespace_cases.NOTES:
        out=[extension_review.tablespace_cases.revise(sid,line) for line in out]
    if sid in extension_review.logfile_cases.NOTES:
        out=[extension_review.logfile_cases.revise(sid,line) for line in out]
    if sid in extension_review.server_cases.NOTES:
        out=[extension_review.server_cases.revise(sid,line) for line in out]
    if sid in extension_review.loadable_cases.NOTES:
        out=[extension_review.loadable_cases.revise(sid,line) for line in out]
    if sid in extension_review.instance_cases.NOTES:
        out=[extension_review.instance_cases.revise(sid,line) for line in out]
    if sid in extension_review.backup_cases.NOTES:
        out=[extension_review.backup_cases.revise(sid,line) for line in out]
    if sid in extension_review.xa_entry_cases.NOTES:
        out=[extension_review.xa_entry_cases.revise(sid,line) for line in out]
    if sid in extension_review.xa_prepare_cases.NOTES:
        out=[extension_review.xa_prepare_cases.revise(sid,line) for line in out]
    if sid in extension_review.xa_finish_cases.NOTES:
        out=[extension_review.xa_finish_cases.revise(sid,line) for line in out]
    if sid in extension_review.charset_cases.NOTES:
        out=[extension_review.charset_cases.revise(sid,line) for line in out]
        out[2:2]=['[全量快照 JSON](../core/e15r1/inventory.json) · [对账与历史范围](../core/e15r1/README.md)','']
    if sid in extension_review.metadata_cases.NOTES:
        out=[extension_review.metadata_cases.revise(sid,line) for line in out]
    if sid in extension_review.status_cases.NOTES:
        out=[extension_review.status_cases.revise(sid,line) for line in out]
    if sid in extension_review.definition_cases.NOTES:
        out=[extension_review.definition_cases.revise(sid,line) for line in out]
    if sid in extension_review.trigger_metadata_cases.NOTES:
        out=[extension_review.trigger_metadata_cases.revise(sid,line) for line in out]
    if sid in extension_review.event_metadata_cases.NOTES:
        out=[extension_review.event_metadata_cases.revise(sid,line) for line in out]
    if sid in extension_review.routine_metadata_cases.NOTES:
        out=[extension_review.routine_metadata_cases.revise(sid,line) for line in out]
    if sid in extension_review.routine_status_cases.NOTES:
        out=[extension_review.routine_status_cases.revise(sid,line) for line in out]
    if sid in extension_review.database_cache_cases.NOTES:
        out=[extension_review.database_cache_cases.revise(sid,line) for line in out]
    if sid in extension_review.variable_status_cases.NOTES:
        out=[extension_review.variable_status_cases.revise(sid,line) for line in out]
    if sid in extension_review.engine_cases.NOTES:
        out=[extension_review.engine_cases.revise(sid,line) for line in out]
    # Keep corrected preconditions searchable in the index as well as the page.
    meta['branch_notes'].update(r.get('branch_notes', {}))
    save(r['path'],out)
out=['# MySQL 8.0.22 SQL 知识文档','','先按语句查基本写法和选项，再按专题找关联语句。每篇包含限制、变换、测试因子、用例入口、来源和待补项。','',
     '**初稿范围**　整理自 [W00 的项目自编内容](../../breadth-8022/README.md)。主题数包括子句和概念。文档未重新执行 SQL。手册覆盖多个 8.0 小版本，版本不明时保留待核实。','',
     '## 专题速查','']
if ddl:
    out[4:4]=[f"**DDL 增补**　另收录 [W02AR2 工作稿](../../breadth-work/w02ar2/data/branches.jsonl) 的 {sum(map(len,ddl.values()))} 条写法与限制。含后版本、被忽略及不支持的写法。原始条目和增补分节展示，冲突处待核实。来源 SHA-256 为 {code(digest)}。", '']
if dml:
    out[4:4]=[f"**DML 增补**　{len(dml)} 个主题已加入 W02B 的写法对照，沿用初稿的来源和证据入口。已知差异见[文档简评](../../reviews/breadth-8022/W02B/assessment.md)。例子仅作测试候选。",'']
if query_cases:
    out[4:4]=[f"**SELECT 与子查询**　{len(query_cases)} 个主题各有一组 SQL 对照，文档内查找「专题对照」。另见[同表写入与物化](dml-subqueries.md)及[审查记录](../../reviews/breadth-8022/W02C/assessment.md)。模型可直接读取索引中的 `query_pair` 和 `crosscut_path`。",'']
if tx_cases:
    out[4:4]=[f"**事务与锁**　{len(tx_cases)} 个主题关联[五组双会话对照](tx-scenarios.md)，包含初态、顺序、观察点及结束步骤。模型读取 `tx_context`。详见[审查记录](../../reviews/breadth-8022/W02D/assessment.md)。",'']
if ddl_context:
    out[4:4]=[f"**DDL 专题**　[索引、分区、外键、视图与五类关联对象](ddl-scenarios.md)覆盖 {len(ddl_context)} 个语句入口。按 `ddl_context` 数组中的专题 ID 去重，读取路径、观察点和出处。详见[文档简评](../../reviews/breadth-8022/W02E/assessment.md)。",'']
if other:
    out[4:4]=[f"**语句目录**　共 {len(rows)} 个主题。W02F 补入 {len(other)} 个复制、预处理、复合语句、管理和工具主题。模型可读取 `statement_context` 的示例、使用条件和节点到章节的映射。参见[审阅记录](../../reviews/breadth-8022/W02F/assessment.md)。主题齐备不代表已穷举所有选项或完成实测。",'']
out[4:4]=[f"**函数名称速查**　[按名称排序的 {len(function_names)} 个目录项](function-names.jsonl)可直接按 name 或 category 提取。仅列 W00 已有预编译记录，未确认全部调用形式或运行结果。search_terms 用于检索，括号不表示参数可省略。函数签名与别名另行整理。",'']
out[4:4]=['**优先检索**　按 `module` 选择 DDL（47）、DML 写路径（17）或 DQL 读路径（25）。原 `category` 和路径保持兼容。核对 `risk`、`permission_precheck`、`gaps` 与 `branch_notes`。风险按示例影响分级，权限只列前提。','',
          '**文档状态**　`document_checked` 只表示 `checked_scope` 列出的内容已抽查，`document_draft` 为初稿。两者均不保证执行结果。选项中的 W00 记录未重跑。后置主题沿用原示例，W02F 环境阻塞数仅为交接自报。','']
out[4:4]=['**语句复核进度**　207/221 个主题，1295/1381 个原分支。排除用户、角色和权限管理 14 个主题、86 个分支后，范围内已全部完成文档复核。[新增 69 个主题逐支审查](core/combinations/README.md)。核心之外已补[存储例程与 CALL](core/e01r1/README.md)，见[审查记录](../../reviews/breadth-8022/core-loop/E01R1/assessment.md)。'
          '[DO、HANDLER、INSERT DELAYED](core/e02r1/README.md) 已完成[文档复核](../../reviews/breadth-8022/core-loop/E02R1/assessment.md)。[IMPORT TABLE 与 LOAD XML](core/e03r1/README.md) 完成[文档复核](../../reviews/breadth-8022/core-loop/E03R1/assessment.md)，目录内 DML 共 42/42 主题、363/363 分支。'
          '[事件 DDL](core/e04r1/README.md) 已复核 3 主题、21 分支，见[审查记录](../../reviews/breadth-8022/core-loop/E04R1/assessment.md)。[空间参考系 DDL](core/e05r1/README.md) 已复核 2 主题、11 分支，见[审查记录](../../reviews/breadth-8022/core-loop/E05R1/assessment.md)。'
          '[表空间 DDL](core/e06r1/README.md) 已复核 3 主题、16 分支，见[审查记录](../../reviews/breadth-8022/core-loop/E06R1/assessment.md)。'
          '[日志文件组 DDL](core/e07r1/README.md) 已复核 3 主题、12 分支，见[审查记录](../../reviews/breadth-8022/core-loop/E07R1/assessment.md)。'
          '[SERVER 定义](core/e08r1/README.md) 已复核 3 主题、12 分支，见[审查记录](../../reviews/breadth-8022/core-loop/E08R1/assessment.md)。'
          '[可加载函数定义](core/e09r1/README.md) 已复核 2 主题、8 分支，见[审查记录](../../reviews/breadth-8022/core-loop/E09R1/assessment.md)。'
          '[实例管理](core/e10/README.md) 已复核 1 主题、5 分支。目录内 DDL 47 个主题及 DML、查询 42 个主题均已复核，共 709 个分支。见[审查记录](../../reviews/breadth-8022/core-loop/E10/assessment.md)。'
          '[备份锁与解锁](core/e11r1/README.md) 已复核 2 主题、10 分支。见[审查记录](../../reviews/breadth-8022/core-loop/E11R1/assessment.md)。'
          '[XA START 与 XA END](core/e12r1/README.md) 已复核 2 主题、10 分支。见[审查记录](../../reviews/breadth-8022/core-loop/E12R1/assessment.md)。'
          '[XA PREPARE 与 XA RECOVER](core/e13r1/README.md) 已复核 2 主题、11 分支。见[审查记录](../../reviews/breadth-8022/core-loop/E13R1/assessment.md)。'
          '[XA COMMIT 与 XA ROLLBACK](core/e14r1/README.md) 已复核 2 主题、10 分支。见[审查记录](../../reviews/breadth-8022/core-loop/E14R1/assessment.md)。'
          '[字符集设置与两个 SHOW](core/e15r1/README.md) 已复核 3 主题、15 分支。[41 个字符集与 272 个排序规则 JSON](core/e15r1/inventory.json) · [审查记录](../../reviews/breadth-8022/core-loop/E15R1/assessment.md)。'
          '[表与列元数据](core/e16r1/README.md) 已复核 2 主题、12 分支。[审查记录](../../reviews/breadth-8022/core-loop/E16R1/assessment.md)。'
          '[表状态与缓存](core/e17r1/README.md) 已复核 1 主题、5 分支。[审查记录](../../reviews/breadth-8022/core-loop/E17R1/assessment.md)。'
          '[库和视图定义](core/e18r1/README.md) 已复核 2 主题、8 分支。[审查记录](../../reviews/breadth-8022/core-loop/E18R1/assessment.md)。'
          '[触发器定义与列表](core/e19r1/README.md) 已复核 2 主题、13 分支。[审查记录](../../reviews/breadth-8022/core-loop/E19R1/assessment.md)。'
          '[事件定义与列表](core/e20r1/README.md) 已复核 2 主题、8 分支。[审查记录](../../reviews/breadth-8022/core-loop/E20R1/assessment.md)。'
          '[存储函数与过程定义](core/e21r1/README.md) 已复核 2 主题、7 分支。[审查记录](../../reviews/breadth-8022/core-loop/E21R1/assessment.md)。'
          '[存储函数与过程状态](core/e22r1/README.md) 已复核 2 主题、9 分支。[审查记录](../../reviews/breadth-8022/core-loop/E22R1/assessment.md)。'
          '[库名与打开表](core/e23r1/README.md) 已复核 2 主题、9 分支。[审查记录](../../reviews/breadth-8022/core-loop/E23R1/assessment.md)。'
          '[状态量与系统变量](core/e24r1/README.md) 已复核 2 主题、13 分支。[审查记录](../../reviews/breadth-8022/core-loop/E24R1/assessment.md)。'
          '[引擎状态与清单](core/e25r2/README.md) 已复核 2 主题、7 分支。[审查记录](../../reviews/breadth-8022/core-loop/E25R2/assessment.md)。文档复核不代表已跑库。','']
out[4:4]=['**核心进度**　79/79 个主题已完成文档复核，涉及 645/645 个原分支。可查[分区、外键、视图和触发器](core/d01br1/README.md)及[库表生命周期和原子 DDL](core/d01cr1/README.md)。详见[库表审查记录](../../reviews/breadth-8022/core-loop/D01cR1/assessment.md)。[INSERT 与 REPLACE](core/d02ar1/README.md)新增 6 个主题、70 个分支，见[写入审查记录](../../reviews/breadth-8022/core-loop/D02aR1/assessment.md)。[UPDATE、DELETE 与 LOAD DATA](core/d02br1/README.md)新增 5 个主题、63 个分支，见[审查记录](../../reviews/breadth-8022/core-loop/D02bR1/assessment.md)。[SELECT 与查询](core/d03ar1/README.md)新增 7 个主题、55 个分支，见[查询审查记录](../../reviews/breadth-8022/core-loop/D03aR1/assessment.md)。[子查询、派生表、UNION 与 CTE](core/d03br1/README.md)新增 12 个主题、79 个分支，见[审查记录](../../reviews/breadth-8022/core-loop/D03bR1/assessment.md)。[查询表达式与集合](core/d03cr1/README.md)新增 6 个主题、41 个分支，见[审查记录](../../reviews/breadth-8022/core-loop/D03cR1/assessment.md)。[事务、保存点与表锁](core/m1r1/README.md)新增 9 个主题、49 个分支，见[审查记录](../../reviews/breadth-8022/core-loop/M1R1/assessment.md)。[会话、诊断、预处理和计划](core/m2r1/README.md)新增 10 个主题、65 个分支，见[审查记录](../../reviews/breadth-8022/core-loop/M2R1/assessment.md)。上述进度仅指核心文档，未覆盖的语句、组合及实机验证另计。','']
out[4:4]=['**核心用例**　[首批 7 个 DDL 主题](../../breadth-work/d01ar1/README.md)的用例与 86 个原分支已完成文档复核。读取索引的 `core_review` 时先看 `conditions` 和 `gaps`。[审查说明](../../reviews/breadth-8022/core-loop/D01aR1/assessment.md)列出了引用范围，新增用例尚未执行。','']
out[4:4]=[simple_reading.summary(),'',
          '[组合复测与差异](../../reviews/breadth-8022/combination-8022/README.md) · '
          '[89 个主题与实测入口](../../reviews/breadth-8022/combination-8022/topics.tsv) · '
          '[709 分支检查设计](../../reviews/breadth-8022/combination-8022/branch-plans.jsonl) · '
          '[VALUES 查询差异](../../reviews/breadth-8022/combination-8022/values.tsv)','']
for title,keys in topics.items():
    out+=['- **'+title+'**　'+' · '.join(link(cards[k]) for k in keys.split()),'']
out+=['## 给模型的读取方法','','先读 [index.jsonl](index.jsonl)，按类别、名称、别名或 ID 匹配，读取对应 path。专题允许交叉，同名函数和语句按类别分开。缺少条目不能据此推断不支持。','',
      '用例入口保留原始引用等级。仅当原分支为 `behavior` 且条件与 `proof_scope` 一致时引用对应证据。其余观察、限制、待验和候选都不能升级为实测结论。每篇文末提供查询示例。','',
      '从 [专题场景与变换](scenarios.md) 进入跨语句示例。每组给出对照写法和要观察的差异。','',
      '在项目根执行 `python3 -B docs/sql-8022/build.py` 可从 W00 重建初稿，按本机已有的 W02AR2、W02B、W02C、W02D、W02E、W02F 资料重建各类语句增补。新增内容独立保存，避免覆盖。']
for group in groups:
    batch=[r for r in rows if r['category']==group]
    out+=['',f"## {group} · {len(batch)} 个主题",'','| 主题 | 别名与检索词 | 选项条数 | 用例入口数 |','|---|---|---:|---:|']
    for r in batch:
        out+=[f"| {link(r)} | {table(r['aliases'])} | {len(r['options'])} | {len(r['branches'])} |"]
save('function-names.jsonl',[json.dumps(r,ensure_ascii=False) for r in sorted(function_names,key=lambda x:x['name'])])
save('README.md',out)
save('index.jsonl',[json.dumps({**{k:r[k] for k in ('id','name','aliases','target','category','path','help_id')},
    'topics':[t for t,keys in topics.items() if r['id'].split('-',1)[1] in keys.split()],
    'source':'breadth-8022/data/catalog.jsonl',**metadata[r['id']],
    **({'statement_context':other[r['id']]} if r['id'] in other else {}),
    **({'ddl_context':ddl_context[r['id']]} if r['id'] in ddl_context else {}),
    **({'tx_context':tx_cases[r['id']]} if r['id'] in tx_cases else {}),
    'query_pair':query_cases.get(r['id']),'crosscut_path':'dml-subqueries.md' if r['id'] in crosscut else None,
    'dml_examples_from':'W02B' if r['id'] in dml else None,
    'dml_note':dml_notes.get(r['id']) if r['id'] in dml else None,
    'ddl_draft_count':len(ddl.get(r['id'],[])),'ddl_source':'breadth-work/w02ar2/data/branches.jsonl' if r['id'] in ddl else None},ensure_ascii=False) for r in rows])
print(len(rows),'topics',sum(len(r['options']) for r in rows),'options',sum(len(r['branches']) for r in rows),'branches')
