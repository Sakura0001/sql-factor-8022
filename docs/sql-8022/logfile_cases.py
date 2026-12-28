"""Offline reading edition, MySQL 8.0.22. Never execute sample statements."""
import re
DIGEST='8c280dfb419fa180ae4d08380ea1a38d00ee987c5abd5ef69c659ffe965defc1'
C,A,D=('15.1-'+op+'-LOGFILE-GROUP' for op in ('CREATE','ALTER','DROP'))
NOTES={
 C:'仅三个历史错误码有绑定。无 NDB 的失败不能判定 NDB 对容量、持久化或选项的处理。',
 A:'三个分支均为候选。区分引擎可用性、组是否存在以及输入容量。没有 ALTER 步骤。',
 D:'三个分支均为候选。普通 InnoDB 表空间与 NDB 的日志文件组依赖分开看。没有本主题绑定。'}
HOME=['# MySQL 8.0.22 日志文件组 DDL','',
      '3 主题，12 分支。2 个行为分支只绑定错误码，另有 2 个观察、8 个候选。2 个运行、22 条关联、20 个不同步骤。10 组新对照均未执行。','',
      '[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E07R1/assessment.md)','']
CROSS=['## 联查','',
       '- 生命周期按 CREATE B1、B5，ALTER B1–B3 和 DROP B1–B3 查名称与依赖。专用环境的成功路径待核。参见[表空间](../e06r1/README.md)。',
       '- 错误阶段对照 CREATE B2、B3、B6。语法错误、引擎不可用和非 NDB 引擎的结果分别记录。',
       '- 先取同一连接的诊断，再核目标组名的 FILES 计数。结果只涉及可见元数据。参见[会话与诊断](../m2r1/README.md)。']
RULE="""每组均独立，只考虑默认 InnoDB 且没有 NDB 的隔离实例。先核 `SELECT @@default_storage_engine;` 和 `SELECT ENGINE,SUPPORT FROM information_schema.ENGINES WHERE ENGINE IN ('NDB','NDBCLUSTER','InnoDB') ORDER BY ENGINE;`。仅当默认值是 InnoDB、筛选结果仅有 InnoDB DEFAULT、测试名称和文件名均空闲时继续。权限与元数据可见性须满足前提。任一前提不符即停组。

每段第一条查询应返回计数 0。仅在符合初态时才考虑目标语句。记录错误后，同连接立即取诊断，然后复查同名记录计数仍为 0。返回异常或意外成功即停止后续操作，另行记录。结果不能证明物理文件状态。无资源变更或文件清理步骤。"""
GAPS={
 C+'#B1':'正常路径待核。需支持 Disk Data 的 NDB 环境、管理节点和可用资源，组名及文件名未占用。待查引擎、对象和 FILES 的对应关系。',
 C+'#B5':'重名组假设已存在同名对象，另区分与其他对象名称或文件冲突。待比较原组标识、文件记录和诊断，不操作现有对象。',
 A+'#B1':'假设目标组已存在，NDBCLUSTER 可用，拟用文件名空闲。32M 仅为容量输入，待核原组的文件记录与诊断。',
 A+'#B2':'假设 NDB 组存在，输入 1048575 字节，比 1 MiB 少 1 字节。是否拒绝或取整、元数据是否变化均待核。',
 A+'#B3':'假设目标组不存在。分别考察引擎可用和不可用条件下的错误阶段，不能套 CREATE 错误码。',
 D+'#B1':'假设目标组存在，NDBCLUSTER 可用且没有依赖。待查组和 FILES 的状态与诊断。',
 D+'#B2':'假设 NDB 表空间仍依赖目标组，待核解除依赖前后结果。普通 InnoDB 表空间不能替代这一前提。',
 D+'#B3':'区分修改组内文件信息与移除组。待比较组标识、引擎、依赖和 FILES 状态，不能借用 CREATE 中的 DROP 观察。'}
HISTORY={
 C+'#B2':' B #4、14 仅绑省略引擎的错误。#7、8 是 DROP。#16 总行数 6，#17 仅在筛选的三种引擎中返回 InnoDB DEFAULT。未证明无物理文件或重复调用幂等。',
 C+'#B3':' B #11 重复 ADD UNDOFILE 的 1064 有绑定。#12 缺少子句的 1064 仅观察。',
 C+'#B4':' B #13、4 在此均未绑定。3658 不能证明具体选项是否被忽略。',
 C+'#B6':""" B2/admin-objects #26 查默认引擎，#29 使用 ENGINE='NDB'，#31 只查四个组名，结果计数 0。没有全表总量对照。新例使用不加引号的引擎名，组合选项同时变化，不能归因于容量单位。"""}
EXPECTED={2:[3658,3658],3:[1064,1064],4:[3658],6:[1286,1286,1286,1286,3658]}
def cases(sid,branches,count):
    out=[]
    for i in range(1,count+1):
        key=f'{sid}#B{i}'
        if key in GAPS:
            out.append(None)
            continue
        assert sid==C
        targets=re.findall(r"(CREATE LOGFILE GROUP (e07_lg_[a-z0-9]+) [^;]+;)",branches[key]['next_check'])
        assert len(targets)==len(EXPECTED[i])
        groups=[]
        for (statement,name),errno in zip(targets,EXPECTED[i]):
            check=f"SELECT COUNT(*) FROM information_schema.FILES WHERE LOGFILE_GROUP_NAME='{name}';"
            groups.append(f"**{name}**　待验，预期错误 {errno}。\n\n```sql\n{check}\n{statement}\nSHOW WARNINGS;\n{check}\n```")
        out.append('\n\n'.join(groups))
    return NOTES[sid],('以下仅为无 NDB 的文档对照。' if sid==C else '本主题仅列候选条件，不设计资源操作。'),*out

def revise(sid,line):
    if sid==C:
        line=line.replace('具备 CREATE 权限；对象不存在（IF NOT EXISTS/OR REPLACE 除外）','按组核对引擎、名称、文件条件及所需权限')
    if sid==D:
        line=line.replace('目标对象存在（IF EXISTS 除外）；具备 DROP 权限','核对目标组存在性、NDB 表空间依赖及所需权限')
    return line

