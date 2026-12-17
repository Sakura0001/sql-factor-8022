# R3 勘误：13-TINYINT#B3 的实际分级

- 实际数据：`work/13-TINYINT.json` 分支 3 的 `citation=behavior`、`status=verified`；`output/branches.jsonl`、`claim-review.tsv` 与 lookup 查询一致。
- R2 交接第三节与桌面回复曾把它写成 pending，该描述错误。R2 的旧交接文件保持原样不改；本文件为 R3 正式勘误。R2 包 `mysql-8022-sprint8022-r2.zip` 保留不改。
- 判据来源：`work/evidence/R2/types/tinyint.json`，run_id `probe-20261216T043951Z-6408c1`，第 10–15 步：
  - #10 `expect_rows=[["tinyint(3) unsigned zerofill"]]`：COLUMN_TYPE；
  - #11 `expect_errno=0`：写入 5、127；
  - #12 `expect_rows=[[5,"005",3],[127,"127",3]]`：CAST(a AS CHAR) 补零、LENGTH；
  - #13 `expect_errno=1264`：写 -1 被拒；
  - #14 `expect_rows=[[5,"5","005"]]`：a+0 不补零、CONCAT(a,'') 保留补零；
  - #15 `expect_rows=[[5],[127]]`：UNION 去重后的源值，再经派生/类型转换读回为不补零（参见独立复测 recheck.json）。
- 数值与字符串展示要分开：直接读驱动整数 5 无法观察补零；应使用 `CAST(a AS CHAR)`、`CAST(a+0 AS CHAR)`、`CONCAT(a,'')` 及经 UNION 派生后的再转换来区分。写 -1 返回 1264；5 与 127 写入成功。
- 验证命令：`python3 -B lookup.py --branch 13-TINYINT#B3 --proof --citation behavior --step-limit 100`。
