# W01 独立验收 · 第 23 轮

2026-12-17，暂不通过，返修 W01R1。只做广度。W00 继续可用，不修改 W01、R6、Git 或数据库。

## 已核实

- [交接与 ZIP 摘要](received.sha256)已核对。代码审阅后将包解至新建临时目录，19 个文件逐一匹配源目录，未见原件或正文包。W00 清单无差异，R6 冻结 1,394/1,394 通过。
- check_source.py 对照 source-baseline.json 无差异。独立遍历 402 节点的编号和节点名、688 个 HELP 的 ID 和标题、1,043 个条目的名称、ID 和别名共 2,669 条查询，已查各类别和清单中的探针。COUNT DISTINCT、BLOB DATA TYPE、XA 新入口可用。MERGE 保持引擎主题。
- 临时根放入 W00 副本、sprint8022/output/manual-check.tsv、exports/mysql-8.0.22-functions 下的 builtins.jsonl 与 summary.json，包解到 breadth-work/w01。依次执行 python3 -B breadth-work/w01/tools/ 下的 verify_w01.py、negative_w01.py 和 build_w01.py，三者均 exit 0，原 4 项负例符合预期，重建 data 与原目录 diff exit 0。复现独立检查用 python3 -B reviews/breadth-8022/W01/review_w01.py <临时根>。脚本退出 0 表示取证完成，验收看 [实际结果](independent.json)。
 
## W01R1 必修

1. 按词查多义应保留，但按 HELP 主题查须限定语义。build_w01.py 把 prim+hits 直接合并，产生 25 个主关联与候选不相同的主题，见 ambiguous_primary。逐一裁定，另外核 64 条次级映射。可附同名候选，明确分栏且不能混入 entries 或事实。实查 --help-topic 28 只应指日期类型，129 表示函数。120 数学 TRUNCATE 混入表 DDL，181 混入字符集，539/544 语句混入函数（函数另有 196/214），494、512/617、525/618、624/47 等同理。54 比较等号不应带 79 赋值。核双向归属和所有多义项，不按同名机械合并。校正 w00_exact_or_alias 以 W00 原数据实算，新增别名单列。修正“64 项原本都有名称命中且条目的 help_id 为空”说法，原 113 个无主关联主题中 53 个有同名命中，有些条目另有主 HELP。
2. 80–83、617、618 六个旧 HELP 节点在本地 Info 不存在，保留旧 URL，按本地语义定位 flow-control-functions 14.5、create-function 15.1.14、drop-function 15.1.26，正反向一致。13/14 字面量说明中的 11.1.1 与本地 boolean-literals 11.1.6 矛盾。依据本地 news-8-0-22.html 和 HELP 对照列出实际差异，至少逐项处理 570–572、665–666 的复制新旧拼写及定位，不只计算日期差。遇不确定，显式留缺口。
3. lookup_w01.py 的 section() 抹去 direct、related 后把 w00_linked 和 w00_excluded 合并。--section 15.1.20.10 --full 虽标 version_excluded_only，仍混入 6 个正常条目及 27 个无关 behavior 分支。15.1.20.11 混入 21 个，15.4.2.3 混入 CHANGE MASTER TO。五个版本排除章节都须仅展示排除结论与版本依据，相关项至多保留带明确关系的 ID，不得附带行为。普通章节区分直接与相关，按真实节点和条目关联，避免把同页全部条目当作条款证据。
4. 原校验器在独立副本上将 HELP 81 的 proposed_links 换成 fn.SUM、manual_node 改成不存在的节点、evidence_level 改成 behavior，三次均 exit 0，查询可见错值。见 independent.json 的 negative。按来源独立重算并比较实际关联集合、节点、版本和证据等级，避免仅验总数或引用 ID 存在。三例均须在副本上分别被校验器明确拒绝，附错因，查询不能以实测身份输出伪造值，保留 ABS 对照。另加同名误绑、排除页混入行为的反例，保留原四类。
 
## 交付

只写 breadth-work/w01r1/、breadth-work/handoff/w01r1.md 和 breadth-work/releases/mysql-8022-wide-w01r1.zip。沿用 W01 的只读来源。自包含增量脚本与自写映射可在干净目录配只读输入复建，所有路径改到新版。给出复现命令、真实日志、退出码、未确认项、回退和包摘要。禁止打包原文、HELP 正文、旧版或隐私数据。完成或受阻后停下，不启动 W02。
