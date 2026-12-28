"""Static import examples, extracted only from the reviewed E03R1 documents."""
import re

DIGEST='04aed99ab037ac2f3d3fddc8197c4925413bcdface9aafda51342d51ff97e480'
I='15.2-IMPORT-TABLE'
X='15.2-LOAD-XML'
NOTES={
    I:"IMPORT TABLE 限非临时 MyISAM 表。文件与完整导入未验证。表空间导入另见 ALTER TABLE。",
    X:"区分服务端文件和 LOCAL 客户端文件。写入成功、诊断和后续行值分开核对。历史表中的设置变更仅作引用。"
}
RULE="所有路径均为占位符，仅作静态设计。只用已有条件，不修改权限、全局配置或真实文件。"
HOME=['# MySQL 8.0.22 IMPORT TABLE 与 LOAD XML','',
      '2 主题，15 分支。9 个分支含行集判据，1 个只绑错误，4 个观察，1 个候选。所有新增对照未执行。','',
      '[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E03R1/assessment.md)','']
CROSS=['## 跨主题对照','',
       '- [LOAD DATA](../d02br1/README.md)　服务器文件与 LOCAL 需要分别记录目录条件、客户端选项及错误来源。缺少条件就标记未核。',
       '- [冲突处理](../d02ar1/README.md)　LOAD XML B4 使用相同两行初态。替换和忽略的计数都可能是 2，通过姓名值区分。',
       '- [诊断](../m2r1/README.md)　只在目标语句后读取相应警告，再读数据。客户端本地文件错误单看客户端响应，不能把上条服务器诊断归给它。']
HISTORY={
    I+'#B1':"E/import-table #7、8、10、13 观察 1290，不证明完整导入。",
    I+'#B2':"E/import-table #11 只绑缺 FROM 的 1064，#12 缺参数另为观察。",
    I+'#B3':"E/import-table #9 观察 1290。E2/call-do-handler-import-extra #82 观察 3608。区分目录限制与无匹配。",
    I+'#B5':"E2/call-do-handler-import-extra #81、82 观察 3608，#83 空字符串观察 1290。",
    I+'#B6':"E2/call-do-handler-import-extra #84–86 分别为缺参数、缺逗号、表达式，观察均为 1064。",
    X+'#B1':"r1-load-xml #31 读到一行 person_id=2，#33 才是计数 0。",
    X+'#B4':"r1-load-xml #15 绑定预置成功，#45 只核计数 2。三列行值是新增检查。",
    X+'#B5':"r1-load-xml #46 和 #49 分别为 13、1017。#48 是已有表计数，不能据此推断新增量。",
    X+'#B6':"r1-load-xml #51 的第四列是 v=5。#53 只绑计数。#41 的 1263 与 B3 是同一步。",
    X+'#B7':"r1-load-xml #21、62 只绑历史配置动作成功。#63 的 3948 限原前提。#58–59 不证明调度行为。"
}
GAPS={I+'#B1':'缺有效文件及导入前后读回。',I+'#B3':'目录条件与通配符匹配尚未隔离。',I+'#B4':'候选无历史步骤，待核结构、索引和行值。',I+'#B5':'缺文件、目录约束和空参数须分别核对。'}

def cases(sid,branches,count,base):
    if sid==I:
        seed="要求已有 FILE 和 CREATE 权限，目标库存在、目标表名未被占用，目录条件允许，数据字典和 SDI 版本兼容。以下只做语法负例和条件核对，不设计文件操作或完整导入。"
        return NOTES[I],seed,None,"`IMPORT TABLE '@FILEDIR@/e03-mi.sdi';` 缺 FROM 预期 1064。另组 `IMPORT TABLE FROM;` 缺参数预期 1064。均无新对象。",None,None,None,"独立核对 `IMPORT TABLE FROM;`、`IMPORT TABLE FROM '@FILEDIR@/a.sdi' '@FILEDIR@/b.sdi';`、`IMPORT TABLE FROM CONCAT('a','.sdi');`，分别预期解析错误 1064，不推断文件状态。"
    assert sid==X and count==9
    text=(base/'topics/15.2-LOAD-XML.md').read_text()
    inputs=[line for line in text.splitlines() if re.match(r'^\| P\d+ \|',line)]
    assert len(inputs)==11
    seed=("每个分支使用独立空测试库、严格模式和 InnoDB 默认引擎。记录字符集与现有 LOCAL 条件。每组仅清理新建的表和会话变量。"
          "遇预期错误先记录响应，再单独读回。P8 故意截断，P11 是非 XML 文本。下表只定义输入内容，不生成文件。\n\n"
          "|编号|别名|内容|说明|\n|---|---|---|---|\n"+'\n'.join(inputs)+'\n\n')
    blocks=dict(re.findall(r'```sql\n-- B([1-9])[^\n]*\n(.*?)\n```',text,re.S))
    assert len(blocks)==count
    out=[]
    for n in range(1,count+1):
        body=blocks[str(n)]
        detail=branches[f'{sid}#B{n}']['next_check']
        if n==5:
            init="INSERT INTO person2 VALUES (1,'old1','x'),(2,'old2','y');"
            reads="SELECT person_id,fname,lname FROM person2 ORDER BY person_id;\nSELECT COUNT(*) FROM person2;"
            targets=[line for line in body.splitlines() if line.startswith('LOAD XML ')]
            assert len(targets)==3
            body=body.splitlines()[0]+'\n'+'\nTRUNCATE TABLE person2;\n'.join(init+'\n'+t+'\n'+reads for t in targets)
            detail="每组先重置两行。原环境下服务端缺文件为 13，LOCAL 缺文件为 1017，实际响应取决于既有前提。非 XML 样本预期成功且不增加行。各组复查 (1,old1,x)、(2,old2,y) 和计数 2。客户端错误单取本地响应。"
        if n==6:
            detail="P7 预期四列 (1,'<x>&y','3C783E2679',7)，五列增加字节长度 5，v 仍为 7。P8 截断在结束标签 `</s>` 后，尚未完成一行。新假设为计数仍为 1 且四列不变。分别记录实际响应和读回，不能从历史计数推出新输入行为。"
        if n==1:
            detail=detail.replace('读回 id 10/20','读回 person_id 10/20')
        if n==7:
            detail+=' 发生 1062 后各核原行 (1,a,1) 未改变。'
        lines=[]
        for line in body.splitlines():
            lines.append(line)
            if line.startswith('LOAD XML ') and ' LOCAL ' not in line:
                lines.append('SHOW WARNINGS;')
            if line.startswith(('LOAD XML LOW_PRIORITY','LOAD XML CONCURRENT')):
                lines.append('SELECT id,s,v FROM xl ORDER BY id;')
        assert not any(x in body.upper() for x in ('SET GLOBAL','DROP DATABASE','/USERS/'))
        out.append(detail.replace('；','。')+'\n\n```sql\n'+'\n'.join(lines)+'\n```')
    return NOTES[X],seed,*out

