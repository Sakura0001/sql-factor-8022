# 第 97 轮 E16R1 · SHOW TABLES 与 SHOW COLUMNS

[原交接](../../../../breadth-work/handoff/e16r1.md) · [五项返修要求](../E16/assessment.md) · [结构与冻结](check.log) · [引用](audit.log) · [设计检查](design.log) · [阅读版](../../../../docs/sql-8022/core/e16r1/README.md)

MySQL 8.0.22。原交付结构通过，原稿仍有三处过滤集合误算。按修正后的阅读版验收。仅审查文档、静态 SQL 和历史记录，不跑库，不执行交付脚本。6 个文件、32 链接、12 分支。8 observed、2 pending、2 behavior 原级保留。9 个运行、174 步、176 引用，15 次空集。14 次带运行层错误预期，仅 TABLES B6 的 R6/show-tables #41 c2 1046 与 B7 #38 c1 1064 绑定分支，只判错误码。#42、#39 和正常行集均未绑定。

## 复核和阅读版修正

1. 普通组显式选库，B6 单设 c0 创建清理，c1 前后各核一次无默认库。明确空库预检须有两个可见库、零对象，补缺库计数与负例可见前提。最终再核两库对象。
2. TABLES B3 按 t1 与 v1 重算恒真命中两行。LIKE 按环境，R6 #19–25 命中数只限旧样本。#29 含 LIMIT，不能据此否定 WHERE。B4 连字符库须仅有 x，B5 的普通表名不能证明内部对象可见。B1 同连接增加临时表删除后读回。
3. COLUMNS B4 核 R4/show-columns #40 的 q、int、YES、空串、SQL NULL、文本 NULL。新表 Extra 只记实际。已有库缺表与缺库分别预测 1146 和 1049。视图按投影，临时表不靠 I_S 缺行判不存在。
4. COLUMNS B2/B4 保留引擎读回。B2 显式指定 b 的字符集，核 FULL 九列顺序与扩展内部列。B3 的新表中 b 和 c 均可空且未给非空默认值，只有 id 为主键。原稿 Default IS NULL 少 b、Null='YES' 少 c、Key='' 少 b。修正为 id,b,c 和 b,c 和 a,b,c，均为未执行预测。每组增加清理前键与属性读回，顺序单独核对。历史权限只留脱敏摘要。排除 8.0.23 用户不可见列。
5. 11 组文本每句紧跟一次同连接诊断，权限分支无操作。每条历史按映射取原始级别与代码、列头和行，省略敏感字段。原稿未修改。新增设计不可当成历史已绑定结果。

## 回归与回退

[独立回归](regression.py) · [综合日志](verification.log) · [接入文件清单](installed.sha256)。在仓库根运行 python3 -B docs/sql-8022/build.py 后运行本目录 regression.py，核 installed.sha256。回退仅限没有后继修改时，先核当前清单，从 before 恢复 build.py、extension_review.py，移出新增 metadata_cases.py 和 core/e16r1，再重建并核 before.sha256。保留原交接及审查记录。

**修正后的本地阅读版通过文档验收。** 重建一致，422 个相对链接、20 条检索样本和 1043 项网页渲染通过，冻结 1394 项未变。累计 121/221 个主题、891/1381 个分支。未新增实测。
