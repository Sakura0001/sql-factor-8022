"""Write a new local document batch from immutable labels and historical step references."""
from pathlib import Path
import json,sys,hashlib
p=Path(__file__).resolve().parent
root=p.parents[3]
sys.path.insert(1,str(root/'docs/sql-8022'))
import engine_cases as e
dispatch=json.loads((p/'dispatch.json').read_text())
base=root/dispatch['output']
old=root/'breadth-work/e25'
handoff=root/dispatch['expected']
assert not handoff.exists() and not base.exists()
source=(p.parent/'E25/step-map.jsonl').read_bytes()
assert hashlib.sha256(source).hexdigest()==e.DIGEST
hist={x['branch_id']:x for x in map(json.loads,source.splitlines())}
branches=list(map(json.loads,(old/'branches.jsonl').read_text().splitlines()))
topics=list(map(json.loads,(old/'index.jsonl').read_text().splitlines()))
assert len(branches)==7 and len(topics)==2
(base/'topics').mkdir(parents=True)
projection='SELECT ENGINE, SUPPORT, TRANSACTIONS, XA, SAVEPOINTS FROM information_schema.ENGINES ORDER BY ENGINE'
def design(detail,commands,control):
    steps=['SELECT VERSION()',projection,*commands,control,projection]
    lines=[]
    for step in steps:
        if step.startswith('-- '):lines.append(step)
        else:lines.extend([step+';','SHOW WARNINGS;'])
    return detail+'\n\n'+e.RULE+'\n\n```sql\n'+'\n'.join(lines)+'\n```'
def one(detail,commands):
    return design('前提为已有 PROCESS 权限、InnoDB 可用。'+detail,commands,'SHOW ENGINE INNODB STATUS')
def many(detail,commands):
    return design('先确认清单可见，以本组初始清单为基准。'+detail,commands,'SHOW ENGINES')
tests={
e.ONE:[
('引擎名、大小写与语法边界','缺少可用 NDB 环境的对照，未知引擎错误无法说明其他环境中 NDB 的状态。',
 one('固定引擎，比较大小写两种写法的 Type、Name、Status 列序及空串、NULL 标志，动态正文不比较。更换引擎后单列行数。MYISAM 可用时观察是否成功零行。仅在已独立确认名称未知时预期 1286，清单缺项本身不足以确认。NDB 可用、已知但禁用或条件不明均跳过该负例。依次只改变后缀、引擎或额外词，末四条语法反例预期各为 1064。恢复到合法 INNODB STATUS 应成功。',[
 'SHOW ENGINE INNODB STATUS','show engine innodb status','-- 仅在 MYISAM 可用时','SHOW ENGINE MYISAM STATUS','-- 仅在 NOSUCHENGINE 确认为未知名称时','SHOW ENGINE NOSUCHENGINE STATUS','-- 仅在 NDB 被确认为未知名称时','SHOW ENGINE NDB STATUS','-- 以下每项从合法语句单独变换','SHOW ENGINE INNODB','SHOW ENGINE INNODB STATUSX','SHOW ENGINE STATUS','SHOW ENGINE INNODB STATUS EXTRA'])),
('MUTEX 的成功空集与非空集','现有五次 MUTEX 没有非空样本。历史设置及 NULL 标志均不能确定未返回行的原因。',
 one('固定既有采集条件，不调整监控。依次只改引擎名，PERFORMANCE_SCHEMA 不可用时跳过对应行。成功时核三列 Type、Name、Status，行数可变。非空时仅记行数和各列 NULL 数，零行仍核列头。若报错则无成功行集，单独记录。最后仅换回 INNODB STATUS 核合法查询仍可用。',[
 'SHOW ENGINE INNODB MUTEX','-- 仅当 PERFORMANCE_SCHEMA 可用','SHOW ENGINE PERFORMANCE_SCHEMA MUTEX','SHOW ENGINE INNODB MUTEX'])),
('运行状态与清单的粒度','单个运行的 Name 去重数不能代表其他配置或时刻，也未绑定内存统计值。',
 one('要求 PERFORMANCE_SCHEMA 可用。固定 STATUS 后缀，对比两种引擎的三列结构。分别在本地统计总行数、Name 非空值去重数、NULL 数和空串数。另采六列 SHOW ENGINES，按引擎名核对本次清单，不能用清单行数推断状态行数。末尾以 INNODB STATUS 复核三列。',[
 'SHOW ENGINE INNODB STATUS','SHOW ENGINE PERFORMANCE_SCHEMA STATUS','SHOW ENGINES'])),
('受限调用的历史边界',e.GAPS[e.ONE+'#B4'],'只保留历史引用，无新增 SQL，不据调用成败推定直接语句的权限判据。')],
e.ALL:[
('同义写法与系统表投影','历史 #20 只有一次五列投影，无法核对前后稳定性，也没有投影 COMMENT。',
 many('两种 SHOW 均应返回 Engine、Support、Comment、Transactions、XA、Savepoints。先各自检查引擎名为空或重复的异常，再按 ENGINE 校验双向键差。两种 SHOW 逐键比较全部六列，Comment 只在本地比较相等性，等长不足以判等。系统表含 COMMENT，本组投影主动省略。对齐 ENGINE 后仅比 SUPPORT、TRANSACTIONS、XA、SAVEPOINTS，逐列保留 SQL NULL，两端均为 NULL 才在空值比较中相等。忽略行序。最后用普通形式复查。',['SHOW ENGINES','SHOW STORAGE ENGINES'])),
('附加子句的证据范围','带 STORAGE 的过滤负例没有历史步骤。LIMIT 和 ORDER BY 也没有本分支的错误码证据。',
 many('先分别运行普通和 STORAGE 正例。每次仅附加一种子句。语法不含 LIKE、WHERE 或 FROM，普通形式三项参照历史预期 1064。STORAGE 三项是语法推导的待验反例，按实际返回记录错误码，不沿用普通形式的实测标记。分别恢复合法形式，复核六列与当次键集。',[
 'SHOW ENGINES',"SHOW ENGINES LIKE 'Inno%'","SHOW ENGINES WHERE Support='DEFAULT'",'SHOW ENGINES FROM d','SHOW ENGINES','SHOW STORAGE ENGINES',"SHOW STORAGE ENGINES LIKE 'Inno%'","SHOW STORAGE ENGINES WHERE Support='DEFAULT'",'SHOW STORAGE ENGINES FROM d','SHOW STORAGE ENGINES'])),
('可用状态与空组','B3 自身零引用。B1 的样本未见 DISABLED，仍缺该状态及不同默认引擎的对照。',
 many('按本次清单对各 Support 值分别构造引擎键集合，再与 SHOW 和分组结果核对。对 DEFAULT、YES、NO、DISABLED 各核行数和键集，未知状态另列。没有匹配时分组结果不产生该组，筛选明细为空，单独 COUNT(*) 则返回一行零。NO 表示不支持，DISABLED 表示支持但已禁用。仅观察现状，不改变配置。最后复核普通形式。',[
 'SHOW ENGINES','SELECT SUPPORT, COUNT(*) AS n FROM information_schema.ENGINES GROUP BY SUPPORT ORDER BY SUPPORT',*[q for state in ('DEFAULT','YES','NO','DISABLED') for q in [f"SELECT ENGINE FROM information_schema.ENGINES WHERE SUPPORT = '{state}' ORDER BY ENGINE",f"SELECT COUNT(*) AS n FROM information_schema.ENGINES WHERE SUPPORT = '{state}'"]]]))]}
def encode(records):return ''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in records)
home=['# MySQL 8.0.22 · 引擎查询文档独立修订','','E25R2 由验收方基于 E25 独立修正。没有新增实测。','',
      '[索引](index.jsonl) · [分支](branches.jsonl) · [原审查](../../reviews/breadth-8022/core-loop/E25/assessment.md)','']
for t in topics:
    sid=t['id']
    form='SHOW ENGINE engine_name {STATUS | MUTEX}' if sid==e.ONE else 'SHOW [STORAGE] ENGINES'
    t['gaps']=[g for _,g,_ in tests[sid]]
    home.extend([f"- [{t['name']}]({t['path']})　"+e.NOTES[sid]])
    page=[f"# {t['name']} · MySQL 8.0.22",'',sid+'　风险 '+t['risk']+'　[返回](../README.md)','',
          '```text',form,'```','',e.NOTES[sid],'','本页针对 8.0.22，手册节点覆盖 8.0 系列，不外推后续补丁的行为。历史步骤均无绑定，新增对照未执行。','',
          ' · '.join(f'[{sec} {node}](https://dev.mysql.com/doc/refman/8.0/en/{node}.html)' for node,sec in t['sections'].items()),'']
    for i,(title,gap,test) in enumerate(tests[sid],1):
        key=f'{sid}#B{i}'
        b=next(b for b in branches if b['branch_id']==key)
        assert b['criteria_steps']==[] and b['citation']==hist[key]['citation']
        b.update(scope=e.history(root,sid,i,hist[key]),gap=gap,next_check=test)
        page.extend([f"## B{i} {title} · {b['citation']}",'',b['scope'],'','缺口　'+gap,'',test,''])
    (base/t['path']).write_text('\n'.join(page))
(base/'index.jsonl').write_text(encode(topics))
(base/'branches.jsonl').write_text(encode(branches))
(base/'README.md').write_text('\n'.join(home+['',*e.CROSS[:-1]])+'\n')
handoff.write_text('# E25R2 · 验收方独立修正\n\n'+dispatch['marker']+'\n\n依据第 114 轮 E25，未派新会话。原 E25 与未发的 E25R1 准备记录保留。\n\n[目录](../e25r2/README.md)含 README、两主题、index.jsonl 和 branches.jsonl。7 分支共 35 步，6 observed，1 candidate，无绑定。仅修正文档，六组只读设计未运行，受限调用无操作。未补 DISABLED、非空 MUTEX、NDB 可用环境或 STORAGE 过滤实测。校验结果另见验收方记录。\n')
