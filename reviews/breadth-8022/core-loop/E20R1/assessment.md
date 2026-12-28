# 第 105 轮 E20R1 · MySQL 8.0.22 事件定义与列表

[交接](../../../../breadth-work/handoff/e20r1.md) · [首轮问题](../E20/assessment.md) · [阅读版](../../../../docs/sql-8022/core/e20r1/README.md)

## 逐项复核

- 结构通过，2 主题、8 分支、6 文件、44 链接。4 运行、60 引用、57 个不同步骤。6 observed、2 candidate，均无绑定。46 次成功含一个空集，5 次 1539、8 次 1064、1 次受限背景 1044。冻结检查 1394 项通过。仅静态审查，无新增数据库验证。
- 查询与建改删的历史动作已分开。G1/admin #41–47 行数 2/2/2/2/1/1/2。R4/show-create-event #35 与 #36 的五键一致，只有 e_min 启用。新样本用 e_pres 代替 e_def，全部禁用。G2 的保留和删除记录仅按其自身上下文判读。
- 定义 B1 已按原名、大写、原名查询，R4/show-create-routine #62 缺少同一运行的存在性对照。B2 核 latin1 客户端和 ANSI_QUOTES 模式。B3 仅脱敏历史。B4 有五份限定名定义，新投影已含 EXECUTE_AT 和 SQL_MODE。按列名核对，列表与新投影虽同为 15 列但字段不同，历史 #36 仅 8 列。
- 列表 B1 有 FROM 加 LIKE 和准确结果集合，B2 分三种空集及三条语法负例。B3 不选库且首尾核 SQL NULL，1046 待验。B4 的执行历史独立于事件开关。七组前后有相同的双库清单和逐句诊断。
- 本地修订了 B1 复合体归属、B2 查看阶段引用样式与两条环境查询的表述、B4 限定库名归属和一次性事件到期前提。清理旧阅读页的大小写断言、权限推断和事件操作正文。保留来源与原始证据，阅读版只展示脱敏历史摘要。

## 回归和回退

仓库根目录运行 python3 -B docs/sql-8022/build.py、python3 -B reviews/breadth-8022/core-loop/E20R1/regression.py、shasum -a 256 -c reviews/breadth-8022/core-loop/E20R1/installed.sha256。完整结果见 verification.log。仅在没有后续修改且清单匹配时，以 before/ 中两份构建文件恢复 docs/sql-8022/，移出新增 event_metadata_cases.py 和 core/e20r1/，重建后核 before.sha256。有后续批次时只撤回本批改动。

首轮离线回归在 reading-1221/check.py 第 28 行失败，原因是本地适配器改写了 W02F 快照字段。见 verification-first.log 和当次 installed-first.sha256。修正构建器保留 statement_context.example，新增 reviewed_example 与 example_scope，明确兼容快照和复核后的只读示例用途。回归分别核原字段与 W02F 快照完全一致、复核示例与页面一致且不带创建操作正文。旧验收脚本与旧快照不变。

**修正后的本地阅读版通过文档验收。** 重建一致，412 个相对链接、20 条检索样本和 1043 项网页渲染通过，冻结 1394 项未变。累计 128/221 个主题、925/1381 个分支。未新增实测。
