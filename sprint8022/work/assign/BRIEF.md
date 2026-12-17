# 子代理统一实施说明（MySQL 8.0.22 SQL 测试因子知识库 · 第一周深化）

## 0. 你的身份与边界

- 你只负责 `work/assign/<你的代号>.tsv` 中列出的条目（每行一个条目 ID）。
- **唯一目标版本：MySQL 8.0.22。** dev.mysql.com 的 `refman/8.0` 是滚动手册，包含 8.0.23 及之后小版本的新增能力。
  - 手册写明 "MySQL 8.0.23 and later"、"as of 8.0.2x"、"introduced in 8.0.2x"（x>22）的语法项 → 一律进 `exclusions`，不得作为 8.0.22 的因子。
  - 手册未标注版本、但你不确定 8.0.22 是否已有 → 写进 `unknown`，不要当作支持。
  - 反向也成立：手册标注 "8.0.x 之前"、已移除/弃用（deprecated / removed in 8.0.x）的能力要照实记录，弃用不等于不可用。
- **只写三处**：① `work/<条目ID>.json`（你的条目）；② `work/evidence/<你的代号>/*.json`（probe 运行记录）；③ `work/notes/<你的代号>.md`（进度笔记，随时追加）。
  **禁止修改** `source/`、`output/`、`samples/`、`tools/`、`index.html`、`lookup.py`、`job.py`，以及 `sprint8022/` 以外的任何目录（那是既有知识库和封存证据）。
- 不要新建知识库平台、审计工具、前端或白盒源码映射。不要重跑 `tools/smoke.py`（它是封存证据的来源）。

## 1. 先读懂已有卡片

```sh
cd /Users/yuyu/Documents/ChatGPT/sql因子/sprint8022
python3 -B job.py 13-BINARY            # 卡片 + 任务包 + 已附样例步骤（精确 ID）
python3 -B lookup.py "CREATE TABLE" --proof   # 另一种读法，--proof 会带出该卡关联的实测步骤
```

卡片字段：`form` 语法骨架、`axes` 维度与候选值、`variants` 变化方向、`check` 观察点、`limits` 限制、`sources` 手册链接、`sample_seq` 已有实测步骤序号（对应 `samples/<run_id>/steps.json`）。
这些是**基础条目**，细分语法尚未核对。你的工作是按官方手册把它补深。

## 2. 查官方手册（必须逐条核对版本）

```sh
python3 -B tools/doc.py binary-varbinary.html --max 3000
python3 -B tools/doc.py create-table.html --grep "8\.0\.2[3-9]" --context 2
python3 -B tools/doc.py create-table.html --lines 40:120
```

- 页面地址在卡片的 `sources` 里，也可从 `output/manual-check.tsv`、`source/manual.tsv`、`source/subpages.tsv` 查章节号与页面。
- 需要新页面时（更细的子页），把章节号+URL 记到 `manual` 里，并在 `notes_for_integrator` 说明“需要补 source/subpages.tsv”。
- 手册依据写进 `manual` / `syntax` / `optional_items`；**不要整页搬运原文**，用自己语言概括，必要时引用关键短句。

## 3. 实测（可选但强烈建议，安全语句必做）

`tools/probe.py` 会在**全新的一次性、禁网络、私有 socket 的 MySQL 8.0.22 实例**上执行你给的 JSON 规格：

```sh
cat > /tmp/spec.json <<'EOF'
{"label":"BINARY 边界",
 "session":["CREATE DATABASE d","USE d"],
 "files":{"t.csv":"1,2\n"},
 "steps":[
  {"label":"min","sql":"CREATE TABLE t(b BINARY(4)) ENGINE=InnoDB"},
  {"label":"insert","sql":"INSERT INTO t VALUES (X'41')"},
  {"label":"read","sql":"SELECT HEX(b), OCTET_LENGTH(b), b IS NULL FROM t"},
  {"label":"neg","sql":"CREATE TABLE t2(b BINARY(256))","expect_errno":1074}
 ]}
EOF
python3 -B tools/probe.py /tmp/spec.json --out work/evidence/A/binary-bounds.json
```

- 记录必须落到 `work/evidence/<你的代号>/<名字>.json`，并在该条目的 `evidence` 里引用 `{"run": "...", "seq": [序号], "proves": "这句话被证明的具体内容"}`。
- `status` 只能取：
  - `verified`：该分支的 SQL 已在本工具里真实执行，且返回/错误码能支撑你写下的观察点；
  - `observed`：执行过但只记录了返回，没有语义断言；
  - `candidate`：未执行，仅为文档线索或候选。
- **没执行过的内容一律写 `candidate`，绝不能写成已验证。** 语法成功 ≠ 结果正确；错误码相同 ≠ 语义正确。
- 只能通过 `tools/probe.py` 连数据库；不要连任何其它实例，不要用系统里的 mysql 客户端去连别的服务器。
- 需要文件（LOAD DATA / SELECT INTO OUTFILE）时用规格里的 `files` + SQL 中的 `@FILEDIR@` 占位符。
- 需要两个连接（锁、事务可见性）时用 `connections`，步骤里写 `"conn": "c2"`；可设 `"autocommit": false`。
- 依赖外部环境的语句（复制拓扑、组复制、CLONE、RESTART、SHUTDOWN、插件/组件安装、权限体系里的跨实例行为、文件权限）默认**只做文档整理**，标 `candidate` 并在 `unknown` 写明未测原因；能安全在隔离实例内跑的就跑。
- 破坏性语句（删库、删数据目录、清空表）只在隔离实例内做，且在 spec 的 `label` 里注明。

## 4. 输出文件 `work/<条目ID>.json` 的格式

```json
{
  "id": "13-BINARY",
  "name": "BINARY",
  "category": "数据类型",
  "target": "8.0.22",
  "batch": 1,
  "manual": [
    {"section": "13.3.3", "url": "https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html", "topic": "类型定义、长度上限、与 CHAR BINARY 的区别"}
  ],
  "syntax": "自己概括的完整语法骨架，列出全部可选项与书写顺序",
  "optional_items": [
    {"item": "M", "meaning": "字节长度", "range": "1..255，省略时为 1", "version": "8.0.22", "source": "13.3.3"}
  ],
  "branches": [
    {
      "form": "BINARY(M)",
      "subject": "t.b 列",
      "preconditions": ["InnoDB", "记录 sql_mode 与连接字符集"],
      "setup": ["CREATE TABLE t(b BINARY(4)) ENGINE=InnoDB"],
      "action": "INSERT INTO t VALUES (X'41')",
      "variations": [
        {"axis": "输入", "replace": "X'4100'", "kind": "单因素"},
        {"axis": "声明", "replace": "BINARY(1)", "kind": "单因素"},
        {"axis": "输入", "replace": "X'4142434445'", "kind": "超长候选"}
      ],
      "observe": ["紧随写入记录警告", "SELECT HEX(b), OCTET_LENGTH(b), b IS NULL FROM t"],
      "status": "candidate",
      "evidence": [],
      "unknown": ["非严格模式下的截断行为待测"]
    }
  ],
  "factors": [
    {"axis": "声明", "normal": ["省略", "1", "4"], "boundary": ["255"], "abnormal": ["0", "256"], "note": "M 为字节长度"}
  ],
  "combinable": ["可与 PRIMARY KEY、前缀索引、生成列组合"],
  "exclusive": ["与 VARBINARY 的长度语义不同，不可互换断言"],
  "version_limits": ["..."],
  "exclusions": [
    {"feature": "...", "introduced": "8.0.23", "source": "https://dev.mysql.com/doc/refman/8.0/en/....html", "note": "8.0.22 不支持"}
  ],
  "verification": {"status": "partial", "runs": ["work/evidence/A/binary-bounds.json"], "notes": "仅覆盖声明与写入边界"},
  "omissions": ["尚未展开：前缀索引分支、生成列分支"],
  "next": ["下一轮建议"],
  "notes_for_integrator": "需要补的页面、需要复核的条目等；没有写 -",
  "card": {
    "form": "BINARY[(M)]",
    "aliases": "-",
    "axes": "声明=省略|0|1|4|255|256；输入=NULL|空字节串|0x00|尾随空格|超长；语境=普通列|前缀索引|触发器|生成列",
    "variants": "BINARY(4) 写入 X'41' 与 X'4100'；同一输入改用 VARBINARY(4)；把声明改为 BINARY(1) 后写入 4 字节",
    "check": "记录行数、HEX、OCTET_LENGTH、警告与是否写入",
    "limits": "M 上限 255 字节；256 为候选负例；需区分严格模式"
  }
}
```

### 硬性要求

1. 必填键：`id name category target manual syntax optional_items branches factors combinable exclusive version_limits exclusions verification omissions next notes_for_integrator card`。
2. `branches` 至少 3 个：① 最小可用形式；② 至少两个单因素变化；③ 至少一个边界/非法/受限组合（可标注为负例候选）。每个分支都要写清“对象是谁、参数在哪里、什么可以换、换了观察什么”。
3. `factors` 至少 3 个维度，每个维度给出 normal / boundary / abnormal 候选；类型条目必须覆盖声明（长度/精度）、输入、读回三类；DDL 要分清创建后/变更后/删除后的对象状态；DML 要分清目标列、输入、命中行、实际变化、警告、最终行；事务与存储程序要写明会话与执行顺序。
4. `card` 用于回写 `source/*.tsv`，格式必须能通过构建：
   - `axes`：`维度=值|值|...；维度=值|值|...`（中文分号分隔，至少 2 个维度，每个维度至少 2 个值，值内不能为空）；
   - `variants`：至少 2 个具体变化方向，用中文分号 `；` 分隔，说明改动点；
   - `form/axes/variants/check/limits/aliases` 全部非空，**字段内不得有制表符或换行**；`aliases` 无别名时写 `-`，多个用 `|` 分隔；
   - 不要改 `section`（章节号）。若你认为章节号有误，写在 `notes_for_integrator`。
5. 手册依据、实测结果、候选变体、版本排除四类信息必须分开：手册进 `manual/syntax/optional_items/version_limits`，实测进 `evidence/verification`，候选进 `branches[].status=candidate`，排除进 `exclusions`。
6. 写 JSON 用 UTF-8、`ensure_ascii=False`、缩进 1；不要留 `TODO` 空壳分支。

## 5. 工作节奏

- **每批领取 5 至 10 个相邻条目**（按 `work/assign/<代号>.tsv` 的顺序），做完立即领下一批，直到分配表全部完成，不要只做首批就停下。
- **先保证广度**：每个条目先完成手册语法骨架、可选项、因子维度、候选值、3 个分支、最小示例和 `card`；全部条目都有基础建设后，再回头做深度补充（更多分支、实测、边界）。
- 每完成一批，在 `work/notes/<你的代号>.md` 追加一行：`批次 | 条目ID列表 | 已实测条目 | 未实测及原因 | 下一批`。
- 手册与实测冲突时不要私自改写手册结论：在 `verification.notes` 与 `unknown` 里同时写清“手册说 X，实测 Y（run/seq）”。

## 6. 交付报告（结束时返回给主模型，简短）

- 完成条目数 / 分配条目数；
- 已实测条目清单（带 run 文件）与未实测清单（带原因）；
- 发现并记录的版本排除项（8.0.22 不支持、但滚动手册里有）；
- 手册与实测分歧、需要主模型复核的条目；
- 你认为第一版还缺什么。

不要在报告里宣称“全部验证通过”。只写你真实做过的事。
