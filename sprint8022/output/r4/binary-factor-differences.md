# BINARY / VARBINARY 原 8 个 behavior 因子：分支级假设 vs 事实级裁决（R4）

机器可读版本：[binary-factor-differences.tsv](binary-factor-differences.tsv)。对象为旧 R3 表中的 B01、B03、B08、B09、V01、V07、V08、V09。

口径：旧表把分支级 `status=verified` 与 `claim_review=behavior` 当整行事实判据；本表按“同对象/同条件/同读回的显式 expect_errno/expect_rows 判据”重新裁决，并用 R4 新运行补齐原先缺少显式预期的计数与元数据/排序/去重等断言。

## 汇总

| factor_id | 旧分支 | 旧 status / claim_review | 旧判据交集 | 事实级行 | 事实级 citation | criteria_refs |
|---|---|---|---|---|---|---|
| B01 | 13-BINARY#B1 | behavior | behavior | 无（0；B1 criteria R1#8-11 与 B01 引用步骤零交集） | B01 | B01=behavior | work/evidence/R4/binary/binary-facts.json#5 |
| B03 | 13-BINARY#B1 | behavior | behavior | work/evidence/R1/A/binary-varbinary-formal.json#8;work/evidence/R1/A/binary-varbinary-formal.json#11 | B03a;B03b | B03a=behavior;B03b=behavior | work/evidence/R1/A/binary-varbinary-formal.json#11;work/evidence/R4/binary/binary-facts.json#8;work/evidence/R1/A/binary-varbinary-formal.json#8;work/evidence/R1/A/binary-varbinary-formal.json#10;work/evidence/R4/binary/binary-facts.json#11 |
| B08 | 13-BINARY#B1 | behavior | behavior | work/evidence/R1/A/binary-varbinary-formal.json#8;work/evidence/R1/A/binary-varbinary-formal.json#9 | B08 | B08=behavior | work/evidence/R1/A/binary-varbinary-formal.json#8;work/evidence/R1/A/binary-varbinary-formal.json#9;work/evidence/R4/binary/binary-facts.json#9 |
| B09 | 13-BINARY#B1 | behavior | behavior | work/evidence/R1/A/binary-varbinary-formal.json#10 | B09a;B09b | B09a=behavior;B09b=behavior | work/evidence/R1/A/binary-varbinary-formal.json#8;work/evidence/R1/A/binary-varbinary-formal.json#10;work/evidence/R4/binary/binary-facts.json#10;work/evidence/R4/binary/binary-facts.json#11 |
| V01 | 13-VARBINARY#B1 | behavior | behavior | work/evidence/R1/A/binary-varbinary-formal.json#12;work/evidence/R1/A/binary-varbinary-formal.json#15 | V01a;V01b;V01c | V01a=behavior;V01b=behavior;V01c=behavior | work/evidence/R1/A/binary-varbinary-formal.json#15;work/evidence/R4/binary/varbinary-facts.json#6;work/evidence/R1/A/binary-varbinary-formal.json#12;work/evidence/R1/A/binary-varbinary-formal.json#14;work/evidence/R4/binary/varbinary-facts.json#7 |
| V07 | 13-VARBINARY#B1 | behavior | behavior | work/evidence/R1/A/binary-varbinary-formal.json#12;work/evidence/R1/A/binary-varbinary-formal.json#13;work/evidence/R1/A/binary-varbinary-formal.json#14 | V07a;V07b | V07a=behavior;V07b=behavior | work/evidence/R1/A/binary-varbinary-formal.json#12;work/evidence/R1/A/binary-varbinary-formal.json#13;work/evidence/R4/binary/varbinary-facts.json#8;work/evidence/R4/binary/varbinary-facts.json#9;work/evidence/R1/A/binary-varbinary-formal.json#14;work/evidence/R4/binary/varbinary-facts.json#10 |
| V08 | 13-VARBINARY#B4 | behavior | behavior | work/evidence/R2/types/varbinary-unique.json#5（对象为 vu VARBINARY(3)） | V08a;V08b | V08a=behavior;V08b=behavior | work/evidence/R4/binary/varbinary-facts.json#11;work/evidence/R4/binary/varbinary-facts.json#12 |
| V09 | 13-VARBINARY#B4 | behavior | behavior | work/evidence/R2/types/varbinary-unique.json#5;work/evidence/R2/types/varbinary-unique.json#6 | V09a;V09b | V09a=behavior;V09b=behavior | work/evidence/R2/types/varbinary-unique.json#5;work/evidence/R2/types/varbinary-unique.json#6 |

## 逐因子

### B01 长度声明：BINARY 省略 M → binary(1)

- **旧分支级假设**：分支 13-BINARY#B1 citation=behavior；旧表把 B01 整行记为 behavior，但 B01 引用的 A/binary#4,5,10 不在 B1 claim_review.target_facts/criteria_steps 中。
- **旧行证据**：work/evidence/A/binary.json#4,5,10
- **旧判据交集**：无（0；B1 criteria R1#8-11 与 B01 引用步骤零交集）
- **事实级裁决**：B01=behavior（行：B01）
- **criteria_refs**：work/evidence/R4/binary/binary-facts.json#5
- **observation_refs**：work/evidence/A/binary.json#4;work/evidence/A/binary.json#5;work/evidence/A/binary.json#10
- **差异说明**：旧表直接继承 B1 的 behavior，规范上应只是 observed（零交集）。R4 新运行第 5 步对同一 b0 metadata 查询给出显式 expect_rows，因此事实级裁决可维持 behavior，但唯一判据改为 R4#5，不再把 B1 分支级 citation 当作事实判据；branch B1 本身仍为 behavior。
- **R4 新增判据步骤**：work/evidence/R4/binary/binary-facts.json#5

### B03 长度声明与补齐：BINARY(4)；空格、尾随零、NULL 读回

- **旧分支级假设**：分支 13-BINARY#B1 citation=behavior；旧表把补齐读回、NULL 保留、COUNT(*)/COUNT(a)/SUM 全部合并成一行 behavior。B1 判据仅在 R1#8/#11 与引用有交集，计数 A#13 不是判据。
- **旧行证据**：work/evidence/A/binary.json#6,10,11,12,13;work/evidence/R1/A/binary-varbinary-formal.json#8,11
- **旧判据交集**：work/evidence/R1/A/binary-varbinary-formal.json#8;work/evidence/R1/A/binary-varbinary-formal.json#11
- **事实级裁决**：B03a=behavior;B03b=behavior（行：B03a;B03b）
- **criteria_refs**：work/evidence/R1/A/binary-varbinary-formal.json#11;work/evidence/R4/binary/binary-facts.json#8;work/evidence/R1/A/binary-varbinary-formal.json#8;work/evidence/R1/A/binary-varbinary-formal.json#10;work/evidence/R4/binary/binary-facts.json#11
- **observation_refs**：work/evidence/A/binary.json#6;work/evidence/A/binary.json#11;work/evidence/A/binary.json#12;work/evidence/A/binary.json#13
- **差异说明**：拆为 B03a（非 NULL 补齐 HEX/长度读回，判据 R1#11、R4#8）与 B03b（NULL 保留与 SUM(a IS NULL)=1，判据 R1#8/#10、R4#8/#11）；COUNT(*)/COUNT(a) 口径在 B09b。旧行把 NULL 读回和计数混在补齐事实中，也没有显式计数判据；现在不再用整行 behavior 覆盖所有断言。
- **R4 新增判据步骤**：work/evidence/R4/binary/binary-facts.json#8;work/evidence/R4/binary/binary-facts.json#11

### B08 比较：BINARY(4) 的 HEX=61000000 对 3 字节/4 字节字面量

- **旧分支级假设**：分支 13-BINARY#B1 citation=behavior；旧表把 3/4 字节字面量比较与 NULL 行比较合并为一行，以 R1#8/#9 为行为交集。
- **旧行证据**：work/evidence/R1/A/binary-varbinary-formal.json#8,9;work/evidence/A/binary.json#12
- **旧判据交集**：work/evidence/R1/A/binary-varbinary-formal.json#8;work/evidence/R1/A/binary-varbinary-formal.json#9
- **事实级裁决**：B08=behavior（行：B08）
- **criteria_refs**：work/evidence/R1/A/binary-varbinary-formal.json#8;work/evidence/R1/A/binary-varbinary-formal.json#9;work/evidence/R4/binary/binary-facts.json#9
- **observation_refs**：work/evidence/A/binary.json#11;work/evidence/A/binary.json#12
- **差异说明**：B08 现在只保留 HEX=61000000 对 'a\0\0'=0、'a\0\0\0'/X'61000000'=1、'a'=0 的比较，判据 R1#8/#9 与 R4#9；NULL 行比较拆到 B09a（R1#8/#10、R4#10）。旧 proves 把 3 字节写成 1 的勘误保留，A#12 仅观察。
- **R4 新增判据步骤**：work/evidence/R4/binary/binary-facts.json#9

### B09 NULL：BINARY(4) 的 NULL 行、比较与计数

- **旧分支级假设**：分支 13-BINARY#B1 citation=behavior；旧表把 NULL 行、比较为 SQL NULL 与 COUNT(*)=5/COUNT(a)=4 合在一行，只有 R1#10 与判据交集；计数 A#13 无显式预期。
- **旧行证据**：work/evidence/R1/A/binary-varbinary-formal.json#10;work/evidence/A/binary.json#12,13
- **旧判据交集**：work/evidence/R1/A/binary-varbinary-formal.json#10
- **事实级裁决**：B09a=behavior;B09b=behavior（行：B09a;B09b）
- **criteria_refs**：work/evidence/R1/A/binary-varbinary-formal.json#8;work/evidence/R1/A/binary-varbinary-formal.json#10;work/evidence/R4/binary/binary-facts.json#10;work/evidence/R4/binary/binary-facts.json#11
- **observation_refs**：work/evidence/A/binary.json#12;work/evidence/A/binary.json#13
- **差异说明**：拆为 B09a（NULL 行比较为 SQL NULL，判据 R1#8/#10、R4#10）与 B09b（NULL 计数口径 COUNT(*)=5、COUNT(a)=4，判据 R4#11）；SUM(a IS NULL)=1 拆在 B03b。比较语义和计数语义不再互相借用分支级 behavior。
- **R4 新增判据步骤**：work/evidence/R4/binary/binary-facts.json#10;work/evidence/R4/binary/binary-facts.json#11

### V01 长度声明与不补齐：VARBINARY(4)；空串、空格、尾随零与 NULL 读回

- **旧分支级假设**：分支 13-VARBINARY#B1 citation=behavior；旧表把不补齐读回、空串/NULL 与 COUNT(*) 等计数合在一行，判据交集为 R1#12/#15；A/varbinary#11 计数只是观察。
- **旧行证据**：work/evidence/A/varbinary.json#4,8,9,10,11;work/evidence/R1/A/binary-varbinary-formal.json#12,15
- **旧判据交集**：work/evidence/R1/A/binary-varbinary-formal.json#12;work/evidence/R1/A/binary-varbinary-formal.json#15
- **事实级裁决**：V01a=behavior;V01b=behavior;V01c=behavior（行：V01a;V01b;V01c）
- **criteria_refs**：work/evidence/R1/A/binary-varbinary-formal.json#15;work/evidence/R4/binary/varbinary-facts.json#6;work/evidence/R1/A/binary-varbinary-formal.json#12;work/evidence/R1/A/binary-varbinary-formal.json#14;work/evidence/R4/binary/varbinary-facts.json#7
- **observation_refs**：work/evidence/A/varbinary.json#4;work/evidence/A/varbinary.json#8;work/evidence/A/varbinary.json#9;work/evidence/A/varbinary.json#10;work/evidence/A/varbinary.json#11
- **差异说明**：拆为 V01a（非 NULL 不补齐 HEX/长度读回，判据 R1#15、R4#6）、V01b（NULL 保留，判据 R1#12/#14、R4#6）、V01c（COUNT(*)=6、COUNT(a)=5、SUM(a IS NULL)=1、SUM(a=X'')=1，判据 R4#7）。旧行为判据不含计数，旧表把 A#11 观察与分支 behavior 混在一起。
- **R4 新增判据步骤**：work/evidence/R4/binary/varbinary-facts.json#6;work/evidence/R4/binary/varbinary-facts.json#7

### V07 比较：VARBINARY(4) 的 2/3/4 字节字面量与 NULL

- **旧分支级假设**：分支 13-VARBINARY#B1 citation=behavior；旧表把 2/3/4 字节字面量比较与 NULL 行比较合为一行，判据交集为 R1#12/#13/#14。
- **旧行证据**：work/evidence/R1/A/binary-varbinary-formal.json#12,13,14;work/evidence/A/varbinary.json#10
- **旧判据交集**：work/evidence/R1/A/binary-varbinary-formal.json#12;work/evidence/R1/A/binary-varbinary-formal.json#13;work/evidence/R1/A/binary-varbinary-formal.json#14
- **事实级裁决**：V07a=behavior;V07b=behavior（行：V07a;V07b）
- **criteria_refs**：work/evidence/R1/A/binary-varbinary-formal.json#12;work/evidence/R1/A/binary-varbinary-formal.json#13;work/evidence/R4/binary/varbinary-facts.json#8;work/evidence/R4/binary/varbinary-facts.json#9;work/evidence/R1/A/binary-varbinary-formal.json#14;work/evidence/R4/binary/varbinary-facts.json#10
- **observation_refs**：work/evidence/A/varbinary.json#10;work/evidence/A/varbinary.json#20
- **差异说明**：拆为 V07a（非 NULL 比较：6100 匹配 'a\0'=1 而不匹配 'a'/'a\0\0'/'a\0\0\0'=0、X'6100'=1；6120 匹配 'a '=1；判据 R1#12/#13、R4#8/#9）与 V07b（NULL 比较为 SQL NULL，判据 R1#12/#14、R4#10）。A#10/#20 仅观察。
- **R4 新增判据步骤**：work/evidence/R4/binary/varbinary-facts.json#8;work/evidence/R4/binary/varbinary-facts.json#9;work/evidence/R4/binary/varbinary-facts.json#10

### V08 排序与去重：VARBINARY(4)

- **旧分支级假设**：分支 13-VARBINARY#B4 citation=behavior；旧表写的是 v4(VARBINARY(4)) 的排序/去重，却用 vu(VARBINARY(3)) 的 R2#5 作为唯一交集判据，属于对象不一致的继承。
- **旧行证据**：work/evidence/A/varbinary.json#20,21,22;work/evidence/R2/types/varbinary-unique.json#5
- **旧判据交集**：work/evidence/R2/types/varbinary-unique.json#5（对象为 vu VARBINARY(3)）
- **事实级裁决**：V08a=behavior;V08b=behavior（行：V08a;V08b）
- **criteria_refs**：work/evidence/R4/binary/varbinary-facts.json#11;work/evidence/R4/binary/varbinary-facts.json#12
- **observation_refs**：work/evidence/A/varbinary.json#21;work/evidence/A/varbinary.json#22
- **差异说明**：旧判据 R2-vu#5 不能继承：它只断言 VARBINARY(3) 唯一索引读回，不是 VARBINARY(4) 的排序/去重。现拆为 V08a（v4 ORDER BY，判据 R4#11）与 V08b（v4 COUNT(DISTINCT a)=5，判据 R4#12）；A#21/#22 仅观察，且 A 运行含非严格截断产生的重复 41424344。
- **R4 新增判据步骤**：work/evidence/R4/binary/varbinary-facts.json#11;work/evidence/R4/binary/varbinary-facts.json#12

### V09 唯一索引：VARBINARY(3) 的 'a'、'a\0'、'a '

- **旧分支级假设**：分支 13-VARBINARY#B4 citation=behavior；旧表把接受三行/读回与重复 'a' 报 1062 合为一行，判据交集为 R2#5/#6。
- **旧行证据**：work/evidence/R2/types/varbinary-unique.json#4,5,6;work/evidence/A/varbinary.json#23,24,25,26,27
- **旧判据交集**：work/evidence/R2/types/varbinary-unique.json#5;work/evidence/R2/types/varbinary-unique.json#6
- **事实级裁决**：V09a=behavior;V09b=behavior（行：V09a;V09b）
- **criteria_refs**：work/evidence/R2/types/varbinary-unique.json#5;work/evidence/R2/types/varbinary-unique.json#6
- **observation_refs**：work/evidence/R2/types/varbinary-unique.json#4;work/evidence/A/varbinary.json#23;work/evidence/A/varbinary.json#24;work/evidence/A/varbinary.json#25;work/evidence/A/varbinary.json#26;work/evidence/A/varbinary.json#27
- **差异说明**：拆为 V09a（接受 'a'/'a\0'/'a ' 并读回 HEX 61/6100/6120、长度 1/2/2，判据 R2#5）与 V09b（再写 'a' 报 1062，判据 R2#6）；R2#4 与 A#23-27 仅观察/前置。对象是 vu(VARBINARY(3))，与 V08 的 v4(VARBINARY(4)) 严格区分。
- **R4 新增判据步骤**：无

## 结论

- 8 个原 behavior 因子均按事实拆开；所有 `fact_citation=behavior` 的事实都有同对象的显式 expect_rows/expect_errno 判据。
- B01：旧零交集，现由 R4#5 显式 metadata 判据支撑；不再直接继承 B1。
- B09：NULL 比较（B09a）与 NULL 计数口径（B09b）分开；B03 的 SUM(a IS NULL)=1 留在 B03b。
- V08：不再继承 R2-vu#5（vu VARBINARY(3)）；改用 R4 对 v4(VARBINARY(4)) 的 #11/#12 显式判据。
- V01：读回（V01a/V01b）与计数（V01c）分开；B03/B09/V01 的计数不再借分支级 behavior。
- 未批量改级；69 个 pending 边界未动；旧证据、旧分支、source/index/lookup/tools/reviews 均未修改。
