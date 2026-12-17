# 子模型实施说明 · 目标 MySQL 8.0.22

按 output/dispatch.tsv 指定的 ID 派工。每个任务的状态是基础条目已整理，细分语法尚待核对。每个模型每批领取 5 至 10 个相邻条目。只读取当前卡、对应手册和有关系的证据，独立写 work/<条目 ID>.json，目录缺失时自行建立。不要多人同时编辑同一个 TSV。

## 从一张卡开始

在 sprint8022 目录运行以下任一命令。

```sh
python3 -B job.py W1-15.1-CREATE-TABLE
python3 -B job.py 13-BINARY
python3 -B job.py "INSERT"
```

1. 按 sources 打开 MySQL 官方手册。逐条对照该语句的语法分支，核对适用版本，注意 8.0 滚动手册包含更晚的小版本。别名、可选项、重复项、同义写法、互斥条件、依赖引擎、SQL mode 和影响结果的会话设置分别记录。用简短自述及原始链接，避免整页搬运。
2. 每个分支回答“对象是谁、参数在哪里、什么可以换、换了观察什么”。至少给出一个最小形式、两个单因素变化、一条边界或受限组合。变化可以是非法候选，显式写出分类。不要对所有维度做无条件笛卡尔积。
3. 类型覆盖声明、长度或精度、输入和读回。按适用性区分省略值、NULL、空串、空格、零字节、数字、字母、多字节、边界内外。DDL 分清创建、变更和删除后的对象状态，DML 分清目标列、输入、命中行、实际变化、警告和最终行。对事务与存储程序写明会话及执行顺序。
4. 关联已有实测只引用能证明当前命题的具体步骤。sample_seq 是序号，按 run_id 找 samples/<run_id>/steps.json，先读同次运行的前置 SQL。没有实测写 candidate，只有观察写 observed。语法成功不能证明结果正确。需要正式验证的候选另送项目原执行器，不准把样例直接导入正式结论。
5. 不自动执行语法骨架。复制、管理、组件、引擎专用、文件及变更实例状态的语句默认只分析文档。需要本地复测使用项目已有 8.0.22 隔离执行器，不接入现有业务实例。独立的补测写新运行，不改原记录。
6. 每批提交已核对的手册小节、版本排除、仍缺的语法、证据和下一批建议。集成人统一合并到 source 下相应领域，复核新增的任务 ID 与证据关联，构建并运行 tools/check.py。不要将格式测试成功当作行为验证。

## 单条扩展示例

此例只示范最小分支的填法。实际需要按以上要求逐个分支展开。不得凭示例推断返回结果。

```json
{
  "id": "13-BINARY",
  "target": "8.0.22",
  "source": "https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html",
  "branches": [
    {
      "form": "BINARY(M)",
      "subject": "t.b",
      "preconditions": ["InnoDB", "记录 sql_mode"],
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
      "unknown": ["非严格模式结果待测"]
    }
  ],
  "omissions": ["其他声明分支仍待展开"]
}
```

## 可直接复制的交接话

请在 sprint8022/ 按 WORKER.md 执行首周任务。唯一目标 MySQL 8.0.22，白盒映射和旧项目整改暂缓。以 output/dispatch.tsv 为派工表，先用 python3 -B job.py 加卡片 ID 读取已有条目。按团队分配的 ID 逐条查官方手册，补语法分支、可选项、别名、变化、适用条件与最小 SQL 对照。把官方依据、实测结果、候选变体和版本排除分开。每张卡只写自己的 work/<条目 ID>.json。每批 5 至 10 项，交付后直接领取下一批，报告未覆盖项。集中合并时先跑离线验收，不能改旧封存、索引和结论。第七天要交付可检索的手册、JSONL、实际覆盖表和未验证清单。
