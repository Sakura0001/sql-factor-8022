import json, collections
from pathlib import Path
ROOT=Path.cwd(); CAND=ROOT/'phase2-work/candidate-a02/sprint8022'; P2=CAND/'phase2'
sel=json.load(open(P2/'claims/selected-deep-claims.json'))
claims={c['claim_id']:c for c in sel['claims']}
raw_cases=[json.loads(x) for x in (P2/'deep/raw-cases.jsonl').read_text().splitlines() if x.strip()]

def claim_steps(cid):
    return [e['step_id'] for e in claims[cid]['steps']]
def step_ids(cid, wanted):
    ids=[e['step_id'] for e in claims[cid]['steps']]
    missing=set(wanted)-set(ids)
    if missing: raise SystemExit('missing selected steps '+cid+' '+str(missing))
    return [x for x in ids if x in set(wanted)]
def cref(cid, ids=None):
    return {'source':'deep_claim','path':'phase2/claims/selected-deep-claims.json','claim_id':cid,
            'step_ids': ids if ids is not None else claim_steps(cid)}
def run_data(path):
    rel=str(Path(path).relative_to(CAND)); d=json.load(open(path))
    return rel,d,{s.get('label'):s['seq'] for s in d['steps']}
def p2_ref(spec, labels):
    out=[]
    for rep in ('a','b'):
        p=P2/'evidence/runs'/f'{spec}-{rep}.json'; rel,d,lab=run_data(p)
        missing=[x for x in labels if x not in lab]
        if missing: raise SystemExit(f'missing labels {spec} {missing}')
        out.append({'source':'p2_run','path':rel,'spec':f'phase2/evidence/specs/{spec}.json',
                    'run_id':d['run_id'],'step_labels':labels,'seqs':[lab[x] for x in labels]})
    return out
def fact(fid,statement,conditions,citation,evidence,gaps='',**extra):
    f={'fact_id':fid,'statement':statement,'conditions':conditions,'citation':citation,
       'evidence':evidence,'gaps':gaps}
    f.update(extra); return f
def manual(url='https://dev.mysql.com/doc/refman/8.0/en/string-functions.html'):
    return {'url':url,'section':'14.8 String Functions and Operators','version':'8.0.22'}
def deep_factors(cids):
    out=set()
    for cid in cids:
        for s in claims[cid]['steps']:
            rr=s.get('raw_case_ref') or {}
            if 0 <= rr.get('index',-1) < len(raw_cases):
                out.update((raw_cases[rr['index']].get('case',{}).get('factors') or {}).keys())
    return sorted(out)
def fs_source(cids):
    return {'source_claim_ids':cids,
            'source_statements':{c:claims[c]['statement'] for c in cids},
            'source_evidence_counts':{c:claims[c]['source_evidence_count'] for c in cids},
            'selected_evidence_counts':{c:len(claims[c]['steps']) for c in cids}}
def fs_fact(fid,statement,conditions,evidence,cids,gaps='',**extra):
    payload=dict(package_scope='selected deep steps only; original statement retained as provenance',**fs_source(cids))
    payload.update(extra)
    return fact(fid,statement,conditions,'behavior',evidence,gaps,**payload)

# --- common helper for type records ---------------------------------------
records=[]
# F-SUBSTRING
FSUB='F-str-substring'
fsub_claims=[f'clm.{FSUB}.{x}' for x in ['unit-model','syntax-equivalence','alias-equivalence','null-length-returns-null','trailing-zero-byte-selected','padding-affects-tail']]
unit='clm.F-str-substring.unit-model'; syn='clm.F-str-substring.syntax-equivalence'; alias='clm.F-str-substring.alias-equivalence'; null='clm.F-str-substring.null-length-returns-null'; trail='clm.F-str-substring.trailing-zero-byte-selected'; pad='clm.F-str-substring.padding-affects-tail'
fs_facts=[
 fs_fact('P2-F-SUBSTRING.unit-model',
   "包内选中的 unit-model 步骤显示：在 BINARY(5)、VARBINARY(5)、utf8mb4 VARCHAR(5) 上，SUBSTRING 的起点/长度按列类型单位计算。同输入 'A中'、起点 -1、长度 1 的 HEX 为 BINARY 00（补零）、VARBINARY AD（末字节）、VARCHAR E4B8AD（末字符）；同列 OCTET_LENGTH/CHAR_LENGTH 分别 5/5、4/4、4/2。原深度 claim 覆盖 192 个组合/576 个证据步骤；包内只有选中步骤，未复制的组合不在包内作已证实断言。",
   {'columns':'BINARY(5), VARBINARY(5), VARCHAR(5) utf8mb4','input':"'A中' (deep grid); selected unit-model steps",'original':'claims/8022/F-str-substring.json#clm.F-str-substring.unit-model'},
   [cref(unit)], [unit]),
 fs_fact('P2-F-SUBSTRING.syntax-equivalence',
   "包内选中的 8 个 syntax-equivalence 步骤（BINARY(5)/VARCHAR(5) 的起点 -6、-1、0、-2 用例 × 逗号/FROM 两种写法）中，逗号与 FROM…FOR 形态的预期/实测 HEX 相同。原 claim 覆盖 384 个证据步骤，包内只保留选中步骤。",
   {'syntax':'comma vs FROM/FOR','selected':'8 of 384 source steps'},[cref(syn)],[syn]),
 fs_fact('P2-F-SUBSTRING.alias-equivalence',
   "包内选中的 8 个别名步骤（VARBINARY(5)/utf8mb4 VARCHAR(5) 的 SUBSTR/MID，起点 -1、长度省略、逗号与 FROM 语法）与 4 个同参数 SUBSTRING 基准步骤（grid-varbinary-5.0081.s03/s04、grid-varchar-5-utf8mb4.0145.s03/s04）的 HEX 一致；原 claim 的 48 例/144 步未全部打包，BINARY、起点 1、长度 1 等未选别名不在包内作已证实断言。",
   {'columns':'VARBINARY(5), VARCHAR(5) utf8mb4','aliases':'SUBSTR/MID','start':-1,'length':'omitted','syntax':'comma / FROM','package_subset':'8 alias steps + 4 same-parameter SUBSTRING baselines','original':'48 examples / 144 steps','baseline_note':'grid baseline cases 0081/0145 pack s03/s04 under a case-level syntax factor comma; the FROM baseline is identified by its actual SQL (s04), not that factor.'},
   [cref(alias), cref(unit, step_ids(unit,['cas.F-str-substring.grid-varbinary-5.0081.s03','cas.F-str-substring.grid-varbinary-5.0081.s04','cas.F-str-substring.grid-varchar-5-utf8mb4.0145.s03','cas.F-str-substring.grid-varchar-5-utf8mb4.0145.s04']))],
   [alias,unit],
   comparisons=[
     {'alias_step':'cas.F-str-substring.alias-substr-varbinary-5.0201.s03','baseline_step':'cas.F-str-substring.grid-varbinary-5.0081.s03'},
     {'alias_step':'cas.F-str-substring.alias-substr-varbinary-5.0202.s03','baseline_step':'cas.F-str-substring.grid-varbinary-5.0081.s04'},
     {'alias_step':'cas.F-str-substring.alias-substr-varchar-5-utf8mb4.0209.s03','baseline_step':'cas.F-str-substring.grid-varchar-5-utf8mb4.0145.s03'},
     {'alias_step':'cas.F-str-substring.alias-substr-varchar-5-utf8mb4.0210.s03','baseline_step':'cas.F-str-substring.grid-varchar-5-utf8mb4.0145.s04'},
     {'alias_step':'cas.F-str-substring.alias-mid-varbinary-5.0225.s03','baseline_step':'cas.F-str-substring.grid-varbinary-5.0081.s03'},
     {'alias_step':'cas.F-str-substring.alias-mid-varbinary-5.0226.s03','baseline_step':'cas.F-str-substring.grid-varbinary-5.0081.s04'},
     {'alias_step':'cas.F-str-substring.alias-mid-varchar-5-utf8mb4.0233.s03','baseline_step':'cas.F-str-substring.grid-varchar-5-utf8mb4.0145.s03'},
     {'alias_step':'cas.F-str-substring.alias-mid-varchar-5-utf8mb4.0234.s03','baseline_step':'cas.F-str-substring.grid-varchar-5-utf8mb4.0145.s04'},
   ]),
 fs_fact('P2-F-SUBSTRING.null-length-returns-null',
   "包内选中的 4 个 null-length 步骤（BINARY(5)/VARCHAR(5)，起点 -1，逗号与 FROM 语法）显示：长度参数显式写成 NULL 时结果为 SQL NULL。原 claim 的 27 个步骤还覆盖起点 1、N 与 VARBINARY(5)，未完整打包；列值非 NULL 的 s05 步骤也不在包内。",
   {'columns':'BINARY(5), VARCHAR(5) utf8mb4','start':-1,'length':'explicit NULL','syntax':'comma / FROM','original':'27 source steps'},
   [cref(null)],[null]),
 fs_fact('P2-F-SUBSTRING.trailing-zero-byte-selected',
   "包内选中的 6 个 trailing-zero 步骤（BINARY(5)/VARBINARY(5)/VARCHAR(5)，输入 _utf8mb4 X'4100'，起点 -1、长度 1，逗号与 FROM 语法）均返回 HEX 00。原 claim 的 18 个步骤还含 s05 长度/非 NULL 与起点 2 的用例，未打包。",
   {'columns':'BINARY(5), VARBINARY(5), VARCHAR(5) utf8mb4','input':"_utf8mb4 X'4100'",'start':-1,'length':1,'syntax':'comma / FROM','original':'18 source steps'},
   [cref(trail)],[trail]),
 fs_fact('P2-F-SUBSTRING.padding-affects-tail',
   "包内选中的 4 个步骤（BINARY(5)/VARBINARY(5)，起点 -1、长度 1，逗号与 FROM 语法，输入 'A中'）显示：BINARY(5) 因补 0x00 返回 00，VARBINARY(5) 返回 AD（末字节）。原 claim 的 8 个步骤含反向语法副本，未全部打包。",
   {'columns':'BINARY(5), VARBINARY(5)','start':-1,'length':1,'input':"'A中'",'original':'8 source steps'},
   [cref(pad)],[pad]),
 fs_fact('P2-F-SUBSTRING.start-zero-negative',
   "包内选中的逗号语法步骤显示：起点 0 返回空串；起点 -6 越界返回空串；起点 -1 从末单元起（长度 1）；起点 1 从开头起；起点 5 返回 BINARY(5) 的末尾单元；VARCHAR(5) 起点 -2 取末两字符。FROM 语法见 syntax-equivalence 事实；其他起点/长度组合不在包内作已证实断言。",
   {'columns':'BINARY(5), VARCHAR(5) utf8mb4','syntax':'comma only in this fact','steps':'0001(-6),0021(-1,1),0025(0),0033(1),0041(5),0137(-2)'},
   [cref(unit, step_ids(unit,[
      'cas.F-str-substring.grid-binary-5.0001.s03','cas.F-str-substring.grid-binary-5.0021.s03',
      'cas.F-str-substring.grid-binary-5.0025.s03','cas.F-str-substring.grid-binary-5.0033.s03',
      'cas.F-str-substring.grid-binary-5.0041.s03','cas.F-str-substring.grid-varchar-5-utf8mb4.0137.s03']))],
   [unit],
   gaps='FROM syntax is evidenced in P2-F-SUBSTRING.syntax-equivalence; other starts/lengths are outside package selection.'),
 fs_fact('P2-F-SUBSTRING.omitted-length-vs-null',
   "在同一 BINARY(5) 列、同一输入 'A中'、同一起点 -1、同一逗号语法下，省略长度写法 SELECT HEX(SUBSTRING(b, -1)) 返回 HEX '00'；显式长度 NULL 写法 SELECT HEX(SUBSTRING(b, -1, NULL)) 返回 SQL NULL。省略长度与显式 NULL 是两个不同条件，不能共用同一个预期。",
   {'column':'BINARY(5)','input':"'A中'",'start':-1,'syntax':'comma','first':'length omitted','second':'explicit length NULL'},
   [cref(unit,['cas.F-str-substring.grid-binary-5.0017.s03']),
    cref(null,['cas.F-str-substring.ext-null-length-binary-5.2112.s03'])],
   [unit,null],
   gaps='Only the two listed steps are direct package evidence; 0021 is retained only where an explicit length 1 is needed.')
]
fs_record={
 'schema':'p2-a02-record/1','id':'P2-F-SUBSTRING','kind':'function','name':'SUBSTRING',
 'aliases':['SUBSTR','MID','F-SUBSTRING']+fsub_claims,'category':'函数',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':manual(),
 'syntax':'SUBSTRING(str,pos[,len]) | SUBSTRING(str FROM pos [FOR len]); aliases SUBSTR, MID',
 'objects':['BINARY(5)','VARBINARY(5)','VARCHAR(5) CHARACTER SET utf8mb4'],
 'inputs':["X'4100'","X'410042'","X'4120'","'A中'",'NULL'],
 'task_ids':['F-SUBSTRING'],'related_task_ids':['X01','T-BINARY','T-VARBINARY','T-VARCHAR'],
 'factor_ids':[],'factor_type_scope':[],'r6_entry_ids':[],'r6_branch_ids':[],
 'deep_claim_ids':fsub_claims,'deep_factor_ids':deep_factors(fsub_claims),
 'deep_claim_packages':[FSUB],
 'related_deep_claim_ids':[],'related_deep_factor_ids':[],
 'original_claims':[{'claim_id':c,'original_project_path':claims[c]['original_project_path'],'source_evidence_count':claims[c]['source_evidence_count'],'selected_evidence_count':len(claims[c]['steps']),'source_statement':claims[c]['statement'],'selected_steps':claim_steps(c)} for c in fsub_claims],
 'coverage':{'original_unit_model_combinations':192,'original_unit_model_steps':576,'packaged_unit_model_steps':len(claim_steps(unit)),'original_syntax_steps':384,'packaged_syntax_steps':len(claim_steps(syn)),'original_alias_examples':48,'original_alias_steps':144,'packaged_alias_steps':len(claim_steps(alias)),'packaged_alias_baseline_steps':4,'original_null_steps':27,'packaged_null_steps':len(claim_steps(null)),'original_trailing_steps':18,'packaged_trailing_steps':len(claim_steps(trail)),'original_padding_steps':8,'packaged_padding_steps':len(claim_steps(pad))},
 'summary':'SUBSTRING 的包内选中证据覆盖：三类型单位、逗号/FROM/FOR、SUBSTR/MID 别名及同参基准、显式 NULL、尾零、padding、起点 0/负/越界。原深库的 192 组合、48 别名例与全部 NULL/起点步骤未完整复制；包内只对选中步骤作断言。',
 'facts':fs_facts,
 'gaps':['包内 unit-model 是 576 步中的选中子集（原 claim 192 组合），未复制全部 192 组合。','别名原 claim 有 48 例/144 步；包内只含 8 个别名步骤及其 4 个同参 SUBSTRING 基准，BINARY 别名、起点 1、长度 1 等未选别名不在包内作已证实断言。','显式 NULL 原 claim 27 步，包内 4 步；其他起点/类型（含 VARBINARY）未打包。','未验证其他字符集/排序规则、生成列/索引中的 SUBSTRING；SUBSTRING_INDEX 不属于本卡范围。'],
 'links':{'scenarios':['P2-X01'],'types':['P2-T-BINARY','P2-T-VARBINARY','P2-T-VARCHAR']},
 'sources':{'claims':fsub_claims,'claim_file':'phase2/claims/selected-deep-claims.json','raw_cases':'phase2/deep/raw-cases.jsonl'}}
records.append(fs_record)

# F-LENGTH
records.append({
 'schema':'p2-a02-record/1','id':'P2-F-LENGTH','kind':'function','name':'LENGTH','aliases':['LENGTH','F-LENGTH'],'category':'函数',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':manual(),'syntax':'LENGTH(str) — 返回字符串的字节长度',
 'objects':['BINARY(4)','VARBINARY(4)','VARCHAR(4)'],'inputs':["''",'NULL',"'A'","'中'","'😀'","X'4100'"],
 'task_ids':['F-LENGTH'],'related_task_ids':['X01','T-BINARY','T-VARBINARY','T-VARCHAR'],
 'factor_ids':[],'factor_type_scope':[],'r6_entry_ids':[],'r6_branch_ids':[],
 'deep_claim_ids':[],'deep_factor_ids':[],'deep_claim_packages':[],
 'related_deep_claim_ids':[],'related_deep_factor_ids':[],
 'summary':'LENGTH 对空串、NULL、ASCII、多字节 utf8mb4（含非 BMP 😀）、字节字面量和 BINARY/VARBINARY/VARCHAR 列返回字节数；两次独立 8.0.22 运行一致。',
 'facts':[
   fact('P2-F-LENGTH.scalar','LENGTH(\'\')=0，LENGTH(NULL)=NULL，LENGTH(\'A\')=1，LENGTH(\'中\')=3，LENGTH(\'😀\')=4，LENGTH(X\'4100\')=2。',{'session':'utf8mb4','sql_mode':'实例默认'},'behavior',p2_ref('p2-f-length',['scalar']), '非 BMP 😀 的 LENGTH 为 4（UTF8MB4 字节数），已测一个非 BMP 字符。'),
   fact('P2-F-LENGTH.table','同一 X\'4100\' 写入 BINARY(4) 存 4 字节、VARBINARY(4) 存 2 字节、VARCHAR(4) 存 2 字节；LENGTH 分别为 4、2、2。',{'table':'InnoDB','columns':'BINARY(4), VARBINARY(4), VARCHAR(4) utf8mb4'},'behavior',p2_ref('p2-f-length',['read'])),
   fact('P2-F-LENGTH.cross','LENGTH(\'中\')=3 与 OCTET_LENGTH(\'中\')=3 一致，而 CHAR_LENGTH(\'中\')=1；LENGTH(X\'4100\')=2。',{'session':'utf8mb4'},'behavior',p2_ref('p2-f-length',['cross']))],
 'gaps':['未覆盖 utf8mb4 以外字符集、数字/日期隐式转换、长文本/大对象以及函数出现在生成列或索引中的情况。','仅测一个非 BMP 字符 😀（LENGTH=4）；其他非 BMP、组合字符与更宽字符未测。'],
 'links':{'scenarios':['P2-X01'],'types':['P2-T-BINARY','P2-T-VARBINARY','P2-T-VARCHAR']},
 'sources':{'runs':['phase2/evidence/runs/p2-f-length-a.json','phase2/evidence/runs/p2-f-length-b.json'],'spec':'phase2/evidence/specs/p2-f-length.json'}})
# F-CHAR_LENGTH
records.append({
 'schema':'p2-a02-record/1','id':'P2-F-CHAR_LENGTH','kind':'function','name':'CHAR_LENGTH','aliases':['CHAR_LENGTH','CHARACTER_LENGTH','F-CHAR_LENGTH'],'category':'函数',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':manual(),'syntax':'CHAR_LENGTH(str) — 返回字符串的字符数（CHARACTER_LENGTH 为同义函数）',
 'objects':['BINARY(4)','VARBINARY(4)','VARCHAR(4)'],'inputs':["''",'NULL',"'A'","'中'","'😀'","X'4100'"],
 'task_ids':['F-CHAR_LENGTH'],'related_task_ids':['X01','T-BINARY','T-VARBINARY','T-VARCHAR'],
 'factor_ids':[],'factor_type_scope':[],'r6_entry_ids':[],'r6_branch_ids':[],
 'deep_claim_ids':[],'deep_factor_ids':[],'deep_claim_packages':[],
 'related_deep_claim_ids':[],'related_deep_factor_ids':[],
 'alias_scope':'CHARACTER_LENGTH 是文档同义函数且作为查询别名；本轮 P2 两次运行只执行了 CHAR_LENGTH，包内没有 CHARACTER_LENGTH 的直接 SQL 步骤；不同名入口不作额外实测承诺。',
 'summary':'CHAR_LENGTH 对空串、NULL、ASCII、utf8mb4 多字节（含一个非 BMP 字符 😀）、字节字面量和 BINARY/VARBINARY/VARCHAR 列返回字符数；两次独立 8.0.22 运行一致。',
 'facts':[
   fact('P2-F-CHAR_LENGTH.scalar','CHAR_LENGTH(\'\')=0，CHAR_LENGTH(NULL)=NULL，CHAR_LENGTH(\'A\')=1，CHAR_LENGTH(\'中\')=1，CHAR_LENGTH(\'😀\')=1，CHAR_LENGTH(X\'4100\')=2。',{'session':'utf8mb4'},'behavior',p2_ref('p2-f-char-length',['scalar']), '已测一个非 BMP 字符 😀（CHAR_LENGTH=1）；未测其他非 BMP/组合字符。'),
   fact('P2-F-CHAR_LENGTH.table','同一 X\'4100\' 写入 BINARY(4)/VARBINARY(4)/VARCHAR(4) 后 CHAR_LENGTH 分别为 4、2、2；LENGTH 分别为 4、2、2。',{'table':'InnoDB','columns':'BINARY(4), VARBINARY(4), VARCHAR(4) utf8mb4'},'behavior',p2_ref('p2-f-char-length',['read'])),
   fact('P2-F-CHAR_LENGTH.cross','CHAR_LENGTH(\'中\')=1 与 LENGTH(\'中\')=3；CHAR_LENGTH(X\'4100\')=2 与 LENGTH(X\'4100\')=2；CHAR_LENGTH(s)=2、LENGTH(s)=2。',{'session':'utf8mb4'},'behavior',p2_ref('p2-f-char-length',['cross']))],
 'gaps':['已测一个非 BMP 字符 😀（CHAR_LENGTH=1）；未覆盖其他非 BMP、组合字符、其他字符集、字符集转换、函数出现在生成列或索引中的情况。','CHARACTER_LENGTH 同义入口未直接执行 SQL；见 alias_scope。'],
 'links':{'scenarios':['P2-X01'],'types':['P2-T-BINARY','P2-T-VARBINARY','P2-T-VARCHAR']},
 'sources':{'runs':['phase2/evidence/runs/p2-f-char-length-a.json','phase2/evidence/runs/p2-f-char-length-b.json'],'spec':'phase2/evidence/specs/p2-f-char-length.json'}})

# X01
unit_mb=['cas.F-str-substring.grid-binary-5.0021.s03','cas.F-str-substring.grid-binary-5.0021.s05',
         'cas.F-str-substring.grid-varbinary-5.0085.s03','cas.F-str-substring.grid-varbinary-5.0085.s05',
         'cas.F-str-substring.grid-varchar-5-utf8mb4.0149.s03','cas.F-str-substring.grid-varchar-5-utf8mb4.0149.s05']
x01_facts=[
 fact('P2-X01.tail-zero',"X'4100' 存入 BINARY(5) 为 4100000000（右补 padding），VARBINARY(5) 为 4100，VARCHAR(5) 为字符 A+NUL；三列 SUBSTRING(...,-1,1) 的 HEX 都为 00。",{'table':'InnoDB','columns':'BINARY(5), VARBINARY(5), VARCHAR(5) utf8mb4','input':"X'4100'"},'behavior',p2_ref('p2-x01',['read'])+[cref(trail)]),
 fact('P2-X01.internal-zero',"X'410042' 存入三列为 BINARY 4100420000、VARBINARY 410042、VARCHAR 410042；最后一单位分别为 00（BINARY padding）、42（VARBINARY/VARCHAR）。",{'input':"X'410042'"},'behavior',p2_ref('p2-x01',['read'])),
 fact('P2-X01.trailing-space',"X'4120' 存入三列为 BINARY 4120000000、VARBINARY/VARCHAR 4120；末尾分别为 00、20、20。",{'input':"X'4120'"},'behavior',p2_ref('p2-x01',['read'])),
 fact('P2-X01.empty',"空串存入 BINARY(5) 为 0000000000 且末单位 00；VARBINARY/VARCHAR 为空串（长度 0），末单位空串、HEX 为空。",{'input':"X''"},'behavior',p2_ref('p2-x01',['read'])),
 fact('P2-X01.null','NULL 在三列都保留 NULL：HEX/LENGTH/CHAR_LENGTH/SUBSTRING 结果均为 NULL，IS NULL=1。',{'input':'NULL'},'behavior',p2_ref('p2-x01',['read'])),
 fact('P2-X01.type-and-unit','同一输入在三列的存值和单位不同：BINARY(5) 按字节补齐到 5 字节；VARBINARY(5) 不补齐；VARCHAR(5) 按 utf8mb4 字符计。BINARY(5) 的完整 HEX 含 padding，不能仅凭完整 HEX 判断尾零来自输入还是补齐；必须保留原始输入并与 VARBINARY/VARCHAR、长度一起看。',{'columns':'BINARY(5), VARBINARY(5), VARCHAR(5) utf8mb4'},'behavior',p2_ref('p2-x01',['read'])+[cref(pad)],'BINARY 的末单位 00 来自补零；固定长度 HEX 本身不能普遍区分输入尾零和补零。'),
 fact('P2-X01.multibyte-unit',"同一输入 'A中'、同一 SUBSTRING(b,-1,1) 下，BINARY(5) 返回 00（补零字节）、VARBINARY(5) 返回 AD（末字节）、VARCHAR(5) 返回 E4B8AD（末字符）；同列 OCTET_LENGTH/CHAR_LENGTH 分别为 5/5、4/4、4/2。该对照来自深库 unit-model 选中步骤；X01 的五个新输入本身未包含多字节文本，因此单列这五个输入不足以证明字符/字节单位差异。",{'input':"'A中'",'start':-1,'length':1,'source':'deep unit-model selected steps'},'behavior',[cref(unit,unit_mb)],'深库选中步骤；未复制 unit-model 的 192 组合其余部分。')]
records.append({
 'schema':'p2-a02-record/1','id':'P2-X01','kind':'scenario','name':'尾零截取','aliases':['X01','尾随零','尾零截取','尾零','trailing-zero'],'category':'场景',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':manual(),
 'syntax':'BINARY(5)/VARBINARY(5)/VARCHAR(5) + SUBSTRING(str,-1,1)',
 'objects':['BINARY(5)','VARBINARY(5)','VARCHAR(5)'],'inputs':["X'4100'","X'410042'","X'4120'","X''",'NULL',"'A中' (deep unit-model)"],
 'task_ids':['X01'],'related_task_ids':['F-SUBSTRING','F-LENGTH','F-CHAR_LENGTH','T-BINARY','T-VARBINARY','T-VARCHAR'],
 'factor_ids':[],'factor_type_scope':[],'r6_entry_ids':[],'r6_branch_ids':[],
 'deep_claim_ids':[unit,trail,pad],'deep_factor_ids':deep_factors([unit,trail,pad]),'deep_claim_packages':[FSUB],
 'related_deep_claim_ids':[],'related_deep_factor_ids':[],
 'summary':'同一输入 X\'4100\' 及内部零、尾空格、空串、NULL 在 BINARY/VARBINARY/VARCHAR 的存值、长度、NULL 标志和 SUBSTRING 末单位；另用深库同输入 A中 的选中步骤补字符/字节单位对照（BINARY 00/VARBINARY AD/VARCHAR E4B8AD）。',
 'facts':x01_facts,
 'gaps':['未覆盖其他宽度、字符集和生成列/索引中的截取。','BINARY(5) 的完整 HEX 含 padding，不能普遍区分输入尾零与补零；必须保留原始输入/长度，记录已给出原始输入。','X01 的五个新输入是 ASCII/NUL；字符与字节单位差异由深库 unit-model 的 A中 选中步骤补充证明。','深库 unit-model 只取选中步骤，未复制 192 组合。'],
 'links':{'functions':['P2-F-SUBSTRING','P2-F-LENGTH','P2-F-CHAR_LENGTH'],'types':['P2-T-BINARY','P2-T-VARBINARY','P2-T-VARCHAR']},
 'sources':{'runs':['phase2/evidence/runs/p2-x01-a.json','phase2/evidence/runs/p2-x01-b.json'],'spec':'phase2/evidence/specs/p2-x01.json','claims':[unit,trail,pad]}})

# X02
x02_facts=[
 fact('P2-X02.binary-unique',"BINARY(3) UNIQUE：id=1 写 X'61' 成功并读回 610000；id=2 写 X'6100' 报 1062，行集仍为 id=1；id=3 写 X'6120' 成功读回 612000；id=4 重复 X'61' 报 1062，行集保持 id=1,3。",{'column':'BINARY(3) UNIQUE','table':'InnoDB','tracking':'id INT PRIMARY KEY'},'behavior',p2_ref('p2-x02',['bu.ins1','bu.read1','bu.ins2','bu.read2','bu.ins3','bu.read3','bu.ins4','bu.read4']),'直接依据是 X02 两次独立 8.0.22 运行；深库 BINARY(4) 的 41/4100 宽 4 对照仅列在 related_comparisons。'),
 fact('P2-X02.varbinary-unique',"VARBINARY(3) UNIQUE：X'61'、X'6100'、X'6120' 三行均成功，HEX 分别为 61、6100、6120、长度 1/2/2；重复写 X'61' 报 1062，行集保持三行。",{'column':'VARBINARY(3) UNIQUE','table':'InnoDB','tracking':'id INT PRIMARY KEY'},'behavior',p2_ref('p2-x02',['vu.ins1','vu.read1','vu.ins2','vu.read2','vu.ins3','vu.read3','vu.ins4','vu.read4']),'直接依据是 X02 两次独立 8.0.22 运行；深库 VARBINARY(4) 的 41/4100 宽 4 对照仅列在 related_comparisons；R6 V09a/V09b 支持三值与重复键但不能证明显式 id 的逐次行集。'),
 fact('P2-X02.binary-ordinary',"BINARY(3) 普通 KEY：四次写入全部成功；读回 id=1..4 对应 HEX 610000、610000、612000、610000（X'61' 与 X'6100' 被补齐为同值，普通索引不阻止重复）。",{'column':'BINARY(3) KEY','table':'InnoDB'},'behavior',p2_ref('p2-x02',['bp.ins1','bp.read1','bp.ins2','bp.read2','bp.ins3','bp.read3','bp.ins4','bp.read4'])),
 fact('P2-X02.varbinary-ordinary',"VARBINARY(3) 普通 KEY：四次写入全部成功；读回 id=1..4 对应 HEX 61、6100、6120、61。",{'column':'VARBINARY(3) KEY','table':'InnoDB'},'behavior',p2_ref('p2-x02',['vp.ins1','vp.read1','vp.ins2','vp.read2','vp.ins3','vp.read3','vp.ins4','vp.read4'])),
 fact('P2-X02.index-metadata','information_schema.STATISTICS 中 bp/vp 的二级索引 NON_UNIQUE=1；bu/vu 的 uq NON_UNIQUE=0；四表均有 PRIMARY(id)。',{'tables':'bu, vu, bp, vp'},'behavior',p2_ref('p2-x02',['indexes']))]
x02={
 'schema':'p2-a02-record/1','id':'P2-X02','kind':'scenario','name':'唯一索引与尾部字节','aliases':['X02','唯一索引','尾随字节','unique-index'],'category':'场景',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':[{'url':'https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html','section':'13.3.3 BINARY and VARBINARY Types','version':'8.0.22'},
           {'url':'https://dev.mysql.com/doc/refman/8.0/en/create-index.html','section':'13.1.13 CREATE INDEX Statement','version':'8.0.22'},
           {'url':'https://dev.mysql.com/doc/refman/8.0/en/create-table.html','section':'13.1.20 CREATE TABLE Statement','version':'8.0.22'}],
 'syntax':"BINARY(3)/VARBINARY(3) with UNIQUE KEY or KEY; explicit id PK; inserts X'61', X'6100', X'6120', duplicate X'61'",
 'objects':['BINARY(3)','VARBINARY(3)'],'inputs':["X'61'","X'6100'","X'6120'","X'61' (duplicate)"],
 'task_ids':['X02'],'related_task_ids':['T-BINARY','T-VARBINARY'],
 'factor_ids':['V09a','V09b'],'factor_type_scope':['BINARY','VARBINARY'],
 'r6_entry_ids':['13-BINARY','13-VARBINARY'],'r6_branch_ids':['13-VARBINARY#B4'],
 'deep_claim_ids':[],'deep_factor_ids':[],
 'related_deep_claim_ids':['clm.T-type-binary.deep-unique-padding-collision','clm.T-type-varbinary.deep-unique-distinct-length-accepted'],
 'related_deep_factor_ids':deep_factors(['clm.T-type-binary.deep-unique-padding-collision','clm.T-type-varbinary.deep-unique-distinct-length-accepted']),
 'deep_claim_packages':['T-type-binary','T-type-varbinary'],
 'summary':"定长 BINARY(3) 的补齐使 X'61' 与 X'6100' 在唯一索引冲突；变长 VARBINARY(3) 三者不同可并存、重复 61 才报 1062；普通索引允许重复。X02 直接依据是两次独立 8.0.22 运行（宽度 3、61/6100/6120、重复 61）。",
 'facts':x02_facts,
 'related_comparisons':[
   {'kind':'r6_branch','id':'13-VARBINARY#B4','condition':'VARBINARY(3) unique accepts HEX 61,6100,6120; duplicate 61 -> 1062','role':'related cross-check; supports three values and duplicate key but does not prove explicit id row sets'},
   {'kind':'deep_claim','id':'clm.T-type-binary.deep-unique-padding-collision','condition':"BINARY(4) unique 'A'/X'4100' (width 4)",'role':'related width-4 comparison only; not direct evidence for X02 BINARY(3) 61/6100/6120'},
   {'kind':'deep_claim','id':'clm.T-type-varbinary.deep-unique-distinct-length-accepted','condition':"VARBINARY(4) unique 'A'/X'4100' (width 4)",'role':'related width-4 comparison only; not direct evidence for X02 VARBINARY(3) 61/6100/6120'},
   {'kind':'r6_factor','id':'V09a/V09b','condition':"VARBINARY(3) unique 'a','a\\0','a ' accepted and duplicate 'a' -> 1062",'role':'related cross-check; not explicit id row sets'}],
 'gaps':['未测 NULL 在唯一索引中的多重性、前缀唯一索引、多列索引、其他宽度和并发写入。','X02 直接证据只用两次独立运行；宽度 4 的深度步骤只作相关对照，不能证明宽度 3。','R6 V09a/V09b 支持三值与重复键，但本卡不把它们当作显式 id 逐次行集的证据。'],
 'links':{'types':['P2-T-BINARY','P2-T-VARBINARY'],'r6_entries':['13-BINARY','13-VARBINARY'],'r6_branches':['13-VARBINARY#B4'],'r6_factors':['V09a','V09b']},
 'sources':{'runs':['phase2/evidence/runs/p2-x02-a.json','phase2/evidence/runs/p2-x02-b.json'],'spec':'phase2/evidence/specs/p2-x02.json','related_claims':['clm.T-type-binary.deep-unique-padding-collision','clm.T-type-varbinary.deep-unique-distinct-length-accepted']}}
records.append(x02)

# Types
tb_behavior=['clm.T-type-binary.declaration-forms','clm.T-type-binary.deep-input-empty','clm.T-type-binary.deep-input-embedded-zero-real','clm.T-type-binary.deep-input-space','clm.T-type-binary.deep-input-trailing-zero-three','clm.T-type-binary.deep-gen-metadata-column-type-extra','clm.T-type-binary.deep-unique-padding-collision']
tb_facts=[
 fact('P2-T-BINARY.declaration',claims['clm.T-type-binary.declaration-forms']['statement'],claims['clm.T-type-binary.declaration-forms']['conditions'],'behavior',[cref('clm.T-type-binary.declaration-forms')]),
 fact('P2-T-BINARY.empty',claims['clm.T-type-binary.deep-input-empty']['statement'],claims['clm.T-type-binary.deep-input-empty']['conditions'],'behavior',[cref('clm.T-type-binary.deep-input-empty')]),
 fact('P2-T-BINARY.embedded-zero',claims['clm.T-type-binary.deep-input-embedded-zero-real']['statement'],claims['clm.T-type-binary.deep-input-embedded-zero-real']['conditions'],'behavior',[cref('clm.T-type-binary.deep-input-embedded-zero-real')]),
 fact('P2-T-BINARY.space-trailing-zero',claims['clm.T-type-binary.deep-input-space']['statement']+' '+claims['clm.T-type-binary.deep-input-trailing-zero-three']['statement'],{'input':'空格与尾零'},'behavior',[cref('clm.T-type-binary.deep-input-space'),cref('clm.T-type-binary.deep-input-trailing-zero-three')]),
 fact('P2-T-BINARY.gen-metadata',claims['clm.T-type-binary.deep-gen-metadata-column-type-extra']['statement'],claims['clm.T-type-binary.deep-gen-metadata-column-type-extra']['conditions'],'behavior',[cref('clm.T-type-binary.deep-gen-metadata-column-type-extra')]),
 fact('P2-T-BINARY.unique-padding',claims['clm.T-type-binary.deep-unique-padding-collision']['statement'],claims['clm.T-type-binary.deep-unique-padding-collision']['conditions'],'behavior',[cref('clm.T-type-binary.deep-unique-padding-collision')])]
tb_links={'scenarios':['P2-X01','P2-X02'],'r6_entries':['13-BINARY'],
          'r6_branches':['13-BINARY#B1','13-BINARY#B2','13-BINARY#B4','13-BINARY#B8','13-BINARY#B9','13-BINARY#B10'],
          'r6_factors':['B01','B03a','B03b','B07','B08','B09a','B09b','B11','B15','B16a','B16b']}
records.append({
 'schema':'p2-a02-record/1','id':'P2-T-BINARY','kind':'type','name':'T-BINARY','aliases':['T-BINARY']+tb_behavior,'category':'类型',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':{'url':'https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html','section':'13.3.3 BINARY and VARBINARY Types','version':'8.0.22'},
 'syntax':'BINARY[(M)]; fixed-length, right-pads 0x00 to M bytes; M max 255.',
 'objects':['BINARY','BINARY(0)','BINARY(4)','BINARY(255)','BINARY(256)'],'inputs':['NULL',"''","'A'","'abc'","' '","X'4100'","X'410042'","X'414200'"],
 'task_ids':['T-BINARY'],'related_task_ids':['X01','X02'],
 'factor_ids':['B01','B03a','B03b','B07','B08','B09a','B09b','B11','B15','B16a','B16b'],
 'factor_type_scope':['BINARY'],'r6_entry_ids':['13-BINARY'],'r6_branch_ids':['13-BINARY#B1','13-BINARY#B2','13-BINARY#B4','13-BINARY#B8','13-BINARY#B9','13-BINARY#B10'],
 'deep_claim_ids':tb_behavior,'deep_factor_ids':deep_factors(tb_behavior),'deep_claim_packages':['T-type-binary'],
 'related_deep_claim_ids':[],'related_deep_factor_ids':[],
 'summary':'BINARY 的声明/宽度边界、空串、内嵌零、尾零、空格、生成列元数据和唯一索引补齐冲突；深度库里只复制本卡使用的 7 个 behavior claim（32 步）。BINARY(4) 唯一补齐冲突与 R6 #B4 的 BINARY(3) observed 案例宽度/输入不同，不能混作同条件。',
 'facts':tb_facts,
 'gaps':['深度库 150 个 BINARY claim 未全部复制；本卡选取声明、输入、生成列和唯一索引。','未覆盖所有长度、字符集、触发器、事务和分区组合。','R6 #B4 是 BINARY(3) observed 比较/唯一键分支；深度唯一补齐对照是 BINARY(4) 的 A/X\'4100\'，两者宽度和输入不同。'],
 'r6_comparison':{
   'note':'按实际宽度、输入、模式、动作和判据比较；只有明确相同的条件才标为 same，其余为 related/similar。',
   'rows':[
     {'branch_id':'13-BINARY#B1','citation':'behavior','width':'BINARY(4)','inputs':"X'41','a ','a\\0',X'41424344',NULL",'actions':'write/read HEX/length and compare','criterion':'R1 behavior criteria (explicit HEX/length/compare)','relation':'similar width/type family; input set and criteria differ from deep declaration/unique claims; not direct evidence'},
     {'branch_id':'13-BINARY#B2','citation':'observed','width':'BINARY(0)/BINARY(255)/BINARY(256)','inputs':'DDL widths','actions':'CREATE TABLE','criterion':'observed only','relation':'related boundary widths; overlaps deep 0/255/256 but observed, so not a behavior criterion'},
     {'branch_id':'13-BINARY#B4','citation':'observed','width':'BINARY(3)','inputs':'comparison/sort/unique-key cases','actions':'compare/sort/unique key','criterion':'observed only','relation':'actual unique-key branch, but BINARY(3) observed and inputs differ from deep BINARY(4) A/X\'4100\' and X02 BINARY(3) 61/6100/6120; cannot prove them directly'},
     {'branch_id':'13-BINARY#B8','citation':'behavior','width':'BINARY(4)','inputs':"X''",'actions':'empty write/readback','criterion':'R4 explicit rows','relation':'same width/input/action class as deep empty claim; both behavior, used as cross-check only'},
     {'branch_id':'13-BINARY#B9','citation':'behavior','width':'BINARY(4)','inputs':'prefix index KEY(a(2))','actions':'index DDL/readback','criterion':'R4 explicit rows','relation':'related object (prefix index), not the unique key in #B4 and not direct evidence for deep unique padding claim'},
     {'branch_id':'13-BINARY#B10','citation':'behavior','width':'BINARY(4)','inputs':'VIRTUAL/STORED generated columns','actions':'generated column DDL/readback/meta','criterion':'R4 explicit rows','relation':'similar generated-column object; deep gen-metadata uses g BINARY(8)/h VARBINARY(8) and focuses on metadata, so not same target facts'}],
   'agreement':'R6 #B8 empty BINARY(4) is the closest same-class check; #B1 is similar width-4 behavior but different inputs; #B4 is the actual unique-key branch and is observed BINARY(3), not same as deep BINARY(4) A/X\'4100\' or X02 BINARY(3) 61/6100/6120.',
   'difference':'R6 has no behavior-width4 unique X\'61\'/X\'6100\' row-set branch; X02 supplies width-3 61/6100/6120 direct rows. Deep unique claim is width-4 A/X\'4100\' and is not the same condition as X02.'},
 'links':tb_links,
 'sources':{'claims':tb_behavior,'claim_file':'phase2/claims/selected-deep-claims.json','raw_cases':'phase2/deep/raw-cases.jsonl'}})

tv_claims=['clm.T-type-varbinary.declaration-forms','clm.T-type-varbinary.deep-compare-unpadded-values','clm.T-type-varbinary.deep-input-trailing-zero-three','clm.T-type-varbinary.deep-len-m0-empty-and-overlong','clm.T-type-varbinary.deep-unique-distinct-length-accepted','clm.T-type-varbinary.deep-gen-metadata-column-type-extra']
tv_facts=[
 fact('P2-T-VARBINARY.declaration',claims['clm.T-type-varbinary.declaration-forms']['statement'],claims['clm.T-type-varbinary.declaration-forms']['conditions'],'behavior',[cref('clm.T-type-varbinary.declaration-forms')]),
 fact('P2-T-VARBINARY.unpadded',claims['clm.T-type-varbinary.deep-compare-unpadded-values']['statement'],claims['clm.T-type-varbinary.deep-compare-unpadded-values']['conditions'],'behavior',[cref('clm.T-type-varbinary.deep-compare-unpadded-values')]),
 fact('P2-T-VARBINARY.trailing-zero',claims['clm.T-type-varbinary.deep-input-trailing-zero-three']['statement'],claims['clm.T-type-varbinary.deep-input-trailing-zero-three']['conditions'],'behavior',[cref('clm.T-type-varbinary.deep-input-trailing-zero-three')]),
 fact('P2-T-VARBINARY.width-zero-boundary',claims['clm.T-type-varbinary.deep-len-m0-empty-and-overlong']['statement'],claims['clm.T-type-varbinary.deep-len-m0-empty-and-overlong']['conditions'],'behavior',[cref('clm.T-type-varbinary.deep-len-m0-empty-and-overlong')]),
 fact('P2-T-VARBINARY.unique-distinct',claims['clm.T-type-varbinary.deep-unique-distinct-length-accepted']['statement'],claims['clm.T-type-varbinary.deep-unique-distinct-length-accepted']['conditions'],'behavior',[cref('clm.T-type-varbinary.deep-unique-distinct-length-accepted')]),
 fact('P2-T-VARBINARY.gen-metadata',claims['clm.T-type-varbinary.deep-gen-metadata-column-type-extra']['statement'],claims['clm.T-type-varbinary.deep-gen-metadata-column-type-extra']['conditions'],'behavior',[cref('clm.T-type-varbinary.deep-gen-metadata-column-type-extra')])]
tv_factor_ids=['V01a','V01b','V01c','V02','V07a','V07b','V08a','V08b','V09a','V09b','V11']
records.append({
 'schema':'p2-a02-record/1','id':'P2-T-VARBINARY','kind':'type','name':'T-VARBINARY','aliases':['T-VARBINARY']+tv_claims,'category':'类型',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':{'url':'https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html','section':'13.3.3 BINARY and VARBINARY Types','version':'8.0.22'},
 'syntax':'VARBINARY(M) requires M; exact bytes without padding; M nominal max 65535, but InnoDB row-size limits apply (R6 #B2 observed CREATE VARBINARY(65535) -> errno 1118); not a creatable max in that environment.',
 'objects':['VARBINARY','VARBINARY(0)','VARBINARY(4)','VARBINARY(255)','VARBINARY(256)','VARBINARY(65535)'],'inputs':['NULL',"''","X'4100'","X'410042'","X'414200'"],
 'task_ids':['T-VARBINARY'],'related_task_ids':['X01','X02'],
 'factor_ids':tv_factor_ids,'factor_type_scope':['VARBINARY'],'r6_entry_ids':['13-VARBINARY'],
 'r6_branch_ids':['13-VARBINARY#B1','13-VARBINARY#B2','13-VARBINARY#B4','13-VARBINARY#B7','13-VARBINARY#B8'],
 'deep_claim_ids':tv_claims,'deep_factor_ids':deep_factors(tv_claims),'deep_claim_packages':['T-type-varbinary'],
 'related_deep_claim_ids':[],'related_deep_factor_ids':[],
 'summary':'VARBINARY 声明/宽度边界、无补齐、尾零保留、VARBINARY(0) 越长拒绝、唯一索引长度区分和生成列元数据。深度唯一长度区分是 VARBINARY(4) A/X\'4100\'；R6 #B4 和 X02 是 VARBINARY(3) 61/6100/6120，二者不得混作同条件。',
 'facts':tv_facts,
 'limits':[{'kind':'M max / row-size','nominal_max':65535,'warning':'M max 65535 is the type range; it is not a guaranteed creatable limit under InnoDB row format. R6 #B2 observed CREATE TABLE v65(a VARBINARY(65535)) -> errno 1118; R6 recorded only v255 in information_schema.','r6_branch':'13-VARBINARY#B2','run':'work/evidence/A/varbinary.json','seqs':[7,36]}],
 'gaps':['未复制全部 158 个深度 claim；本卡只复制 6 个 behavior claim（29 步）。','V02 在 R6 为 observed（无显式判据），本卡保留 observed 边界并用 deep declaration claim 说明 1064，不把 V02 自动升级。','未覆盖所有长度、字符集、分区和触发器组合。','M max 65535 是类型范围，不可当作 InnoDB 可建上限；R6 #B2 实测 1118。'],
 'r6_comparison':{
   'note':'按实际宽度、输入、模式、动作和判据比较；不同宽度/输入不得声称同条件。',
   'rows':[
     {'branch_id':'13-VARBINARY#B1','citation':'behavior','width':'VARBINARY(4)','inputs':'VARBINARY(4) non-null readback','actions':'write/readback','criterion':'behavior explicit readback','relation':'similar width 4; input set differs from deep declaration/compare claims; related only'},
     {'branch_id':'13-VARBINARY#B2','citation':'observed','width':'unspecified/0/255/65535','inputs':'DDL widths; omitted M, 65535','actions':'CREATE TABLE; information_schema','criterion':'observed only; 65535 -> 1118','relation':'related boundary; deep declaration covers omitted M 1064, 0/255/256; R6 #B2 observed and 65535 rejected by row size'},
     {'branch_id':'13-VARBINARY#B4','citation':'behavior','width':'VARBINARY(3)','inputs':'61,6100,6120; duplicate 61','actions':'unique index insert/readback/duplicate','criterion':'behavior explicit rows/1062','relation':'related but different width/inputs from deep VARBINARY(4) A/X\'4100\'; X02 supplies width-3 direct runs; R6 #B4 supports 3 values + duplicate but not explicit id row sets'},
     {'branch_id':'13-VARBINARY#B7','citation':'behavior','width':'VARBINARY(10)','inputs':'full-column ordinary KEY(a)','actions':'index DDL/readback','criterion':'behavior explicit rows','relation':'related index object; deep claims do not include a full-index fact; not direct evidence'},
     {'branch_id':'13-VARBINARY#B8','citation':'behavior','width':'VARBINARY(4)','inputs':'VIRTUAL/STORED generated columns','actions':'generated column DDL/readback/meta','criterion':'behavior explicit rows','relation':'similar generated-column object; deep gen-metadata uses g BINARY(8)/h VARBINARY(8), so target facts differ'}],
   'agreement':'R6 #B1 is similar width 4; #B2 is observed boundary; #B4 is width-3 VARBINARY(3) unique (not width 4); #B7 is related index; #B8 is similar generated columns. X02 width-3 runs are the direct evidence for 61/6100/6120 and duplicate 61.',
   'difference':'Deep unique distinct-length claim is VARBINARY(4) A/X\'4100\'; it cannot prove R6 width-3 three values or duplicate 61. V02 remains observed.'},
 'links':{'scenarios':['P2-X01','P2-X02'],'r6_entries':['13-VARBINARY'],'r6_branches':['13-VARBINARY#B1','13-VARBINARY#B2','13-VARBINARY#B4','13-VARBINARY#B7','13-VARBINARY#B8'],'r6_factors':tv_factor_ids},
 'sources':{'claims':tv_claims,'claim_file':'phase2/claims/selected-deep-claims.json','raw_cases':'phase2/deep/raw-cases.jsonl'}})

vc_claims=['clm.T-type-varchar.declaration-forms','clm.T-type-varchar.trailing-space-and-overflow','clm.T-type-varchar.length-functions','clm.T-type-varchar.no-pad-comparison','clm.T-type-varchar.context-index-unique','clm.T-type-varchar.context-generated-columns']
vc_facts=[
 fact('P2-T-VARCHAR.declaration',claims['clm.T-type-varchar.declaration-forms']['statement'],claims['clm.T-type-varchar.declaration-forms']['conditions'],'behavior',[cref('clm.T-type-varchar.declaration-forms')]),
 fact('P2-T-VARCHAR.trailing-space-overflow',claims['clm.T-type-varchar.trailing-space-and-overflow']['statement'],claims['clm.T-type-varchar.trailing-space-and-overflow']['conditions'],'behavior',[cref('clm.T-type-varchar.trailing-space-and-overflow')]),
 fact('P2-T-VARCHAR.length-functions',claims['clm.T-type-varchar.length-functions']['statement'],claims['clm.T-type-varchar.length-functions']['conditions'],'behavior',[cref('clm.T-type-varchar.length-functions')]),
 fact('P2-T-VARCHAR.no-pad-comparison',claims['clm.T-type-varchar.no-pad-comparison']['statement'],claims['clm.T-type-varchar.no-pad-comparison']['conditions'],'behavior',[cref('clm.T-type-varchar.no-pad-comparison')]),
 fact('P2-T-VARCHAR.unique-index',claims['clm.T-type-varchar.context-index-unique']['statement'],claims['clm.T-type-varchar.context-index-unique']['conditions'],'behavior',[cref('clm.T-type-varchar.context-index-unique')]),
 fact('P2-T-VARCHAR.generated-columns',claims['clm.T-type-varchar.context-generated-columns']['statement'],claims['clm.T-type-varchar.context-generated-columns']['conditions'],'behavior',[cref('clm.T-type-varchar.context-generated-columns')])]
vc_branches=['13-VARCHAR#B1','13-VARCHAR#B2','13-VARCHAR#B3','13-VARCHAR#B4','13-VARCHAR#B5','13-VARCHAR#B6']
records.append({
 'schema':'p2-a02-record/1','id':'P2-T-VARCHAR','kind':'type','name':'T-VARCHAR','aliases':['T-VARCHAR']+vc_claims,'category':'类型',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':{'url':'https://dev.mysql.com/doc/refman/8.0/en/char.html','section':'13.3.2 The CHAR and VARCHAR Types','version':'8.0.22'},
 'syntax':'VARCHAR(M) requires M; trailing spaces are preserved; strict/non-strict overflow behavior differs.',
 'objects':['VARCHAR','VARCHAR(0)','VARCHAR(4)','VARCHAR(10)','VARCHAR(255)','VARCHAR(65536)'],'inputs':['NULL',"''","'A'","'A   '","'ABCDE'","'中'"],
 'task_ids':['T-VARCHAR'],'related_task_ids':['X01'],
 'factor_ids':[],'factor_type_scope':[],'r6_entry_ids':['13-VARCHAR'],'r6_branch_ids':vc_branches,
 'deep_claim_ids':vc_claims,'deep_factor_ids':deep_factors(vc_claims),'deep_claim_packages':['T-type-varchar'],
 'related_deep_claim_ids':[],'related_deep_factor_ids':[],
 'summary':'VARCHAR 声明/长度必填、尾空格保留、严格/非严格超长、字符数与字节数、排序比较、唯一索引和生成列声明边界。深度库共 21 个 claim；本卡复制 6 个 behavior claim（32 步）。R6 的 #B1/#B3 输入字面量与深度步骤不同，不能称为同条件。',
 'facts':vc_facts,
 'gaps':['未复制全部 21 个 deep claim；本卡复制 6 个 behavior claim。','未逐个验证所有字符集/排序规则下的比较与唯一性语义；本卡不把 utf8mb4 结果外推到所有规则。','R6 #B1/#B3 的输入字面量与深度库不同；对照表已按实际宽度、输入、模式、动作、判据标注相近而非相同。'],
 'r6_comparison':{
   'note':'按实际宽度、输入、模式、动作和判据比较；R6 #B1/#B3 与深度库字面量不同，不能声称同条件。',
   'rows':[
     {'branch_id':'13-VARCHAR#B1','citation':'behavior','width':'VARCHAR(4)','inputs':"'ab  ', 'abcd', '', NULL; omitted M",'actions':'declaration/readback/count','criterion':'R1 behavior explicit rows','relation':'similar topic but input literals differ from deep declaration/trailing-space (A   / ABCDE) and length-functions (中); not same condition'},
     {'branch_id':'13-VARCHAR#B2','citation':'behavior','width':'0/255/16383/16384/65535 utf8mb4','inputs':'DDL widths; VARCHAR(0) write', 'actions':'CREATE/readback','criterion':'R1 behavior explicit rows','relation':'related boundary; deep declaration uses 0/255/10 latin1/NVARCHAR/65536, so width sets and max boundary differ'},
     {'branch_id':'13-VARCHAR#B3','citation':'behavior','width':'VARCHAR(4)','inputs':"'abcde', 'abcd   '; strict and non-strict",'actions':'write/overflow','criterion':'R1 behavior 1406/truncation','relation':'similar width/action class; deep trailing-space-and-overflow uses A   / ABCDE, different literals; not same condition'},
     {'branch_id':'13-VARCHAR#B4','citation':'behavior','width':'VARCHAR(4) and latin1(10)','inputs':'4 Chinese/4 emoji; collations','actions':'write/length/DISTINCT','criterion':'R1 behavior explicit rows','relation':'related multibyte/charset topic; deep length-functions uses single 中 and no-pad uses A/A   /a; different inputs/rules'},
     {'branch_id':'13-VARCHAR#B5','citation':'behavior','width':'VARCHAR(4) unique; VARCHAR(100) prefix','inputs':"'a','a '; 100-char prefix",'actions':'unique/prefix DML','criterion':'R1 behavior explicit rows','relation':'related index topic but deep context-index-unique only performs CREATE TABLE without inserts; not same action/criterion'},
     {'branch_id':'13-VARCHAR#B6','citation':'behavior','width':'VARCHAR(4) aliases/BINARY','inputs':'CHARACTER VARYING/VARCHARACTER/NVARCHAR etc.','actions':'DDL mapping','criterion':'R1 behavior explicit rows','relation':'related alias/attribute topic; deep declaration also checks NVARCHAR/CHAR VARYING, but R6 #B6 includes extra BINARY/CHARACTER SET binary mapping not packed in this fact set'}],
   'agreement':'R6 #B1/#B3 are behavior but use different literals from deep steps; #B2 width set differs; #B4/#B5 are related topics with different inputs/actions; #B6 alias mapping partially overlaps deep declaration.',
   'difference':'Deep context-index-unique only proves CREATE TABLE acceptance, while R6 #B5 proves unique/prefix DML row sets; neither is used as the other\'s evidence.'},
 'links':{'scenarios':['P2-X01'],'r6_entries':['13-VARCHAR'],'r6_branches':vc_branches},
 'sources':{'claims':vc_claims,'claim_file':'phase2/claims/selected-deep-claims.json','raw_cases':'phase2/deep/raw-cases.jsonl'}})

# V02 observed
v02={'factor_id':'V02','type':'VARBINARY','factor':'长度声明：VARBINARY 省略 M','fact':'VARBINARY 省略 M 报 errno 1064 语法错误','candidate_sql':'CREATE TABLE v0(a VARBINARY) ENGINE=InnoDB;','conditions':'负例；默认严格模式','branch_ids':'13-VARBINARY#B2','branch_citation':'observed','fact_citation':'observed','criteria_refs':'无','observation_refs':'work/evidence/A/varbinary.json#3','observed_result':'errno 1064 语法错误','measured':'实测','gap':'无；旧运行无显式 expect_errno。','basis':'仅 A/varbinary.json 观察。'}
records.append({
 'schema':'p2-a02-record/1','id':'P2-V02','kind':'fact','name':'V02','aliases':['V02','P2-V02'],'category':'事实',
 'target':'8.0.22','build':sel['build'],'citation':'observed','status':'observed','citable':False,
 'manual':{'url':'https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html','section':'13.3.3 BINARY and VARBINARY Types','version':'8.0.22'},
 'syntax':'VARBINARY requires a length; omitted M is a syntax error in 8.0.22.',
 'objects':['VARBINARY column (omitted M)'],'inputs':['CREATE TABLE v0(a VARBINARY)'],
 'task_ids':['T-VARBINARY'],'related_task_ids':['S02','G1'],
 'factor_ids':['V02'],'factor_type_scope':['VARBINARY'],'r6_entry_ids':['13-VARBINARY'],'r6_branch_ids':['13-VARBINARY#B2'],
 'deep_claim_ids':[],'deep_factor_ids':[],'deep_claim_packages':['T-type-varbinary'],
 'related_deep_claim_ids':['clm.T-type-varbinary.declaration-forms'],'related_deep_factor_ids':deep_factors(['clm.T-type-varbinary.declaration-forms']),
 'summary':'R6 V02 是 observed 旧事实（无显式 expect_errno），不能自动引用；深度库 T-VARBINARY.declaration-forms 另有 verified 1064 证据，只作 related cross-check，不升级 V02。',
 'facts':[fact('P2-V02','VARBINARY 省略 M 报 errno 1064 语法错误。',v02['conditions'],'observed',[{'source':'r6_factor','path':'output/r4/binary-varbinary-factors.tsv','factor_id':'V02','observation_refs':['work/evidence/A/varbinary.json#3']}],'R6 原运行无显式 expect_errno；不自动升级。')],
 'cross_check':[{'source':'deep_claim','claim_id':'clm.T-type-varbinary.declaration-forms','role':'related only','note':'深度库该 claim 有 verified 1064 步骤；作为独立交叉来源，不改变 R6 V02 observed 等级。'}],
 'gaps':['R6 V02 本身只有观察步骤，不能被当作 behavior 引用。'],
 'links':{'types':['P2-T-VARBINARY'],'r6_entries':['13-VARBINARY'],'r6_branches':['13-VARBINARY#B2'],'r6_factors':['V02']},
 'sources':{'factor_table':'output/r4/binary-varbinary-factors.tsv','r6_evidence':'work/evidence/A/varbinary.json','claim':'phase2/claims/selected-deep-claims.json'}})

# O-trigger
otb='clm.O-trigger-read-new-gen.control-new-b'; otg='clm.O-trigger-read-new-gen.new-g-allowed'
records.append({
 'schema':'p2-a02-record/1','id':'P2-DEEP-O-TRIGGER-NEW-B','kind':'deep_claim','name':'O-trigger-read-new-gen.control-new-b','aliases':['NEW.b','O-trigger-read-new-gen','control-new-b',otb],'category':'深库',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':{'url':'https://dev.mysql.com/doc/refman/8.0/en/trigger-syntax.html','section':'15.1.22 CREATE TRIGGER','version':'8.0.22'},
 'objects':['BINARY(4)','VARBINARY(4)','generated column g','NEW.b'],'inputs':["X'41'",'BEFORE INSERT','VIRTUAL/STORED'],
 'task_ids':[],'related_task_ids':['S02','G1'],
 'factor_ids':[],'factor_type_scope':[],'r6_entry_ids':[],'r6_branch_ids':[],
 'deep_claim_ids':[otb],'deep_factor_ids':deep_factors([otb]),'deep_claim_packages':['O-trigger-read-new-gen'],
 'related_deep_claim_ids':[],'related_deep_factor_ids':[],
 'summary':'BEFORE INSERT 触发器读取普通列 NEW.b：CREATE TRIGGER 与 INSERT 成功，读取/写入值可核对；这是基列对照，不能迁移到生成列 NEW.g。',
 'facts':[fact('P2-DEEP-O-TRIGGER-NEW-B',claims[otb]['statement'],claims[otb]['conditions'],'behavior',[cref(otb)],'仅在已测 BINARY(4)/VARBINARY(4) × VIRTUAL/STORED 组合内成立。')],
 'gaps':['未外推到 NEW.g 或其它触发器时机/类型。'],
 'links':{'claims':[otb],'conflict_record':'P2-DEEP-O-TRIGGER-NEW-G'},
 'sources':{'claim_file':'phase2/claims/selected-deep-claims.json','raw_cases':'phase2/deep/raw-cases.jsonl'}})
records.append({
 'schema':'p2-a02-record/1','id':'P2-DEEP-O-TRIGGER-NEW-G','kind':'deep_claim','name':'O-trigger-read-new-gen.new-g-allowed','aliases':['NEW.g','O-trigger-read-new-gen','new-g-allowed',otg],'category':'深库',
 'target':'8.0.22','build':sel['build'],'citation':'conflict','status':'conflict','citable':False,
 'manual':{'url':'https://dev.mysql.com/doc/refman/8.0/en/trigger-syntax.html','section':'15.1.22 CREATE TRIGGER','version':'8.0.22'},
 'objects':['BINARY(4)','VARBINARY(4)','generated column g','NEW.g'],'inputs':["X'41'",'BEFORE INSERT','VIRTUAL/STORED'],
 'task_ids':[],'related_task_ids':['S02','G1'],
 'factor_ids':[],'factor_type_scope':[],'r6_entry_ids':[],'r6_branch_ids':[],
 'deep_claim_ids':[otg],'deep_factor_ids':deep_factors([otg]),'deep_claim_packages':['O-trigger-read-new-gen'],
 'related_deep_claim_ids':[],'related_deep_factor_ids':[],
 'summary':'手册禁止触发器用 NEW/OLD 引用生成列；8.0.22 实测读取 NEW.g 的 CREATE TRIGGER/INSERT 仍成功，属冲突。保留冲突依据，不得作为确定预期。',
 'facts':[fact('P2-DEEP-O-TRIGGER-NEW-G',claims[otg]['statement'],claims[otg]['conditions'],'conflict',[cref(otg)],'contrary evidence 的 expected=null、independent_criterion=false；只能作为观察/冲突依据，不能生成自动断言。')],
 'conflict_basis':claims[otg].get('conflict_basis'),
 'gaps':['需要人工复核手册限制与 8.0.22 实际行为；在裁决前不得升级为 behavior。','未验证其它存储方式/触发器时机/类型。'],
 'links':{'claims':[otg],'control_record':'P2-DEEP-O-TRIGGER-NEW-B'},
 'sources':{'claim_file':'phase2/claims/selected-deep-claims.json','raw_cases':'phase2/deep/raw-cases.jsonl'}})
# BINARY conflict claim
btc='clm.T-type-binary.deep-trg-gencol-read-new-stored-conflict'
records.append({
 'schema':'p2-a02-record/1','id':'P2-CONFLICT-BINARY-GENCOL','kind':'deep_claim','name':'T-type-binary.trigger-gencol-read-new-stored-conflict','aliases':['BINARY 生成列冲突','BINARY生成列冲突','生成列冲突','gencol-new-g-stored-conflict',btc],'category':'深库',
 'target':'8.0.22','build':sel['build'],'citation':'conflict','status':'conflict','citable':False,
 'manual':{'url':'https://dev.mysql.com/doc/refman/8.0/en/trigger-syntax.html','section':'15.1.22 CREATE TRIGGER; generated columns','version':'8.0.22'},
 'objects':['BINARY(4)','BINARY(4) STORED generated column g'],'inputs':["X'41424344'",'BEFORE INSERT read NEW.g'],
 'task_ids':[],'related_task_ids':['T-BINARY','S02','G1'],
 'factor_ids':[],'factor_type_scope':[],'r6_entry_ids':[],'r6_branch_ids':[],
 'deep_claim_ids':[btc],'deep_factor_ids':deep_factors([btc]),'deep_claim_packages':['T-type-binary'],
 'related_deep_claim_ids':[],'related_deep_factor_ids':[],
 'summary':'BINARY(4) 的 STORED 生成列 g 上，BEFORE INSERT 触发器读取 NEW.g 在 8.0.22 创建/插入成功，与手册限制冲突；仅作冲突记录，不能挂到普通列 NEW.b 对照或生成自动预期。',
 'facts':[fact('P2-CONFLICT-BINARY-GENCOL',claims[btc]['statement'],claims[btc]['conditions'],'conflict',[cref(btc)],'深度 claim status=conflict，contrary evidence 的 expected=null，非可引用事实。')],
 'conflict_basis':claims[btc].get('conflict_basis'),
 'gaps':['与 NEW.g 冲突记录同源需人工裁决；未将其升级为 behavior。'],
 'links':{'claims':[btc],'related':['P2-T-BINARY','P2-DEEP-O-TRIGGER-NEW-G']},
 'sources':{'claim_file':'phase2/claims/selected-deep-claims.json','raw_cases':'phase2/deep/raw-cases.jsonl'}})

with (P2/'records.jsonl').open('w') as fh:
    for r in records: fh.write(json.dumps(r,ensure_ascii=False)+'\n')
schema={
 'schema':'p2-a02-record/1',
 'description':'A02 fact/combination record. Facts carry package-scoped statements, original source statements/counts where selected from deep evidence, and strict evidence references. conflict/observed records are non-citable.',
 'record_fields':['schema','id','kind','name','aliases','category','target','build','citation','status','citable','manual','syntax','objects','inputs','task_ids','related_task_ids','factor_ids','factor_type_scope','r6_entry_ids','r6_branch_ids','deep_claim_ids','deep_factor_ids','deep_claim_packages','related_deep_claim_ids','related_deep_factor_ids','summary','facts','gaps','links','sources'],
 'fact_fields':['fact_id','statement','conditions','citation','evidence','gaps','package_scope','source_claim_ids','source_statements','source_evidence_counts','selected_evidence_counts'],
 'evidence_ref_sources':['deep_claim','p2_run','r6_factor','r6_branch','r6_run'],
 'citation_rules':'behavior only when evidence is non-empty, resolves to steps, matches spec/raw case, record target/build and source level match, P2 runs are two distinct run_ids with one spec, and metadata/links resolve; conflict/observed are never citable.'}
(P2/'schema.json').write_text(json.dumps(schema,ensure_ascii=False,indent=2)+'\n')
print('records',len(records),'facts',sum(len(r['facts']) for r in records),'deep_steps',sum(len(c['steps']) for c in sel['claims']))
