# Phase 2 B01R3 离线负例修复索引

B01R3 只修 B01R2 的离线负例与包内检查器；27 卡、records/bindings/e-reviews、原证据与实测全部复用 B01R2，未重做卡、未跑数据库。B02/B03/G2/C/后备未启动；A01–A03、B01、B01R1、B01R2、R6、原库、计划与 reviews 保留。

- 新候选：`phase2-work/candidate-b01r3/sprint8022/`
- 新预览包：`phase2-work/releases/mysql-8022-p2-b01r3.zip`（SHA-256 `3a41964a032f29fec8c35dd3d3353bb683d8d947b40b673f4e02a1efaa3e7379`；候选摘要 `1829e34436c699d1ef686ecdd6c45129d271022bbcc2fc822c1036224829e773`）
- 新交接：`phase2-work/handoff/p2-b01r3.md`
- 同批日志：`phase2-work/b01r3/logs/command-results.json`（88 项命令）
- 复用清单：`phase2-work/b01r3/reuse-manifest.json`（27 卡 SHA + 证据复用 + 候选差异）
- 包内检查器：`candidate-b01r3/sprint8022/tools/check_links.py`
- 自测：`candidate-b01r3/sprint8022/tools/b01r3_selftest.py`
- 干净包产物：`phase2-work/b01r3/logs/clean-artifacts/`
- 链接正例输出：`phase2-work/b01r3/logs/check-links.json`
- 负例检查器诊断：`phase2-work/b01r3/logs/clean-artifacts/output__p2__b01r3-checker.json`
- 缺/坏检查器自测：`phase2-work/b01r3/logs/clean-artifacts/output__p2__b01r3-selftest.json`
- B01R2→B01R3 ZIP 差异：`phase2-work/b01r3/logs/compare-patch.txt`
- 候选差异：`phase2-work/b01r3/changes-vs-b01r2.tsv`
- 旧版保留清单：`phase2-work/b01r3/logs/preserved.json`（含 A03/B01/B01R1/B01R2 候选摘要）

唯一改动：`tools/p2_b01_negative.py` 改为执行包内 `tools/check_links.py` 并严格校验正常/故障输出；新增 `tools/check_links.py` 与缺/坏检查器自测；`output/p2` 仅更新负例、检查器和自测日志。
