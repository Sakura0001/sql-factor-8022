"""Independent Debug D-lane case designs. No connections or operations on import."""

BASE = ("CREATE TABLE t(id INT PRIMARY KEY,a INT NOT NULL,b INT NOT NULL,"
        "v VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, UNIQUE KEY ua(a)) ENGINE=InnoDB; "
        "INSERT INTO t VALUES (1,10,100,'one'),(2,20,200,'two');")
ADD = "ALTER TABLE t ADD UNIQUE KEY ub(b), ALGORITHM=INPLACE, LOCK=NONE;"
FORCE = "ALTER TABLE t FORCE, ALGORITHM=INPLACE, LOCK=NONE;"
BOTH = "ALTER TABLE t ADD UNIQUE KEY ub(b), ADD KEY iv(v), ALGORITHM=INPLACE, LOCK=NONE;"
DUP = "INSERT INTO t VALUES (3,30,100,'dup');"
OLD = "INSERT INTO t VALUES (3,10,300,'denied');"
FIX = "UPDATE t SET b=300 WHERE id=3 AND b=100;"
MARK = "INSERT INTO t VALUES (9,90,900,'marker');"
TEMP = "START TRANSACTION; " + DUP + " " + FIX + " COMMIT;"
READ = ("SHOW CREATE TABLE t; SHOW INDEX FROM t; SELECT * FROM t FORCE INDEX(PRIMARY) ORDER BY id; "
        "SELECT id,a,b,v FROM t FORCE INDEX(ua) WHERE a>0 ORDER BY a; "
        "SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1;")
PROBE = ("START TRANSACTION; INSERT INTO t VALUES (7,70,100,'probe'); ROLLBACK;")
RELEASE = " O 放行 D，按契约收终态。"
RETRY = " O 先读回原定义、已提交行和锁，确认上次已终止。D 新连接原样重试一次。"
REPL = " O 在独立主备按 recovery.md 记录本阶段 GTID、追平后两侧各执行 check_sql。"
ONLY = "人工独占可丢实例，按 recovery.md 的恢复边界执行。"
CANCEL = "O 仅对已核实属于本例且仍在执行的 D 请求取消一次，随后放开全部本例屏障并等任务终态。"
NEW_OK = "最终态契约下 ub 应成功，若按中间态拒绝须核契约并保留原表。"
RECOVER = ("人工在该点按隔离实例预案做一次受控中断与恢复。"
           "重连后先查原任务、表定义、锁、逐行提交集合，再按 recovery.md 有条件重试。")


def cases() -> list[dict]:
    """Build standalone execution cards. 'steps' supplements the coordinator protocol."""
    out = []

    def add(p, family, title, window, steps, expect, source, ddl=ADD, setup=BASE, check=READ):
        out.append(dict(id=f"H{len(out)+1:03d}", lane="D", priority=f"P{p}", family=family,
                        title=title, setup=setup, ddl=ddl, window=window, steps=steps,
                        expect=expect, check_sql=check, source=source))

    # Error ownership and negative controls.
    for write, result, condition in [
        ("", "仅 1、2。", "无写入"),
        ("W1 " + MARK, "仅 1、2、9。", "无冲突写"),
        ("W1 " + OLD + " 取 ua 冲突诊断。W2 " + MARK, "3 被拒，1、2、9 各一次。", "旧键 1062"),
        ("W1 INSERT INTO t VALUES (1,30,300,'denied'); 取 PRIMARY 冲突诊断。W2 " + MARK,
         "1 原值未改，1、2、9 各一次。", "主键 1062"),
    ]:
        add(0, "错误归属", "FORCE × " + condition + " × 同点对照", "BUILD",
            "D 停在已允许写入的重建点。" + write + RELEASE,
            "重建完成，ua 保留，D 不得误报重复。" + result,
            "v1 D02/D10，8.0.41-F015 #115511 衍生对照", FORCE)

    add(0, "错误归属", "新增唯一 × 同事务旧键失败 × 继续改键提交", "REPLAY",
        "W1 START TRANSACTION; " + DUP + " INSERT INTO t VALUES (4,20,400,'denied'); "
        "记录 ua 重复后 W1 " + FIX + " COMMIT; W2 " + MARK + RELEASE,
        "4 不存在，3 的 b=300，1、2、9 不变。ua 失败只影响本条语句。" + NEW_OK,
        "v1 D10 扩展，BUG-104626")
    add(0, "错误归属", "新增唯一 × 旧键重复 × 另一笔新键持续冲突", "BUILD",
        "W1 " + OLD + " 取 ua 诊断。W2 INSERT INTO t VALUES (4,40,200,'persist'); " + MARK +
        RELEASE + " 若 4 已提交且 D 明确失败，W2 UPDATE t SET b=400 WHERE id=4;" + RETRY,
        "3 永不存在。4 若提交，失败时保留 1、2、4、9 且 b=200 两行，ub 不可有效。"
        "失败归因新键而非 ua。修正后仅 4 对应 400，重试发布一个 ub。4 被提前拒则不修正，记分支。",
        "v1 D03/D07/D10 交叉")
    add(0, "错误归属", "新键重复 × 行锁超时 × 回滚修正失败后重试", "BUILD",
        "W1 " + DUP + " START TRANSACTION; SELECT id FROM t WHERE id=3 FOR UPDATE; "
        "W2 SET SESSION innodb_lock_wait_timeout=1; START TRANSACTION; " + FIX +
        " 捕获行锁超时后 W2 ROLLBACK; W1 COMMIT; W2 START TRANSACTION; " + FIX + " COMMIT;" + RELEASE,
        "首次改键被 3 的行锁阻塞并超时，二次更新恰一行。仅 1、2、3 且 3.b=300。"
        "超时属于 W2，未观察到行锁则未命中。" + NEW_OK,
        "推导，超时错误与键冲突错误不可共用任务状态")
    add(0, "错误归属", "新键暂重 × 长读事务持有 MDL × 最终 MDL 升级超时", "BUILD",
        "D 发 DDL 前 SET SESSION lock_wait_timeout=2; O 确认构建暂停。W1 " + TEMP +
        " W2 START TRANSACTION; SELECT id FROM t WHERE id=1; O 放行 D，核 D 的 EXCLUSIVE PENDING。"
        "等 D 返回或 5 秒上限即 W2 ROLLBACK; 若 D 已明确因 MDL 超时终止，" + RETRY,
        "只有观察到 D 等 W2 升级元数据锁才命中。失败时无 ub，3.b=300 已提交。"
        "独立重试成功。若较早出现 1062，另归回放分支，不算超时。",
        "v1 D07，在线 DDL 失败条件")
    add(1, "错误归属", "预留同名普通索引 × 存量重复 × 两阶段修复", "OFFLINE",
        "初态含 ub(v) 与重复 b。D 发 DDL。若同名失败且原定义完好，D ALTER TABLE t DROP INDEX ub; "
        "再发原 DDL，等存量拒绝。确认第二次已终止后 W1 " + FIX + " D 第三次发原 DDL。",
        "第一次因名称拒绝且普通索引未被替换，第二次按存量契约不带重发布。"
        "第三次仅一个 UNIQUE ub(b)，3.b=300。若第二次等待，按上限退出，不重复提交。",
        "v1 D15/D03", setup=BASE + " ALTER TABLE t ADD KEY ub(v); " + DUP)

    # A known terminal result is required before a fresh DDL.
    for operation, ddl, evidence in [
        ("两索引同建", BOTH, "ub 与 iv 同时出现或同时不存在"),
        ("复合变更重建", "ALTER TABLE t FORCE, ADD UNIQUE KEY ub(b), ALGORITHM=INPLACE, LOCK=NONE;",
         "重建结果与 ub 定义同一终态"),
        ("已有键替换", "ALTER TABLE t DROP INDEX ua, ADD UNIQUE KEY ub(b), ALGORITHM=INPLACE, LOCK=NONE;",
         "原 ua 保留到成功替换，成功后只留 ub"),
    ]:
        check = READ if operation != "已有键替换" else READ.replace(" FORCE INDEX(ua)", "")
        add(0, "原子回退", operation + " × 持续重复 × 修正后同名重提", "REPLAY",
            "W1 " + DUP + " W2 " + MARK + RELEASE +
            " 若 3 已提交且 D 确认拒绝，先用 check_sql 留存初次失败快照，再 W1 " + FIX + RETRY,
            "3 提交时 100 属 1、3，首次不得带重复发布，失败后原结构、1、2、3、9 均在。"
            "改键重试后 3.b=300，" + evidence + "。等待策略单列，任务未终止禁止重提。",
            "v1 D07/U18 推导", ddl, check=check)
    add(1, "原子回退", "COPY 存量重复拒绝 × 切换 INPLACE × 同名重建", "OFFLINE",
        "D 用 COPY 处理初态。确认存量拒绝且无 ub，W1 " + FIX + " D " + ADD + " W2 " + PROBE,
        "首次失败保留原表与重复行 1、3。随后 ub 成功，探针 7 命中 ub 被拒，终态仅 1、2、3 且 3.b=300。"
        "未模拟内部日志故障。",
        "8.0.29-F022 衍生，v1 D07", "ALTER TABLE t ADD UNIQUE KEY ub(b), ALGORITHM=COPY;",
        BASE + " " + DUP)
    add(1, "原子回退", "预编译 DDL × 首轮冲突拒绝 × 复用句柄 × 重名", "OFFLINE",
        "D 在同连接先 PREPARE h FROM '" + ADD.rstrip(';') + "'; 以 EXECUTE h; 发 DDL。"
        "若存量拒绝，W1 " + FIX + " D EXECUTE h; 成功后 D EXECUTE h; 留诊断后 DEALLOCATE PREPARE h;",
        "句柄复用先拒绝后发布，最后一次按同名策略处理。ub 仅一份，3.b=300。"
        "若接口不支持预编译，记录入口不适用。",
        "8.0.40-F046 #35221658 衍生，v1 D07", setup=BASE + " " + DUP)
    add(1, "原子回退", "即时加列历史 × 已有键重复 × FORCE 与新唯一同建", "BUILD",
        "初态先核 1、2 读出 gen=7，D 暂停。W1 INSERT INTO t VALUES (3,10,300,'denied',8); "
        "提取 ua 重复，W2 INSERT INTO t VALUES (4,40,400,'valid',9);" + RELEASE,
        "重建与 ub 同时完成。仅 1、2、4，gen 分别为 7、7、9。ua 拒绝不能中止重建。"
        "未发生 INSTANT 加列则该历史路径未覆盖。",
        "8.0.32-F005 #106279，8.0.41-F015 #115511 衍生",
        "ALTER TABLE t FORCE, ADD UNIQUE KEY ub(b), ALGORITHM=INPLACE, LOCK=NONE;",
        BASE + " ALTER TABLE t ADD COLUMN gen INT NOT NULL DEFAULT 7, ALGORITHM=INSTANT;")


    # Cancel only this case's active D request. Never assume SQL cancellation won.
    for window in ("BUILD", "REPLAY"):
        for how, write, after, rows, treatment in [
            ("已提交暂重", TEMP, "", "3.b=300，9.b=900，1、2 不变", "若 D 已发布，ub 必须有效"),
            ("已提交持续重复", DUP, FIX, "3.b=100，9.b=900，1、2 不变", "有重复时不得发布 ub"),
            ("已回滚重复", "START TRANSACTION; " + DUP + " ROLLBACK;", "",
             "3 不存在，1、2、9 各一次", "若 D 已发布，ub 必须有效"),
        ]:
            add(1, "取消", "双索引 × " + window + " × " + how + " × 取消", window,
                "W1 " + write + " W2 " + MARK + " " + CANCEL +
                " 先查原子性。仅当确认取消且无新索引时，" + ("W1 " + after if after else "") + RETRY,
                rows + "。取消确认后 ub、iv 都不存在。" + treatment + "。"
                "取消落后任务终态记未命中。重试成功后两键都在，若存在 3 则其 b=300。",
                "v1 D04/D05，U18/U41/U43", BOTH)
    add(1, "取消", "同一 D 连接 × 旧键失败 × 取消后重用", "BUILD",
        "W1 " + OLD + " 取 ua 诊断。W2 " + MARK + " " + CANCEL +
        " 仅确认本语句已取消且 D 仍可用时，复用 D 清除本例动作，D SELECT 1; 再发同一 DDL。",
        "第一任务已终止，语句级取消不污染下一次正常重建。第二次完成，仅 1、2、9，3 不存在。"
        "连接级取消不算命中复用。",
        "v1 D10/D04，语句状态复用推导", FORCE)
    add(1, "取消", "最终排他锁 × 异步重复写 × 取消与发布竞态", "FINAL",
        "O 确认 D 已取得排他 MDL。W1 异步发 " + DUP + " O 看到 W1 排队后，" + CANCEL +
        " 收 W1 结果，W2 " + MARK + " 若确认取消且 3 已提交，先留快照再 W1 " + FIX + RETRY,
        "若 D 先发布，W1 被 ub 拒绝，只有 1、2、9。取消胜出时无 ub，W1 若提交则 3.b=100，"
        "修正重试后 3.b=300。若 W1 超时，单列为排队超时，禁止推断写入成功。",
        "推导，发布时刻与请求生效顺序")
    add(1, "取消", "持续冲突 × 已进入产品等待 × 取消后键所有者移交", "REPLAY",
        "W1 " + DUP + " O 放行 D。仅当 D 无终态且产品明确进入可取消的冲突等待，" + CANCEL +
        " 确认取消并查原表后 W2 DELETE FROM t WHERE id=1 AND b=100;" + RETRY,
        "取消时 1、2、3 均在且无 ub。重提后仅 2、3，b=100 属 3。没有冲突等待能力则条件不适用。",
        "v1 D04，冲突任务重试不得复用旧所有者")
    add(1, "取消", "跨批次修正 × D 已消费改键 × 取消", "SPLIT",
        "W1 " + DUP + " O 放行第一个屏障，证实 D 在批次 n 识别 100 重复且未终止。"
        "在下一可写屏障 W2 " + FIX + " O 放行，须另有跟踪点证明改键已应用且尚未发布。" +
        CANCEL + " 仅确认取消时，" + RETRY,
        "先留 3.b=300 且无 ub 的取消快照，重试后 1、2、3 与 ub 一致。"
        "无法区分两批或没有发布前证据则不计命中。",
        "v1 D05，BUG-117237 衍生")
    add(0, "连接退出", "写连接退出 × 未提交重复 × 原主键复用", "REPLAY",
        "W1 START TRANSACTION; " + DUP + " 核 W1 自见 3，关闭 W1 客户端，不提交。"
        "O 确认 W1 事务清除，W2 INSERT INTO t VALUES (3,30,300,'reuse');" + RELEASE,
        "旧事务回滚，最终 3 载荷必须为 reuse，b=300。1、2 原值，ub 有效，"
        "无旧回滚记录误删重插行。未插入首条重复则未命中。",
        "v1 D06，BUG-116142 衍生")
    add(1, "连接退出", "写连接退出 × 已提交重复 × 未提交修正撤销", "BUILD",
        "W1 " + DUP + " START TRANSACTION; " + FIX +
        " 关 W1 客户端。O 确认事务消失。W2 SELECT b FROM t WHERE id=3; 读到 100 后，" +
        RELEASE + " 若 D 已明确失败，W2 " + FIX + RETRY,
        "单独提交的重复仍有效，不能依据未提交改键发布。失败后 3.b=100，修正并重试后 ub 生效，3.b=300。",
        "v1 D06 逆向")
    add(0, "确认丢失", "COMMIT 回执未记账 × 暂重修正 × 重发同主键", "REPLAY",
        "W1 " + TEMP + " 仅在测试账本屏蔽成功回执，禁用驱动自动重试。W2 SELECT * FROM t WHERE id=3; "
        "证实 3 已提交后，W2 INSERT INTO t VALUES (3,30,300,'dup'); 取重复诊断。" + RELEASE,
        "第二次写不产生新行。仅有 1、2、3，3.b=300 且载荷 dup。主键或旧键重复来自重发方。" + NEW_OK,
        "v1 D14，客户端业务幂等")
    add(0, "确认丢失", "DDL 回执未记账 × 同名重提 × 约束探针", "POST",
        "D 成功仅在测试账本屏蔽回执。O 先查任务与两索引定义，确认终态后 D 原样提交一次。W1 " +
        PROBE + " W2 " + MARK,
        "重复提单按契约返回同任务或重名拒绝，ub、iv 各一次，7 因 ub 失败，1、2、9 各一次。"
        "保留首个任务成功证据，不能把重复提单失败归为 DDL 停止。",
        "v1 D07/D11，U18/U43", BOTH)
    add(1, "确认丢失", "发布后 × 旧请求预编译 × 重执行", "POST",
        "在 D 发起前 W1 PREPARE ins FROM 'INSERT INTO t VALUES(3,30,?,''prepared'')'; "
        "D 成功发布后 W1 SET @b=100; EXECUTE ins USING @b; 取 ub 诊断。"
        "W1 SET @b=300; EXECUTE ins USING @b; DEALLOCATE PREPARE ins;",
        "首次执行不得越过新约束，第二次恰一行。只有 1、2、3，3.b=300 且 v=prepared。",
        "8.0.40-F046 衍生，元数据变更与重准备")

    # Two-phase mechanism hooks require the target branch's own instrumentation.
    for count, info in [(0, "首次检查前"), (1, "第一次重试前"), (2, "第二次重试前")]:
        add(0 if count == 1 else 1, "冲突重试", "新键暂重 × " + info + "解除 × 任务不变", "SPLIT",
            "需分支具备可写检查点。W1 " + DUP +
            f" O 放行收集点，观察同一任务对键 100 已报告冲突 {count} 次，在第 {count+1} 次重检前的可写点暂停。"
            "W2 " + FIX + " " + MARK + RELEASE,
            f"按日志核计数与归属，修正前应有 {count} 次已证实冲突。"
            "承诺原任务继续时任务不得被静默替换，1、2、3、9 各一次，3.b=300，ub 有效。"
            "策略无该次检查则本格不适用。",
            "v1 D05/D07，冲突重试边界推导")
    add(1, "冲突重试", "先解 100 × 迁移冲突到 200 × 再解除", "SPLIT",
        "W1 " + DUP + " O 放行，确认任务记录 100 冲突。可写点 W2 UPDATE t SET b=200 WHERE id=3; "
        "O 放行并观察 200 冲突，下一次可写检查前 W1 " + FIX.replace("b=100", "b=200") + RELEASE,
        "100 冲突消失不能直接宣告全局成功，2 与 3 共享 200 时禁止发布。最后 3.b=300，"
        "在重试契约内继续时只有一个 ub。缺第二次键级证据记未命中。",
        "推导，冲突集合错误清空")
    add(1, "冲突重试", "仅改载荷 × 仍重复 × 等待或重试耗尽", "SPLIT",
        "W1 " + DUP + " O 放行，任务报告键 100 冲突后在下一可写点 W2 UPDATE t SET v='same-key' WHERE id=3; "
        "O 放开全部屏障，观察至契约上限或 30 秒，先到即停。任务仍活跃则按取消流程收尾。",
        "100 仍属 1、3，3 载荷 same-key 必须保留，ub 不得发布。"
        "触达契约预算时比对计数和终态，若 30 秒早于预算只记未完成，不判耗尽。",
        "推导，冲突重试进度与伪修正")


    # Explicit ceilings. Statement count is the load request, never proof of logged bytes.
    wide = (BASE.replace("VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin", "VARBINARY(1024)") +
            " CREATE TABLE digit(d INT PRIMARY KEY) ENGINE=InnoDB; "
            "INSERT INTO digit VALUES (0),(1),(2),(3),(4),(5),(6),(7),(8),(9);")
    for batches in (1, 8, 16):
        for transient in (False, True):
            write = TEMP if transient else "INSERT INTO t VALUES (3,30,300,'dup');"
            add(2, "日志容量", f"双索引 × {batches} 批宽键 × " + ("暂重改键" if transient else "合法同终态"),
                "BUILD",
                ONLY + "预先记录 online log 配额与分块大小。W1 " + write +
                f" W2 对整数 i=0..{batches-1} 逐次把 :i 换成十进制字面量，自动提交，每批单独取回执。"
                "INSERT INTO t SELECT n,n,n,RPAD(CAST(n AS CHAR),1024,'x') FROM "
                "(SELECT 1000+100*:i+10*x.d+y.d AS n FROM digit x CROSS JOIN digit y) AS src; "
                "每秒至多 4 批，首个异常或 5 秒即停并记录实际日志水位。" + RELEASE +
                " 若 D 因容量明确失败且数据无重复，" + RETRY,
                f"正常上限新增 {batches*100} 个连续主键，每个 n 的 a=b=n 且载荷按公式逐字节相等。"
                "只计已确认提交的批次，未决单列。3.b=300。日志超限与 1062 分别归因，"
                "失败无 ub、iv，重试后两者完整。缺实测水位不得声称已跨限。",
                "8.0.36-F004 #35115601，v1 D13，在线 DDL 空间要求", BOTH, wide,
                READ + " SELECT id FROM t WHERE id>=1000 AND "
                "(id<>a OR id<>b OR v<>BINARY RPAD(CAST(id AS CHAR),1024,'x')) ORDER BY id;")
    for style in ("单热点", "双热点"):
        for freq in (1, 4, 16):
            seq = list(range(1, 17))
            keys = [(i, (10 if style == "单热点" or (i // freq) % 2 else 20)
                     if i % freq == 0 else 1000 + i) for i in seq]
            # A single conflict at slot 16 cannot distinguish hot-key distributions.
            if style == "双热点" and freq == 16:
                continue
            add(2, "限量冲突", f"FORCE × {style} × {16//freq}/16 旧键重复", "BUILD",
                ONLY + " W1 依次按 (i,k)=" + ",".join(f"({i},{k})" for i, k in keys) +
                " 代入整数，自动提交 INSERT INTO t VALUES (1000+:i,:k,2000+:i,'hot'); "
                "每秒最多 4 次，遇预期以外的错误、D 提前结束或 5 秒即停。W2 在第 8 次后 " + MARK + RELEASE,
                f"完整轮中共 {16//freq} 个 ua 拒绝，原始两行与标记 9 都在，"
                f"另有 {16-16//freq} 行，实际主键为 1000+i 且仅含 i 非 {freq} 倍数的写入。"
                "D 完成且未被写侧错误污染。部分轮按账本核行但不计达标。",
                "v1 D13，8.0.26-F036 #32617942 衍生", FORCE)

    add(2, "对象清理", "同库同名 × 成功与存量拒绝交替 × 索引残留", "OFFLINE",
        ONLY + " 共 3 轮，D 每轮只发一次原 DDL。第一轮发布后核定义，D ALTER TABLE t DROP INDEX ub; "
        "第二轮前 W1 " + DUP + " 若第二轮明确拒绝，查旧定义与锁，W1 " + FIX +
        " 第三轮重发。每轮新取任务号，若任务未终止即停，不叠加新任务。",
        "第一轮仅 1、2。第二轮无 ub 且 3.b=100。第三轮 1、2、3 且 3.b=300，只有一个 ub，"
        "无前轮残留锁、任务或持续上升的未清理对象数。等待策略按契约另记。",
        "8.0.33-F004 #108925 衍生，v1 D12")
    add(2, "日志配置", "受支持的日志加密配置 × 暂重改键 × 表重建", "BUILD",
        ONLY + "先由平台证明本轮 DDL 行日志是否经加密读取，未配置密钥服务则不改配置。"
        "W1 " + TEMP + " W2 " + MARK + RELEASE + " 与另一预配的未加密隔离实例同调度对照。",
        "两侧 1、2、3、9 相同，3.b=300。密钥服务或校验失败单列，不能解释为重复键。"
        "普通事务日志加密开关不足以证明该行日志路径。" + NEW_OK,
        "8.0.24-F032 #99938 衍生，v1 D02",
        "ALTER TABLE t FORCE, ADD UNIQUE KEY ub(b), ALGORITHM=INPLACE, LOCK=NONE;")

    # Replica verification is read-only. Take separate barriers at failure and retry.
    for kind, dml, ddl, target in [
        ("已有唯一拒绝", OLD + " 留 ua 诊断。", FORCE, "3 不存在，ua 完整，只有 1、2、9"),
        ("同事务暂重后修正", TEMP, ADD, "3.b=300 且 v=dup，1、2、3、9 均在"),
        ("跨事务删除旧所有者", DUP + " DELETE FROM t WHERE id=1;", ADD,
         "b=100 只属 3，2、3、9 均在，1 不存在"),
        ("双索引持续重复", DUP, BOTH, "若已提交，1、3 共享 100，2、9 在，无 ub 和 iv"),
    ]:
        again = (" 若持续重复且首轮 D 已确认失败，追平后 W1 " + FIX + RETRY + REPL
                 if kind == "双索引持续重复" else "")
        add(1, "主备对账", "ROW 复制 × " + kind + " × 追平后读回", "BUILD",
            "仅在无过滤的独立 ROW 主备。源端 W1 " + dml + " W2 " + MARK + RELEASE + REPL + again,
            target + "。主备逐行、约束、定义和后续事务进度一致。"
            "若修正重试，第二个追平点 3.b=300 且 ub、iv 均存在。未追平不判行差。",
            "v1 D09，8.0.26-F068 #31636339 衍生", ddl)
    prefix = (BASE + " ALTER TABLE t ADD UNIQUE KEY up(b,v(3));")
    add(1, "主备对账", "ROW 并行回放 × 复合前缀唯一 × 不同主键交接", "BUILD",
        "仅独立 ROW 主备且具备并行回放。源端 W1 INSERT INTO t VALUES (3,30,100,'one-X'); "
        "确认 up 拒绝后 W1 DELETE FROM t WHERE id=1; 确认提交后 W2 INSERT INTO t VALUES (4,40,100,'one-Y'); "
        "W1 " + MARK + RELEASE + REPL + " 采集事务依赖与实际工作线程证据。",
        "源端、追平副本仅 2、4、9，(100,'one') 只归 4。不可因 1 与 4 主键不同乱序回放。"
        "无写集合提取证据仅能证明终态一致，不能证明依赖路径。",
        "8.0.35-F008 #111027，8.0.26-F068 #31636339", FORCE, prefix,
        READ + " SELECT id,v FROM t FORCE INDEX(up) WHERE b=100 AND v LIKE 'one%' ORDER BY id;")
    add(2, "主备对账", "专用副本 × 已知一次事务重试 × 跨键改写", "BUILD",
        ONLY + "仅预配可观测单次事务重试的主备。源端 W1 " + DUP + " W2 " + FIX +
        " 由平台在副本应用改键事务时仅触发一次可重试返回。源端 W1 " + MARK + RELEASE +
        REPL + " 记录改键事务标识与重试次数，禁止跳过事件。",
        "追平后仅 1、2、3、9，3.b=300，v=dup，任务终态与两侧结构一致。"
        "未观察到同一事务重试不计此路径。持续重试立即停止注入。",
        "8.0.26-F063 #32590974 与 v1 D09 衍生")
    add(2, "主备切换", "先追平 × 晋升副本 × 重放旧请求", "POST",
        ONLY + "独立可切换主备，D 成功发布后 W1 " + MARK + REPL +
        " 人工按预案隔离旧写端并晋升已追平副本。新写端 W1 " + DUP + " 取 ub 拒绝。W2 " +
        MARK + " 取重复诊断。W2 INSERT INTO t VALUES (4,40,400,'next');",
        "确认只有一个写端。新写端仅 1、2、4、9，3 被拒，9 恰一次，ub 与 ua 有效，"
        "旧请求不应创建重复任务。切换未完成不追加写入。",
        "v1 D09/D11，发布状态持久性推导")


    # Cases with disruptive manual actions remain opt-in; no shell commands are emitted.
    for window in ("BUILD", "REPLAY"):
        for shape, write, outcome in [
            ("未提交冲突", "START TRANSACTION; " + DUP + " 不提交，确认 W1 自见 3。",
             "恢复后仅 1、2、9，3 必须撤销"),
            ("已提交持续重复", DUP, "恢复后仅 1、2、3、9，3.b=100 且不得发布 ub"),
            ("已提交修正", TEMP, "恢复后仅 1、2、3、9，3.b=300"),
        ]:
            add(2, "人工恢复", f"双索引 × {window} × {shape} × 受控中断", window,
                ONLY + "W1 " + write + " W2 " + MARK +
                " O 保留 D 暂停证据和 W2 提交证据，" + RECOVER,
                outcome + "。ub、iv 只能同在或同无。任务回滚后原 ua 仍拒绝重复。"
                "恢复首张快照与后续修正、重试的快照分开保留。",
                "8.0.27-F027 #99174，v1 D08", BOTH)
    add(2, "人工恢复", "冲突修正已消费 × 进度持久化 × 中断后续作", "SPLIT",
        ONLY + "W1 " + DUP + " O 放行，确认 D 处理到 100 冲突。下一可写点 W2 " + FIX +
        " O 放行，凭任务检查点证实改键已消费并已持久化，但尚未发布。" + RECOVER,
        "仅 1、2、3，3.b=300。若产品承诺续作，核恢复任务关联、偏移和改键只应用一次。"
        "若按契约回退，旧定义可用后再重提。无进度证据不计命中。",
        "8.0.27-F027 #99174，v1 D08")
    add(2, "人工恢复", "排他锁 × 排队重复写未执行 × 提交前中断", "FINAL",
        ONLY + "O 确认排他锁与 D 尚无持久化提交决定。W1 异步发 " + DUP +
        " 仅当 O 确认 W1 正在等待该表 MDL 且尚未进入行写入，" + RECOVER,
        "仅 1、2，无 3。若 D 已终止回退则原 ua 有效，ub 与 iv 都不存在。"
        "续作策略核最终两键同时有效。锁证据不足或 W1 已入引擎时需独立对账。",
        "v1 D08/U17，排队请求的提交边界", BOTH)
    add(2, "人工恢复", "已发布 × 新键拒绝 × 恢复后同名重提", "POST",
        ONLY + "确认 D 已持久成功。W1 " + DUP + " 记录 ub 拒绝。W2 " + MARK +
        " 确认提交后，" + RECOVER +
        " 仅当原任务已确认成功且两键均在，D 原样再发一次。W1 " + PROBE,
        "恢复即有 ub、iv 各一次，仅 1、2、9。重提返回同任务或重名诊断，不得出现第二组索引。"
        "7 命中 ub，回滚后所有值不变。",
        "v1 D08/D11，提交后持久性", BOTH)
    return out

