# 阶段交付 · audit-8022-fix-02（BINARY / VARBINARY 深度样板 + 知识关联修正）

> 唯一验收版本 **MySQL 8.0.22**；所有行为结论来自隔离实例实测；观察不升级为结论；手册与实测不一致时保留分歧。
> 基线：`reviews/audit-8022-20261214/`（未修改）与 `handoff/audit-8022-20261214.md`。

## 1. 本阶段修改内容

### A　修正知识关联

- **等级缺口**（`reviews/levels-fix-8022/`）：基线 200 个等级逐条分析，分类：缺少判据 185；判据与实测冲突（保留原状） 6；等级本身冗余 5；已测未整理 2；合理声明级验证 2。5 个 cases=0 的等级中，S-prepare-context 的 `'a'` 与 `NULL` 判定为**被测输入**并新增 6 个单绑定值用例（6 → 12 例，绑定精确到步骤）；T-charset-inventory 的 SHOW 改为该用例的 subject；两个公共观察函数等级判定为**观察工具**，在 catalog 等级 note 中写明，不做用例级绑定。
- **未关联用例分流**（`reviews/link-triage-8022/`）：155 例逐条分流：可独立发布 85；观察 52；冗余对照 7；待补测 7；已有结论漏挂 4。五个二进制主题中 3 条「已有结论漏挂」已补上步骤级 evidence（`tools/type_specs/strings.py`）；85 条「可独立发布」已给出建议表述、成立条件、判据来源与可解析的步骤选择器（未批量发布，见 §7）。
- **异常用例处置**（`reviews/exceptions-8022/`）：4 个 mismatch 与 6 个 conflict 逐例给出最小复现 SQL、独立判据、实测值及类型、诊断与仍不确定的原因；**10 条全部保持原终态**，没有改预期迎合实测。处置分布：保留原状态（conflict） 6 条；保留原状态（mismatch） 4 条。

### B　BINARY / VARBINARY 深度样板

- 新增 `tools/type_specs/binary_deep_base.py`（上下文、判据约定、用例构造器）、`binary_deep.py`（聚合器，输出用例 / 因子 / 结论）与五个维度模块：
  - `binary_deep_length.py`：长度与输入（省略长度、0、1、普通长度、上界与相邻值；NULL、空串、空格、尾空格、零字节、嵌入零、数字与数字文本、字母、多字节字符、十六进制字面量含奇数位）
  - `binary_deep_write.py`：写入与比较（严格/非严格 × 短值/等长/超长、UPDATE、DELETE、多行写入、比较、排序、唯一键重复、NULL）
  - `binary_deep_gen.py`：生成列（来源列与结果列、VIRTUAL/STORED、恒等与非恒等表达式、INSERT/UPDATE 重算、DEFAULT、显式写入被拒、索引、拒绝后状态、元数据与 SHOW CREATE TABLE 观察）
  - `binary_deep_trigger.py`：触发器（六种时机读 OLD/NEW 的实际字节、触发次数、最终表值；赋值与读取分开；INSERT 引用 OLD / DELETE 引用 NEW 被拒；对 OLD 赋值被拒；AFTER 中对 NEW 赋值登记为分歧；生成列读取/赋值登记为 conflict）
  - `binary_deep_index.py`：索引与约束（普通、唯一、主键、前缀、联合、外键同类型/子列更宽/父子异类型/级联删除；声明接受与运行效果分开；EXPLAIN 只作观察）
- `tools/type_specs/deep_registry.py` 统一注册深度模块，`tools/type_author.py` 与插件模板改为通过注册表接入（TINYINT 深度样板保持不变）。
- `lab/mysql8022/steps.py` 新增三个有手册依据的错误类别：`trigger_row_assignment`(1362)、`generated_column_default`(1221)、`generated_column_primary_key`(3106)。

### C　告警分流与交付

- 语义告警分流（`reviews/warnings-triage-8022/`）：`strengthen_behavior` 203；`declaration_ok` 94；`covered_by_deep` 36。
- 覆盖矩阵：`reviews/binary-coverage-8022.md`（由 `tools/binary_coverage.py` 生成）。

## 2. 覆盖矩阵（五个二进制主题）

| 主题 | 计划用例数 |
|---|---:|
| T-binary-width | 8 |
| T-binary-varwidth | 24 |
| T-binary-padding | 18 |
| T-type-binary | 120 |
| T-type-varbinary | 121 |

完整矩阵（维度 × 类型 × 终态）与逐用例清单见 `reviews/binary-coverage-8022.md`。

## 3. 前后统计变化

| 指标 | 审计基线（20261214） | 本阶段 |
|---|---:|---:|
| 正式封存运行 | 386 | 498 |
| 用例数 | 1869 | 2056 |
| 终态 | 1663 / 196 / 4 / 6 | 1828 / 212 / 4 / 12 |
| 结论总数 | 799 | 980 |
| 结论状态 | 724 / 67 / 8 | 884 / 82 / 14 |

说明：用例与结论的增加来自 BINARY/VARBINARY 深度样板（每类型 90/91 个深度用例及其逐例结论）与 S-prepare-context 新增的 6 个单绑定值用例；conflict 由 6 增至 12，是因为二进制深度触发器模块按「手册限制 vs 实测成功」登记了每类型 2 条生成列分歧与 1 条 AFTER 触发器对 NEW 赋值的分歧，**原有 6 条 conflict 状态未改变**。

## 4. 真实数据库运行编号（五个二进制主题最新封存运行）

| 主题 | run_id |
|---|---|
| T-binary-width | `run.T-binary-width.20261214T152655Z.17ad` |
| T-binary-varwidth | `run.T-binary-varwidth.20261214T152645Z.c155` |
| T-binary-padding | `run.T-binary-padding.20261214T152635Z.671e` |
| T-type-binary | `run.T-type-binary.20261214T152748Z.ca36` |
| T-type-varbinary | `run.T-type-varbinary.20261214T153347Z.cd07` |

全部主题的最新运行编号可用 `python3 lookup.py summary` 或 `python3 -m tools.factor_index.build` 后查询。

## 5. 复跑结果

- 每个主题最近两次封存运行逐例比对：51 个主题中 51 个一致（`reviews/rerun-compare-8022/summary.json`）。
- 语义审计：违规 0、警告 333（`checks/reports/semantic-8022.json`）。

## 6. 尚未解决的问题

- 4 个 mismatch（S-prepare-context 2 例参数类型、T-charset-pairs 1 例 binary 元数据、T-type-bit 1 例 HEX 前导零）与 6 个 conflict（触发器引用生成列）保持原状；处置表已给出最小 SQL、判据与补测建议。
- 185 个等级「缺少判据」、6 个「判据与实测冲突」、5 个「等级冗余」仍未处理（见 `reviews/levels-fix-8022/levels.tsv`）。
- 85 条「可独立发布」的结论尚未批量发布（选择器已验证可解析，见 §7）。
- BINARY/VARBINARY 仍未覆盖：非严格模式 UPDATE 超长、多行超长位于首行/中间行、显式事务回滚边界、`INSERT IGNORE` / `ON DUPLICATE KEY UPDATE`、DISTINCT/GROUP BY 对尾随 0x00 的处理、STORED 生成列在触发器中的读取/赋值、触发器通过 OLD 引用生成列、FOLLOWS/PRECEDES 触发顺序、多字节字符在比较中的影响、按生成列分区等（各模块汇报中已逐条列出）。
- 执行器仍缺少「否定判据」（诊断集合为空），「不产生警告」类知识只能停留在 observed。
- SQL 级 PREPARE 不能代替原生协议绑定；相关结论不得外推。

## 7. 下一阶段建议

- 按 `reviews/link-triage-8022/unlinked-triage.tsv` 的「可独立发布」清单批量补结论（选择器已验证），优先整数与 BLOB/TEXT 的取值类。
- 按 `reviews/exceptions-8022/README.md` 的补测建议，为 S-prepare-context 增加 `Com_stmt_reprepare` 前后增量与 `fields.type_code` 记录，为 T-type-bit 增加 `OCTET_LENGTH`/`b+0`/`HEX(CAST(b AS BINARY))` 对照，为 T-charset-pairs 增加 `DATA_TYPE`/`COLUMN_TYPE`/`SHOW CREATE TABLE` 与 VARBINARY 对照组。
- 把 BINARY/VARBINARY 深度样板的结构推广到 CHAR/VARCHAR（先补判据再复制），并按 `levels.tsv` 的「缺少判据」清单逐项补判据。
- 下一批选一个函数（如 SUBSTRING），从函数参数角色反查可组合因子，验证模型能否找到并复现。

## 8. 验收命令与退出码

```sh
zsh tools/rebuild_all.sh        # 重新生成 catalog/定义 → 重新展开 → 每包两次运行并比对
zsh tools/finalize_8022.sh      # 比对、发布、索引、渲染、校验、复核表、验收（任一步失败即退出）
python3 -m tools.binary_coverage > reviews/binary-coverage-8022.md
python3 -m tools.warnings_triage
python3 -B plan/test_dispatch.py
python3 lookup.py coverage --factor-id fac.T-type-binary.deep-index --limit 2 --json
```

本阶段实际退出码见 §9。

## 9. 本阶段实际执行的验收结果

- `tools.factor_validate.validate`：错误 0、警告 0。
- `checks.semantic`：违规 0、警告 333。
- `checks.run_questions`：35/35 通过。
- `checks.audit_regression`：{'tests': 8, 'result': 'OK'}。
- finalize 步骤：rerun_compare、publish、build_index、render、validate、either_review、diagnostics、claims_review、tinyint_cov、write_readme、regression、semantic、selftest、questions、write_reviews、write_scope；失败步骤：无；完成标记：True。
- `plan/test_dispatch.py` 输出尾部：.....
----------------------------------------------------------------------
Ran 5 tests in 0.270s

OK


## 10. 回滚方式

- 深度样板：删除 `tools/type_specs/binary_deep*.py` 与 `deep_registry.py`，`type_author` 会回到只有 TINYINT 深度样板的状态；`tools/type_author.py` 与插件模板的注册表改动可单独还原。
- 错误类别：从 `lab/mysql8022/steps.py` 删除新增的三个类别即可（已引用它们的用例会因未知类别被判定为 error，因此回滚后需要重新展开并复跑相关主题）。
- 证据：本阶段只新增运行目录，未覆盖或删除任何旧运行；结论与索引可由文件重建。
- A 阶段修改：`scenarios/8022/S-prepare-context/plugin.py`、`scenarios/8022/T-charset-inventory/plugin.py`、`tools/catalog_author.py`、`tools/type_specs/strings.py` 的三段新增 evidence 均可单独还原。

