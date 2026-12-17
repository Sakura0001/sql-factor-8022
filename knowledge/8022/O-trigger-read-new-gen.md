# O-trigger-read-new-gen · 插入前读取 NEW.g 的版本复核

> 目标版本 **MySQL 8.0.22**（8.0.22 / MySQL Community Server - GPL）；mysqld SHA256 `e4d95450e84d2639…`；宿主 `macOS-26.3.1-arm64-arm-64bit`。
> 本文档由 catalog / plans / evidence / claims 渲染，结论均带条件与证据引用。

## 1. 问题与范围

- **固定项**：b VARBINARY(4)，g BINARY(4) 或 VARBINARY(4) AS (b)，VIRTUAL 与 STORED 交叉
- **对照**：每格独立创建 BEFORE INSERT 触发器 SET @seen=NEW.g，另测 NEW.b 控制组；重置变量再写 X'41'
- **观察**：检查定义、插入、HEX(@seen)、HEX(b)、HEX(g) 与错误阶段；对照手册，冲突单列复核
- **排除**：只用 8.0.22 新证据；8.0.45 四条旧观察仅作问题来源，不混入基线

## 2. 因子与取值

| 因子 ID | 名称 | 单位 | 等级数 | 等级（* 为边界） | 适用条件 |
|---|---|---|---|---|---|
| fac.O-trigger-read-new-gen.generated-type | 生成列类型 | none | 2 | `binary-4`, `varbinary-4` | g 的声明类型 |
| fac.O-trigger-read-new-gen.new-reference | 触发器引用 | none | 2 | `b`, `g` | BEFORE INSERT 触发器中读取的 NEW 列 |
| fac.O-trigger-read-new-gen.storage | 生成列存储方式 | none | 2 | `stored`, `virtual` | VIRTUAL / STORED |

### 公共因子（本主题引用）

| 因子 ID | 名称 | 单位 | 等级数 | 本主题用到的等级 | 适用条件 |
|---|---|---|---|---|---|
| fac.shared.column-type | 列类型与声明 | none | 6 | `varbinary-4` | 单列或生成列目标列的声明 |
| fac.shared.input-value | 写入值 | byte | 12 | `letter-a` | 写入列或表达式位置的单个值 |
| fac.shared.observer-function | 观察函数 | none | 5 | `hex` | 只用于读取与核对的辅助调用 |
| fac.shared.session-sql-mode | 会话 sql_mode | none | 3 | `instance-default` | 用例执行时的会话模式 |

## 3. 已验证结论（verified）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.O-trigger-read-new-gen.control-new-b | BEFORE INSERT 触发器中读取 NEW.b 的触发器可成功创建并执行（CREATE TRIGGER 与 INSERT 均 errno=0）；插入 X'41' 后回读 HEX(@seen)=41、HEX(b)=41，HEX(g) 等于该结果类型的取值（BINARY(4) 为 41000000，VARBINARY(4) 为 41）。 | reference=NEW.b；g_types=BINARY(4) / VARBINARY(4)；storage=VIRTUAL / STORED；b=VARBINARY(4)；input=X'41'；trigger=BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b；table=InnoDB ROW_FORMAT=DYNAMIC；sql_mode=实例默认 | `run.O-trigger-read-new-gen.20261215T050755Z.5fc0` | 4 | 12 | 支持 12 | `cas.O-trigger-read-new-gen.read-new-b-binary-4-stored.0004.s03`, `cas.O-trigger-read-new-gen.read-new-b-binary-4-stored.0004.s04`, `cas.O-trigger-read-new-gen.read-new-b-binary-4-stored.0004.s05` |

### verified 结论的步骤级证据

每条结论的最小支持证据：具体用例的具体步骤、该步骤的独立判据与实际返回。

#### `clm.O-trigger-read-new-gen.control-new-b`

| 用例 | 步骤 | 阶段 | SQL | 独立判据 | 实际返回 | 判定 | 实际用途 |
|---|---|---|---|---|---|---|---|
| `cas.O-trigger-read-new-gen.read-new-b-binary-4-stored.0004` | `cas.O-trigger-read-new-gen.read-new-b-binary-4-stored.0004.s03` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-trigger-read-new-gen.read-new-b-binary-4-stored.0004` | `cas.O-trigger-read-new-gen.read-new-b-binary-4-stored.0004.s04` | write | INSERT INTO t(b) VALUES (X'41') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-trigger-read-new-gen.read-new-b-binary-4-stored.0004` | `cas.O-trigger-read-new-gen.read-new-b-binary-4-stored.0004.s05` | read | SELECT HEX(@seen), HEX(b), HEX(g) FROM t | {"rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-trigger-read-new-gen.read-new-b-binary-4-virtual.0002` | `cas.O-trigger-read-new-gen.read-new-b-binary-4-virtual.0002.s03` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-trigger-read-new-gen.read-new-b-binary-4-virtual.0002` | `cas.O-trigger-read-new-gen.read-new-b-binary-4-virtual.0002.s04` | write | INSERT INTO t(b) VALUES (X'41') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-trigger-read-new-gen.read-new-b-binary-4-virtual.0002` | `cas.O-trigger-read-new-gen.read-new-b-binary-4-virtual.0002.s05` | read | SELECT HEX(@seen), HEX(b), HEX(g) FROM t | {"rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41"}, {"t": "str", "v": "41000000"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-trigger-read-new-gen.read-new-b-varbinary-4-stored.0008` | `cas.O-trigger-read-new-gen.read-new-b-varbinary-4-stored.0008.s03` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-trigger-read-new-gen.read-new-b-varbinary-4-stored.0008` | `cas.O-trigger-read-new-gen.read-new-b-varbinary-4-stored.0008.s04` | write | INSERT INTO t(b) VALUES (X'41') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-trigger-read-new-gen.read-new-b-varbinary-4-stored.0008` | `cas.O-trigger-read-new-gen.read-new-b-varbinary-4-stored.0008.s05` | read | SELECT HEX(@seen), HEX(b), HEX(g) FROM t | {"rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41"}, {"t": "str", "v": "41"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41"}, {"t": "str", "v": "41"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-trigger-read-new-gen.read-new-b-varbinary-4-virtual.0006` | `cas.O-trigger-read-new-gen.read-new-b-varbinary-4-virtual.0006.s03` | define | CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.b | {} | {"errno": 0, "message": null, "affected": 0, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-trigger-read-new-gen.read-new-b-varbinary-4-virtual.0006` | `cas.O-trigger-read-new-gen.read-new-b-varbinary-4-virtual.0006.s04` | write | INSERT INTO t(b) VALUES (X'41') | {} | {"errno": 0, "message": null, "affected": 1, "rows": null, "rows_truncated": false, "diagnostics": []} | match | 支持 |
| `cas.O-trigger-read-new-gen.read-new-b-varbinary-4-virtual.0006` | `cas.O-trigger-read-new-gen.read-new-b-varbinary-4-virtual.0006.s05` | read | SELECT HEX(@seen), HEX(b), HEX(g) FROM t | {"rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41"}, {"t": "str", "v": "41"}]]} | {"errno": 0, "message": null, "affected": null, "rows": [[{"t": "str", "v": "41"}, {"t": "str", "v": "41"}, {"t": "str", "v": "41"}]], "rows_truncated": false, "diagnostics": []} | match | 支持 |

## 4. 观察（observed，无独立判据）

- 无

## 5. 分歧（conflict，需人工复核）

| 结论 ID | 结论 | 条件 | run_id | 证据用例数 | 证据步骤数 | 证据用途 | 步骤示例 |
|---|---|---|---|---|---|---|---|
| clm.O-trigger-read-new-gen.new-g-allowed | 在 8.0.22 上，BEFORE INSERT 触发器中读取 NEW.g 可以创建触发器并成功插入；@seen 为生成列的值（BINARY(4) 为 41000000，VARBINARY(4) 为 41）。 | reference=NEW.g；g_types=BINARY(4) / VARBINARY(4)；storage=VIRTUAL / STORED；b=VARBINARY(4)；input=X'41'；trigger=BEFORE INSERT ON t FOR EACH ROW SET @seen = NEW.g；table=InnoDB ROW_FORMAT=DYNAMIC；sql_mode=实例默认 | `run.O-trigger-read-new-gen.20261215T050755Z.5fc0` | 4 | 16 | 观察 16、声明用途≠实际用途 16 | `cas.O-trigger-read-new-gen.read-new-g-binary-4-stored.0003.s03`, `cas.O-trigger-read-new-gen.read-new-g-binary-4-stored.0003.s04`, `cas.O-trigger-read-new-gen.read-new-g-binary-4-stored.0003.s05` |

- `clm.O-trigger-read-new-gen.new-g-allowed` 分歧依据：手册 CREATE TRIGGER 明确「Triggers cannot use NEW.col_name or use OLD.col_name to refer to generated columns」；8.0.22 实测 CREATE TRIGGER 与 INSERT 均 errno=0，s05 读到 HEX(@seen)=41000000（BINARY(4)）/41（VARBINARY(4)）。8.0.45 快照同样观察到成功并标记为待复核。reviews/diagnostics-review-8022 判定为数据库实际行为与手册的分歧（不是环境或测试程序异常），保持 conflict。两处依据均保留，需人工复核。

### 观察 / 分歧结论的步骤级证据（按用途分开）

支持、观察、反证、准备、跳过与回查步骤分开列出；用途为“跳过（未执行）”的步骤没有执行结果，不得当作执行成功。

## 6. 缺口与未覆盖

- 计划内用例全部 as_expected

- 本主题只覆盖第 1 节列出的范围；未列出的位置、类型与组合属于未覆盖。

## 7. 复现与取证

```sh
python3 -m tools.plan_expand.expand --package O-trigger-read-new-gen
python3 -m lab.mysql8022.run --package O-trigger-read-new-gen
python3 -m tools.compare_runs --package O-trigger-read-new-gen
python3 lookup.py evidence --case-id <用例 ID>
python3 lookup.py evidence --claim-id <结论 ID>   # 默认只返回被引用的步骤
python3 lookup.py evidence --claim-id <结论 ID> --full   # 完整上下文
python3 lookup.py evidence --claim-id <结论 ID> --use observe,recheck
```

证据按用途区分（支持 / 观察 / 反证 / 准备 / 跳过 / 回查）；`executed=0` 的步骤在运行中被跳过，没有执行结果。

| run_id | 开始 | 结束 | 用例数 |
|---|---|---|---|
| run.O-trigger-read-new-gen.20261213T123829Z.1eb9 | 2026-12-13T12:38:30Z | 2026-12-13T12:38:31Z | 8 |
| run.O-trigger-read-new-gen.20261213T124537Z.f7f1 | 2026-12-13T12:45:38Z | 2026-12-13T12:45:39Z | 8 |
| run.O-trigger-read-new-gen.20261213T133208Z.60b3 | 2026-12-13T13:32:09Z | 2026-12-13T13:32:10Z | 8 |
| run.O-trigger-read-new-gen.20261213T150903Z.b75a | 2026-12-13T15:09:05Z | 2026-12-13T15:09:06Z | 8 |
| run.O-trigger-read-new-gen.20261213T153755Z.ea7c | 2026-12-13T15:37:57Z | 2026-12-13T15:37:57Z | 8 |
| run.O-trigger-read-new-gen.20261213T153758Z.3525 | 2026-12-13T15:38:00Z | 2026-12-13T15:38:01Z | 8 |
| run.O-trigger-read-new-gen.20261214T033202Z.8ddb | 2026-12-14T03:32:04Z | 2026-12-14T03:32:04Z | 8 |
| run.O-trigger-read-new-gen.20261214T033205Z.ffb3 | 2026-12-14T03:32:07Z | 2026-12-14T03:32:08Z | 8 |
| run.O-trigger-read-new-gen.20261214T152612Z.cdb5 | 2026-12-14T15:26:13Z | 2026-12-14T15:26:14Z | 8 |
| run.O-trigger-read-new-gen.20261214T152615Z.c2f9 | 2026-12-14T15:26:16Z | 2026-12-14T15:26:17Z | 8 |
| run.O-trigger-read-new-gen.20261215T024033Z.557c | 2026-12-15T02:40:34Z | 2026-12-15T02:40:35Z | 8 |
| run.O-trigger-read-new-gen.20261215T024036Z.27d3 | 2026-12-15T02:40:38Z | 2026-12-15T02:40:38Z | 8 |
| run.O-trigger-read-new-gen.20261215T050752Z.2a8c | 2026-12-15T05:07:54Z | 2026-12-15T05:07:54Z | 8 |
| run.O-trigger-read-new-gen.20261215T050755Z.5fc0 | 2026-12-15T05:07:57Z | 2026-12-15T05:07:58Z | 8 |
