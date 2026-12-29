"""Join original IDs, reference evidence and queue entries. Validate independent subspaces."""
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from itertools import product, combinations
from lanes import history as h
from review import decisions

# Design denominators independent of the generators. Only multiply compatible axes.
SHAPE='solo first last'
TX='commit abort'
DIMS={
    'HB':[('键序',SHAPE),('入口','alter create'),('算法','default copy online'),('存量','overlap cross repeated empty missing sqlnull')],
    'HW':[('键序',SHAPE),('操作','force secondary'),('写入','collision repeat append move reuse ignore other remove'),('结局','commit savepoint abort')],
    'HN':[('键序',SHAPE),('入口','alter create'),('注入','fix undo keep handoff')],
    'HC01':[('初态','plain multi'),('结局',TX)],
    'HC02':[('调度','same split save keep old clean fixback twice')],
    'HC03':[('写入','same replace update'),('结局',TX)],
    'HC04':[('空值位置','tail lead both full'),('结局',TX)],
    'HC05':[('列','VIRTUAL STORED'),('调度','commit abort p q keep')],
    'HC06':[('键序',SHAPE),('隔离','REA REP'),('释放','COMMIT ROLLBACK')],
    'HR':[('类型','SIGNED UNSIGNED'),('成员顺序','2-6 6-2 2-5 5-2')],
    'HU':[('键序',SHAPE),('结局',TX)],
    'HQ':[('键序',SHAPE),('唯一性','1 0'),('输入','empty absent null')],
    'HD':[('结局',TX)],'HI':[('列来源','instant material'),('结局',TX)],
    'HP':[('算法','inplace copy')],'HF':[('结局',TX)],'HL':[('隔离','RC RR')],
    'HV':[('列','VIRTUAL STORED'),('结局',TX)],'HG':[('主键','ASC DESC'),('合并','AND OR')],
    'HS':[('聚合','SUM GROUP_CONCAT')],'HJ':[('载入','IGNORE REPLACE')],'HK':[('列序','ASC DESC')],
    'HX':[('复用','replace none')]
}

def matrix(rows,table):
    counts,links=[],[]
    assert set(DIMS)=={r['族'] for r in rows}
    for name,dims in DIMS.items():
        selected=[r for r in rows if r['族']==name]
        keys={tuple(r['取值'].split()):r['任务'] for r in selected}
        space=set(product(*(vals.split() for _,vals in dims)))
        assert len(selected)==len(keys) and space==keys.keys(),(name,space-keys.keys(),keys.keys()-space)
        n=0
        for i,j in combinations(range(len(dims)),2):
            for a,b in product(dims[i][1].split(),dims[j][1].split()):
                hits=sorted(v for k,v in keys.items() if (k[i],k[j])==(a,b))
                assert hits
                links.append([name,dims[i][0],a,dims[j][0],b,len(hits),hits[0]])
                n+=1
        counts.append([name,' × '.join(f'{key}({v})' for key,v in dims),len(space),len(keys),n,
                       sum(r['级别']=='P0' for r in selected),0])
    table('matrix',['族','维度','定义组合数','设计数','已设计取值对','P0','目标已测'],counts)
    table('pairs',['族','因子1','取值1','因子2','取值2','设计数','样例任务'],links)

def keyed(file,field,n):
    with file.open(encoding='utf8') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    mapping={r[field]:r for r in rows}
    assert len(mapping)==len(rows)==n, file
    return mapping

# Corroborating directions for pre-existing tasks only. Do not assert the original trigger.
ADJ={
 '8.0.22-F042':('D09','核目标是否有不可见索引和行复制拓扑。'),
 '8.0.24-F032':('D07','另需已部署加密行日志环境；保留真实日志错误归属。'),
 '8.0.26-F068':('D09','需另证并行回放依赖与写集合。'),
 '8.0.27-F027':('D08','限定可丢弃副本，需中止阶段及恢复后字典、锁和事务证据。'),
 '8.0.31-F025':('C04','仅作分区基线，分区表达式字符集转换另核。'),
 '8.0.33-F004':('D13','记录内存峰值和恢复。普通压力不证明内部边界。'),
 '8.0.34-F004':('D13','只记录内存观测，不能据此判断对齐分配。'),
 '8.0.35-F004':('C07 C08 C21','交换两表合并对账。内部回滚阶段需补证。'),
 '8.0.35-F008':('D09','另需 ROW 模式、多列唯一前缀与写集合证据。'),
 '8.0.36-F004':('D13','记录 online log 配额和积压，区分容量与判重终止。'),
 '8.0.37-F013':('D08','核恢复后列序。实际行版本需要额外证据。'),
 '8.0.40-F013':('D13','重建临时文件 IO 仅作容量观察。'),
 '8.0.40-F014':('D02','多索引内部并行度需补证。'),
 '8.0.40-F045':('J-K09','SHOW INDEX 核生成列属性。')
}
BOUNDARY={
 'C01':'需证明主键和元素均空闲，页锁存器状态另取证。',
 'C02':'需关联两次写入和日志批次，叶与非叶内部差异不能从行集推断。',
 'C03':'须确认同列双键获准及两键各自的实际访问计划。',
 'C04':'须同时证实删除已应用、C 提交和 B 结局的顺序。',
 'C05':'需对照生成表达式、NULL 桶与真实索引访问。',
 'C06':'原键必须是同一 UNIQUE 定义中的 ARRAY，证明写入与改表重叠。',
 'M05':'须确认前导列访问和主键重数，比较无 DDL 轮。',
 'M10':'失败后仍要核归属，Not a Bug 不作为已确认缺陷。',
 'M12':'参考例为普通索引，唯一性和重建是派生条件。',
 'M16':'须证实成员记录锁，MDL 等待不替代。',
 'R01':'EXPLAIN 必须确认 index_merge，禁用合并作对照。',
 'R06':'须确认同一连接和同一预编译句柄。',
 'R08':'同句柄空→非空→空，核末次直发与预编译读回。'
}
RAW_NOTES={
 '8.0.22-F015':'需区分即时列旧行与物化对照。',
 '8.0.32-F005':'需同时取得即时加列、重建及旧行默认值证据。',
 '8.0.24-F027':'需确认级联删除及生成列索引归属。',
 '8.0.26-F036':'需保存锁范围，业务 1062 不证明锁类型。',
 '8.0.29-F022':'COPY 因重复失败为邻近对照，未证明 DDL 日志内部错误。',
 '8.0.31-F009':'仅两行合成文件，需证明 LOAD 与 ALTER 实际重叠。',
 '8.0.41-F007':'需核换主键算法、方向和自增分配。',
 '8.0.41-F019':'需本表 purge 及重建重叠证据，未展开空间索引变体。'
}

# Card families have broad and sometimes overlapping origins. Pin the actual
# motivation of each derivative instead of copying all sources of a card.
BINDING={
    'HC01':'8.0.41-F015','HC02':'BUG-104626 BUG-117237 BUG-67500',
    'HC03':'BUG-116142','HC04':'BUG-116502','HC05':'8.0.26-F146','HC06':'8.0.22-F010',
    'HB':'8.0.30-F023 8.0.22-F010','HW':'8.0.22-F010','HN':'8.0.30-F023 BUG-104626',
    'HR':'BUG-109544','HU':'8.0.22-F010','HQ':'BUG-113557 BUG-118299 8.0.29-F110',
    'HD':'BUG-104626','HP':'8.0.40-F046','HF':'8.0.41-F013','HV':'8.0.30-F019 BUG-119742',
    'HG':'8.0.41-F020','HS':'8.0.35-F010'
}

def build_extra(job,table,old):
    snap=json.loads((h.SRC/'snapshot.json').read_text(encoding='utf8'))
    for path,digest in snap['sha256'].items():
        if path.startswith('knowledge/mysql-history/'):
            assert hashlib.sha256((h.SRC/path.split('/')[-1]).read_bytes()).hexdigest()==digest,path
    assert (h.SRC.parent/'load.tsv').read_bytes()==b'3\t10\t300\n4\t40\t400\n'
    raw=keyed(h.SRC/'bug-scenarios.tsv','条目ID',1937)
    issues=keyed(h.SRC/'issues.tsv','item',1922)
    reports=keyed(h.SRC/'reports.tsv','bug_id',23)
    cards=keyed(h.SRC/'cards.tsv','id',76)
    audit=keyed(h.SRC/'audit.tsv','id',76)
    result=keyed(h.SRC/'results.tsv','case_id',799)
    factors=keyed(h.SRC.parent/'factors.tsv','原ID',1250)
    assert set(raw)==set(issues)|{'BUG-'+b for b in reports if 'BUG-'+b in raw}
    assert set(audit)==set(cards) and set(result)==set(h.REF)
    assert Counter(r['state'] for r in result.values())=={'双轮差异':49,'双轮符合':750}
    assert set(ADJ)<=issues.keys() and all(set(ref.split())<=old for ref,_ in ADJ.values())
    rel=defaultdict(set)
    related=defaultdict(set)
    refs=defaultdict(list)
    for cid,x in h.REF.items():
        assert result[cid]['state']==x['state'] and result[cid]['cards'].split()==x['factors']
        assert int(result[cid]['steps_planned'])==len(x['steps'])
        for c in x['factors']:
            assert c in cards
            refs[c].append(cid)
    for k,s in raw.items():
        if k in issues:
            assert issues[k]['ids']==s['Bug编号'] or (k in ('8.0.30-F026','8.0.41-F028') and not issues[k]['ids'] and s['Bug编号']=='未编号'),k
            selected=set(filter(None,issues[k]['cards'].split(',')))
        else:
            selected={c for c,d in cards.items() if s['Bug编号'] in d['sources'].split(',')}
        assert selected<=cards.keys()
        for c in selected:
            rel[c].add(k)
            related[k].add(c)
    assert set(reports)<={b for s in raw.values() for b in s['Bug编号'].split(',')}
    rows=sorted(h.cases(),key=lambda r:(r['级别'],r['组'],r['任务']))
    assert len(rows)==len({x['任务'] for x in rows})==384
    matrix(rows,table)
    by_card,by_issue,by_factor=defaultdict(list),defaultdict(list),defaultdict(list)
    by_ref=defaultdict(list)
    for r in rows:
        cid=r['任务']
        fids=r['原始选项或分支'].split()
        assert set(fids)<=factors.keys(),(cid,fids)
        for f in fids: by_factor[f].append(cid)
        selected=r['因子卡'].split()
        assert set(selected)<=cards.keys()
        sources=set(r['原始条目'].split())
        for c in selected:
            by_card[c].append(cid)
        sources.update(BINDING.get(r['族'],'').split())
        if cid=='HS-GROUP_CONCAT':sources.add('8.0.35-F009')
        assert sources and sources<=raw.keys(),(cid,sources)
        r['原始条目']=' '.join(sorted(sources))
        for k in sources: by_issue[k].append(cid)
        for key in r['参考例'].split(): by_ref[key].append(cid)
        job(cid,r['组'],r['级别'],'历史对照' if r['阶段']=='CONTROL' else '历史并发',
            r['族'],r['阶段'],r['标题'],r['场景'])
    assert set(RAW_NOTES)=={k for k in by_issue if not related[k]}
    head=list(rows[0])
    table('history',head,[list(r.values()) for r in rows])
    table('first',head,[list(r.values()) for r in rows if r['级别']=='P0'])
    factor_rows=[]
    for k,d in factors.items():
        factor_rows.append([k,d['证据级别或选项名'],d['关联分析'],d['候选入口'],
                            ' '.join(by_factor[k]),'关联选项或分支，按任务 SQL 确定子条件' if by_factor[k] else '沿用原判定，未新增直接绑定'])
    table('factor-delta',['原ID','选项或证据','原关联分析','原候选入口','增补任务','范围'],factor_rows)
    triage=[]
    reviewed=decisions()
    risk=re.compile('在线|原地|INPLACE|重建|主键|唯一|DDL|多值|生成列|虚拟列|行日志|键冲突|二级索引|索引合并|ALTER TABLE|重准备|外键|函数索引|索引构建|建索引',re.I)
    for k,d in raw.items():
        src=issues.get(k,{})
        trigger=d['触发场景']
        chosen=sorted(related[k])
        ids=by_issue.get(k,[])
        if ids:
            status='新增关联'
            reason=RAW_NOTES.get(k,'') or ' '.join(BOUNDARY[c] for c in chosen if c in BOUNDARY)
            reason=reason or '按关联任务取独立初态、预期行和访问计划；仅覆盖具体子条件。'
        elif k in ADJ:
            status='原任务邻近'
            reason=ADJ[k][1]
        elif chosen:
            status='保留参考'
            reason='仅作分支基线或专项线索，未新增对应并发任务。见卡 '+' '.join(chosen)
        elif risk.search(trigger+' '+src.get('oracle','')+' '+src.get('trigger','')):
            status,reason=reviewed.pop(k)
        else:
            status='未选入'
            reason='当前描述未建立与建键、冲突写入、恢复或读回的直接关联。'
        links=[b+' '+reports[b]['status']+' / '+reports[b]['reported_versions'] for b in d['Bug编号'].split(',') if b in reports]
        triage.append([k,d['Bug编号'],d['版本'],d['记录性质'],' | '.join(links),trigger,src.get('oracle',''),
                       src.get('status','独立报告'),src.get('anchor',''),src.get('missing_in_anchor',''),
                       ' '.join(chosen),status,reason,ADJ.get(k,('',''))[0],' '.join(ids),d['官方链接']])
    assert not reviewed,reviewed.keys()
    table('origins',['条目ID','Bug编号','条目版本','性质','报告状态与报告版本','触发','原检查点','旧库匹配','旧库样本','样本缺词',
                     '卡','去向','范围与待补证据','原任务邻近','增补关联任务','原链接'],triage)
    card_rows=[]
    for k,c in cards.items():
        a=audit[k]
        assert len(refs[k])==int(c['count'])
        status='已关联增补' if by_card[k] else ('独立参考，未纳入验收' if refs[k] else '版本或环境专项，见 manual.md')
        card_rows.append([k,c['name'],c['trigger'],c['oracle'],c['sources'],' '.join(sorted(rel[k])),a['main'],a['example'],
                          a['transfer'],a['task'],len(refs[k]),c['diff'],c['example'],status,' '.join(by_card[k])])
    table('cards',['卡','名称','条件','检查点','来源编号','原始条目','旧库签名数','样本','原700签名数','原样本','参考例数',
                   '历史差异数','参考示例','去向','增补关联任务'],card_rows)
    controls=[]
    for cid,r in result.items():
        controls.append([cid,r['cards'],r['ids'],r['state'],r['steps_run'],r['steps_planned'],r['expected'],r['actual'],
                         ' '.join(by_ref[cid])])
    table('references',['参考例','卡','来源编号','原版8.0.22结果','历史执行步骤','设计步骤','首差预期','首差实际','直接引用任务'],controls)
