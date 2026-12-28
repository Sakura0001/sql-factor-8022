# MySQL 8.0.22 · 可加载函数定义

2 个主题，8 个分支。4 个运行，33 条引用，30 个不同步骤。2 个分支只绑定错误码，3 个观察和 3 个候选。仅作离线文档复核。

[主题](index.jsonl) · [分支与历史](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E09R1/assessment.md)

- [CREATE FUNCTION (LOADABLE)](topics/15.1-CREATE-FUNCTION-LOADABLE.md)　仅 B1 的 1126 和 B2 的 1064 有错误码判据。没有成功注册、调用、持久化或库文件状态的判据。8.0.22 不含 8.0.29 引入的 IF NOT EXISTS。
- [DROP FUNCTION (LOADABLE)](topics/15.1-DROP-FUNCTION-LOADABLE.md)　仅 B1 有缺失名称的历史观察。区分非限定名和库限定名，区分语句附带的诊断和单独的诊断查询。未验证已注册对象的注销。

## 联查

- 存储函数带函数体，见[存储例程](../e01r1/README.md)。限定库名的缺失对象对照不能证明全局可加载函数已被移除。
- CREATE B1/B2 与 DROP B1 分别记录注册表、运行时清单和存储例程元数据的统计范围。跨来源计数不能相减推断变更。
- 语句返回成功也可能带 Note。另见[会话与诊断](../m2r1/README.md)。
