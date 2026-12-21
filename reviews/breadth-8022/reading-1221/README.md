# MySQL 8.0.22 阅读版修订

2026-12-21 上海时间。只改[阅读版](../../../docs/sql-8022/README.md)及审阅材料。基线见[核心审查](../core-20261221/README.md)，[新版 W02F 核对](../W02F/recheck-2059.md)。未运行数据库，未改 W00、原始证据与 DeepSeek 交付。核心分批验收独立记在[当前调度](../core-loop/STATUS.md)，本次不增加其通过数。

## 检索和证据

- 索引保留原路径、category 和 ID。按 module 可检索 DDL 47、DML 写入 17、DQL 读取 25。89 篇均显示风险、权限前提和缺口。风险按典型示例评估，具体角色组合仍待核对。W02F 仅沿用来源风险和自报阻塞数。
- 221 项中 9 项只在 checked_scope 所列范围内做过文档抽查，212 项仍为初稿。按 checked_sections 回查手册。索引与页面的 branch_notes 限定 3 个样本判据的可用范围。其他分支沿用原等级，仍需逐项对照 criteria_steps。
- 原目录中 range 含“实测”的选项 209 条，全字段计 210 条，包含否定句。76 个相关主题没有 behavior 分支。因选项没有独立证据绑定，统一降为 W00 记录（未重跑），保留“未实测”。后置类别的页面只调整公共选项标注，示例保持不变。
- 修正非 NDB 单表分区总数 8192（含子分区）、服务器 4096 与 InnoDB 1017 列的层次。保留列注释 1024 边界。依据[分区限制](https://dev.mysql.com/doc/refman/8.0/en/partitioning-limitations.html)和[列数限制](https://dev.mysql.com/doc/refman/8.0/en/column-count-limit.html)。超大对象只列静态候选。
- 单、多表 UPDATE 的表引用将 PARTITION 放在别名前。核对 [R1](../../../sprint8022/work/evidence/R1/E-dml/r1-update-multi.json) 43、45、47 步与 [E2](../../../sprint8022/work/evidence/E2/update-delete-extra.json) 74 步。后者只有观察。另区分[默认帧](https://dev.mysql.com/doc/refman/8.0/en/window-functions-frames.html)有无窗口内排序、[标量 NOT IN](https://dev.mysql.com/doc/refman/8.0/en/all-subqueries.html)的真值与过滤行。
- [CREATE INDEX](../../../sprint8022/work/evidence/B/create-index.json) 第 83 步只断言重名 1061，[窗口](../../../sprint8022/work/evidence/R1/B-query/window-unknown-name.json) 第 6 步只断言未知窗口 3579，[冲突更新](../../../sprint8022/work/evidence/R1/E-dml/r1-insert-odku.json) 第 18 步只断言成功码。后续核元数据、结果行、影响行数。核心页面的受限分支仅保留入口，不作普通回归样例。
- 文档级核对[外键](https://dev.mysql.com/doc/refman/8.0/en/create-table-foreign-keys.html)、[视图](https://dev.mysql.com/doc/refman/8.0/en/create-view.html)、[写入](https://dev.mysql.com/doc/refman/8.0/en/insert.html)与[锁定读](https://dev.mysql.com/doc/refman/8.0/en/innodb-locking-reads.html)的权限前提。其他权限提示只作检查清单，未验授权组合。

## 复查与回退

从项目根执行。两次重建一致，221 个 ID、89 个核心页面、164 个核心相对链接、115 个固定示例通过检查。修订后清单 235 项，W02F 清单 118 项。后续接入新批次时应另存清单并更新抽查断言。

```sh
python3 -B docs/sql-8022/build.py
python3 -B reviews/breadth-8022/reading-1221/check.py
shasum -a 256 -c reviews/breadth-8022/reading-1221/after.sha256
shasum -a 256 -c reviews/breadth-8022/W02F/source-2059.sha256
```

回退预览可执行 `python3 -B reviews/breadth-8022/reading-1221/restore_preview.py`。只在新临时目录重建旧版，程序先按旧脚本生成，再还原已固定的 115 个示例。本次已核对 before.sha256 全部 233 项一致。如需回退只取输出目录的 docs/sql-8022，勿复制临时目录中的引用链接或覆盖后续批次。
