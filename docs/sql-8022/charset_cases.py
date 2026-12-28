"""Review of 8.0.22 charset settings and metadata. Only read local snapshots."""
import hashlib
import json
import re

DIGEST='aa21a7b273c26efae6737984409c6b45ed73126d63a680e58bd98abd59521aad'
SOURCE='sprint8022/work/evidence/R4/charset-collation.json'
SHA='a5461f2ad02b6bc6cbd12e7d59df15a195515b01e6c54a1461221d0a4e6369af'
SET='15.7-SET-CHARACTER-SET'
CS='15.7-SHOW-CHARACTER-SET'
CO='15.7-SHOW-COLLATION'
NOTES={
 SET:'分开检查 client、connection、results 和 collation_connection。DEFAULT 对照须先读到不同的前值。前后相同不能证明设置生效。',
 CS:'快照有 41 个字符集，4 列。按 Charset 匹配，COUNT 返回的一行 0 与空结果不同。权限范围未验证。',
 CO:'快照有 272 个排序规则，7 列。按名称与 Id 交叉校验。元数据的匹配行为不能用目标排序规则的 Pad_attribute 推断。'}
RULE=('目标 MySQL 8.0.22。记录构建、sql_mode 和会话初态。数量与显示名仅针对引用快照，其他构建先比对清单。'
      '先记录每条目标语句的返回、列和完整行，再在同一连接立即读诊断。预期负例单独判定，非预期差异立即停止。'
      'SET 使用无事务专用新会话，仅向服务器发送 ASCII 语句，读回后释放，不回池。SHOW 只读，无对象清理。')
HISTORY={}
SUMMARY={
    SET:['G1/set_show #21 当前库为 latin1。#23、27 两次读回相同。#32 仅记录设置的返回。',
         'G1/set_show #28 返回 0，#29 四变量与前值 #27 相同，不能说明发生变化。',
         'G1/set_show #30 返回 1115，未绑定设置残留检查。',
         'G1/set_show #22、23、32 是 SET CHARACTER SET 路径，SET NAMES 对照另验。'],
    CS:['R4 #4 全量 41 行。按字符集名比对。LIKE 及别名逐条见下。',
        'R4 #9、10、11 分别 15、4、0 行。未知列 1054 与语法 1064 分开。',
        'R4 #12–15 返回 1064，不能视为空集。',
        'supp #29 是一行计数 0，G2 #50 是一行计数 41。完整四列等价性未绑定。'],
    CO:['R4 #20 全量 272 行，#21 前缀 75 行，#33 字面后缀 41 行。模式见 #3。受限背景只记脱敏范围。',
        'supp #16 是大写 UTF8MB4_BIN 的等号匹配，1 行。is #6、7 分别为计数 49、匹配 49 行。is #14–16 的 WHERE 结果依次为 0、1、1 行。',
        'R4 #31、32、34 均为 1064。合法基线另列。',
        'is #3 给出七列。supp #27、28 使用 CHARSET_NAME 返回 1054。完整属性比对待验。']}
GAPS={SET+'#B5':'原卡列出 ucs2、utf16、utf32 等客户端限制候选。无关联步骤，错误码和设置残留未验。',
      CS+'#B5':'仅有过程调用返回 41 行的历史。直接查询与权限差异未验证。',
      CO+'#B5':'仅有过程调用返回 272 行的历史。直接查询与权限差异未验证。'}
HOME=['# MySQL 8.0.22 · 字符集与排序规则','',
      '**[全量 JSON](inventory.json)**　charsets 按 Charset 查 41 条，collations 按 Collation 查 272 条，每条保留原列名与字段类型。按 Id 查阅时使用 by_id 中的十进制字符串键取得名称。','',
      '[原始快照](../../../../'+SOURCE+') 的 steps 按 seq 字段值定位，4 为 SHOW CHARACTER SET，20 为 SHOW COLLATION。读取 columns 和 rows，不以 seq 当数组下标。','',
      '快照含 41 个默认项，逐个核对字符集名称及默认排序规则名称。PAD SPACE 222 条，NO PAD 50 条。utf8mb4 有 75 条，其中 NO PAD 49 条。utf8 有 28 条。','',
      'R4/charset-collation #16 字符集总数为 41，#21 前缀 utf8mb4 命中 75 行，#33 字面后缀 _bin 命中 41 行。补充运行 charset-collation-supp #29 只统计 utf8mb3，返回一行计数 0。','',
      '这两个 SHOW 快照已作内部比对。INFORMATION_SCHEMA 全字段等价性待验。比对时分别按名称和 Id 检查缺失、重复、双向差集，再核同键全部属性。NULL、空串与缺列分开。','',
      '[主题索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E15R1/assessment.md)','']
CROSS=['## 联查','',
       '- [SET NAMES 与诊断](../m2r1/README.md)　库默认与客户端声明分开核对。','',
       '三个主题共 15 分支，14 observed、1 candidate。105 次原引用，95 个步骤，均无绑定判据。12 个独立对照仅为文档设计。']
def inventory(root,target):
    raw=(root/SOURCE).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA:
        raise ValueError('字符集原快照已变化，请重新核对')
    steps={s['seq']:s for s in json.loads(raw)['steps']}
    def keyed(seq,n):
        s=steps[seq]
        assert all(len(row)==len(s['columns']) for row in s['rows'])
        items={row[0]:dict(zip(s['columns'],row)) for row in s['rows']}
        assert s['errno']==0 and len(items)==len(s['rows'])==n
        return items
    cs,co=keyed(4,41),keyed(20,272)
    ids={str(v['Id']):name for name,v in co.items()}
    assert len(ids)==272 and set(cs)=={v['Charset'] for v in co.values()}
    assert sorted((k,v['Default collation']) for k,v in cs.items())==sorted(
        (v['Charset'],k) for k,v in co.items() if v['Default']=='Yes')
    data={'version':'8.0.22','scope':'observed_snapshot','source':SOURCE,'sha256':SHA,
          'seq':{'charsets':4,'collations':20},'charsets':cs,'collations':co,'by_id':ids}
    p=target/'inventory.json'
    assert p.resolve()==p
    body=json.dumps(data,ensure_ascii=False,indent=2)+'\n'
    if not p.exists() or p.read_text()!=body:p.write_text(body)

def revise(sid,line):
    if line.startswith('| 权限与客户端'):return '| 客户端限制 | 原卡候选 | ucs2、utf16、utf32 等 | 未验证 | 不推断错误码 |'
    if line.startswith('| 权限'):return '| 可见范围 | 调用返回 | 直接查询 | 权限差异 | 仅为历史观察 |'
    if '#B5 ' in line and sid!=SET:return line.rsplit(' · ',1)[0]+' · 仅过程调用行数'
    if '无特殊权限' in line or 'DEFINER' in line or '非 root' in line:return '- 权限差异未验证。'
    if line.startswith('- 8.0.22 实测默认行序'):return '- 不依赖默认行序，按名称和 Id 比对。'
    if line.startswith('- 8.0.22 实测：CHARACTER SET'):return '- 当前库默认 latin1 时观察到 client 与 connection 不同。DEFAULT 前后相同的历史不能证明其效果。'
    if line.startswith('- 与字符串比较用例'):return '- 按目标列排序规则另测字符串比较。元数据名称匹配是独立问题。'
    if line.startswith('| LIKE ') and sid==CO:return "| LIKE 'pattern' | 匹配排序规则名 | %、_ 与转义见对照。顶层 LIKE 尾空格另验 | 8.0.22 | 15.7.7.4 |"
    return line.replace('不存在 utf8mb3','本次清单未显示 utf8mb3').replace('utf8mb3（8.0.22 不存在）','utf8mb3（本快照未显示）')

def cases(sid,branches,count):
    assert count==5
    result=[NOTES[sid],'[查看 41 个字符集和 272 个排序规则](../inventory.json)。历史计数只用于该快照。']
    for n in range(1,6):
        k=f'{sid}#B{n}'
        b=branches[k]
        if n==5:
            refs=re.findall(r'\x60(work/evidence/[^\x60]+#\d+)\x60\((c\d+)\)：errno=(-?\d+)',b['scope'])
            assert len(refs)==(0 if sid==SET else 4)
            b['scope']='原卡候选，无历史步骤。' if sid==SET else '仅脱敏历史。'+' '.join(
                f'\x60{ref}\x60({conn}) errno={code}' for ref,conn,code in refs)
            result.append(None)
            continue
        b['scope']=SUMMARY[sid][n-1]+' 历史步骤 '+b['scope'].split('历史步骤 ',1)[1]
        s=b['next_check']
        if sid==CS and n==4:
            s=s.replace('utf8/utf8mb4 各 2 行','utf8 与 utf8mb4 合计 2 行，两份结果各 2 行')
        if sid==CO and n==1:
            s=s.replace(r'%\\_bin',r'%\_bin')
        if sid==CO and n in (2,4):
            stmt="SELECT COUNT(*) FROM information_schema.COLLATIONS WHERE CHARACTER_SET_NAME='utf8mb4' AND PAD_ATTRIBUTE='NO PAD';"
            assert stmt in s
            s=s.replace(stmt,stmt+"\nSHOW WARNINGS;\n-- 对照同一条件的 49 行，逐行比对另列。\nSHOW COLLATION WHERE Charset='utf8mb4' AND Pad_attribute='NO PAD';\nSHOW WARNINGS;")
        if sid==SET and n==2:
            s='同库、同配置。基准与实验均核 connection 和 collation_connection 等于库默认，client 和 results 分别对照基准的实际值。'+s
        if sid!=SET:
            s=s.replace('均非 0 行/过滤','均为语法错误，无可用结果集')
        # Avoid overwriting the preceding statement's diagnostics with a second read.
        s=s.replace('SHOW WARNINGS;\nSHOW WARNINGS;','SHOW WARNINGS;')
        result.append(s)
    return result
