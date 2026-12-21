# 第 25 轮 W01R2 独立验收

**通过 W01 目录及检索入口验收，进入 W02A。** 限 MySQL 8.0.22 名称和来源对账，不能据此宣称每种写法都已覆盖或实测。原会话第 25 轮完成，交接与包路径及摘要核实。

- [交接和包摘要](received.sha256)、[工作目录摘要](source.sha256)。比对前一版脚本差异，检查压缩包路径、文件集及内容。解压至新建临时目录，23 文件逐一同源，内置 22 项摘要全对。未见官方原件或 HELP 正文。包依赖本机只读底座。
- 从空 data 重建 build_w01.py 退出 0，与包内 data 逐文件 diff 0。[verify](rerun-verify.json) 和 [negative](rerun-negative.json) 均退出 0，两份日志与包内完全一致。12 个负例逐个被拒绝，对照 ABS 正常。独立修改 HELP 81、corr.help.417 两例均退出 1，错绑未进入 SUM 反查。
- [源码副本](source.json)与[包副本](package.json)分别验证 1,043 条目和 2,669 次名称、ID、别名查询。逐个比对 402 章节、688 个 HELP、类别、同名、反查、探针，两边正常结果一致。五个排除页均有引入版本和来源，无普通条目行为。核过本机官方 news-8-0-22.html 568–624 行五组复制别名及 WL #14171。688 行均有一致的 w00_exact_or_alias。
- W01/check_source.py 比对 source-baseline.json 无差异。W00、旧交接和包及 W01R1 文件清单校验通过，R6 冻结 1,394/1,394 未变。未跑数据库。
- 复现时按 W01/assessment.md 准备临时根只读输入。在其 breadth-work 下分别将工作目录复制为 source、ZIP 解压目录复制为 package，执行 python3 -B reviews/breadth-8022/W01R1/review24.py <临时根> source <输出.json> 和 package 版本。用另一个解压副本运行构建、校验和负例，避免改动原包目录。
- 边界仍有 49 个 HELP 无公共条目、64 个章节无直接条目，386 个函数为 prepare_only。W01 的 direct 反映历史引用，同页链接可能只用于比较。尤其 15.1.14 与 15.1.26 为导航，15.7.4.2 还带有 stored 的历史候选。W02A 需按条款重新判定，不能把章节直连作为存储函数语法依据。手册后续版本限制须在后续各主题逐项审查。
