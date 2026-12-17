# MySQL 8.0.22 函数名速查

2026-12-17 · MySQL Community Server 8.0.22 · 独立快照，R6 不变。

生成测试范围时先读 [names.txt](names.txt) 或 [builtins.jsonl](builtins.jsonl)。386 个名称按大小写归一后去重，保留 SUBSTRING、SUBSTR、MID 等独立拼写。COUNT(DISTINCT ...) 随 COUNT 计一次。JSON_TABLE、MATCH、VALUES、窗口函数等需要专用上下文。按官方章节为每个名称选择一个主分类。可直接把下段交给模型。

> 目标 MySQL 8.0.22。读取 builtins.jsonl，按本次需求筛选函数，保留名称和别名，输出选中及排除理由。以 manual_url 查签名和参数约束，以 prepare_input_sql 确认语法上下文。每个名称仅证实一个写法通过 PREPARE。不得从预编译成功推定运行成功、返回值或任意签名可用。先设计判据，再在核准的本地隔离实例验证。涉及文件、锁、等待、复制或管理状态的调用单独评估，不批量执行模板。

## 文件与边界

- [builtins.tsv](builtins.tsv) 与 JSONL 同内容。名称来自[官方 8.0 内置函数和运算符表](https://dev.mysql.com/doc/refman/8.0/en/built-in-function-reference.html)，对照 [8.0.22 的原生注册表](https://github.com/mysql/mysql-server/blob/ee4455a33b10f1b1886044322e4893f587b319ed/sql/item_create.cc)和[词法表](https://github.com/mysql/mysql-server/blob/ee4455a33b10f1b1886044322e4893f587b319ed/sql/lex.h)。手册持续更新，版本依据为本地实测，词法链接只定位拼写。
- [syntax-aliases.tsv](syntax-aliases.tsv) 收录 9 个额外词法拼写。与对应词的行为等价性未测。
- [loadable.tsv](loadable.tsv) 收录这两个新实例都已加载的 5 个名称。其他环境可查 [performance_schema.user_defined_functions](https://dev.mysql.com/doc/refman/8.0/en/performance-schema-user-defined-functions-table.html)。业务库的存储函数、其他插件、企业版扩展需按目标环境另取。[SHOW FUNCTION STATUS](https://dev.mysql.com/doc/refman/8.0/en/show-function-status.html) 仅查存储函数。
- [unresolved.tsv](unresolved.tsv) 收录官方 8.0 目录中该环境返回 1305 的 20 个名称。可能涉及版本和插件差异，未逐项裁定原因。不可据此判为所有配置均不支持。
- [internal-and-debug.tsv](internal-and-debug.tsv) 列出 60 个内部或调试注册名，未调用。[operators.jsonl](operators.jsonl) 单列手册中 47 行运算符和相关语法，未逐条探测。两者均不进入主表。
- [summary.json](summary.json) 给出分类、来源摘要及运行编号。两次新建隔离实例在默认 SQL 模式和 utf8mb4 连接下各进行 421 个预编译检查，包含 1 个不存在的名称作为负对照。版本和二进制摘要相同，server_uuid 不同，逐条结果和警告一致。见 [A](evidence/run-a.json) 和 [B](evidence/run-b.json) 的 checks 下同名键。原始调用有警告时保留明细。
- 只做 [PREPARE 和释放](https://dev.mysql.com/doc/refman/8.0/en/prepare.html)。多数输入使用 NULL 以检查解析，未 EXECUTE 所列语句。验证脚本创建一张空表作为上下文，只读环境元数据，退出时清理临时实例。当前快照没有声称覆盖每个参数组合或当前业务实例。

## 在原项目根复查

以下命令需要原项目的 lab.mysql8022、PyMySQL 及已核准的本机 8.0.22 发行版。仅使用一次性私有套接字，输出落到新建的临时目录。核对 checks，并检查版本与构建摘要。停止可按 Ctrl+C。删除本独立导出目录及其同名 ZIP 即可撤回导出。

```sh
D=exports/mysql-8.0.22-functions/evidence
OUT=$(mktemp -d)
PYTHONPATH="$PWD" python3 -B "$D/probe.py" "$D/checks.json" "$OUT/recheck.json"
python3 -B - "$D/run-a.json" "$OUT/recheck.json" <<'PY'
import json,sys
a,b = [json.load(open(p)) for p in sys.argv[1:]]
assert all(a[k]==b[k] for k in ('version','mysqld_sha256','checks','loadable'))
print('OK',len(a['checks']))
PY
```
