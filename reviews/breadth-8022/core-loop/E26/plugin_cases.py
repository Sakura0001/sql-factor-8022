"""SHOW PLUGINS: emit shape and diagnostic metadata only, never raw rows or SQL."""
from hashlib import sha256
import json
from metadata_cases import read

DIGEST='975a88719eb1e9e3bf4c3488144e10a8ec88a92596055c5520167dc2775afd3b'
SID='15.7-SHOW-PLUGINS'
NOTES={SID:'固定写法 SHOW PLUGINS。按名称核对五列，区分插件状态与引擎支持状态。B2 和 B5 仅保留脱敏历史，B4 没有引用。'}
HOME=['# MySQL 8.0.22 · 插件清单','',
      '[主题](index.jsonl) · [分支和历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E26/assessment.md)','',
      '3 个运行，37 个分支引用对应 33 个独立步骤。4 个 observed、1 个 candidate，均无绑定。B1 和 B3 新设计未执行。','']
CROSS=['## 如何核对清单','',
       'Name、Status、Type、Library、License 对应系统视图中带 PLUGIN_ 前缀的五个字段。先查重，保留原拼写差异，规范化发生碰撞时停止对齐。逐键比较其余四列，保留 SQL NULL 与空字符串的区别。','',
       'B3 与 B1 共用 R5 的 #9，与 B2 共用 #14、#15 和 #21。R5 的两个文件分别有 #9，必须连同文件名定位。','',
       '[引擎清单](../e25r2/README.md) · [状态与变量](../e24r1/README.md) · [诊断](../m2r1/README.md)']
RULE=('每组使用独立的 8.0.22 隔离会话，先核版本和可见范围。每条待测语句同连接立即读取一次诊断。'
      '前后清单变化或键冲突时停止判定。仅在本地比较，丢弃原始行和诊断正文。完成或异常后均断开。')
HISTORY={}
GAPS={
    SID+'#B2':'各历史时点仅证明所采集的列与行。不能据此认定行序固定或整个实例已恢复。无新增变更操作。',
    SID+'#B4':'本分支没有历史或判据。未验证其他状态及不同可见范围的边界，仅保留候选。',
    SID+'#B5':'间接调用结果不能证明直接语句对任意用户的可见范围。只列历史形状，不新增操作。'}
SUMMARY=[
    'R5/show-plugins-privileges #3 有 42 个 ACTIVE、2 个 DISABLED，44 个 Library 为 SQL NULL。#4–6 对应 LIKE、WHERE、FROM。#8 仅为一行计数 44。#9 列出系统视图字段，#10 是四行六列的子集，#11 是历史登记查询的成功空集。R5/env-baseline #9 才是另一份五列清单。',
    '相对 R5 #3，#13、20、26、28、37 的规范化名称新增数为 1、0、1、2、0，反向缺失均为零，共有键的其余四列一致。#16–18、22–24 的错误均归于历史变更，不能算作 SHOW 报错。',
    'R5 #9 是字段描述。#14 的系统视图投影多出 LOAD_OPTION。与 #15 的持久化记录相比，原名称拼写不同，按大小写折叠后匹配，库字段一致。#21 登记查询成功零行，不能代替当前插件清单。',
    'B4 为零引用候选。其他分支的状态计数不构成本分支判据。',
    'G2 #39–41 为背景，#42 为调用路径。其 44 行五列只描述该样本。']
def history(root,sid,i,hist):
    assert sid==SID and hist['branch_id']==f'{sid}#B{i}'
    assert hist['citation']==('candidate' if i==4 else 'observed')
    assert len(hist['steps'])==[9,20,4,0,4][i-1]
    lines=[SUMMARY[i-1]]
    for t in hist['steps']:
        f,n=t['run'],t['seq']
        row=read(root/'sprint8022'/f)[n]
        assert not t['bound'] and t['conn']==row['conn']=='c1'
        assert row.get('expect_errno') is None and row.get('expect_rows') is None
        err=row['errno']
        diag=None if row['warnings'] is None else [w[:2] for w in row['warnings']]
        assert (diag or [])==([['Error',err]] if err else [])
        result=row['rows']
        shape='无行集' if result is None else f"形状={len(result)}×{len(row['columns'])}"
        if result==[]:
            shape+=' 成功零行'
        lines.append(f"`{f}#{n}`(c1) 未绑定 errno={err} 诊断={json.dumps(diag,separators=(',',':'))} {shape}")
    return '；'.join(lines)

def cases(sid,branches,count):
    assert sid==SID and count==5
    output=[NOTES[sid],'以同一有序五列投影作为前后对照。']
    for i in range(1,6):
        k=f'{sid}#B{i}'
        b=branches[k]
        output.append(None if k in GAPS else b['next_check']+'\n\n**待补项**　'+b['gap'])
    return output

def revise(sid,line):
    assert sid==SID
    if '\n' in line:
        return '\n'.join(revise(sid,v) for v in line.split('\n'))
    return REVISIONS.get(sha256(line.encode()).hexdigest(),line)

REVISIONS={
    "027227d30575196cf724d701db38c678d13220e3d33fb8cbba57876631bf6194": "SHOW PLUGINS 返回 Name、Status、Type、Library、License。行序和行数随采样而定。Library 为 SQL NULL 表示内建，不能据此推断插件已启用。",
    "512744029c727be2d2046c33a2fb9048afbd51eefb9ded083caf196217fd8177": "| 无可选子句 | 固定写法 | R5 的 LIKE、WHERE、FROM 三个反例分别报 1064 | 8.0.22 | 15.7.7.25 |",
    "669bed4b5148f2b3d32e502637585a18be08970fe3c5db619deb19c893be91f7": "- 分别只追加 LIKE、WHERE 或 FROM。每次记录诊断，再恢复合法写法。",
    "ceb3d95d3822103f3b729fd88cacffac2d620689169b66365777655a8083d99c": "- 只需筛选时改用 INFORMATION_SCHEMA.PLUGINS 的 SELECT，在可见范围相同且稳定时比较。",
    "976b9546cd2940f7be2b7f1d35c463fd508ae8492f0338be2f873c34f9b80f96": "- 区分 SHOW 的五列、系统视图的投影与历史持久化记录。三者的行数不能直接互推。",
    "dd43be22704746ffcba726d59ae756fa00be19f03a1f4401f7d300200a59b9af": "- 对照前后同一有序投影，先检查名称重复，再检查两个方向的键差。",
    "27e35e47e7f08dbf014bb38f108db8187327b3ab5c33441d749588dac52c956c": "- 保留名称大小写差异。按规范化名称对齐后，逐列比较其余四项，区分 SQL NULL、空字符串和文字 NULL。",
    "4da93656ea38719728a4ff53dd71a21a6992638921353d7f7636d3924369dd54": "- 与 SHOW ENGINES 分别观察插件状态和引擎支持情况，两套状态取值不能混用。",
    "dfc2a9bc01245c98887d8f19feef86da172ddb2ea0afcb449769a0ff694c11bf": "- SHOW PLUGINS 语法不含过滤子句。仅对已采样的三种错误形式标注历史错误码。",
    "94bc7282cd6b0ad5c9519adf1d9047313aade0768662631d8f3544c7da6670bf": "- 历史中的加载、卸载和调用仅作背景。不能从变化前后行数相同推断其他状态都已复原。",
    "508b4c3eab3585b0d0a2c6144303fca92b3ebc658d1101e0f4d75f47b1d51ee7": "- 在 8.0.22 的 R5 样本中，SHOW 为五列。第 9 步查看系统表字段时得到 11 行六列，不能与另一运行同号的 SHOW 混淆。",
    "d3719a4496129e7ef0861a98101c0ab31e4954f969e79f6589b17452867dce57": "- R5 初始清单有 42 个 ACTIVE 和 2 个 DISABLED，Library 均为 SQL NULL。只描述该次采样。",
    "511924229e8a7c36ff0838a69da3b4cb990136420595a4e217bb9e258d42e233": "- G2 第 42 步从调用路径得到 44 行五列，不能由此证明直接语句对任意账户均完整可见。",
    "c3937e11bb23e26c88c66117ce8a821494a178ba7ca44d7da3a5e8fb0e0f102b": "| 语法 | SHOW PLUGINS | 变更单一子句 | LIKE、WHERE、FROM | 普通语句错误与历史变更错误分开 |",
    "37493449a3cef1bb6f61a0df81deb59ea85cc1bc7d0c7191bf8d192993893a45": "| Library | SQL NULL | 非空值 | 混淆空串与 NULL | 仅比较空值标志与相等性，不保存路径或名称 |",
    "d55133f7361ecdc1ef0fd4bfb380f51c17adaf5de2b841d819778a73fcecea18": "| Status | ACTIVE | DISABLED | 其他状态待核 | 使用当次状态分组，不预设数量 |",
    "e1b3d3874a193291b1eb8929767c23fa527c7a8ab5aa25ed1ee295863f2db295": "| 对照 | 按名称对齐五列 | 原拼写不同，规范化后相同 | 名称冲突或键差 | LOAD_OPTION 是系统表的额外字段 |",
    "81fd38a229234d4d27ddcac058ddba8c8f909bc5645011e57d3494dc51fd8ccc": "先核对版本、可见范围与清单稳定性。只在隔离会话本地比较，保存形状、计数和差异类别，丢弃原值。",
    "2dc116d2d5bb6214addc4b37c30d3a07b9e9a8827826ea249106d4269e207e4e": "普通 SHOW 的语法反例记录 1064。1125、1126、1127、1305、1619 属于历史变更步骤，不能计为 SHOW 的预期。",
    "c4573eca2724d3f3d7b0c940e70f2d54c26a08c207dcef75d38850e2e49f0640": "-- 前后分别采样同一五列投影，只核对形状和差异。",
    "4eb4aa6c289901fbf93746736e714527d0a9326561d5374c4a131bfaf8ce187c": "-- 清单若有变化则停止比较并断开。",
    "67d4b354e655b5b21aec834d21d75d958f839121d108a976e2ec66560c487c06": "下列入口标记历史引用范围，新增测试设计尚未执行。",
    "080923b84e076a2ea8d5cc1deee0abe2d113c2534fa9a77b763617fb2d627373": "- `` 15.7-SHOW-PLUGINS#B1 `` · `` observed `` · 基准清单与三个语法反例",
    "5ae353b7267a3f3dca03765aad0e56438a750884c6e01a4f3e2a73dbdef9f87f": "- `` 15.7-SHOW-PLUGINS#B2 `` · `` observed `` · 历史清单变化与错误归属",
    "3b8843cea30515d4dcb498c4b25a58632f2b9f557677d0a9e13f3a5be3b925c7": "- `` 15.7-SHOW-PLUGINS#B3 `` · `` observed `` · 五列投影和持久化记录的边界",
    "59d5f8c4d8db77669d17cb13d0771744a7fb697bf441ff8774976a11fca8c9fc": "- `` 15.7-SHOW-PLUGINS#B4 `` · `` candidate `` · 权限和状态缺口，零引用",
    "d24eac77b0f9e30ecf9e52a73121cc3dd6e697fa8c2ee193d3f81bafd8d3d00c": "- `` 15.7-SHOW-PLUGINS#B5 `` · `` observed `` · 受限调用路径的脱敏观察",
    "9b3ef5825a6929ed88cb1614285c8d3feb716e10b87824789126134e05ee0486": "- 未验证清单并发变化时的快照一致性。",
    "b0dc212b41355db1892cf22843f903e269701c407fbf674352d63742998022d3": "- 间接调用不能替代直接语句的权限与可见范围对照。",
    "f3161dcd71fe8b2d38109c9afba23e410b28bac1edf0e31edac85af76aa9926a": "- 第 14、15 步名称原拼写不同，规范化后匹配。该样本不能推出所有名称的比较规则。",
    "79981ac9a3c039f546dc5d2c83e0da3994627a301298f58cffb97f5f8bd7d9df": "- 组件与插件的覆盖关系尚未验证。",
    "bc8d2080f0207791233381fecae187f9314463e95bf2bb86830d655f6beb381e": "- [15.7.7.25](https://dev.mysql.com/doc/refman/8.0/en/show-plugins.html)　语法、五个结果列与内建插件的 Library 空值规则。",
    "ebaf460f6f64e0ec59213ddc7ecf219ac9122dd6fba13a218dc2fdc9ef51c425": "- [28.3.22](https://dev.mysql.com/doc/refman/8.0/en/information-schema-plugins-table.html)　系统表字段、附加投影和持久化登记的范围。"
}
