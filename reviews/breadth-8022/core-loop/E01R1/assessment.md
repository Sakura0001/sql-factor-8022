# E01R1 · MySQL 8.0.22 存储例程与 CALL

第 68 轮 2922 步，04:17 [交接](../../../../breadth-work/handoff/e01r1.md)。[原件摘要](delivery.sha256)与[结构检查](check.log)已留存。原稿不直接接入。文档验收范围仅为[独立修订版](../../../../docs/sql-8022/core/e01r1/README.md)。无新数据库运行，未执行交付物，未改变证据等级。

[前轮八组问题](../E01/assessment.md)中的 28 项错误和 51 项行集已补，但 26 个 behavior 分支仍在 next_check 中复制历史清单，CREATE PROCEDURE B1 还暴露本地定义者。独立修订版保留原 ID、citation、criteria_steps，取 18 个运行的完整相对路径、conn 和 seq。414 条关联中 311 条只定位，103 条判据中 51 条含行集、28 条纯错误、24 条仅成功。R2/ddl/create-procedure #4、5 各省略一个含定义者的字段，未在文档复写账号。原证据未变。

## 逐主题复核

- CREATE PROCEDURE 分开 B 与 R2/ddl 同名文件，#6 的 1、#7 的 1304、B #46 的 1064 各自定位。新增固定 @io=7、输入 5、输出 10 和 12 以及 latin1 比较对照。
- ALTER PROCEDURE 分开 C2 空特征、重复特征观察和 R4 #12–14 的 multi 及输出 9。新失败对照的旧注释为 old。
- DROP PROCEDURE 仅单对象。R4 #11、21、22、24 为 1305，成功不证明 Note。新双连接 DML 哨兵与 C 仅核对象是否恢复的范围分开。
- CREATE FUNCTION 对照 B #36 返回结果集 1415，#37–39 与 #34 只作观察。R2/readback #6、7 核 100 与 1264，#9、11 核 2 与 7。
- ALTER FUNCTION 的 C #19 仅绑定 1305。C #18 空特征、C2 #51–53 的 1064、1064、1 不提升等级。
- DROP FUNCTION 区分 C #35–38 依赖视图与 R4 #16–22 名称解析。自动权限和可加载函数两个候选仅留边界，无操作。
- CALL 分开 r2-call #10 的成功与 #11 的 42、11，#13 的成功与 #14 的三行。call-errors #16 只认 1644。r1-call #19 只认首结果集，#20、24 只认成功。其余读回单列。ROW_COUNT 紧跟 CALL，保留候选。另列跨批事务、诊断、参数和预处理释放。

## 验收与回退

[离线回归](regression.py)比对目录、原始步骤、47 个独立对照、两个仅留前提的分支、脱敏、链接和索引。[复跑日志](verification.log)与[安装摘要](installed.sha256)记录结果。新增对照全部待实机验证。累计 86/221 个语句主题、694/1381 个分支，核心分母仍为 79。

回退前核对安装摘要并确认无后续批次。恢复 [build.py](before/build.py) 到 docs/sql-8022 后离线重建，将本批独立模块 extension_review.py、routine_cases.py 和 core/e01r1 移出阅读目录，按 [原摘要](before.sha256) 核对。保留原交付及审查记录。
