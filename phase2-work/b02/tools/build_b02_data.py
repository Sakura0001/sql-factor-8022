"""Build B02 records/bindings from the double 8.0.22 probe runs, preserving A03/B01 records."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CAND=ROOT/'phase2-work/candidate-b02/sprint8022'
BASE=ROOT/'phase2-work/candidate-b01r3/sprint8022'
P=CAND/'phase2'
BUILD='e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c'
TARGET='8.0.22'
def read(p): return json.loads(Path(p).read_text())
def lines(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def wr_json(p,o): Path(p).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def wr_lines(p,rows): Path(p).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows))
# runs/specs
RUNS={}; SPECS={}; STEPMAP={}
for key,stem in [('fa','p2-b02-functions'),('fb','p2-b02-functions'),('ca','p2-b02-c00'),('cb','p2-b02-c00')]:
    side=key[-1]
    spec_rel=f'phase2/evidence/specs/{stem}.json'
    run_rel=f'phase2/evidence/runs/{stem}-{side}.json'
    spec=read(CAND/spec_rel); run=read(CAND/run_rel)
    SPECS[key]={'path':spec_rel,'spec':spec}; RUNS[key]={'path':run_rel,'run':run}
    STEPMAP[key]={s['label']:i for i,s in enumerate(run['steps'],1)}
def ev(labels,keys=('fa','fb')):
    out=[]
    for key in keys:
        role='run-'+key[-1]
        out.append({'source':'p2_run','path':RUNS[key]['path'],'spec':SPECS[key]['path'],'run_id':RUNS[key]['run']['run_id'],
                    'step_labels':list(labels),'seqs':[STEPMAP[key][x] for x in labels],'role':role})
    return out
FACTS={
 'F-HEX':[
  ('literal-types',['hex.basic','hex.edge'],"HEX 把数字转成整数的十六进制表示、把字符串转成字节的十六进制表示：HEX('A')='41'、HEX('AB')='4142'、HEX('')=''、HEX(255)='FF'、HEX('255')='323535'；X'4100'→'4100'、X'4120'→'4120'、X'414200'→'414200'、X'00'→'00'；HEX(NULL)=NULL。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':'string/number/binary literals'},'负整数、64 位边界与超大数未测。'),
  ('binary-edge',['hex.edge'],"HEX 保留内部零字节和尾随空格：X'4100'→'4100'、X'4120'→'4120'、X'414200'→'414200'、X'00'→'00'；空串→空串，NULL→NULL。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':"X'4100', X'4120', X'414200', X'00', empty, NULL"},'其他二进制长度、生成列/索引中的 HEX 未测。'),
  ('table-columns',['hex.ddl','hex.seed','hex.table'],"表列上 HEX(s)/HEX(b)/HEX(n) 与字面量口径一致：s='255'→'323535'、s='A'→'41'、s='A '→'4120'；b=X'323535'→'323535'、X'4100'→'4100'、X'4120'→'4120'；n=255→'FF'、n=0→'0'。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'t_hex(id INT, s VARCHAR(10), b VARBINARY(10), n INT)','rows':'3 行'},'未测其他列类型、NULL 列与长值。')],
 'F-CONCAT':[
  ('empty-null',['concat.basic','concat.null'],"CONCAT('A','B')='AB'、CONCAT('','A')='A'、CONCAT('A','')='A'、CONCAT(1,2)='12'；任一参数为 NULL 时结果为 NULL：CONCAT('A',NULL)、CONCAT(NULL,'A')、CONCAT('A',NULL,'B') 均为 NULL；CONCAT('A','') 不是 NULL。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':'string/NULL/number literals'},'未测更多参数、长字符串、数值格式化细节。'),
  ('binary-type',['concat.binary'],"参数含二进制串时结果为二进制串：HEX(CONCAT(X'41',X'42'))='4142'、CHARSET=COLLATION='binary'；HEX(CONCAT(X'41','B'))='4142'、CHARSET='binary'。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':"X'41', X'42', 'B'"},'未测二进制与非二进制长混排、字符集转换细节。'),
  ('table-columns',['concat.ddl','concat.seed','concat.table'],"表列 a VARCHAR(5)、b VARBINARY(5)：行 1 ('A',X'42') 的 CONCAT 字节为 '4142'、非 NULL；行 2 (NULL,X'42') 为 NULL；行 3 ('',X'4100') 的字节为 '4100'、非 NULL。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'t_concat(id INT, a VARCHAR(5), b VARBINARY(5))','rows':'3 行'},'未测更多列类型、NULL 字节与长值。')],
 'F-TRIM':[
  ('default-explicit',['trim.basic'],"TRIM('  A  ')='A'；TRIM(LEADING 'x' FROM 'xxAxx')='Axx'；TRIM(TRAILING 'x' FROM 'xxAxx')='xxA'；TRIM(BOTH 'xy' FROM 'xyAxy')='A'。默认移除两端空格，显式 BOTH/LEADING/TRAILING 可控。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':"spaces, 'xxAxx', 'xyAxy'"},'未测空移除串、多字符移除串的重复匹配边界与 NULL。'),
  ('zero-bytes',['trim.zero'],"TRIM 按原始字节处理移除串：HEX(TRIM(BOTH X'00' FROM X'004100'))='41'；HEX(TRIM(TRAILING X'00' FROM X'412000'))='4120'；HEX(TRIM(BOTH ' ' FROM '  A  '))='41'。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':"X'004100', X'412000', spaces"},'未测混合空格/零字节、空串与 NULL。'),
  ('table-columns',['trim.ddl','trim.seed','trim.table'],"表列 v VARCHAR(10)、b VARBINARY(10)：行 1 TRIM(v)='[A]'、TRIM(BOTH 'x' FROM v)='[  A  ]'、TRIM 零字节后 HEX='41'/'0041'；行 2 '[xxAxx]'、'[A]'、'4120'/'4120'；行 3 '[]'、'[   ]'、''/''。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'t_trim(id INT, v VARCHAR(10), b VARBINARY(10))','rows':'3 行'},'未测其他列类型、非 ASCII 移除串与长值。')],
 'F-CAST':[
  ('char-binary',['cast.char_binary'],"CAST('ab' AS BINARY(4)) 的 HEX='61620000'、OCTET_LENGTH=4；CAST('ab' AS BINARY) 的 HEX='6162'、OCTET_LENGTH=2；CAST('ab' AS CHAR(4)) 的 HEX='6162'、CHAR_LENGTH=2。带长度 BINARY 会补零，省略长度保留原字节。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':"'ab', targets BINARY(4)/BINARY/CHAR(4)"},'未测 UTF-8 多字节截断、超长 CHAR 截断与严格模式错误。'),
  ('numeric-warning',['cast.numeric','cast.warn'],"CAST('12.34' AS DECIMAL(5,2))='12.34'、CAST('12.345' AS DECIMAL(5,2))='12.35'、CAST('-12.345' AS DECIMAL(5,2))='-12.35'、CAST('12' AS SIGNED/UNSIGNED)=12；CAST('abc' AS SIGNED) 返回 0，warning_count=1，诊断 [Warning,1292,Truncated incorrect INTEGER value: 'abc']。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':"'12.34','12.345','-12.345','12','abc'",'warning':'action step warnings 记录 1292'},'未测溢出、DECIMAL 精度越界、其他非法数值与严格模式错误边界。'),
  ('table-columns',['cast.ddl','cast.seed','cast.table'],"表列 s='12'/'7'：CAST(s AS DECIMAL(5,2)) 为 '12.00'/'7.00'，CAST(s AS SIGNED) 为 12/7。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'t_cast(id INT, s VARCHAR(10))','rows':'2 行'},'未测 NULL、负数、小数与非法字符串列值。')],
 'F-COALESCE':[
  ('null-choice',['coalesce.values'],"COALESCE(NULL,NULL,'A')='A'、COALESCE(NULL,'A','B')='A'、COALESCE('A',NULL)='A'、COALESCE(NULL,NULL) IS NULL=1；空串不是 NULL，COALESCE(NULL,'')='' 且 ='' 为 1。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':'NULL chains, empty string'},'未测更多参数、长表达式与子查询。'),
  ('mixed-types',['coalesce.types'],"数值/字符串混用时 COALESCE 返回非 NULL 值的字符串化结果：CAST(COALESCE(NULL,1,2) AS CHAR)='1'、CAST(COALESCE(NULL,1.5,2.5) AS CHAR)='1.5'、CAST(COALESCE(NULL,1,'abc') AS CHAR)='1'、CAST(COALESCE(NULL,'abc',1) AS CHAR)='abc'；混合字符串结果 CHARSET='utf8mb4'。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':'int/decimal/string mixtures'},'未测 CTAS 持久化类型、DECIMAL 精度合并与超长参数。'),
  ('table-columns',['coalesce.ddl','coalesce.seed','coalesce.table'],"表列 a VARCHAR(5)、b INT：行 1 (NULL,10) 的 COALESCE(a,'fallback')='fallback'、COALESCE(b,-1)=10、COALESCE(a,CONCAT('n',b))='n10'；行 2 ('x',NULL)='x'/-1/'x'；行 3 ('',NULL)=''/ -1 / ''，空串不是 NULL。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'t_coalesce(id INT, a VARCHAR(5), b INT)','rows':'3 行'},'未测其他列类型、NULL 字节与长值。')],
 'F-IFNULL':[
  ('null-empty',['ifnull.null_empty'],"IFNULL(NULL,'A')='A'、IFNULL('','A')=''、IFNULL('A','')='A'、IFNULL(NULL,'')=''；空串不是 NULL，IFNULL('','A') 保留空串。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':'NULL and empty string'},'未测三参/嵌套表达式与 NULL 字节。'),
  ('numeric-text',['ifnull.numeric_text'],"IFNULL(NULL,1)=1、IFNULL(0,1)=0、IFNULL(NULL,'text')='text'、IFNULL('','x')=''；0 与空串都不是 NULL。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':'numeric/text replacements'},'未测混合类型的非 NULL 数值与文本结果类型。'),
  ('persisted',['ifnull.ddl','ifnull.seed','ifnull.persist','ifnull.query_p','ifnull.metadata'],"直接查询与持久化结果一致：t_ifnull_p 的 v 为 varchar，行 1 NULL→'[fallback]'、行 2 ''→'[]'、行 3 'A'→'[A]'。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','tables':"t_ifnull(id INT, v VARCHAR(5)); t_ifnull_p AS SELECT id, IFNULL(v,'fallback') AS v"},'未测持久化后的字符集/排序规则、长度上限与索引。')],
 'F-ROUND':[
  ('exact-approx',['round.exact'],"精确 DECIMAL 半值按远离零：ROUND(2.5)=3、ROUND(-2.5)=-3、ROUND(1.5)=2、ROUND(-1.5)=-2；近似 DOUBLE 半值在本构建按偶数：ROUND(2.5e0)=2、ROUND(-2.5e0)=-2。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':'DECIMAL literals 2.5/-2.5/1.5/-1.5; DOUBLE 2.5e0/-2.5e0','build':'8.0.22 e4d95450…'},'仅 6 个半值；其他近似输入、FLOAT 与 C 库差异未测。'),
  ('digits',['round.digits'],"正负位数：ROUND(123.456,2)='123.46'、ROUND(123.456,0)='123'、ROUND(123.456,-1)='120'、ROUND(123.456,-2)='100'；半值 ROUND(125,-1)=130、ROUND(150,-2)=200。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':'123.456 with D=2,0,-1,-2; 125,-1; 150,-2'},'未测 D=±30 边界、D 截断、溢出与负数半值在更多位数的表现。'),
  ('table-columns',['round.ddl','round.seed','round.table'],"表列 d DECIMAL(10,3)、f DOUBLE：d=2.500/-2.500 的 ROUND(d)=3/-3、ROUND(d,-1)=0/0；f=2.5/-2.5 的 ROUND(f)=2/-2；d=123.450 的 ROUND(d)=123、ROUND(d,-1)=120、ROUND(f)=123。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'t_round(id INT, d DECIMAL(10,3), f DOUBLE)','rows':'3 行'},'未测 NULL、负数位数、FLOAT 与其他近似值。')],
 'F-DATE_ADD':[
  ('month-end',['date.monthend'],"月末与闰日：DATE_ADD('2020-01-31',INTERVAL 1 MONTH)='2020-02-29'、DATE_ADD('2021-01-31',INTERVAL 1 MONTH)='2021-02-28'、DATE_ADD('2020-02-29',INTERVAL 1 YEAR)='2021-02-28'、DATE_ADD('2020-03-01',INTERVAL -1 DAY)='2020-02-29'。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':'month-end/leap dates; +1 MONTH,+1 YEAR,-1 DAY'},'未测年份 0、日期边界与非法日期。'),
  ('units-types',['date.units'],"不同单位与返回类型：DATE_ADD('2020-01-31',INTERVAL 1 DAY)='2020-02-01'；DATE_ADD('2020-01-31 23:30:00',INTERVAL 1 HOUR)='2020-02-01 00:30:00'；DATE_ADD('2020-01-31',INTERVAL 1 QUARTER)='2020-04-30'；DATE_ADD('2020-01-31',INTERVAL 1 HOUR)='2020-01-31 01:00:00'。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':'DATE/DATETIME; DAY/HOUR/QUARTER'},'未测秒/微秒、负月/年、TIME 与时区。'),
  ('table-columns',['date.ddl','date.seed','date.table'],"表列 d DATE、dt DATETIME：行 1 d='2020-01-31' 加 1 月='2020-02-29'、加 1 日='2020-02-01'，dt='2020-01-31 23:30:00' 加 1 小时='2020-02-01 00:30:00'；行 2 d='2020-02-29' 加 1 月='2020-03-29'、加 1 日='2020-03-01'，dt 加 1 小时='2020-02-29 01:00:00'。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'t_date(id INT, d DATE, dt DATETIME)','rows':'2 行'},'未测 NULL、非法日期与其他单位。')],
 'F-JSON_EXTRACT':[
  ('missing-jsonnull-sqlnull',['json.null_paths','json.sql_null'],"JSON_EXTRACT 对 JSON null 与缺失路径都返回可区分的结果：'$.a'=1 → IS NULL 0、JSON_TYPE='INTEGER'；'$.b'=JSON null → IS NULL 0、JSON_TYPE='NULL'；'$.missing' → IS NULL 1、JSON_TYPE=NULL；SQL NULL → IS NULL 1、JSON_TYPE=NULL。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':"'{\"a\":1,\"b\":null}', '{\"a\":1}', NULL"},'未测非法 JSON/路径、JSON 数组/嵌套路径与通配符。'),
  ('multiple-paths',['json.multi'],"多个路径 '$.a','$.b' 返回 JSON 数组：JSON_TYPE='ARRAY'、JSON_LENGTH=2、JSON_EXTRACT(...) IS NULL=0。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','inputs':"'{\"a\":1,\"b\":2}', paths '$.a','$.b'"},'未测部分缺失多路径、重复路径、数组下标与通配符。'),
  ('table-columns',['json.ddl','json.seed','json.table'],"表列 j JSON：行 1 ('{\"a\":1,\"b\":null}') 的 $.a 为 INTEGER、$.b 为 JSON null（IS NULL 0、JSON_TYPE='NULL'）、$.missing 为 SQL NULL；行 2 NULL 的 $.a/$.b/$.missing 均为 SQL NULL；行 3 ('{\"a\":1}') 的 $.a 为 INTEGER、$.b/$.missing 为 SQL NULL。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'t_json(id INT, j JSON)','rows':'3 行'},'未测 JSON 大文档、索引与部分更新。')],
 'F-COUNT':[
  ('empty',['count.empty_ddl','count.empty'],"空表 t_count_empty 的 COUNT(*)=0、COUNT(v)=0、COUNT(DISTINCT v)=0。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'t_count_empty(id INT, v VARCHAR(5))'},'未测其他空表列类型与 HAVING。'),
  ('total',['count.ddl','count.seed','count.total'],"种子为 ('A'),(NULL),('A'),(''),(NULL)：COUNT(*)=5、COUNT(v)=3、COUNT(DISTINCT v)=2（A 与空串，NULL 被忽略）。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'t_count(id INT, v VARCHAR(5))','rows':'5 行',},'未测多列 COUNT(DISTINCT) 与 HAVING。'),
  ('group',['count.group'],"按 v 分组并按 MIN(id) 排序：A 组 COUNT(*)=2、COUNT(v)=2、COUNT(DISTINCT v)=1；NULL 组 2/0/0；空串组 1/1/1。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','group_by':'v','order':'MIN(id)'},'未测多分组列、HAVING 与窗口聚合。')],
 'F-SUM':[
  ('empty',['sum.empty_ddl','sum.empty'],"空表 t_sum_empty 的 COUNT(*)=0，SUM(n)、SUM(d)、SUM(f) 均为 NULL。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'t_sum_empty(id INT, n INT, d DECIMAL(10,2), f DOUBLE)'},'未测 GROUP BY 空表与其他数值类型。'),
  ('all-null',['sum.null_ddl','sum.null_seed','sum.null'],"全 NULL 表 t_sum_null（2 行）：COUNT(*)=2，SUM(n)、SUM(d)、SUM(f) 均为 NULL。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'t_sum_null(id INT, n INT, d DECIMAL(10,2), f DOUBLE)','rows':'2 行全 NULL'},'未测混合 NULL 与全表空。'),
  ('group',['sum.ddl','sum.seed','sum.group'],"分组 A/B：A 组 COUNT(*)=3、COUNT(n)=2、CAST(SUM(n) AS CHAR)='3'、CAST(SUM(d) AS CHAR)='3.30'、SUM(f)=4.0；B 组 2/1/'10'/'10.00'/10.0；所有均值/聚合忽略 NULL。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'t_sum(id INT, grp VARCHAR(2), n INT, d DECIMAL(10,2), f DOUBLE)','rows':'5 行'},'未测 SUM(DISTINCT)、溢出、HAVING 与时间类型。')],
 'F-ROW_NUMBER':[
  ('stable-ties',['window.ddl','window.seed','window.row_stable'],"行 1..7 的 ROW_NUMBER() OVER (PARTITION BY grp ORDER BY val, id) 在外层 ORDER BY grp,id 下：A 为 1,2,3；B 为 id4→2、id5→3、id6→4、id7→1（NULL 在 ASC 最前）。附加 id 稳定键后并列行号确定。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'t_window(id INT, grp VARCHAR(2), val INT)','rows':'7 行'},'未测多列排序、无分区、ROWS/RANGE 与累加。'),
  ('invariant',['window.row_invariant'],"去掉稳定键、仅 ORDER BY val 时，不承诺并列行号的唯一分配；按 grp,val 的不变量：A val10 n=2 行号 1..2、A val20 n=1 行号 3；B NULL n=1 行号 1、B val5 n=3 行号 2..4。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','window':'PARTITION BY grp ORDER BY val'},'未测其他并列规模、降序与多分区列。'),
  ('outer-sort',['window.row_outer'],"窗口分区内按 grp ORDER BY val,id，外层再按 val,id 排序：B val5 行 id4→2、id5→3、id6→4；A val10 id1→1、id2→2；A val20 id3→3；B NULL id7→1。分区与外层排序是不同层次。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','window':'PARTITION BY grp ORDER BY val,id','outer':'ORDER BY val IS NULL, val, id'},'未测外层排序改变行号、多列外排序与无分区。')],
 'F-RANK':[
  ('ties-gaps',['window.rank_compare'],"同种子 RANK 与 ROW_NUMBER 对照：A val10 两行 RANK=1,1（并列）而 ROW_NUMBER=1,2，A val20 RANK=3（跳号）；B NULL RANK=1、val5 三行 RANK=2,2,2 而 ROW_NUMBER=2,3,4。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'t_window(id INT, grp VARCHAR(2), val INT)','rows':'7 行'},'未测降序、DENSE_RANK/PERCENT_RANK、多列排序与帧。'),
  ('unique-order',['window.rank_unique'],"同一 t_window 改用唯一 id 排序：A 的 RANK/ROW_NUMBER 均为 1,2,3；B 均为 1,2,3,4；无并列时 RANK=ROW_NUMBER。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','window':'PARTITION BY grp ORDER BY id'},'未测其他唯一键与非唯一附加键。'),
  ('global',['window.rank_global'],"去掉分区、全局 ORDER BY val：NULL 行 RANK=1；val5 三行 RANK=2、对应 ROW_NUMBER 2/3/4；val10 两行 RANK=5、ROW_NUMBER 5/6；val20 RANK=7。分区改变会重排行号/名次。",{'session':'utf8mb4','sql_mode':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','window':'ORDER BY val (global)'},'未测全局多列排序与降序。')],
}
MANUAL={
 'F-HEX':('https://dev.mysql.com/doc/refman/8.0/en/string-functions.html','14.8 String Functions and Operators: HEX()','HEX(str) 返回字节十六进制；HEX(N) 返回整数十六进制；NULL→NULL；8.0.22 适用，相关行为在 8.0 系列无变更。'),
 'F-CONCAT':('https://dev.mysql.com/doc/refman/8.0/en/string-functions.html','14.8 String Functions and Operators: CONCAT()','任意参数 NULL→NULL；含二进制串时结果二进制；数值转非二进制字符串；8.0.22 适用。'),
 'F-TRIM':('https://dev.mysql.com/doc/refman/8.0/en/string-functions.html','14.8 String Functions and Operators: TRIM()','TRIM([BOTH|LEADING|TRAILING] [remstr] FROM str)；默认移除两端空格；8.0.22 适用。'),
 'F-CAST':('https://dev.mysql.com/doc/refman/8.0/en/cast-functions.html','14.10 Cast Functions and Operators: CAST()','CAST(expr AS type)；支持 CHAR/BINARY/DECIMAL/SIGNED/UNSIGNED；BINARY 运算符自 8.0.27 弃用，目标 8.0.22 不受该弃用影响；本版用 CAST。'),
 'F-COALESCE':('https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html','14.4.2 Comparison Functions and Operators: COALESCE()','返回第一个非 NULL，全 NULL 返回 NULL；返回类型为参数类型的聚合类型；8.0.22 适用。'),
 'F-IFNULL':('https://dev.mysql.com/doc/refman/8.0/en/flow-control-functions.html','14.5 Flow Control Functions: IFNULL()','expr1 非 NULL 返回 expr1，否则 expr2；8.0.22 适用。'),
 'F-ROUND':('https://dev.mysql.com/doc/refman/8.0/en/mathematical-functions.html','14.6.2 Mathematical Functions: ROUND()','ROUND(X[,D])；精确值按远离零，近似值取决于 C 库；D 可负，|D|>30 截断；8.0.22 适用。'),
 'F-DATE_ADD':('https://dev.mysql.com/doc/refman/8.0/en/date-and-time-functions.html','14.7 Date and Time Functions: DATE_ADD()','DATE_ADD(date, INTERVAL expr unit)；日期算术；8.0.22 适用。'),
 'F-JSON_EXTRACT':('https://dev.mysql.com/doc/refman/8.0/en/json-search-functions.html','14.17.3 JSON Search Functions: JSON_EXTRACT()','JSON_EXTRACT(json_doc, path[, path]...); 返回 NULL 若任一参数 NULL 或无路径匹配；多路径返回数组；8.0.22 适用。'),
 'F-COUNT':('https://dev.mysql.com/doc/refman/8.0/en/aggregate-functions.html','14.19.1 Aggregate Function Descriptions: COUNT()','COUNT(*) 计行；COUNT(expr) 忽略 NULL；COUNT(DISTINCT) 计非 NULL 不同值；空表返回 0；8.0.22 适用。'),
 'F-SUM':('https://dev.mysql.com/doc/refman/8.0/en/aggregate-functions.html','14.19.1 Aggregate Function Descriptions: SUM()','忽略 NULL；无行或全 NULL 返回 NULL；精确值返回 DECIMAL，近似值返回 DOUBLE；8.0.22 适用。'),
 'F-ROW_NUMBER':('https://dev.mysql.com/doc/refman/8.0/en/window-function-descriptions.html','14.20.3 Window Function Descriptions: ROW_NUMBER()','分区内行号；并列时次序依赖 ORDER BY，不保证唯一；8.0.22 适用。'),
 'F-RANK':('https://dev.mysql.com/doc/refman/8.0/en/window-function-descriptions.html','14.20.3 Window Function Descriptions: RANK()','分区内名次，并列同名次并跳号；8.0.22 适用。'),
}
REQUIRED_FACTS={k:3 for k in FACTS}
INPUTS={
 'F-HEX':["'A'","'AB'","''",'255',"'255'","X'4100'","X'4120'","X'414200'","X'00'",'NULL'],
 'F-CONCAT':["'A'","'B'","''",'NULL','1','2',"X'41'","X'42'"],
 'F-TRIM':["'  A  '","'xxAxx'","'xyAxy'",'X\'004100\'','X\'412000\'',"'   '"],
 'F-CAST':["'ab'","'12.34'","'12.345'","'-12.345'","'12'","'abc'"],
 'F-COALESCE':['NULL',"'A'","'B'","'x'","''",'1','2','1.5','2.5',"'abc'",'10'],
 'F-IFNULL':['NULL',"'A'","'A'","''",'1','0',"'text'","'x'"],
 'F-ROUND':['2.5','-2.5','1.5','-1.5','2.5e0','-2.5e0','123.456','125','150'],
 'F-DATE_ADD':["'2020-01-31'","'2021-01-31'","'2020-02-29'","'2020-03-01'","'2020-01-31 23:30:00'"],
 'F-JSON_EXTRACT':["'{\"a\":1,\"b\":null}'","'{\"a\":1}'","'{\"a\":1,\"b\":2}'",'NULL'],
 'F-COUNT':['seed A,NULL,A,"",NULL','empty table'],
 'F-SUM':['seed A/B including NULLs','empty table','all-NULL table'],
 'F-ROW_NUMBER':['t_window 7 rows: A 10,10,20; B 5,5,5,NULL'],
 'F-RANK':['t_window 7 rows: A 10,10,20; B 5,5,5,NULL'],
}
OBJECTS={
 'F-HEX':['VARCHAR(10)','VARBINARY(10)','INT','string/numeric/binary literals'],
 'F-CONCAT':['VARCHAR(5)','VARBINARY(5)','string/binary literals'],
 'F-TRIM':['VARCHAR(10)','VARBINARY(10)','string/binary literals'],
 'F-CAST':['CHAR(4)','BINARY(4)','DECIMAL(5,2)','VARCHAR(10)'],
 'F-COALESCE':['VARCHAR(5)','INT','NULL'],
 'F-IFNULL':['VARCHAR(5)','INT','persisted CTAS'],
 'F-ROUND':['DECIMAL(10,3)','DOUBLE'],
 'F-DATE_ADD':['DATE','DATETIME','INTERVAL DAY/HOUR/MONTH/QUARTER/YEAR'],
 'F-JSON_EXTRACT':['JSON','VARCHAR(5)','path strings'],
 'F-COUNT':['VARCHAR(5)','INT'],
 'F-SUM':['INT','DECIMAL(10,2)','DOUBLE'],
 'F-ROW_NUMBER':['INT','VARCHAR(2)'],
 'F-RANK':['INT','VARCHAR(2)'],
}
GAPS={
 'F-HEX':['未覆盖负整数/64 位边界、超过整数范围的数值、其他字符集与长二进制值；未测生成列/索引语境。'],
 'F-CONCAT':['未覆盖 >3 参数、长串、其他字符集/排序规则、CONCAT_WS 与数值格式化细节。'],
 'F-TRIM':['未覆盖空移除串、多字节移除串、NULL、CHAR 补空格与未测字符集。'],
 'F-CAST':['未覆盖 DATE/DATETIME/JSON 目标、SIGNED/UNSIGNED 溢出、其他非法数值与严格模式错误边界、CAST 与 BINARY 运算符差异。'],
 'F-COALESCE':['未测 CTAS 持久化类型长度、DECIMAL 精度合并、子查询/长参数与多字符集。'],
 'F-IFNULL':['未测混合类型非 NULL 值、日期/数值溢出、持久化列索引与其他字符集。'],
 'F-ROUND':['仅覆盖少量精确/近似值；未测 FLOAT、其他 C 库舍入、D=±30 边界、溢出与 NULL。'],
 'F-DATE_ADD':['未测 TIME 输入、秒/微秒单位、负月/年、非法日期、时区与年份边界。'],
 'F-JSON_EXTRACT':['未测非法 JSON/路径、通配符/数组下标/递归路径、部分缺失多路径与索引/部分更新。'],
 'F-COUNT':['未测多列 COUNT(DISTINCT)、HAVING、窗口聚合、其他列类型与 NULL 分组细节。'],
 'F-SUM':['未测 SUM(DISTINCT)、溢出、时间类型、HAVING 与更复杂近似值。'],
 'F-ROW_NUMBER':['未测降序、多列排序、无分区、ROWS/RANGE 帧与累加结果。'],
 'F-RANK':['未测降序、DENSE_RANK/PERCENT_RANK、多列排序、ROWS/RANGE 帧与累加结果。'],
}
QUESTIONS={
 'F-COUNT':{'Q14':'COUNT(*) 计 5 行；COUNT(v) 忽略 NULL 计 3；COUNT(DISTINCT v) 忽略 NULL 计 2（A 与空串）。独立表 t_count 与唯一键无关；未挂到 V08b/唯一键。'},
 'F-SUM':{'Q14':'SUM 与 COUNT 独立；本卡只覆盖 SUM 的空表/全 NULL/分组精确与近似聚合，不把 COUNT 结论挂到唯一键。'},
 'F-ROW_NUMBER':{'Q15':'ROW_NUMBER 在并列时依赖 ORDER BY；加 id 稳定键得到确定行号；不加稳定键只按组内 min/max 不变量验收。累加与 ROWS/RANGE 帧未在本卡实测。'},
 'F-RANK':{'Q15':'RANK 对并列给相同名次并跳号（A 1,1,3；B val5 2,2,2），与 ROW_NUMBER 不同；分区与全局排序改变名次；累加与 ROWS/RANGE 未测。'},
 'F-JSON_EXTRACT':{'Q19':"区分：JSON null → IS NULL 0、JSON_TYPE='NULL'；缺失路径或 SQL NULL → IS NULL 1、JSON_TYPE NULL；多路径返回 ARRAY。"},
}
# C00
COLLS=[
 {'code':'gen','name':'utf8mb4_general_ci','charset':'utf8mb4','pad':'PAD SPACE','sortlen':1,'id':45,'eq':'A/a/A /A  视为相等','sort':'ids 1,2,3,4,5','group':'4 / 1','unique':'a 重复 1062；A 重复 1062','unrep':'😀 成功（F09F9880,1,4）','fact':'general-ci'},
 {'code':'bin4','name':'utf8mb4_bin','charset':'utf8mb4','pad':'PAD SPACE','sortlen':1,'id':46,'eq':'A 与 A /A  相等；a 不同','sort':'ids 1,3,4,5,2','group':'3 / 1 / 1','unique':'a  成功；A 重复 1062','unrep':'😀 成功（F09F9880,1,4）','fact':'bin'},
 {'code':'ai','name':'utf8mb4_0900_ai_ci','charset':'utf8mb4','pad':'NO PAD','sortlen':0,'id':255,'eq':'A/a 相等；A  与 A  不等','sort':'ids 1,2,3,4,5','group':'2 / 1 / 1 / 1','unique':'a  成功；A 重复 1062','unrep':'😀 成功（F09F9880,1,4）','fact':'0900-ai-ci'},
 {'code':'b900','name':'utf8mb4_0900_bin','charset':'utf8mb4','pad':'NO PAD','sortlen':1,'id':309,'eq':'全部不同（大小写与尾空格均敏感）','sort':'ids 1,3,4,5,2','group':'5 × 1','unique':'a  成功；A 重复 1062','unrep':'😀 成功（F09F9880,1,4）','fact':'0900-bin'},
 {'code':'gbk','name':'gbk_chinese_ci','charset':'gbk','pad':'PAD SPACE','sortlen':1,'id':28,'eq':'A/a/A /A  视为相等','sort':'ids 1,2,3,4,5','group':'4 / 1','unique':'a  重复 1062；A 重复 1062','unrep':'😀 报 1366','fact':'gbk-chinese-ci'},
 {'code':'lat','name':'latin1_swedish_ci','charset':'latin1','pad':'PAD SPACE','sortlen':1,'id':8,'eq':'A/a/A /A  视为相等','sort':'ids 1,2,3,4,5','group':'4 / 1','unique':'a  重复 1062；A 重复 1062','unrep':'😀 报 1366','fact':'latin1-swedish-ci'},
 {'code':'u8','name':'utf8_general_ci','charset':'utf8','pad':'PAD SPACE','sortlen':1,'id':33,'eq':'A/a/A /A  视为相等','sort':'ids 1,2,3,4,5','group':'4 / 1','unique':'a  重复 1062；A 重复 1062','unrep':'😀 报 1366','fact':'utf8-general-ci'},
]
C00_FACTS=[]
for c in COLLS:
    labels=[c['code']+'.ddl',c['code']+'.seed',c['code']+'.collation',c['code']+'.compare',c['code']+'.sort',c['code']+'.group']
    if c['charset']=='utf8mb4': labels += [c['code']+'.unrepresentable',c['code']+'.unrepresentable_read']
    else: labels += [c['code']+'.unrepresentable']
    labels += [c['code']+'.unique.ddl',c['code']+'.unique.i1',c['code']+'.unique.i2',c['code']+'.unique.i3']
    stmt=(f"{c['name']}（{c['charset']}, {c['pad']}, sortlen={c['sortlen']}, id={c['id']}）用于 VARCHAR(20) 建表并实际 COLLATION='{c['name']}'；种子 ('A'),('a'),('A '),('A  '),('B') 在比较口径下：{c['eq']}，排序 {c['sort']}，分组 {c['group']}。UNIQUE 表：先插 'A' 成功，再插 'a ' 结果 {c['unique'].split('；')[0]}，再插 'A' 结果 {c['unique'].split('；')[1]}；不可表示输入：{c['unrep']}。")
    cond={'target':TARGET,'session':'utf8mb4; sql_mode=STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':f"c00_{c['code']}(id INT, v VARCHAR(20) CHARACTER SET {c['charset']} COLLATE {c['name']})",'seed':"('A'),('a'),('A '),('A  '),('B')",'unique_table':f"c00u_{c['code']}(v ... UNIQUE)",'collation_id':c['id'],'pad_attribute':c['pad']}
    C00_FACTS.append((c['fact'],labels,stmt,cond,f"仅测该排序规则与 5 个种子值；未测重音字符、其他字符集/排序规则与更复杂唯一索引。"))
labels=['bincol.ddl','bincol.seed','bincol.collation','bincol.compare','bincol.sort','bincol.group','bincol.bytes','bincol.bytes_read','bincol.unique.ddl','bincol.unique.i1','bincol.unique.i2','bincol.unique.i3']
stmt="binary 排序规则属于 binary 字符集，按原始字节比较；不能直接套用字符排序规则的字符集/尾空格规则。本卡单列 VARBINARY(20) 表 c00_bincol：COLLATION(v)='binary'；X'41',X'4120',X'412020',X'61',X'42' 彼此全部不同，比较仅自身为真，排序 41,4120,412020,42,61，分组 5×1；X'FF' 可按原始字节写入并读回 'FF'；UNIQUE 表中 X'4120' 成功、再插 X'41' 报 1062。"
cond={'target':TARGET,'session':'utf8mb4; sql_mode=STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','table':'c00_bincol(id INT, v VARBINARY(20))','seed':"X'41',X'4120',X'412020',X'61',X'42'",'unique_table':'c00u_bincol(v VARBINARY(20) UNIQUE)','collation_id':63,'pad_attribute':'NO PAD','note':'binary 单列；无字符集不可表示概念，原始字节 0x00-0xFF 可按字节写入'}
C00_FACTS.append(('binary',labels,stmt,cond,'未测 BINARY/CHAR/TEXT/BLOB 与 binary 排序规则的组合、前导零字节与其他字节模式。'))
FACTS['C00']=C00_FACTS
# load R5 inventory
inventory={}
for line in (ROOT/'sprint8022/output/r5/collations.tsv').read_text().splitlines()[1:]:
    p=line.split('\t')
    if p[0] in [c['name'] for c in COLLS]+['binary']:
        inventory[p[0]]={'charset':p[1],'id':int(p[2]),'is_default':p[3]=='True','is_compiled':p[4]=='True','sortlen':int(p[5]),'pad_attribute':p[6],'source':p[7],'source_seq':p[8]}
# build records
base_recs=lines(BASE/'phase2/records.jsonl')
base_bind=read(BASE/'phase2/fact-bindings.json')
new_recs=[]; new_facts={}; new_record_facts={}
for card in list(FACTS):
    rid='P2-'+card
    facts=[]; fids=[]
    for slug,labels,stmt,cond,gap in FACTS[card]:
        fid=f'{rid}.{slug}'; fids.append(fid)
        evid=ev(labels, ('ca','cb') if card=='C00' else ('fa','fb'))
        rec_fact={'fact_id':fid,'statement':stmt,'conditions':cond,'citation':'behavior','evidence':evid,'citable':True,'gaps':gap}
        facts.append(rec_fact)
        new_facts[fid]={'record_id':rid,'citation':'behavior','statement':stmt,'conditions':cond,'evidence':evid}
    if card=='C00':
        name='C00'; kind='scenario'; category='排序规则'; manual_url='https://dev.mysql.com/doc/refman/8.0/en/charset-collations.html'; manual_sec='10.3.2 Collation Support; 10.10.1 Unicode Character Sets'; manual_note='PAD SPACE/NO PAD、_0900_ai_ci/_0900_bin 与 binary 排序规则语义；8.0.22 适用。'
        syntax='C00 排序语义小样（8 规则）'
        objects=['VARCHAR(20)','VARBINARY(20)','UNIQUE']
        inputs=["'A'","'a'","'A '","'A  '","'B'","'😀'","X'41'","X'4120'","X'412020'","X'61'","X'42'","X'FF'"]
        links={'types':['P2-T-CHAR','P2-T-VARCHAR','P2-T-INT','P2-T-VARBINARY']}
        r6=[]; deep=[]; summary='8 个排序规则逐一建表/写入/比较/排序/分组/不可表示/唯一键；utf8mb4_general_ci、utf8mb4_0900_ai_ci 与 utf8mb4_0900_bin 在尾空格与大小写上不同，binary 单列按原始字节。'
        gaps=['仅核对 8 个规则，不代表 272 个排序规则全量；未测重音字符、其他字符集、CHAR 补空格、复杂唯一索引与排序权重。']
        qs={'Q13':'比较、唯一键与分组均随 PAD SPACE/NO PAD 与大小写/重音敏感变化；例如 utf8mb4_general_ci（PAD+CI）把 A/a/A /A   视为相等、唯一键冲突，而 utf8mb4_0900_ai_ci（NO PAD+CI）区分尾空格、唯一键 a  成功但 A 仍冲突；utf8mb4_0900_bin（NO PAD+CS）全部区分。不能把任一代表规则推广到同字符集其他规则。'}
    else:
        name=card[2:].replace('_','') if False else card[2:]
        if card=='F-DATE_ADD': name='DATE_ADD'
        if card=='F-JSON_EXTRACT': name='JSON_EXTRACT'
        if card=='F-ROW_NUMBER': name='ROW_NUMBER'
        kind='function'; category='函数'; manual_url,manual_sec,manual_note=MANUAL[card]; syntax={
            'F-HEX':'HEX(str) / HEX(N)','F-CONCAT':'CONCAT(str1, str2, ...)','F-TRIM':'TRIM([BOTH|LEADING|TRAILING] [remstr] FROM str)',
            'F-CAST':'CAST(expr AS type)','F-COALESCE':'COALESCE(value, ...)','F-IFNULL':'IFNULL(expr1, expr2)','F-ROUND':'ROUND(X[, D])',
            'F-DATE_ADD':'DATE_ADD(date, INTERVAL expr unit)','F-JSON_EXTRACT':'JSON_EXTRACT(json_doc, path[, path] ...)',
            'F-COUNT':'COUNT(*) / COUNT(expr) / COUNT(DISTINCT expr)','F-SUM':'SUM(expr)','F-ROW_NUMBER':'ROW_NUMBER() OVER (...)','F-RANK':'RANK() OVER (...)'}[card]
        objects=OBJECTS[card]; inputs=INPUTS[card]; links={'types':{'F-HEX':['P2-T-INT','P2-T-BINARY','P2-T-VARCHAR'],'F-CONCAT':['P2-T-VARBINARY','P2-T-VARCHAR'],'F-TRIM':['P2-T-CHAR','P2-T-VARCHAR','P2-T-BINARY'],'F-CAST':['P2-T-VARCHAR','P2-T-BINARY','P2-T-DECIMAL'],'F-COALESCE':['P2-T-INT','P2-T-VARCHAR','P2-T-DECIMAL'],'F-IFNULL':['P2-T-INT','P2-T-VARCHAR'],'F-ROUND':['P2-T-DECIMAL'],'F-DATE_ADD':['P2-T-DATE','P2-T-DATETIME'],'F-JSON_EXTRACT':['P2-T-JSON','P2-T-VARCHAR'],'F-COUNT':['P2-T-INT','P2-T-VARBINARY'],'F-SUM':['P2-T-INT','P2-T-DECIMAL'],'F-ROW_NUMBER':['P2-T-INT','P2-T-VARCHAR'],'F-RANK':['P2-T-INT','P2-T-VARCHAR']}[card]}
        r6={'F-HEX':['13-INT','13-BINARY','13-VARCHAR'],'F-CONCAT':['13-VARBINARY','13-VARCHAR'],'F-TRIM':['13-CHAR','13-VARCHAR','13-BINARY'],'F-CAST':['13-VARCHAR','13-BINARY','13-DECIMAL'],'F-COALESCE':['13-INT','13-VARCHAR','13-DECIMAL'],'F-IFNULL':['13-INT','13-VARCHAR'],'F-ROUND':['13-DECIMAL','13-DOUBLE'],'F-DATE_ADD':['13-DATE','13-DATETIME'],'F-JSON_EXTRACT':['13-JSON','13-VARCHAR'],'F-COUNT':['13-INT','13-VARBINARY','15.2-SELECT-GROUP-BY'],'F-SUM':['13-INT','13-DECIMAL','13-DOUBLE','15.2-SELECT-GROUP-BY'],'F-ROW_NUMBER':['13-INT','13-VARCHAR','15.2-SELECT-WINDOW'],'F-RANK':['13-INT','13-VARCHAR','15.2-SELECT-WINDOW']}[card]
        if card=='F-ROW_NUMBER': links['types']=['P2-T-INT','P2-T-VARCHAR']
        summary={'F-HEX':'HEX 对数字/字符串/二进制及表列返回字节十六进制；保留内部零与尾随空格，NULL→NULL。','F-CONCAT':'CONCAT 对空串、NULL、二进制参数与表列返回内容/类型；任一 NULL 传播，含二进制结果为 binary。','F-TRIM':'TRIM 默认空格与显式 BOTH/LEADING/TRAILING、零字节移除串及表列读回。','F-CAST':'CAST 对 CHAR/BINARY 长度、DECIMAL 舍入、SIGNED/UNSIGNED 与非法数值警告及表列转换。','F-COALESCE':'COALESCE 首个非 NULL、空串与 NULL 区分、混合类型字符串化/CHARSET 元数据及表列。','F-IFNULL':'IFNULL 对 NULL/空串/数值/文本替代值及持久化结果与 varchar 元数据。','F-ROUND':'ROUND 精确半值远离零 vs 近似半值偶舍入、正负位数与 DECIMAL/DOUBLE 表列。','F-DATE_ADD':'DATE_ADD 月末/闰日、不同间隔单位、DATE/DATETIME 返回与表列。','F-JSON_EXTRACT':'JSON_EXTRACT 对 JSON null/缺失路径/SQL NULL/多路径及 JSON 表列。','F-COUNT':'COUNT(*)/COUNT(列)/COUNT(DISTINCT) 于空表、NULL、重复值与分组。','F-SUM':'SUM 于空表、全 NULL、分组精确 DECIMAL 与近似 DOUBLE。','F-ROW_NUMBER':'ROW_NUMBER 在稳定键/无稳定键不变量、NULL、分区与外层排序下。','F-RANK':'RANK 与 ROW_NUMBER 对照并列/跳号/NULL/分区/全局排序。'}[card]
        gaps=GAPS[card]
        qs=QUESTIONS.get(card,{})
    runkey='ca' if card=='C00' else 'fa'
    run_b='cb' if card=='C00' else 'fb'
    spec_rel=SPECS[runkey]['path']
    rec={'schema':'p2-b02-record/1','id':rid,'kind':kind,'name':name,'aliases':[name,card]+fids,
         'category':category,'target':TARGET,'build':BUILD,'citation':'behavior','status':'verified','citable':True,
         'manual':{'url':manual_url,'section':manual_sec,'version':'8.0.22','note':manual_note},
         'syntax':syntax,'objects':objects,'inputs':inputs,'task_ids':[card],'related_task_ids':['S02'],
         'factor_ids':[],'factor_type_scope':[],'r6_entry_ids':r6,'r6_branch_ids':[],'deep_claim_ids':[],'deep_factor_ids':[],
         'deep_claim_packages':[],'related_deep_claim_ids':[],'related_deep_factor_ids':[],
         'summary':summary,'gaps':gaps,'links':links,'facts':facts,
         'sources':{'runs':[RUNS[runkey]['path'],RUNS[run_b]['path']],'spec':spec_rel,'manual':[manual_url],'r6_work':[f'sprint8022/work/{x}.json' for x in r6]}}
    if card=='C00':
        rec['inventory']=inventory; rec['inventory_source']='sprint8022/output/r5/collations.tsv'; rec['r5_source']='work/evidence/R4/charset-collation.json'
        rec['sources']['r5_inventory']='sprint8022/output/r5/collations.tsv'
    if qs: rec['questions']=qs
    new_recs.append(rec); new_record_facts[rid]=fids
# merge
recs=base_recs+new_recs
for r in recs: r['schema']='p2-b02-record/1'
wr_lines(P/'records.jsonl',recs)
bind=dict(base_bind)
bind['authored_from']='A03 reviewed records/bindings; B01R2/B01R3 records preserved; B02 new 8.0.22 double-run functions and C00 double-run collation pilot; A03/B01 deep claims, R6, X06, Q09 preserved. Runtime validation reads this manifest, not records.'
bind['record_facts']={**base_bind['record_facts'],**new_record_facts}
bind['facts']={**base_bind['facts'],**new_facts}
wr_json(P/'fact-bindings.json',bind)
print(json.dumps({'records':len(recs),'new_records':len(new_recs),'facts':len(bind['facts']),'new_facts':len(new_facts),'record_facts':len(bind['record_facts']),'claims':len(bind['claims']),'e_reviews':len(bind['e_reviews'])},ensure_ascii=False))
