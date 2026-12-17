# Phase 2 B01 结果索引

B01 只做 `reviews/phase2-8022/A03/b-scope.json` 的 `batches.B01` 共 27 卡：9 个 T 类型、17 个 E 观察复核、X06/Q10；Q09 另以 `P2-Q09` 支持记录给出证据与空白。B02/B03/G2/C/后备未启动。A01–A03 的交接、ZIP、卡、候选与日志保留。

- 新候选：`phase2-work/candidate-b01/sprint8022/`
- 新预览包：`phase2-work/releases/mysql-8022-p2-b01.zip`（SHA-256 `d9a565a3b97f8ef817450949b1c2e4e260ef6a65c39372ea6620a6f5a815734d`；候选摘要 `4d23d0ecb71a3f7f1e928fb299a741f7bf8b0a128062ab14c280bf51281cf14e`）
- 新交接：`phase2-work/handoff/p2-b01.md`
- 新卡路径：`phase2-work/b01/<卡号>/result.json`（27 张）
- 真实命令日志：`phase2-work/b01/logs/command-results.json`（84 项命令全部 exit 0）
- 干净包产物：`phase2-work/b01/logs/clean-artifacts/`
- 源库审计：`phase2-work/b01/logs/inspect-b01.json`
- 构建器回归：`phase2-work/b01/logs/build-cards-negative.json`
- 卡/依赖/来源/日志检查：`phase2-work/b01/logs/cards-check.json`（27/27 PASS，缺失来源 0、日志不一致 0，A01–A03 与基线保留通过）
- A01–A03 保留清单：`phase2-work/b01/logs/a03-preserved.json`
- 变化：`phase2-work/b01/changes-vs-r6.tsv`（新增 46、修改 3）、`phase2-work/b01/changes-vs-a03.tsv`（新增 9、修改 20）

B01 核心：`phase2/records.jsonl` 40 条（A03 12 + B01 28），121 事实、87 claim、17 `e_reviews`；T 类型卡各 4–6 个完整深库 claim；E 卡保留 R6 `observed` 等级并逐项给出同条件/相近条件/观察；X06 仅新增必要 8.0.22 双跑（2 run / 76 步），严格/空模式 × INSERT/UPDATE/INSERT IGNORE 六组；Q09 复用 R5 边界运行与 A03 深库 claim。
