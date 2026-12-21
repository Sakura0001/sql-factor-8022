"""W02AR1 builder: independent source-choice inventory + 47 DDL topics/branches/nodes; writes only w02ar1/data+logs."""
import json, gzip, re, collections, hashlib, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]; B=ROOT/'breadth-8022'; W01=ROOT/'breadth-work/w01r2'; D=W/'data'; L=W/'logs'
sys.path.insert(0,str(HERE)); import spec as S; import source_spec as SC
def readj(p): return json.loads(Path(p).read_text())
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def jl(p,rs): p.parent.mkdir(parents=True,exist_ok=True); p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
TARGET='8.0.22'; VERSION='manual 8.0 series through 8.0.46; target 8.0.22; HELP 8.0.22'
raw=gzip.open(B/'official/mysql-8.0.info.gz','rt',encoding='utf-8').read(); info={}
for block in raw.split('\x1f'):
    if not block.lstrip().startswith('File:'): continue
    head,_,body=block.strip().partition('\n\n'); m=re.search(r'Node:\s*([^,\n]+)',head)
    if not m: continue
    node=m[1].strip(); h=(body.strip() or node).splitlines()[0].strip(); sec=re.match(r'^(\d+(?:\.\d+)*)\s',h); info[node]={'node':node,'heading':h,'section':sec[1] if sec else '','body':body,'later':sorted(set(v for v in re.findall(r'\b8\.0\.\d+\b',body) if int(v[4:])>22))}
assert len(info)==2426
helprows={x['id']:x for x in readj(B/'official/help-8.0.22.json')['rows']}
tasks=[t for t in map(json.loads,open(ROOT/'reviews/breadth-8022/tasks.jsonl')) if t.get('batch')=='W02' and t.get('category')=='DDL']; assert len(tasks)==47
cat={e['id']:e for e in rows(B/'data/catalog.jsonl')}
ddl_nodes={n:v for n,v in info.items() if v['section']=='15.1' or v['section'].startswith('15.1.')}; assert len(ddl_nodes)==53
refs=sorted({n for t in tasks for n in t['source_nodes']}-set(ddl_nodes)); assert len(refs)==23
STRICT=('supported','version_excluded','parsed_ignored','engine_rejected','internal_only')
def auto_pre(eid,tpl):
    if eid.startswith('15.1-CREATE-TABLE'): return ['目标表定义合法；具备 CREATE 权限；表不存在（IF NOT EXISTS 除外）']
    if eid.startswith('15.1-ALTER-TABLE'): return ['表 t 存在；具备 ALTER 权限；符合所选算法/锁前提']
    if eid.startswith('15.1-CREATE-INDEX'): return ['表 t 存在；具备 INDEX/ALTER 权限']
    if eid.startswith('15.1-DROP-'): return ['目标对象存在（IF EXISTS 除外）；具备 DROP 权限']
    if eid.startswith('15.1-CREATE-'): return ['具备 CREATE 权限；对象不存在（IF NOT EXISTS/OR REPLACE 除外）']
    if eid.startswith('15.1-ALTER-'): return ['目标对象存在；具备 ALTER 权限']
    if eid.startswith('15.1-RENAME'): return ['源表存在、目标名不存在；具备 ALTER/DROP 与 CREATE/INSERT 权限']
    if eid.startswith('15.1-TRUNCATE'): return ['表存在；具备 DROP 权限；无禁止的外键引用']
    return ['满足该语句权限与对象存在性前提']
def opts(b):
    out=[]
    if b.get('values'): out+=list(b['values'])
    if b.get('choice'): out.append(b['choice'])
    return sorted(set(out))
# branches
branches=[]
for t in tasks:
    eid=t['entry_id']; e=cat[eid]
    for b in S.BRANCHES[eid]:
        if b['key']=='nav-note': continue
        assert b['status'] in STRICT, (eid,b['key'],b['status']); assert b['source_node'] in info,(eid,b['source_node'])
        bid=eid+'#'+b['key']; src=info[b['source_node']]
        row={'id':bid,'entry_id':eid,'entry_name':e['name'],'key':b['key'],'name':b['name'],'choice':b['choice'],'kind':b['kind'],'status':b['status'],'introduced':b['introduced'],'template':b['template'],'preconditions':b['pre'] or auto_pre(eid,b['template']),'dependencies':b['deps'],'conflicts':b['conflicts'],'values':b['values'],'default':b['default'],'repeatable':b['repeatable'],'order':b['order'],'environment':b['env'],'options':opts(b),'note':b['note'],'source_node':b['source_node'],'source_section':src['section'],'source_heading':src['heading'],'source_choice':b['choice'],'help_ids':[e['help_id']] if e.get('help_id') is not None else [],'evidence_level':'documented_manual','behavior_refs':[],'version_basis':('excluded: introduced '+b['introduced']) if b['introduced'] else ('status: '+b['status']+' at '+TARGET),'target':TARGET,'coverage':'version_excluded' if b['status']=='version_excluded' else ('covered' if b['status']=='supported' else b['status'])}
        branches.append(row)
EXTRA={
 '15.1-ALTER-TABLE#validation-generated-add':{'conflicts':[],'options':['WITH VALIDATION','WITHOUT VALIDATION'],'default':'WITHOUT VALIDATION'},
 '15.1-ALTER-TABLE#validation-generated-change':{'conflicts':[],'options':['WITH VALIDATION','WITHOUT VALIDATION'],'default':'WITHOUT VALIDATION'},
 '15.1-ALTER-TABLE#validation-generated-modify':{'conflicts':[],'options':['WITH VALIDATION','WITHOUT VALIDATION'],'default':'WITHOUT VALIDATION'},
 '15.1-CREATE-TABLE#like':{'conflicts':['15.1-CREATE-TABLE#as-select','15.1-CREATE-TABLE#as-table','15.1-CREATE-TABLE#as-values','15.1-CREATE-TABLE#base']},
 '15.1-CREATE-TABLE#like-paren':{'conflicts':['15.1-CREATE-TABLE#as-select','15.1-CREATE-TABLE#as-table','15.1-CREATE-TABLE#as-values','15.1-CREATE-TABLE#base']},
 '15.1-CREATE-TABLE#ignore-replace':{'default':'IGNORE absent => error on duplicate','values':['IGNORE','REPLACE'],'options':['IGNORE','REPLACE']},
 '15.1-CREATE-TABLE#column-null':{'default':'NULL'},
 '15.1-CREATE-TABLE#match':{'default':'SIMPLE'},
 '15.1-CREATE-TABLE#table-row-format':{'default':'DEFAULT'},
 '15.1-CREATE-TABLE#table-row-format':{'default':'DEFAULT'},
 '15.1-CREATE-TABLE#partition-linear':{'conflicts':['15.1-CREATE-TABLE#partition-range-list'],'options':['LINEAR','HASH','KEY']},
 '15.1-CREATE-TABLE#partition-range-list':{'conflicts':['15.1-CREATE-TABLE#partition-linear'],'options':['RANGE','LIST','COLUMNS']},
 '15.1-CREATE-TABLE#partition-subpartition':{'order':'SUBPARTITION BY follows PARTITION BY, before partition definitions','options':['SUBPARTITION','SUBPARTITIONS']},
 '15.1-CREATE-TABLE#maxvalue':{'order':'MAXVALUE must be the last RANGE partition upper bound'},
 '15.1-ALTER-TABLE#algorithm':{'default':'DEFAULT'},
 '15.1-ALTER-TABLE#algorithm-instant':{'conflicts':['15.1-ALTER-TABLE#lock'],'default':'LOCK=DEFAULT'},
 '15.1-ALTER-TABLE#lock':{'default':'DEFAULT','conflicts':['15.1-ALTER-TABLE#algorithm-instant']},
 '15.1-ALTER-TABLE#order-by':{'order':'ORDER BY applies after column/index changes in the same statement','options':['ORDER BY']},
 '15.1-ALTER-TABLE-PARTITION#exchange':{'options':['WITH VALIDATION','WITHOUT VALIDATION'],'default':'WITHOUT VALIDATION','order':'EXCHANGE PARTITION ... WITH/WITHOUT VALIDATION; validation option follows WITH TABLE'},
 '15.1-FOREIGN-KEY#on-delete-cascade':{'conflicts':['15.1-FOREIGN-KEY#on-delete-set-null','15.1-FOREIGN-KEY#on-delete-restrict','15.1-FOREIGN-KEY#on-delete-set-default']},
 '15.1-FOREIGN-KEY#on-delete-set-null':{'conflicts':['15.1-FOREIGN-KEY#on-delete-cascade','15.1-FOREIGN-KEY#on-delete-restrict','15.1-FOREIGN-KEY#on-delete-set-default']},
 '15.1-FOREIGN-KEY#on-delete-restrict':{'conflicts':['15.1-FOREIGN-KEY#on-delete-cascade','15.1-FOREIGN-KEY#on-delete-set-null','15.1-FOREIGN-KEY#on-delete-set-default'],'default':'NO ACTION'},
 '15.1-FOREIGN-KEY#on-delete-set-default':{'conflicts':['15.1-FOREIGN-KEY#on-delete-cascade','15.1-FOREIGN-KEY#on-delete-set-null','15.1-FOREIGN-KEY#on-delete-restrict'],'options':['SET DEFAULT']},
 '15.1-FOREIGN-KEY#on-update-cascade':{'conflicts':['15.1-FOREIGN-KEY#on-update-set-null','15.1-FOREIGN-KEY#on-update-restrict','15.1-FOREIGN-KEY#on-update-set-default']},
 '15.1-FOREIGN-KEY#on-update-set-null':{'conflicts':['15.1-FOREIGN-KEY#on-update-cascade','15.1-FOREIGN-KEY#on-update-restrict','15.1-FOREIGN-KEY#on-update-set-default']},
 '15.1-FOREIGN-KEY#on-update-restrict':{'conflicts':['15.1-FOREIGN-KEY#on-update-cascade','15.1-FOREIGN-KEY#on-update-set-null','15.1-FOREIGN-KEY#on-update-set-default'],'default':'NO ACTION'},
 '15.1-FOREIGN-KEY#on-update-set-default':{'conflicts':['15.1-FOREIGN-KEY#on-update-cascade','15.1-FOREIGN-KEY#on-update-set-null','15.1-FOREIGN-KEY#on-update-restrict'],'options':['SET DEFAULT']},
 '15.1-FOREIGN-KEY#match':{'order':'MATCH follows REFERENCES; ON DELETE/ON UPDATE follow MATCH','default':'SIMPLE','options':['MATCH FULL','MATCH PARTIAL','MATCH SIMPLE']},
 '15.1-CREATE-EVENT#at':{'conflicts':['15.1-CREATE-EVENT#every','15.1-CREATE-EVENT#starts-ends'],'options':['AT']},
 '15.1-CREATE-EVENT#every':{'conflicts':['15.1-CREATE-EVENT#at'],'options':['EVERY','STARTS','ENDS']},
 '15.1-CREATE-EVENT#status':{'default':'ENABLE','options':['ENABLE','DISABLE','DISABLE ON SLAVE']},
 '15.1-CREATE-EVENT#completion':{'default':'NOT PRESERVE','options':['ON COMPLETION PRESERVE','ON COMPLETION NOT PRESERVE']},
 '15.1-CREATE-EVENT#definer':{'order':'DEFINER before EVENT; IF NOT EXISTS after EVENT, before name','options':['DEFINER']},
 '15.1-ALTER-EVENT#definer':{'order':'ALTER DEFINER = user EVENT ...; DEFINER before EVENT','options':['DEFINER']},
 '15.1-ALTER-EVENT#schedule-at':{'conflicts':['15.1-ALTER-EVENT#schedule-every'],'options':['AT']},
 '15.1-ALTER-EVENT#schedule-every':{'conflicts':['15.1-ALTER-EVENT#schedule-at'],'options':['EVERY']},
 '15.1-CREATE-INDEX#visible':{'default':'VISIBLE','options':['VISIBLE','INVISIBLE']},
 '15.1-CREATE-INDEX#index-visible-values':{'default':'VISIBLE'},
 '15.1-CREATE-INDEX#algorithm':{'default':'DEFAULT'},
 '15.1-CREATE-INDEX#lock':{'default':'DEFAULT'},
 '15.1-CREATE-VIEW#check-cascaded':{'conflicts':['15.1-CREATE-VIEW#check-local'],'default':'WITHOUT CHECK OPTION'},
 '15.1-CREATE-VIEW#check-local':{'conflicts':['15.1-CREATE-VIEW#check-cascaded']},
 '15.1-CREATE-TRIGGER#order':{'order':'FOLLOWS/PRECEDES applies only among same table/event/time triggers','options':['FOLLOWS','PRECEDES']},
 '15.1-CREATE-TABLE#start-transaction':{'order':'internal CREATE TABLE ... SELECT binlog path; only BINLOG/COMMIT/ROLLBACK follow','conflicts':['15.1-CREATE-TABLE#like','15.1-CREATE-TABLE#like-paren']},
 '15.1-CREATE-TABLE#table-autoextend':{'default':'0'},
 '15.1-CREATE-TABLESPACE#autoextend':{'default':'0'},
 '15.1-ALTER-TABLESPACE#autoextend':{'default':'0'},
}
for b in branches:
    ex=EXTRA.get(b['id'])
    if ex:
        for k,v in ex.items(): b[k]=v
        if ex.get('options'): b['options']=sorted(set(b.get('options',[])+ex['options']))

POST={
 '15.1-ALTER-TABLE#algorithm':{'template':'ALTER TABLE t ALGORITHM=INPLACE, ADD INDEX idx(c1)','note':'ALGORITHM 与其他 alter_option 并列时用逗号分隔；示例为 ALGORITHM=INPLACE, ADD INDEX'},
 '15.1-ALTER-TABLE#lock':{'template':'ALTER TABLE t LOCK=NONE, ADD INDEX idx(c1)','conflicts':[],'note':'LOCK 与其他 alter_option 并列时用逗号分隔；LOCK=DEFAULT 可与 INSTANT 同用；LOCK=NONE/SHARED/EXCLUSIVE 不能与 INSTANT 同用'},
 '15.1-ALTER-TABLE#algorithm-instant':{'template':'ALTER TABLE t ALGORITHM=INSTANT, ADD COLUMN c2 INT','conflicts':[],'default':'LOCK=DEFAULT','note':'INSTANT 仅允许默认锁（省略 LOCK 或 LOCK=DEFAULT）；不能与 LOCK=NONE/SHARED/EXCLUSIVE 同用；NDB 不支持；与其他 alter_option 用逗号分隔'},
 '15.1-ALTER-TABLE#validation-generated-add':{'template':'ALTER TABLE t ADD COLUMN b INT AS (a + 1) VIRTUAL, WITH VALIDATION','note':'虚拟生成列 ADD 与 WITH/WITHOUT VALIDATION 是两个 alter_option，必须逗号分隔；仅 ADD/CHANGE/MODIFY 虚拟生成列可用；默认 WITHOUT VALIDATION'},
 '15.1-ALTER-TABLE#validation-generated-change':{'template':'ALTER TABLE t CHANGE COLUMN b b INT AS (a + 1) VIRTUAL, WITHOUT VALIDATION','note':'虚拟生成列 CHANGE 与验证子句用逗号分隔；仅虚拟生成列上下文；默认 WITHOUT VALIDATION'},
 '15.1-ALTER-TABLE#validation-generated-modify':{'template':'ALTER TABLE t MODIFY COLUMN b INT AS (a + 1) VIRTUAL, WITH VALIDATION','note':'虚拟生成列 MODIFY 与验证子句用逗号分隔；仅虚拟生成列上下文；默认 WITHOUT VALIDATION；与 WITHOUT 互斥'},
 '15.1-ALTER-TABLE-PARTITION#partition-option-order':{'template':'ALTER TABLE t ADD COLUMN c2 INT PARTITION BY HASH(id) PARTITIONS 4','note':'独立 PARTITION BY 是 partition_options，位于 alter_options 之后且不加逗号；ADD/DROP PARTITION 等分区操作属于 alter_option，多个 alter_option 之间才用逗号'},
 '15.1-CREATE-TEMPORARY-TABLE#partition':{'status':'unsupported','note':'partitioning-limitations: 临时表不能分区；语法可被解析但目标版不支持（保留受限写法，不标 supported）'},
 '15.1-FOREIGN-KEY#on-delete-restrict':{'note':'RESTRICT 立即拒绝；InnoDB 中 NO ACTION 等同 RESTRICT（立即拒绝）；NDB 手册一处称 NO ACTION 延迟到 commit、另一处限制页称按 RESTRICT；8.0.22 目标补丁未另证，NDB 检查时机标 unknown/待核实','engine_semantics':{'InnoDB':'NO ACTION = RESTRICT，立即检查','NDB':'manual conflict: deferred at commit vs treated as RESTRICT; 8.0.22 target timing unknown'}},
 '15.1-FOREIGN-KEY#on-update-restrict':{'note':'RESTRICT 立即拒绝；InnoDB 中 NO ACTION 等同 RESTRICT（立即拒绝）；NDB 手册存在 deferred 与 treated as RESTRICT 两种表述，8.0.22 目标补丁未另证，NDB 检查时机标 unknown/待核实','engine_semantics':{'InnoDB':'NO ACTION = RESTRICT，立即检查','NDB':'manual conflict: deferred at commit vs treated as RESTRICT; 8.0.22 target timing unknown'}},
}
for b in branches:
    po=POST.get(b['id'])
    if po:
        b.update(po)
        if 'options' in po: b['options']=sorted(set(b.get('options',[])+po['options']))
byid={b['id']:b for b in branches}
byid={b['id']:b for b in branches}
# topics
CHILD={'15.1-CREATE-TABLE':['15.1-FOREIGN-KEY','15.1-CHECK','15.1-GENERATED-COLUMN','15.1-AUTO-INCREMENT','15.1-CREATE-TABLE-LIKE','15.1-CREATE-TEMPORARY-TABLE','15.1-CREATE-TABLE-SELECT'],
 '15.1-ALTER-TABLE':['15.1-ALTER-TABLE-PARTITION','15.1-FOREIGN-KEY','15.1-CHECK','15.1-GENERATED-COLUMN'],
 '15.1-ALTER-TABLE-PARTITION':['15.1-CREATE-TABLE'],
 '15.1-CREATE-INDEX':['15.1-CREATE-TABLE'],
 '15.1-CREATE-TRIGGER':[], '15.1-CREATE-VIEW':[]}
topics=[]
for t in tasks:
    eid=t['entry_id']; e=cat[eid]; bs=[b for b in branches if b['entry_id']==eid]
    nav=[]
    if eid in ('15.1-CREATE-FUNCTION-STORED','15.1-CREATE-FUNCTION-LOADABLE'): nav=['create-function']
    if eid in ('15.1-DROP-FUNCTION-STORED','15.1-DROP-FUNCTION-LOADABLE'): nav=['drop-function']
    if eid=='15.1-CREATE-TABLE': nav=['create-table-files','silent-column-changes']; ex=['invisible-columns','create-table-gipks']
    elif eid=='15.1-ALTER-TABLE': ex=['invisible-columns','create-table-gipks']
    else: ex=[]
    snodes=sorted({b['source_node'] for b in bs}-set(nav))
    topics.append({'id':eid,'w00_id':eid,'name':e['name'],'aliases':list(t['aliases']),'category':'DDL','kind':S.TOPIC_KIND.get(eid,'statement'),'summary':S.TOPIC_SUMMARY[eid],'help_ids':[e['help_id']] if e.get('help_id') is not None else [],'source_nodes':list(t['source_nodes']),'syntax_nodes':snodes,'navigation_nodes':nav,'excluded_nodes':ex,'children':CHILD.get(eid,[]),'environment_limited':any(b['environment'] for b in bs),'environments':sorted({x for b in bs for x in b['environment']}),'branch_ids':[b['id'] for b in bs],'branch_count':len(bs),'evidence_level':'documented_manual','behavior_refs':[],'version_basis':VERSION,'target':TARGET})
tb={t['id']:t for t in topics}
# nodes: topics union branch entries for source_node; special overrides
nodes=[]
for n,v in ddl_nodes.items():
    ov=S.NODE_OVERRIDE.get(n,{}); bt=sorted({b['entry_id'] for b in branches if b['source_node']==n})
    if n=='sql-data-definition-statements': topics_n=[]; role='index'; note='15.1 chapter root / index; not a syntax source'
    elif n=='atomic-ddl': topics_n=sorted({'15.1-ATOMIC-DDL'}|set(bt)); role='concept'; note=ov.get('note','')
    else:
        topics_n=sorted(set(overrides for overrides in (ov.get('topics') or sorted({t['id'] for t in topics if n in t['source_nodes']}))) | set(bt))
        if ov.get('role'): role=ov['role']
        elif bt: role='primary'
        elif any(n in t['navigation_nodes'] for t in topics): role='navigation'
        else: role='related'
        note=ov.get('note','')
    nodes.append({'id':'node.'+n,'node':n,'section':v['section'],'heading':v['heading'],'scope':'ddl_15_1','role':role,'topics':topics_n,'introduced':ov.get('introduced'),'later_mentions':ov.get('later_mentions',v['later']),'syntax_authority':role in ('primary','concept'),'note':note,'evidence_level':'manual_index','version_basis':VERSION,'target':TARGET})
for n in refs:
    v=info[n]; ov=S.NODE_OVERRIDE.get(n,{}); bt=sorted({b['entry_id'] for b in branches if b['source_node']==n})
    role=ov.get('role','cross_dependency'); topics_n=sorted(set(ov.get('topics') or S.CROSS_TOPICS.get(n,[]))|set(bt))
    nodes.append({'id':'node.'+n,'node':n,'section':v['section'],'heading':v['heading'],'scope':'cross_ref','role':role,'topics':topics_n,'introduced':ov.get('introduced'),'later_mentions':ov.get('later_mentions',v['later']),'syntax_authority':role=='primary','note':ov.get('note','cross-section dependency; DDL usage only'),'evidence_level':'manual_index','version_basis':VERSION,'target':TARGET})
assert len(nodes)==76
# independent source choices -> branches (many-to-many)
choices=[]; proto_gaps=[]
for c in SC.SOURCE_CHOICES:
    bids=c['branches']; missing=[b for b in bids if b not in byid]
    if missing: proto_gaps.append({'id':'gap.source.'+c['key'],'source':c['source'],'source_node':c['source_node'],'token':c['token'],'reason':'mapped branch missing: '+','.join(missing),'target':TARGET})
    present=[b for b in bids if b in byid]; sts=sorted({byid[b]['status'] for b in present}); cov='mapped' if present else 'gap'
    if present:
        if 'version_excluded' in sts and len(sts)==1: cov='version_excluded'
        elif 'engine_rejected' in sts and len(sts)==1: cov='engine_rejected'
        elif 'parsed_ignored' in sts and len(sts)==1: cov='parsed_ignored'
        elif 'internal_only' in sts and len(sts)==1: cov='internal_only'
    choices.append({'id':'sc.'+c['key'],'key':c['key'],'token':c['token'],'source':c['source'],'source_node':c['source_node'],'context':c['context'],'branch_ids':present,'missing_branch_ids':missing,'coverage':cov,'statuses':sts,'gap':c.get('gap'),'evidence_level':'documented_manual','version_basis':VERSION,'target':TARGET})
# fallback source choices for branches not covered by primary source choices
linked=set()
for c in choices:
    for bid in c['branch_ids']:
        if bid in byid: linked.add(bid)
for t in topics:
    eid=t['id']; un=[b['id'] for b in branches if b['entry_id']==eid and b['id'] not in linked]
    if not un: continue
    e=cat[eid]; helpid=e.get('help_id'); sn=t['syntax_nodes'][0] if t['syntax_nodes'] else t['source_nodes'][0]
    src=('help:'+str(helpid)) if helpid is not None else ('info:'+sn)
    token=t['name']; c={'id':'sc.topic.'+eid,'key':'topic.'+eid+'.family','token':token,'source':src,'source_node':sn,'context':'topic syntax family (fallback source grouping; per-branch source is branch source_node)','branch_ids':un,'missing_branch_ids':[],'coverage':'mapped','statuses':sorted({byid[b]['status'] for b in un}),'gap':'fallback family grouping; primary 104 choices provide clause-level enumeration','fallback':True,'evidence_level':'manual_index','version_basis':VERSION,'target':TARGET}
    choices.append(c); linked.update(un)
# uncovered: authored 12 + source gaps
UNCOVERED=[
 ('column-data-types','CREATE TABLE / ALTER TABLE column data types','完整数据类型目录与取值范围','W00 13 类型 + W01R2 类型条目；W02AR1 只给模板与类型名，不复制类型细则'),
 ('partition-definitions','CREATE TABLE / ALTER TABLE partition_definition','各分区类型完整 VALUES 语法/多列分区细则','26.1/26.2 分区章节；W02AR1 覆盖 PARTITION BY、LINEAR/SUBPARTITION/MAXVALUE 主形态'),
 ('query-semantics','CREATE TABLE SELECT / CREATE VIEW','SELECT 集合运算/连接/子查询/优化语义','15.2 DML；W02AR1 只给 AS SELECT 等壳层'),
 ('routine-body','CREATE PROCEDURE / FUNCTION / TRIGGER / EVENT body','复合语句、游标、处理器、流程控制','15.6 复合语句；W02AR1 只给单语句/复合语句骨架'),
 ('ndb-internals','LOGFILE GROUP / TABLESPACE / NDB comment','NDB 数据文件布局、UNDO 日志内部、节点组规划','25.6 NDB Disk Data；W02AR1 只给语法与依赖'),
 ('engine-attributes','ENGINE_ATTRIBUTE / SECONDARY_ENGINE_ATTRIBUTE','引擎私有 JSON 属性语义','各引擎文档；W02AR1 只给关键字/字符串模板'),
 ('federated-usage','CREATE/ALTER/DROP SERVER','FEDERATED 表连接与远程表使用','FEDERATED 引擎章节；W02AR1 只给 server 定义 DDL'),
 ('srs-wkt','CREATE SPATIAL REFERENCE SYSTEM','WKT DEFINITION 内容与 EPSG 数据','13.4.5 SRS；W02AR1 只给属性壳层'),
 ('instance-internals','ALTER INSTANCE','TLS/密钥环/redo 日志内部配置与运维','8.x/17.x；W02AR1 只给动作与版本边界'),
 ('permissions','all DDL','完整权限矩阵与角色继承','15.7.1.6 GRANT 与各节权限说明；W02AR1 只给主要权限前置'),
 ('identifiers','all DDL','标识符大小写/引用/长度完整规则','11.2.1 + 跨节；W02AR1 只给名字/别名与引号模板'),
 ('engine-internal','all DDL','引擎内部存储/锁/恢复实现与未列明组合','17/25/26 章；不编造未核实行为'),
]
uncovered=[{'id':'uncovered.'+i,'entry_id':'*','item':x,'source_choice':x,'status':'not_split','reason':r,'delegated_to':d,'evidence_level':'manual_index','version_basis':VERSION,'target':TARGET} for i,x,r,d in UNCOVERED]
# corrections
corrections=[
 {'id':'corr.function.create.nav','type':'navigation_correction','entry_ids':['15.1-CREATE-FUNCTION-STORED','15.1-CREATE-FUNCTION-LOADABLE'],'node':'create-function','section':'15.1.14','change':'15.1.14 navigation only; stored syntax 15.1.17/HELP 512; loadable 15.7.4.1/HELP 617; old link retained as navigation only','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.function.drop.nav','type':'navigation_correction','entry_ids':['15.1-DROP-FUNCTION-STORED','15.1-DROP-FUNCTION-LOADABLE'],'node':'drop-function','section':'15.1.26','change':'15.1.26 navigation only; stored drop 15.1.29/HELP 525; loadable 15.7.4.2/HELP 618; 15.7.4.2 not stored syntax','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.alter-event.definer','type':'syntax_correction','entry_ids':['15.1-ALTER-EVENT'],'branch_ids':['15.1-ALTER-EVENT#definer'],'change':'HELP 497: DEFINER sits between ALTER and EVENT; template ALTER DEFINER = CURRENT_USER EVENT ...; not ALTER EVENT ... DEFINER','evidence_level':'documented_help','version_basis':VERSION,'target':TARGET},
 {'id':'corr.alter-routine.deterministic','type':'syntax_correction','entry_ids':['15.1-ALTER-FUNCTION','15.1-ALTER-PROCEDURE'],'change':'HELP 498/501 characteristics exclude [NOT] DETERMINISTIC; deterministic is CREATE-only (HELP 511/512); removed from ALTER supported branches','evidence_level':'documented_help','version_basis':VERSION,'target':TARGET},
 {'id':'corr.event.scheduler','type':'dependency_correction','entry_ids':['15.1-CREATE-EVENT','15.1-ALTER-EVENT'],'change':'CREATE/ALTER EVENT need EVENT privilege; Event Scheduler must be enabled for the event to RUN, not to create/alter it. Removed event_scheduler environment from create/alter branches','evidence_level':'documented_help','version_basis':VERSION,'target':TARGET},
 {'id':'corr.alter-table.validation','type':'syntax_correction','entry_ids':['15.1-ALTER-TABLE'],'branch_ids':['15.1-ALTER-TABLE#validation-generated-add','15.1-ALTER-TABLE#validation-generated-change','15.1-ALTER-TABLE#validation-generated-modify'],'change':'WITH/WITHOUT VALIDATION only with ADD/CHANGE/MODIFY of VIRTUAL generated columns (15.1.9.2; default WITHOUT); partition EXCHANGE has its own WITH/WITHOUT VALIDATION; CHECK uses ENFORCED; removed standalone ALTER TABLE t WITH VALIDATION','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.alter-table.instant-lock','type':'constraint_correction','entry_ids':['15.1-ALTER-TABLE'],'branch_ids':['15.1-ALTER-TABLE#algorithm-instant','15.1-ALTER-TABLE#lock'],'change':'ALGORITHM=INSTANT only with default lock (LOCK omitted or LOCK=DEFAULT); LOCK=NONE/SHARED/EXCLUSIVE incompatible; NDB does not support INSTANT','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.tablespace.engine-ndb','type':'syntax_correction','entry_ids':['15.1-CREATE-TABLESPACE'],'branch_ids':['15.1-CREATE-TABLESPACE#engine','15.1-CREATE-TABLESPACE#engine-ndb'],'change':'NDB tablespace must include USE LOGFILE GROUP; ENGINE=NDB alone invalid; InnoDB branch uses ENGINE=InnoDB','evidence_level':'documented_help','version_basis':VERSION,'target':TARGET},
 {'id':'corr.autoextend.nuance','type':'version_nuance','entry_ids':['15.1-CREATE-TABLE','15.1-CREATE-TABLESPACE','15.1-ALTER-TABLESPACE'],'branch_ids':['15.1-CREATE-TABLESPACE#autoextend','15.1-CREATE-TABLESPACE#autoextend-ndb'],'change':'CREATE TABLE AUTOEXTEND_SIZE and ALTER TABLESPACE AUTOEXTEND_SIZE are 8.0.23+ (excluded); CREATE TABLESPACE HELP 517 lists AUTOEXTEND_SIZE under NDB only; 8.0.22 can parse as NDB clause/parsed-ignored, InnoDB effect is 8.0.23+; not one-size-fits-all','evidence_level':'documented_help+manual','version_basis':VERSION,'target':TARGET},
 {'id':'corr.fk.set-default','type':'semantics_correction','entry_ids':['15.1-FOREIGN-KEY'],'branch_ids':['15.1-FOREIGN-KEY#on-delete-set-default','15.1-FOREIGN-KEY#on-update-set-default'],'change':'SET DEFAULT is recognized by parser but rejected by InnoDB/NDB; marked engine_rejected, not supported','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.fk.match','type':'semantics_correction','entry_ids':['15.1-FOREIGN-KEY'],'branch_ids':['15.1-FOREIGN-KEY#match'],'change':'MATCH FULL/PARTIAL/SIMPLE allowed but MySQL ignores ON DELETE/ON UPDATE in same statement; parser-level accepted/ignored, no MATCH semantics; conflict with action branches','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.fk.no-action','type':'semantics_correction','entry_ids':['15.1-FOREIGN-KEY'],'branch_ids':['15.1-FOREIGN-KEY#on-delete-restrict','15.1-FOREIGN-KEY#on-update-restrict'],'change':'NO ACTION is default and treated as RESTRICT (no deferred checking); RESTRICT/NO ACTION listed together','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.missing-options','type':'coverage_addition','entry_ids':['15.1-CREATE-TABLE','15.1-CREATE-INDEX','15.1-CREATE-EVENT','15.1-FOREIGN-KEY','15.1-CREATE-TABLESPACE'],'change':'Added COLUMN_FORMAT, STORAGE, CONNECTION, PASSWORD (unused), START TRANSACTION (internal), LINEAR/SUBPARTITION/MAXVALUE, DISABLE ON SLAVE values, ON UPDATE values, SET DEFAULT (engine rejected), SECONDARY_ENGINE_ATTRIBUTE; source choices now independently enumerated','evidence_level':'documented_help+manual','version_basis':VERSION,'target':TARGET},
 {'id':'corr.invisible-index','type':'version_distinction','entry_ids':['15.1-CREATE-TABLE','15.1-ALTER-TABLE','15.1-CREATE-INDEX'],'change':'invisible indexes supported in 8.0.22; invisible columns 8.0.23+ excluded','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.version-excluded','type':'version_excluded','entry_ids':['15.1-CREATE-TABLE','15.1-ALTER-TABLE','15.1-ALTER-INSTANCE','15.1-CREATE-PROCEDURE','15.1-CREATE-FUNCTION-STORED','15.1-CREATE-FUNCTION-LOADABLE','15.1-CREATE-TRIGGER','15.1-CREATE-TABLESPACE','15.1-ALTER-TABLESPACE'],'change':'Excluded branches: column VISIBLE/INVISIBLE 8.0.23; GIPK 8.0.30; AUTOEXTEND_SIZE InnoDB 8.0.23; RELOAD KEYRING 8.0.24; IF NOT EXISTS 8.0.29; NDB BLOB_INLINE_SIZE 8.0.30/NDB copy 8.0.27; not uniform across tablespaces','evidence_level':'manual_index','version_basis':VERSION,'target':TARGET},
 {'id':'corr.source-choices','type':'source_coverage_correction','entry_ids':[],'change':'syntax-choices no longer generated by iterating branches; independent SOURCE_CHOICES list from HELP/Info maps many-to-many; gaps reflect missing branch mappings','evidence_level':'documented_help+manual','version_basis':VERSION,'target':TARGET},
]
summary={'target':TARGET,'counts':{'topics':len(topics),'branches':len(branches),'ddl_nodes':53,'cross_refs':23,'nodes_total':len(nodes),'source_choices':len(choices),'uncovered':len(uncovered),'corrections':len(corrections),'version_excluded_branches':sum(1 for b in branches if b['status']=='version_excluded'),'parsed_ignored_branches':sum(1 for b in branches if b['status']=='parsed_ignored'),'engine_rejected_branches':sum(1 for b in branches if b['status']=='engine_rejected'),'internal_only_branches':sum(1 for b in branches if b['status']=='internal_only'),'environment_limited_topics':sum(1 for t in topics if t['environment_limited']),'environment_branches':sum(1 for b in branches if b['environment']),'kinds':dict(collections.Counter(t['kind'] for t in topics)),'nonempty':{k:sum(b[k] not in (None,[],'') for b in branches) for k in ('values','default','order','conflicts','repeatable','dependencies')}},'function_navigation':{'create':{'node':'create-function','role':'navigation','stored':['15.1-CREATE-FUNCTION-STORED','15.1.17','create-procedure',512],'loadable':['15.1-CREATE-FUNCTION-LOADABLE','15.7.4.1','create-function-loadable',617]},'drop':{'node':'drop-function','role':'navigation','stored':['15.1-DROP-FUNCTION-STORED','15.1.29','drop-procedure',525],'loadable':['15.1-DROP-FUNCTION-LOADABLE','15.7.4.2','drop-function-loadable',618]}},'sources':{'info_sha256':hashlib.sha256((B/'official/mysql-8.0.info.gz').read_bytes()).hexdigest(),'w00_catalog_sha256':hashlib.sha256((B/'data/catalog.jsonl').read_bytes()).hexdigest(),'w01r2_help_sha256':hashlib.sha256((W01/'data/help-map.jsonl').read_bytes()).hexdigest(),'source_sha256_sha256':hashlib.sha256((ROOT/'reviews/breadth-8022/W01R2/source.sha256').read_bytes()).hexdigest()},'note':'W02AR2 DDL documentation-only increment; source choices independently enumerated; no DB execution/behavior upgrade; no manual/HELP body copied.'}
jl(D/'topics.jsonl',topics); jl(D/'branches.jsonl',branches); jl(D/'nodes.jsonl',nodes); jl(D/'source-choices.jsonl',choices); jl(D/'syntax-choices.jsonl',choices); jl(D/'uncovered.jsonl',uncovered); jl(D/'corrections.jsonl',corrections)
(L/'build.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False))
