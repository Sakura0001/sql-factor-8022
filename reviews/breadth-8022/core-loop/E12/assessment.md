# 第 88 轮 E12 · MySQL 8.0.22 XA START / BEGIN 与 XA END

**退回 E12R1，暂不接入阅读版。** 23:45 原会话 88 轮 3175 步[交接](../../../../breadth-work/handoff/e12.md)。[结构检查](check.log)通过 2 主题、10 分支、34 链接、6 个文件，冻结 1394/1394 未变。仅做静态文档与已有证据核对，未运行 SQL、数据库或交付脚本。

[独立审查](audit.log)按 7 个运行、137 个不同步骤逐一核对 192 条关联。两页与 scope 中的 run、seq、连接、SQL、errno、结果和诊断码检查无遗漏，包括 4 条空结果引用、36 条含诊断的引用。历史表保留 5 pending、5 observed、0 绑定。保留 xa-recover2 #35–36 和 xa-supp #20 的同一 c1 已准备其他 XID 的上下文。以下问题来自摘要和未执行设计。

## E12R1 五项返修

1. 两篇第 16–18 行把 xid 写成可选。与 [START](../../../../docs/sql-8022/tx/15.3-XA-START.md) 及 [END](../../../../docs/sql-8022/tx/15.3-XA-END.md) 基本写法对齐，分别为 `XA {START|BEGIN} xid [JOIN|RESUME]`、`XA END xid [SUSPEND [FOR MIGRATE]]`，xid 中 gtrid 必填，bqual、formatID 依次可选。可写形式与 8.0.22 实测 1398 分列。xa-basic #27–32 没有 RESUME，#28 只作上下文，不可用其单独断言自动提交或可见性。RESUME 另引 xa-recover2。START B5 的 64 字节 bqual 成功与最大 formatID 成功是 B2 旁证，注明来源，不改 B5 步骤。区分 xa-basic #44–45 的无活动分支、#32 的回滚与 END B3 新设的 ACTIVE 错配，后者不能据前者预填 1399，未知预期列待验。不要把 1397 泛化到所有未知 XID。
2. START B2、B3 在空库中直接向 e12_t、e12_j 插入，前者还清掉未创建的表。建表及初态核查在 XA 外，逐例用独占 InnoDB 表、唯一键、读回和残留检查。无须写表的组可删去全部相应 DML 与清理。B2 声称双连接不同 bqual，却只有 c1 操作，另给 c1/c2 两个分支同 gtrid 和 formatID、不同 bqual 的固定时序，按无序集合核 RECOVER 两行、长度与字节，各自原连接决议。B3 若保留失败后普通 INSERT 须给独立受控对照，否则删去未落地的结论。
3. END B1 在 c1 的 END 和 ROLLBACK 之间读数，未指定独立观察者。使用新 c2、明确 autocommit 和隔离级别、避免旧快照，每次按键读。区分 END 后、PREPARE 后、提交或回滚后的读回，与 c1 的状态和 RECOVER 结果分列。END B3 的 ACTIVE 内 DDL 是专设负例，和 XA 外正常建表区分，检查 e12_ddl 不存在及意外成功的残留。END B5 的 p3/p4 也补按键读回。START B1 的别名对照不要同时更改决议方式，ONE PHASE 另列。START B5 的 formatID 对照固定其他分量，在已结束的独立组之间只改变目标因子。
4. 各组明确只在独占的隔离测试环境使用本组保留的新 XID。空库本身不能证明 XID 可用，RECOVER 空集也不能排除 ACTIVE 或 IDLE。各自标明真实字节、连接、未决集合与状态。去掉与实际字面量不符的 e12_*、e12_l* 等统称和未列完整的 XID 清单。例中固定十六进制、位值和极限长度只在独占环境使用。正常和异常均写清 ACTIVE、IDLE、PREPARED、已决、本地事务的分路收尾，先确认本组归属、当前状态及前一语句返回，意外成功或失败停止原路径，状态不明只记录，不批量处理 RECOVER 或操作不明 XID。清理仅限本组成功创建且确认归属的对象，最后核残留。
5. 全文与 next_check 同步，显式标注目标实际返回、完整行和同连接立即 SHOW WARNINGS，再独立读回。原稿遗漏 14 处 RECOVER、3 处 CONVERT XID 的即时诊断及部分初始化语句。普通读回和初始化若非诊断目标请标明。保留原分支内完整逐步历史表格式、引用与原等级，交接只报告实际完成项。

按[预检](precheck.md)提交完整替代稿，禁止修改 E12 或审查文件。验收方复跑结构、冻结和 E12/audit_refs.py e12r1，并复核双连接、负例、清理与版本边界。
