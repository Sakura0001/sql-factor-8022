# MySQL 8.0.22 SERVER 定义 DDL：CREATE、ALTER、DROP SERVER（E08R1 完整返修）

**任务标记**　`SQL8022-CORE-E08R1-46d70c4fe200`（E08 完整替代件）

[核心因子审查报告](../../reviews/breadth-8022/core-20261221/README.md) · [E08 预检](../../reviews/breadth-8022/core-loop/E08/precheck.md) · [E08 首轮复核/五项返修](../../reviews/breadth-8022/core-loop/E08/assessment.md) · [脱敏与样例](../../reviews/breadth-8022/core-loop/E08/examples.log) · [本批交接](../handoff/e08r1.md)

本目录是 **E08 完整返修（E08R1）**：3 主题、12 原分支；历史只在 scope/历史表（完整 run 相对路径、conn、seq、实际 errno 与脱敏字段状态）；`next_check` 为待验文档对照；保留 **5 observed/7 candidate、全部无绑定**；不输出真实账号/口令/地址/路径。**仅静态文档；未运行 SQL/数据库、未建立远端连接、未执行受限操作、未改权限/引擎/全局/旧批次/证据/审查/调度/阅读版、未复制手册正文、未提交推送。** 原件 `breadth-work/e08/` 未改（`delivery.sha256` 7/7 OK）。

## 交付（仅 `breadth-work/e08r1/`）

- `README.md`
- 3 主题：`topics/15.1-CREATE-SERVER.md`、`topics/15.1-ALTER-SERVER.md`、`topics/15.1-DROP-SERVER.md`
- `index.jsonl`（3 行）、`branches.jsonl`（**12 行**）
- 交接：`breadth-work/handoff/e08r1.md`

## 计数与脱敏（历史可核对、仍脱敏）

12 分支：5 observed（CREATE B1–B5）、7 candidate（ALTER B1–B4、DROP B1–B3）；全无绑定、`criteria_steps=[]`；`step-map` 2 run/47 关联（47 个不同步骤）；scope/历史表按步记录实际 errno 与**字段空/非空/Port 数值/长度/已省略**（不再只写“见正文”），不抄任何真实账号、口令、地址、路径。

- B1 历史字段（`B/create-server.json`）：#6 Host/Db/Username 非空、Password 省略、Port 0、Socket/Owner 空；#8 Port 3306；#10 Host 空/Socket 非空；#12 Owner 非空；#14 历史曾取敏感列 Password、值省略；#30 Host 空/Db/Username 非空；#31 仅全表 11 行与列范围（Server_name/Host/Db/Username/Port/Socket/Owner；敏感值省略），**不作 #15 专名读回**。
- B2 历史字段（`B2/admin-objects.json`）：#4 Host 空/Db 空/Username 非空/Password 省略/Port 0/Socket 空（未查 Owner）；#6 两行分别：行1 Host 空/Db 空/Username 非空、行2 Host 空/Db 空/Username 空，均 Password 省略/Port 0/Socket 空（未查 Owner）；#8 Host 非空（与第二个 HOST 相同）、Db 空/Username 空/Password 省略/Port 0/Socket 空（未查 Owner）；#10 Host/Db/Username 空、Password 省略/Port 0/Socket 空（未查 Owner）；#8 脱敏比对与第二个 HOST 相同，#10 Port=0；**不说历史 SQL 没取敏感列**，只以空/非空/长度/已省略表示。
- 历史 SQL 的 OPTIONS 值统一替换为 `〔选项值已省略〕`，`Password` 列替换为 `〔敏感列已省略〕`；不输出 `SELECT *`/Password 值；新例仅虚构占位串（`host_placeholder`/`db_placeholder`/`u_placeholder`/`owner_placeholder`/`socket_placeholder`），不建立远端。

## 五项修正逐项结果

1. **恢复历史可核对信息，仍脱敏**：B1/B5 scope 与历史表逐步写字段状态（见上）；#6/#8/#10/#12/#14/#30/#31 读回范围区分；B2 #4/#6/#8/#10 未查 Owner 明确标注；#8 与第二个 HOST 相同、#10 Port=0；#14 只写曾取敏感列值省略；#31 仅全表 11 行/列范围、非专名读回；不声称历史 SQL 未取敏感列；#11–16 未显式指定引擎、仅得哨兵计数 1，未核定义残留；B#32 的 NO 为历史环境，新组只记录实际支持状态、不强求 NO；#33–36 为删除/计数/再删/全表计数、不含建；原 run/conn/seq/errno/等级保留；B2 前缀重名 1476 仅新假设。
2. **每个目标即时诊断和读回**：正文 SQL 中每个 `CREATE/ALTER/DROP SERVER` 后紧跟同连接 `SHOW WARNINGS;`，在任何 SELECT、下一条 DDL 或 ROLLBACK 之前；先记录目标返回码，预期错误继续诊断与核残留，意外结果停组；预期成功核字段、预期失败核无残留/原值；逐组给明确清理操作与清理后按名计数 0，仅清理本组成功创建且确认归属对象；机器 `next_check` 全部含 `SHOW WARNINGS`；CREATE B4/B5、ALTER B4、DROP B2/B3 补齐；不读 Password、只用占位、不做远端/受限操作。
3. **CREATE B1–B5 对照**：引号包装器 `e08_s_q` 单独读回；端口 10000、非标准包装器 `e08_s_wrap` 单独读回；B2 名称 65→64（ASCII 字符=字节；64 前缀/大小写先查空，确认实际存储后再碰撞 1476、失败复核原行）；B3 两次冲突分别比较原值、#25 只缺 OPTIONS（保留 FOREIGN DATA WRAPPER）与 #26 只缺包装器单因素、缺项/未知选项/负数/字符串端口每组核不存在；名字对齐 `e08_s_highport`/`e08_s_negport`/`e08_s_strport`/`e08_s_nowrap`/`e08_s_noopt`/`e08_s_wrap`/`e08_q`；B4 首次 DROP 后先单独核 0、再删后再核 0；B5 重复 HOST 用两个不同占位值。
4. **事务两维独立观察**：CREATE B5、ALTER B4、DROP B2 统一哨兵 INSERT 值 **1**；无 DDL 对照与含 DDL 组从同样空表和明确初始定义开始，组间重置；回滚后先查哨兵、再查定义；手册预期 DDL 隐式提交（哨兵 1/定义变化）；待验异常按哨兵 0/1 × 定义（存在/Port/删除）四组合分别记录，不捆绑成两种结果；ALTER B3/B4 改前读回，DROP B2 删前存在性，DROP B3 改前后查询未改字段，DROP B1/B3 对重复删/缺失/IF EXISTS 后分别按名核 0。
5. **版本和来源**：CREATE 页补权限前提（如 SUPER/CREATE SERVER 等，按来源/实例前提，未实测）、隐式提交（历史 #11–16 仅哨兵计数 1、未核定义残留）及日志边界（历史实例 @@log_bin=0，不写 binlog/复制结论），与 ALTER/DROP 两页口径一致；文档预期、已发生脱敏观察、待验新检查分开；保留 8.0.22，无依据不升格；README/三页/index/branches/交接一致。

## 跨主题对照（生命周期、元数据与远端能力、事务边界）

| 对照点 | E08R1 SERVER DDL | 已核边界（链接） | 独立初态/观察点/清理 |
|---|---|---|---|
| 定义生命周期 | CREATE B1 字段读回；B2 65→64/前缀 1476；B3 冲突/端口/缺项/未知/非标准包装器；B4 FEDERATED 支持状态与本组建/删/重复 1477；B5 默认/空串/重复 HOST/引号名；ALTER B1 改 USER、B2 缺失、B3 改 PORT、B4 事务；DROP B1 存在/缺失/IF EXISTS、B2 事务、B3 生命周期 | [E01R1 例程 DDL](../../docs/sql-8022/core/e01r1/README.md)：对象创建/ALTER/DROP、缺失/IF EXISTS、依赖；[E06R1 表空间 DDL](../../docs/sql-8022/core/e06r1/README.md)：实例级对象生命周期与精确读回；[M1R1](../../docs/sql-8022/core/m1r1/README.md)：DDL/事务边界 | 独立一次性实例、权限前提；先核精确名/大小写/截断前缀未占用（异常停组）；每组建/读/只清本组定义并复查 0；不操作已有定义；不以清库代替清理实例级定义；不建远端/不读 Password |
| 元数据与远端能力 | `mysql.servers` 按精确名读非敏感字段（Host/Db/Username/Port/Socket/Owner；Password 不读回）；65→64 仅 ASCII 字符=字节（非 ASCII 缺口）；`I_S.ENGINES` 仅 FEDERATED 支持状态（历史 NO；新组只记录实际值）；非标准包装器成功只证可解析、不证远程可用；不建远端/FEDERATED 连接 | [M2R1](../../docs/sql-8022/core/m2r1/README.md)：元数据/诊断、版本边界；[E06R1](../../docs/sql-8022/core/e06r1/README.md)：对象/元数据/实际生效分开；[E01R1](../../docs/sql-8022/core/e01r1/README.md)：成功码/读值分开 | 按精确名/精确计数，不用 LIKE 推断精确对象；字段空/非空/长度/已省略；FEDERATED/远端能力只缺口；不读 Password/不写真实账号/地址/路径；失败后核原值/残留 |
| 事务边界 | CREATE B5、ALTER B4、DROP B2 均用 InnoDB 哨兵表，统一 INSERT 1；无 DDL 对照 vs 含 DDL 后 ROLLBACK；历史仅 `B2/admin-objects #11–16` 的未指定引擎 CREATE 后哨兵计数 1（未核定义残留）作本路径观察、不跨连接；ALTER/DROP 待验，哨兵与定义/Port 四组合分列 | [M1R1](../../docs/sql-8022/core/m1r1/README.md)：显式事务/隐式提交/回滚与行值；[E06R1](../../docs/sql-8022/core/e06r1/README.md)：DDL 状态与实例对象；[M2R1](../../docs/sql-8022/core/m2r1/README.md)：诊断时点 | 独立哨兵表/定义/两组；START/INSERT/DDL(立即 SHOW)/ROLLBACK；先 COUNT 哨兵再按名定义/Port；不把未观察跨连接结果写成历史；失败核表/定义残留；只清本组对象 |

各主题页链接回本表；不链接未修订候选作为已核依据。

## 校验

```sh
shasum -a 256 -c reviews/breadth-8022/core-loop/E08/delivery.sha256
python3 -B reviews/breadth-8022/core-loop/E08/audit_refs.py e08r1
python3 -B reviews/breadth-8022/core-loop/E08/inspect_examples.py e08r1
python3 -B reviews/breadth-8022/core-loop/check.py E08R1
```

- `shasum`：E08 原件 **7/7 OK**，exit 0。
- `audit_refs.py e08r1`：**exit 0**；`PASS SERVER references: 12 branches, 5 observed, 7 candidate, 47 distinct steps, 0 bindings, 8 error returns`；只有 `literal-account` 正则对**虚构占位值**（`USER/SOCKET/PASSWORD` 等）的提示，无 raw-output/address/file-path/restricted 提示（examples.log 明确占位值不等同于泄露）。
- `inspect_examples.py e08r1`：**exit 0**；CREATE/ALTER/DROP 的 SERVER 操作 27/7/12 个，未紧跟 `SHOW WARNINGS` 均为 0；机器表缺 `SHOW WARNINGS` 为 `[]`；B/B2 各字段空/非空/Port/长度读回与脱敏状态一致。
- `check.py E08R1`：**exit 0**，实际输出：
  ```json
  {"batch": "E08R1", "topics": 3, "branches": 12, "links": 50, "status": "structure_only", "files": 7, "evidence": {"candidate": 7, "observed": 5}}
  ```
- `check_frozen.py`：`Baseline 1394/1394 unchanged`，exit 0。

## 遗留

- 未运行数据库/未建立远端连接/未执行受限操作；新例为待验文档对照；5 observed/7 candidate 原级保留；全部无绑定。
- 不操作已有定义、不建立外连/不使用 FEDERATED、不改权限/系统表/全局/插件；不读 Password/不写真实账号/口令/地址/路径；FEDERATED/远端能力仅缺口；ALTER/DROP 待验结果不借 CREATE 判据；事务仅本组路径、不跨连接；不复制手册；未提交推送；只新增 `breadth-work/e08r1/` 与 `handoff/e08r1.md`。
