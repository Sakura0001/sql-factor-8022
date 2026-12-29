"""Per-task readback guidance and offline comparison of evidence supplied by the executor."""
import json

# Minimum indexes on the main table. The complete inventory comes from the independent
# schema contract, including engine-created supporting keys. Auxiliary tables are separate.
EXTRA = {
    'HB':('', 'um'), 'HN':('', 'um'), 'HW':('um','um'), 'HR':('um','um'),
    'HQ':('um','um'), 'HU':('um','um'), 'HV':('um','um'),
    'HC01':('', ''), 'HC02':('a','a ub'), 'HC03':('u1','u1 u2'),
    'HC04':('', 'u'), 'HC05':('', 'ug'), 'HC06':('um','um'),
    'HD':('a','a ub'), 'HI':('a','a'), 'HJ':('a','a'), 'HP':('a','a ub'),
    'HF':('ug','ug ix'), 'HL':('a','a'), 'HG':('ia ib','ia ib'),
    'HS':('a','a ub'), 'HK':('k','k'), 'HX':('a','a')
}
NEW = {'K01':'ub','K02':'ub','K03':'ubv','K04':'ubv','K05':'uv','K06':'us','K07':'ub',
       'K08':'uf','K09':'ug','K10':'ug','K11':'ug','K12':'ub uv','K17':'PRIMARY','K20':'uid',
       'K21':'ub','R14':'iv','R15':'ivs','R16':'ie','R17':'ig','R19':'useq','R26':'ft',
       'R27':'ip','R28':'iv','M14':'ub','P14':'ub','C02':'ub','C03':'ub','C04':'ub'}

def inventories(k,route):
    if k=='D01':
        return [],[]   # Must be filled from the actual defect contract.
    if route in EXTRA:
        old,new=EXTRA[route]
        if k.startswith('HC01-multi-'):
            old=new='um'
        if route=='HW' and '-secondary-' in k:new+=' it'
        return ['PRIMARY']+old.split(),['PRIMARY']+new.split()
    old=['ua','ib']
    if route!='K17':old.insert(0,'PRIMARY')
    if route in ('K22','K23','K25','R20'):old.append('us')
    if route=='R10' or k in ('A01','B08','B09'):old.append('uv')
    if k=='D15':old.append('ub')
    new=old.copy()
    if route=='R22':new.remove('PRIMARY')
    if route in ('M01','M04','M05'):new.remove('ua')
    if route=='M01':new.append('ua_new')
    if route=='M06':new.remove('ib')
    extra={'A13':'us uv','A19':'ux','D15':''}.get(k,NEW.get(route,''))
    return old,new+extra.split()

def focus(k,route):
    if k=='D01':return '替换为真实复现表及列。按旧版和修复版各自的契约推导预期，核对同键主人的前后变化。'
    if k=='A02':return '未填充时只余原两行，含 v、s。ua 的 30、ib 和 ub 中的 (100,3) 均不存在，100 只归 1。另验改键失败不改值、删除后可复用。'
    if k=='B09':return '核两个被替换主键、插入主键和非冲突标记。逐项比 trace_t 的 op、rid、aval、vval 与次数，探针回滚后再查。'
    if k in ('C18','C19'):return '先证 p1 为空，变更后 p1 本身应'+('消失' if k=='C18' else '保留且为空')+'。按提交账本核 p0 原行、标记和各键。'
    if k=='D15':return '同名报错后 ub 仍是 v 上普通索引，不能只查名称。旧 ua、ib 与数据不变。'
    if k=='A21':return 'v 有 NULL，失败后仍无显式主键。查 id=1 的 v IS NULL 和原键 ua。'
    if k=='A13':return 'us(s) 和 uv(v) 分别对照空串、零和 SQL NULL，核 HEX(s) 及每个值下的主键重数。'
    if k in ('A16','A17','A19'):return '分别按基列重算 '+("JSON_UNQUOTE(JSON_EXTRACT(doc,'$.code')) 与 gx" if k=='A19' else 'ABS(v) 与 g')+'。更新前后两端与 NULL 桶均逐主键核对。'
    if k=='A12':return '按 (v,b) 的实际列序核复合唯一性，再按 b 与 v 分别反查同租户、跨租户、NULL 和撤销行。'
    if route=='HQ':return '仅查 tenant=7 时应返回 [1,2,3] 各一次。按默认、主键、um 逐项比较，严禁用 DISTINCT 遮掉重复。'
    if route in ('HW','HU','HB','HN','HR','HC06','HV') or k.startswith('HC01-multi-'):
        return '保留原 JSON 及数组次序。按完整键展开后，逐成员比对所有主键和重数。核已释放成员、冲突成员、空数组行与跨租户复用。'
    if route=='HC03':return 'k=10、20、30 逐个比对 PRIMARY、u1、u2，尤其核旧主键已消失，等价双键各自实际被选。'
    if route=='HC04':return '按实际元组用 <=> 逐列匹配。尾 NULL、首 NULL、双 NULL 分开查。全非空重复仍存在时 u 必须未发布。'
    if route=='HC05':return '核 n 原值、ABS(n)、g 与 ug，按 7、9、NULL 分别列出主键。撤至 q 后 7 无主。'
    if route=='HG':return '禁用合并、确认 index_merge、主键读三路比较有序主键，额外核 ia 与 ib 各自返回的行。'
    if route=='HS':return '复用原句柄并直发相同聚合，空→有值→空的末次须为 NULL，换新连接复查。'
    if route=='HP':return '分别留存首次重复失败无 ub、清重重提仅一个 ub、同名拒绝后 ub 未变、后续 ix 成功四个时点。'
    if route=='HI':return '按 id 对比 v 的历史默认值、显式值和撤销值；同列物化对照必须相同。'
    if route=='HK':return '核真实主键方向及自增返回值。记录跳号，检查已提交主键不会被重新分配。'
    if route=='HL':return '按 a 的 10、15、20 三值及整个区间查主键归属，核邻键等待对象和阻塞解除后可写。'
    if route=='HX':return '仅余 2、3。按 a=10 核是否已换主或为空，复读不得出现已删除的 1。'
    if route=='HJ':return '分别核两行输入、警告及替换前后 10 的所有者，按原主键探测残留。'
    if route in ('HC02','HD'):return '按 b=100、200、300 和标记值核所有者；持续重复时先验原表及未发布状态，再独立记录清重重提。'
    if route in ('K10','K11','R17','R18','K09'):return '按 b+1 独立重算 g，查更新前后两个值和 NULL。查生成列与索引是否同步生效。'
    if route=='HC01':return '主键 3 与成员 6 的有无均须符合事务结局，确认原两份文档未变。'
    if route=='HF':return '重算 ABS(x)，对照父表、子表 pid 路径、g=7 与 x=±7。级联删除与撤销分别验。'
    if route=='P15':return '核不含分区列的唯一键被拒，ub 不得残留。比对每个分区的 (id,p)、(a,p) 与 ib 的键归属。'
    if route.startswith('P'):return '按 (id,p) 保留完整行，按 (a,p) 及生效的 (b,p) 查归属。各分区行合并后与全表对照。交换时两表分别和合并都要核。'
    return {
      'K03':'按 (b,v) 判重，对比同 b 异 v、部分 NULL。','K04':'按 (b DESC,v ASC) 核两个方向、相同前导值及范围端点。',
      'K05':'uv 上逐个非空值与全部 NULL 行对账。','K06':'按 LEFT(s,3) 及目标排序规则判重，核 HEX(s)、前缀长度与完整原值。',
      'K07':'ub 不可见仍须拒绝重复。独立会话允许使用不可见索引后核执行计划，结束即关闭。',
      'K08':'基列 v 与 ABS(v) 两端核归属，正负同绝对值和 NULL 分开查。',
      'K12':'ub、uv 各自对照 PRIMARY，禁止只创建一把键或一行覆盖两个旧主键。',
      'K13':'确认 ib 从普通改为唯一，同名不能代表约束生效。','K15':'同名 ua 从 a 切到 b。分别试旧值可复用、新值被拒。',
      'K16':'ua 的键列从 (a,id) 收紧到 a，核旧合法数据是否仍满足新定义。',
      'K17':'以 b 为新主键，原无显式主键阶段勿 FORCE PRIMARY。','K18':'新主键为 b，保留 id 业务归属，核旧 id 的复用规则。',
      'K19':'按完整 (b,id) 判重并查同 b 多行，不能仅按 b 拒绝。','K20':'以 b 为主键，同时逐行核 uid(id) 保留的唯一性。',
      'K21':'z 默认值 0 与 ub 必须同时生效或同时不存在。','K24':'比较转换前原整数、转换后精确存储值与索引命中，区分舍入和重复。',
      'M01':'仅新名 ua_new 存在并正确判重，旧名不可再用。','M02':'不可见 ua 继续约束写入。经允许的独立会话检查其访问路径。',
      'M03':'恢复可见后核 ua 的可用性和写约束。','M04':'确认 ua 消失，非冲突主键复用 a 应按删除后规则成功。','M05':'旧 ua 不得残留，核删除后 a 可复用。',
      'M06':'ib 已移除，ua 仍可查且仍判重。','M13':'查 t_new 与 t 名称互斥，旧名不得指向另一份数据。','M14':'核改名及 ub 同步生效，失败回原名且无半套结构。',
      'R22':'无显式主键时用独立全扫核对，不强制 PRIMARY。按实际唯一键定位。',
      'R26':'全文索引用固定分词设置的无 DDL 副本生成词项预期。记录 MATCH 真实访问和返回主键。',
      'R27':'核 ST_SRID、ST_AsBinary 与空间范围内外主键，用独立几何计算对照 ip 命中。',
      'R19':'新增 seq 每行非空且唯一，核已分配值与下一次合法自增。','R29':'v 消失，z=9，列序正确，b 与原行逐一对应。',
      'C05':'核源表完整，dst 逐列对应源 id,a,b，ub 判重有效。','C06':'源表不变，失败时 dst 和其索引均不得残留。'
    }.get(route, ('核目标列定义与字符权重、长度及 HEX(s)，同权重不同字节不能误覆盖原行。' if route in ('K22','K23','K25','R20','R21') else
                 '重算 g=b+1，核基列及生成列的 NULL、旧值和新值。' if route in ('K09','K10','K11','R17','R18') else
                 '逐列核列序、默认值、旧行映射及未涉及的载荷，按旧键和生效的新键分别查原值、现值与空档。'))

def detail(k,route,us):
    notes=[]
    for flags,note in [
      ('U06 U07 U08 U09 U42','核撤销范围、同笔合法行及回滚后空档。'),
      ('U10 U11 U12 U16 U27 U40','旧键、临时键、新键逐一反查，核每次移交及两侧相邻正常提交。'),
      ('U13 U14 U41 U43','失败/取消现场先验已提交行与旧约束，重提另验，禁止后轮覆盖。'),
      ('U21 U22 U23 U24 U25 U36','逐条核影响行、警告、跳过/替换对象与关联副作用次数。'),
      ('U15 U17 U37 U38 U39','按实际提交与发布先后验快照、锁释放及非冲突通道。'),
      ('U44 U45','恢复或同位点追平后在独立连接重查行、定义与键归属，副本不做试写。'),
      ('U46 U47 U48','逐批核全部已确认提交、标记行与残留，不能用吞吐量替代对账。')]:
        if set(flags.split()) & set(us.split()):notes.append(note)
    return focus(k,route)+''.join(notes)

def auxiliary(k,route):
    named={'B09':'trace_t','B10':'src_t','B19':'v_write','B21':'par','B22':'src','D09':'replica'}
    if k in named:return named[k]
    return {'R23':'par','M10':'par','P12':'swap_t','P13':'swap_t','HF':'p','HD':'src','C05':'dst','C06':'dst'}.get(route,'')

def duplicate_keys(k,route,names,published):
    # Distinct, isolatable unique constraints. Two identical definitions may report either key.
    if k=='D01':return ''
    unique=set('ua ua_new uv ub ubv us uf ug uid useq ux um u a k'.split())
    if route=='HC03':return 'u1|u2' if published else 'u1'
    if k=='D15':unique.discard('ub')
    if route=='HQ' and '-0-' in k:unique.discard('um')
    if route=='K16' and not published:unique.discard('ua')
    if published and route=='K13':unique.add('ib')
    if published and route in ('K17','K18','K19','K20'):unique.add('PRIMARY')
    return ' '.join(n for n in names if n in unique) or 'PRIMARY'

def read_sql(k,route,published=True):
    if k=='D01':return '使用原缺陷实际库表和稳定业务键，独立全列读回并与旧版同序对照。'
    table='t_new' if published and route in ('M13','M14') else 't'
    order='id,p' if route.startswith('P') else 'id,a' if route in ('K17','K18','K19','R22') else 'id'
    hint=' IGNORE INDEX (ua,ib)' if 'PRIMARY' not in inventories(k,route)[int(published)] else ' FORCE INDEX (PRIMARY)'
    q='SELECT * FROM '+table+hint+' ORDER BY '+order
    return f'SHOW CREATE TABLE {table}; SHOW INDEX FROM {table}; EXPLAIN {q}; {q};'

def make(job,expected):
    k,lane,level,kind,route,phase,title,us=job
    old,new=inventories(k,route)
    before,after=columns(k,route)
    return {'任务':k,'组':lane,'级别':level,'阶段':phase,'目标':title,'独立预期依据':expected,
            '保留原结构时索引':' '.join(old),'变更生效时索引':' '.join(new),
            '原列':before,'生效后列':after,'关联对象':auxiliary(k,route),
            '保留原结构时判重':duplicate_keys(k,route,old,False),'变更生效时判重':duplicate_keys(k,route,new,True),
            '原结构基础读回':read_sql(k,route,False),'变更成功后基础读回':read_sql(k,route),
            '专项核对':detail(k,route,us),
            '通过前必验':'完整列与重数、索引定义和真实路径、约束正反写、事务结局、换连接复查。见 CORRECTNESS.md。'}

def brief(row):
    return ('**判定前必查**　'+row['专项核对']+' 原结构索引 '+(row['保留原结构时索引'] or '按原缺陷')+
            '，生效后索引 '+(row['变更生效时索引'] or '按原缺陷')+'。'+
            (' 生效后分别制造单键冲突 '+row['变更生效时判重']+'。' if row['变更生效时判重'] else '')+
            ('另对账 '+row['关联对象']+'。' if row['关联对象'] else '')+
            '按[正确性核验](../CORRECTNESS.md)逐行、逐键比较并换连接复查。仅返回 OK 不能通过。')

def _recorded(s):
    return isinstance(s,str) and s.strip().upper() not in ('','OK','PASS','TRUE','成功','正常','通过','待填','N/A','-','无','一致')

def _canon(a):
    return json.dumps(a,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))

def compare(key,record,plan):
    """Check reported arrays without discarding duplicate rows, NULLs or column types."""
    def need(ok,msg):
        if not ok:raise ValueError(key+' '+msg)
    def rows(label,value,size=None):
        need(isinstance(value,list),label+' 须为行数组')
        for row in value:
            need(isinstance(row,list) and row and (size is None or len(row)==size),label+' 列数或行格式错误')
        return _canon(value)
    def equal_rows(label,expected,actual,size=None):
        if rows(label,expected,size)==rows(label,actual,size):return
        first=next((i for i,(a,b) in enumerate(zip(expected,actual),1) if _canon(a)!=_canon(b)),
                   min(len(expected),len(actual))+1)
        need(False,f'{label} 第 {first} 行起不一致，预期 {len(expected)} 行，实得 {len(actual)} 行')
    checks=record.get('validation')
    need(isinstance(checks,list) and checks,'缺少逐轮 validation')
    seen=set()
    for x in checks:
        need(isinstance(x,dict) and _recorded(x.get('round')),'缺少轮次')
        label=x['round']
        need(label not in seen,'轮次重复 '+label)
        seen.add(label)
        branch=x.get('branch')
        need(branch in ('published','retained'),label+' 结构分支未确认')
        for field in ('ledger','structure','transaction','cleanup_checks'):
            need(_recorded(x.get(field)),label+' 缺少证据定位 '+field)
        cols=x.get('columns')
        need(isinstance(cols,list) and cols and all(_recorded(c) for c in cols) and len(set(cols))==len(cols),label+' 缺少完整列清单')
        wanted=plan['生效后列' if branch=='published' else '原列'].split()
        need(not wanted or cols==wanted,label+' 列清单缺项或列序错误')
        for field in ('base','reread'):
            equal_rows(label+' '+field,x.get('expected'),x.get(field),len(cols))
        if key!='D01':
            need(bool(x['expected']),label+' 主表不应全空')
        indexes=x.get('expected_indexes')
        need(isinstance(indexes,dict) and all(_recorded(k) and _recorded(v) for k,v in indexes.items()),label+' 索引定义不完整')
        need(indexes==x.get('actual_indexes'),label+' 索引定义不一致')
        old=set(plan['保留原结构时索引'].split())
        new=set(plan['变更生效时索引'].split())
        must=old if branch=='retained' else new
        need(must<=indexes.keys(),label+' 缺少计划中的索引 '+str(sorted(must-indexes.keys())))
        need(not ((old|new)-must)&indexes.keys(),label+' 残留不应存在的索引')
        read=x.get('reads')
        need(isinstance(read,list),label+' 缺少 reads')
        verified=set()
        positive=set()
        for p in read:
            need(isinstance(p,dict) and _recorded(p.get('predicate')),label+' 缺少索引查询条件')
            target=p.get('target')
            need(_recorded(target) and target in indexes and target!='PRIMARY',label+' 目标二级索引错误')
            need(p.get('key')==target and p.get('base_key') in ('PRIMARY','ALL'),label+' 未证明两条独立访问路径')
            need(p['base_key']!='PRIMARY' or 'PRIMARY' in indexes,label+' 未声明主键')
            need(_recorded(p.get('plan')),label+' 缺少 EXPLAIN 证据位置')
            for field in ('base','actual','default','reread'):
                equal_rows(label+' '+target+' '+field,p.get('expected'),p.get(field))
            verified.add(target)
            if p['expected']:positive.add(target)
        missing=set(indexes)-{'PRIMARY'}-verified
        need(not missing,label+' 未逐键复核 '+str(sorted(missing)))
        need(not verified-positive-{'um','ft','ip'} or not x['expected'],label+' 仅有空结果，未证明索引能查到存量行 '+str(sorted(verified-positive)))
        aux=x.get('related',{})
        need(isinstance(aux,dict) and set(plan['关联对象'].split())<=aux.keys(),label+' 缺少关联对象核对')
        for obj,test in aux.items():
            need(isinstance(test,dict) and _recorded(test.get('proof')),label+' 缺少关联对象证据')
            for field in ('actual','reread'):
                equal_rows(label+' '+obj+' '+field,test.get('expected'),test.get(field))
        # Exact observations are captured in the evidence, including actual conflicting key.
        tests=x.get('writes')
        need(isinstance(tests,list) and tests,label+' 缺少约束验证')
        modes=set()
        refused=set()
        for i,w in enumerate(tests,1):
            need(isinstance(w,dict) and _recorded(w.get('sql')),label+' 缺少写探针')
            need(w.get('kind') in ('legal','duplicate'),label+' 探针类型错误')
            modes.add(w['kind'])
            expected=w.get('expected')
            need(isinstance(expected,list) and len(expected)==3 and type(expected[0]) is int and
                 expected[0]>=0 and (expected[1] is None or type(expected[1]) is int) and
                 (expected[2] is None or _recorded(expected[2])),label+' 写结果应为 [错误码,影响行数,冲突键]')
            need(_canon(expected)==_canon(w.get('actual')),label+' 写探针返回与预期不一致')
            need(_recorded(w.get('read_sql')),label+' 缺少写后即时查询')
            equal_rows(label+f' 写探针 {i} 即时读回',w.get('after_expected'),w.get('after_actual'),len(cols))
            if w['kind']=='legal':
                need(expected[0]==0 and type(expected[1]) is int and expected[1]>0 and expected[2] is None,label+' 合法写未生效')
            else:
                need(expected[0]!=0 and expected[2] in indexes and expected[1] in (None,0),label+' 重复写未被预期键拒绝')
                refused.add(expected[2])
        required=plan['变更生效时判重' if branch=='published' else '保留原结构时判重'].split()
        for group in required:
            need(refused.intersection(group.split('|')),label+' 缺少指定唯一键拒绝探针 '+group)
        need('legal' in modes and any(w['kind']=='legal' and w['after_expected'] for w in tests),
             label+' 缺少合法写与写后存活行')
    if key.startswith('HP-'):
        need(len(checks)>=4 and checks[0]['branch']=='retained' and
             all(r['branch']=='published' and 'ix' not in r['actual_indexes'] for r in checks[1:3]) and
             checks[-1]['branch']=='published' and 'ix' in checks[-1]['actual_indexes'],
             '未覆盖首次失败、重提、同名拒绝与后继 ix')

def example(plan,branch="published"):
    """Empty result skeleton, never prepopulate measured data or PASS decisions."""
    published=branch=='published'
    keys=plan['变更生效时索引' if published else '保留原结构时索引'].split()
    if published and plan['任务'].startswith('HP-'):keys.append('ix')
    conflicts=plan['变更生效时判重' if published else '保留原结构时判重'].split()
    casts=[dict(target=n,predicate='',base_key='',key='',plan='',expected=None,base=None,actual=None,default=None,reread=None)
           for n in keys if n!='PRIMARY']
    def probe(group):
        return dict(kind='duplicate' if group else 'legal',sql='',expected=[None,None,group] if group else None,
                    actual=None,read_sql='',after_expected=None,after_actual=None)
    return dict(round='',branch=branch,ledger='',structure='',transaction='',cleanup_checks='',
                columns=plan["生效后列" if published else "原列"].split(),expected=None,base=None,reread=None,expected_indexes=dict.fromkeys(keys,''),
                actual_indexes={},reads=casts,related={n:dict(proof='',expected=None,actual=None,reread=None)
                for n in plan['关联对象'].split()},
                writes=[probe(g) for g in conflicts]+[probe(None)])

def columns(k,route):
    if k=='D01':return '',''
    if route in EXTRA:
        names={'HC03':'id k v','HC05':'id n g','HC04':'id a b','HI':'id a b v','HK':'id k',
               'HF':'id pid x g','HV':'id j g'}
        spec=names.get(route,'id tenant j' if route in ('HC01','HB','HN','HR','HU','HQ','HW','HC06') else 'id a b')
        return spec,spec
    old='id a b v s'
    if route.startswith('P'):old+=' p'
    if route=='K09':old+=(' doc gx' if k=='A19' else ' g')
    if route=='R27':old+=' pt'
    new={'R04':'z id a b v s','R05':'id a z b v s','R06':'id a b v s z','R07':'id a b s',
         'R08':'id b a v s','R09':'v id a b s','R13':'id b a_new v s','M07':'id a_new b v s',
         'R29':'b id a z s','R19':'id a b v s seq'}.get(route,old)
    if route in ('K10','K11','R17','R18'):new+=' g'
    if route in ('K21','C01'):new+=' z'
    return old,new
