# M2R1 第 66 轮写入期间抽查

只对应[暂存摘要](interim.sha256)。桌面仍在执行，交接后须重新核对最终文件，不把此表当作验收。已运行审查方 M2/audit_refs.py 对照暂存分支的原等级与判据，65 项一致。以下为静态查阅历史与 next_check 的差异。

| 分支 | 当前问题与原始定位 | 阅读版应保留的边界 |
|---|---|---|
| DEALLOCATE-PREPARE B5 | 未显式释放时仍写 1243，和 ps-scope #8–10 相反 | 同会话未显式释放，调用后执行返回 42。prepared-supp #86–88 显式释放后才观察到 1243。两组均不新增绑定 |
| PREPARE B3 | 用 WHERE ? = ? 表示运算符位置错误 | ps-basic #24 为 WHERE a ? 1，符号在操作符位置才对应此 1064。两边均为值参数的表达式另列 |
| PREPARE B5 | 把触发器、诊断和提交的准备结果归给 ps-basic | #31–32、#41–42、#49–50 来自 prepared-supp。ps-basic #31 是成功执行，#32 为不存在语句 1243 |
| EXECUTE B4 | 写成 EXECUTE 返回 [[3]]，零行前缺少重置 | ps-basic #40–42 第 41 步无行集，随后 SELECT @out 才是 [[3]]。零行组另设 -99，不能沿用 3 |
| EXECUTE B8 | 直接 CALL p(?) 和原失败步骤混用 | prepared-supp #8–11 中第 9 步 USING ? 无引号，建 px 失败后是 CALL px() 得 1305 |
| SET-NAMES B1、4 | 把 #23 的第二项 latin1 放进 SET NAMES utf8mb4 后的预期 | set_show #8 前三项均 utf8mb4。#23 属于切换到 latin1 库后 SET CHARACTER SET utf8mb4 |
| SHOW-ERRORS B4 | 把 (1,1) 当成 SHOW ERRORS LIMIT 1,1 行集 | showerrors #25 为语法错误，第 26 步是 SELECT @@error_count, @@warning_count。只有一条错误时偏移一条应为空 |
| SHOW-CREATE-TABLE B4 | 建表仍用 INT PK | 使用 INT PRIMARY KEY，明确会话自增初态和插入值 |

若最终稿仍保留这些问题，按计划由审查方独立修订对应案例，不覆盖交付或证据。检查 Markdown、索引、分支表和历史引用一致性后才接入。
