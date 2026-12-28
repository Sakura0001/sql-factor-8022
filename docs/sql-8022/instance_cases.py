"""Static classification only. No executable instance management examples."""
import re
DIGEST='29c5bbfd6214ffe8f830db2fe702a124bc4b86730d0c6d65590058a614a095e7'
SID='15.1-ALTER-INSTANCE'
NOTES={SID:'4 个观察分支、1 个无历史候选。5 步均无判据绑定。成功码只指语句返回，状态、持久化和跨连接效果待核。'}
HOME=['# MySQL 8.0.22 · 实例管理','',NOTES[SID],'',
      '[主题](index.jsonl) · [分支与历史](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E10/assessment.md)','']
CROSS=['## 联查','',
       '- 实例范围与[事务及锁](../m1r1/README.md)分开判断。5 个关联步骤不包含独立事务、互斥或副本判据。',
       '- [会话与诊断](../m2r1/README.md)用于区分动作返回与状态读回。默认形式的成功记录不覆盖指定通道。',
       '- 版本排除只保留在目标版的负例索引。没有成功路径或新版本验证。']
RULE='高风险实例级动作全部排除在普通回归之外。只列历史、版本和前提，不推导配置或服务状态。'
GAPS={SID+'#B'+str(i):s for i,s in enumerate([
 'InnoDB 主密钥管理。权限与密钥环可用性仅列前提。3185 不能确定实例配置、具体根因、密钥变更或日志行为。',
 '二进制日志主密钥管理。仅列日志加密状态、密钥环和相应权限。没有关联步骤，不能沿用 B1 错误码。',
 'TLS 上下文。通道选择项自 8.0.21 起可用，动作本身及失败处理选项的引入版本在现有资料中待核。证书状态、指定通道、新旧连接和失败行为没有读回。',
 'InnoDB redo 状态控制。8.0.21 引入。仅列新实例导入场景、权限和备份锁前提。涉及数据丢失和实例损坏风险，未核前后状态、持久性、互斥、恢复或副本行为。',
 '密钥环组件重载在目录中标为 8.0.24+。8.0.22 只保留排除项，与 B1 分开，不推断后续版本的结果。'],1)}
HISTORY={}
def cases(sid,branches,count):
    assert sid==SID and count==5
    actions={41:(3185,'InnoDB 主密钥管理，仅观察错误'),40:(0,'TLS 默认形式，仅观察语句返回'),
             47:(0,'redo 关闭方向，仅观察语句返回'),48:(0,'redo 开启方向，仅观察语句返回'),
             39:(1064,'密钥环组件重载，目标版语法负例')}
    for i,seqs in enumerate(((41,),(),(40,),(47,48),(39,)),1):
        row=branches[sid+'#B'+str(i)]
        parts=[]
        for n in seqs:
            code,description=actions[n]
            ref=f'work/evidence/C2/alter-table-instance-gates.json#{n}'
            assert ref in row['scope'] and 'errno='+str(code) in row['scope'].split(ref)[1].split('work/evidence/')[0]
            parts.append(f'`{ref}` (c1) errno={code}，{description}，无绑定。')
        row['scope']=' '.join(parts)
    return [NOTES[sid],'各分支仅作静态说明。']+[None]*count

def revise(sid,line):
    assert sid==SID
    if line.startswith('`` ALTER INSTANCE '):return '仅列本节动作类别，未验证实际变更。'
    if line.startswith('- `` 15.1-ALTER-INSTANCE#B'):
        return line.rsplit(' · ',1)[0]+' · '+GAPS[re.search(r'15\.1-ALTER-INSTANCE#B\d',line)[0]]
    if line.startswith('- 前提　目标对象存在') or line.startswith('- 前提　具备 SUPER/'):
        return '- 前提　按该实例级动作单独核对权限、适用版本和依赖。'
    if line.startswith('- 未实测任何动作'):return '- 本轮未执行任何动作。历史 5 步仅保留语句返回。'
    if line.startswith('- 8.0.22 W00'):return '- 8.0.22 的 5 个历史步骤按 B1、B3、B4、B5 查阅，均无独立状态判据。'
    if line.startswith('- 同一动作在缺少'):return '- 依赖差异包括密钥环可用性和二进制日志加密状态，未逐项实测。'
    if line.startswith('- 两个 ALTER INSTANCE'):return '- 实例管理动作与备份锁的互斥关系未实测。'
    return line.replace('ALTER INSTANCE RELOAD KEYRING','密钥环组件重载').replace('仅临时维护场景','仅新实例导入等受限场景，排除普通回归')
