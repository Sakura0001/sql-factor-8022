# 合成夹具（synthetic fixtures）

**本目录下的全部内容都是人工合成的，不是实测证据。**

- 目录：`checks/fixtures/synthetic/{pos,neg}`，与 `evidence/`、`claims/`、`plans/`、
  `knowledge/` 物理隔离；`checks.semantic` 的 D12 检测器会在真实知识目录里查找
  synthetic 标记与 `checks/fixtures` 路径，一旦泄漏即报错。
- 每个 JSON / JSONL 文件都带 `"synthetic": true`；每个夹具根目录带 `SYNTHETIC.json`。
- 重新生成：`python3 -m checks.fixtures.synthetic.generate`
- 自检：`python3 -m checks.semantic_selftest`（能捕获 / 不误报）

| 目录 | 用途 |
|---|---|
| `pos/` | 正例：每个包对应一类必须被报出的问题（D1–D11），另有一个“计划内但无执行记录”的包 |
| `neg/` | 反例：结构相同但数据正确，任何检测器都不得报错 |
| `broken_lookup.py` | 合成 CLI：复用真实 `lookup.py` 但恢复“忽略 offset”的旧缺陷，用于证明 D13 会报错 |

夹具里的 run_id 一律带 `.syn1` / `.old` / `.new` / `.old845` 后缀，日期固定为
`20260101T000000Z`，不会与任何真实运行混淆。

## 证据分桶（steps/1 + use/1）夹具 · fix-03 任务 06

| 包 | 目录 | 用途 |
|---|---|---|
| `S-pos-evidence-use` | `pos/` | 证据用途分桶的正例：observed 结论引用的步骤全部未执行、verified 结论引用未解释的反证步骤、新分桶引用不存在的 `step_id`、未执行步骤被放进“已执行”分桶、引用元数据与封存记录不一致、use/1 声称 verified 却没有 `use=support` 步骤、`evidence_uses` 计数与分桶条数不一致 |
| `S-neg-evidence-use` | `neg/` | 反例：分桶引用正确、存在已执行步骤的 observed / conflict 结论，以及分桶齐备的 verified 结论，任何检测器都不得报错 |

引用形状与 `tools/claim_publish/publish.py` 的 `step_evidence()` 一致（`use` / `declared_use` /
`executed` / `skipped` / `skip_reason` / `selector`），被跳过的步骤一律 `use="skipped"`、
`executed=false`。自检里另有定向断言（`BUCKET_TARGETS`）：每个正例必须由**指定分桶的指定结论**
触发，反例的三个结论不得产生任何 finding。
