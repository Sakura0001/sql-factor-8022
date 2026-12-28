# MySQL 8.0.22 · 状态量和系统变量

[主题索引](index.jsonl) · [分支与历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E24R1/assessment.md)

5 个运行，134 个不同步骤。11 observed、1 pending、1 behavior。新增 11 组只读设计未执行。

- [SHOW STATUS](topics/15.7-SHOW-STATUS.md)　按名称比较默认、SESSION、LOCAL、GLOBAL 四种写法。状态计数会受采样和诊断影响。SHOW 与性能模式表分别记录，不能默认数量相等。
- [SHOW VARIABLES](topics/15.7-SHOW-VARIABLES.md)　SHOW SESSION 可见不保证可以使用 @@SESSION 读取。B3 保留 pending。B7 仅 R6/show-variables #22 的 LIMIT 1 绑定错误码 1064。

## 结果如何比较

SHOW STATUS 的 R5 #5、6、8 各有 401 个名称，集合相同。#7 有 396 个，会话侧独有 5 个。#42、43 是另两次查询，各返回一行，聚合值依次为 226、231。不能将前一组的差集作为后一组的判据。

SHOW VARIABLES 的 R6 第二个运行中，#37 只投影名称，#38 还包含值，575 个名称相同。#39 全局列表有 553 个名称，会话独有 22 个。先查重、记录缺键，再按名称对齐。受限四键的对照仅描述局部范围。

R6 第一个运行的 #21、22、23、24、44 均有原始错误码检查。只有 #22 在分支目录绑定。无结果集、成功零行、SQL NULL 和一行计数 0 分列。

[会话和诊断](../m2r1/README.md) · [打开表](../e23r1/README.md)
