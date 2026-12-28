"""Static reading layer. Only accept reviewed case text through the extension builder."""
from hashlib import sha256
import json
from metadata_cases import read

DIGEST='4a3871d1b2d5272f198db06ca031531d8fa7b7ec67a0ba1a99bd0dd41e4820e8'
ONE='15.7-SHOW-ENGINE'
ALL='15.7-SHOW-ENGINES'
NOTES={
    ONE:'指定引擎，再选 STATUS 或 MUTEX。直接查询以具备 PROCESS 为前提。区分成功零行、空字符串和无结果集。B4 仅保留脱敏的调用历史。',
    ALL:'STORAGE 可省略。两种 SHOW 均返回六列。INFORMATION_SCHEMA.ENGINES 含 COMMENT，历史 #20 只选取其中五列。B3 没有绑定或历史引用。'}
HOME=['# MySQL 8.0.22 · 单引擎状态与引擎清单','',
      '[主题](index.jsonl) · [分支与历史](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E25R1/assessment.md)','',
      '3 个运行的 35 个步骤，6 个 observed、1 个 candidate。全部未绑定判据。新增只读对照未执行。','']
CROSS=['## 从引擎清单到状态查询','',
       '先确认引擎可用性。只有名称确实未知时才用作未知引擎负例。NDB 可用时跳过历史环境的负例。单引擎结果看 Type、Name、Status，不能按清单行数推算。','',
       '比较清单时先查重，再以 Engine 为键核对双向差集。两个 SHOW 在本地比较全部六列，丢弃注释原文。与五列投影比较时，逐键核对 Support、Transactions、XA 和 Savepoints。仅两边同为 SQL NULL 时将空值视作一致。','',
       '按当次清单计算各个 Support 分组的键集和计数。匹配行为空和 COUNT 返回一行零分开记录。NO 表示不支持，DISABLED 表示支持但已禁用。','',
       '[状态量与系统变量](../e24r1/README.md) · [诊断与会话](../m2r1/README.md)']
RULE=('每组使用独立的 MySQL 8.0.22 隔离会话，无业务数据。核版本和前后同一有序五列清单。'
      '每条待测语句在原连接紧接一次 SHOW WARNINGS。对预期错误取诊断后继续正对照。'
      '仅本地判断形状及等价性，不保存状态、注释、身份、配置或诊断原文。清单变化或前提失效时停止判定并断开。')
HISTORY={}
GAPS={ONE+'#B4':'仅记录受限调用的结果形状和诊断。直接语句的权限要求来自手册，调用路径不能证明直接执行的错误码。无新增操作。'}
SUMMARY={
    ONE:[
      'R4 #8 仅核环境版本。#9 与小写 #13 的 Name 为空字符串，Status 非空。#14 MYISAM 成功零行。#15 未知名称与 G2 #44 NDB 的 1286 只描述当时环境。#16、17、19、20 分别缺后缀、后缀错误、缺引擎、多余单词。',
      'R4 #18 为 PERFORMANCE_SCHEMA MUTEX，另四次为 INNODB MUTEX。五次成功零行。#21、23、25 仅作历史背景，不推定空集原因。',
      'R4 #12 PERFORMANCE_SCHEMA STATUS 的 Name 有 243 个不同值。#31 是引擎清单，两个样本的行数均不作为新预期。',
      'R4 #27–29 是调用错误，#30 是另一步观察。G2 #39–42 仅背景，#43 为调用成功。'],
    ALL:[
      'G1 #15、16 按引擎名对齐，六列一致。#20 的五列投影与两份清单省略 Comment 后相同。样本中 InnoDB 为 DEFAULT，7 个 YES，FEDERATED 为 NO 且后三列均为 SQL NULL。',
      'G1 #17–19 分别对普通形式追加 LIKE、WHERE、FROM，均报 1064。带 STORAGE 的过滤写法无对应实测。',
      '本分支为 candidate，零引用。B1 的历史清单中未见 DISABLED，不能据此排除其他环境出现该状态。']}
def history(root,sid,i,hist):
    key=f'{sid}#B{i}'
    assert hist['branch_id']==key
    assert hist['citation']==('candidate' if sid==ALL and i==3 else 'observed')
    result=[SUMMARY[sid][i-1]]
    for t in hist['steps']:
        run,n=t['run'],t['seq']
        x=read(root/'sprint8022'/run)[n]
        assert x['conn']==t['conn']=='c1' and not t['bound']
        assert x.get('expect_errno') is None and x.get('expect_rows') is None
        err=x['errno']
        diag=None if x['warnings'] is None else [w[:2] for w in x['warnings']]
        assert (diag or [])==([['Error',err]] if err else [])
        rows=x['rows']
        shape='无行集' if rows is None else f'形状={len(rows)}×{len(x["columns"])}'
        if rows==[]:shape+=' 成功零行'
        result.append(f'`{run}#{n}`(c1) 未绑定 errno={err} 诊断={json.dumps(diag,separators=(",",":"))} {shape}')
    return '；'.join(result)

# Full-line fingerprints apply only to the original overview. Recheck after rebuilding.
REVISIONS={
    "15.7-SHOW-ENGINE": {
        "f17d789ca786a995a8d7bef7da9854db24f1b9a3d16bb6df069e9b744361d517": "写明引擎名，再从 STATUS 和 MUTEX 中选一项。先确认已有 PROCESS 权限。仅统计输出形状，不保存状态正文。行数随引擎、采集条件和实例状态变化。",
        "c98876421bcf66839ebc139a54e7cd9444da2a1f6e88a00c0f3fb4ec9c39a4d2": "| engine_name | 存储引擎名 | 先用 SHOW ENGINES 核实可用性。仅在名称确实未知时设计 1286 对照 | 8.0.22 | 15.7.7.15 |",
        "27de0cfbfd418ddb997202751cebe8437aba3cdcbae829bf394c7ba0995e99e3": "| STATUS 或 MUTEX | 信息类型 | 必须且只能选择其一。R4 #16 省略后缀、#17 使用 STATUSX 均报 1064 | 8.0.22 | 15.7.7.15 |",
        "b2c56a3ac5cb1770f9ec99592214369214733931e16da9967cb64e44b3311791": "| 统计条件 | 影响 MUTEX 的观察结果 | 采集条件与等待情况分开记录。历史设置变化仅作背景 | 8.0.22 | 15.7.7.15 |",
        "91bbcbbc54d0f9b76db97d3f2e340c7cd6c9cde6253b09de06b2abfc67a1e129": "- 对比 MYISAM STATUS 的历史空集和名称未知时的报错。若清单中存在目标引擎，应另选未知名称。",
        "0348cba1b5853acf70b4271dc0be739fa3a63eb362dda898feaf3ca12f404103": "- 固定引擎名，只改 STATUS 或 MUTEX，核对三列与是否返回行。",
        "f40872359685b6acfe2ef23b1d0a2950e7b49ab10e659e5e373ec98571de8cc3": "- 将 INNODB STATUS 改为小写，比较列名、行数及空串标志，不比较动态正文。",
        "a476f46c8801be8e2ce4be64bfa1d259820e1eaef51e5d6ccf040b6bfd91edfd": "- 将既有采集条件作为背景，分开判断列结构与行数。",
        "00c83664c33d51c1c468612db3901ab06127d54d4a350680be3d1307ffca8fff": "- 受限调用只回查 B4 的脱敏形状与错误码。",
        "355e0c2e992b085eb9a902bcc3684138de777b625209b703750c2962b932a853": "- R4 #9、#13 的 INNODB STATUS 各一行。Name 是空字符串，Status 非空，正文不保留。",
        "15797ae198f3d497e54ed7e9d613f68a25119302847de13371c42b030c4d169f": "- R4 的五次 MUTEX 均成功返回零行。不能据此认定功能不可用或断言空集原因。",
        "dc84edbaf47a388ecde70511f28ef26897ed3137e960515d16d13cd7eef04879": "- 先判断语法是否完整，再区分未知名称和已知引擎的空集。",
        "857932160ee0828d2493cc46b1623bba6e3d68c44c9de0dde8e320af6898380d": "- R4 #12 的 PERFORMANCE_SCHEMA STATUS 有 243 行、243 个不同的 Name。该数字只描述这次采样。",
        "e45637ab7a41c5b8dbc573c9cbe7519bda4f456799c87258b3b60897bd7c50f1": "- R4 #14 的 MYISAM STATUS 成功返回零行，#15 的未知引擎报 1286。",
        "caf784703be9d676894ed398310b6b0da947c1c8c2c465609c95ddffa5c98cc0": "- R4 #27–29 的三次 1227 来自调用路径。直接语句的权限前提来自手册。",
        "c8a0a58d3d8980922de037e77ffdf8537aff1669a8528509f280cfa64b286191": "- G2 #43 为调用路径的成功样本。#44 的 NDB STATUS 在该环境报 1286。若 NDB 可用，跳过此负例。",
        "ea1997b45ab6032ca8101c8dbc01b8768974a154f7e74e72e5edf65d802ebd32": "| 引擎 | INNODB、PERFORMANCE_SCHEMA | MYISAM 历史零行 | 已确认的未知引擎名 | 依据当次清单选择样本 |",
        "1110973703312cd87a1204215b610b5a8947ae5d5ec120f1bb741cf4d92191d5": "| 信息类型 | STATUS 或 MUTEX | 更换关键字大小写 | 省略后缀、STATUSX | 引擎名与信息类型均必填 |",
        "67bc3c899964e7662cf6f90b1755a6152f4447e7e4ccb12c9f3a7aa0a2c1b6a3": "| 统计条件 | 条件稳定 | 成功零行 | 前后条件变化 | 变化时暂停比较，避免归因 |",
        "2aa0b50de4a708533fe1c931767cce3b3d803b18ed10a21feff5bd42fb2da845": "| 权限前提 | 已具备 PROCESS | B4 仅历史 | 无新增操作 | 调用结果不能证明直接语句错误码 |",
        "9b5d52eff13eb7a292c2fa3c3c95a7ad200cc27d33ca4c59a6063151ce0fce90": "| 输出规模 | 记录实际行数 | 成功零行 | 无结果集 | 区分空字符串、SQL NULL 与未采集 |",
        "e9b1910716750819bdbe4f278c9e401c15a8cba046a933d7074bc299d8c18a7c": "核对 Type、Name、Status 的顺序、是否返回行及空值类别。语法错误、未知名称和受限调用分开记载。",
        "8db85ee18289d4c55c5e74982284e392ef09b70263fee366f4ef595f882a1757": "-- 前提为已有 PROCESS 权限的隔离环境，无业务数据。",
        "f96c5e6b33aa03b11416e2d71feb8c9c6220e5e5221698681a2bd376b6debc1c": "-- 仅在本地核对形状，不回传或保存状态正文。",
        "89399874da1ed3d41e2e908027537705de179cf1776314367b94028d029bcc73": "- `` 15.7-SHOW-ENGINE#B4 `` · `` observed `` · 受限调用的脱敏历史与缺口",
        "fa464a676fad2e2014b85b4ec68d9c4cd5283f43ad0f16926a5877c59d3d9559": "- [15.7.7.15](https://dev.mysql.com/doc/refman/8.0/en/show-engine.html)　直接语句的权限前提、状态信息及互斥量统计的适用范围。"
    },
    "15.7-SHOW-ENGINES": {
        "4199a366073faacee994d484ffc12f95dc62c3fb3637644fd1be3925cadca6ed": "STORAGE 可省略。清单只反映当前实例，按 Engine 对齐。需要筛选时可改查 INFORMATION_SCHEMA.ENGINES。",
        "f7d9d85c5dd0beb9117863595e7e333eb84c129fd2a6945f524f964c90201237": "| Support | YES 支持，DEFAULT 为默认引擎，NO 不支持，DISABLED 支持但已禁用 | 仅凭 NO 不能还原具体构建过程。本次样本未见 DISABLED | 8.0.22 | 15.7.7.16 |",
        "ee1bead16eeffc3c17566cbf63c3ad6ac79095896abfc887dfa7dbc8e2ec5ee2": "- 普通写法附加 LIKE、WHERE、FROM 的历史错误均为 1064。带 STORAGE 的对应反例未测。",
        "56bb68fb8609adb9689d2916c4254edc7f55ee6f21642c48102e2e20752efa06": "- 以 Engine 为键对齐两种 SHOW 和系统表投影，忽略行序。",
        "621dbb20759d726918f72cee0fdc7a3189d32d8901ba21a6aac3f475790795b6": "- 按 Support 分组，比对当前各组的引擎名集合及计数。无匹配时区分空集和一行计数零。",
        "63bbd04427644f3b22ac735d87abf7035230f5fd44e007b166d1ed40027451eb": "- 与 INFORMATION_SCHEMA.ENGINES 的同次清单核对，前后名称或状态变化时暂停判定。",
        "67fefb20b98c379bb93505d47f42d3219e14ec5913eb24d5b3833f24bc9d57e8": "| Support 值 | YES、DEFAULT | NO、DISABLED | 状态变化 | 根据当前清单分类，不套用旧实例数量 |",
        "7e164ebd0160c71e6ac01ea67255ab23b2fcf33e30de53d035680ae9ffe5d864": "| 附加子句 | 无 | STORAGE 同义形式 | 普通形式 LIKE、WHERE、FROM | G1 #17–19 各报 1064，其他负例待核 |",
        "9c3df03cfa9630e3c0ff5e2b1309b16eb82a9694be35fee083998c50e390d97b": "| 输出对照 | 两种 SHOW 先查重，再按 Engine 比较六列 | 系统表含 COMMENT，G1 #20 主动省略它 | 键差、字段不一致 | 五列投影按 ENGINE 核双向键差与其余四列，保留 SQL NULL |",
        "08c2dd9f1732f45e2e3f5b401abae12071649c0afbef89a935865761af8ff5c8": "| 环境 | 当次清单 | 可见 DISABLED 或 NDB | 清单变化 | 不改变引擎或配置 |",
        "6554465f19ad07e2df850ca694d75a3f893e8084a0dd1a6fc100198f8d5b77a5": "分别查重后比较两种 SHOW 的六列。Comment 仅在本地比较相等性。与 G1 #20 相同的五列投影按 ENGINE 对齐，比较 SUPPORT、TRANSACTIONS、XA、SAVEPOINTS。",
        "5f19603732592c5381cd46adb032468d781aa9dfb2b068d171eac694f8d169cd": "-- 仅限清单可见且稳定的隔离环境。",
        "3f5c31f701da01a9a94bc678c02ed2ecbf3b63ccce818be87460b20510692307": "- [15.7.7.16](https://dev.mysql.com/doc/refman/8.0/en/show-engines.html)　两种写法、六列与可用状态的含义。"
    }
}
def revise(sid,line):
    if '\n' in line:
        return '\n'.join(revise(sid,s) for s in line.split('\n'))
    replacement=REVISIONS[sid].get(sha256(line.encode()).hexdigest())
    if replacement is not None:
        return replacement
    if sid==ONE and ONE+'#B4' in line and ' · ' in line and '受限调用的脱敏历史与缺口' not in line:
        return line.split(' · ')[0]+' · observed · 受限调用的脱敏历史与缺口'
    return line

def cases(sid,branches,count):
    assert count==len(SUMMARY[sid])
    result=[NOTES[sid],'先核已有 PROCESS 前提。' if sid==ONE else '先核清单可见范围。']
    for i in range(1,count+1):
        key=f'{sid}#B{i}'
        if key in GAPS:
            result.append(None)
        else:
            row=branches[key]
            result.append(row['next_check']+'\n\n**待补项**　'+row['gap'])
    return result
