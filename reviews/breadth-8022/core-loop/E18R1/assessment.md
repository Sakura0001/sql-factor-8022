# E18R1 第 101 轮 · SHOW CREATE DATABASE 和 SHOW CREATE VIEW

[首审](../E18/assessment.md) · [返修](../../../../breadth-work/handoff/e18r1.md) · [结构](check.log) · [历史](audit.log) · [设计](design.log) · [阅读版](../../../../docs/sql-8022/core/e18r1/README.md)

MySQL 8.0.22。交付 2 主题 8 分支、6 文件、38 链接。5 运行 89 次引用 88 个独立步骤。R4/show-create-trigger-view #53 分属两支。全为 observed，未绑定判据。原稿 7 组设计 167 条非诊断语句均一次紧邻诊断。本次静态复核文档和历史，未连接数据库或运行交付脚本。

## 复核与审查方修正

1. 库名、默认字符集和排序规则、加密 Y/N 与 YES/NO 已分开。原 B2 声称六列却只查五列。阅读版补回 CATALOG_NAME，按六列与三列读取。CATALOG_NAME 与 SQL_PATH 无直接 SHOW 对应。修正 COLLATE 仅非默认出现的推断，R4 #8 有 utf8mb4_0900_ai_ci，#15 仅见 latin1，不能通过出现与否推断是否默认。只读标志限实际预置条件。
2. 缺库负例已有计数复核，新增 SCHEMA IF NOT EXISTS 和库语法负例末尾正例。B3 对照普通名、带连字符名并恢复真实初态。视图各组已核两库为空及目标名、先保存会话设置后修改。
3. 失效视图对照已补删除依赖前的定义和非空结果。阅读版将前后查询统一按 id 排序，补默认库未限定名与大小写条件。G2 #26 返回成功且伴随 Warning 1356，#27 为 Error 1356。R4 #63 与另一个运行的错列 1054 分开。
4. ANSI 组核两次 ab 及独立注释输入，补引用开关初态。算法只看 SHOW，IS_UPDATABLE 仅看元数据，安全类型与检查选项按可见属性比。历史七列隐藏身份列，新设计查六列。补查询排序，按创建时字符集核对。
5. VIEW B3 仅保留原引用、诊断和形状，不推权限原因。定义改为从原始记录提取结构字段，未拷贝定义或身份。旧阅读入口及索引更正权限、字符集、回放范围，移除视图分支中的测试身份。原始资料与交接不变。

## 回归及回退

[回归脚本](regression.py) · [综合日志](verification.log) · [清单](installed.sha256)。仓库根运行 python3 -B docs/sql-8022/build.py，再运行本目录 regression.py，核 installed.sha256。无后续修改且清单一致方可回退，从 before 恢复 build.py、extension_review.py，移出新增 definition_cases.py、core/e18r1，重建并核 before.sha256。保留历史和验收材料。

**修正后的本地阅读版通过文档验收。** 重建一致，414 个相对链接、20 条检索样本和 1043 项网页渲染通过，冻结 1394 项未变。累计 124/221 个主题、904/1381 个分支。未新增实测。
