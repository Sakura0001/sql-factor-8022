# MySQL 8.0.22 SERVER 定义 DDL：CREATE、ALTER、DROP SERVER（E08）

**任务标记**　`SQL8022-CORE-E08-a29ca54fab2c`

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E08 预检](../../reviews/breadth-8022/core-loop/E08/precheck.md) · [本批交接](../handoff/e08.md)

本批按 dispatch 只做 **3 主题 12 分支**：`CREATE SERVER`（5）、`ALTER SERVER`（4）、`DROP SERVER`（3）。**仅静态文档；未运行 SQL/数据库、未建立远端连接、未执行受限操作、未改权限/引擎/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。**

## 交付（仅 `breadth-work/e08/`）

- `README.md`
- 3 主题：`topics/15.1-CREATE-SERVER.md`、`topics/15.1-ALTER-SERVER.md`、`topics/15.1-DROP-SERVER.md`
- `index.jsonl`（3 行）、`branches.jsonl`（**12 行**）
- 交接：`breadth-work/handoff/e08.md`

## 计数与证据

12 分支：**5 observed**（CREATE B1–B5）、**7 candidate**（ALTER B1–B4、DROP B1–B3）；**全部无绑定**，各 `criteria_steps=[]`；`step-map` 2 run/47 关联对应 47 个不同步骤；scope/历史表给完整 run 相对路径、conn、seq、实际 errno 与脱敏读回；原步骤自带断言不升级。

## 脱敏与安全边界（全批）

- SERVER 是**实例级定义**；只假设独立一次性实例与已满足权限的新建普通测试对象；先核精确名、大小写变体及截断后的前缀未占用，冲突/初态异常即停组；**不操作现有定义**。
- **不建立外连、不实际使用远端或 FEDERATED、不改权限/系统表/全局/插件**；FEDERATED 只查 `I_S.ENGINES` 支持状态（历史为 NO），不证明可用。
- **不输出敏感原文**：不写真实用户名、口令、连接串、机器地址/路径；新例用虚构占位串（`host_placeholder`/`db_placeholder`/`u_placeholder`/`owner_placeholder`/`socket_placeholder`）；**不读回 Password 内容**；历史 SQL 的选项值与 `mysql.servers` 行均已脱敏（只写字段空/非空/长度/已省略），`Password` 列不读回。
- 两个运行分开：`B/create-server.json` 与 `B2/admin-objects.json` 各自只在对应分支 scope/历史表；不互相移作结论。B4 的 #33–36（建/删/1477/全表计数 10）不借给 DROP 主题作证据；B2/admin 的 #11–16 事务只作本路径观察、不声称跨连接结果。

## 跨主题对照（生命周期、元数据与远端能力、事务边界）

| 对照点 | E08 SERVER DDL | 已核边界（链接） | 独立初态/观察点/清理 |
|---|---|---|---|
| 定义生命周期 | CREATE B1 最简/端口/套接字/OWNER/包装器引号/缺 HOST 字段读回；B2 65→64 名称/用户名与精确前缀占用 1476；B3 重名/大小写 1476 后原值、PORT 10000、-1/字符串 1064、缺子句/未知选项、非标准包装器仅可解析；B4 FEDERATED 支持状态与本组建/删/重复 1477；B5 默认值/空串/重复 HOST/引号名；ALTER B1 改 USER、B2 缺失、B3 改 PORT、B4 事务；DROP B1 存在/缺失/IF EXISTS、B2 事务、B3 生命周期 | [E01R1 例程 DDL](../../docs/sql-8022/core/e01r1/README.md)：对象创建/ALTER/DROP、缺失/IF EXISTS、依赖；[E06R1 表空间 DDL](../../docs/sql-8022/core/e06r1/README.md)：实例级对象生命周期与精确读回；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：DDL/事务边界 | 独立一次性实例、权限前提；先核精确名/大小写/截断前缀未占用（异常停组）；每组建/读/只清本组定义；不操作已有定义；不以清库代替清理实例级定义；不建立远端/不读 Password |
| 元数据与远端能力 | `mysql.servers` 按精确名读非敏感字段（Host/Db/Username/Port/Socket/Owner；Password 不读回）；65 输入→64 读回仅 ASCII 字符=字节（非 ASCII 缺口）；`I_S.ENGINES` 仅 FEDERATED 支持状态 NO；非标准包装器成功只证明可解析、不证明远端可用；不建远端/FEDERATED 连接 | [M2R1](../../docs/sql-8022/core/m2r1/README.md)：元数据/诊断、版本边界；[E06R1](../../docs/sql-8022/core/e06r1/README.md)：对象/元数据/实际生效分开；[E01R1](../../docs/sql-8022/core/e01r1/README.md)：成功码/读值分开 | 按精确名/精确计数，不用 LIKE 推断精确对象；字段空/非空/长度/已省略；FEDERATED/远端能力只缺口；不读 Password/不写真实账号/地址/路径；失败后核原值/残留 |
| 事务边界 | CREATE B5 与 ALTER B4、DROP B2 均用 InnoDB 哨兵表两独立组：无 DDL 对照 vs 含目标 DDL 后 ROLLBACK；历史仅 `B2/admin-objects #11–16` 观察 CREATE 后事务行计数 1（隐式提交），只本次路径、不跨连接；ALTER/DROP 事务结果待验，分别读回哨兵计数与定义状态 | [M1R1](../../docs/sql-8022/core/m1r1/README.md)：显式事务/隐式提交/回滚与行值；[E06R1](../../docs/sql-8022/core/e06r1/README.md)：DDL 状态与实例对象；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：诊断时点 | 独立哨兵表/定义/两组；START/INSERT/DDL/ROLLBACK 后按固定顺序读 COUNT 与按名对象；不把未观察的跨连接结果写成历史；失败核表/定义残留；只清本组对象 |

各主题页链接回本表；不链接未修订候选作为已核依据。

## 三主题核对要点

1. **CREATE SERVER（5，全 observed）**
   - B1 最简：Host/Db/Username 非空、Port 0、Socket/Owner 空（Password 不读）；s_port Port 3306；s_sock Socket 非空；s_own OWNER 非空；引号包装器成功；缺 HOST 时 Host 空。
   - B2 名称 65 个 ASCII a → 存储 64，精确读回 64；再建 64 前缀预期 1476，原对象仍在；用户名 65→CHAR_LENGTH 64（ASCII 字符=字节 64，非 ASCII 缺口）。
   - B3 重名/大小写 1476 后原字段不变；PORT 10000 成功；-1/'3306' 1064；缺 OPTIONS/WRAPPER 1064；未知选项 1064；非标准包装器 `foo` 成功仅可解析、不证明可用。
   - B4 FEDERATED/NO（仅支持状态）；本组 SERVER 建/删成功、专名计数 0、重复 1477；不作 DROP 主题证据。
   - B5 默认 Host/Db 空、Port 0、Socket/Owner 空；空串组非敏感字段空/0；重复 HOST 保留最后一个（待核语义）；引号名成功；哨兵组A 0、组B 1（隐式提交，仅本次路径）+ 定义仍在；不声称跨连接结果。
2. **ALTER SERVER（4，全 candidate）**
   - B1 已建 `e08_s_alt` 后 `ALTER ... OPTIONS (USER 'u2_placeholder')`，读回 Username 与未改字段 Host/Db/Port/Socket/Owner；B2 缺失 `e08_missing` 待验预期 1477、按名计数 0；B3 已建 `e08_s_port` 后改 PORT 10000，读回 Port 与未改字段；B4 InnoDB 哨兵两独立组（无 DDL vs ALTER 后 ROLLBACK），待核是否与 CREATE 隐式提交观察一致；均不建立远端、不读 Password、失败核原值/残留、只清本组对象。
3. **DROP SERVER（3，全 candidate）**
   - B1 已建 `e08_s_drop` 后 DROP 成功/按名计数 0/重复 1477 待验；缺失 `e08_missing` 1477 待验；`IF EXISTS` 缺失待核成功/诊断；B2 事务内 DROP（哨兵无 DDL 对照 vs DROP 后 ROLLBACK，待核隐式提交）；B3 CREATE→ALTER→DROP 生命周期、按名计数/读回、重复/IF EXISTS 待核；均不建立远端、不读 Password、失败核残留、只清本组对象。

## 校验

```sh
python3 -B reviews/breadth-8022/core-loop/check.py E08
```

```json
{"batch": "E08", "topics": 3, "branches": 12, "links": 48, "status": "structure_only", "files": 7, "evidence": {"candidate": 7, "observed": 5}}
```

`check.py` exit **0**；3 ID、12 分支、citation/criteria、nodes/sections、48 本地链接全部通过；证据分类与预检一致（5 observed / 7 candidate；全部无绑定）。

## 遗留

- 未运行数据库/未建立远端连接/未执行受限操作；新例为待验文档对照；5 observed/7 candidate 原级保留；全部无绑定。
- 不操作已有定义、不建立外连/不使用 FEDERATED、不改权限/系统表/全局/插件；不读 Password/不写真实账号/口令/地址/路径；FEDERATED/远端能力仅缺口；ALTER/DROP 待验结果不借 CREATE 判据；事务仅本组路径、不跨连接；不复制手册；未提交推送；只新增 `breadth-work/e08/` 与 `handoff/e08.md`。
