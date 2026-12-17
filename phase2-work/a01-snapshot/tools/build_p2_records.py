import json, collections
from pathlib import Path
ROOT=Path.cwd(); CAND=ROOT/'phase2-work/candidate/sprint8022'; P2=CAND/'phase2'
sel=json.load(open(P2/'claims/selected-deep-claims.json'))
claims={c['claim_id']:c for c in sel['claims']}
# --- helpers ---------------------------------------------------------------
def claim_steps(cid):
    c=claims[cid]; return [e['step_id'] for e in c['steps']]
def step_ids(cid, prefixes=None):
    ids=[e['step_id'] for e in claims[cid]['steps']]
    if prefixes is not None: ids=[x for x in ids if any(x.startswith(p) for p in prefixes)]
    return ids
def cref(cid, ids=None):
    return {'source':'deep_claim','path':'phase2/claims/selected-deep-claims.json','claim_id':cid,
            'step_ids': ids if ids is not None else claim_steps(cid)}
def run_data(path):
    rel=str(Path(path).relative_to(CAND)); d=json.load(open(path));
    return rel,d,{s.get('label'):s['seq'] for s in d['steps']}
def p2_ref(spec, labels):
    out=[]
    for rep in ('a','b'):
        p=P2/'evidence/runs'/f'{spec}-{rep}.json'; rel,d,lab=run_data(p)
        missing=[x for x in labels if x not in lab]
        if missing: raise SystemExit(f'missing labels {spec} {missing}')
        out.append({'source':'p2_run','path':rel,'run_id':d['run_id'],'step_labels':labels,
                    'seqs':[lab[x] for x in labels]})
    return out
def fact(fid,statement,conditions,citation,evidence,gaps=''):
    return {'fact_id':fid,'statement':statement,'conditions':conditions,'citation':citation,
            'evidence':evidence,'gaps':gaps}
def manual(url='https://dev.mysql.com/doc/refman/8.0/en/string-functions.html'):
    return {'url':url,'section':'14.8 String Functions and Operators','version':'8.0.22'}
# --- records ---------------------------------------------------------------
records=[]
# F-SUBSTRING
fsub_claims=['clm.F-str-substring.unit-model','clm.F-str-substring.syntax-equivalence','clm.F-str-substring.alias-equivalence','clm.F-str-substring.null-length-returns-null','clm.F-str-substring.trailing-zero-byte-selected','clm.F-str-substring.padding-affects-tail']
fs_facts=[
 fact('P2-F-SUBSTRING.unit-model',claims['clm.F-str-substring.unit-model']['statement'],claims['clm.F-str-substring.unit-model']['conditions'],'behavior',[cref('clm.F-str-substring.unit-model')]),
 fact('P2-F-SUBSTRING.syntax-equivalence',claims['clm.F-str-substring.syntax-equivalence']['statement'],{'syntax':'comma vs FROM/FOR'},'behavior',[cref('clm.F-str-substring.syntax-equivalence')]),
 fact('P2-F-SUBSTRING.alias-equivalence',claims['clm.F-str-substring.alias-equivalence']['statement'],{'aliases':'SUBSTR / MID vs SUBSTRING','tested':'48 combos in deep claim'},'behavior',[cref('clm.F-str-substring.alias-equivalence')],'Equivalence outside the tested 48 combinations is not asserted.'),
 fact('P2-F-SUBSTRING.null-length-returns-null',claims['clm.F-str-substring.null-length-returns-null']['statement'],claims['clm.F-str-substring.null-length-returns-null']['conditions'],'behavior',[cref('clm.F-str-substring.null-length-returns-null')]),
 fact('P2-F-SUBSTRING.trailing-zero-byte-selected',claims['clm.F-str-substring.trailing-zero-byte-selected']['statement'],claims['clm.F-str-substring.trailing-zero-byte-selected']['conditions'],'behavior',[cref('clm.F-str-substring.trailing-zero-byte-selected')]),
 fact('P2-F-SUBSTRING.padding-affects-tail',claims['clm.F-str-substring.padding-affects-tail']['statement'],claims['clm.F-str-substring.padding-affects-tail']['conditions'],'behavior',[cref('clm.F-str-substring.padding-affects-tail')]),
 fact('P2-F-SUBSTRING.start-zero-negative',
      'SUBSTRING 的起点 0 返回空串，负起点从串尾计数；越界负起点/起点返回空串。起点 0、负起点、起点 1 和起点越界在 BINARY(5)/VARCHAR(5) 上的结果见选中步骤。',
      {'column':'BINARY(5) / VARCHAR(5) utf8mb4','syntax':'comma / FROM','observed':'start -6, -2, -1, 0, 1'},
      'behavior',[cref('clm.F-str-substring.unit-model',step_ids('clm.F-str-substring.unit-model',[
          'cas.F-str-substring.grid-binary-5.0001.s03','cas.F-str-substring.grid-binary-5.0021.s03',
          'cas.F-str-substring.grid-binary-5.0025.s03','cas.F-str-substring.grid-varchar-5-utf8mb4.0137.s03']))],
      'Other start/position combinations are covered by the original deep claim, not all copied here.'),
 fact('P2-F-SUBSTRING.omitted-length-vs-null',
      '省略长度与显式长度 NULL 是两个不同条件：省略长度时取到结尾，显式 NULL 时结果为 NULL。',
      {'column':'BINARY(5)','start':'-1','variants':'len omitted vs len NULL'},
      'behavior',[
        cref('clm.F-str-substring.unit-model',['cas.F-str-substring.grid-binary-5.0021.s03']),
        cref('clm.F-str-substring.null-length-returns-null',['cas.F-str-substring.ext-null-length-binary-5.2112.s03'])],
      'Only the listed steps are copied; other types/starts have separate steps in the deep claims.')
]
records.append({
 'schema':'p2-a01-record/1','id':'P2-F-SUBSTRING','kind':'function','name':'SUBSTRING','aliases':['SUBSTR','MID','F-SUBSTRING']+fsub_claims,
 'category':'函数','target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':manual(),'syntax':'SUBSTRING(str,pos[,len]) | SUBSTRING(str FROM pos [FOR len]); aliases SUBSTR, MID',
 'objects':['BINARY(5)','VARBINARY(5)','VARCHAR(5) CHARACTER SET utf8mb4'],
 'inputs':["X'4100'","X'410042'","X'4120'","'A中'",'NULL'],'factor_ids':['F-SUBSTRING','X01'],
 'summary':'SUBSTRING 的逗号/FROM/FOR 语法、SUBSTR/MID 别名、起点与长度、NULL、二进制/文本单位已由深度库 8.0.22 证据支撑；别名等价仅限已测组合。',
 'facts':fs_facts,'gaps':['未复制深度库全部 576 个 unit-model 证据步骤，只保留代表性步骤和原始路径。','未验证的别名等价范围：除已测 48 组外的全部签名组合、其他字符集/排序规则和生成列上下文。','SUBSTRING_INDEX 不属于本卡范围。'],
 'links':{'scenarios':['P2-X01'],'types':['P2-T-BINARY','P2-T-VARBINARY','P2-T-VARCHAR']},
 'sources':{'claims':fsub_claims,'claim_file':'phase2/claims/selected-deep-claims.json','raw_cases':'phase2/deep/raw-cases.jsonl'}})
# F-LENGTH
records.append({
 'schema':'p2-a01-record/1','id':'P2-F-LENGTH','kind':'function','name':'LENGTH','aliases':['LENGTH','F-LENGTH'],'category':'函数',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':manual(),'syntax':'LENGTH(str) — 返回字符串的字节长度',
 'objects':['BINARY(4)','VARBINARY(4)','VARCHAR(4)'],'inputs':["''",'NULL',"'A'","'中'","'😀'","X'4100'"],
 'factor_ids':['F-LENGTH','X01'],'summary':'LENGTH 对空串、NULL、ASCII、多字节 utf8mb4、字节字面量和 BINARY/VARBINARY/VARCHAR 列返回字节数；两次独立 8.0.22 运行一致。',
 'facts':[
   fact('P2-F-LENGTH.scalar','LENGTH(\'\')=0，LENGTH(NULL)=NULL，LENGTH(\'A\')=1，LENGTH(\'中\')=3，LENGTH(\'😀\')=4，LENGTH(X\'4100\')=2。',{'session':'utf8mb4','sql_mode':'实例默认'},'behavior',p2_ref('p2-f-length',['scalar'])),
   fact('P2-F-LENGTH.table','同一 X\'4100\' 写入 BINARY(4) 存 4 字节、VARBINARY(4) 存 2 字节、VARCHAR(4) 存 2 字节；LENGTH 分别为 4、2、2。',{'table':'InnoDB','columns':'BINARY(4), VARBINARY(4), VARCHAR(4) utf8mb4'},'behavior',p2_ref('p2-f-length',['read'])),
   fact('P2-F-LENGTH.cross','LENGTH(\'中\')=3 与 OCTET_LENGTH(\'中\')=3 一致，而 CHAR_LENGTH(\'中\')=1；LENGTH(X\'4100\')=2。',{'session':'utf8mb4'},'behavior',p2_ref('p2-f-length',['cross']))
 ],
 'gaps':['未覆盖 utf8mb4 以外字符集、数字/日期隐式转换、长文本/大对象以及函数出现在生成列或索引中的情况。'],
 'links':{'scenarios':['P2-X01'],'types':['P2-T-BINARY','P2-T-VARBINARY','P2-T-VARCHAR']},
 'sources':{'runs':['phase2/evidence/runs/p2-f-length-a.json','phase2/evidence/runs/p2-f-length-b.json'],'spec':'phase2/evidence/specs/p2-f-length.json'}})
# F-CHAR_LENGTH
records.append({
 'schema':'p2-a01-record/1','id':'P2-F-CHAR_LENGTH','kind':'function','name':'CHAR_LENGTH','aliases':['CHAR_LENGTH','CHARACTER_LENGTH','F-CHAR_LENGTH'],'category':'函数',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':manual(),'syntax':'CHAR_LENGTH(str) — 返回字符串的字符数（CHARACTER_LENGTH 为同义函数）',
 'objects':['BINARY(4)','VARBINARY(4)','VARCHAR(4)'],'inputs':["''",'NULL',"'A'","'中'","'😀'","X'4100'"],
 'factor_ids':['F-CHAR_LENGTH','X01'],'summary':'CHAR_LENGTH 对 BINARY/VARBINARY/VARCHAR 列、空串、NULL、utf8mb4 多字节字符和字节字面量的返回；两次独立 8.0.22 运行一致。',
 'facts':[
   fact('P2-F-CHAR_LENGTH.scalar','CHAR_LENGTH(\'\')=0，CHAR_LENGTH(NULL)=NULL，CHAR_LENGTH(\'A\')=1，CHAR_LENGTH(\'中\')=1，CHAR_LENGTH(\'😀\')=1，CHAR_LENGTH(X\'4100\')=2。',{'session':'utf8mb4'},'behavior',p2_ref('p2-f-char-length',['scalar'])),
   fact('P2-F-CHAR_LENGTH.table','同一 X\'4100\' 写入 BINARY(4)/VARBINARY(4)/VARCHAR(4) 后 CHAR_LENGTH 分别为 4、2、2；LENGTH 分别为 4、2、2。',{'table':'InnoDB','columns':'BINARY(4), VARBINARY(4), VARCHAR(4) utf8mb4'},'behavior',p2_ref('p2-f-char-length',['read'])),
   fact('P2-F-CHAR_LENGTH.cross','CHAR_LENGTH(\'中\')=1 与 LENGTH(\'中\')=3；CHAR_LENGTH(X\'4100\')=2 与 LENGTH(X\'4100\')=2；CHAR_LENGTH(s)=2、LENGTH(s)=2。',{'session':'utf8mb4'},'behavior',p2_ref('p2-f-char-length',['cross']))
 ],
 'gaps':['未覆盖其他字符集、非 BMP/组合字符、字符集转换、函数出现在生成列或索引中的情况。'],
 'links':{'scenarios':['P2-X01'],'types':['P2-T-BINARY','P2-T-VARBINARY','P2-T-VARCHAR']},
 'sources':{'runs':['phase2/evidence/runs/p2-f-char-length-a.json','phase2/evidence/runs/p2-f-char-length-b.json'],'spec':'phase2/evidence/specs/p2-f-char-length.json'}})
# X01
x01_facts=[
 fact('P2-X01.tail-zero','X\'4100\' 存入 BINARY(5) 为 4100000000（右补 padding），VARBINARY(5) 为 4100，VARCHAR(5) 为字符 A+NUL；三列 SUBSTRING(...,-1,1) 的 HEX 都为 00。',{'table':'InnoDB','columns':'BINARY(5), VARBINARY(5), VARCHAR(5) utf8mb4','input':"X'4100'"},'behavior',p2_ref('p2-x01',['read'])+[cref('clm.F-str-substring.trailing-zero-byte-selected')]),
 fact('P2-X01.internal-zero','X\'410042\' 存入三列为 BINARY 4100420000、VARBINARY 410042、VARCHAR 410042；最后一单位分别为 00（BINARY padding）、42（VARBINARY/VARCHAR）。',{'input':"X'410042'"},'behavior',p2_ref('p2-x01',['read'])),
 fact('P2-X01.trailing-space','X\'4120\' 存入三列为 BINARY 4120000000、VARBINARY/VARCHAR 4120；末尾分别为 00、20、20。',{'input':"X'4120'"},'behavior',p2_ref('p2-x01',['read'])),
 fact('P2-X01.empty','空串存入 BINARY(5) 为 0000000000 且末单位 00；VARBINARY/VARCHAR 为空串（长度 0），末单位空串、HEX 为空。',{'input':"X''"},'behavior',p2_ref('p2-x01',['read'])),
 fact('P2-X01.null','NULL 在三列都保留 NULL：HEX/LENGTH/CHAR_LENGTH/SUBSTRING 结果均为 NULL，IS NULL=1。',{'input':'NULL'},'behavior',p2_ref('p2-x01',['read'])),
 fact('P2-X01.type-and-unit','同一输入在三列的存值和单位不同：BINARY(5) 按字节补齐到 5 字节；VARBINARY(5) 不补齐；VARCHAR(5) 按 utf8mb4 字符计。',{'columns':'BINARY(5), VARBINARY(5), VARCHAR(5) utf8mb4'},'behavior',p2_ref('p2-x01',['read'])+[cref('clm.F-str-substring.padding-affects-tail')])
]
records.append({
 'schema':'p2-a01-record/1','id':'P2-X01','kind':'scenario','name':'尾零截取','aliases':['X01','尾随零','尾零截取','尾零','trailing-zero'],'category':'场景',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':manual(),'syntax':'BINARY(5)/VARBINARY(5)/VARCHAR(5) + SUBSTRING(str,-1,1)',
 'objects':['BINARY(5)','VARBINARY(5)','VARCHAR(5)'],'inputs':["X'4100'","X'410042'","X'4120'","X''",'NULL'],
 'factor_ids':['X01','F-SUBSTRING','F-LENGTH','F-CHAR_LENGTH','T-BINARY','T-VARBINARY','T-VARCHAR'],
 'summary':'同一输入 X\'4100\' 及内部零、尾空格、空串、NULL 在 BINARY/VARBINARY/VARCHAR 中保存后，存值、长度、NULL 标志和 SUBSTRING 末单位分别对照。',
 'facts':x01_facts,'gaps':['未覆盖其他宽度、字符集和生成列/索引中的截取。','BINARY 的末单位 00 来自补零，不能仅凭末单位区分输入尾零；需同时看 HEX 与长度（记录已给出）。'],
 'links':{'functions':['P2-F-SUBSTRING','P2-F-LENGTH','P2-F-CHAR_LENGTH'],'types':['P2-T-BINARY','P2-T-VARBINARY','P2-T-VARCHAR']},
 'sources':{'runs':['phase2/evidence/runs/p2-x01-a.json','phase2/evidence/runs/p2-x01-b.json'],'spec':'phase2/evidence/specs/p2-x01.json','claims':['clm.F-str-substring.trailing-zero-byte-selected','clm.F-str-substring.padding-affects-tail']}})
# X02
x02_facts=[
 fact('P2-X02.binary-unique','BINARY(3) UNIQUE：id=1 写 X\'61\' 成功并读回 610000；id=2 写 X\'6100\' 报 1062，行集仍为 id=1；id=3 写 X\'6120\' 成功读回 612000；id=4 重复 X\'61\' 报 1062，行集保持 id=1,3。',{'column':'BINARY(3) UNIQUE','table':'InnoDB','tracking':'id INT PRIMARY KEY'},'behavior',p2_ref('p2-x02',['bu.ins1','bu.read1','bu.ins2','bu.read2','bu.ins3','bu.read3','bu.ins4','bu.read4'])+[cref('clm.T-type-binary.deep-unique-padding-collision')]),
 fact('P2-X02.varbinary-unique','VARBINARY(3) UNIQUE：X\'61\'、X\'6100\'、X\'6120\' 三行均成功，HEX 分别为 61、6100、6120、长度 1/2/2；重复写 X\'61\' 报 1062，行集保持三行。',{'column':'VARBINARY(3) UNIQUE','table':'InnoDB','tracking':'id INT PRIMARY KEY'},'behavior',p2_ref('p2-x02',['vu.ins1','vu.read1','vu.ins2','vu.read2','vu.ins3','vu.read3','vu.ins4','vu.read4'])+[cref('clm.T-type-varbinary.deep-unique-distinct-length-accepted')]),
 fact('P2-X02.binary-ordinary','BINARY(3) 普通 KEY：四次写入全部成功；读回 id=1..4 对应 HEX 610000、610000、612000、610000（X\'61\' 与 X\'6100\' 被补齐为同值，普通索引不阻止重复）。',{'column':'BINARY(3) KEY','table':'InnoDB'},'behavior',p2_ref('p2-x02',['bp.ins1','bp.read1','bp.ins2','bp.read2','bp.ins3','bp.read3','bp.ins4','bp.read4'])),
 fact('P2-X02.varbinary-ordinary','VARBINARY(3) 普通 KEY：四次写入全部成功；读回 id=1..4 对应 HEX 61、6100、6120、61。',{'column':'VARBINARY(3) KEY','table':'InnoDB'},'behavior',p2_ref('p2-x02',['vp.ins1','vp.read1','vp.ins2','vp.read2','vp.ins3','vp.read3','vp.ins4','vp.read4'])),
 fact('P2-X02.index-metadata','information_schema.STATISTICS 中 bp/vp 的二级索引 NON_UNIQUE=1；bu/vu 的 uq NON_UNIQUE=0；四表均有 PRIMARY(id)。',{'tables':'bu, vu, bp, vp'},'behavior',p2_ref('p2-x02',['indexes']))
]
records.append({
 'schema':'p2-a01-record/1','id':'P2-X02','kind':'scenario','name':'唯一索引与尾部字节','aliases':['X02','唯一索引','尾随字节','unique-index'],'category':'场景',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':manual(),'syntax':'BINARY(3)/VARBINARY(3) with UNIQUE KEY or KEY; explicit id PK; inserts X\'61\', X\'6100\', X\'6120\', duplicate X\'61\'',
 'objects':['BINARY(3)','VARBINARY(3)'],'inputs':["X'61'","X'6100'","X'6120'","X'61' (duplicate)"],
 'factor_ids':['X02','T-BINARY','T-VARBINARY','V09a','V09b'],'summary':'定长 BINARY(3) 的补齐使 X\'61\' 与 X\'6100\' 在唯一索引冲突；变长 VARBINARY(3) 三者不同可并存、重复 61 才报 1062；普通索引允许重复。',
 'facts':x02_facts,'gaps':['未测 NULL 在唯一索引中的多重性、前缀唯一索引、多列索引、其他宽度和并发写入。','X02 的 1062 是本次两次独立运行实测；R6/V09a/V09b 的同条件记录另行关联。'],
 'links':{'types':['P2-T-BINARY','P2-T-VARBINARY'],'r6_branches':['13-VARBINARY#B4'],'r6_factors':['V09a','V09b']},
 'sources':{'runs':['phase2/evidence/runs/p2-x02-a.json','phase2/evidence/runs/p2-x02-b.json'],'spec':'phase2/evidence/specs/p2-x02.json','claims':['clm.T-type-binary.deep-unique-padding-collision','clm.T-type-varbinary.deep-unique-distinct-length-accepted']}})
# types
tb_claims=['clm.T-type-binary.declaration-forms','clm.T-type-binary.deep-input-empty','clm.T-type-binary.deep-input-embedded-zero-real','clm.T-type-binary.deep-input-space','clm.T-type-binary.deep-input-trailing-zero-three','clm.T-type-binary.deep-gen-metadata-column-type-extra','clm.T-type-binary.deep-unique-padding-collision','clm.T-type-binary.deep-trg-gencol-read-new-stored-conflict']
tb_behavior=[c for c in tb_claims if c!='clm.T-type-binary.deep-trg-gencol-read-new-stored-conflict']
tb_facts=[
 fact('P2-T-BINARY.declaration',claims['clm.T-type-binary.declaration-forms']['statement'],claims['clm.T-type-binary.declaration-forms']['conditions'],'behavior',[cref('clm.T-type-binary.declaration-forms')]),
 fact('P2-T-BINARY.empty',claims['clm.T-type-binary.deep-input-empty']['statement'],claims['clm.T-type-binary.deep-input-empty']['conditions'],'behavior',[cref('clm.T-type-binary.deep-input-empty')]),
 fact('P2-T-BINARY.embedded-zero',claims['clm.T-type-binary.deep-input-embedded-zero-real']['statement'],claims['clm.T-type-binary.deep-input-embedded-zero-real']['conditions'],'behavior',[cref('clm.T-type-binary.deep-input-embedded-zero-real')]),
 fact('P2-T-BINARY.space-trailing-zero',claims['clm.T-type-binary.deep-input-space']['statement']+' '+claims['clm.T-type-binary.deep-input-trailing-zero-three']['statement'],{'input':'空格与尾零'},'behavior',[cref('clm.T-type-binary.deep-input-space'),cref('clm.T-type-binary.deep-input-trailing-zero-three')]),
 fact('P2-T-BINARY.gen-metadata',claims['clm.T-type-binary.deep-gen-metadata-column-type-extra']['statement'],claims['clm.T-type-binary.deep-gen-metadata-column-type-extra']['conditions'],'behavior',[cref('clm.T-type-binary.deep-gen-metadata-column-type-extra')]),
 fact('P2-T-BINARY.unique-padding',claims['clm.T-type-binary.deep-unique-padding-collision']['statement'],claims['clm.T-type-binary.deep-unique-padding-collision']['conditions'],'behavior',[cref('clm.T-type-binary.deep-unique-padding-collision')])
]
records.append({
 'schema':'p2-a01-record/1','id':'P2-T-BINARY','kind':'type','name':'T-BINARY','aliases':['T-BINARY']+tb_behavior,'category':'类型',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':{'url':'https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html','section':'13.3.3 BINARY and VARBINARY Types','version':'8.0.22'},
 'syntax':'BINARY[(M)]; BINARY is fixed-length and right-pads 0x00 to M bytes; M max 255.',
 'objects':['BINARY','BINARY(0)','BINARY(4)','BINARY(255)','BINARY(256)'],'inputs':['NULL',"''","'A'","'abc'","' '","X'4100'","X'410042'","X'414200'"],
 'factor_ids':['T-BINARY','B01','B03a','B03b','B07','B08','B09a','B09b','B15','B16a','B16b'],
 'summary':'BINARY 的声明/宽度边界、空串、内嵌零、尾零、空格、生成列元数据和唯一索引补齐冲突；深度库里 150 个 BINARY claim 中只复制本卡使用的条目。',
 'facts':tb_facts,'gaps':['深度库 150 个 BINARY claim 未全部复制；本卡选取声明、输入、边界、生成列和唯一索引。','未覆盖所有长度、字符集、触发器、事务和分区组合。'],
 'r6_comparison':{'r6_links':['13-BINARY#B1','13-BINARY#B8','13-BINARY#B9','13-BINARY#B10'],'agreement':'空串/内嵌零/尾空格/唯一索引补齐冲突与深度库同条件一致；R6 另有本卡未复制的 BINARY(4) 比较与生成列索引实验。','difference':'R6 B01/B03/B08/B09 以类型分支呈现；本卡直接引用深度库原始 claim/step，并把 BINARY(256) 1074、binary(0) 等边界纳入。'},
 'links':{'scenarios':['P2-X01','P2-X02'],'r6_entries':['13-BINARY']},
 'sources':{'claims':tb_behavior,'claim_file':'phase2/claims/selected-deep-claims.json','raw_cases':'phase2/deep/raw-cases.jsonl'}})
# T-VARBINARY
tv_claims=['clm.T-type-varbinary.declaration-forms','clm.T-type-varbinary.deep-compare-unpadded-values','clm.T-type-varbinary.deep-input-trailing-zero-three','clm.T-type-varbinary.deep-len-m0-empty-and-overlong','clm.T-type-varbinary.deep-unique-distinct-length-accepted','clm.T-type-varbinary.deep-gen-metadata-column-type-extra']
tv_facts=[
 fact('P2-T-VARBINARY.declaration',claims['clm.T-type-varbinary.declaration-forms']['statement'],claims['clm.T-type-varbinary.declaration-forms']['conditions'],'behavior',[cref('clm.T-type-varbinary.declaration-forms')]),
 fact('P2-T-VARBINARY.unpadded',claims['clm.T-type-varbinary.deep-compare-unpadded-values']['statement'],claims['clm.T-type-varbinary.deep-compare-unpadded-values']['conditions'],'behavior',[cref('clm.T-type-varbinary.deep-compare-unpadded-values')]),
 fact('P2-T-VARBINARY.trailing-zero',claims['clm.T-type-varbinary.deep-input-trailing-zero-three']['statement'],claims['clm.T-type-varbinary.deep-input-trailing-zero-three']['conditions'],'behavior',[cref('clm.T-type-varbinary.deep-input-trailing-zero-three')]),
 fact('P2-T-VARBINARY.width-zero-boundary',claims['clm.T-type-varbinary.deep-len-m0-empty-and-overlong']['statement'],claims['clm.T-type-varbinary.deep-len-m0-empty-and-overlong']['conditions'],'behavior',[cref('clm.T-type-varbinary.deep-len-m0-empty-and-overlong')]),
 fact('P2-T-VARBINARY.unique-distinct',claims['clm.T-type-varbinary.deep-unique-distinct-length-accepted']['statement'],claims['clm.T-type-varbinary.deep-unique-distinct-length-accepted']['conditions'],'behavior',[cref('clm.T-type-varbinary.deep-unique-distinct-length-accepted')]),
 fact('P2-T-VARBINARY.gen-metadata',claims['clm.T-type-varbinary.deep-gen-metadata-column-type-extra']['statement'],claims['clm.T-type-varbinary.deep-gen-metadata-column-type-extra']['conditions'],'behavior',[cref('clm.T-type-varbinary.deep-gen-metadata-column-type-extra')])
]
records.append({
 'schema':'p2-a01-record/1','id':'P2-T-VARBINARY','kind':'type','name':'T-VARBINARY','aliases':['T-VARBINARY']+tv_claims,'category':'类型',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':{'url':'https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html','section':'13.3.3 BINARY and VARBINARY Types','version':'8.0.22'},
 'syntax':'VARBINARY(M) requires M; stores exact bytes without padding; M max 65535.',
 'objects':['VARBINARY(0)','VARBINARY(4)','VARBINARY(255)','VARBINARY(256)'],'inputs':['NULL',"''",'X\'4100\'','X\'414200\'','X\'410042\''],
 'factor_ids':['T-VARBINARY','V01a','V01b','V01c','V02','V07a','V07b','V08a','V08b','V09a','V09b','V11'],
 'summary':'VARBINARY 声明/宽度边界、无补齐、尾零保留、VARBINARY(0) 越长拒绝、唯一索引长度区分和生成列元数据；与 R6 V02 observed 分开。',
 'facts':tv_facts,'gaps':['未复制全部 158 个深度 claim；V02 在 R6 为 observed（无显式判据），本卡保留 observed 边界并用独立 deep declaration claim 说明 1064，不把 V02 自动升级。','未覆盖所有长度、字符集、分区和触发器组合。'],
 'r6_comparison':{'r6_links':['13-VARBINARY#B1','13-VARBINARY#B4','13-VARBINARY#B7','13-VARBINARY#B8','V02','V09a','V09b'],'agreement':'不补齐、尾零保留、唯一索引 61/6100/6120 与重复 61 1062 与 R6 同条件一致。','difference':'R6 V02 是 observed（无 criteria），本卡不把 V02 自动升级；深度库 declaration claim 的 1064 与 R6 观察分别标注。'},
 'links':{'scenarios':['P2-X01','P2-X02'],'r6_entries':['13-VARBINARY'],'factors':['V02','V09a','V09b']},
 'sources':{'claims':tv_claims,'claim_file':'phase2/claims/selected-deep-claims.json','raw_cases':'phase2/deep/raw-cases.jsonl'}})
# T-VARCHAR
vc_claims=['clm.T-type-varchar.declaration-forms','clm.T-type-varchar.trailing-space-and-overflow','clm.T-type-varchar.length-functions','clm.T-type-varchar.no-pad-comparison','clm.T-type-varchar.context-index-unique','clm.T-type-varchar.context-generated-columns']
vc_facts=[
 fact('P2-T-VARCHAR.declaration',claims['clm.T-type-varchar.declaration-forms']['statement'],claims['clm.T-type-varchar.declaration-forms']['conditions'],'behavior',[cref('clm.T-type-varchar.declaration-forms')]),
 fact('P2-T-VARCHAR.trailing-space-overflow',claims['clm.T-type-varchar.trailing-space-and-overflow']['statement'],claims['clm.T-type-varchar.trailing-space-and-overflow']['conditions'],'behavior',[cref('clm.T-type-varchar.trailing-space-and-overflow')]),
 fact('P2-T-VARCHAR.length-functions',claims['clm.T-type-varchar.length-functions']['statement'],claims['clm.T-type-varchar.length-functions']['conditions'],'behavior',[cref('clm.T-type-varchar.length-functions')]),
 fact('P2-T-VARCHAR.no-pad-comparison',claims['clm.T-type-varchar.no-pad-comparison']['statement'],claims['clm.T-type-varchar.no-pad-comparison']['conditions'],'behavior',[cref('clm.T-type-varchar.no-pad-comparison')]),
 fact('P2-T-VARCHAR.unique-index',claims['clm.T-type-varchar.context-index-unique']['statement'],claims['clm.T-type-varchar.context-index-unique']['conditions'],'behavior',[cref('clm.T-type-varchar.context-index-unique')]),
 fact('P2-T-VARCHAR.generated-columns',claims['clm.T-type-varchar.context-generated-columns']['statement'],claims['clm.T-type-varchar.context-generated-columns']['conditions'],'behavior',[cref('clm.T-type-varchar.context-generated-columns')])
]
records.append({
 'schema':'p2-a01-record/1','id':'P2-T-VARCHAR','kind':'type','name':'T-VARCHAR','aliases':['T-VARCHAR']+vc_claims,'category':'类型',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':{'url':'https://dev.mysql.com/doc/refman/8.0/en/char.html','section':'13.3.2 The CHAR and VARCHAR Types','version':'8.0.22'},
 'syntax':'VARCHAR(M) requires M; trailing spaces are preserved; strict/non-strict overflow behavior differs.',
 'objects':['VARCHAR(0)','VARCHAR(4)','VARCHAR(10)','VARCHAR(255)','VARCHAR(65536)'],'inputs':['NULL',"''","'A'","'A   '","'A,B,C,D'","'中'"],
 'factor_ids':['T-VARCHAR','V06','V07','V08','V09','V10'],
 'summary':'VARCHAR 声明/长度必填、尾空格保留、严格/非严格超长、字符数与字节数、排序比较、唯一索引和生成列接收/作为来源列的声明边界。',
 'facts':vc_facts,'gaps':['未复制全部 21 个 deep claim 的每一条；已覆盖声明、边界、比较与对象组合。','未逐个验证所有字符集/排序规则下的比较与唯一性语义；本卡不把 utf8mb4 结果外推到所有规则。'],
 'r6_comparison':{'r6_links':['13-VARCHAR#B1','13-VARCHAR#B3'],'agreement':'尾空格保留、strict/non-strict 截断和 length-functions 与 R6 同条件一致。','difference':'深度库补充了 VARCHAR(0)/VARCHAR(65536)、latin1、CHAR VARYING/NVARCHAR 归一、比较和对象组合；R6 只提供部分类型分支。'},
 'links':{'scenarios':['P2-X01'],'r6_entries':['13-VARCHAR']},
 'sources':{'claims':vc_claims,'claim_file':'phase2/claims/selected-deep-claims.json','raw_cases':'phase2/deep/raw-cases.jsonl'}})
# V02 observed
v02={'factor_id':'V02','type':'VARBINARY','factor':'长度声明：VARBINARY 省略 M','fact':'VARBINARY 省略 M 报 errno 1064 语法错误','candidate_sql':'CREATE TABLE v0(a VARBINARY) ENGINE=InnoDB;','conditions':'负例；默认严格模式','branch_ids':'13-VARBINARY#B2','branch_citation':'observed','fact_citation':'observed','criteria_refs':'无','observation_refs':'work/evidence/A/varbinary.json#3','observed_result':'errno 1064 语法错误','measured':'实测','gap':'无；旧运行无显式 expect_errno。','basis':'仅 A/varbinary.json 观察。'}
records.append({
 'schema':'p2-a01-record/1','id':'P2-V02','kind':'fact','name':'V02','aliases':['V02','P2-V02'],'category':'事实',
 'target':'8.0.22','build':sel['build'],'citation':'observed','status':'observed','citable':False,
 'manual':{'url':'https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html','section':'13.3.3 BINARY and VARBINARY Types','version':'8.0.22'},
 'syntax':'VARBINARY requires a length; omitted M is a syntax error in 8.0.22.',
 'objects':['VARBINARY'],'inputs':['CREATE TABLE v0(a VARBINARY)'],'factor_ids':['V02','T-VARBINARY'],
 'summary':'R6 V02 是 observed 旧事实（无显式 expect_errno），不能自动引用；深度库 T-VARBINARY.declaration-forms 另有 verified 1064 证据，保留为交叉来源而不升级 V02。',
 'facts':[fact('P2-V02','VARBINARY 省略 M 报 errno 1064 语法错误。',v02['conditions'],'observed',[{'source':'r6_factor','path':'output/r4/binary-varbinary-factors.tsv','factor_id':'V02','observation_refs':['work/evidence/A/varbinary.json#3']}],'R6 原运行无显式 expect_errno；不自动升级。')],
 'cross_check':[{'source':'deep_claim','claim_id':'clm.T-type-varbinary.declaration-forms','note':'深度库该 claim 有 verified 1064 步骤；作为独立交叉来源，不改变 R6 V02 observed 等级。'}],
 'gaps':['R6 V02 本身只有观察步骤，不能被当作 behavior 引用。'],
 'links':{'types':['P2-T-VARBINARY'],'r6_entries':['13-VARBINARY'],'r6_factors':['V02']},
 'sources':{'factor_table':'output/r4/binary-varbinary-factors.tsv','r6_evidence':'work/evidence/A/varbinary.json','claim':'phase2/claims/selected-deep-claims.json'}})
# O-trigger control and conflict
otb='clm.O-trigger-read-new-gen.control-new-b'; otg='clm.O-trigger-read-new-gen.new-g-allowed'
records.append({
 'schema':'p2-a01-record/1','id':'P2-DEEP-O-TRIGGER-NEW-B','kind':'deep_claim','name':'O-trigger-read-new-gen.control-new-b','aliases':['NEW.b','O-trigger-read-new-gen','control-new-b',otb],'category':'深库',
 'target':'8.0.22','build':sel['build'],'citation':'behavior','status':'verified','citable':True,
 'manual':{'url':'https://dev.mysql.com/doc/refman/8.0/en/trigger-syntax.html','section':'15.1.22 CREATE TRIGGER','version':'8.0.22'},
 'objects':['BINARY(4)','VARBINARY(4)','generated column g','NEW.b'],'inputs':["X'41'",'BEFORE INSERT','VIRTUAL/STORED'],
 'factor_ids':['O-trigger-read-new-gen.control-new-b'],'summary':'BEFORE INSERT 触发器读取普通列 NEW.b：CREATE TRIGGER 与 INSERT 成功，读取/写入值可核对；这是基列对照，不能迁移到生成列 NEW.g。',
 'facts':[fact('P2-DEEP-O-TRIGGER-NEW-B',claims[otb]['statement'],claims[otb]['conditions'],'behavior',[cref(otb)],'仅在已测 BINARY(4)/VARBINARY(4) × VIRTUAL/STORED 组合内成立。')],
 'gaps':['未外推到 NEW.g 或其它触发器时机/类型。'],
 'links':{'claims':[otb],'conflict_record':'P2-DEEP-O-TRIGGER-NEW-G'},
 'sources':{'claim_file':'phase2/claims/selected-deep-claims.json','raw_cases':'phase2/deep/raw-cases.jsonl'}})
records.append({
 'schema':'p2-a01-record/1','id':'P2-DEEP-O-TRIGGER-NEW-G','kind':'deep_claim','name':'O-trigger-read-new-gen.new-g-allowed','aliases':['NEW.g','O-trigger-read-new-gen','new-g-allowed',otg],'category':'深库',
 'target':'8.0.22','build':sel['build'],'citation':'conflict','status':'conflict','citable':False,
 'manual':{'url':'https://dev.mysql.com/doc/refman/8.0/en/trigger-syntax.html','section':'15.1.22 CREATE TRIGGER','version':'8.0.22'},
 'objects':['BINARY(4)','VARBINARY(4)','generated column g','NEW.g'],'inputs':["X'41'",'BEFORE INSERT','VIRTUAL/STORED'],
 'factor_ids':['O-trigger-read-new-gen.new-g-allowed'],'summary':'手册禁止触发器用 NEW/OLD 引用生成列；8.0.22 实测读取 NEW.g 的 CREATE TRIGGER/INSERT 仍成功，属冲突。保留冲突依据，不得作为确定预期。',
 'facts':[fact('P2-DEEP-O-TRIGGER-NEW-G',claims[otg]['statement'],claims[otg]['conditions'],'conflict',[cref(otg)],'contrary evidence 的 expected=null、independent_criterion=false；只能作为观察/冲突依据，不能生成自动断言。')],
 'conflict_basis':claims[otg].get('conflict_basis'),
 'gaps':['需要人工复核手册限制与 8.0.22 实际行为；在裁决前不得升级为 behavior。','未验证其它存储方式/触发器时机/类型。'],
 'links':{'claims':[otg],'control_record':'P2-DEEP-O-TRIGGER-NEW-B'},
 'sources':{'claim_file':'phase2/claims/selected-deep-claims.json','raw_cases':'phase2/deep/raw-cases.jsonl'}})
# BINARY conflict claim (separate from T-BINARY behavior record)
btc='clm.T-type-binary.deep-trg-gencol-read-new-stored-conflict'
records.append({
 'schema':'p2-a01-record/1','id':'P2-CONFLICT-BINARY-GENCOL','kind':'deep_claim','name':'T-type-binary.trigger-gencol-read-new-stored-conflict','aliases':['BINARY 生成列冲突','BINARY生成列冲突','生成列冲突','gencol-new-g-stored-conflict',btc],'category':'深库',
 'target':'8.0.22','build':sel['build'],'citation':'conflict','status':'conflict','citable':False,
 'manual':{'url':'https://dev.mysql.com/doc/refman/8.0/en/trigger-syntax.html','section':'15.1.22 CREATE TRIGGER; generated columns','version':'8.0.22'},
 'objects':['BINARY(4)','BINARY(4) STORED generated column g'],'inputs':["X'41424344'",'BEFORE INSERT read NEW.g'],
 'factor_ids':['T-BINARY','O-trigger-read-new-gen.new-g-allowed'],'summary':'BINARY(4) 的 STORED 生成列 g 上，BEFORE INSERT 触发器读取 NEW.g 在 8.0.22 创建/插入成功，与手册限制冲突；仅作冲突记录，不能挂到普通列 NEW.b 对照或生成自动预期。',
 'facts':[fact('P2-CONFLICT-BINARY-GENCOL',claims[btc]['statement'],claims[btc]['conditions'],'conflict',[cref(btc)],'深度 claim status=conflict，contrary evidence 的 expected=null，非可引用事实。')],
 'conflict_basis':claims[btc].get('conflict_basis'),
 'gaps':['与 NEW.g 冲突记录同源需人工裁决；未将其升级为 behavior。'],
 'links':{'claims':[btc],'related':['P2-T-BINARY','P2-DEEP-O-TRIGGER-NEW-G']},
 'sources':{'claim_file':'phase2/claims/selected-deep-claims.json','raw_cases':'phase2/deep/raw-cases.jsonl'}})
# write records
with (P2/'records.jsonl').open('w') as fh:
    for r in records: fh.write(json.dumps(r,ensure_ascii=False)+'\n')
# minimal schema
schema={'schema':'p2-a01-record/1','description':'Minimal fact/combination record for Phase 2 A01. Every fact must carry source, conditions and evidence step pointers; conflict/observed facts are not citable.',
 'record_fields':['schema','id','kind','name','aliases','category','target','build','citation','status','citable','manual','syntax','objects','inputs','factor_ids','summary','facts','gaps','links','sources'],
 'fact_fields':['fact_id','statement','conditions','citation','evidence','gaps'],
 'evidence_ref_sources':['deep_claim','p2_run','r6_factor','r6_branch','r6_run'],
 'citation_rules':'behavior only when all referenced steps are present, version/build match, and for deep claims status=verified; conflict/observed are non-citable.'}
(P2/'schema.json').write_text(json.dumps(schema,ensure_ascii=False,indent=2)+'\n')
print('records',len(records),'facts',sum(len(r['facts']) for r in records))
