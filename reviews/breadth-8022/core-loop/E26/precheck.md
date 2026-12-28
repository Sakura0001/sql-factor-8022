# E26 · MySQL 8.0.22 SHOW PLUGINS

1. 仅 15.7-SHOW-PLUGINS。按 E26/step-map.jsonl 逐分支照录，3 运行、37 引用、33 个不同步骤，B3 的 #9 与 B1 重合，#14、15、21 与 B2 重合。4 observed，B4 candidate 零引用。全无绑定，保留原等级。每项列文件、步骤号、连接、结果类别、errno、诊断级别与代码、形状。不保留任何实例值、插件清单、库名路径、身份、诊断正文或变更语句。
2. B1 区分 R5/show-plugins-privileges #3 和 R5/env-baseline #9，两次 SHOW 44×5 不证明恒定数量。核 Name、Status、Type、Library、License。前一运行 #3 有 42 ACTIVE、2 DISABLED 和 44 个 Library 为 SQL NULL；#4–6 LIKE、WHERE、FROM 各 1064。#8 1×1 计数值 44，#9 是 SHOW COLUMNS 11×6，#10 是选出四行的六列投影，#11 0×2。不可把多处 #9 混用或将聚合当清单等价证明。
3. B2 仅脱敏历史和缺口，不拟任何操作。相对 #3 按规范化名称查重、列前后双向差集数量，#13、20、26、28、37 分别 45、44、45、46、44 行，新增 1、0、1、2、0，基线侧缺失均零。不得从样本推出行序、状态、配置或复原的普遍保证。#16–18 各 1125、1126、1127，#22 为 1305，#23–24 为 1619，归属历史变更而非 SHOW；#12、19、25、27、35、36 无行集与成功零行严格分开。
4. B3 仅在本地对比脱敏历史 #9、14、15、21 的来源和形状，LOAD_OPTION 属 I_S 的额外投影，mysql.plugin 的历史持久化记录不能代替当前加载清单。不得新查系统权限表。B4 仅候选缺口，不扩写权限或状态操作。B5 G2/g2-batch5 #39–41 仅背景，#42 为调用路径 44×5，不推直接 SHOW 的权限、完整可见性或所有用户行为。所有缺口分支化。
5. 仅 B1、B3 各一组独立未执行的只读设计。隔离无业务数据、专用会话、8.0.22、可见范围稳定。前后同一有序限列 I_S.PLUGINS 投影，含 PLUGIN_NAME、PLUGIN_STATUS、PLUGIN_TYPE、PLUGIN_LIBRARY、PLUGIN_LICENSE。目标为 SHOW PLUGINS，B1 可加三条单因素语法反例和恢复正例，B3 比较五列。每条单行，立即接一次 SHOW WARNINGS。仅本地内存比较，按名称查重、标记大小写差异、核双向键差和其他四列含 SQL NULL，记录计数及等价性后丢弃原文。前后不稳停判并断开，禁止写变更、授权、调用或文件操作。手册 show-plugins、information-schema-plugins-table 与历史证据分别标注，不能把数量、顺序或未验状态写成固定预期。完成前检查 README、两份 JSONL、主题及交接一致。
