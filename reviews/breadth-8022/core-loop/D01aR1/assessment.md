# D01aR1 返修复核

2026-12-26。原会话第 47 轮和[交接](../../../../breadth-work/handoff/d01ar1.md)标记一致。[12 个文件](delivery.sha256)已核对。7 个主题、86 分支、91 个本地链接通过结构检查。原 13 个问题位置定向检查无命中，冻结基线 1394/1394。以下只评文档与历史证据，未执行 SQL。

**结论**　[首轮五组返修](../D01a/assessment.md)通过定向复核。阅读版接入前需加下方使用限定。Q01 正在只读使用现有阅读索引，等其交接再合并，暂不计入正式发布数。不重复派 D01aR1。

| 主题 | 定向复核与证据范围 |
|---|---|
| CREATE TABLE | C4 保留单一 FULLTEXT 类型负例，移除了前缀干扰。B1 对应 B/create-table-columns 第 64 步只验 1050。 |
| ALTER TABLE | A1/A2 字符种子对应 VARCHAR，A5 保存并恢复会话参数。B1 的 5、9 步为成功和 1060，11、12 步绑定的是原实验最终行集和表定义，不能直接复制到精简 A1。 |
| CREATE INDEX | I1 类型修正，I2 独立库首次建索引后再重名，B1 的 83 步仅为 1061。B3 已定义 a。X1 规定三库独立各建一次。 |
| DROP INDEX | D1 对照 R3/ddl/drop-index-basic 的第 5–11 步，索引计数 1 到 0，表仍有两行，另验 1091、1146。D3 的字符种子写入 VARCHAR。 |
| CHECK | K2 用 TABLE_CONSTRAINTS 限定表并按集合核对。R1 的 17–24 步含自动命名、3813 和 3819。按名称和规范化表达式对比，原始输出带标识符反引号。 |
| AUTO_INCREMENT | N4 对应 R2/readback/auto-increment 第 10、15、18、20 步，分别为 2 与 4、1 与 3、(3,2)、0。N5 的 B/auto-increment 第 64–66 步和 B2/core-ddl 第 115–117 步均带 KEY(b)，末行都是 (2,3)。无此索引的路径属候选。B6 保留 observed。 |
| GENERATED COLUMN | G4 已准备父行及 tg 两行，未提前创建失败对象，先核残留。B1 的 4、6、14 步分别核列属性、初始计算值、更新后 (10,2,12)。 |

**合并时需加的限定**　[I3](../../../../breadth-work/d01ar1/topics/15.1-CREATE-INDEX.md) 示例 t2 缺少 [R1 第 18 步](../../../../sprint8022/work/evidence/R1/E-ddl/repl-core-ddl.json) 指定的 ENGINE=InnoDB ROW_FORMAT=DYNAMIC。采用 B8 的 next_check 条件，固定 utf8mb4 并核页大小、SQL 模式与有效键长上限，不把 768/769 结论推广到其他配置。B8 只绑定第 23 步成功码，第 24 步 1071 需分列。N4 首次写入前显式固定增量和偏移均为 1 并保存原值。N5 无 KEY(b) 分支如建表成功还须补插入与回读，未验证前不预设结果。

复查命令在项目根执行。若交付摘要改变则重新审查。

```sh
python3 -B reviews/breadth-8022/core-loop/check.py D01aR1
python3 -B reviews/breadth-8022/core-loop/D01a/regression.py D01aR1
shasum -a 256 -c reviews/breadth-8022/core-loop/D01aR1/delivery.sha256
python3 -B reviews/phase2-8022/check_frozen.py
```

## 2026-12-26 接入结论

上述待合并条件已落实，文档范围验收通过，计入核心 7/79。原稿保留，[阅读版](../../../../docs/sql-8022/README.md)和 [index.jsonl](../../../../docs/sql-8022/index.jsonl) 的 core_review 同步列出限定、各主题缺口和 4 个引用路径。指引以阅读版 conditions 为准。86 个原分支有 69 个 behavior，其中 28 个仅绑定成功码，14 个含错误码无行集，27 个绑定行集。15 个 observed、2 个 candidate 保持原状。完整语句目录的顶层状态继续沿用旧范围。
[联合回归](../Q01/verification.log)覆盖两次生成、7 组限定和 28 个路径，冻结 1394/1394。回退见 [Q01 说明](../Q01/assessment.md)。
