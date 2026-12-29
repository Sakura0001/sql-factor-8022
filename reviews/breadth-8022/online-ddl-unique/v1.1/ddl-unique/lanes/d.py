"""Operator-directed plans. No connections, server operations or background tasks."""
def cases():
    rows=[]
    def put(n,title,key,u,phase,steps,expect,init=None,checks=None,priority='P1',alter=''):
        rows.append(dict(id=f'D{n:02}',title=title,ddl=key,u=u.split(),priority=priority,phase=phase,
                         init=init or [],alter=alter,steps=steps,checks=checks or [
                         'SHOW CREATE TABLE t','SHOW INDEX FROM t','SELECT id,a,b FROM t ORDER BY id',
                         'SELECT b,COUNT(*) FROM t GROUP BY b HAVING COUNT(*)>1'],expect=expect))
    def note(s): return ('#',s)
    def b(s): return ('B',s)
    def c(s): return ('C',s)
    dup="INSERT INTO t(id,a,b,v,s) VALUES(3,30,100,33,'transient')"
    bad="INSERT INTO t(id,a,b,v,s) VALUES(3,10,300,33,'blocked')"
    marker="INSERT INTO t(id,a,b,v,s) VALUES(9,90,900,99,'marker')"
    seed='初始两行 (1,10,100)、(2,20,200)'
    put(1,'修复前后原缺陷原样对跑','K01','U01','CONTROL',[
        note('覆盖默认流程。向主会话取内网原缺陷最小复现材料，替换本例的占位初态、DDL、DML 和阶段。未提供则 BLOCKED。不要用通用 K01 代替。'),
        note('旧版及修复版各独立初始化，使用同一模式、参数、阶段和数据，各执行三次，逐次记录任务状态、键冲突、已提交集合和耗时。')],
        '至少一次旧版命中原症状，修复版三次均命中目标阶段并按契约完成。原复现若用其他表，按原表重写校验。没有旧版或原症状未复现则保留基线缺口。',priority='P0')
    put(2,'无冲突双基线','K01','U02','SCAN',[
        note('分两轮。第一轮跳过 B，第二轮按相同阶段提交标记。记录 DDL 正常耗时和阻塞时间。'),b(marker)],
        seed+'保持。首轮只有两行，次轮另有 (9,90,900)，无重复，ub 已生效。',priority='P0')
    put(3,'存量重复与新增冲突分离','K01','U14 U13','CONTROL',[
        note('覆盖默认流程。A 启动前执行 B 并确认已提交。'),b(dup),c('SELECT id FROM t WHERE b=100 ORDER BY id'),
        note('确认 1、3 后启动 A。若进入等待，只观察至批准时限，不再加压。与 A 组增量冲突对照。')],
        '存量冲突按独立契约拒绝或等待，拒绝时两条 b=100 的原始记录均在，ub 不生效。不能直接把存量拒绝判作修复失败。',priority='P0')
    put(4,'等待期间仅取消本次任务','K01','U41','SCAN',[
        b(dup),note('只在冲突已提交且任务处于等待处理状态时，通过产品提供的任务取消接口取消本例 A。记录已确认取消或切换已完成，不取消其他任务。')],
        '已确认取消时 ub 未发布，保留 id=1,2,3 和原约束。若提前拦截或任务已结束，未命中等待取消。')
    put(5,'冲突解除后恢复中取消','K01','U41 U43','APPLY',[
        b(dup),note('若写入成功且观察到冲突等待，继续修正，恢复回放时仅取消本任务。'),b('UPDATE t SET b=300 WHERE id=3'),
        note('在恢复进度与发布之间提交取消。记录任务最终唯一终态。')],
        '修正提交后 id=3 的 b=300 不丢失。确认取消则无 ub，若抢先完成则必须有有效 ub 并标明未命中取消窗口。')
    put(6,'未提交重复行的会话退出','K01','U42 U08','SCAN',[
        b('START TRANSACTION'),b(dup),note('在确认写入尚未提交后，关闭本例 B 客户端连接，禁用自动重连。'),c(marker)],
        seed+'与 id=9 各一份，id=3 不存在，锁释放，ub 可用。若提前拒绝，另记未命中。')
    put(7,'冲突修正、重试与重复提交','K01','U43 U14','CONTROL',[
        note('覆盖默认流程。启动前先制造存量冲突。'),b(dup),note('发起 A，等明确拒绝。若为长期等待策略，按 D04 处理，不并发重复提交。'),
        b('UPDATE t SET b=300 WHERE id=3'),note('先确认前次已结束，再由 A 重试相同 DDL，完成后再提交一次相同请求。')],
        '修复后 3 行 b 为 100、200、300。仅有一个 ub。重复提交按产品返回同一任务或名称重复，禁止额外副作用。')
    put(8,'专用副本的等待与回放恢复','K01','U44','SCAN',[
        note('仅在主会话书面放行的可丢弃独立实例，两轮分别选冲突等待时、解除后增量追赶时。没有恢复预案则 BLOCKED。'),
        b(dup),note('仅恢复轮在重复已提交时执行下面的修正。'),b('UPDATE t SET b=300 WHERE id=3'),
        note('已确认目标阶段后由内网值守人员按批准预案进行受控重启，恢复后用新会话查任务和提交明细，不盲重放。')],
        '已确认提交集合完整，未确认的事务独立对账。等待轮若仍有重复则不能发布唯一键。恢复轮核 b=300 与任务终态一致。')
    put(9,'复制追平后的主备一致性','R01','U45','APPLY',[
        note('仅限配有独立测试副本和可读位点的环境。'),b(bad),b(marker),
        note('任务结束后记录目标提交位点，等待副本追平后用新会话在两侧执行相同只读校验。超时不判断数据差异。')],
        seed+'及 (9,90,900) 在两侧一致，3 不存在。结构、ua 和后续正常事务复制状态一致。')
    put(10,'已有键失败后的正常通道','R01','U02 U03 U39','SCAN',[
        b(bad),c(marker),b("INSERT INTO t(id,a,b,v,s) VALUES(4,40,400,44,'next')")],
        seed+'和 id=4、9 各一行，3 被拒。重建成功，业务会话未因前次冲突失去正常写入能力。',priority='P0')
    put(11,'切换后同一请求重试','K01','U20 U43','POST',[
        note('先等 A 成功完成。'),b(dup),b(marker),b(marker),c('SELECT id,b FROM t WHERE b=900')],
        '重复 b=100 被拒。第一次标记成功，第二次相同主键被拒。id=9 恰有一行。',priority='P0')
    put(12,'连续建删与冲突交替','K01','U48','SCAN',[
        note('同一专库最多三轮，每轮由 A 创建 ub。首轮不写，次轮仅执行下列事务，末轮仅执行已提交重复写。'),
        b('START TRANSACTION'),b(dup),b('DELETE FROM t WHERE id=3'),b('COMMIT'),
        note('仅末轮执行下一条。'),b(dup),
        note('每轮先记录终态及资源，再仅移除本轮成功建立的 ub。末轮持续冲突按批准超时策略退出，禁止无界等待。')],
        '首两轮无残留，第三轮按持续冲突契约。每轮对比任务、临时对象、锁、资源水位，禁止累积重复索引。',priority='P2')
    put(13,'冲突比例和热点分布','R01','U46 U47 U39','SCAN',[
        note('按容量矩阵逐格重新初始化，先完成无压对照。按 PLAN.md 的确定性公式产生冲突与正常请求，在 A 结束或达到限额时停止。'),
        note('短事务与五条一批分开，B 处理冲突通道，C 独立提交标记，核逐笔提交和延迟。')],
        '逐次提交账本与终态行、旧键和索引一致。未确认提交先对账。没有约定阈值时报告实测分位数，不能判性能通过。',priority='P2')
    return rows
