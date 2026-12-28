# MySQL 8.0.22 IMPORT TABLE 与 LOAD XML

2 主题，15 分支。9 个分支含行集判据，1 个只绑错误，4 个观察，1 个候选。所有新增对照未执行。

[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E03R1/assessment.md)

- [IMPORT TABLE](topics/15.2-IMPORT-TABLE.md)　IMPORT TABLE 限非临时 MyISAM 表。文件与完整导入未验证。表空间导入另见 ALTER TABLE。
- [LOAD XML](topics/15.2-LOAD-XML.md)　区分服务端文件和 LOCAL 客户端文件。写入成功、诊断和后续行值分开核对。历史表中的设置变更仅作引用。

## 跨主题对照

- [LOAD DATA](../d02br1/README.md)　服务器文件与 LOCAL 需要分别记录目录条件、客户端选项及错误来源。缺少条件就标记未核。
- [冲突处理](../d02ar1/README.md)　LOAD XML B4 使用相同两行初态。替换和忽略的计数都可能是 2，通过姓名值区分。
- [诊断](../m2r1/README.md)　只在目标语句后读取相应警告，再读数据。客户端本地文件错误单看客户端响应，不能把上条服务器诊断归给它。
