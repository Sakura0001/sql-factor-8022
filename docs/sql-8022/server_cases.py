"""MySQL 8.0.22 local reading edition. Input is hash-checked text, never executed."""
import re
DIGEST='613fc1d185489165a5f10815bf8cbc2717a163767ea6dbe73ab104afcf717fd1'
C,A,D=('15.1-'+verb+'-SERVER' for verb in ('CREATE','ALTER','DROP'))
NOTES={
 C:'5 个分支只有历史观察。区分定义写入、指定字段读回和实际远端能力。未查的字段、失败后的残留和跨会话效果待核。',
 A:'4 个候选均无历史。比较改动字段和其他可见字段，分别记录诊断及事务结果。',
 D:'3 个候选均无历史。区分存在、缺失和 IF EXISTS。CREATE 主题的删除观察不计入本主题。'}
HOME=['# MySQL 8.0.22 · SERVER 定义','','3 主题、12 分支。两个历史运行共 47 个不同步骤，5 个观察、7 个候选，绑定判据为零。下列检查均未执行。','',
      '[主题](index.jsonl) · [分支与历史](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E08R1/assessment.md)','']
CROSS=['## 联查','',
       '- 定义生命周期见 CREATE B3/B4、ALTER B1/B3 和 DROP B1/B3。实例级定义与远端访问分开判断。',
       '- CREATE B5、ALTER B4、DROP B2 用同样的 InnoDB 哨兵设计。参见[事务](../m1r1/README.md)与[诊断](../m2r1/README.md)。',
       '- 所有账号和地址均为占位，历史只保留字段状态和数值摘要。不得用示例建立外连。']
RULE="""仅假设隔离的一次性实例、独占测试名称、已选空测试库且已具备 SUPER 与必要的只读元数据和测试表权限。不改权限、系统表、插件或全局设置，不尝试远端连接。仅使用虚构占位，不取 Password 内容。SERVER 是实例级定义，删库不能清理它。按 8.0.22 的文档预期关注隐式提交和不写二进制日志的边界，以下对照不验证日志或远端行为。

每段独立。开头的查名结果必须为空，含大小写等价名及可能截断的前缀。任何初态异常即停。先记每条目标的返回码，同一连接立即查诊断，再读回。预期失败继续核残留，意外结果停组。最后的清理仅限本组成功创建、确认归属且仍存在的对象，逐次复查计数为零。"""
TX='两组均从空哨兵表及相同定义初态开始。对照组回滚后哨兵为 0，定义状态不变，满足后才进入目标组。回滚后先核哨兵再核定义。分别记录哨兵 0/1 和定义是否符合预期，任一偏差单列，不能由一项推断另一项。'
EXPECT={
 C:['各建一行。最简组 Host、Db、Username 非空，Port 为 0，Socket、Owner 为空。显式端口组为 3306，套接字组 Host 空且 Socket 非空，Owner 组读回指定值。引号包装器按专名读回，缺 HOST 组 Host 为空。',
    '先核 65 字符输入及 64 字符前缀均空闲。假设 ASCII 名称存为前 64 字符，必须核实返回的实际名称和长度才可尝试前缀重名，预期 1476 且原行保持。独立 USER 占位长 65，预期 CHAR_LENGTH 为 64。多字节行为待核。',
    '首次建成后记录原字段。同名及大小写变体各预期 1476，逐次核原值。10000 按数字读回。负数、字符串端口、缺 OPTIONS、缺包装器子句和未知选项各预期 1064 且无新行。非标准包装器预期可创建定义，可用性未知。',
    '只记实际 FEDERATED 支持状态。按名计数依次预期 1、0、0，第二次删除预期 1477。不得据此推断远端可用。',
    '仅 USER 组 Username 非空，其余选取的选项字段为空或 0。显式空串和零组按所选列核对。重复 HOST 组预期为第二个占位值，引号名按名核一行。'+TX+' 初态无定义，目标组预期哨兵 1、定义 1。'],
 A:['先核原行，预期用户名从 u1_placeholder 变为 u2_placeholder，其余所选字段保持。失败核原值。',
    '缺失时预期 1477，按名计数 0，错误码待验。',
    '预期 Port 从 3306 变为 10000，其余所选字段保持，失败核原值。',
    TX+' 初态 Port 为 3306，目标组预期哨兵 1、Port 为 10000。'],
 D:['存在时删除后计数为 0。重复删除及缺失名各预期 1477。IF EXISTS 缺失时预期成功，记录诊断级别和代码，各次分别核 0。',
    TX+' 初态定义 1 行，目标组预期哨兵 1、定义 0。',
    '先确认定义 1 行。改用户名后应为 u2_placeholder，其余所选字段保持。删除后为 0，重复删预期 1477，IF EXISTS 缺失时记录成功及诊断，分别核 0。']}
HISTORY={}
def revise(sid,line):
    line=re.sub(r"\b(HOST|USER|SOCKET|OWNER|PASSWORD|DATABASE)\s+'[^']+'",lambda m:m[1]+" '<"+m[1].lower()+">'",line,flags=re.I)
    return (line.replace('具备 CREATE 权限；对象不存在（IF NOT EXISTS/OR REPLACE 除外）','具备 SUPER 权限，正常创建前须确认名称空闲')
            .replace('目标对象存在；具备 ALTER 权限','具备 SUPER 权限，区分已有与缺失定义')
            .replace('目标对象存在（IF EXISTS 除外）；具备 DROP 权限','具备 SUPER 权限，分别核对名称存在性和 IF EXISTS')
            .replace('SUPER 权限、FEDERATED 可用','SUPER 权限，定义操作不验证远端能力')
            .replace('（本轮为 root@localhost）','').replace('本实例只用 root 文档分析','本页仅作文档分析'))
def cases(sid,branches,count,base):
    blocks=re.findall(r'```sql\n(.*?)```',(base/'topics'/f'{sid}.md').read_text(),re.S)
    assert len(blocks)==count==len(EXPECT[sid])
    result=[NOTES[sid],'每个分支使用独立对象。']
    for i,(sql,expected) in enumerate(zip(blocks,EXPECT[sid]),1):
        assert sql.startswith(f'-- B{i} ')
        key=f'{sid}#B{i}'
        row=branches[key]
        row['scope']=(row['scope'].replace('按名读回：Server_name 长度 64（原文省略；不用 LIKE 推断精确对象）','LIKE 筛选返回一行，名称长度 64，非精确名查询')
           .replace('65 个 ASCII u 的 USER','65 个 ASCII 字符的 USER')
           .replace('失败后原定义未变（读回原值）','该步未单独复查原值')
           .replace('无对象新增','该步未单独核对残留')
           .replace('创建 InnoDB 哨兵表 tx_s','创建哨兵表 tx_s，未显式指定引擎')
           .replace('事务内 CREATE SERVER s_tx 成功（未显式指定引擎）','事务内 CREATE SERVER s_tx 成功'))
        sql=re.sub(r"USER '[^']{65}'","USER '"+'test_'+'x'*60+"'",sql)
        names=list(dict.fromkeys(v.lower() for v in re.findall(r"^(?:CREATE|ALTER|DROP) SERVER (?:IF EXISTS )?'?(\w+)",sql,re.M)))
        table=re.search(r'^CREATE TABLE (\w+)',sql,re.M)
        pre=["SELECT Server_name FROM mysql.servers WHERE LOWER(Server_name) IN ("+','.join("'"+n+"'" for n in names)+");"]
        clean=[]
        if table:
            t=table[1]
            check=f"SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE() AND table_name='{t}';"
            pre.append(check)
            clean.extend([f'DROP TABLE {t};','SHOW WARNINGS;',check])
        created=list(dict.fromkeys(v.lower()[:64] for v in re.findall(r"^CREATE SERVER '?(\w+)",sql,re.M)))
        for n in created:
            if n in ('e08_s_negport','e08_s_strport','e08_s_noopt','e08_s_nowrap','e08_s_unk'):continue
            if re.search(r'^DROP SERVER '+n+';',sql,re.M):continue
            clean.extend([f'DROP SERVER {n};','SHOW WARNINGS;',f"SELECT COUNT(*) FROM mysql.servers WHERE Server_name='{n}';"])
        if clean:
            sql+='-- 条件清理，仅限确认本组成功建立并仍存在的对象\n'+'\n'.join(clean)+'\n'
        result.append('待验。'+expected+'\n\n```sql\n'+'\n'.join(pre)+'\n'+sql+'```')
    return result
