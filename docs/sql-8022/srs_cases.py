"""Static MySQL 8.0.22 SRS reading notes, guarded by the delivery manifest."""
DIGEST='4d6a2149ebbd0f35f537eb43020c48f65696ac6e31adc4d6509fc5f3df2784a4'
C,D=('15.1-'+op+'-SPATIAL-REFERENCE-SYSTEM' for op in ('CREATE','DROP'))
NOTES={
    C:'OR REPLACE 与 IF NOT EXISTS 互斥。区分 SRID、SQL 名称与 WKT 内部名称。引用列存在时单独交换坐标轴的结果仍待验证。',
    D:'先判断 SRID 是否存在，再核列引用。IF EXISTS 的缺失诊断不能推导对有依赖对象的结果。四个分支均为观察。'}
HOME=['# MySQL 8.0.22 空间参考系 DDL','',
      '2 主题，11 分支。3 个有行为判据，8 个只有观察。111 条历史关联中有 10 项绑定，3 项同时核对错误码与行集。新增对照未执行。','',
      '[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E05R1/assessment.md)','']
CROSS=['## 联查','',
       '- 生命周期从 CREATE B1、B2 的创建与重名，查到 DROP B3 的缺失对象。不同分支各自初始化。',
       '- CREATE B3、B6 与 DROP B1、B2、B4 对照 GEOMETRY 和 POINT 列。分别核定义、列引用和行值，移除引用后再核对象。',
       '- 诊断紧随目标语句，先取错误与警告，再看元数据。保留编号只查历史。']
WKT='GEOGCS["E05 SRS One",DATUM["WGS 1984",SPHEROID["WGS 84",6378137,298.257223563]],PRIMEM["Greenwich",0],UNIT["degree",0.017453292519943278],AXIS["Lat",NORTH],AXIS["Lon",EAST]]'
RULE="""假设一次性独立实例、默认空测试库 d，已有所需权限。SRS 作用于实例。每组先查下列两张表，以该组所有 ID、名称、组织与组织编号组合核对空闲和非保留条件。示例查询覆盖全组 ID，另查相同名称及组织组合在其他 ID 下是否已存在。任何冲突或初始创建异常即停组，不触碰原有对象。忽略、替换、删除只以本组新建并已读回的对象为目标，缺失组须先核实该 ID 不存在。

`SELECT SRS_ID,SRS_NAME,ORGANIZATION,ORGANIZATION_COORDSYS_ID,DEFINITION,DESCRIPTION FROM information_schema.ST_SPATIAL_REFERENCE_SYSTEMS WHERE SRS_ID BETWEEN 200001 AND 200099 ORDER BY SRS_ID;`

`SELECT TABLE_SCHEMA,TABLE_NAME,COLUMN_NAME,SRS_ID FROM information_schema.ST_GEOMETRY_COLUMNS WHERE SRS_ID BETWEEN 200001 AND 200099 ORDER BY SRS_ID,TABLE_SCHEMA,TABLE_NAME,COLUMN_NAME;`

I_S 指 information_schema。每次操作先记返回码，立即 `SHOW WARNINGS;`，随后按目标 ID 复查上面两张表。预期失败时核无新增或快照不变。按组独立重置，先清理本组测试表，再核引用数为零，最后仅清理本组创建成功且仍存在的 SRS，复查对象与引用均为零。单独清理库不能代替核对 SRS。"""
HISTORY={
 C+'#B1':' B/create-spatial-reference-system #5 的双轴定义成功，#34 无轴样本报 3517，仅作观察。',
 C+'#B2':' 只绑定名称读回。B #7 同 ID 3712，#14 不同 ID 同名 1062，#44 互斥 1064 均为观察。',
 C+'#B3':' R2/ddl #6 省略了原组织与说明，#7 同时变动名称、定义内部名和轴序。#10 是另一 ID。历史没有把单独交换轴序的影响隔离出来。',
 C+'#B4':' B #20–26 观察到 0 报 3714，100 和 4294967295 创建成功，4294967296 报 1690，负数报 1064。成功不表示该范围可供新例使用。',
 C+'#B5':' B #18 仅绑定缺 NAME。#19 缺定义仅观察。#32 在结构不完整的定义中带换行，1525 不能直接归因于单个 LF。#30–31、36–37 分别观察名称与说明长度。',
 C+'#B6':' B #45–46 同一点不同 SRID 的写入结果仅观察，未绑定后续原行状态。',
 C+'#B7':' B2/admin-objects #17–18 为 170 个 ASCII 字符后接 3926 或 3927 个空格。#19–20 组织名长度为 256 或 257，组织编号不同。',
 D+'#B1':' C/drop-srs-custom #7–12 中，两种删除都报 3716，解除列引用后删除成功。历史无新例的存量行判据。',
 D+'#B2':' C/drop-srs-column-dependency 的 4120 仅供历史定位，不用于新例。',
 D+'#B3':' C/drop-spatial-reference-system #3、15 创建失败，不能把后续无表场景当成引用阻止删除。#10–13 的 0、4326 及 3714、3715 仅是历史记录。#23–24 负数与越界分别观察到 1064、1690。',
 D+'#B4':' 列引用与 SRS 定义分表读取。移除列前后须按目标 ID 计数。'}
def cases(sid,branches,count):
    out=[]
    for i in range(1,count+1):
        key=f'{sid}#B{i}'
        v=branches[key]['next_check']
        if key==C+'#B3':
            v=v.replace('核 SQL 名、定义、列引用及行','核 SQL 名已改为 e05 replaced org。定义、列引用及行').replace('因列引用预期 3716','因列引用预期 3716，复查两张元数据表与原行不变')
        if key==C+'#B4':
            v=v.replace('独立组确认无对象新增','确认 200007 不存在，既有 200005 和 200006 保持原定义')
        if key==C+'#B5':
            v=v.replace('200010–200022','200010–200026').replace('逐句独立','按组独立，冲突组保留首个对象至第二句结束').replace('缺 NAME，绑定项','缺 NAME，新例未绑定').replace('缺 DEFINITION，观察','缺 DEFINITION，新例未验证')
            v=v.replace('（合法双轴 WKT 内含 LF）预期 1525','（在第一个 AXIS 前插入一个 LF）记录是否报 1525，单因素结果待核').replace('同 WKT1、不同 ID 200025/200026、明确 NAME','同 WKT1、ID 200025/200026、NAME 分别为 e05 desc short 和 e05 desc long')
            v=v.replace('**80/81 名称**','**80/81 名称** 均用 WKT1，')
            a=v.index('`CREATE SPATIAL REFERENCE SYSTEM 200023')
            b=v.index('`',a+1)
            v=v[:a]+'\n\n```sql\n'+v[a+1:b]+'\n```\n\n'+v[b+1:]
        if key==C+'#B7':
            v=v.replace('预期成功并读回输入长度','预期成功并查名称与规范化定义').replace('建 200031 预期','建 200031（NAME 为 e05 def 4097）预期')
        if sid==D and i in (1,2,4):
            table,number={1:('g2_e05',200001),2:('g',200002),4:('g3',200003)}[i]
            if i==4:
                v=v.replace('预期 3716，失败后对象/列/行保持','预期 3716，复查后再 `DROP SPATIAL REFERENCE SYSTEM IF EXISTS 200003;`，预期仍为 3716，失败后对象/列/行保持')
            v+=f' 每次失败都先完成诊断和两表复查，再执行 `SELECT id,ST_SRID(pt),ST_AsText(pt) FROM {table} ORDER BY id;`，确认只有原行。确认后方可继续下一条 DDL。删列后另查 `SELECT id FROM {table};`，仅余 1。SRS 和引用均按 {number} 单独计数。'
        out.append(v.replace('；','。').replace('**：','** '))
    seed=('以下 WKT1 是长串及属性对照的基串，长度 173 个 ASCII 字符。`'+WKT+'`。' if sid==C else '本页仅讨论同一实例内的元数据和列依赖。')
    return NOTES[sid],seed,*out

