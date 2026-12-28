"""Review-only XA entry and end examples. All SQL remains text."""
import re

DIGEST='fbb5f0b6514f066ef3e7a033200db3d70c350e8920332299f7d005dd21223108'
START='15.3-XA-START'
END='15.3-XA-END'
NOTES={
    START:'XA BEGIN 是别名。xid 必填，gtrid、bqual 分别按字节核对。区分选项错误、长度错误和连接已有事务的情况。5 分支均未绑定判据。',
    END:'XA END xid 结束活动阶段。区分 IDLE、PREPARED 与最终决议。独立连接读回与 RECOVER 的观察范围不同。5 分支均未绑定判据。'}
HOME=['# MySQL 8.0.22 · XA START、XA BEGIN 与 XA END','',
      '2 主题、10 分支。5 个待验、5 个仅历史观察，未绑定判据。以下 SQL 仅供静态查阅。','',
      '[主题](index.jsonl) · [分支与历史](branches.jsonl) · [审查](../../../../reviews/breadth-8022/core-loop/E12R1/assessment.md)','']
CROSS=['## 联查','',
       '- [事务与锁](../m1r1/README.md)　F1/xa-basic #61–67 分开记录本地事务中申请 XA 和 XA 中开启本地事务的结果。',
       '- [会话诊断](../m2r1/README.md)　记录目标返回、完整行和同连接诊断，再由独立观察者读回。',
       '- [准备](../../tx/15.3-XA-PREPARE.md) · [恢复列表](../../tx/15.3-XA-RECOVER.md) · [提交](../../tx/15.3-XA-COMMIT.md) · [回滚](../../tx/15.3-XA-ROLLBACK.md)　关联主题按各页复核状态使用。']
RULE=('本组独占隔离实例、空库与所列 XID。连接初始无活动事务，autocommit=1。预检所用表不存在，'
      'RECOVER 只查已准备的分支，空集不能证明没有 ACTIVE 或 IDLE。只按原连接和明确归属收尾。'
      '意外结果停止当前路径，先保留诊断。状态已确认时，本地事务回滚，ACTIVE 先 END 成功再回滚，'
      'IDLE 或 PREPARED 按本组回滚路径处理，已决不再次决议。归属或状态未知则停止并报告。'
      '仅清理本组确认创建的对象，核残留。8.0.29 的分离行为不作为 8.0.22 预期。')
HISTORY={}
CONTEXT={
    START:[
        'xa-basic #34–36 单列 BEGIN 别名，历史使用 ONE PHASE。#6–13 与 #21–26 分别有提交后按键计数。',
        '本分支 45 条关联。xa-supp #19 的两行来自 c1 与 c2 的不同 bqual。#20 属于 B4。恢复显示值另见 xa-xid-forms #12–13。',
        'xa-basic #27、29–32 中 JOIN 失败，后续 END、ROLLBACK 不能当成有效分支已建立。RESUME 见 xa-recover2 #8、20。#28 未纳入本分支。',
        'xa-recover2 #35–36 前，c1 已在 #31–34 准备另一分支，不推断二进制 XID 非法。xa-supp #20 前 c1 已持有已准备分支，不能单独证明重复 XID。xa-basic #62 为 1400，#65 为 1399。',
        'xa-basic #68–71 对照 64 与 65 字节。xa-recover #41–42 是负 formatID 和过长 bqual。64 字节 bqual 与最大 formatID 的成功步骤在 B2。'],
    END:[
        'xa-supp #11 在 END 后为 []，#13 列出已准备分支。xa-basic #13、26 是 c1 的计数，未绑定跨连接可见性。',
        'xa-recover2 #7、15 为 1398，#9、16 普通 END 返回 0。xa-basic #29–31 另有无活动分支背景，撤销步骤不在本分支。',
        'xa-basic #44–45 在无活动分支时返回 1399。ACTIVE 错配待验。xa-states #7、10 是 IDLE 和 PREPARED 再次 END，xa-basic #58 是活动阶段 DDL。',
        'xa-xid-forms #12、18、23 是原始恢复行。CONVERT XID 的显示另见 START B2，未纳入本分支。',
        'xa-basic #53 是 IDLE 直接提交，xa-states #16、18、23 分别是在 ACTIVE、IDLE、PREPARED 尝试 ONE PHASE。#24 保留 z4 行。']}

def revise(sid,line):
    if '非 InnoDB 引擎下 XA END 的行为' in line:
        return line.split('未测')[0]+'补充观察 F1/xa-basic #72–75 中 MEMORY 写入及 END、ROLLBACK 返回 0，未在这四步核对最终行。'
    if line.startswith('- 同一连接内不能与本地事务并存'):
        return '- 同一连接中，本地事务内 XA START 观察到 1400，XA 活动阶段 START TRANSACTION 观察到 1399。'
    if line.startswith('- 15.3.8.1 手册未标注'):
        return '- 仅按 8.0.22 历史步骤说明，新增对照未运行。'
    if line.startswith('- 把分支状态由 ACTIVE'):
        return '- 分别观察 IDLE、PREPARED、无活动分支与 ACTIVE 下 XID 错配，记录实际返回与状态。'
    if line.startswith('XA END 是否成功'):
        return '按原连接核对 XA END 返回码、后续状态、XA RECOVER 的四列和独立观察者读回。'
    return (line.replace('不匹配或不存在时报 1399（NON-EXISTING）或 1397','无活动分支的历史 END 返回 1399，ACTIVE 错配待验')
            .replace('未知 xid（1399 NON-EXISTING）','无活动分支时 END 未知 xid（观察到 1399）')
            .replace('8.0.22 仍按默认数据库过滤','8.0.22 的复制过滤行为另核')
            .replace('且不改变分支状态','随后普通 END 成功').replace('且不改变状态','后有普通 END 成功的观察'))

def observer(text):
    """Tag the reader and writer explicitly. Never infer c2 visibility from c1."""
    text=text.replace('c1 行不可见','由 c2 判断行可见性')
    text=text.replace('-- c1 读回（按键）\nSELECT COUNT(*) FROM e12db.e12_end WHERE a=1;\n','')
    lines=[]
    for line in text.splitlines():
        if line.startswith('SET SESSION '):
            continue
        if line.startswith('-- c2 观察者设置'):
            line='-- c2 只核前提，须为新连接、autocommit=1、READ COMMITTED，不符则停止'
        if line.startswith(('XA ','CREATE TABLE ','DROP TABLE ','INSERT INTO ','SELECT COUNT(*) FROM information_schema.')):
            lines.append('-- c1')
        if line.startswith('SELECT COUNT(*) FROM e12db.'):
            lines.append('-- c2 独立观察')
        lines.append(line)
    return '\n'.join(lines)

def cases(sid,branches,count):
    assert count==len(CONTEXT[sid])==5
    out=[NOTES[sid],'xid = gtrid [, bqual [, formatID]]。gtrid 必填。']
    for i,context in enumerate(CONTEXT[sid],1):
        row=branches[f'{sid}#B{i}']
        assert not row['criteria_steps']
        history=row['scope'].split('历史步骤 ',1)[1]
        row['scope']='仅历史观察，未绑定判据。'+context+' 历史步骤 '+history
        text=row['next_check']
        if sid==START and i==1:
            text=text.replace('START 失败则按无 XA 状态收尾','意外失败停组并核实际状态')
            text=text.replace("XA PREPARE 'e12_b1b';\nSHOW WARNINGS;", "XA PREPARE 'e12_b1b';\nSHOW WARNINGS;\nXA RECOVER;\nSHOW WARNINGS;")
        if sid==START and i==2:
            text=text.replace('每形式独占新 XID、独立建表与读回','每组保留独立 XID，共用本场景新建的基表')
            text=text.replace('预检 e12_t、e12_gx 等 XID 仅本组','预检表 e12_t 未占用，所有 XID 仅本组使用')
            text=text.replace('-- 组1：三段文本','SELECT a FROM e12db.e12_t ORDER BY a;\n-- 组1：三段文本')
            text=text.replace('-- c1 清理本组表','-- c1 核本组不再有已准备分支，基表仍只有 1\nXA RECOVER;\nSHOW WARNINGS;\nSELECT a FROM e12db.e12_t ORDER BY a;\n-- c1 清理本组表')
            text+='\n\n组 6 的观察目标为两条 (7,6,6,data)，data 分别为 e12_gxe12_bx 与 e12_gxe12_by。按字节拆分，不以返回顺序匹配。'
        if sid==START and i==4:
            text=text.replace("XA ROLLBACK 'e12_unknown';\nSHOW WARNINGS;\n",'')
        if sid==END and i in (1,5):
            text=observer(text)
        if sid==END and i==3:
            text=text.replace('、COMMIT/ROLLBACK 未知 XID 1397（各按实际记录，不泛化）','')
            text=text.replace('DDL 在 XA 外','仅组 3 的负例在 ACTIVE 内，其余 DDL 在 XA 外')
            text=text.replace('预期待验；原 XA 保持','待验，先核状态，仅在原分支仍 ACTIVE 时才继续 END')
            text=text.replace('DROP TABLE IF EXISTS e12db.e12_ddl;\nSHOW WARNINGS;\n','')
            text=text.replace('意外创建 e12_ddl 时确认归属后删除并记录','意外创建则停止正常路径，核状态和归属后单独清理并记录')
        if sid==END and i==5:
            text=text.replace('ACTIVE 时 COMMIT ONE PHASE 1399，随后 END/ROLLBACK','ACTIVE 时 COMMIT ONE PHASE 1399，随后 END，p2 单阶段提交，p3 回滚')
        out.append(text+'\n\n'+RULE)
    return out
