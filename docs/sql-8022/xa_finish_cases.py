"""Offline XA documentation. Keep reviewed evidence independent of new designs."""
import re
from xa_entry_cases import RULE

DIGEST='55d802c6c49d8696b36f0af12e50c385412ad05492bead7ac823802e8e5d6fd7'
C='15.3-XA-COMMIT'
R='15.3-XA-ROLLBACK'
NOTES={C:'普通 XA COMMIT 用于 PREPARED。ONE PHASE 的成功路径从 IDLE 开始。恢复列表和逐键读回分别核对。五个分支均无绑定。',
       R:'区分 ACTIVE、IDLE、PREPARED 和已决分支。单独核对非事务引擎的实际行值与 1196 警告。五个分支均无绑定。'}
HOME=['# MySQL 8.0.22 · XA COMMIT 与 XA ROLLBACK','',
      '10 个分支，174 次引用，123 个不同步骤。7 组新增示例都未运行。历史有 9 步设置了行值预期，当前分支未绑定这些判据。','',
      '[主题](index.jsonl) · [分支与历史](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E14R1/assessment.md)','']
CROSS=['## 联查','',
       '- [开始与结束](../e12r1/README.md) · [准备与恢复](../e13r1/README.md)　RECOVER 仅列已准备分支，四列分别为 formatID、gtrid_length、bqual_length 和 data。长度按原字节核对。',
       '- [事务](../m1r1/README.md) · [诊断](../m2r1/README.md)　先保留返回和完整结果，再由原连接立刻读取诊断。观察连接只读本组数据。']
GAPS={C+'#B4':'仅保留受限历史。会话变化与连接归属没有一般判据。',
      C+'#B5':'12 条背景引用。非事务表提交和保存点的最终值未单独验证。',
      R+'#B5':'仅保留脱敏观察。未验证会话变化和分支归属，不设计操作。'}
HISTORY={}
SUM={
    C:['xa-basic #13、20 分别按键计数。#83 只核两键合计，#86–88 实际回滚。',
       'xa-states #16、18、23 的 ONE PHASE 返回 1399、0、1399。#24 仍有 z4，#25 回滚，#26 空集归 ROLLBACK B1。xa-basic #25 是 x2 单阶段提交后空集，#53 在 IDLE 普通提交返回 1399。',
       'xa-basic #44、46、47 无活动时 END、COMMIT、ROLLBACK 分别返回 1399、1397、1397。#50 在 ACTIVE 提交返回 1399。其他连接仅列历史返回。',
       '会话变化仅作脱敏历史，连接标签相同不能证明同一物理连接。2006 属于连接异常。',
       'xa-basic #72–75 是非事务表回滚，1196 仅为警告。#76–83 保存点组只核合计，未绑定最终键。'],
    R:['xa-recover2 #12、18 分别核键 1、2。xa-states #25–26 是回滚后空集，#29 ACTIVE 回滚返回 1399，#32 键 5 计数为 0。',
       'xa-basic #51、54、56 分别观察 ACTIVE、正常和重复回滚。xa-hex-xid #12 准备 0x00，#13 针对不同 XID 返回 1399，#16 仅回滚 0x00。上下文 #15 有两行，不能推导只有一个已准备分支时的错误码。',
       'xa-basic #75 的 1196 不证明 MEMORY 最终行值。xa-recover2 #12 的 0 只限该表和键 1。另一批 R2 判据不迁移。',
       'xa-hex-xid #17 是客户端解码失败且记录重连，无可用结果。空集另计。64 字节 bqual 与 g4 合计 66 字节。',
       '连接归属和状态变化仅保留历史返回，不能外推。']}

def revise(sid,line):
    if line.startswith(('不带 ONE PHASE','可回滚 IDLE')):return NOTES[sid]
    if line.startswith('| xid |'):return '| xid | gtrid [, bqual [, formatID ]] | 必填。无活动且未知时观察到 1397。1399 要结合当前状态判断 | 8.0.22 | 15.3.8.1 |'
    if line.startswith('| 分支状态'):return '| 分支状态 | IDLE、PREPARED | 二进制 xid | ACTIVE、已决、未知 | 逐项记录状态、错误与可见行 |'
    if line.startswith(('| 提交会话','| 执行会话')):return '| 会话 | 原连接处理 | 独立观察者只读 | 连接变化时停止 | 仅保留受限历史 |'
    if line.startswith('| 事务内容'):return '| 事务内容 | InnoDB 写入 | 保存点 | 把准备当作提交 | 非事务表单列读回 |'
    if line.startswith('- 15.3.8.1 手册'):return '- 目标 8.0.22，新增设计未执行。'
    if line.startswith('- 8.0.22 实测持有'):return '- xa-hex-xid #13 的 1399 只代表该历史现场。'
    if line.startswith(('- xa_detach','- 8.0.28')):return '- 8.0.29 的分离行为排除。'
    if line.startswith('XA COMMIT 是否'):return '按分支核提交路径、返回与诊断、恢复行和最终键值。'
    if ('#B4 ' in line and sid==C) or '#B5 ' in line:return line.rsplit(' · ',1)[0]+' · 仅历史与缺口'
    if 'CONNECTION_ID(' in line or ('KILL' in line and '前提' in line):return '  - 前提　只保留历史背景。'
    if 'KILL' in line or '发起会话存活' in line:return '- 连接变化只保留受限历史，不作新操作。'
    return line

def design(sid,n,s):
    s=s.replace('SET SESSION autocommit=1;\nSET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;',
                '-- c2 只核对初态。预期 1 和 READ-COMMITTED，不符即停。')
    s=s.replace('-- c1 清理','-- c1 清理后残留计数预期 0。\n-- c1 清理')
    if sid==C and n==2:
        s=s.replace('回滚前 RECOVER 有行','回滚前 RECOVER 单行 [1,6,0,\'e14_a3\']')
    if sid==R and n==2:
        s=s.replace('预测待验（可能 1399 或 1397','预测拒绝，记录实际错误码及诊断，不限定唯一错误码（可能 1399 或 1397')
        s=s.replace('CONVERT 记录本组分支','CONVERT 预期单行 [1,1,0,\'0x00\']，记录本组分支')
    if sid==R and n==4:
        rollback="XA ROLLBACK X'7831';\nSHOW WARNINGS;"
        reads="XA RECOVER;\nSHOW WARNINGS;\nXA RECOVER CONVERT XID;\nSHOW WARNINGS;"
        assert rollback+'\n'+reads in s
        s=s.replace(rollback+'\n'+reads,reads+'\n'+rollback)
        s=s.replace('普通 RECOVER 可能 -1（记录重连，不当服务端错误/空集）','普通结果预期 [1,3,0,原始字节 00 78 FF]')
        s=s.replace('预期可能 -1（客户端解码失败伴重连、无结果，非 []）','预期 [1,3,0,原始字节 00 78 FF]，解码失败或连接变化立即停止')
    s=s.replace('\nXA RECOVER;\nSHOW WARNINGS;\n-- c1 清理后','\n-- c1 最终恢复列表预期为空。\nXA RECOVER;\nSHOW WARNINGS;\n-- c1 清理后')
    return s

def cases(sid,branches,count):
    assert count==5
    result=[NOTES[sid],'恢复列表要求 XA_RECOVER_ADMIN。预先确认无遗留分支，专用 c1 按本组步骤处理，c2 仅观察。示例按组独立，不跨组复用现场。']
    for i,summary in enumerate(SUM[sid],1):
        key=f'{sid}#B{i}'
        row=branches[key]
        raw=row['scope'].split('历史步骤 ',1)[1]
        parts=re.split(r'(?=\x60work/evidence/)',raw)
        kept=[]
        for item in parts:
            if not item:continue
            if key in GAPS or 'xa-kill.json' in item or (sid==C and i==3 and 'xa-recover2' in item):
                item=item.split('；',1)[0]+'；'
            kept.append(item)
        row['scope']=summary+' 历史步骤 '+''.join(kept)
        result.append(None if key in GAPS else design(sid,i,row['next_check']))
    return result
