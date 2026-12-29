# 专项脚本约定

每个模块提供 cases()，返回用例字典列表。每个脚本仅提供合成 SQL 和测试设计，不连接数据库。每条用例由以下字段组成。

- id 如 A01，title 中文，ddl 为源目录中的路径 ID（如 K01），u 为关联场景列表如 ['U06','U10']，priority 为 P0、P1 或 P2。
- phase 为 SCAN、APPLY、PUBLISH、WAIT、POST 或 CONTROL。CONTROL 只用于非并发对照。
- init 为初始化 SQL 字符串列表，空列表表示直接用所引用路径的完整初始化。alter 为空字符串时沿用对应路径默认 DDL，否则使用提供的语句。
- steps 为带顺序的二元组列表，角色为 B 或 C 时第二项是单条 SQL，角色为 # 时第二项为人工操作说明或判据。会话 A 发起 DDL，B、C 是独立写入或观察会话。默认主流程已在步骤前用 A 异步启动 DDL 并确认指定阶段，所有步骤后释放暂停点并等待 A 终态。不同调度务必用 # 明确说明。事务控制单独列为一步。
- checks 为终态只读 SQL 字符串列表，expect 为具体中文判据，含预期行和冲突处理分支。只用无库名前缀的表 t 及专用库内辅助表。不得提供真实地址、凭据、日志或内网信息。

示例结构如下。

```python
dict(id='A01', title='临时冲突', ddl='K01', u=['U06'], priority='P0', phase='SCAN',
     init=[], alter='', steps=[('B','START TRANSACTION'),('B','ROLLBACK')],
     checks=['SELECT id FROM t ORDER BY id'], expect='按主键返回 1 和 2。')
```
