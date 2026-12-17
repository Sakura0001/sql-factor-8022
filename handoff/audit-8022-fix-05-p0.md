# fix-05 P0 交付 · 收尾入口、发布后验收、证据用途与门禁

> 唯一验收版本 **MySQL 8.0.22**（`mysqld` sha256 `e4d95450…487a8c`）。本轮**只实施 P0（05-01 至 05-06）**，
> P1–P3 未开始。历史封存证据、旧审计目录、`plan/progress.json` 与 8.0.45 资料均未修改。
> 本轮没有改动任何 SQL、绑定、判据或计划内容，因此**没有新的数据库运行**；全部结论复用独立审计已复跑的
> 51 包 / 2,219 例封存证据（`run.*.20261215T02*` 与 fix-04 的 `T05*` 运行）。

## 1. 六项任务状态

| 编号 | 任务 | 状态 | 修复前失败记录 | 修复后通过记录 |
|---|---|---|---|---|
| 05-01 | 修收尾入口与基线参数 | **完成** | 审计 `finalize.json`：`id_map` 退出 2、外层 1（调用端漏传必填 `--old-from`） | 正式入口 33 步全 0（`FINALIZE_DONE`）；缺基线退出 2 且不改发布件；冒烟测试 0 |
| 05-02 | 统一 SUBSTRING 发布后验收 | **完成** | 旧 `c06_c07_check.py` 强制「无结论关联」→ 18 条失败；旧报告 240/291 且同时输出 claim_id 与固定「无引用」说明 | `checks.fix05_substring_consumption` 0、`checks.fix05_substring_check` 0；291/291 有 verified 支持步骤、9 条 NULL 长度例全部指向 verified 命题；自注入 9/9 检出；外部删除链接副本 → 1 |
| 05-03 | 消除 BIT 对审计文件的依赖 | **完成** | 缺 `reviews/fix-04/C/sc1_bit_claims.py` 时 `type_author` 退出 0、结论 27→22 | 正式来源 `tools/type_specs/bit_claims.py`；无 reviews 目录仍生成 27 条；删源/清空 CLAIMS 均显式失败 |
| 05-04 | 分开声明用途与实际用途 | **完成** | 58 条 `claim_links` 标 `use=support` 但步骤为 observed，全部落在 contrary 桶 | 五列处置表逐条裁决：**57 observe + 1 待审**；发布器/索引/查询/渲染/D16 按 `effective_use` 判定；`checks.fix05_evidence_use.py` 0；六类负例全部真实失败 |
| 05-05 | 历史检索与当前命题分离 | **完成** | 旧 ID 仍可经原始 `claim_ids` 命中；矩阵 E6-0010 同时列新旧例 | 默认入口只取当前有效结论（`claim_ids` 当前 + `historical_claim_ids` 单列 + `claim_id_status`）；`checks.fix05_current_claims.py` 0（11 组）；4 个变异负例全部被拒；历史入口仍可反查 `.1076/.1077 → .1902` |
| 05-06 | 补告警及索引内容门禁 | **完成** | 只换 reference（条数不变）对账仍通过；改 `.1976.s06` 的 errno 新鲜度仍通过 | 对账键加 `reference`+`step_id`+出现次数；新增 `tools.fix05_sealed_consistency.py`；`checks.fix05_consistency_gates.py` 0（四类注入全部非零） |

## 2. 修改文件

- 收尾与基线：`tools/finalize_8022.py`（`--baseline`/`--out-dir`、前置校验、id_map 参数化、新增 5 个步骤）、
  `tools/fix05_baseline.py`（本轮冻结基线）、`tools/fix03_id_map.py`（`--old-claims` 由收尾传入）
- BIT 正式来源：`tools/type_specs/bit_claims.py`（新）、`tools/type_specs/bit_deep.py`
- 证据用途：`tools/claim_publish/publish.py`、`tools/factor_index/build.py`、`lookup.py`、
  `tools/queries/{evidence,claims,coverage,gaps}.sql`、`tools/queries/{evidence_legacy,claims_legacy}.sql`（新）、
  `tools/render_knowledge.py`、`checks/semantic.py`（D16）、`tools/fix03_gaps.py`（`link_depth` 改按 `effective_use`）
- 历史/当前分离：`lookup.py`、`tools/fix03_combination_matrix.py`、`tools/render_knowledge.py`、
  `checks/fix04_superseded_acceptance.py`
- 门禁：`tools/fix04_warnings_reconcile.py`、`tools/warnings_triage.py`（新增 `step_id` 列）、
  `tools/fix05_sealed_consistency.py`（新）
- 新增检查：`checks/fix05_bit_claims.py`、`checks/fix05_consistency_gates.py`、`checks/fix05_finalize_smoke.py`、
  `checks/fix05_evidence_use.py`、`checks/fix05_current_claims.py`、
  `checks/fix05_substring_{oracle,consumption,check}.py`
- 报告与产物：`reviews/fix-05/P0/`（各任务报告、处置表、消费 JSON、SQL 复现、差分、回退副本）

## 3. 真实命令与退出码

```sh
# 冻结本轮基线（独立审计 replay.tsv 的 original 列）
python3 -B -m tools.fix05_baseline                                   # 0（51 包，drift 0）

# 正式完整收尾入口（本轮唯一正式验收）
python3 -B -m tools.finalize_8022 --baseline reviews/fix-05/P0/baseline.json \
        --out-dir reviews/fix-05/P0/finalize                        # 0（33 步全部 exit=0）
python3 -B -m tools.finalize_8022 --baseline /nonexistent.json      # 2（blocked / invalid_baseline）

# 主入口冒烟测试（一次性副本）
python3 -B -m checks.fix05_finalize_smoke                           # 0

# P0 专项
python3 -B -m checks.fix05_bit_claims                               # 0
python3 -B -m tools.fix05_sealed_consistency                        # 0
python3 -B -m checks.fix05_consistency_gates                        # 0
python3 -B checks/fix05_evidence_use.py                             # 0
python3 -B checks/fix05_current_claims.py                           # 0
python3 -B -m checks.fix05_substring_consumption                    # 0
python3 -B -m checks.fix05_substring_check                          # 0
python3 -B -m checks.fix05_substring_check --self-inject            # 0（9/9 注入被检出）
```

`reviews/fix-05/P0/finalize/run-log.json`：33 步、`done=true`、`failed_step=null`、
起止 `2026-12-15T07:11:54Z → 2026-12-15T07:14:35Z`；`id_map` 实际命令含
`--old-from …/reviews/fix-05/P0/baseline.json --out …/finalize/id-map.json --old-claims …/frozen-claims.tsv`。

## 4. 数据库运行 ID

本轮**没有新增运行**（未改 SQL/绑定/判据/计划）。引用的是独立审计已复跑一致的封存运行：

| 用途 | run_id |
|---|---|
| SUBSTRING 消费与 9 条 NULL 长度例 | `run.F-str-substring.20261215T025543Z.45c8` |
| 05-06 注入负例涉及的 UPDATE 语句失败用例 | `run.T-type-binary.20261215T051112Z.faa2`（最新） |
| 索引核对范围 | 51 个包各自最新完整运行（共 21,290 个步骤、6,912 条结论引用） |

## 5. 内容差分

- `reviews/fix-05/P0/finalize/id-map.json`：用例 added 0 / removed 0 / changed 0 / same 2,219；
  结论 1,145 → 1,145（added 0、removed 0）；errors 为空。
- 索引 `claim_links` 新增 `declared_use / effective_use / bucket / independent_criterion /
  criterion_level / effective_use_reason / target_criterion_json / effective_use_source`；
  实际用途分布：support 5,846、case 451、prepare 272、observe 158、contradict 137、recheck 23、pending 15、skipped 10。
  「声明 support 但实际不是 support」共 93 条（其中 58 条为审计清单里的对象）。
- 统计（当前有效口径）：结论 1,145 = 当前 1,143 + 历史 2；conflict 28 = 当前 26 + 历史 2；
  关联深度当前 2,037 / 112 / 70（含历史 2,039 / 112 / 68），未关联 70 = 68 + 2 个只有历史链接的用例（未补造结论）。
- 库规模不变：2,219 用例、627 运行、1,145 结论（1,032 verified / 85 observed / 28 conflict）、
  终态 2,005 as_expected / 210 observed / 4 mismatch / 0 conflict。

## 6. 一个完整的 CLI 结果（SQL、对象、操作、期望、实测、命题与可引用状态）

```jsonc
// python3 lookup.py evidence --claim-id clm.F-str-substring.null-length-returns-null --limit 60 --json
{"step_id": "cas.F-str-substring.ext-null-length-binary-5.2111.s03",
 "case_id": "cas.F-str-substring.ext-null-length-binary-5.2111",
 "run_id":  "run.F-str-substring.20261215T025543Z.45c8",
 "phase": "read",
 "sql":   "SELECT HEX(SUBSTRING(b, 1, NULL)) FROM t",      // 操作
 "use": "support", "declared_use": "support", "effective_use": "support",
 "executed": 1, "verdict": "match"}
```

- 对象：`t.b BINARY(5)`（s01 `CREATE TABLE t (b BINARY(5)) ENGINE=InnoDB ROW_FORMAT=DYNAMIC`），
  写入 s02 `INSERT INTO t VALUES (_utf8mb4'A中')`；
- 期望与实测（封存 `cases.jsonl`）：`expected = {"rows": [[{"t": "null"}]]}`，
  `rows = [[{"t": "null"}]]`，`verdict = match`；
- 命题：`clm.F-str-substring.null-length-returns-null`（status=verified、assertion_scope=behavior、
  9 个用例 / 45 条引用步骤 / 27 条 support），表述为「长度参数显式写成 NULL 时结果均为 NULL，与起点无关」；
- 可引用状态：用例终态 `as_expected`、`expect=success`；结论 `historical=false`、`superseded_by=[]`。

## 7. 未解决问题

1. `claim_step_evidence` 视图里 `expected/actual` 仍显示为 `null`（显示的是选择器字段而不是步骤自身的
   期望与实测，封存 `cases.jsonl` 中两者都在）。属查询展示缺口，本轮未改（P0 范围外，已记录）。
2. 58 条引用仍归档在 `contrary_evidence` 桶：搬桶需要改 `claims/definitions` 的声明用途，会抹掉
   「原本声明为支持」这一事实，本轮只做 `effective_use` 分离，未搬桶。
3. 1 条待审（`clm.S-prepare-context.no-context-type` 的 `.0001.s08`：用例终态 mismatch、步骤既无判据也无相反结果）
   需规划模型裁决。
4. `clm.O-trigger-read-new-gen.new-g-allowed` 的 note 仍写「用例终态为 conflict」，与封存的 `as_expected` 不符。
5. `tools/fix03_gaps.py` 默认输出目录仍指向 `reviews/fix-03/gaps`。
6. 封存一致性默认只核对每包最新完整运行（`--all` 可核对全部 627 个运行，未纳入正式收尾）。
7. 05-02 的 26 条扩展语料仍是真实未覆盖负例；若后续补了对应用例，应更新负例清单而不是删检查。
8. `checks.fix05_substring_consumption` 在缺链接时只记录（退出 0），强制非零由 `fix05_substring_check` 负责。

## 8. 回退方式

- 各任务均保留改动前副本：`reviews/fix-05/P0/*.before-0504`、`*.before-0505`、
  `reviews/fix-05/P0/05-02/backup/`、`reviews/fix-05/P0/05-05/*.before-0505`。
  注意：`reviews/fix-05/P0/lookup.py.before-0504` 早于 05-05 的改动，用它整体回退会一并撤销 05-05。
- 基线回退：本轮冻结基线 `reviews/fix-05/P0/baseline.json` 与 fix-04 的
  `reviews/fix-04/A/rollback/fix03-state.tar.gz`（整轮回退到 fix-03 已验收状态，只在独立目录解包）。
- 收尾入口：`--baseline` 换成 `reviews/fix-04/A/baseline.json` 即可复现 fix-04 的旧端差分。

## 9. 未开始（按要求不报为完成）

P1（05-07 至 05-12）、P2（05-13 至 05-19）、P3（05-20、05-21）**均未实施**。

## 10. 独立审计复核入口（可直接执行）

### 10.1 修复前证据（只读，来自上一轮独立审计）

| 复核对象 | 证据文件 |
|---|---|
| 05-01 收尾失败与定位补丁 | `reviews/audit-8022-fix-04-independent/finalize.json`、`finalize-retry.json`、`diagnostic-only.patch`、`commands.txt` |
| 05-02 发布后验收失败 | `reviews/audit-8022-fix-04-independent/c06-c07-fail.json`、`c07-post.json`、`consumer.json` |
| 05-03 BIT 静默降级 | `reviews/audit-8022-fix-04-independent/probes.py`、`probes.json`（`bit_claims` 段） |
| 05-04 证据角色清单 | `reviews/audit-8022-fix-04-independent/support-observed.tsv`、`extra-queries.json` |
| 05-05 历史与当前 | `reviews/audit-8022-fix-04-independent/link-depth.tsv`、`matrix-audit.tsv`（E6-0010） |
| 05-06 两个放行反例 | `reviews/audit-8022-fix-04-independent/probes.py`、`probes.json`（`wrong_reference_only`、`index_row_only` 段） |

### 10.2 本轮修复前/修复后产物

- 05-01：`reviews/fix-05/P0/05-01-report.md`、`baseline.json`（本轮冻结基线）、`finalize/run-log.json`、`finalize/id-map.json`
- 05-02：`reviews/fix-05/P0/05-02-report.md`、`05-02/`（含 `reproduce_before.py` 复现旧检查器 18 条失败）、
  `function-consumption.json`、`substring-sql-repro.md`
- 05-03：`reviews/fix-05/P0/05-03-report.md`（正式来源 `tools/type_specs/bit_claims.py`）
- 05-04：`reviews/fix-05/P0/05-04-report.md`、`05-04-disposition.tsv`（五列 + 最终 use + 理由）、
  `05-04-before-after.json`、`05-04-before-lookup-support.json`、`05-04-source.diff`、`*.before-0504`
- 05-05：`reviews/fix-05/P0/05-05-report.md`、`05-05/`（`before/`、`before-sim/`、`after/`、`negatives.json`）、
  `*.before-0505`
- 05-06：`reviews/fix-05/P0/05-06-report.md`

### 10.3 复核命令与预期退出码（项目根执行）

```sh
set -e
# 0) 正式入口（本轮唯一正式验收）：必须 0；缺基线必须 2 且不改发布件
python3 -B -m tools.finalize_8022 --baseline reviews/fix-05/P0/baseline.json \
        --out-dir reviews/fix-05/P0/finalize
python3 -B -m tools.finalize_8022 --baseline /nonexistent.json        # 预期 2
python3 -B -m checks.fix05_finalize_smoke                             # 预期 0（副本内跑完整入口）

# 1) 六项专项：全部预期 0
python3 -B -m checks.fix05_bit_claims
python3 -B -m tools.fix05_sealed_consistency
python3 -B -m checks.fix05_consistency_gates
python3 -B checks/fix05_evidence_use.py
python3 -B checks/fix05_current_claims.py
python3 -B -m checks.fix05_substring_consumption
python3 -B -m checks.fix05_substring_check
python3 -B -m checks.fix05_substring_check --self-inject              # 预期 0（9/9 注入被检出）

# 2) 错误注入必须失败（均在一次性副本内，脚本已内置）
python3 -B -m checks.fix05_bit_claims            # 内含「删正式来源」「清空 CLAIMS」两个负例
python3 -B -m checks.fix05_consistency_gates     # 内含「只换 reference」「改 .1976.s06 errno」
                                                 # 「claim_links 改挂」「改写 verdict」四个负例
python3 -B checks/fix05_current_claims.py --run-negatives   # 4 个变异全部被拒
python3 -B checks/fix05_evidence_use.py --selftest          # 8/8 负例
# 外部注入：在索引副本里删掉某条 SUBSTRING 相关链接后
KB8022_INDEX=<副本> KB8022_FIX05_OUT=<目录> python3 -B -m checks.fix05_substring_check   # 预期 1

# 3) 回归（应保持 0）
python3 -B -m checks.semantic && python3 -B -m checks.semantic_selftest
python3 -B -m checks.audit_regression && python3 -B -m checks.run_questions
python3 -B -m checks.fix03_query_acceptance --no-write
python3 -B -m checks.fix03_substring_acceptance --no-write
python3 -B -m tools.fix04_index_freshness && python3 -B -m tools.fix03_rollback_check
```

### 10.4 复核注意事项

- 变异测试只能在一次性副本执行；`tools/fix05_sealed_consistency.py` 与 `tools/fix04_index_freshness.py`
  **只读、不会重建被测样本**，被改坏的索引副本必须由它们报错，而不是被重建掩盖。
- 本轮没有新的数据库运行；如需独立复跑，请按上一轮审计的 `replay.py` 方式在新隔离实例执行
  （51 包 / 2,219 例，单包上限 120 秒），并与封存摘要比对。
- `checks/fix05_finalize_smoke.py` 会在一次性副本里**真实运行完整收尾入口**（约 2.5 分钟），
  不要在正式目录执行变异。
