"""Review adapter for MySQL 8.0.22. Only transform static text."""
import re
from xa_entry_cases import RULE

DIGEST='77b707c4bde2dbcb0f7afa3a118fc826bf49952b90326463df2b2f94232a38cc'
PRE='15.3-XA-PREPARE'
REC='15.3-XA-RECOVER'
NOTES={
 PRE:'仅 B6 有 7 个判据，4 个只核返回码，3 个只核计数。其两条路径均未执行 PREPARE，不能用来证明两阶段准备成功。B3 只保留脱敏历史。',
 REC:'XA RECOVER 不带 xid。CONVERT XID 改变 data 的显示。空集、无结果集和客户端解码失败分开记录，五个分支均无绑定。'}
HOME=['# MySQL 8.0.22 · XA PREPARE 与 XA RECOVER','',
      '11 分支，175 条关联，135 个不同步骤。9 个普通对照仅为文本，受限历史与权限缺口单列。','',
      '[主题](index.jsonl) · [分支与历史](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E13R1/assessment.md)','']
CROSS=['## 联查','',
       '- [XA START 与 XA END](../e12r1/README.md)　恢复行依次核对 formatID、gtrid_length、bqual_length 和 data。省略 formatID 时用 1，长度按原始字节计算。',
       '- [事务](../m1r1/README.md) · [诊断](../m2r1/README.md)　IDLE 与 PREPARED 的状态观察和最终按键读回分开。客户端解码失败不能当作服务端空集。',
       '- [提交](../../tx/15.3-XA-COMMIT.md) · [回滚](../../tx/15.3-XA-ROLLBACK.md)　关联主题以各页标记为准。']
GAPS={PRE+'#B3':'受限的会话状态变化和连接归属。没有绑定一般性释放或决议判据，不设计操作。',
      REC+'#B5':'仅列 XA_RECOVER_ADMIN 权限前提。CONVERT XID 同样需要该权限。未验证权限不足、可见范围和副本差异。'}
HISTORY={}
SUMMARY={
 PRE:['三条独立路径按原始读回分别为 1、0、1。未绑定跨连接可见性。',
      'xa-basic #44–47 分开无活动时 END/PREPARE 的 1399 与 COMMIT/ROLLBACK 的 1397。ACTIVE 和 PREPARED 下的 PREPARE 另看对应步骤。',
      '受限历史。xa-recover2 #28 与 #29 分属 c2、c1，返回分别为 1397、0。其他运行有会话变化背景，不能拼接或推导一般规则。',
      'xa-hex-xid #8、14、17 为客户端解码失败并记录重连。#15 两行只属原历史。同一连接标签不保证物理会话延续。',
      'xa-recover2 #35、36 发生在已有已准备分支的背景。xa-hex-xid #12 准备的是 0x00，#13 针对不同 XID 返回 1399。',
      'R2 #6、8、11、13 仅绑定 errno=0，#8 的 1196 只作诊断。#9、17、18 仅绑定计数 [[1]]，不能确定具体留存值。F1 #83 仅观察。两条路径均未使用 PREPARE。'],
 REC:['xa-basic #25 在 x2 单阶段提交之后。xa-supp #11 为 END 后空集，#19 为双分支。无行不排除 ACTIVE 或 IDLE。',
      'xa-hex-xid #8、14、17 为客户端解码失败，转换显示见 #9、15。转换结果与普通结果按各自记录解释。',
      'g4 和 64 字节 bqual 共 66 字节。formatID 上界只核历史给出的单点。位字面量输出见 xa-xid-forms #18。',
      'xa-states #23 的 ONE PHASE 在 PREPARED 状态下失败，#24 仍有行。#25–26 属于 B1。xa-basic #25 为另一运行的空集。',
      GAPS[REC+'#B5']]}

def revise(sid,line):
    if line.startswith('- 15.3.8.1 手册未标注'):return '- 目标为 8.0.22，文档中的新对照均未执行。'
    if line.startswith('- PREPARED 分支不能由'):return '- 跨连接场景只记受限历史，单例 1397 不作普遍判据。'
    if line.startswith('只能对 IDLE'):return 'XA PREPARE 要求对应分支处于 IDLE。准备后由原连接处理本组分支。8.0.29 的分离语义不适用于目标版本。'
    if '#B3 ' in line and sid==PRE and 'restricted' in line:return line.rsplit(' · ',1)[0]+' · 仅受限历史摘要'
    if '#B5 ' in line and sid==REC and 'candidate' in line:return line.rsplit(' · ',1)[0]+' · 仅权限前提'
    if 'CONNECTION_ID(' in line:return '  - 前提　仅核对已有脱敏范围。'
    if '需要能以非 root' in line:return '  - 前提　XA_RECOVER_ADMIN。权限差异待核。'
    if line.startswith('- xa_detach_on_prepare'):return '- 8.0.29 的分离语义排除。F1/_selfcheck #4 在目标版返回 1193。'
    if 'KILL' in line:
        if line.startswith('|'):return line.replace('被 KILL 后由其他连接提交、客户端重连后分支仍在','受限历史单列').replace('刚被 KILL 会话的分支','会话变化的历史观察').replace('发起会话已被 KILL 的分支','受限历史摘要')
        if '未测' in line:return line.split('未测')[0]+'未测：会话异常后的恢复范围。'
        return '- 会话变化只保留脱敏历史，普通对照由原连接处理自有分支。'
    if 'PREPARED' in line and '其他 XA 语句' in line:
        return '- 已准备状态下，历史部分 START、END、重复 PREPARE 与写入返回 1399。RECOVER 及本分支决议须分别判断。'
    if line.startswith('| 分支状态') and sid==PRE:
        return '| 分支状态 | IDLE 准备 | 已准备后重复准备 | ACTIVE 或无活动时尝试准备 | 已有 1399 观察，按上下文分列 |'
    if line.startswith('XA PREPARE 是否'):return '分别核对准备状态、恢复列表四列、原连接决议和最终行，不从单个返回码推断全部结果。'
    return line.replace('本轮以 root 执行，未测权限不足分支','权限不足分支待核').replace('XA_RECOVER_ADMIN（root）','XA_RECOVER_ADMIN')

def design(sid,i,text):
    intro,body,end=text.split('```')
    assert body.startswith('sql\n')
    if (sid,i)==(PRE,1):
        intro=intro.replace('按 ACTIVE/已决实际状态收尾','停组并核实 IDLE 或实际状态')
        body=body.replace('SELECT a FROM e13db.e13_b1 ORDER BY a;', 'SELECT COUNT(*) FROM e13db.e13_b1 WHERE a=13;\nSELECT a FROM e13db.e13_b1 ORDER BY a;')
    if (sid,i)==(PRE,4):
        pair='XA RECOVER;\nSHOW WARNINGS;\nXA RECOVER CONVERT XID;\nSHOW WARNINGS;'
        assert body.count(pair)==2
        body=body.replace(pair,'XA RECOVER CONVERT XID;\nSHOW WARNINGS;\n-- 仅在可保留原始字节且连接正常时继续。若客户端解码或连接异常，立即停组，禁止在新连接延续原计划。\nXA RECOVER;\nSHOW WARNINGS;')
        body=body.replace('DROP TABLE e13db.e13_b4;', 'SELECT a FROM e13db.e13_b4 ORDER BY a;\nDROP TABLE e13db.e13_b4;')
        intro+='两组均已确认回滚后，预期空表。\n'
    if (sid,i)==(PRE,6):
        body=body.replace('此处只证明本组行 5','仅待验设计预期剩下 5')
    if (sid,i)==(REC,1):
        intro=intro.replace("[0,6,0,'e13_r1']","[1,6,0,'e13_r1']").replace('a=1、a=2 读到 0','a=1 读到 0，a=2 是从未写入的空白对照')
        body=body.replace("[0,6,0,'e13_r1']","[1,6,0,'e13_r1']")
        intro+='省略 formatID 时取 1。只有第一条完成准备时先核单行，两条均准备后再核无序集合。\n'
    observer='c3' if (sid,i)==(REC,1) else 'c2'
    result=['sql','-- 未执行。仅独占隔离实例，本组独占 XID，预检表名未占用。目标先记录完整返回与行，再在原连接立即诊断。']
    for line in body.splitlines()[2:]:
        if line.startswith(('SET SESSION ','-- c2 观察者设置','-- c3 观察者设置')):continue
        if line.startswith('SELECT @@SESSION'):
            result.append('-- '+observer+' 仅核新观察连接，无活动事务、无旧快照，autocommit=1 且 READ COMMITTED，不满足则停止')
        elif line.startswith('SELECT ') and 'information_schema' not in line:
            result.append('-- '+('c1 本组读回' if sid==PRE and i in (4,6) else observer+' 独立观察'))
        elif line.startswith(('XA ','CREATE TABLE ','DROP TABLE ','INSERT INTO ','SAVEPOINT ','ROLLBACK ','SELECT COUNT(*) FROM information_schema')):
            result.append('-- '+('c2' if (sid,i)==(REC,1) and "'e13_gx'" in line else 'c1'))
        result.append(line)
    return intro+'```'+'\n'.join(result)+'\n```'+end+'\n\n'+RULE

def cases(sid,branches,count):
    assert count==len(SUMMARY[sid])
    result=[NOTES[sid],'观察恢复列表须事先满足 XA_RECOVER_ADMIN，普通组仅在隔离环境按标注的连接分步判读。']
    for n,summary in enumerate(SUMMARY[sid],1):
        key=f'{sid}#B{n}'
        row=branches[key]
        if row['citation']=='restricted':
            # Only retain identifiers and codes for restricted references.
            refs=re.findall(r'`(work/evidence/[^\x60]+#\d+)`\((c\d+)\)：errno=(-?\d+)',row['scope'])
            assert len(refs)==30
            row['scope']=summary+' '+' '.join(f'`{ref}`({conn}) errno={code}' for ref,conn,code in refs)
        elif row['citation']=='candidate':
            row['scope']='无关联步骤。仅保留权限前提和缺口。'
        else:
            row['scope']=summary+' 历史步骤 '+row['scope'].split('历史步骤 ',1)[1]
        if sid==REC and n==1:
            row['scope']=re.sub(r'(`work/evidence/F1/xa-kill.json#(?:10|17)`[^\x60]+)`XA [^\x60]+`',r'\1受限背景动作',row['scope'])
        result.append(None if key in GAPS else design(sid,n,row['next_check']))
    return result
