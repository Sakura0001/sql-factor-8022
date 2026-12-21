"""W02A builder: 47 DDL topics, branches, node/cross-ref coverage, syntax choices, gaps/corrections. Writes only w02a/data+logs."""
import json, gzip, re, csv, collections, hashlib, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]; B=ROOT/'breadth-8022'; W01=ROOT/'breadth-work/w01r2'; D=W/'data'; L=W/'logs'
sys.path.insert(0,str(HERE)); import spec as S
def readj(p): return json.loads(Path(p).read_text())
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def jl(p,rs):
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
TARGET='8.0.22'; VERSION='manual 8.0 series through 8.0.46; target 8.0.22; HELP 8.0.22'
# independent Info parse
raw=gzip.open(B/'official/mysql-8.0.info.gz','rt',encoding='utf-8').read(); info={}
for block in raw.split('\x1f'):
    if not block.lstrip().startswith('File:'): continue
    head,_,body=block.strip().partition('\n\n'); m=re.search(r'Node:\s*([^,\n]+)',head)
    if not m: continue
    node=m[1].strip(); h=(body.strip() or node).splitlines()[0].strip(); sec=re.match(r'^(\d+(?:\.\d+)*)\s',h)
    info[node]={'node':node,'heading':h,'section':sec[1] if sec else '', 'later':sorted(set(v for v in re.findall(r'\b8\.0\.\d+\b',body) if int(v[4:])>22))}
assert len(info)==2426
tasks=[t for t in map(json.loads,open(ROOT/'reviews/breadth-8022/tasks.jsonl')) if t.get('batch')=='W02' and t.get('category')=='DDL']; assert len(tasks)==47
cat={e['id']:e for e in rows(B/'data/catalog.jsonl')}; w01toc={r['node']:r for r in rows(B/'data/sections.jsonl')}
# verify 15.1 nodes 53 and cross 23
ddl_nodes={n:v for n,v in info.items() if v['section']=='15.1' or v['section'].startswith('15.1.')}; assert len(ddl_nodes)==53,len(ddl_nodes)
refs=sorted({n for t in tasks for n in t['source_nodes']}-set(ddl_nodes)); assert len(refs)==23,refs
for n in refs: assert n in info, n
# branches -> topic metadata
topics=[]; branches=[]; topic_by={}
for t in tasks:
    eid=t['entry_id']; e=cat[eid]; bs=S.BRANCHES[eid]
    for b in bs:
        assert b['source_node'] in info, (eid,b['key'],b['source_node'])
        bid=eid+'#'+b['key']
        src=info[b['source_node']]
        row={'id':bid,'entry_id':eid,'entry_name':e['name'],'key':b['key'],'name':b['name'],'choice':b['choice'],'kind':b['kind'],'status':b['status'],'introduced':b['introduced'],'template':b['template'],'preconditions':b['pre'] or [f'MySQL 8.0.22 环境；具备 {e["name"]} 所需权限'],'dependencies':b['deps'],'conflicts':b['conflicts'],'values':b['values'],'default':b['default'],'repeatable':b['repeatable'],'order':b['order'],'environment':b['env'],'note':b['note'],'source_node':b['source_node'],'source_section':src['section'],'source_heading':src['heading'],'source_choice':b['choice'],'help_ids':[e['help_id']] if e.get('help_id') is not None else [],'evidence_level':'documented_manual','behavior_refs':[],'version_basis':('excluded: introduced '+b['introduced']) if b['introduced'] else VERSION,'target':TARGET,'coverage':'covered' if b['status']=='supported' else 'version_excluded'}
        branches.append(row)
    ids=[b['id'] for b in branches if b['entry_id']==eid]; snodes=sorted({b['source_node'] for b in branches if b['entry_id']==eid})
    nav=[]
    if eid in ('15.1-CREATE-FUNCTION-STORED','15.1-CREATE-FUNCTION-LOADABLE'): nav=['create-function']
    if eid in ('15.1-DROP-FUNCTION-STORED','15.1-DROP-FUNCTION-LOADABLE'): nav=['drop-function']
    if eid=='15.1-CREATE-TABLE': nav=['create-table-files','silent-column-changes']; ex=['invisible-columns','create-table-gipks']
    elif eid=='15.1-ALTER-TABLE': ex=['invisible-columns','create-table-gipks']
    else: ex=[]
    snodes=sorted(set(snodes)-set(nav))
    topic={'id':eid,'w00_id':eid,'name':e['name'],'aliases':list(t['aliases']),'category':'DDL','kind':S.TOPIC_KIND.get(eid,'statement'),'summary':S.TOPIC_SUMMARY[eid],'help_ids':[e['help_id']] if e.get('help_id') is not None else [],'source_nodes':list(t['source_nodes']),'syntax_nodes':snodes,'navigation_nodes':nav,'excluded_nodes':ex,'environment_limited':any(b['environment'] for b in branches if b['entry_id']==eid),'environments':sorted({x for b in branches if b['entry_id']==eid for x in b['environment']}),'branch_ids':ids,'branch_count':len(ids),'evidence_level':'documented_manual','behavior_refs':[],'version_basis':VERSION,'target':TARGET}
    topics.append(topic); topic_by[eid]=topic
# nodes
nodes=[]
for n,v in ddl_nodes.items():
    ov=S.NODE_OVERRIDE.get(n,{})
    if n=='sql-data-definition-statements':
        topics_n=[]; role='index'; note='15.1 chapter root / index; not a syntax source'
    elif n=='atomic-ddl':
        topics_n=['15.1-ATOMIC-DDL']; role='concept'; note=ov.get('note','')
    else:
        topics_n=ov.get('topics') or sorted({t['id'] for t in topics if n in t['source_nodes']})
        if ov.get('role'): role=ov['role']
        elif any(n in b['source_node'] for b in branches):
            role='primary' if any(n in t['syntax_nodes'] for t in topics) else 'primary'
        elif any(n in t['navigation_nodes'] for t in topics): role='navigation'
        else: role='related'
        note=ov.get('note','')
    nodes.append({'id':'node.'+n,'node':n,'section':v['section'],'heading':v['heading'],'scope':'ddl_15_1','role':role,'topics':sorted(topics_n),'introduced':ov.get('introduced'),'later_mentions':ov.get('later_mentions',v['later']),'syntax_authority':role in ('primary','concept'),'note':note,'evidence_level':'manual_index','version_basis':VERSION,'target':TARGET})
for n in refs:
    v=info[n]; ov=S.NODE_OVERRIDE.get(n,{})
    role=ov.get('role','cross_dependency')
    nodes.append({'id':'node.'+n,'node':n,'section':v['section'],'heading':v['heading'],'scope':'cross_ref','role':role,'topics':sorted(ov.get('topics') or S.CROSS_TOPICS.get(n,[])),'introduced':ov.get('introduced'),'later_mentions':ov.get('later_mentions',v['later']),'syntax_authority':role=='primary','note':ov.get('note','cross-section dependency; DDL usage only'),'evidence_level':'manual_index','version_basis':VERSION,'target':TARGET})
assert len(nodes)==76
# syntax choices: one per branch + uncovered rows
choices=[]
for b in branches:
    choices.append({'id':'sc.'+b['id'],'entry_id':b['entry_id'],'branch_id':b['id'],'source_node':b['source_node'],'source_section':b['source_section'],'source_choice':b['source_choice'],'coverage':b['coverage'],'status':b['status'],'introduced':b['introduced'],'target':TARGET})
UNCOVERED=[
 ('column-data-types','CREATE TABLE / ALTER TABLE column data types','完整数据类型目录与取值范围','W00 13 类型 + W01R2 类型条目；W02A 只给模板与类型名，不复制类型细则'),
 ('partition-definitions','CREATE TABLE / ALTER TABLE partition_definition','各分区类型 VALUES LESS THAN/IN/MAXVALUE 等完整语法','26.1/26.2 分区章节；W02A 覆盖 PARTITION BY 与分区操作主形态'),
 ('query-semantics','CREATE TABLE SELECT / CREATE VIEW','SELECT 集合运算/连接/子查询/优化语义','15.2 DML；W02A 只给 AS SELECT 等壳层'),
 ('routine-body','CREATE PROCEDURE / FUNCTION / TRIGGER / EVENT body','复合语句、游标、处理器、流程控制','15.6 复合语句；W02A 只给单语句/复合语句骨架'),
 ('ndb-internals','LOGFILE GROUP / TABLESPACE / NDB comment','NDB 数据文件布局、UNDO 日志内部、节点组规划','25.6 NDB Disk Data；W02A 只给语法与依赖'),
 ('engine-attributes','ENGINE_ATTRIBUTE / SECONDARY_ENGINE_ATTRIBUTE','引擎私有 JSON 属性语义','各引擎文档；W02A 只给关键字/字符串模板'),
 ('federated-usage','CREATE/ALTER/DROP SERVER','FEDERATED 表连接与远程表使用','FEDERATED 引擎章节；W02A 只给 server 定义 DDL'),
 ('srs-wkt','CREATE SPATIAL REFERENCE SYSTEM','WKT DEFINITION 内容与 EPSG 数据','13.4.5 SRS；W02A 只给属性壳层'),
 ('instance-internals','ALTER INSTANCE','TLS/密钥环/redo 日志内部配置与运维','8.x/17.x；W02A 只给动作与版本边界'),
 ('table-options-extra','CREATE TABLE','PASSWORD/CONNECTION/START TRANSACTION 等少见表选项未逐项拆','保留在手动表选项列表；本轮未拆（低价值/引擎特定）'),
 ('names-identifiers','all DDL','标识符大小写/引用/长度完整规则','11.2.1 + 跨节；W02A 只给名字/别名与引号模板'),
 ('permissions','all DDL','完整权限矩阵与角色继承','15.7.1.6 GRANT 与各节权限说明；W02A 只给主要权限前置'),
]
uncovered=[{'id':'uncovered.'+i,'entry_id':'*','item':x,'source_choice':x,'status':'not_split','reason':r,'delegated_to':d,'evidence_level':'manual_index','version_basis':VERSION,'target':TARGET} for i,x,r,d in UNCOVERED]
# corrections (W00/W01R2 differences)
corrections=[
 {'id':'corr.function.create.nav','type':'navigation_correction','entry_ids':['15.1-CREATE-FUNCTION-STORED','15.1-CREATE-FUNCTION-LOADABLE'],'node':'create-function','section':'15.1.14','change':'15.1.14 is navigation only; stored syntax authority is 15.1.17 (create-procedure), loadable is 15.7.4.1; HELP 512/617 separate; old link retained as navigation','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.function.drop.nav','type':'navigation_correction','entry_ids':['15.1-DROP-FUNCTION-STORED','15.1-DROP-FUNCTION-LOADABLE'],'node':'drop-function','section':'15.1.26','change':'15.1.26 is navigation only; stored drop authority is 15.1.29 (drop-procedure/DROP FUNCTION), loadable is 15.7.4.2; HELP 525/618 separate; 15.7.4.2 historical stored candidate is not stored syntax','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.function.stored.help','type':'help_separation','entry_ids':['15.1-CREATE-FUNCTION-STORED','15.1-DROP-FUNCTION-STORED'],'change':'stored CREATE HELP 512 and stored DROP HELP 525; loadable HELP 617/618; do not merge help_ids or cross-bind','evidence_level':'documented_help+manual','version_basis':VERSION,'target':TARGET},
 {'id':'corr.invisible.column.vs.index','type':'version_distinction','entry_ids':['15.1-CREATE-TABLE','15.1-ALTER-TABLE','15.1-CREATE-INDEX'],'change':'invisible indexes are supported in 8.0.22 (CREATE INDEX INVISIBLE / ALTER INDEX INVISIBLE); invisible columns (VISIBLE/INVISIBLE column) are 8.0.23+, excluded from 8.0.22','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.create-table.invisible','type':'version_excluded','entry_ids':['15.1-CREATE-TABLE'],'branch_ids':['15.1-CREATE-TABLE#column-visible'],'introduced':'8.0.23','change':'column VISIBLE/INVISIBLE is 8.0.23+; excluded','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.alter-table.set-visible','type':'version_excluded','entry_ids':['15.1-ALTER-TABLE'],'branch_ids':['15.1-ALTER-TABLE#set-visible'],'introduced':'8.0.23','change':'ALTER COLUMN SET VISIBLE/INVISIBLE is 8.0.23+; excluded','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.gipk','type':'version_excluded','entry_ids':['15.1-CREATE-TABLE'],'branch_ids':['15.1-CREATE-TABLE#gipk'],'introduced':'8.0.30','change':'GIPK is 8.0.30+ (replica 8.0.32); excluded','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.autoextend','type':'version_excluded','entry_ids':['15.1-CREATE-TABLE','15.1-CREATE-TABLESPACE','15.1-ALTER-TABLESPACE'],'branch_ids':['15.1-CREATE-TABLE#table-autoextend','15.1-CREATE-TABLESPACE#autoextend','15.1-ALTER-TABLESPACE#autoextend'],'introduced':'8.0.23','change':'AUTOEXTEND_SIZE effective/supported 8.0.23+; excluded','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.alter-instance.keyring','type':'version_excluded','entry_ids':['15.1-ALTER-INSTANCE'],'branch_ids':['15.1-ALTER-INSTANCE#reload-keyring'],'introduced':'8.0.24','change':'RELOAD KEYRING is 8.0.24+; excluded','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.routine.if-not-exists','type':'version_excluded','entry_ids':['15.1-CREATE-PROCEDURE','15.1-CREATE-FUNCTION-STORED','15.1-CREATE-FUNCTION-LOADABLE'],'branch_ids':['15.1-CREATE-PROCEDURE#if-not-exists','15.1-CREATE-FUNCTION-STORED#if-not-exists','15.1-CREATE-FUNCTION-LOADABLE#if-not-exists'],'introduced':'8.0.29','change':'IF NOT EXISTS for CREATE PROCEDURE/FUNCTION is 8.0.29+; excluded','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.trigger.if-not-exists','type':'version_excluded','entry_ids':['15.1-CREATE-TRIGGER'],'branch_ids':['15.1-CREATE-TRIGGER#if-not-exists'],'introduced':'8.0.29','change':'CREATE TRIGGER IF NOT EXISTS is 8.0.29+; excluded','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.ndb.later','type':'version_excluded','entry_ids':['15.1-CREATE-TABLE','15.1-ALTER-TABLE'],'branch_ids':['15.1-CREATE-TABLE#ndb-blob-inline','15.1-ALTER-TABLE#ndb-blob-inline','15.1-ALTER-TABLE#ndb-copy-check'],'introduced':'8.0.30/8.0.27','change':'NDB BLOB_INLINE_SIZE 8.0.30+, TINYBLOB restriction 8.0.41+, NDB copy check 8.0.27+; excluded from target','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.create-alias','type':'alias_correction','entry_ids':['15.1-CREATE-DATABASE','15.1-ALTER-DATABASE','15.1-DROP-DATABASE','15.1-TRUNCATE-TABLE'],'change':'CREATE/ALTER/DROP SCHEMA are DATABASE synonyms; TRUNCATE is TRUNCATE TABLE shorthand; do not bind to CREATE TABLE or TRUNCATE() function','evidence_level':'documented_manual','version_basis':VERSION,'target':TARGET},
 {'id':'corr.examples.ndb','type':'node_role_correction','entry_ids':['15.1-ALTER-TABLE','15.1-CREATE-TABLE','15.1-CREATE-TABLESPACE'],'change':'15.1.9.3 examples, 15.1.20.1 files, 15.1.20.7 silent changes, 15.1.20.12 NDB comments are note/example/environment, not independent syntax; 15.1.20.10/11 version-excluded','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
]
# summary
summary={'target':TARGET,'counts':{'topics':len(topics),'branches':len(branches),'ddl_nodes':53,'cross_refs':23,'nodes_total':len(nodes),'syntax_choices':len(choices),'uncovered':len(uncovered),'corrections':len(corrections),'version_excluded_branches':sum(1 for b in branches if b['status']=='version_excluded'),'environment_limited_topics':sum(1 for t in topics if t['environment_limited']),'environment_branches':sum(1 for b in branches if b['environment']),'kinds':dict(collections.Counter(t['kind'] for t in topics))},'function_navigation':{'create':{'node':'create-function','section':'15.1.14','stored_syntax':['15.1.17','create-procedure'],'loadable_syntax':['15.7.4.1','create-function-loadable'],'help':{'stored':512,'loadable':617}}, 'drop':{'node':'drop-function','section':'15.1.26','stored_syntax':['15.1.29','drop-procedure'],'loadable_syntax':['15.7.4.2','drop-function-loadable'],'help':{'stored':525,'loadable':618}}},'sources':{'info_sha256':hashlib.sha256((B/'official/mysql-8.0.info.gz').read_bytes()).hexdigest(),'w00_catalog_sha256':hashlib.sha256((B/'data/catalog.jsonl').read_bytes()).hexdigest(),'w01r2_help_sha256':hashlib.sha256((W01/'data/help-map.jsonl').read_bytes()).hexdigest(),'source_sha256_sha256':hashlib.sha256((ROOT/'reviews/breadth-8022/W01R2/source.sha256').read_bytes()).hexdigest()},'note':'W02A DDL documentation-only increment; no DB execution, no behavior upgrade, no manual/HELP body copied.'}
jl(D/'topics.jsonl',topics); jl(D/'branches.jsonl',branches); jl(D/'nodes.jsonl',nodes); jl(D/'syntax-choices.jsonl',choices); jl(D/'uncovered.jsonl',uncovered); jl(D/'corrections.jsonl',corrections)
(L/'build.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False))
