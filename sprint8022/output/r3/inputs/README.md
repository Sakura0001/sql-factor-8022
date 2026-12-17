# MySQL 8.0.22 首周版 R2 独立复核与 R3 验收要求

2026-12-16，原会话第 3 轮 13:15 交接。保留 R2 作试用资料。**模型批量取证和直接复跑场景暂未验收**。下一轮派工标识 SQL8022-R3-968ba9358b3e。

## 已核实的部分

- [原交接](delivery-r2.md) 和 R2 ZIP 内文件与工作区对应内容一致。R1 包的 527 份证据逐份比对未变。共 258 项、1,598 分支、577 份同构建 8.0.22 档案和 26,231 步。[统计与筛选抽查](summary.json)、[版本及分类对照](proof.json)。解压临时副本的八个脚本退出码均为 0，见 [checks.txt](checks.txt)。筛选 BINARY 只返回一个 behavior，SHUTDOWN 的 behavior 结果为空，之前的详情串级已解决。
- 620 个 behavior 中专项复核 290 个，规则判定 330 个。另有 69 个 pending、778 个 observed、12 个 restricted 和 119 个 candidate。专项复核总数 293 还包括 3 个 observed。以上为数据分级统计，不代表独立复判了每一条。全量可引用条目为 112/258，其中类型 33/37、DDL 29/47、DML 32/42。按当前目录计数，不据此推断官方所有语法变体已覆盖。
- [独立复测](recheck.json) 使用核准构建、一次性数据目录、私有 socket 和禁网实例。仅运行 [固定抽查 SQL](recheck.py)，未回放全库。R2 新增的 TINYINT、DECIMAL 与生成列部分结果在本地可复现。

## P0 让模型确实取回所有判据

lookup.py 的 _evidence_lines 在同一分支只按 seq 去重。不同运行可以同时有第 6 步，后一个会消失。全量按 (branch_id,run,seq) 对比，19,206 个唯一分支步骤引用里漏了 2,531 个，涉及 329 个分支。其中 2,118 个 behavior 判据引用漏掉 455 个，影响 178 个 behavior，111 个的判据在该列表中全部消失。原始文件和分支内路径仍在。[逐项缺失](missing.tsv) 的 is_criterion=1 代表判据。[核查程序](proof.py) 使用同一扁平化函数做全量核对，另通过 query 抽测分支。

- 在 sprint8022 下用 python3 -B lookup.py --branch '13-DECIMAL#B1' --proof --citation behavior --step-limit 500 可见仅 11/16，漏 R2/types/decimal.json 第 6 至 10 步。13-BINARY#B1 仅 10/12，漏 R1/A/binary-varbinary-formal.json 第 10 和 11 步。
- [临时副本试改](trial.py) 将分支内部去重键换成 (runpath,sq)，[试验结果](trial.txt) 全部 19,206 项取齐，分页大小 3 时上述两例分别 16 和 12。未改产品。请 R3 在产品中实现，补跨运行同序号、同运行重复引用、分页、过滤、反查与空结果测试。验收用分支当前实际引用集合比对，不能硬编码总数。新增分支也必须零丢失、零多出、无重复，behavior 判据应能逐项取回。标明哪些步骤属于判据，前置与历史分歧不能单独作为结论。

## P0 修复模型场景与交接矛盾

1. R2 交接第三节和桌面回复称 13-TINYINT#B3 是 pending。实际 work、分支索引、claim-review.tsv 和查询均为 behavior。R2/types/tinyint.json 第 10 至 15 步已补判据。独立复测中数值读回为 5，CAST(a AS CHAR) 与 CONCAT(a,'') 为 '005'，CAST(a+0 AS CHAR) 和经 UNION 派生后再转字符为 '5'，写 -1 报 1264。请在 R3 明确勘误，保留旧交接。区别数值与字符串展示，单看驱动返回整数无法判断补零。汇总表、抽例与实际查询同源校验。
2. output/r2/retrieval-scenarios.tsv 的 S3 错列，candidate_sql 是“默认严格 sql_mode…”说明，verified_result 是路径，lookup_command 为空，Markdown 的 SQL 块也错。S4 写入没有创建的 ch_mb，单独复测报 1146。S5 缺父表 p，c 的声明与结果不符。S7 仅插入 (1,2)，实际只读到 (1,2,3)，要得到报告中的第二行及更新结果，还需插入 (3,4) 和更新。S6/S9/S10 需要独立前置表和种子数据。S12 的检索命令混进无关 EXCEPT。
3. R3 将 S1–S10 各做成可独立使用的完整小例子，包括前置、动作、断言、条件、变化、缺口、清理或一次性隔离策略。拆出未实测的扩展写法，勿把不同 SQL 的结果拼到一个例子。用同一份结构化来源生成 TSV 和 Markdown。逐例在空白隔离库安全复跑，给出实际结果、预期错误码和对应 run/seq。S11 分别查两条版本排除，S12 只检查候选、依赖和未测原因，无需运行受限操作。原检查只验证字段非空、分支和部分证据存在，不能证明脚本可跑。新增错列、缺前置或预期行数不符的失败样例。检索命令用参数数组构造，避免直接执行任意文本。

## P1 首周补内容，控制范围

- 先补尚无 behavior 的 MULTIPOINT、MULTILINESTRING、MULTIPOLYGON、GEOMETRYCOLLECTION。再选常规 DROP INDEX、DROP TRIGGER、标量、行、IN、EXISTS 子查询。每项至少一个独立可复跑的基本形态和一个有意义变化，附官方章节、8.0.22 适用条件、预期和证据。优先利用已有观察，判据不足就新建有预期的运行。未解决原样披露，禁止批量改级。
- 将现成 BINARY/VARBINARY 的长度、空串、空格、NULL、尾零、生成列和索引等变化整理成模型可查的紧凑示例。标出哪些已有实测，哪些仍是候选。保留原来 69 个待核的边界，本轮不以清零作为目标。暂不扩展白盒、管理权限、复制、实例启停、插件或异常回放。
- 新建 sprint8022/output/delivery-r3.md 和独立 R3 ZIP。列出复跑命令、实际退出码、修前修后数据、场景路径、待办与证据。解压副本再验证。保留旧包、历史证据和独立审查目录。完成后在原会话明确回复交接文档路径。
