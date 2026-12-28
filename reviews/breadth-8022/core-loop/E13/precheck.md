# E13 · MySQL 8.0.22 XA PREPARE、XA RECOVER

[计划](../PLAN.md) · [逐条引用](step-map.jsonl) · [前批验收](../E12R1/assessment.md)。PREPARE 6 分支，RECOVER 5 分支。11 个运行、175 条关联、135 个不同步骤，7 observed、1 pending、1 restricted、1 behavior、1 candidate。仅静态文档与既有证据，不操作实例、会话或 XA。

1. 维持分支 ID、citation、criteria_steps。正文历史表和机器 scope 逐条保留原 run#seq、连接标签、errno、必要行值、诊断与该分支是否绑定。普通步骤可用 E12R1 逐步格式，事件按运行分组，不合并不同运行。不复制会话标识值、账号、路径、会话控制命令和敏感输出。PREPARE B3 只列脱敏历史与缺口，不写复现步骤或操作方案。其他分支若引用关联运行中的敏感背景，如 RECOVER B1 的 xa-kill 或 PREPARE B5 的 xa-supp2 #18，也只保留脱敏观察，普通对照不涉及会话终止或跨连接决议。RECOVER B5 无步骤，只列权限前提与缺口。
2. 唯一绑定在 PREPARE B6 的 R2/readback/xa.json。#6、8、11、13 只绑定 errno=0，#9、17、18 只绑定各自 [[1]] 行集。#9 为 MEMORY 表回滚后的总计数，#17 是 a IN (5,6) 计数，#18 是全表计数。后两者无法证明留下的是哪个值。另给按值独立读回。F1 #72–75 没有读回，#83 仅观察，不能升级。两段分别走回滚和 ONE PHASE，**没有 XA PREPARE**，不作两阶段准备的判据。
3. PREPARE B1 拆三组历史和各自决议、按键计数。B2 核 ACTIVE、PREPARED、无活动分支的差别。xa-basic #44–47 中 END/PREPARE 为 1399，COMMIT/ROLLBACK 为 1397，不能混用。B5 不把已准备状态下 #35、36 的错误当 XID 无效。8.0.29 分离行为不能代入 8.0.22。B3 历史范围区分原连接与另一连接，保留结果而不外推。受限材料不给行动指引。
4. PREPARE B4 与 RECOVER B2 的 F1/xa-hex-xid #8、14、17 记录 errno=-1，均为客户端解码失败，记录中有重连。不能当服务端错误、空结果或未决分支消失，不能用同一 c1 标签证明物理连接延续。#9、15 的 CONVERT XID 分开列原值。RECOVER B1–4 区分无行数据、确实 []、单行、多行、转换和不可解码。按 formatID、gtrid_length、bqual_length、data 四列和实际字节拆分。多行按无序集合核，重命名后的新 XID 不能照抄历史长度。xa-basic #25 在 x2 单阶段提交之后，不是 x1 提交的即时读回。xa-states #23 失败后 #24 仍有 z4。不要从 RECOVER 空集推定不存在 ACTIVE 或 IDLE。
5. 9 个普通分支正文和 next_check 同步给独立、未执行的 SQL 文本。xid 必填，预检独占隔离实例、保留 XID、空库与新连接，按需先建表。逐段标明连接、预期状态、错误与每步归属。先记录目标实际返回及完整行，再同连接立即 SHOW WARNINGS，再独立读回。将状态检查与新观察者 c2 的按键可见性分列。给确定状态下的正常和异常收尾，原连接只处理本组已确认归属的 XID，未知则停止并报告。禁止批量处置 RECOVER、处置不明分支或生成断连、进程、实例级操作，权限仅前提。最后检查本组残留。
