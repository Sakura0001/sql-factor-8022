"""Join the original branch and conflict IDs to supplemental checks. Preserve historical grades."""
import argparse
import json
from pathlib import Path
from collections import Counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PLANS = {
'15.1-ALTER-INSTANCE': {
1:'独立密钥环实例按空表和带行加密表分组，比较轮换前后表可读性、元数据和重启后校验和。只记录状态，不采集密钥。',
2:'在日志加密开与关的两套临时实例，比较日志轮换前后相同事务的顺序、可读性和失败阶段。与表空间加密分开记录。',
3:'单独记录默认与管理通道加载前后上下文状态和诊断。配置有效与无效分组，失败后对照原上下文是否保持。',
4:'对一次性空实例和已有表的副本分别记录 redo 初态、状态切换反馈、重复动作及恢复后行集。仅列设计，不在共享实例切换。',
5:'先按构建和组件库存分层，记录目标版本的语法边界。将版本不支持和组件未安装分别归类，不引用其他小版本成功记录。'},
'15.1-ALTER-LOGFILE-GROUP': {
1:'NDB 空组与已有文件组对照，增加独立文件前后按节点核文件名、组号、可用空间和原文件数。',
2:'固定引擎和文件组，在独立副本比较 1048575、1048576、1048577 字节，记录归整值、警告与失败残留。',
3:'存在组和缺失组分别配同一合法大小，核错误阶段与各节点文件库存。引擎不可用作为独立前提。'},
'15.1-ALTER-TABLESPACE': {
2:'分离活跃、排空中和非活跃 UNDO 空间，记录有无长事务时状态序列，设观察期限，超时不判完成。',
3:'普通空间改名前后分别比较加密属性 Y 和 N，核表所属空间、存量行和重启回读。缺密钥环单独记。',
4:'NDB 空空间和已有数据空间分别添加独立与重名文件，按节点比较文件大小、总数和原表数据。',
5:'空 JSON、单键对象及错误 JSON 各用独立空间。分别核解析、元数据保留和引擎实际使用，不能互相推导。'},
'15.1-CREATE-FUNCTION-LOADABLE': {
1:'仅用预置可信测试库。固定返回类型，对照声明前后函数库存和空值调用。库缺失与符号缺失分别记录。',
2:'每次只改一个语法项，分别改条件子句、缺 RETURNS、缺库名和内置同名，按错误阶段及注册表无新增核对。',
3:'同一受控测试库分别核普通和聚合入口，比较空组、单行、两行及 NULL 的返回与聚合元数据。',
4:'在预置可信库的一次性实例，按注册前、注册后、新会话及重启后四阶段比较函数条目和相同参数返回。',
5:'64 与 65 字符分别交叉标识符引用、四种返回类型和普通或聚合声明，记录解析结果及失败后无登记。'},
'15.1-CREATE-LOGFILE-GROUP': {
1:'NDB 各节点核同一初始大小配默认和显式缓冲大小，分别记录组号、UNDO 文件和实际分配字节。',
5:'同名异文件、异名同文件和与表空间同名分别建对照。核诊断与原组、原文件是否保留。'},
'15.1-CREATE-TABLESPACE': {3:'一次性实例比较唯一名、重名与同文件不同名的 UNDO 空间，按名称、文件和状态检查，无需借用普通空间证据。'},
'15.1-DROP-EVENT': {3:'一次性调度器用一次性事件，按尚未执行、开始标记已写和已结束分组。核事件目录、结束标记和重复执行次数，限定等待时间。'},
'15.1-DROP-FUNCTION-LOADABLE': {
1:'缺失名称分别用限定名、非限定名和条件删除，核告警、错误与存储函数及可加载函数库存。',
2:'仅限预置测试函数，比较注销前、注销后新会话及重启后调用与元数据。验证同库其他测试入口仍可用。',
3:'区分组件、插件和独立登记来源，按所有者比较移除请求的诊断、注册状态和调用结果，不在本套件卸载组件。'},
'15.1-DROP-LOGFILE-GROUP': {
1:'独立 NDB 测试组在无依赖时按节点核删除前后目录和文件，再核第二次同名操作。',
2:'对比仍有表空间依赖和依赖已释放的两组，核失败侧原映射、存量行以及成功侧组是否消失。',
3:'按组号追踪仅变更组内文件与移除整组两条路径，区分文件数变化、名称复用与组身份。'},
'15.1-DROP-PROCEDURE': {3:'只读记录 automatic_sp_privileges 的既有配置，按初态分组观察删除后例程库存、再次调用和同名重建，不修改用户及授权。'},
'15.1-DROP-FUNCTION-STORED': {3:'对照无重名与预置同名可加载函数环境，记录限定和非限定解析结果及两类库存。删除后用固定入参复查对象身份。'},
'15.1-DROP-TABLESPACE': {3:'仅比较临时自建 UNDO 空间的活跃、排空中和非活跃副本。核拒绝时元数据保持和允许时文件、目录一致性，排除系统空间。'},
'15.2-HANDLER': {10:'主键顺序 1、2、3，正常读到 2 后比较普通刷新和带读锁刷新。持锁报错后解锁，以原别名连读 1、2，关闭后再读核 1109。'},
'15.2-IMPORT-TABLE': {
1:'专用可导入环境以合成 SDI 和对应数据作基线，缺定义或缺数据文件分开。核导入后结构、索引和逐行结果。',
3:'固定测试目录，对比无匹配、单匹配、多匹配及其中一个同名冲突。逐表记录成功与失败残留，不用总返回码代替。',
4:'固定源表含 NULL、重复二级键及非 ASCII，导入后按主键和二级索引各读一次，核类型、排序规则和增量写入。',
5:'在允许导入目录内比较缺失文件和空参数，目录受限作为独立实例条件。记录首个错误阶段和目录无新增表。'}
}


def rows(path):
    return list(map(json.loads,(ROOT/path).read_text(encoding='utf8').splitlines()))


def render():
    designs = rows('docs/sql-8022/simple-cases/index.jsonl')
    cases = {c['case_id']:c for c in designs}
    old = rows('reviews/breadth-8022/ddl-dml-dql-20261228/branches.jsonl')
    overlay = {f'{topic}#B{n}':v for topic,d in PLANS.items() for n,v in d.items()}
    assert len(overlay)==35 and overlay.keys()=={b['branch_id'] for b in old if not b['next_check']}
    topics = ['模块\t主题\t分支数\t独立组数\t关联范围\t用例 ID']
    for sid in sorted({b['branch_id'].split('#')[0] for b in old}):
        entries=[b for b in old if b['branch_id'].split('#')[0]==sid]
        attached=[k for k,v in cases.items() if sid in v['topic_ids'] and v['executed']]
        assert attached,sid
        scope='限定初态，见用例'
        if sid.endswith(('LOGFILE-GROUP','INSTANCE','FUNCTION-LOADABLE','-IMPORT-TABLE','-LOAD-DATA','-LOAD-XML')):
            scope='仅语法或拒绝路径'
        elif sid.endswith('-SERVER'):
            scope='仅本地定义'
        elif sid.endswith('-EVENT'):
            scope='仅禁用事件'
        topics.append('\t'.join([entries[0]['module'],sid,str(len(entries)),str(len(attached)),scope,', '.join(attached)]))
    assert len(topics)==90
    lines = ['分支 ID\t原等级\t本轮状态\t组合设计与判据']
    complete = []
    for b in old:
        key = b['branch_id']
        check = b['next_check'] or overlay[key]
        assert check.strip()
        record = dict(branch_id=key,module=b['module'],citation=b['citation'],next_check=check,
                      source='supplement' if key in overlay else 'original')
        if key in overlay:
            status = '仅设计'
            if key=='15.2-HANDLER#B10':
                assert cases['reg-edge-handler']['executed']
                record['case_id']='reg-edge-handler'
                status='两轮对照 reg-edge-handler'
            lines.append('\t'.join([key,b['citation'],status,check]))
        complete.append(json.dumps(record,ensure_ascii=False))
    assert len(complete)==709 and len({b['branch_id'] for b in old})==709
    controls = ['历史分歧 ID\t独立用例 ID\t核对范围']
    claims = json.loads((ROOT/'knowledge/8022/knowledge.json').read_text())['claims']
    for c in claims:
        if c['status']!='conflict':
            continue
        cid=c['claim_id']
        theme=cid.split('.')[1]
        if theme=='S-prepare-context':
            ids=['reg-edge-bind-reuse','reg-edge-bind-fresh']
        elif theme in ('T-type-date','T-type-datetime','T-type-bit','T-charset-pairs'):
            ids=['reg-edge-binary']
        else:
            types={'T-type-binary':['BINARY(4)'],'T-type-varbinary':['VARBINARY(4)'],
                   'T-type-tinyint':['TINYINT'],'O-trigger-read-new-gen':['BINARY(4)','VARBINARY(4)']}[theme]
            event=next((e for e in ('assign','update','delete') if e in cid),'read')
            storage='STORED' if 'stored' in cid else 'VIRTUAL'
            ids=[k for k,v in cases.items() if v.get('matrix')=='trigger'
                 and v['factors'] in [dict(type=t,storage=storage,event=event) for t in types]]
            assert len(ids)==len(types)
        assert all(cases[k]['executed'] for k in ids)
        controls.append('\t'.join([cid,', '.join(ids),cases[ids[0]]['focus']]))
    assert len(controls)==29
    print('709 branch designs',Counter(b['module'] for b in old),'35 added, 28 conflict controls')
    return {'topics.tsv':topics,'checks.tsv':lines,'branch-plans.jsonl':complete,'conflicts.tsv':controls}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    for name,lines in render().items():
        data='\n'.join(lines)+'\n'
        if args.write:
            (HERE/name).write_text(data,encoding='utf8')
        assert (HERE/name).read_text(encoding='utf8')==data, name
