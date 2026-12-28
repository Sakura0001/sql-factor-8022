# 第 95 轮 E15R1 · MySQL 8.0.22 字符集设置与两个 SHOW

[交接](../../../../breadth-work/handoff/e15r1.md) · [五项返修](../E15/assessment.md) · [结构](check.log) · [引用](audit.log) · [设计筛查](design.log) · [清单核对](inventory.log)

3 主题 15 分支，44 个交付链接、7 文件通过。6 运行 105 次引用、95 步，14 observed、1 candidate，分支无绑定。12 组对照仅为文档，未运行 SQL、数据库或交付脚本。

1. R4/charset-collation #4 与 #20 按 seq 提取 41 个字符集和 272 个排序规则，41 项默认名双向相符。R4 #33 后缀 41 行、#21 前缀 75 行，supp #29 一行计数 0。阅读版生成按名称与 ID 访问的 JSON。仅此历史快照，不代替不同构建的清单。
2. 修复 49 条的 I_S 列名与尾空格 WHERE 对照。阅读版补同条件 SHOW，保留 #33 原语句单反斜线。supp #16 原摘要仍将大写排序规则名等号匹配误作 utf8mb3 过滤，按原始行改正。is #14–16 为 0、1、1 行，不用目标排序规则的 PAD 属性解释。
3. 两个 B4 已有 4、7 列完整投影和错列后即时诊断。按键核同名与 ID 的全部字段、缺失和重复。读回 0 和空集分开。修正两份结果各 2 行的表述。全字段 SHOW 与 I_S 等价仍待实测。
4. SET B2 独立基准 c0 及试验 c1 初值确实不同时才适用。历史 #27、29 同值不说明发生变化。B3 的 1115 与残留分判。B4 的 SET NAMES 仅作新对照。
5. SET 专用连接释放，不用固定值还原。B5 原 scope 残留 binary/utf8mb4? 猜测，阅读版移除，仅保留原卡 ucs2、utf16、utf32 等未验例子。两个 SHOW B5 只留脱敏调用结果和权限缺口。原始证据、原稿与等级未改。

[阅读入口](../../../../docs/sql-8022/core/e15r1/README.md) · [清单 JSON](../../../../docs/sql-8022/core/e15r1/inventory.json) · [回归](verification.log)。根目录运行 python3 -B docs/sql-8022/build.py 及 python3 -B reviews/breadth-8022/core-loop/E15R1/regression.py，预期 12 组设计、105 引用、313 行清单均通过。回退先逆序还原后续批，核 installed.sha256，恢复 before 内两文件，移出 charset_cases.py 和 core/e15r1 归档，重建并核 before.sha256。

**修正后的本地阅读版通过文档验收。** 重建一致，437 个相对链接、20 条检索样本和 1043 项网页渲染通过，冻结 1394 项未变。累计 119/221 个主题、879/1381 个分支。未新增实测。
