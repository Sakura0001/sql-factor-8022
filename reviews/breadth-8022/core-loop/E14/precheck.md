# E14 · MySQL 8.0.22 XA COMMIT 与 XA ROLLBACK

[计划](../PLAN.md) · [步骤表](step-map.jsonl) · [前批](../E13R1/assessment.md)。共 9 个运行、174 条引用、123 个不同步骤。4 pending、4 observed、1 restricted、1 candidate。

1. 两个主题各 5 分支，保留逐分支原等级，全部 criteria_steps=[]，按运行分组列完整 run#seq、conn、errno、关键 rows、诊断，scope 和正文参照 E13R1 历史表。COMMIT B4、ROLLBACK B5（虽 observed 只留脱敏历史和缺口）、其他分支引用的跨连接决议、会话变化和敏感背景仅脱敏历史，禁止给终止命令、真实连接号、复现、跨连接决议或批量处置方案。COMMIT B5 candidate 保留 12 条原引用，仅作背景和缺口。
2. COMMIT B1 的 xa-basic #9/10/12/13 x1、#17–20 g1,b1,7 逐组写清提交与计数。#86–88 hex x9 实际 ROLLBACK 不得当作提交。#76–83 保存点 + ONE PHASE，#83 的 IN(5,6) 计数 1 不证明具体保留值。B2 的 xa-states #16、18、23 在 ACTIVE、IDLE、PREPARED 尝试 ONE PHASE 分别 1399/0/1399，#24 仍有 z4，#25 回滚，#26 空集仅 ROLLBACK B1。xa-basic #53 IDLE 直接 COMMIT 1399，#25 是 x2 的 ONE PHASE 后空集。B3 的 xa-basic #44、46、47、50 按语句和现场区分 1397/1399，xa-recover2 #28 c2/29 c1 仅历史。
3. ROLLBACK B1 的 xa-recover2 #9–12、13/14/16–18 分别 PREPARED 和 IDLE。xa-states #29 ACTIVE 时 1399，#30–32 END 后回滚计数 0，#25–26 单独列回滚后空集。B2 的 xa-basic #51 ACTIVE 与 #54、56 的正常及重复回滚分开。xa-hex-xid #12 准备的是 0x00，#13 回滚不同 XID 1399，#16 只回滚 0x00。B3 及 COMMIT B5 的 xa-basic #72–75 是 MEMORY 写入与回滚，无最终行读回，1196 仅诊断。R2/readback/xa 只属 E13 PREPARE B6 旁证，禁止迁移绑定。xa-recover2 #12 的 0 只证明其表与指定键，另写独立按值对照。
4. ROLLBACK B4 正确按字节核长度与 RECOVER 4 列。省略 formatID 为 1，g4+64 字节 bqual 共 66 字节，最大 formatID 4294967295。xa-hex-xid #17 的 -1 为客户端解码失败伴重连，不能判为服务端错误或空集。单行二进制新设计先 CONVERT XID，确认客户端可保留原始字节，有异常即停。版本限定 8.0.22，不代入 8.0.29。XA COMMIT xid [ONE PHASE]、XA ROLLBACK xid，xid 必填。
5. 7 个普通分支（COMMIT B1/2/3，ROLLBACK B1/2/3/4）正文与 next_check 各给独立文本 SQL，空库初始、专用原连接、本组独占保留 XID、表预检、建表在事务外、按状态逐步预期、即时同连接 SHOW WARNINGS 前记录返回/行、独立 c2 新观察者无旧快照和已准备事务、逐键读回与清理，明确各步连接，意外成功或失败即停。仅原连接已确认归属和状态才清理，ACTIVE 先 END、IDLE/PREPARED 按计划、已决不再操作，未知仅记录。已决重复等负例与正常清理分开。只给必要权限前提。禁止操作数据库、实例，不执行示例。
