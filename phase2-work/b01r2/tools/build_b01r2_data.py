"""Build B01 records, fact bindings and E-review bindings from verified sources.

Sources: A03 reviewed records/bindings, B01 selected deep claims, R6 observed factor table,
X06 double-run evidence/criteria, R5 charset-boundary run, and explicitly mapped E-review findings.
"""
import csv, json, collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
A03=ROOT/'phase2-work/candidate-a03/sprint8022'
CAND=ROOT/'phase2-work/candidate-b01r2/sprint8022'
P=CAND/'phase2'
BUILD='e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c'
from b01r2_mappings import T_R6_FACT_MAP, T_R6_REUSE_SCOPE, E_ITEMS as E_ITEMS_V2
def read(p): return json.loads(Path(p).read_text())
def lines(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def split_refs(s): return [x for x in (s or '').split(';') if x]
T_PACKAGES={'T-INT':'T-type-int','T-DECIMAL':'T-type-decimal','T-DATE':'T-type-date','T-DATETIME':'T-type-datetime','T-TIMESTAMP':'T-type-timestamp','T-CHAR':'T-type-char','T-BLOB':'T-type-blob','T-TEXT':'T-type-text','T-JSON':'T-type-json'}
T_FACTS={
 'T-INT':[('declaration-forms','declaration'),('signed-out-of-range-strict','out-of-range-strict'),('invalid-text','invalid-text'),('context-generated-columns','generated')],
 'T-DECIMAL':[('declaration-forms','declaration'),('range-and-scale','range-scale'),('out-of-range-strict','out-of-range-strict'),('scale-padding','scale-padding'),('context-generated-columns','generated')],
 'T-DATE':[('declaration-forms','declaration'),('range','range'),('invalid-date-strict','invalid-date'),('context-generated-columns','generated')],
 'T-DATETIME':[('declaration-forms','declaration'),('range','range'),('above-max-strict','above-max'),('fraction-and-date-only','fraction'),('context-generated-columns','generated')],
 'T-TIMESTAMP':[('declaration-forms','declaration'),('range','range'),('above-max-strict','above-max'),('timezone-conversion','timezone'),('context-generated-columns','generated')],
 'T-CHAR':[('declaration-forms','declaration'),('trailing-space-and-overflow','trailing-overflow'),('comparison','comparison'),('pad-to-full-length','pad-full'),('charset-binary-normalization','charset-binary'),('context-generated-columns','generated')],
 'T-BLOB':[('declaration-forms','declaration'),('content-and-lengths','content-length'),('size-limit','size-limit'),('context-index-prefix','index-prefix'),('context-generated-columns','generated')],
 'T-TEXT':[('declaration-forms','declaration'),('content-and-lengths','content-length'),('size-limit','size-limit'),('context-index-prefix','index-prefix'),('charset-binary-normalization','charset-binary'),('context-generated-columns','generated')],
 'T-JSON':[('declaration-forms','declaration'),('type-detection','type-detection'),('invalid-json','invalid-json'),('storage-and-extract','storage-extract'),('context-restrictions','restrictions'),('context-generated-columns','generated')],
}
T_META={
 'T-INT':{'entry':'13-INT','type_name':'INT','syntax':'INT[(M)] [UNSIGNED] [ZEROFILL]','objects':['INT','INT UNSIGNED','INT(11) ZEROFILL','INT AUTO_INCREMENT'],'inputs':['0','-2147483648','2147483647','-2147483649','2147483648',"'abc'"],
  'boundary_fact_ids':['P2-T-INT.out-of-range-strict','P2-T-INT.declaration'],'object_fact_ids':['P2-T-INT.generated'],
  'summary':'INT 的声明形式、严格模式越界、非数字文本和 VIRTUAL/STORED 生成列上下文；边界为 -2147483649/2147483648 报 1264。',
  'extra_gaps':['未打包：UNSIGNED 上下界/负值、非严格越界、NULL 排序、ZEROFILL/显示宽度、临时表/视图/过程/预处理/主键/索引等上下文；R6 13-INT 的 7 个行为分支仅作对照。']},
 'T-DECIMAL':{'entry':'13-DECIMAL','type_name':'DECIMAL','syntax':'DECIMAL[(M[,D])] [UNSIGNED] [ZEROFILL]','objects':['DECIMAL','DECIMAL(5)','DECIMAL(5,2)','DECIMAL(65,30)'],'inputs':['999.99','-999.99','1000.00','-1000.00','0','12'],
  'boundary_fact_ids':['P2-T-DECIMAL.range-scale','P2-T-DECIMAL.out-of-range-strict','P2-T-DECIMAL.declaration'],'object_fact_ids':['P2-T-DECIMAL.generated'],
  'summary':'DECIMAL 声明/精度/标度、999.99/-999.99 边界、1000.00/-1000.00 严格越界、标度补零与生成列上下文。',
  'extra_gaps':['未打包：非严格越界、rounding-observed、UNSIGNED、NULL 排序、别名、聚合/除法精度、FLOAT/DOUBLE 对照；R6 13-DECIMAL 的 9 个分支仅作对照。']},
 'T-DATE':{'entry':'13-DATE','type_name':'DATE','syntax':'DATE','objects':['DATE'],'inputs':['1000-01-01','9999-12-31','10000-01-01','2020-02-30','0999-12-31'],
  'boundary_fact_ids':['P2-T-DATE.range','P2-T-DATE.invalid-date'],'object_fact_ids':['P2-T-DATE.generated'],
  'summary':'DATE 声明、1000-01-01/9999-12-31 边界、上界/非法日期严格拒绝与生成列上下文。',
  'extra_gaps':['未打包：非严格/ALLOW_INVALID_DATES、零日期观察、NULL 排序、DEFAULT、DATE(3)/UNSIGNED、转换/索引；R6 13-DATE 的 7 个分支仅作对照。'],
  'conflict_notes':[{'claim_id':'clm.T-type-date.lower-bound-not-enforced','status':'conflict','note':'深库该 conflict claim 为 case-level 证据，指出手册下界 1000-01-01 在 8.0.22 实际接受 0999-12-31；本包未将其打包为可引用事实，保留为缺口，不升级。'}]},
 'T-DATETIME':{'entry':'13-DATETIME','type_name':'DATETIME','syntax':'DATETIME[(fsp)]','objects':['DATETIME','DATETIME(6)'],'inputs':['1000-01-01 00:00:00','9999-12-31 23:59:59.999999','10000-01-01 00:00:00','2020-01-01 10:00:00.123456','0999-12-31 23:59:59'],
  'boundary_fact_ids':['P2-T-DATETIME.range','P2-T-DATETIME.above-max'],'object_fact_ids':['P2-T-DATETIME.generated'],
  'summary':'DATETIME 声明、上下界、上界严格拒绝、6 位小数与生成列上下文。',
  'extra_gaps':['未打包：非严格/零值、自动初始化与更新、时区偏移、AT TIME ZONE 限制、UNSIGNED/负 fsp、DEFAULT；R6 13-DATETIME 的 8 个分支仅作对照。'],
  'conflict_notes':[{'claim_id':'clm.T-type-datetime.lower-bound-not-enforced','status':'conflict','note':'深库该 conflict claim 为 case-level 证据，指出手册下界 1000-01-01 00:00:00 在 8.0.22 实际接受 0999-12-31 23:59:59；本包未打包为可引用事实，保留为缺口，不升级。'}]},
 'T-TIMESTAMP':{'entry':'13-TIMESTAMP','type_name':'TIMESTAMP','syntax':'TIMESTAMP[(fsp)]','objects':['TIMESTAMP','TIMESTAMP(6)'],'inputs':['1970-01-01 00:00:01','2038-01-19 03:14:07','2038-01-19 03:14:08','2020-01-01 10:00:00'],
  'boundary_fact_ids':['P2-T-TIMESTAMP.range','P2-T-TIMESTAMP.above-max'],'object_fact_ids':['P2-T-TIMESTAMP.generated'],
  'summary':'TIMESTAMP 声明、上下界、上界严格拒绝、时区换算与生成列上下文。',
  'extra_gaps':['未打包：自动初始化与更新、NULL 属性/fsp、explicit_defaults_for_timestamp、DEFAULT 0、TIMESTAMP/DATETIME 对照；R6 13-TIMESTAMP 的 8 个分支仅作对照。']},
 'T-CHAR':{'entry':'13-CHAR','type_name':'CHAR','syntax':'CHAR[(M)] [CHARACTER SET cs] [COLLATE co]','objects':['CHAR','CHAR(0)','CHAR(4)','CHAR(255)','CHAR(10) CHARACTER SET utf8mb4','CHAR(10) CHARACTER SET latin1','CHAR(10) BINARY'],'inputs':["'A'","'A   '","'ABCDE'",'A中'],
  'boundary_fact_ids':['P2-T-CHAR.declaration','P2-T-CHAR.trailing-overflow'],'object_fact_ids':['P2-T-CHAR.generated','P2-T-CHAR.charset-binary'],
  'summary':'CHAR 声明/字符集、尾空格与超长、比较、PAD_CHAR_TO_FULL_LENGTH、CHARACTER SET binary 归一化与生成列上下文。',
  'extra_gaps':['未打包：多字节/字符集内容读回、唯一索引与尾空格、ASCII/UNICODE 属性、utf8mb3 名称、CAST AS CHAR、CHAR(255) 在 utf8mb4/latin1 的上限；R6 13-CHAR 的 7 个分支仅作对照。']},
 'T-BLOB':{'entry':'13-BLOB','type_name':'BLOB','syntax':'BLOB[(M)]','objects':['BLOB','BLOB NOT NULL'],'inputs':["'中'",'65535 字节','65536 字节'],
  'boundary_fact_ids':['P2-T-BLOB.size-limit','P2-T-BLOB.declaration'],'object_fact_ids':['P2-T-BLOB.index-prefix','P2-T-BLOB.generated'],
  'summary':'BLOB 声明、内容/长度、65535 可写入/65536 严格拒绝、前缀索引与生成列上下文。',
  'extra_gaps':['未打包：BLOB(M) 档位映射、字符集子句、默认值/唯一前缀、排序比较、ALTER 互转/收缩、LOAD DATA 与行格式前缀上限；R6 13-BLOB 的 7 个分支仅作对照。']},
 'T-TEXT':{'entry':'13-TEXT','type_name':'TEXT','syntax':'TEXT[(M)] [CHARACTER SET cs] [COLLATE co]','objects':['TEXT','TEXT NOT NULL','TEXT CHARACTER SET latin1','BLOB-like TEXT CHARACTER SET binary'],'inputs':["'中'",'65535 字节','65536 字节'],
  'boundary_fact_ids':['P2-T-TEXT.size-limit','P2-T-TEXT.declaration'],'object_fact_ids':['P2-T-TEXT.index-prefix','P2-T-TEXT.generated','P2-T-TEXT.charset-binary'],
  'summary':'TEXT 声明/字符集、内容/长度（CHAR_LENGTH 与 OCTET_LENGTH 区分）、65535/65536 边界、前缀索引、binary 归一化与生成列上下文。',
  'extra_gaps':['未打包：TEXT(M) 档位随字符集变化、尾空格/唯一前缀/排序规则、FULLTEXT、默认值、ALTER 收缩、LOAD DATA；R6 13-TEXT 的 7 个分支仅作对照。']},
 'T-JSON':{'entry':'13-JSON','type_name':'JSON','syntax':'JSON','objects':['JSON','JSON NOT NULL'],'inputs':['{}','[]','1','1.5','"s"','true','null','NULL',"'{'",'{"b":2,"a":1}'],
  'boundary_fact_ids':['P2-T-JSON.invalid-json','P2-T-JSON.declaration'],'object_fact_ids':['P2-T-JSON.restrictions','P2-T-JSON.generated'],
  'summary':'JSON 声明、类型识别、非法 JSON 3140、存储/抽取、DEFAULT/索引限制与生成列上下文。',
  'extra_gaps':['未打包（observed）：SQL NULL 与 JSON null 区分、键顺序；未打包：JSON_TABLE/JSON_VALUE/JSON Schema、多值索引、部分更新、存储大小、YEAR 8.0.22 新增、严格/非严格非法文本；R6 13-JSON 的 9 个分支仅作对照。']},
}
# E review items. Each item: name, observation_refs, verdict, match_type, claim_ids, fact_ids, note.
def ref(run,seqs): return [f'{run}#{s}' for s in seqs]
E_ITEMS={
 'B02':[
  {'item':'BINARY(0) DDL and metadata','observation_refs':ref('work/evidence/A/binary.json',[7,10]),'verdict':'citable','match_type':'same_condition_deep','claim_ids':['clm.T-type-binary.deep-len-m0-empty-and-overlong'],'fact_ids':[],'note':'深度 claim 覆盖 BINARY(0) 建表与元数据；同版本同条件，可引用。'},
  {'item':'empty X\'\' accepted and readback','observation_refs':ref('work/evidence/A/binary.json',[19,21]),'verdict':'citable','match_type':'same_condition_deep','claim_ids':['clm.T-type-binary.deep-len-m0-empty-and-overlong'],'fact_ids':[],'note':'深度 claim 覆盖 BINARY(0) 接受空串，HEX 为空、OCTET_LENGTH 0、非 NULL。'},
  {'item':'NULL row accepted and readback','observation_refs':ref('work/evidence/A/binary.json',[19,21]),'verdict':'observed','match_type':'none','claim_ids':[],'fact_ids':[],'note':'R6 A/binary 观察 NULL 行；所选深度 claim 未包含 NULL，不能升级，保留观察。'},
  {'item':'overlong a rejected with 1406','observation_refs':ref('work/evidence/A/binary.json',[20]),'verdict':'citable','match_type':'same_condition_deep','claim_ids':['clm.T-type-binary.deep-len-m0-empty-and-overlong'],'fact_ids':[],'note':'深度 claim 覆盖严格模式写 A 被拒、表内仍 1 行。'}],
 'B04':[
  {'item':'BINARY(255) metadata and boundary','observation_refs':ref('work/evidence/A/binary.json',[8,10]),'verdict':'citable','match_type':'same_condition_deep','claim_ids':['clm.T-type-binary.deep-len-boundary-255'],'fact_ids':[],'note':'深度 claim 覆盖 BINARY(255) 建表、元数据 255 与写满 255 字节；R6 只观察元数据，同条件可引用。'}],
 'B05':[
  {'item':'BINARY(256) rejected 1074','observation_refs':ref('work/evidence/A/binary.json',[9]),'verdict':'citable','match_type':'same_condition_deep','claim_ids':['clm.T-type-binary.deep-len-boundary-256-rejected'],'fact_ids':[],'note':'深度 claim 覆盖 BINARY(256) 建表被拒且不产生表。'}],
 'B06':[
  {'item':'strict overlong write 1406','observation_refs':ref('work/evidence/A/binary.json',[14]),'verdict':'citable','match_type':'same_condition_deep','claim_ids':['clm.T-type-binary.deep-len-m4-overlong-strict'],'fact_ids':[],'note':'深度 claim 覆盖严格模式 BINARY(4) 写 5 字节被拒、0 行。'},
  {'item':'empty-mode overlong truncation warning 1265','observation_refs':ref('work/evidence/A/binary.json',[15,16,17]),'verdict':'citable','match_type':'same_condition_deep','claim_ids':['clm.T-type-binary.deep-len-m4-overlong-loose'],'fact_ids':[],'note':'深度 claim 覆盖非严格模式告警 1265、截断 41424344、长度 4。'}],
 'B10':[
  {'item':'BINARY(4) byte order and short-literal comparison','observation_refs':ref('work/evidence/A/binary.json',[22,23])+ref('work/evidence/R4/binary/binary-facts.json',[12,13]),'verdict':'observed','match_type':'related','claim_ids':['clm.T-type-binary.deep-order-by-byte-order','clm.T-type-binary.deep-order-by-null-position'],'fact_ids':[],'note':'R6 数据含 0x00/空格/61000000/61200000 与短字面量比较；深度 claim 只覆盖不同的字节序/NULL 位置行集，条件不相近到可直接引用，保留观察。'}],
 'B11':[
  {'item':'BINARY(3) unique a vs a\\0 -> 1062','observation_refs':ref('work/evidence/A/binary.json',[24,25,26,27]),'verdict':'citable','match_type':'same_condition_p2_fact','claim_ids':[],'fact_ids':['P2-X02.binary-unique'],'note':'A03 X02 两轮 BINARY(3) 唯一索引：X\'61\' 后写 X\'6100\' 报 1062；与 R6 B11 的 a/a\\0 同字节、同宽度、同唯一键条件（X02 另有 id 主键和三值序列）。原 R6 等级保留 observed。'},
  {'item':'deep BINARY(4) unique padding related','observation_refs':ref('work/evidence/A/binary.json',[24,25,26,27]),'verdict':'observed','match_type':'related','claim_ids':['clm.T-type-binary.deep-unique-padding-collision'],'fact_ids':[],'note':'深库同主题 claim 是 BINARY(4)，宽度不同，仅作相近条件。'}],
 'B12':[
  {'item':'BINARY(4) ordinary index rows','observation_refs':ref('work/evidence/A/binary.json',[34,35,36]),'verdict':'observed','match_type':'related','claim_ids':['clm.T-type-binary.deep-idx-plain'],'fact_ids':[],'note':'深库 deep-idx-plain 为 BINARY(4) 普通索引但写入三行、按值查询；R6 两行/不同行集，非同一条件，保留观察。'}],
 'B13':[
  {'item':'CAST AS CHAR/BINARY','observation_refs':ref('work/evidence/A/binary.json',[37])+ref('work/evidence/A/varbinary.json',[35])+ref('work/evidence/A/string-deep.json',[9,10]),'verdict':'observed','match_type':'none','claim_ids':[],'fact_ids':[],'note':'所选 BINARY/VARBINARY 深度包没有同条件 CAST claim；R6 为观察，保留观察，不升级。'}],
 'B14':[
  {'item':'CHAR BYTE / CHAR(4) BINARY / CHARACTER SET binary mapping','observation_refs':ref('work/evidence/A/binary.json',[28,29,30,31,32,33]),'verdict':'observed','match_type':'related','claim_ids':['clm.T-type-char.declaration-forms','clm.T-type-char.charset-binary-normalization'],'fact_ids':[],'note':'深库 T-type-char 有 CHAR(10) BINARY 与 CHAR(10) CHARACTER SET binary 归一化；宽度/类型与 CHAR BYTE 不同，仅相近条件，保留观察。'}],
 'V02':[
  {'item':'VARBINARY omitted M rejected 1064','observation_refs':ref('work/evidence/A/varbinary.json',[3]),'verdict':'citable','match_type':'same_condition_deep','claim_ids':['clm.T-type-varbinary.deep-len-omitted-rejected'],'fact_ids':[],'note':'深度 claim 覆盖 VARBINARY 省略长度建表被拒且不产生表。'}],
 'V03':[
  {'item':'VARBINARY(0) DDL and empty string','observation_refs':ref('work/evidence/A/varbinary.json',[5,17,19]),'verdict':'citable','match_type':'same_condition_deep','claim_ids':['clm.T-type-varbinary.deep-len-m0-empty-and-overlong'],'fact_ids':[],'note':'深度 claim 覆盖 VARBINARY(0) 接受空串、长度 0、非 NULL。'},
  {'item':'NULL row accepted and readback','observation_refs':ref('work/evidence/A/varbinary.json',[17,19]),'verdict':'observed','match_type':'none','claim_ids':[],'fact_ids':[],'note':'R6 A/varbinary 观察 NULL 行；所选深度 claim 未包含 NULL，保留观察。'},
  {'item':'overlong a rejected 1406','observation_refs':ref('work/evidence/A/varbinary.json',[18]),'verdict':'citable','match_type':'same_condition_deep','claim_ids':['clm.T-type-varbinary.deep-len-m0-empty-and-overlong'],'fact_ids':[],'note':'深度 claim 覆盖严格模式写 A 被拒、表内仍 1 行。'}],
 'V04':[
  {'item':'VARBINARY(255) metadata','observation_refs':ref('work/evidence/A/varbinary.json',[6,8,36]),'verdict':'citable','match_type':'same_condition_deep','claim_ids':['clm.T-type-varbinary.declaration-forms'],'fact_ids':[],'note':'A03 已选深库 declaration-forms 覆盖 VARBINARY(255) 接受与元数据 255/255；同条件可引用。'}],
 'V05':[
  {'item':'VARBINARY(65535) single-column row-size boundary','observation_refs':ref('work/evidence/A/varbinary.json',[7]),'verdict':'observed','match_type':'same_condition_observed','claim_ids':['clm.T-type-varbinary.deep-len-boundary-65535-single-column'],'fact_ids':[],'note':'深库同主题 claim 也是 observed，未提供独立判据；row size 受列/行格式影响，保留观察，不升级。'}],
 'V06':[
  {'item':'strict overlong write 1406','observation_refs':ref('work/evidence/A/varbinary.json',[12]),'verdict':'citable','match_type':'same_condition_deep','claim_ids':['clm.T-type-varbinary.deep-len-m4-overlong-strict'],'fact_ids':[],'note':'深度 claim 覆盖严格模式 VARBINARY(4) 写 5 字节被拒、0 行。'},
  {'item':'empty-mode overlong truncation warning 1265','observation_refs':ref('work/evidence/A/varbinary.json',[13,14,15]),'verdict':'citable','match_type':'same_condition_deep','claim_ids':['clm.T-type-varbinary.deep-len-m4-overlong-loose'],'fact_ids':[],'note':'深度 claim 覆盖非严格模式告警 1265、截断 41424344、长度 4。'}],
 'V10':[
  {'item':'VARBINARY(10) prefix index KEY(a(4))','observation_refs':ref('work/evidence/A/varbinary.json',[28,29,30]),'verdict':'observed','match_type':'related','claim_ids':['clm.T-type-varbinary.deep-idx-prefix-subpart'],'fact_ids':[],'note':'深库 deep-idx-prefix-subpart 是 VARBINARY(4)、前缀长度 2；R6 是 VARBINARY(10)、前缀 4，仅相近条件，保留观察。'}],
 'V12':[
  {'item':'VARBINARY attributes rejected; VARCHAR CHARACTER SET binary mapping','observation_refs':ref('work/evidence/A/varbinary.json',[31,32,33,34])+ref('work/evidence/A/varchar.json',[44,45]),'verdict':'observed','match_type':'related','claim_ids':['clm.T-type-char.charset-binary-normalization'],'fact_ids':[],'note':'深库 T-type-char 有 CHAR(10) CHARACTER SET binary -> binary(10)；R6 是 VARBINARY 拒绝属性与 VARCHAR(4) -> varbinary(4)，类型/宽度不同，仅相近，保留观察。'}],
 'V15':[
  {'item':'LONG VARBINARY alias metadata','observation_refs':ref('work/evidence/A/string-deep.json',[11,12]),'verdict':'observed','match_type':'none','claim_ids':[],'fact_ids':[],'note':'所选深度包没有 LONG VARBINARY 别名同条件 claim；R6 为观察，保留观察。'}],
}
E_OVERALL={'B02':'citable','B04':'citable','B05':'citable','B06':'citable','B10':'observed','B11':'citable','B12':'observed','B13':'observed','B14':'observed','V02':'citable','V03':'citable','V04':'citable','V05':'observed','V06':'citable','V10':'observed','V12':'observed','V15':'observed'}
E_TYPE={'B02':'BINARY','B04':'BINARY','B05':'BINARY','B06':'BINARY','B10':'BINARY','B11':'BINARY','B12':'BINARY','B13':'BINARY/VARBINARY','B14':'BINARY','V02':'VARBINARY','V03':'VARBINARY','V04':'VARBINARY','V05':'VARBINARY','V06':'VARBINARY','V10':'VARBINARY','V12':'VARBINARY','V15':'VARBINARY'}

def main():
    a03_records=lines(A03/'phase2/records.jsonl')
    a03_bind=read(A03/'phase2/fact-bindings.json')
    sel=read(P/'claims/selected-deep-claims.json')
    claims={c['claim_id']:c for c in sel['claims']}
    raw_cases=lines(P/'deep/raw-cases.jsonl')
    factor_rows={r['factor_id']:r for r in csv.DictReader((CAND/'output/r4/binary-varbinary-factors.tsv').open(),delimiter='\t')}
    records=[json.loads(json.dumps(r)) for r in a03_records]
    for r in records: r['schema']='p2-b01r2-record/1'
    facts={fid:json.loads(json.dumps(b)) for fid,b in a03_bind['facts'].items()}
    record_facts={rid:list(ids) for rid,ids in a03_bind['record_facts'].items()}
    # --- T type records ---
    pkg_claims=collections.defaultdict(list)
    for c in sel['claims']: pkg_claims[c['package']].append(c['claim_id'])
    def deep_claim_ref(cid, role):
        c=claims[cid]
        return {'source':'deep_claim','path':'phase2/claims/selected-deep-claims.json','claim_id':cid,'step_ids':[s['step_id'] for s in c['steps']],'role':role}
    def deep_factors_for(cids):
        return sorted({k for cid in cids for s in claims[cid]['steps'] for k in ((raw_cases[(s.get('raw_case_ref') or {}).get('index',-1)].get('case',{}).get('factors') or {}).keys() if 0 <= (s.get('raw_case_ref') or {}).get('index',-1) < len(raw_cases) else [])})
    type_record_ids={}
    for t,flist in T_FACTS.items():
        meta=T_META[t]; pkg=T_PACKAGES[t]; rid=f'P2-{t}'
        # R6 comparison
        work=read(CAND/f'sprint8022/work/{meta["entry"]}.json') if (CAND/f'sprint8022/work/{meta["entry"]}.json').is_file() else read(ROOT/f'sprint8022/work/{meta["entry"]}.json')
        branches=work.get('branches') or []
        branch_ids=[b['branch_id'] for b in branches]
        branch_info=[{'branch_id':b['branch_id'],'citation':b.get('citation'),'status':b.get('status'),'form':b.get('form')} for b in branches]
        selected_ids=[f'clm.{pkg}.{short}' for short,_ in flist]
        unselected=[cid for cid in pkg_claims[pkg] if cid not in selected_ids]
        recfacts=[]
        for short,suffix in flist:
            cid=f'clm.{pkg}.{short}'; c=claims[cid]; fid=f'P2-{t}.{suffix}'
            ev=[deep_claim_ref(cid, short)]
            fact={'fact_id':fid,'citation':'behavior','statement':c['statement'],'conditions':c.get('conditions') or {},'evidence':ev,'citable':True}
            recfacts.append(fact)
            facts[fid]={'record_id':rid,'citation':'behavior','statement':c['statement'],'conditions':c.get('conditions') or {},'evidence':ev}
        record_facts[rid]=[f['fact_id'] for f in recfacts]
        all_fact_ids=[f['fact_id'] for f in recfacts]
        fact_comparison=[]
        for short,suffix in flist:
            cid=f'clm.{pkg}.{short}'; m=T_R6_FACT_MAP[t].get(suffix) or {'branch_ids':[],'relation':'none','note':'R6 无对应分支；不能借证。'}
            fact_comparison.append({'fact_id':f'P2-{t}.{suffix}','claim_id':cid,'deep_conditions':claims[cid].get('conditions') or {},'r6_branch_ids':m['branch_ids'],'relation':m['relation'],'note':m['note']})
        eg=meta.get('extra_gaps') or []
        gap_list=[str(x) for x in eg] if isinstance(eg,list) else [str(eg)]
        gap_list.append(f'深库 {pkg} 共 {len(pkg_claims[pkg])} 个 claim；本包打包 {len(selected_ids)} 个完整 claim，未打包 {len(unselected)} 个。')
        rec={
         'id':rid,'schema':'p2-b01r2-record/1','name':t,'kind':'type','category':'类型','citable':True,'citation':'behavior','status':'verified','target':'8.0.22','build':BUILD,
         'aliases':[t]+selected_ids+all_fact_ids,'objects':meta['objects'],'inputs':meta['inputs'],'syntax':meta['syntax'],'manual':work.get('manual') or [],
         'task_ids':[t],'related_task_ids':[],
         'factor_ids':[],'factor_type_scope':[],
         'r6_entry_ids':[meta['entry']],'r6_branch_ids':branch_ids,
         'deep_claim_ids':selected_ids,'deep_claim_packages':[pkg],'deep_factor_ids':deep_factors_for(selected_ids),'related_deep_claim_ids':[],
         'links':{'r6_entries':[meta['entry']],'r6_branches':branch_ids},
         'summary':meta['summary'],
         'r6_comparison':{'entry':meta['entry'],'branch_count':len(branches),'branches':branch_info,
                         'fact_comparison':fact_comparison,
                         'reuse_scope':T_R6_REUSE_SCOPE,
                         'note':'按事实列深库条件、R6 分支与关联关系；R6 分支只用于入口/交叉核对，不替代深库 verified claim。'},
         'acceptance':{'facts':len(recfacts),'boundary_fact_ids':meta['boundary_fact_ids'],'object_fact_ids':meta['object_fact_ids']},
         'coverage':{'selected_claims':len(selected_ids),'total_claims':len(pkg_claims[pkg]),'unselected_claims':len(unselected)},
         'not_packaged_claim_ids':unselected,
         'conflict_notes':meta.get('conflict_notes') or [],
         'gaps':gap_list,
         'facts':recfacts}
        records.append(rec); type_record_ids[t]=rid
    # --- E review records ---
    e_reviews={}
    for fid,items in E_ITEMS_V2.items():
        row=factor_rows[fid]; rid=f'P2-E-{fid}'; typ=row['type']
        full_refs=split_refs(row['observation_refs'])
        obs_ev=[{'source':'r6_factor','path':'output/r4/binary-varbinary-factors.tsv','factor_id':fid,'observation_refs':full_refs,'role':'r6-observation'}]
        fact={'fact_id':f'P2-E-{fid}.observation','citation':'observed','statement':row['fact'],'conditions':row.get('conditions') or '','evidence':obs_ev,'citable':False}
        # claims referenced in items
        all_claims=sorted({cid for it in items for cid in it.get('claim_ids') or []})
        citable_claims=sorted({cid for it in items if it['verdict']=='citable' and it['match_type']=='same_condition_deep' for cid in it.get('claim_ids') or []})
        citable_facts=sorted({x for it in items if it['verdict']=='citable' for x in it.get('fact_ids') or []})
        related_claims=sorted({cid for it in items if it['verdict']=='observed' and it['match_type'] in ('related','same_condition_observed') for cid in it.get('claim_ids') or []})
        primary=[it for it in items if it.get('scope','r6_condition')=='r6_condition']
        overall='citable' if primary and all(it['verdict']=='citable' for it in primary) else 'observed'
        retained=[it['item'] for it in items if it['verdict']=='observed']
        exp_factors=deep_factors_for(all_claims) if all_claims else []
        # r6 entries/branches
        bids=split_refs(row['branch_ids']); entries=sorted({b.split('#',1)[0] for b in bids})
        scope=[typ]
        type_links=[x for x in ['P2-T-BINARY','P2-T-VARBINARY'] if x.split('-')[-1] in [z for z in scope]] if typ=='BINARY/VARBINARY' else [f'P2-T-{typ}']
        rec={
         'id':rid,'schema':'p2-b01r2-record/1','name':f'E-{fid}','kind':'factor_review','category':'观察复核','citable':False,'citation':'observed','status':'observed','target':'8.0.22','build':BUILD,
         'aliases':[f'E-{fid}',fact['fact_id']],'factor_ids':[fid],'factor_type_scope':scope,
         'r6_entry_ids':entries,'r6_branch_ids':bids,
         'task_ids':[f'E-{fid}'],'related_task_ids':[],
         'deep_claim_ids':all_claims,'deep_claim_packages':sorted({claims[c]['package'] for c in all_claims}) if all_claims else [],'deep_factor_ids':exp_factors,'related_deep_claim_ids':[],
         'links':{'types':type_links},
         'old_level':'observed','verdict':overall,'retained_observed':retained,
         'citable_claim_ids':citable_claims,'citable_fact_ids':citable_facts,'related_claim_ids':related_claims,
         'observation_refs':full_refs,
         'findings':items,
         'summary':f'R6 {fid} 原等级 observed 保留；复核 overall={overall}。同条件可引用 claim={len(citable_claims)}、P2 事实={len(citable_facts)}；相近条件 claim={len(related_claims)}；保留观察项={len(retained)}。',
         'gaps':[f'旧 R6 等级 observed 保留；未匹配同条件判据的项不升级。'] + [it['item']+': '+it['note'] for it in items if it['verdict']=='observed'],
         'facts':[fact]}
        records.append(rec); record_facts[rid]=[fact['fact_id']]
        facts[fact['fact_id']]={'record_id':rid,'citation':'observed','statement':fact['statement'],'conditions':fact['conditions'],'evidence':obs_ev}
        e_reviews[rid]={'record_id':rid,'factor_id':fid,'old_level':'observed','overall_verdict':overall,'observation_refs':full_refs,'items':items,'retained_observed':retained,'citable_claim_ids':citable_claims,'citable_fact_ids':citable_facts,'related_claim_ids':related_claims}
    # --- Q09 record ---
    r5path='work/evidence/R5/charset/charset-boundaries.json'
    r5=read(CAND/r5path)
    r5_run_id=r5.get('run_id')
    r5_labels={s['seq']:s['label'] for s in r5['steps']}
    q09_criteria={
      'target':'8.0.22','build':BUILD,'run_path':r5path,'run_id':r5_run_id,
      'facts':{
        'P2-Q09.utf8mb4-emoji': {'steps':[
          {'role':'names','seq':3,'label':'setup.names','sql':'SET NAMES utf8mb4','errno':0,'rows':None},
          {'role':'ddl','seq':4,'label':'u4.create','sql':'CREATE TABLE b_utf8mb4(v VARCHAR(20) CHARACTER SET utf8mb4) ENGINE=InnoDB','errno':0,'rows':None},
          {'role':'insert','seq':5,'label':'u4.ins.emoji','sql':"INSERT INTO b_utf8mb4 VALUES ('😀')",'errno':0,'rows':None},
          {'role':'read','seq':6,'label':'u4.read','sql':'SELECT HEX(v), CHAR_LENGTH(v), OCTET_LENGTH(v), COLLATION(v) FROM b_utf8mb4','errno':0,'rows':[['F09F9880',1,4,'utf8mb4_0900_ai_ci']]}
        ]},
        'P2-Q09.gbk-cn': {'steps':[
          {'role':'names','seq':3,'label':'setup.names','sql':'SET NAMES utf8mb4','errno':0,'rows':None},
          {'role':'ddl','seq':11,'label':'gbk.create','sql':'CREATE TABLE b_gbk(v VARCHAR(20) CHARACTER SET gbk) ENGINE=InnoDB','errno':0,'rows':None},
          {'role':'insert','seq':12,'label':'gbk.ins.cn','sql':"INSERT INTO b_gbk VALUES ('中')",'errno':0,'rows':None},
          {'role':'read','seq':13,'label':'gbk.read','sql':'SELECT HEX(v), CHAR_LENGTH(v), OCTET_LENGTH(v), COLLATION(v) FROM b_gbk','errno':0,'rows':[['D6D0',1,2,'gbk_chinese_ci']]}
        ]},
        'P2-Q09.gbk-emoji-rejected': {'steps':[
          {'role':'names','seq':3,'label':'setup.names','sql':'SET NAMES utf8mb4','errno':0,'rows':None},
          {'role':'ddl','seq':11,'label':'gbk.create','sql':'CREATE TABLE b_gbk(v VARCHAR(20) CHARACTER SET gbk) ENGINE=InnoDB','errno':0,'rows':None},
          {'role':'insert','seq':12,'label':'gbk.ins.cn','sql':"INSERT INTO b_gbk VALUES ('中')",'errno':0,'rows':None},
          {'role':'read','seq':13,'label':'gbk.read','sql':'SELECT HEX(v), CHAR_LENGTH(v), OCTET_LENGTH(v), COLLATION(v) FROM b_gbk','errno':0,'rows':[['D6D0',1,2,'gbk_chinese_ci']]},
          {'role':'action','seq':14,'label':'gbk.ins.emoji','sql':"INSERT INTO b_gbk VALUES ('😀')",'errno':1366,'rows':None}
        ]}
      }
    }
    q09_criteria_path='phase2/evidence/specs/q09-r5-criteria.json'
    (P/'evidence/specs/q09-r5-criteria.json').write_text(json.dumps(q09_criteria,ensure_ascii=False,indent=2)+'\n')
    def r5ref(fact_id,role='r5-run'):
        steps=q09_criteria['facts'][fact_id]['steps']
        return {'source':'r5_run','path':r5path,'run_id':r5_run_id,'seqs':[st['seq'] for st in steps],
                'step_labels':[r5_labels[st['seq']] for st in steps],
                'criteria_path':q09_criteria_path,'criteria_fact':fact_id,'role':role}
    q09_claims=['clm.T-type-varchar.length-functions']
    q09_facts=[]
    def add_q09(fid,stmt,conds,ev):
        nonlocal q09_facts
        f={'fact_id':fid,'citation':'behavior','statement':stmt,'conditions':conds,'evidence':ev,'citable':True}
        q09_facts.append(f); facts[fid]={'record_id':'P2-Q09','citation':'behavior','statement':stmt,'conditions':conds,'evidence':ev}
    add_q09('P2-Q09.utf8mb4-emoji',
      "SET NAMES utf8mb4；CREATE TABLE b_utf8mb4(v VARCHAR(20) CHARACTER SET utf8mb4)；写入 '😀' 成功；CHAR_LENGTH=1、OCTET_LENGTH=4、HEX=F09F9880、COLLATION=utf8mb4_0900_ai_ci。",
      {'charset':'utf8mb4','type':'VARCHAR(20)','input':'😀','session':'SET NAMES utf8mb4','ddl':'CREATE TABLE b_utf8mb4(v VARCHAR(20) CHARACTER SET utf8mb4) ENGINE=InnoDB'},[r5ref('P2-Q09.utf8mb4-emoji')])
    add_q09('P2-Q09.gbk-cn',
      "SET NAMES utf8mb4；CREATE TABLE b_gbk(v VARCHAR(20) CHARACTER SET gbk)；写入 '中' 成功；CHAR_LENGTH=1、OCTET_LENGTH=2、HEX=D6D0、COLLATION=gbk_chinese_ci。",
      {'charset':'gbk','type':'VARCHAR(20)','input':'中','session':'SET NAMES utf8mb4','ddl':'CREATE TABLE b_gbk(v VARCHAR(20) CHARACTER SET gbk) ENGINE=InnoDB'},[r5ref('P2-Q09.gbk-cn')])
    add_q09('P2-Q09.gbk-emoji-rejected',
      "SET NAMES utf8mb4；b_gbk 先写入 '中' 并读回 D6D0；随后写入 '😀' 报 errno 1366；该步未记录失败后的写后行，不推断行集。",
      {'charset':'gbk','type':'VARCHAR(20)','input':'😀','session':'SET NAMES utf8mb4','pre_rows':[['D6D0',1,2,'gbk_chinese_ci']]},[r5ref('P2-Q09.gbk-emoji-rejected')])
    cid='clm.T-type-varchar.length-functions'; c=claims[cid]
    ddl_case_id='cas.T-type-varchar.special-length-functions.0018'
    raw_ddl=next(x for x in raw_cases if x['case_id']==ddl_case_id)
    ddl_step=next(s for s in raw_ddl['case']['steps'] if s.get('step_id','').endswith('.s01'))
    ddl_ref={'source':'deep_case_step','path':'phase2/deep/raw-cases.jsonl','case_id':ddl_case_id,'run_id':raw_ddl['run_id'],'step_id':ddl_step['step_id'],'expected_sql':ddl_step['sql'],'role':'ddl'}
    add_q09('P2-Q09.utf8mb4-cn',
      "深库用例 DDL CREATE TABLE t (b VARCHAR(4)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC（claim conditions: type VARCHAR(4), charset utf8mb4）；写入 '中' 后 OCTET_LENGTH=3、CHAR_LENGTH=1、HEX=E4B8AD。",
      {**(c.get('conditions') or {}),'ddl':ddl_step['sql']},[deep_claim_ref(cid,'length-functions'),ddl_ref])
    record_facts['P2-Q09']=[f['fact_id'] for f in q09_facts]
    q09={
     'id':'P2-Q09','schema':'p2-b01r2-record/1','name':'Q09-VARCHAR-CHARSET','kind':'question','category':'问题','citable':True,'citation':'behavior','status':'verified','target':'8.0.22','build':BUILD,
     'aliases':['Q09','P2-Q09','VARCHAR GBK','VARCHAR utf8mb4']+[f['fact_id'] for f in q09_facts],
     'objects':['GBK','utf8mb4','VARCHAR(20)','VARCHAR(4)'],'inputs':['中','😀'],
     'task_ids':[],'related_task_ids':['T-VARCHAR','T-CHAR','T-TEXT'],
     'factor_ids':[],'factor_type_scope':[],
     'r6_entry_ids':[],'r6_branch_ids':[],
     'deep_claim_ids':q09_claims,'deep_claim_packages':['T-type-varchar'],'deep_factor_ids':deep_factors_for(q09_claims),'related_deep_claim_ids':[],
     'links':{'types':['P2-T-VARCHAR','P2-T-CHAR','P2-T-TEXT']},
     'summary':"Q09：R5 冻结运行已绑定 run_id、SET NAMES、建表列宽/字符集、写入和读回；utf8mb4 emoji 1 字符 4 字节，GBK 中 1 字符 2 字节，GBK emoji 报 1366（前有中行，失败后行集不推断）；utf8mb4 中来自深库 VARCHAR(4) 用例，并追到其 raw case DDL。",
     'gaps':["R5 同一边界运行未覆盖 utf8mb4 '中'（该运行 utf8mb4 只测 emoji，utf8mb3 测 '中'）；utf8mb4 '中' 来自 A03 深度 claim，表/列宽与 R5 不同。",
             "未测 GBK/utf8mb4 在 VARCHAR(4) 或字符/字节长度上限附近的截断/越界；R5 仅 VARCHAR(10)/VARCHAR(20) 小值。",
             "未测 GBK 到 utf8mb4 转换、非法 GBK 字节序列、GBK 比较/排序/分组、GBK 索引唯一性。",
             "未测 utf8mb4 4 字节字符在长度上限或与 GBK 列比较/赋值时的行为。"],
     'facts':q09_facts}
    records.append(q09)
    # --- X06 record ---
    x06_runs=[('run-a','phase2/evidence/runs/x06-overlong-a.json'),('run-b','phase2/evidence/runs/x06-overlong-b.json')]
    x06_spec='phase2/evidence/specs/x06-overlong.json'
    x06_criteria_path='phase2/evidence/specs/x06-overlong-criteria.json'
    x06_cases={
      'insert.strict': {
        'mode':'strict','operation':'INSERT','table':'x06_insert_strict','column':'VARBINARY(4)','value_hex':'4142434445',
        'labels':{'mode':'strict.mode','mode_read':'strict.mode.read','ddl':'insert.strict.create','seed':'insert.strict.base','pre':'insert.strict.pre','action':'insert.strict.action','post':'insert.strict.post'},
        'expected':{
          'mode':{'sql':"SET SESSION sql_mode='STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION'",'errno':0},
          'mode_read':{'rows':[['STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION']],'errno':0},
          'ddl':{'sql':'CREATE TABLE x06_insert_strict(id INT PRIMARY KEY, v VARBINARY(4)) ENGINE=InnoDB','errno':0},
          'seed':{'sql':"INSERT INTO x06_insert_strict VALUES (1, X'41')",'errno':0},
          'pre':{'rows':[[1,'41',1,0]],'errno':0},
          'action':{'sql':"INSERT INTO x06_insert_strict VALUES (2, X'4142434445')",'errno':1406,'warnings':[['Error',1406,"Data too long for column 'v' at row 1"]],'warning_count':None},
          'post':{'rows':[[1,'41',1,0]],'errno':0}
        }
      },
      'update.strict': {
        'mode':'strict','operation':'UPDATE','table':'x06_update_strict','column':'VARBINARY(4)','value_hex':'4142434445',
        'labels':{'mode':'strict.mode','mode_read':'strict.mode.read','ddl':'update.strict.create','seed':'update.strict.base','pre':'update.strict.pre','action':'update.strict.action','post':'update.strict.post'},
        'expected':{
          'mode':{'sql':"SET SESSION sql_mode='STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION'",'errno':0},
          'mode_read':{'rows':[['STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION']],'errno':0},
          'ddl':{'sql':'CREATE TABLE x06_update_strict(id INT PRIMARY KEY, v VARBINARY(4)) ENGINE=InnoDB','errno':0},
          'seed':{'sql':"INSERT INTO x06_update_strict VALUES (1, X'4142')",'errno':0},
          'pre':{'rows':[[1,'4142',2,0]],'errno':0},
          'action':{'sql':"UPDATE x06_update_strict SET v=X'4142434445' WHERE id=1",'errno':1406,'warnings':[['Error',1406,"Data too long for column 'v' at row 1"]],'warning_count':None},
          'post':{'rows':[[1,'4142',2,0]],'errno':0}
        }
      },
      'ignore.strict': {
        'mode':'strict','operation':'INSERT IGNORE','table':'x06_ignore_strict','column':'VARBINARY(4)','value_hex':'4142434445',
        'labels':{'mode':'strict.mode','mode_read':'strict.mode.read','ddl':'ignore.strict.create','seed':'ignore.strict.base','pre':'ignore.strict.pre','action':'ignore.strict.action','post':'ignore.strict.post'},
        'expected':{
          'mode':{'sql':"SET SESSION sql_mode='STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION'",'errno':0},
          'mode_read':{'rows':[['STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION']],'errno':0},
          'ddl':{'sql':'CREATE TABLE x06_ignore_strict(id INT PRIMARY KEY, v VARBINARY(4)) ENGINE=InnoDB','errno':0},
          'seed':{'sql':"INSERT INTO x06_ignore_strict VALUES (1, X'41')",'errno':0},
          'pre':{'rows':[[1,'41',1,0]],'errno':0},
          'action':{'sql':"INSERT IGNORE INTO x06_ignore_strict VALUES (2, X'4142434445')",'errno':0,'warnings':[['Warning',1265,"Data truncated for column 'v' at row 1"]],'warning_count':1},
          'post':{'rows':[[1,'41',1,0],[2,'41424344',4,0]],'errno':0}
        }
      },
      'insert.empty': {
        'mode':'empty','operation':'INSERT','table':'x06_insert_empty','column':'VARBINARY(4)','value_hex':'4142434445',
        'labels':{'mode':'empty.mode','mode_read':'empty.mode.read','ddl':'insert.empty.create','seed':'insert.empty.base','pre':'insert.empty.pre','action':'insert.empty.action','post':'insert.empty.post'},
        'expected':{
          'mode':{'sql':"SET SESSION sql_mode=''",'errno':0},
          'mode_read':{'rows':[['']],'errno':0},
          'ddl':{'sql':'CREATE TABLE x06_insert_empty(id INT PRIMARY KEY, v VARBINARY(4)) ENGINE=InnoDB','errno':0},
          'seed':{'sql':"INSERT INTO x06_insert_empty VALUES (1, X'41')",'errno':0},
          'pre':{'rows':[[1,'41',1,0]],'errno':0},
          'action':{'sql':"INSERT INTO x06_insert_empty VALUES (2, X'4142434445')",'errno':0,'warnings':[['Warning',1265,"Data truncated for column 'v' at row 1"]],'warning_count':1},
          'post':{'rows':[[1,'41',1,0],[2,'41424344',4,0]],'errno':0}
        }
      },
      'update.empty': {
        'mode':'empty','operation':'UPDATE','table':'x06_update_empty','column':'VARBINARY(4)','value_hex':'4142434445',
        'labels':{'mode':'empty.mode','mode_read':'empty.mode.read','ddl':'update.empty.create','seed':'update.empty.base','pre':'update.empty.pre','action':'update.empty.action','post':'update.empty.post'},
        'expected':{
          'mode':{'sql':"SET SESSION sql_mode=''",'errno':0},
          'mode_read':{'rows':[['']],'errno':0},
          'ddl':{'sql':'CREATE TABLE x06_update_empty(id INT PRIMARY KEY, v VARBINARY(4)) ENGINE=InnoDB','errno':0},
          'seed':{'sql':"INSERT INTO x06_update_empty VALUES (1, X'4142')",'errno':0},
          'pre':{'rows':[[1,'4142',2,0]],'errno':0},
          'action':{'sql':"UPDATE x06_update_empty SET v=X'4142434445' WHERE id=1",'errno':0,'warnings':[['Warning',1265,"Data truncated for column 'v' at row 1"]],'warning_count':1},
          'post':{'rows':[[1,'41424344',4,0]],'errno':0}
        }
      },
      'ignore.empty': {
        'mode':'empty','operation':'INSERT IGNORE','table':'x06_ignore_empty','column':'VARBINARY(4)','value_hex':'4142434445',
        'labels':{'mode':'empty.mode','mode_read':'empty.mode.read','ddl':'ignore.empty.create','seed':'ignore.empty.base','pre':'ignore.empty.pre','action':'ignore.empty.action','post':'ignore.empty.post'},
        'expected':{
          'mode':{'sql':"SET SESSION sql_mode=''",'errno':0},
          'mode_read':{'rows':[['']],'errno':0},
          'ddl':{'sql':'CREATE TABLE x06_ignore_empty(id INT PRIMARY KEY, v VARBINARY(4)) ENGINE=InnoDB','errno':0},
          'seed':{'sql':"INSERT INTO x06_ignore_empty VALUES (1, X'41')",'errno':0},
          'pre':{'rows':[[1,'41',1,0]],'errno':0},
          'action':{'sql':"INSERT IGNORE INTO x06_ignore_empty VALUES (2, X'4142434445')",'errno':0,'warnings':[['Warning',1265,"Data truncated for column 'v' at row 1"]],'warning_count':1},
          'post':{'rows':[[1,'41',1,0],[2,'41424344',4,0]],'errno':0}
        }
      }
    }
    (P/'evidence/specs/x06-overlong-criteria.json').write_text(json.dumps({
      'target':'8.0.22','build':BUILD,'spec':x06_spec,'value_hex':'4142434445','column':'VARBINARY(4)',
      'modes':{'strict':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','empty':''},
      'cleanup':'DROP DATABASE x06','cases':x06_cases
    },ensure_ascii=False,indent=2)+'\n')
    x06_data={}
    for role,path in x06_runs:
        d=read(CAND/path); x06_data[role]=(path,d,{s['label']:s['seq'] for s in d['steps']})
    def x06refs(labels,case_key):
        out=[]
        for role,path in x06_runs:
            d=x06_data[role][1]; mp=x06_data[role][2]
            seqs=[mp[l] for l in labels]
            out.append({'source':'p2_run','path':path,'spec':x06_spec,'run_id':d['run_id'],'step_labels':labels,'seqs':seqs,
                        'criteria_path':x06_criteria_path,'criteria_case':case_key,'role':role})
        return out
    def case_labels(case_key): return list(x06_cases[case_key]['labels'].values())
    x06_facts=[]
    def add_x06(fid,stmt,case_key):
        case=x06_cases[case_key]; labels=case_labels(case_key)
        conds={'mode':case['mode'],'sql_mode':x06_cases[case_key]['expected']['mode_read']['rows'][0][0],
               'operation':case['operation'],'table':case['table'],'column':case['column'],'value_hex':case['value_hex'],
               'ddl':case['expected']['ddl']['sql'],'seed':case['expected']['seed']['sql']}
        ev=x06refs(labels,case_key)
        f={'fact_id':fid,'citation':'behavior','statement':stmt,'conditions':conds,'evidence':ev,'citable':True}
        x06_facts.append(f); facts[fid]={'record_id':'P2-X06','citation':'behavior','statement':stmt,'conditions':conds,'evidence':ev}
    add_x06('P2-X06.insert-strict',
      "表 x06_insert_strict；种子 (1,X'41')；写前行 [[1,'41',1,0]]；INSERT 5 字节 X'4142434445' 报 1406，即时 Error 1406 Data too long；写后行仍 [[1,'41',1,0]]。",
      'insert.strict')
    add_x06('P2-X06.update-strict',
      "表 x06_update_strict；种子 (1,X'4142')；写前行 [[1,'4142',2,0]]；UPDATE 5 字节 X'4142434445' 报 1406，即时 Error 1406 Data too long；写后行仍 [[1,'4142',2,0]]。",
      'update.strict')
    add_x06('P2-X06.ignore-strict',
      "表 x06_ignore_strict；种子 (1,X'41')；写前行 [[1,'41',1,0]]；INSERT IGNORE 5 字节 X'4142434445' 成功 errno=0、即时 Warning 1265；写后行 [[1,'41',1,0],[2,'41424344',4,0]]。",
      'ignore.strict')
    add_x06('P2-X06.insert-empty',
      "表 x06_insert_empty；种子 (1,X'41')；写前行 [[1,'41',1,0]]；INSERT 5 字节 X'4142434445' 成功 errno=0、即时 Warning 1265；写后行 [[1,'41',1,0],[2,'41424344',4,0]]。",
      'insert.empty')
    add_x06('P2-X06.update-empty',
      "表 x06_update_empty；种子 (1,X'4142')；写前行 [[1,'4142',2,0]]；UPDATE 5 字节 X'4142434445' 成功 errno=0、即时 Warning 1265；写后行 [[1,'41424344',4,0]]。",
      'update.empty')
    add_x06('P2-X06.ignore-empty',
      "表 x06_ignore_empty；种子 (1,X'41')；写前行 [[1,'41',1,0]]；INSERT IGNORE 5 字节 X'4142434445' 成功 errno=0、即时 Warning 1265；写后行 [[1,'41',1,0],[2,'41424344',4,0]]。",
      'ignore.empty')
    record_facts['P2-X06']=[f['fact_id'] for f in x06_facts]
    x06={
     'id':'P2-X06','schema':'p2-b01r2-record/1','name':'X06','kind':'scenario','category':'场景','citable':True,'citation':'behavior','status':'verified','target':'8.0.22','build':BUILD,
     'aliases':['X06','Q10','超长写入']+[f['fact_id'] for f in x06_facts],
     'objects':['VARBINARY(4)'],'inputs':["X'4142434445'",'strict/empty sql_mode','INSERT/UPDATE/INSERT IGNORE'],
     'task_ids':['X06'],'related_task_ids':['E-V06','T-VARBINARY'],
     'factor_ids':[],'factor_type_scope':['VARBINARY'],
     'r6_entry_ids':['13-VARBINARY'],'r6_branch_ids':['13-VARBINARY#B3'],
     'deep_claim_ids':[],'deep_claim_packages':[],'deep_factor_ids':[],'related_deep_claim_ids':[],
     'links':{'types':['P2-T-VARBINARY'],'r6_entries':['13-VARBINARY'],'r6_branches':['13-VARBINARY#B3'],'r6_factors':['V06']},
     'scenario':{'spec':x06_spec,'criteria':x06_criteria_path,'value_hex':'4142434445','column':'VARBINARY(4)','modes':{'strict':'STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','empty':''},'cleanup':'DROP DATABASE x06','cases':x06_cases},
     'summary':'X06/Q10：VARBINARY(4) 同一超长值 X\'4142434445\'，严格/空模式 x INSERT/UPDATE/INSERT IGNORE 的完整模式、DDL、种子、写前行、即时诊断级别/代码、错误码与写后行双跑对照；每轮逐项对独立 criteria，两轮关键结果一致。',
     'gaps':['只覆盖 VARBINARY(4)、单行基线、一个超长值、一个严格 sql_mode 和一个空模式；未推广到其他宽度、值、行数、引擎、IGNORE 的其他错误类别或触发器/外键/分区上下文。','R6 13-VARBINARY#B3 与深库 V06 仅覆盖 INSERT 严格/非严格，未覆盖 UPDATE/INSERT IGNORE；本卡以 B01 新双跑为直接依据。'],
     'facts':x06_facts}
    records.append(x06)
    # --- write records ---
    with (P/'records.jsonl').open('w') as fh:
        for r in records: fh.write(json.dumps(r,ensure_ascii=False)+'\n')
    # --- claims bindings ---
    all_claim_ids=[c['claim_id'] for c in sel['claims']]
    claims_b={}
    a03_claims={k:v for k,v in a03_bind['claims'].items()}
    # package_facts from combined fact bindings
    pkg_facts=collections.defaultdict(list)
    for fid,fb in facts.items():
        for e in fb.get('evidence') or []:
            if e.get('source')=='deep_claim': pkg_facts[e['claim_id']].append(fid)
    for cid,c in claims.items():
        if cid in a03_claims:
            b=json.loads(json.dumps(a03_claims[cid])); b['package_facts']=sorted(set(pkg_facts.get(cid,[])), key=lambda x: facts[x]['record_id']+x)
            claims_b[cid]=b
        else:
            status=c['status']; partial=c['selected_evidence_count']<c['source_evidence_count']
            claims_b[cid]={'package':c['package'],'status':status,'statement':c['statement'],'scope_target':'8.0.22','scope_build':BUILD,
                           'source_evidence_count':c['source_evidence_count'],'selected_evidence_count':c['selected_evidence_count'],
                           'selected_step_ids':[s['step_id'] for s in c['steps']],'partial':partial,
                           'citable':status=='verified' and not partial,'independent_criterion':c.get('independent_criterion',False),
                           'package_facts':sorted(set(pkg_facts.get(cid,[])), key=lambda x: facts[x]['record_id']+x)}
    # sanity: binding claims must match selected claims exactly
    if set(claims_b)!=set(claims): raise SystemExit('claim binding set mismatch')
    bind={
     'target':'8.0.22','build':BUILD,
     'authored_from':'A03 reviewed records/bindings; B01R2 selected deep claims; R6 observed factor table; explicit E-review condition mapping; X06 double-run independent criteria; R5 charset-boundary frozen run with criteria; deep raw case DDL environment. Runtime validation reads this manifest, not records.',
     'record_facts':record_facts,'facts':facts,'claims':claims_b,'e_reviews':e_reviews}
    (P/'fact-bindings.json').write_text(json.dumps(bind,ensure_ascii=False,indent=2)+'\n')
    (P/'e-reviews.json').write_text(json.dumps({'target':'8.0.22','build':BUILD,'reviews':e_reviews},ensure_ascii=False,indent=2)+'\n')
    print('records',len(records),'facts',len(facts),'claims',len(claims_b),'e_reviews',len(e_reviews),'record_facts',len(record_facts))
if __name__=='__main__': main()
