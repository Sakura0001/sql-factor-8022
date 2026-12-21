# W01R1 独立复核 · 第 24 轮

**暂不通过，只返修 W01R2。** 原会话最后一次模型请求在重试 5 次后 ECONNRESET，未给出最终回复。已找到带完成声明的磁盘交接和对应 ZIP，按提交时实际内容检查。勿重跑第 24 轮或改写旧目录。

## 通过部分

- [交接和 ZIP SHA256](received.sha256)、[工作目录 SHA256](source.sha256)。核查工具后在临时目录解包，ZIP 21 个文件，无官方原件或 HELP 正文。包内 verify_w01.py、negative_w01.py、从空 data 开始 build_w01.py 依次退出 0、0、0，与包内原 data 对照 diff 退出 0。9 个负例全部拒绝，ABS 对照正常。另独立改 HELP 81 的 proposed_links，验证退出 1，查询拒绝。
- 分别对[包](package.json)与[工作目录](source.json)实际执行 2,669 条名称、别名和 ID 查询，两者都检查了 1,043 条目、402 个章节的编号和节点双向查询、688 个 HELP 的名称和 ID、类别、反向关系、同名候选及五组复制别名。第 23 轮同名串入、6 个旧节点、布尔定位、版本排除页泄漏行为等主要问题已解决。JSON 的 errors 空仅表示遍历完成，验收须看下列差异和负例。
- W01/check_source.py 与 source-baseline.json diff 0，w00.sha256 与 W01 交接及 ZIP 校验通过，R6 1,394/1,394 保持原样，不新增行为实测。

## W01R2 必修及验收

1. 交付不一致。工作目录比 ZIP 晚改过，差异是 README.md、data/help-map.jsonl、logs/commands.json、tools/{semantics,verify_w01,lookup_w01}.py。包中全部 688 项缺 w00_exact_or_alias，源目录已补。以最新工作目录只读为起点。新版先固化所有文件，再打包，只在临时副本复验。逐文件比较文件集和字节，给出摘要，包生成后勿再向打包目录写日志。交接记录最终包检查。
2. 复制语句定位错误。查 breadth-8022/official/news-8-0-22.html 第 564、566–624 行，复制五对旧名到新名的条目结尾是 WL #14171，#14175 属于前一项组复制系统变量。修正脚本、所有数据、说明与交接，按同一条发行说明校验，保留 570–572、665–666 的 URL、对应章节可回查，勿只校验全页含关键字。
3. 五个版本排除页已隔离行为，但 lookup_w01.summarize 略去了 W00 的 detail，--section 15.1.20.10 --full 等返回的 version_basis 提示去看记录，记录却没有引入版本或来源。按条目名、ID、章节号、节点在简版及完整模式均须输出实际 introduced 和 source，对照 W00 的五项逐个核验。禁止正常行为混入。
4. 独立负例漏检。仅在副本将 corrections.jsonl 的 corr.help.417 的 add.links 改成 ["fn.SUM"]，保留 help-map 原状，verify 仍 exit 0，fn.SUM 反查 w01.help_secondary 带 417。应逐项对照来源核验 64 条次级关联及反向集合，查询拒绝错绑或从可信来源还原，ABS 保持正常。保留原 9 例，再做此反例及版本、来源错误负例。关注按名的 help_hits 也不得返回伪造链接。

复现可把已检查的源目录和包分别放到新临时根 breadth-work/source 与 breadth-work/package。按 W01/assessment.md 复制相同只读输入到临时根。运行 python3 -B reviews/breadth-8022/W01R1/review24.py <临时根> source <临时输出.json>，package 同理。第三方脚本只在临时副本执行。W01R2 自验须另写，不依赖本审查脚本。

只新增 breadth-work/w01r2/、breadth-work/handoff/w01r2.md 和 breadth-work/releases/mysql-8022-wide-w01r2.zip。交接含复现命令、真实结果与退出码、未核实处、回退。保持 W00/W01/W01R1/R6、旧证据、计划、exports、reviews 只读，不提交推送，不发布原文，不跑数据库，不开 W02，完成或阻塞后在原会话交接并停下。
