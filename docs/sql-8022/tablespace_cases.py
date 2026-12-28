"""MySQL 8.0.22 tablespace reading edition. Only consume manifest-checked inputs."""
DIGEST='f6604a60931dc275e04c28bda769f5d124b1f0253da386979e589650713f16b4'
C,A,D=('15.1-'+op+'-TABLESPACE' for op in ('CREATE','ALTER','DROP'))
NOTES={
 C:'省略文件与显式指定文件分组。CREATE 带 AUTOEXTEND_SIZE=4M 的历史样本建成，读取同名元数据列报 1054。未验证扩展步长。',
 A:'区分空空间和有表改名。改名后的 ENCRYPTION 仅 N 有历史，Y 未测。AUTOEXTEND_SIZE=4M 历史报 3185，未证明语法不支持或实际生效。',
 D:'含空表也有依赖。删除失败后须核表、归属、空间和行，移除本组表后再查空间。'}
HOME=['# MySQL 8.0.22 表空间 DDL','',
      '3 主题，16 分支。13 个观察、3 个候选。4 个历史运行、90 条关联、84 个不同步骤，均无绑定判据。新例未执行。','',
      '[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E06R1/assessment.md)','']
CROSS=['## 联查','',
       '- CREATE B5、ALTER B1、DROP B1/B2 各自建独立对象。比较 SPACE、限定表名与空间名，区分删表、删库历史和删空间。',
       '- CREATE B2 与 ALTER B6 对读扩展选项，分开判断建成、列可见性和实际增长。8.0.23 的效果不计入目标版本。',
       '- CREATE B2、ALTER B3 分开记录加密选项与环境。另查[会话及诊断](../m2r1/README.md)，先取诊断再读对象。']
RULE="""只假设独立一次性实例，现有空测试库 e06db 和 e06db2，默认库 e06db。默认引擎 InnoDB，按页大小 16384 的环境设计。只用已有权限，不调整引擎和实例配置。各组从独立空状态开始。先核 `SELECT @@default_storage_engine,@@innodb_page_size;`，核本组所有库表、空间名、改名目标及测试文件名未占用。包含无扩展名和大小写变体。若冲突、前提不符、出现意外成功或依赖步骤失败，立即停止该组。每句目标 DDL 后先取返回码和 `SHOW WARNINGS;`，再核下列元数据。

`SELECT SPACE,NAME,SPACE_TYPE,ROW_FORMAT,PAGE_SIZE,FILE_SIZE,STATE FROM information_schema.INNODB_TABLESPACES ORDER BY SPACE;`

`SELECT TABLESPACE_NAME,FILE_TYPE,ENGINE FROM information_schema.FILES WHERE ENGINE='InnoDB' ORDER BY TABLESPACE_NAME;`

比对时按完整名称区分大小写，并按原 SPACE 核对。新增成功应有相应对象，失败核无新增或原对象和关联仍在。大小只记录观察值。每组只清理本组建成的对象，先表后空间，按最终名称及 SPACE 确认消失。无文件系统操作。"""
GAPS={
 C+'#B3':'UNDO 只列历史。专用生命周期、实例状态和实际使用未核。',
 A+'#B2':'无步骤。UNDO 状态转换的前置状态、权限和结果均待核。',
 A+'#B3':'改名后只有 N 的历史。Y 是目录形式，未测。加密及密钥环境不展开新例。',
 A+'#B4':'无步骤。NDB 的数据文件操作依赖专用环境，不能从普通 InnoDB 样本推断。',
 A+'#B5':'无步骤。ALTER 的 ENGINE_ATTRIBUTE 与合法 JSON 边界待核，不能借 CREATE 的结果。',
 D+'#B3':'仅保留历史。普通空间、UNDO 与系统对象要分开，未确认状态和依赖不能外推。'}
HISTORY={
 C+'#B1':' #12 输入块大小 8192，返回页大小 16384。#13 是 SELECT 失败。#17 的 1286 限当时引擎环境。',
 C+'#B2':' #14 CREATE N 成功，#15 CREATE Y 报 3185。#18–20 只说明样本建成且读列失败。',
 C+'#B4':' #27 同时使用单引号和斜杠，不能单独归因。',
 C+'#B5':' #31–32 不证明 NDB 选项生效。#35 的 SPACE_TYPE 不能证明具体归属。#34–42 使用 ts_min。',
 C+'#B6':' #23、25 为 LIKE 观察。新组另按完整名称核对。',
 A+'#B1':' #42、44、46 为空空间，没有验证表归属。',
 A+'#B3':' #45 是 ALTER 已改名的 ts2，参数为 N，报 3185。不能推断 Y。',
 A+'#B6':' #43 报 3185，不能推出 1064 或步长实际生效。',
 D+'#B1':' S2 #13 在多次错误后才读计数，不能证明 #7 后的即时行值。#19 对空表，#38 为多名称语法。',
 D+'#B2':' 历史 #25 移除库后 #26 空间仍在。新例只移除本组表。',
 D+'#B3':' #28 对已不存在的 ts1。#33 普通删除对 UNDO 报 3119。#34、35 主错误 1529，附加 3120。',
 D+'#B4':' #10 大小写、#11 缺失和 #12 系统对象分开。多名称见 B1。'}
def assignment(db,table):
    return f"SELECT t.NAME,t.SPACE,s.NAME FROM information_schema.INNODB_TABLES AS t JOIN information_schema.INNODB_TABLESPACES AS s ON s.SPACE=t.SPACE WHERE t.NAME='{db}/{table}';"

def dependency(db,table,space,values):
    name=f'{db}.{table}'
    lines=[f"CREATE TABLESPACE {space} ADD DATAFILE '{space}.ibd' ENGINE=InnoDB;",
           f"CREATE TABLE {name}(c1 INT PRIMARY KEY) TABLESPACE {space} ENGINE=InnoDB;"]
    if values:
        lines.append(f"INSERT INTO {name} VALUES {values};")
    read=[assignment(db,table),f"SELECT COUNT(*) FROM {name};",f"SELECT c1 FROM {name} ORDER BY c1;"]
    check=f"SELECT SPACE,NAME FROM information_schema.INNODB_TABLESPACES WHERE NAME='{space}';"
    drop=f"DROP TABLESPACE {space};"
    lines += [check,*read,drop,'SHOW WARNINGS;',check,*read,f'DROP TABLE {name};',check,drop,check,drop,'SHOW WARNINGS;',check]
    return (f'**{name}**　预期首次删除报 3120。失败前后均有同一 SPACE、{space} 与 {db}/{table} 的关联。'
            f'行数 {values.count("(")}，按 c1 排序结果为 {values or "空集"}。移除表后原空间仍在，随后删除成功，重复删除预期 3510，最终空间计数 0。'
            '分步检查，按公共规则及时取诊断。\n\n```sql\n'+'\n'.join(lines)+'\n```')

def cases(sid,branches,count):
    out=[]
    for i in range(1,count+1):
        key=f'{sid}#B{i}'
        v=branches[key]['next_check']
        if key in GAPS:
            v=None
        elif key==C+'#B1':
            v=v.split('历史 NDB')[0]+"省略文件组另查 `SELECT TABLESPACE_NAME,FILE_TYPE,ENGINE FROM information_schema.FILES WHERE TABLESPACE_NAME='e06_ts_min';`，核 InnoDB 记录，不固定生成文件名。"
        elif key==C+'#B2':
            v=v.split('**加密')[0]
        elif key==C+'#B4':
            v=v.split('单引号加斜杠')[0].replace('先写默认引擎/页大小假设；','').replace('先核实际','先核 innodb_e06custom 和实际')
        elif key==C+'#B5':
            v=dependency('e06db','e06_tlife','e06_ts_life','(1)')
        elif key==C+'#B6':
            v=v.replace('`CREATE TABLESPACE '+chr(92)+'`e06_quoted'+chr(92)+'`', '`` CREATE TABLESPACE `e06_quoted`').replace("e06_quoted.ibd' ENGINE=InnoDB;`", "e06_quoted.ibd' ENGINE=InnoDB; ``")
        elif key==A+'#B1':
            v=v.replace('后读回：成功则', '后再次执行 `'+assignment('e06db','e06_t3')+'`。成功则空间名为 e06_ts4、SPACE 不变，').replace('失败则原 e06_ts3/表/行保持','失败则原 e06_ts3、原 SPACE、表和行保持，e06_ts4 不存在')
        elif key==A+'#B6':
            v=v.replace('预期 3185（只限当时环境，不判断选项生效或语法不支持）','先记录返回码、诊断和原 SPACE 下的名称，单列是否再次出现 3185。未设必然错误，不推断步长')
        elif key==D+'#B1':
            v='\n\n'.join((dependency('e06db','e06_t1','e06_ts1','(1),(2)'),dependency('e06db','e06_t2','e06_ts2','')))
        elif key==D+'#B2':
            v=dependency('e06db2','e06_t3','e06_ts3','(3)')
        elif key==D+'#B4':
            v=v.split('系统对象/UNDO')[0].replace('重复 `DROP TABLESPACE E06_TS4;', '重复 `DROP TABLESPACE e06_ts4;')
        if v:v=v.replace('；','。').replace('**：','** ')
        out.append(v)
    return NOTES[sid],'以下独立设计均未运行。',*out

def revise(sid,line):
    if sid==A:
        line=line.replace('AUTOEXTEND_SIZE 自 8.0.23 起才有，8.0.22 排除','实际扩展步长按 8.0.23 的版本说明排除，8.0.22 的 ALTER 样本报 3185')
        line=line.replace('AUTOEXTEND_SIZE 在 8.0.22 不存在','8.0.22 未证实扩展步长，不能推定语法错误')
        line=line.replace('8.0.22 不支持','8.0.22 不计入扩展效果覆盖')
        line=line.replace('表 t 存在；具备 ALTER 权限；符合所选算法/锁前提','目标表空间已存在，所选动作的引擎及权限前提满足')
        if '#B3' in line and "ENCRYPTION='Y'" in line:
            line+='　目录中的 Y 未测，历史仅 N 报 3185。'
    if sid==C:
        line=line.replace('目标表定义合法；具备 CREATE 权限；表不存在（IF NOT EXISTS 除外）','目标表空间名与文件名空闲，满足相应引擎及权限条件')
        line=line.replace('含斜杠仍被解析层拒绝','单引号与斜杠混合样本不能独立判定斜杠')
        line=line.replace('AUTOEXTEND_SIZE 在 8.0.22 被忽略','AUTOEXTEND_SIZE 在 8.0.22 的样本建成，扩展效果未实测')
    if sid==D:
        line=line.replace('目标对象存在（IF EXISTS 除外）；具备 DROP 权限','目标表空间存在，按空间类型核对依赖与权限').replace('DROP TABLESPACE 权限、表空间存在','目标表空间存在，已具备相应表空间管理权限')
    return line

