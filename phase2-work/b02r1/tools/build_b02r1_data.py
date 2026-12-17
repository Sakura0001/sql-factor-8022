"""Build B02R1 records/bindings/criteria from frozen B02R1 specs and double runs. Preserves A03/B01 records."""
import json, copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CAND=ROOT/'phase2-work/candidate-b02r1/sprint8022'
B02=ROOT/'phase2-work/candidate-b02/sprint8022'
P=CAND/'phase2'; BUILD='e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c'; TARGET='8.0.22'
CARDS=['F-HEX','F-CONCAT','F-TRIM','F-CAST','F-COALESCE','F-IFNULL','F-ROUND','F-DATE_ADD','F-JSON_EXTRACT','F-COUNT','F-SUM','F-ROW_NUMBER','F-RANK','C00']
CARDSET={'P2-'+c for c in CARDS}
SHARED=['setup.db','setup.use','setup.names','setup.sqlmode']
def read(p): return json.loads(Path(p).read_text())
def lines(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def wr_json(p,o): Path(p).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def wr_lines(p,rows): Path(p).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows))
# specs and runs
SPECS={
 'functions':{'path':'phase2/evidence/specs/p2-b02-functions.json','spec':read(CAND/'phase2/evidence/specs/p2-b02-functions.json')},
 'c00':{'path':'phase2/evidence/specs/p2-b02-c00.json','spec':read(CAND/'phase2/evidence/specs/p2-b02-c00.json')},
 'extra':{'path':'phase2/evidence/specs/p2-b02r1-extra.json','spec':read(CAND/'phase2/evidence/specs/p2-b02r1-extra.json')},
}
RUNS={}
for name,stem in [('functions','p2-b02-functions'),('c00','p2-b02-c00'),('extra','p2-b02r1-extra')]:
 for side in 'ab':
  rel=f'phase2/evidence/runs/{stem}-{side}.json'; d=read(CAND/rel); RUNS[name+'-'+side]={'path':rel,'run':d,'labels':{s['label']:s['seq'] for s in d['steps']}}
# expected criteria from spec (not from observed run rows)
WARN_EXPECT={
 ('functions','setup.sqlmode'):([['Warning',3135]],1),
 ('c00','setup.sqlmode'):([['Warning',3135]],1),
 ('extra','setup.sqlmode'):([['Warning',3135]],1),
 ('functions','cast.warn'):([['Warning',1292]],1),
 ('c00','u8.ddl'):([['Warning',3719],['Warning',3778]],2),
 ('c00','u8.unique.ddl'):([['Warning',3719],['Warning',3778]],2),
}
def expected_steps(spec_name,labels):
 out={}
 for lab in labels:
  st=next(x for x in SPECS[spec_name]['spec']['steps'] if x['label']==lab)
  e={'sql':st['sql'],'errno':st.get('expect_errno',0)}
  if 'expect_rows' in st: e['rows']=st['expect_rows']
  if (spec_name,lab) in WARN_EXPECT:
   w,c=WARN_EXPECT[(spec_name,lab)]; e['warnings']=w; e['warning_count']=c
  out[lab]=e
 return out
# existing B02 base
base_recs=lines(B02/'phase2/records.jsonl')
base_bind=read(B02/'phase2/fact-bindings.json')
b02_recs={r['id']:r for r in base_recs if r['id'] in CARDSET}
old_recs=[r for r in base_recs if r['id'] not in CARDSET]
# per-fact labels / extra info
SPEC_LABELS={
 'P2-F-HEX.literal-types':['hex.basic'],
 'P2-F-HEX.binary-edge':['hex.basic','hex.edge'],
 'P2-F-HEX.table-columns':['hex.ddl','hex.seed','hex.table'],
 'P2-F-COUNT.group':['count.ddl','count.seed','count.group'],
 'P2-F-ROW_NUMBER.invariant':['window.ddl','window.seed','window.row_invariant'],
 'P2-F-ROW_NUMBER.outer-sort':['window.ddl','window.seed','window.row_outer'],
 'P2-F-RANK.ties-gaps':['window.ddl','window.seed','window.rank_compare'],
 'P2-F-RANK.unique-order':['window.ddl','window.seed','window.rank_unique'],
 'P2-F-RANK.global':['window.ddl','window.seed','window.rank_global'],
}
EXTRA={
 'F-HEX':[{
   'slug':'internal-zero','spec':'extra','labels':['hex.internal'],
   'statement':"内部含 00 且两侧有非零字节时保留零：HEX(X'410042')='410042'、HEX(X'4142')='4142'、HEX(X'41004200')='41004200'；HEX('')=''。",
   'conditions':{'inputs':"X'410042', X'4142', X'41004200', ''"}}],
 'F-CONCAT':[{
   'slug':'plain-text-probe','spec':'extra','labels':['concat.plain'],
   'statement':"纯文本端 CONCAT('A','B')：HEX='4142'、CHARSET='utf8mb4'、COLLATION='utf8mb4_0900_ai_ci'；与二进制端 CHARSET/COLLATION='binary' 对照。",
   'conditions':{'inputs':"'A','B'"}}],
 'F-COALESCE':[{
   'slug':'raw-values','spec':'extra','labels':['coalesce.raw'],
   'statement':"无外层 CAST 的原表达式值：COALESCE(NULL,1,'abc')='1'、COALESCE(NULL,'abc',1)='abc'；CHARSET 均为 utf8mb4。外层 CAST AS CHAR 仅用于展示，见 mixed-types。",
   'conditions':{'inputs':"int/string mixtures; no outer CAST"}}],
 'F-IFNULL':[{
   'slug':'direct','spec':'extra','labels':['ifnull.direct.ddl','ifnull.direct.seed','ifnull.direct'],
   'statement':"同一源表/同一 fallback 的直接查询：t_ifnull_direct 行 1 NULL→'fallback'、CONCAT 包装 '[fallback]'；行 2 ''→''/'[]'；行 3 'A'→'A'/'[A]'。",
   'conditions':{'table':'t_ifnull_direct(id INT, v VARCHAR(5))','rows':"3 行；与 t_ifnull 同源值",'fallback':"'fallback'"}}],
 'F-ROUND':[{
   'slug':'raw-values','spec':'extra','labels':['round.raw'],
   'statement':"无外层 CAST 的原值：ROUND(2.5)='3'、ROUND(-2.5)='-3'、ROUND(2.5e0)=2.0、ROUND(-2.5e0)=-2.0（本构建近似半值偶舍入）。",
   'conditions':{'inputs':'2.5, -2.5 (DECIMAL); 2.5e0, -2.5e0 (DOUBLE)','build':'8.0.22 e4d95450…'}}],
 'F-DATE_ADD':[{
   'slug':'materialized-types','spec':'extra','labels':['date.type.ddl','date.type.seed','date.type.ctas','date.type.meta','date.type.read'],
   'statement':"真实 DATE/DATETIME 列经 CTAS 物化：DATE_ADD(d,INTERVAL 1 DAY) 的 DATA_TYPE='date'、DATE_ADD(dt,INTERVAL 1 HOUR) 的 DATA_TYPE='datetime'；读出 2020-02-01 / 2020-02-01 00:30:00。",
   'conditions':{'table':'t_date_type(id INT, d DATE, dt DATETIME)','materialized':'t_date_type_p AS SELECT DATE_ADD(d,INTERVAL 1 DAY) a, DATE_ADD(dt,INTERVAL 1 HOUR) b FROM t_date_type'}}],
}
STMT={
 'P2-F-HEX.literal-types':"HEX 把数字转成整数的十六进制表示、把字符串转成字节的十六进制表示：HEX('A')='41'、HEX('AB')='4142'、HEX(255)='FF'、HEX('255')='323535'。",
 'P2-F-HEX.binary-edge':"HEX 保留内部零字节和尾随空格，空串→空串、NULL→NULL：HEX('')=''、X'4100'→'4100'、X'4120'→'4120'、X'414200'→'414200'、X'00'→'00'、HEX(NULL)=NULL。",
 'P2-F-CONCAT.binary-type':"二进制端：HEX(CONCAT(X'41',X'42'))='4142'、CHARSET=COLLATION='binary'；HEX(CONCAT(X'41','B'))='4142'、CHARSET='binary'。纯文本端另见 plain-text-probe。",
 'P2-F-TRIM.table-columns':"表列 v VARCHAR(10)、b VARBINARY(10)：行 1 CONCAT('[',TRIM(v),']')='[A]'、CONCAT('[',TRIM(BOTH 'x' FROM v),']')='[  A  ]'、HEX(TRIM(BOTH X'00' FROM b))='41'/HEX(TRIM(TRAILING X'00' FROM b))='0041'；行 2 '[xxAxx]'、'[A]'、'4120'/'4120'；行 3 '[]'、'[   ]'、''/''。",
 'P2-F-COALESCE.mixed-types':"外层 CAST AS CHAR 后的展示：COALESCE(NULL,1,2)→'1'、COALESCE(NULL,1.5,2.5)→'1.5'、COALESCE(NULL,1,'abc')→'1'、COALESCE(NULL,'abc',1)→'abc'；混合字符串结果 CHARSET='utf8mb4'。原表达式值见 raw-values；外层 CAST 不作为原返回类型证据。",
 'P2-F-IFNULL.persisted':"持久化结果：t_ifnull_p 的 v 为 varchar，行 1 NULL→'[fallback]'、行 2 ''→'[]'、行 3 'A'→'[A]'（CTAS 持久化，不替代 direct 直接查询）。",
 'P2-F-ROUND.exact-approx':"外层 CAST AS SIGNED 后：精确 DECIMAL 半值 ROUND(2.5)=3、ROUND(-2.5)=-3、ROUND(1.5)=2、ROUND(-1.5)=-2（远离零）；近似 DOUBLE 半值在本构建按偶数 ROUND(2.5e0)=2、ROUND(-2.5e0)=-2。原值见 raw-values。",
 'P2-F-DATE_ADD.month-end':"字符串字面量直接查询：DATE_ADD('2020-01-31',INTERVAL 1 MONTH)='2020-02-29'、DATE_ADD('2021-01-31',INTERVAL 1 MONTH)='2021-02-28'、DATE_ADD('2020-02-29',INTERVAL 1 YEAR)='2021-02-28'、DATE_ADD('2020-03-01',INTERVAL -1 DAY)='2020-02-29'。输入为字符串，输出文本不证明返回类型。",
 'P2-F-DATE_ADD.units-types':"字符串字面量直接查询：DATE_ADD('2020-01-31',INTERVAL 1 DAY)='2020-02-01'；DATE_ADD('2020-01-31 23:30:00',INTERVAL 1 HOUR)='2020-02-01 00:30:00'；DATE_ADD('2020-01-31',INTERVAL 1 QUARTER)='2020-04-30'；DATE_ADD('2020-01-31',INTERVAL 1 HOUR)='2020-01-31 01:00:00'。输入为字符串；类型证据见 materialized-types 与 table-columns。",
 'P2-F-DATE_ADD.table-columns':"真实 DATE/DATETIME 列直接查询（返回文本）：行 1 d='2020-01-31' 加 1 月='2020-02-29'、加 1 日='2020-02-01'，dt='2020-01-31 23:30:00' 加 1 小时='2020-02-01 00:30:00'；行 2 d='2020-02-29' 加 1 月='2020-03-29'、加 1 日='2020-03-01'，dt 加 1 小时='2020-02-29 01:00:00'。类型物化见 materialized-types。",
 'P2-F-SUM.group':"分组 A/B：A 组 COUNT(*)=3、COUNT(n)=2、CAST(SUM(n) AS CHAR)='3'、CAST(SUM(d) AS CHAR)='3.30'、SUM(f)=4.0；B 组 2/1/'10'/'10.00'/10.0。SUM 与 COUNT 忽略 NULL；AVG 未测。",
 'P2-F-ROW_NUMBER.outer-sort':"窗口分区内按 PARTITION BY grp ORDER BY val,id，外层再按 ORDER BY val IS NULL, val, id 排序：B val5 行 id4→2、id5→3、id6→4；A val10 id1→1、id2→2；A val20 id3→3；B NULL id7→1。分区与外层排序是不同层次。",
 'P2-F-RANK.ties-gaps':"同种子 RANK 与 ROW_NUMBER 对照：RANK 使用 PARTITION BY grp ORDER BY val（并列同名次并跳号），ROW_NUMBER 使用 PARTITION BY grp ORDER BY val,id（附加稳定键）；A val10 两行 RANK=1,1 而 ROW_NUMBER=1,2，A val20 RANK=3；B NULL RANK=1、val5 三行 RANK=2,2,2 而 ROW_NUMBER=2,3,4。",
 'P2-F-RANK.unique-order':"同种子改用唯一 id 排序：RANK/ROW_NUMBER 均用 PARTITION BY grp ORDER BY id；A 均为 1,2,3；B 均为 1,2,3,4；无并列时 RANK=ROW_NUMBER。",
 'P2-C00.utf8-general-ci':"utf8_general_ci（utf8, PAD SPACE, sortlen=1, id=33）用于 VARCHAR(20) 建表并实际 COLLATION='utf8_general_ci'（建表有 3719/3778 弃用警告）；种子 ('A'),('a'),('A '),('A  '),('B') 在比较口径下：A/a/A /A  视为相等，排序 ids 1,2,3,4,5，分组 4 / 1；UNIQUE 表先插 'A' 成功，再插 'a ' 重复 1062，再插 'A' 重复 1062；不可表示输入 😀 报 1366。",
 'P2-F-RANK.global':"去掉分区、全局 ORDER BY val：NULL 行 RANK=1；val5 三行 RANK=2、对应 ROW_NUMBER 2/3/4；val10 两行 RANK=5、ROW_NUMBER 5/6；val20 RANK=7。ROW_NUMBER 使用 ORDER BY val,id。分区改变会重排行号/名次。",
}
COND_OVERRIDE={
 'P2-F-HEX.table-columns':{'table':'t_hex(id INT, s VARCHAR(10), b VARBINARY(10), n INT)','rows':'3 行','note':'b 列为 VARBINARY(10)'},
 'P2-F-DATE_ADD.month-end':{'inputs':"string literals '2020-01-31','2021-01-31','2020-02-29','2020-03-01'；直接查询，未证明返回类型"},
 'P2-F-DATE_ADD.units-types':{'inputs':"string literals '2020-01-31','2020-01-31 23:30:00'；直接查询，未证明返回类型"},
 'P2-F-DATE_ADD.table-columns':{'table':'t_date(id INT, d DATE, dt DATETIME)','rows':'2 行','note':'真实 DATE/DATETIME 列；输出为文本，类型物化见 materialized-types'},
 'P2-F-COALESCE.mixed-types':{'inputs':'int/decimal/string mixtures; outer CAST AS CHAR for display','raw_values':'见 raw-values 事实'},
 'P2-F-ROUND.exact-approx':{'inputs':'DECIMAL 2.5/-2.5/1.5/-1.5; DOUBLE 2.5e0/-2.5e0; outer CAST AS SIGNED for integer display','build':'8.0.22 e4d95450…','raw_values':'见 raw-values 事实'},
}
MANUAL_FIX={
 'F-HEX':('https://dev.mysql.com/doc/refman/8.0/en/string-functions.html#function_hex','14.8 String Functions and Operators: HEX()','HEX(str) 返回字节十六进制；HEX(N) 返回整数十六进制；NULL→NULL；8.0.22 适用。'),
 'F-CONCAT':('https://dev.mysql.com/doc/refman/8.0/en/string-functions.html#function_concat','14.8 String Functions and Operators: CONCAT()','任意参数 NULL→NULL；含二进制串时结果二进制；数值转非二进制字符串；8.0.22 适用。'),
 'F-TRIM':('https://dev.mysql.com/doc/refman/8.0/en/string-functions.html#function_trim','14.8 String Functions and Operators: TRIM()','TRIM([{BOTH|LEADING|TRAILING} [remstr] FROM] str)；默认 TRIM(str) 移除两端空格；8.0.22 适用。'),
 'F-CAST':('https://dev.mysql.com/doc/refman/8.0/en/cast-functions.html#function_cast','14.10 Cast Functions and Operators: CAST()','CAST(expr AS type)；支持 CHAR/BINARY/DECIMAL/SIGNED/UNSIGNED；BINARY 运算符自 8.0.27 弃用，目标 8.0.22 不受该弃用影响；本版用 CAST。'),
 'F-COALESCE':('https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#function_coalesce','14.4.2 Comparison Functions and Operators: COALESCE()','返回第一个非 NULL，全 NULL 返回 NULL；返回类型为参数类型的聚合类型；8.0.22 适用。'),
 'F-IFNULL':('https://dev.mysql.com/doc/refman/8.0/en/flow-control-functions.html#function_ifnull','14.5 Flow Control Functions: IFNULL()','expr1 非 NULL 返回 expr1，否则 expr2；8.0.22 适用。'),
 'F-ROUND':('https://dev.mysql.com/doc/refman/8.0/en/mathematical-functions.html#function_round','14.6.2 Mathematical Functions: ROUND()','ROUND(X[,D])；精确值按远离零，近似值取决于 C 库；D 可负，|D|>30 截断；8.0.22 适用。'),
 'F-DATE_ADD':('https://dev.mysql.com/doc/refman/8.0/en/date-and-time-functions.html#function_date-add','14.7 Date and Time Functions: DATE_ADD()','DATE_ADD(date, INTERVAL expr unit)；字符串字面量与 DATE/DATETIME 列返回类型需区分；8.0.22 适用。'),
 'F-JSON_EXTRACT':('https://dev.mysql.com/doc/refman/8.0/en/json-search-functions.html#function_json-extract','14.17.3 JSON Search Functions: JSON_EXTRACT()','JSON_EXTRACT(json_doc, path[, path]...)；返回 NULL 若任一参数 NULL 或无路径匹配；多路径返回数组；8.0.22 适用。'),
 'F-COUNT':('https://dev.mysql.com/doc/refman/8.0/en/aggregate-functions.html#function_count','14.19.1 Aggregate Function Descriptions: COUNT()','COUNT(*) 计行；COUNT(expr) 忽略 NULL；COUNT(DISTINCT) 计非 NULL 不同值；空表返回 0；8.0.22 适用。'),
 'F-SUM':('https://dev.mysql.com/doc/refman/8.0/en/aggregate-functions.html#function_sum','14.19.1 Aggregate Function Descriptions: SUM()','忽略 NULL；无行或全 NULL 返回 NULL；精确值返回 DECIMAL，近似值返回 DOUBLE；8.0.22 适用。'),
 'F-ROW_NUMBER':('https://dev.mysql.com/doc/refman/8.0/en/window-function-descriptions.html#function_row_number','14.20.1 Window Function Descriptions: ROW_NUMBER()','分区内行号；并列时次序依赖 ORDER BY，不保证唯一；8.0.22 适用。'),
 'F-RANK':('https://dev.mysql.com/doc/refman/8.0/en/window-function-descriptions.html#function_rank','14.20.1 Window Function Descriptions: RANK()','分区内名次，并列同名次并跳号；8.0.22 适用。'),
}
GAPS={
 'F-HEX':'内部零 410042 已测；负整数/64 位边界、其他长度与生成列/索引中的 HEX 未测。',
 'F-CONCAT':'已补纯文本端 CHARSET/COLLATION 对照；长串、多参数、其他字符集/排序规则与 CONCAT_WS 未测。',
 'F-TRIM':'默认 TRIM(str) 与 BOTH/LEADING/TRAILING、零字节已测；空移除串、多字节移除串、NULL、CHAR 补空格与未测字符集。',
 'F-CAST':'CAST 数值警告 1292 已作为证据条件；其他目标类型、溢出、其他非法数值与严格模式错误边界未测。',
 'F-COALESCE':'原表达式值与 CHARSET 已分列；CTAS 持久化类型长度、DECIMAL 精度合并、子查询与长参数未测。',
 'F-IFNULL':'直接查询与 CTAS 持久化已分开；混合类型非 NULL 值、日期/数值溢出、持久化列索引与字符集未测。',
 'F-ROUND':'外层 CAST 与原值已分开；仅少量半值，FLOAT、其他 C 库舍入、D=±30 边界、溢出与 NULL 未测。',
 'F-DATE_ADD':'字符串字面量、真实列与 CTAS 物化已分开；未测 TIME、秒/微秒、负月/年、非法日期、时区与年份边界。',
 'F-JSON_EXTRACT':'未使用 VARCHAR(5) 已移除；非法 JSON/路径、通配符、数组下标、递归路径、部分缺失多路径与索引/部分更新未测。',
 'F-COUNT':'已删去 VARBINARY 关联；实际表列 VARCHAR(5)，VARBINARY/多列 DISTINCT/HAVING/窗口聚合未测。',
 'F-SUM':'仅限定 SUM 与 COUNT；AVG、SUM(DISTINCT)、溢出、时间类型与 HAVING 未测。',
 'F-ROW_NUMBER':'外层完整 ORDER BY val IS NULL, val, id 已写明；降序、多列排序、无分区、ROWS/RANGE 帧与累加未测。',
 'F-RANK':'RANK 与 ROW_NUMBER 排序键已分开；降序、DENSE_RANK/PERCENT_RANK、多列排序、ROWS/RANGE 帧与累加未测。',
 'C00':'仅 8/272 个规则；未测重音字符、其他字符集、CHAR 补空格、复杂唯一索引与排序权重；binary 仅 VARBINARY(20) 单表。',
}
# build new facts
def make_conditions(existing,card,fid):
 c=copy.deepcopy(existing or {})
 c['target']=TARGET; c['session']='SET NAMES utf8mb4'; c['sql_mode']='STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION'; c['shared_steps']=SHARED
 c.pop('target',None) if False else None
 # target existing already; keep
 if fid in COND_OVERRIDE: c.update(COND_OVERRIDE[fid])
 if card=='C00':
  inv=next(x for x in C00_META if x['fact']==fid.split('.')[-1])
  c['collation_id']=inv['id']; c['pad_attribute']=inv['pad']; c['sortlen']=inv['sortlen']; c['inventory_source']='sprint8022/output/r5/collations.tsv'; c['inventory_source_seq']=20; c['inventory_ref']='work/evidence/R4/charset-collation.json#20'
 return c
# C00 metadata read from R5 TSV
C00_NAMES={'general-ci':'utf8mb4_general_ci','bin':'utf8mb4_bin','0900-ai-ci':'utf8mb4_0900_ai_ci','0900-bin':'utf8mb4_0900_bin','gbk-chinese-ci':'gbk_chinese_ci','latin1-swedish-ci':'latin1_swedish_ci','utf8-general-ci':'utf8_general_ci','binary':'binary'}
C00_META=[]
for line in (ROOT/'sprint8022/output/r5/collations.tsv').read_text().splitlines()[1:]:
 p=line.split('\t')
 if p[0] in C00_NAMES.values():
  fact=[k for k,v in C00_NAMES.items() if v==p[0]][0]
  C00_META.append({'fact':fact,'name':p[0],'charset':p[1],'id':int(p[2]),'is_default':p[3]=='True','is_compiled':p[4]=='True','sortlen':int(p[5]),'pad':p[6],'source':p[7],'source_seq':int(p[8])})
# new B02 records
new_recs=[]; new_facts={}; new_binding_facts={}; criteria={'functions':{},'c00':{},'extra':{}}
for card in CARDS:
 rid='P2-'+card; old=b02_recs[rid]; r=copy.deepcopy(old)
 facts=[]; fids=[]
 # existing facts, transformed
 for f in old['facts']:
  fid=f['fact_id']; spec_name='c00' if card=='C00' else 'functions'
  labels=SPEC_LABELS.get(fid)
  if labels is None:
   labels=[]
   for e in f['evidence']:
    if e.get('source')=='p2_run':
     labels=[l for l in e.get('step_labels') or [] if l not in SHARED]; break
  all_labels=SHARED+labels
  stmt=STMT.get(fid,f['statement']); cond=make_conditions(f['conditions'],card,fid)
  rid_run='c00' if card=='C00' else 'functions'
  ev=[]
  for side in 'ab':
   rk=rid_run+'-'+side; run=RUNS[rk]; seqs=[run['labels'][l] for l in all_labels]
   ev.append({'source':'p2_run','path':run['path'],'spec':SPECS[spec_name]['path'],'run_id':run['run']['run_id'],'step_labels':all_labels,'seqs':seqs,'criteria_path':f'phase2/evidence/specs/p2-b02r1-{spec_name}-criteria.json','criteria_case':fid,'role':'run-'+side})
  facts.append({'fact_id':fid,'statement':stmt,'conditions':cond,'citation':'behavior','evidence':ev,'citable':True,'gaps':f.get('gaps','')})
  fids.append(fid); new_facts[fid]={'record_id':rid,'citation':'behavior','statement':stmt,'conditions':cond,'evidence':ev}
  criteria[spec_name][fid]={'steps':expected_steps(spec_name,all_labels),'conditions':cond}
 # extra facts
 for ex in EXTRA.get(card,[]):
  fid=f'{rid}.{ex["slug"]}'; spec_name=ex['spec']; labels=SHARED+ex['labels']
  cond=make_conditions(ex['conditions'],card,fid); stmt=ex['statement']
  ev=[]
  for side in 'ab':
   rk='extra-'+side; run=RUNS[rk]; seqs=[run['labels'][l] for l in labels]
   ev.append({'source':'p2_run','path':run['path'],'spec':SPECS[spec_name]['path'],'run_id':run['run']['run_id'],'step_labels':labels,'seqs':seqs,'criteria_path':f'phase2/evidence/specs/p2-b02r1-{spec_name}-criteria.json','criteria_case':fid,'role':'run-'+side})
  facts.append({'fact_id':fid,'statement':stmt,'conditions':cond,'citation':'behavior','evidence':ev,'citable':True,'gaps':ex.get('gaps','')})
  fids.append(fid); new_facts[fid]={'record_id':rid,'citation':'behavior','statement':stmt,'conditions':cond,'evidence':ev}
  criteria[spec_name][fid]={'steps':expected_steps(spec_name,labels),'conditions':cond}
 r['schema']='p2-b02r1-record/1'; r['facts']=facts
 if card!='C00': r['gaps']=[GAPS[card]]
 # manual fix
 if card in MANUAL_FIX:
  url,sec,note=MANUAL_FIX[card]; r['manual']={'url':url,'section':sec,'version':'8.0.22','note':note}
 if card=='C00':
  r['manual']={'url':'https://dev.mysql.com/doc/refman/8.0/en/charset-collations.html','section':'12.8 Character Set and Collation Support','version':'8.0.22','note':'PAD SPACE/NO PAD、_0900_ai_ci/_0900_bin 与 binary 排序规则；库存 ID/PAD/sortlen 关联 R4 清单 #20。'}
 # record fields overrides
 if card=='F-HEX':
  r['links']['types']=sorted(set(r['links']['types']+['P2-T-VARBINARY']))
  r['r6_entry_ids']=sorted(set(r['r6_entry_ids']+['13-VARBINARY'])); r['inputs']=sorted(set(r['inputs']+["X'410042'","X'4142'"]))
  r['sources']['r6_work']=sorted(set(r['sources']['r6_work']+['sprint8022/work/13-VARBINARY.json']))
 if card=='F-TRIM':
  r['links']['types']=sorted(set(r['links']['types']+['P2-T-VARBINARY']))
  r['r6_entry_ids']=sorted(set(r['r6_entry_ids']+['13-VARBINARY']))
  r['sources']['r6_work']=sorted(set(r['sources']['r6_work']+['sprint8022/work/13-VARBINARY.json']))
  r['syntax']='TRIM([{BOTH|LEADING|TRAILING} [remstr] FROM] str)'
 if card=='F-JSON_EXTRACT':
  r['links']['types']=[x for x in r['links']['types'] if x!='P2-T-VARCHAR']
  r['objects']=[x for x in r['objects'] if x!='VARCHAR(5)']
 if card=='F-COUNT':
  r['links']['types']=['P2-T-INT','P2-T-VARCHAR']
  r['r6_entry_ids']=[x for x in r['r6_entry_ids'] if x!='13-VARBINARY']
  r['sources']['r6_work']=[x for x in r['sources']['r6_work'] if '13-VARBINARY' not in x]
  r['gaps']=[GAPS[card]]
 if card=='F-COALESCE': r['gaps']=[GAPS[card]]
 if card=='F-IFNULL':
  r['objects']=sorted(set(r['objects']+['direct table','persisted CTAS']))
  r['gaps']=[GAPS[card]]
 if card=='C00':
  # update inventory to include source_seq etc (already); add inventory_ref
  for _n,_row in (r.get('inventory') or {}).items():
   if 'source_seq' in _row: _row['source_seq']=int(_row['source_seq'])
  r['inventory_source']='sprint8022/output/r5/collations.tsv'; r['inventory_source_seq']=20; r['inventory_ref']='work/evidence/R4/charset-collation.json#20'
  r['questions']={'Q13':'比较、唯一键与分组均随 PAD SPACE/NO PAD 与大小写敏感变化；例如 utf8mb4_general_ci（PAD+CI）把 A/a/A /A   视为相等、唯一键冲突，而 utf8mb4_0900_ai_ci（NO PAD+CI）区分尾空格、唯一键 a  成功但 A 仍冲突；utf8mb4_0900_bin（NO PAD+CS）全部区分。不能把任一代表规则推广到同字符集其他规则。重音敏感性未测，不作推论。'}
 else:
  r['gaps']=[GAPS[card]]
 # extra sources for cards with extra
 if card in EXTRA:
  r['sources']['runs']=sorted(set(r['sources']['runs']+[RUNS['extra-a']['path'],RUNS['extra-b']['path']]))
  r['sources']['specs']=sorted(set(r.get('sources',{}).get('specs',[])+[SPECS['extra']['path']]))
 # update field exactly? preserve other keys
 new_recs.append(r)
# old records schema update
for r in old_recs: r['schema']='p2-b02r1-record/1'
recs=old_recs+new_recs
wr_lines(P/'records.jsonl',recs)
# bindings
bind=dict(base_bind); bind['authored_from']='A03/B01 reviewed records preserved; B02R1 14 cards with per-fact independent criteria, shared setup/DDL/seed prerequisites, new 8.0.22 extra double runs; old claims/e_reviews preserved.'
bind['facts']={**base_bind['facts'],**new_facts}
bind['record_facts']={**base_bind['record_facts'],**{r['id']:[f['fact_id'] for f in r['facts']] for r in new_recs}}
wr_json(P/'fact-bindings.json',bind)
# criteria files
for spec_name,suffix in [('functions','functions'),('c00','c00'),('extra','extra')]:
 crit={'target':TARGET,'build':BUILD,'spec':SPECS[spec_name]['path'],'note':'B02R1 per-fact criteria: shared setup plus DDL/seed/base/change steps; expected SQL/errno/rows/warnings from frozen spec and independent diagnostic; conditions compared to fact binding.','cases':criteria[spec_name]}
 wr_json(P/f'evidence/specs/p2-b02r1-{suffix}-criteria.json',crit)
print(json.dumps({'records':len(recs),'b02_facts':sum(len(r['facts']) for r in new_recs),'facts':len(bind['facts']),'criteria_cases':{k:len(v) for k,v in criteria.items()}},ensure_ascii=False))
