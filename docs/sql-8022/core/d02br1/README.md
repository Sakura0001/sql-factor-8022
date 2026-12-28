# MySQL 8.0.22 核心因子 D02bR1：UPDATE、UPDATE MULTI TABLE、DELETE、DELETE MULTI TABLE、LOAD DATA（首轮返修）

> 文档复核版，保留历史判据。新增对照尚未在 MySQL 8.0.22 执行。

**任务标记**　`SQL8022-CORE-D02bR1-d7e22b3e0afc`（D02b 首轮返修；完整替代件）

[核心因子审查报告](../../../../reviews/breadth-8022/core-20261221/README.md) · [逐主题 CSV](../../../../reviews/breadth-8022/core-20261221/topics.csv) · [D02b 验收准备](../../../../reviews/breadth-8022/core-loop/D02b/precheck.md) · [D02b 首轮复核/七组返修](../../../../reviews/breadth-8022/core-loop/D02b/assessment.md) · [本批交接](../../../../breadth-work/handoff/d02br1.md)

本目录是 **D02b 首轮返修（D02bR1）完整替代件**：5 主题、63 原分支；固定原 branch_id/citation/criteria_steps 与原等级（60 behavior：30 行集、23 仅成功码、7 错误无行集；3 observed 保留）；补充用例标独立预期/未验，不升级 observed。**仅静态审查和文档；未运行 SQL/数据库、未执行页内示例、未创建/读取/写入导入文件、未改原件/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/d02b/` 未改（`delivery.sha256` 9/9 OK）。

## 交付文件（仅 `breadth-work/d02br1/`）

- `README.md`
- 5 主题：`topics/15.2-UPDATE.md`、`15.2-UPDATE-MULTI-TABLE.md`、`15.2-DELETE.md`、`15.2-DELETE-MULTI-TABLE.md`、`15.2-LOAD-DATA.md`
- `index.jsonl`（5 行）、`branches.jsonl`（63 行）
- 交接：`breadth-work/handoff/d02br1.md`

## 七组返修逐项结果

1. **UPDATE**
   - 完整 `INSERT INTO ... VALUES`（t/dd/lm）；B2：历史 R1 #26 时 a 已=11，#27 仅成功、#28 观察 `(12,12)`；独立初态 a=10 同句应 `(11,11)`；同一种子 `(1,10,100)` 交换赋值顺序 `b=a,a=a+1` 得 `(11,10)`（与 a=20 种子 `(21,20)` 分开）。
   - B3 无序 1062 只限原记录；补两独立初态 `ORDER BY id ASC`（预期 1062，行仍 (1),(2)）与 `DESC`（成功 (2),(3)）逐次核失败残留。
   - **B6 专项**：`pt` p0<3/p1<6 插 (1,1),(2,2),(3,3),(4,4)；`PARTITION(p0) SET v=99` 全表 `(1,99),(2,99),(3,3),(4,4)`（#11 绑定）；`PARTITION(p1) SET v=77 WHERE id=1` 无匹配、p1 的 3/4 仍不变（#13 绑定）；`p9` 1735（#14 绑定）；逐分区回读另验。B5 #6 单行 `(1,5,10)`/#7 3105；B9 只绑 #42，`(1,6,12)` 为观察不升级；B11 初始 `(1,10),(2,20)`（不先置 0），c3 在 #60 改 2→0，COMMIT 后 `(1,11),(2,0)`。

2. **多表 UPDATE**
   - UM1 B2：同值 `(1,100),(1,100)` 不能证明只更新一次；补同目标 `v=v+1` 重复匹配计次（11/12 按实际）、不同源值不固定胜出、`MAX` 聚合确定性更新（`om1.v=7`）并给 SQL/结果。
   - UM3 B8：`PARTITION(p0) AS a JOIN PARTITION(p1) AS b` 正例顺序；#45 只证成功、#46 两侧无交集行不变保留零命中；另独立初态 `ON b.id=a.id+4` 命中 1 与 5，核目标/来源分区；#47 单表 `AS a PARTITION(p0)` 1064 不外推多表；逆序独立负例记录实际错误/行。B3 1221 与 DELETE 1064 分列；B4 只按 R2 #7–11 与行集判定。

3. **DELETE**
   - B3 拆独立六行与 `s=(5),(6)`：剩 1..4；直接自读 1093；派生表后剩 1..3；CTE 后剩 1..2；明确物化前提。
   - B6 单列 `t2 AUTO_INCREMENT`：删 3 后实插 id=4、清空后实插 id=5（步长/偏移/缓存条件）；不再用 t 混证。
   - B4 按 #35–44：DESC LIMIT 1、ASC LIMIT 1、LIMIT 0、DESC LIMIT 1000000；真实日志表/OLD 触发器，删除顺序 6,1,5,4,3,2；补 t3 按 v 排序 LIMIT 1 与 `LIMIT 1,2` 1064；B7 非分区对照先建普通表；日志/计数/实际行分开。
   - B9/B13 独立双会话时间线：B9 E/delete-tx #9 删 1、#18 无索引 v=20、#19/#22 写 99、各次显式 ROLLBACK；B13 E2 #105–112 c2 删 2 未提交、c3 读旧行并改 3→0、c2 提交后 c3 `(1,1),(3,0)`；等值点查与范围锁分开、限定超时、释放重试。

4. **多表 DELETE**
   - B1 #10 只绑定三表计数 `(3,2,3)`，t1/t2/t3 实际行逐表读回为新预期；B2 #12 只绑 t1 两行 `(2,20),(4,40)`，t2/t3 保留为新预期。
   - B7 R1 #47、B9 #52 各只绑成功；#48/#49、#53 为观察，next_check 不再写“47–48 绑定”“52–53 绑定”；单独给 USING 与普通目标列表同初态对照。
   - B6 仅按当时 #37 核 1451、不假定多目标/优化器处理顺序；B8 父子初态/级联/失败后行；B4/B10 1064 分列。

5. **双会话三条 observed**（保留等级、不升级）
   - UPDATE B11：初始 `(1,10),(2,20)`；#57 c2 更新 1→11 未提交；#58 c3 读 1 仍 10；#59 data_locks TABLE IX+RECORD X,REC_NOT_GAP；#60 c3 改 2→0；#61 提交；#62 `(1,11),(2,0)`；补同键阻塞/超时显式回滚/释放重试、独立 ROLLBACK 对照。
   - DELETE B9：初始 5 行；#8–9 c1 删 1；#10 c1 4 行/#11 c2 5 行；#12–16 ROLLBACK/快照/重读；#17–24 无索引 `v=20`、#19 与 #22 两次写 99（#19 1205 限时超时、#20 普通 SELECT 5、#21 ROLLBACK、#22 成功、#23 显式 ROLLBACK）；#25–31 删空/重复删/插 1 行回滚恢复。
   - DELETE B13：E2 #105–112 完整时间线见上；三条均写具体 SQL/隔离级别/读类型/快照时间/事务边界/同键异键/有限等待/超时回滚/独立提交回滚/清理；无权限只标锁观测前提；等值点查与范围锁分开。

6. **LOAD DATA 历史证据**
   - B4 #54–60 是加不加 IGNORE（非严格模式切换）；非严格另设独立候选；补 #61 1261、#62 1262。
   - B8 #80–82 均服务端非 LOCAL：13、1290、1290；不写成 LOCAL 文件缺失；LOCAL 1017/3948 属 B6（r1-load-data-local #15/#16 1017、#18 3948），只留前提。
   - B7 #74–76 utf8mb4 `C3A9` vs latin1 `C383C2A9`；B10 #77–78 binary 成功 `(C3A9,1)`、#79 另一文件 utf16 1366；B11 #94 定长 `(id,@v) SET v=@v*2` 1409（不是重复列）；B9 #86–91 COLUMNS/表头/转义 `5C4E`（不是丢弃字段）。

7. **LOAD DATA 初态与可判定性**
   - L3 给 `f_var(id,v,s DEFAULT 'z')`、三列 `(id,@dummy,v)` 丢弃列得 `(1,10,'z')`、`SET s=(SELECT MAX(v) FROM f_var)` 目标自读 1093；B12 建 `sub(id,v)`、`lookup(id,x)` 插 (1,5),(2,7)，两行样本 `(1,10),(2,20)`：`(id,@v) SET v=@v+(SELECT x FROM lookup WHERE lookup.id=sub.id)` 1054；`(@id,@v) SET id=@id, v=@v+(SELECT x FROM lookup WHERE lookup.id=@id)` → `(1,15),(2,27)`。
   - L5 明确 `u(id PK,v)` 初始 `(1,10),(2,20),(3,30),(4,40)`；三个不同虚构样本：`dup.csv=(1,99)`→REPLACE 后 4 行（首轮无 5）；`dup2.csv=(1,99),(5,50)`→IGNORE 后 5 行；`dup3.csv` 重复→1062 COUNT=5；补 #69–70 分区 1748/COUNT=0、#71–73 计数；L1–L7 无原样本处标独立设计；不访问实际文件。

## 诊断与一致性

- 每例先读目标响应/影响行数，紧接 `SHOW WARNINGS`，再读表；需要 `ROW_COUNT()`/额外读取另开等价初态；`CLIENT_FOUND_ROWS` 仅按连接握手/驱动配置关/开/未知；自增固定数值列引擎/步长/偏移/缓存前提；日志按 seq 记录 OLD/NEW；双会话限定等待超时、显式回滚、记录隔离/读类型/快照与锁/释放；LOAD 只用虚构内联样本描述，不接触真实文件。
- README、5 主题、index.gaps、branches scope/gap/next_check 七组同步；63 分支/23 仅成功/30 行集/7 错误无行集/3 observed 不变；citation/criteria_steps 未改；补充用例标独立预期/未验；不复制手册正文。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/D02b/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/check.py D02bR1
python3 -B reviews/phase2-8022/check_frozen.py
```

- `shasum`：D02b 原件 **9/9 OK**，exit 0。
- `check.py D02bR1`：**exit 0**，实际输出：
  ```json
  {"batch": "D02bR1", "topics": 5, "branches": 63, "links": 50, "status": "structure_only", "files": 9, "evidence": {"behavior": 60, "success_only": 23, "with_rows": 30, "error_no_rows": 7, "observed": 3}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 本批未运行数据库；全部独立预期/补充设计需后续隔离验证；23 仅成功码未实测；3 observed（双会话/锁/超时）保留；LOAD DATA 文件环境只给前提与历史，未接触真实文件。
- 并发/锁（范围/间隙/表锁）、优化器/多目标处理顺序、多表重复连接、LOAD 的 LOCAL/权限/字符集/行终止细节、8.0.22 与后续版本差异等保留缺口。
- 未提交推送；只新增 `breadth-work/d02br1/` 与 `handoff/d02br1.md`。
