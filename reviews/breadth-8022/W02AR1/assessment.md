# 第 27 轮 W02AR1 独立复核

**暂不通过。第 28 轮只修 W02AR2 的 DDL 广度。** 入口已可用，不能将检索命中等同于用法齐全或行为已验证。此次只对照本机 8.0.22 HELP、8.0 Info 与实际交付，没有执行 SQL。

## 已核实

- [交接和 ZIP 摘要](received.sha256)、[工作文件摘要](source.sha256)。审查脚本后解包到空临时目录，26 个文件与工作目录一致，包内 25 条摘要通过，未见手册原件或 HELP 正文。移走副本 data 后重建，diff 0。build、[verify](verify.json)、[negative](negative.json) 均退出 0，10 个反例被拒绝。W00、W01 至 W01R2、W02A 旧摘要及 R6 冻结 1394 项无变化。
- W02A/check_scope.py 与 scope.json 一致。[独立复核脚本](review27.py)对包与重建副本比对，47 主题的 120 个名称、ID 和别名入口、76 节点、431 分支 ID 均可回查，章节前缀和节点反向漏挂已修。旧 as-select 四个反例都能拦截。ALTER EVENT、例程、表空间等已有实质修订。见[实际结果](independent.json)，failures 只统计入口漏项。
- 复现时在临时根放 breadth-8022、breadth-work/w01r2、reviews/breadth-8022/tasks.jsonl 和 W01R2/source.sha256。解包至 breadth-work/w02ar1 并复制成同级 package，只在前者重建。项目根执行 python3 -B reviews/breadth-8022/W02AR1/review27.py <临时根>。脚本针对本版，后版另建自测。

## W02AR2 的放行要求

1. **修全层过滤。** 参见 recursive。去重递归统计整个查询结果中的分支对象，--status version_excluded --full 返回 156 条，只有 14 条符合，137 条是 supported。--section 15.1.20.10 --full 和 --node invisible-columns --full 各混入 137 条 supported。--statement 'CREATE TABLE' --status version_excluded --expand 混入 60 条 supported。--id 15.1-CREATE-TABLE --status version_excluded 混入 58 条，--branch '15.1-CREATE-TABLE#base' 配合同一过滤仍得 supported。--statement 'ALTER TABLE' --option ALGORITHM 返回 5 个主题。核对 lookup_w02a.py 的 topic_out、expanded、children、branch_ids 及 CLI 参数分派。用同一谓词过滤所有命中层及计数，导航引用单列，不返回未筛选的对象。空交集有明确结果，不兼容组合明确拒绝。全量重跑简版、full、expand、节点、章节、名称、选项、状态、环境和版本等组合，并按实际字段和 ID 递归断言。
2. **补全来源对账。** mapping 中 104 条选择只关联 19 个主题、212 个分支。28 个主题无直接映射，包括全部 DROP、RENAME TABLE、TRUNCATE TABLE 等。219 个分支未连到选择表，不代表它们全部没有出处。按 HELP 与 Info 的实际语法块及子定义枚举选择，覆盖 47 主题。非语法说明、共享定义、排除或待核实项允许单列并给理由和可回查定位。双向检查每个来源选项与每条分支的归属，报告未解释差集。避免从输出反推分母或将相同的两份文件相互印证。不要靠加固定数量通过。
3. **修具体内容错误。** 对照 HELP 503 与 alter-table 的 alter_option 列表，纠正 #algorithm、#lock、#algorithm-instant 及 #validation-generated-add、-change、-modify 多项间缺逗号的问题。另依 15.1.9.1 核对 #partition-option-order 中 PARTITION BY 前的逗号，分开处理独立分区子句。INSTANT 的 conflicts 不能笼统排斥整个 #lock，要保留 LOCK=DEFAULT。按 partitioning-limitations 修 CREATE-TEMPORARY-TABLE#partition 的 supported 误标，保留受限写法及依据。按 create-table-foreign-keys 区分 InnoDB 与 NDB 的 NO ACTION 检查时机，修 #on-delete-restrict 和 #on-update-restrict 的无条件等价描述。核对目标补丁版本，依据不足则标未知。更新索引、模板和验收断言，不能把手册推断写成行为实测。
4. **通用校验须能拦截新反例。** independent.json 的 negatives 后四项均误退出 0。分别在临时副本同步从两张 choices 表删去 create-table.forms、改挂真实的 15.1-DROP-VIEW#drop-one、将 15.1-CREATE-TABLE#like 模板替为 SELECT 1、将其依赖换成 15.1-DROP-VIEW。四项均应非零并定位原因。保留旧反例与合法对照，换主题和等数替换也要测。按来源清单、语句形态和关系校验，不要只特判这几个 ID 或依赖文件校验和。

沿用 [W02A 边界](../W02A/README.md)。只新增 breadth-work/w02ar2/、breadth-work/handoff/w02ar2.md、breadth-work/releases/mysql-8022-wide-w02ar2.zip。交接列逐项修复、剩余缺口、实际命令及退出码、干净解包复建、摘要和回退。官方资料仅本机查阅。旧交付、计划、reviews、R6、exports 和证据只读。不提交推送、不开数据库、不打包手册或 HELP 正文。完成或受阻后原会话交接并停下，复核通过再做 DML。
