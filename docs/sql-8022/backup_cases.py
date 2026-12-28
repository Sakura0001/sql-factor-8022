"""Reviewed text for the two backup lock topics. No database access."""
import re
DIGEST='d1a4fabecb1c27375d57c6442478cbdd7eda92004b3df071d26a0ac554eea309'
LOCK='15.3-LOCK-INSTANCE-FOR-BACKUP'
UNLOCK='15.3-UNLOCK-INSTANCE'
NOTES={
 LOCK:'B2 仅绑定 R1 的两次维护语句返回码与各自两行结果。普通表超时、临时表读回及事务边界须独立判断。',
 UNLOCK:'B2 只绑定 R1 第 11 步仍持锁的 c2 建表返回 0。其他连接、全部锁的释放和表结构均未绑定。B3 只留受限历史摘要。'}
HOME=['# MySQL 8.0.22 · 备份锁与解锁','',
 '10 分支。5 个待验、2 个带判据、2 个候选、1 个受限。7 组双连接设计均未执行。','',
 '[主题](index.jsonl) · [分支与历史](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E11R1/assessment.md)','']
CROSS=['## 联查','',
 '- [事务与表锁](../m1r1/README.md)　分开记录事务结束、表锁解锁和备份锁释放。锁等待前后由同一连接对同一目标重试。',
 '- [会话与诊断](../m2r1/README.md)　记录返回码及全部结果行后立即在原连接取诊断。维护结果中的 Error 行不等于语句直接报错。',
 '- [实例管理](../e10/README.md)　仅对照前提与风险。8.0.28 的日志清理限制不作为 8.0.22 的预期。']
RULE='以下文本按连接和结果分步判读，禁止整段串行执行。保留原诊断与实际结果，预期错误与意外错误分流。'
GAPS={LOCK+'#B5':'仅列 BACKUP_ADMIN 前提。两次释放观察无法证明权限边界。',
      UNLOCK+'#B5':'仅列所需权限前提，暂无历史。',UNLOCK+'#B3':'受限历史涉及备份锁与表锁两个不同场景。未绑定释放时序或一般性恢复结论。'}
HISTORY={}
def revise(sid,line):
    if line.startswith('- 持有 LOCK INSTANCE') and '8.0.28' in line:
        return '- 8.0.28 的日志清理限制不作为 8.0.22 判据。目标版本该场景未实测。'
    if line.startswith('- 15.3.5 手册未标注'):
        return '- 版本范围为 8.0.22。历史返回码与判据范围见本页复核入口。'
    if 'CONNECTION_ID(' in line:return '  - 前提　仅保留原历史的脱敏摘要。'
    if 'KILL' in line:
        if '#B3' in line:return line.rsplit(' · ',1)[0]+' · 仅脱敏历史'
        if line.startswith('| 会话终止'):return '| 会话结束 | 仅列手册语义 | 释放时序未绑定判据 | 8.0.22 | 15.3.5 |'
        if line.startswith('|'):return '| 释放路径 | 显式释放 | 会话结束仅留摘要 | 无复现计划 | 不外推 |'
        if line.startswith('- 用 '):return '- 分别核对非持有者释放、单方释放与最后一方释放。'
        if line.startswith('- '):return '- 会话结束的释放机制仅作手册说明，未绑定直接判据。'
        return '分别记录持锁者、执行者、返回码、结果集及释放后的同名重试。'
    if '前提' in line and 'root' in line:
        return '  - 前提　专用连接事先具备所需权限，权限差异另核。'
    if '#B5' in line:return line.rsplit(' · ',1)[0]+' · 仅权限前提'
    if '四种允许' in line or '两种允许' in line:
        line=re.sub(r'[两四]种允许','允许',line)
    return line.replace('root@localhost 已具备','已具备').replace('非 root 用户','权限不足场景').replace('未验证该行为','该行为待核')

def example(tag,text):
    name='e11r1_'+tag
    target='e11r1db.'+name
    intro,tail=text.split('-- 清理',1)
    closing=tail[tail.index('SET SESSION lock_wait_timeout = @'):]
    closing=closing.split('预期超时先诊断')[0]
    objects=re.findall(r'^CREATE (?:TEMPORARY )?TABLE e11r1db\.(\w+)\(',intro,re.M)
    names=sorted(set(objects))
    assert objects.count(name+'_new')==2 and objects[0]==name
    permanent=[n for n in names if not n.endswith('_tmp')]
    if tag=='b2':
        permanent.append(name+'_ren')
        closing=closing.replace('（d.t、','（'+target+'、')
        intro=intro.replace("SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA='e11r1db' AND TABLE_NAME IN ('e11r1_b2','e11r1_b2_ren');",
            "SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA='e11r1db' AND TABLE_NAME IN ('e11r1_b2','e11r1_b2_ren') ORDER BY TABLE_NAME;\nSELECT a FROM "+target+" ORDER BY a;")
    check=("SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA='e11r1db' AND TABLE_NAME IN ("+
           ','.join("'"+n+"'" for n in permanent)+");")
    intro=intro.replace('-- c1 与 c2 各自先', '-- 两个全新连接均无活动事务、无既有锁或临时表。隔离库独占。c1 先核零行匹配，否则停组。\n'+check+'\n-- c1 与 c2 各自先')
    retry=f'CREATE TABLE {target}_new(a INT) ENGINE=InnoDB;\nSHOW WARNINGS;'
    assert intro.count(retry)==2
    intro=intro.replace(retry,retry+'\nSELECT a FROM '+target+' ORDER BY a;',1)
    a,b=intro.rsplit(retry,1)
    intro=a+retry+'\nSHOW CREATE TABLE '+target+'_new;'+b
    if tag=='b2':
        for cmd in ('OPTIMIZE TABLE ','DROP TABLE ','TRUNCATE TABLE '):
            sql=cmd+target+';\nSHOW WARNINGS;'
            intro=intro.replace(sql,sql+'\nSELECT a FROM '+target+' ORDER BY a;',1)
    clean=['-- 正常路径。逐项确认归属和释放，成功创建后才清理。']
    if tag=='b3':
        clean.extend(['-- c2 临时对象','DROP TEMPORARY TABLE '+target+'_tmp;','SHOW WARNINGS;'])
    for n in reversed(permanent):
        if n.endswith(('_probe1','_ren')):continue
        owner='c1' if n==name or n=='e11r1_u2_new' else 'c2'
        clean+=['-- '+owner,'DROP TABLE e11r1db.'+n+';','SHOW WARNINGS;']
    clean+=['-- c1 核全部普通表残留计数为 0',check,'-- c1、c2 各自恢复，逐项和本连接原值比对']
    return (intro+'\n'.join(clean)+'\n'+closing+'\n\n'
        '按标注分步执行。每个目标先记返回和所有行，再由原连接立即 SHOW WARNINGS，随后读回。'
        '新建成功须核 SHOW CREATE TABLE 的目标名、列 a 和 InnoDB。意外结果立即停组，'
        '在原连接回滚本组未结束事务，双方各自释放本组仍持有的备份锁。仅清理可确认归属的实际对象，'
        '包括意外成功的创建或改名。无法确认则停止清理并记录残留。两连接分别恢复等待上限及自动提交并核原值。')

def cases(sid,branches,count):
    assert count==5
    result=[NOTES[sid],'各普通组使用独立空库和两条无活动事务的新连接，已满足 BACKUP_ADMIN 和对象权限。']
    for n in range(1,6):
        key=f'{sid}#B{n}'
        row=branches[key]
        scope=row['scope'].replace('仅列 bound 步骤','仅标注绑定的步骤构成判据')
        if key==LOCK+'#B5':scope=scope.replace('无步骤/','两步仅作背景/')
        row['scope']=scope
        if key in GAPS:
            assert row['citation'] in ('restricted','candidate')
            result.append(None)
        else:
            result.append(example(('b' if sid==LOCK else 'u')+str(n),row['next_check']))
    return result
