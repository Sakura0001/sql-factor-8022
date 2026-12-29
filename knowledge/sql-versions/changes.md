# 8.0.45 相对 8.0.22 的 SQL 测试因子

新增按两个端点比较。多行可对应同一能力。负例只证明拒绝阶段，单端检查已写明范围。
按用例 ID 在 [逐步 SQL](cases.jsonl) 读取两个版本各自的判据。另见 [原选项映射](options.tsv)、[函数清单](functions.tsv) 和 [环境库存差异](inventory.tsv)。

## 按因子选取值

每行对应 [因子表](factors.jsonl) 的一个 ID。可执行取值用 case_id 关联下方用例。

| 标注 | 模块 | 因子 ID | 因子 | 取值数 | 测试范围 | 证据 |
|---|---|---|---|---:|---|---|
| 8.0.45 新增 | DDL | `fac.8045.column-visibility` | 列可见性 | 2 | 显式列清单、星号、默认值、唯一键和 LIKE 副本 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | DDL | `fac.8045.gipk` | 生成不可见主键 | 2 | 无主键、显式主键、保留名冲突和元数据开关 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | DDL | `fac.8045.instant` | INSTANT 列操作 | 5 | InnoDB 存量行、列位置、加删组合与行版本耗尽后重建 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | DDL | `fac.8045.if-absent` | IF NOT EXISTS 的对象类型 | 4 | 同名对象定义保留与加载失败的边界 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | DDL | `fac.8045.keyring` | 重载密钥环组件 | 1 | 无已配置组件时区分解析与运行期拒绝 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | DDL | `fac.8045.autoextend` | 表空间自动扩展步长 | 4 | 独立表空间及通用表空间，建表与修改，按字节核对 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | DDL | `fac.8045.identity-default` | 默认值表达式的身份函数 | 4 | VARCHAR 默认表达式与省略写入 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | DDL | `fac.8045.ndb` | NDB 复制式修改与大对象内联 | 3 | 需 NDB 引擎 | 仅文档，未执行 |
| 8.0.45 新增 | DML | `fac.8045.insert-set` | 集合查询写入 | 1 | INSERT SELECT 与 TABLE 数据源、事务回滚 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | DQL | `fac.8045.set-operation` | 集合运算与重复计数 | 6 | 集合两侧含重复值和 NULL，显式或隐式去重与保留重数 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | DQL | `fac.8045.set-precedence` | 集合运算优先级 | 1 | 交集与并集混用，比较加括号前后 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | DQL | `fac.8045.nested-limit` | 多层排序和分页 | 1 | 括号内外分别排序和限制结果行 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | DQL | `fac.8045.scalar-derived` | 相关标量子查询转换 | 1 | 执行计划、无匹配和多行拒绝 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | DQL | `fac.8045.pushdown` | 派生表条件下推范围 | 1 | UNION ALL 各分支的过滤位置与重数 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | 事务与锁 | `fac.8045.xa` | 准备后的 XA 事务归属 | 2 | 双会话提交与回滚，对比可见性和跨会话结束权限 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | 函数 | `fac.8045.gis` | 几何运算函数 | 6 | 聚合、离散距离和沿线取点 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | 函数 | `fac.8045.gis-cast` | 空间类型转换入口 | 2 | 单点转多点的类型和首成员 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | 函数 | `fac.8045.geographic` | 地理坐标系运算 | 5 | 在地理坐标系 4326 检查输出 SRID | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | 函数 | `fac.8045.source-wait` | 复制位置等待函数 | 1 | NULL 参数与未启动线程 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | 函数 | `fac.8045.json-path` | JSON 长度路径 | 1 | 单值下标与多值通配符 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | 函数 | `fac.8045.aes-args` | 加解密函数扩展签名 | 2 | 密钥派生参数和往返值 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | 函数 | `fac.8045.epoch` | Unix 时间转换范围 | 1 | 64 位 UTC 时间上界与越界 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | 可加载函数 | `fac.8045.typed` | 默认加载函数 | 8 | 同构建的函数注册表与指定签名 | 只做注册检查与预编译 |
| 8.0.45 新增 | 可加载函数 | `fac.8045.plugin` | 组复制插件函数 | 3 | 同构建的函数注册表与指定签名 | 只做注册检查与预编译 |
| 8.0.45 新增 | 复制 | `fac.8045.source` | 复制来源配置 | 2 | 命名通道的配置、GTID 条件与清理 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | 工具 | `fac.8045.explain` | 执行计划默认格式 | 1 | 会话默认值、显式格式和 ANALYZE 的组合 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | 排序规则 | `fac.8045.collations` | utf8mb4 排序规则 | 14 | 七组语言变体的大小写敏感性和尾空格 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | 管理 | `fac.8045.histogram` | 直方图数据来源 | 1 | 使用指定的 JSON 桶并回查字典 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | 管理 | `fac.8045.persist` | 带点持久化变量名 | 1 | 变量不存在时清理持久化配置 | 按用例逐步判据双轮复核 |
| 8.0.45 新增 | 管理 | `fac.8045.component` | 安装组件时设置变量 | 1 | 缺失组件时的错误和残留 | 按用例逐步判据双轮复核 |
| 8.0.45 变化 | DML | `fac.8045.bulk` | 批量导入的拒绝阶段 | 1 | 禁用服务端文件访问，检查无写入 | 按用例逐步判据双轮复核 |
| 8.0.45 变化 | DQL | `fac.8045.reserved` | 保留字用作标识符 | 1 | 裸写和反引号转义 | 按用例逐步判据双轮复核 |
| 8.0.45 变化 | DQL | `fac.8045.fulltext-rollup` | 全文匹配的分组限制 | 1 | ROLLUP 列作为 MATCH 输入 | 按用例逐步判据双轮复核 |
| 8.0.45 变化 | DQL | `fac.8045.windows` | 单查询块窗口数量 | 2 | 独立窗口的上限和越界 | 按用例逐步判据双轮复核 |
| 8.0.45 变化 | DQL | `fac.8045.json-column` | JSON_TABLE 投影列冲突 | 1 | 同名不同大小写与显式改名 | 按用例逐步判据双轮复核 |
| 8.0.45 变化 | 函数 | `fac.8045.invalid-date` | 非法月日解析 | 1 | STR_TO_DATE 的值与诊断 | 按用例逐步判据双轮复核 |
| 8.0.45 变化 | 字符集 | `fac.8045.utf8` | 三字节字符集名称 | 1 | 按同一排序规则编号对齐旧名称和新名称 | 按用例逐步判据双轮复核 |
| 8.0.45 变化 | 类型 | `fac.8045.attributes` | 字符列属性的弃用诊断 | 4 | CHAR 与 VARCHAR 的 ASCII、UNICODE 简写 | 按用例逐步判据双轮复核 |
| 8.0.45 变化 | 运算符 | `fac.8045.binary` | 二进制转换写法 | 1 | 前缀和显式 CAST 的弃用诊断 | 按用例逐步判据双轮复核 |
| 8.0.45 变化 | 预处理 | `fac.8045.date-param` | 动态参数的日期返回类型 | 1 | 按天计算时同时检查日期和协议类型码 | 按用例逐步判据双轮复核 |

## 8.0.45 新增 · 73 组

| 模块 | 用例 | 因子 | 对照和判据 |
|---|---|---|---|
| DDL | pair.invisible | [INVISIBLE COLUMNS](https://dev.mysql.com/doc/refman/8.0/en/invisible-columns.html) | 列清单省略时取默认值，星号隐藏列，显式读取和唯一键仍生效。 |
| DDL | pair.visibility | [ALTER COLUMN SET INVISIBLE / VISIBLE](https://dev.mysql.com/doc/refman/8.0/en/invisible-columns.html) | 隐藏后 LIKE 副本保留属性，原表恢复可见时旧值不变。全表列均隐藏应拒绝。 |
| DDL | pair.gipk | [GENERATED INVISIBLE PRIMARY KEYS](https://dev.mysql.com/doc/refman/8.0/en/create-table-gipks.html) | 开关开启后核无主键表的自增主键、星号投影和元数据隐藏开关，物理列仍可显式访问。 |
| DDL | pair.gipk-control | [GIPK 主键与保留名冲突](https://dev.mysql.com/doc/refman/8.0/en/create-table-gipks.html) | 已有显式主键时不再生成。没有主键但 my_row_id 被占用时核建表失败。 |
| DDL | pair.instant-first | [ADD COLUMN k INT DEFAULT 3 FIRST ALGORITHM=INSTANT](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-operations.html) | 旧行留存，显式禁止算法回退，单次 ALTER 增加一个行版本。重建后行版本归零。 |
| DDL | pair.instant-after | [ADD COLUMN k INT DEFAULT 3 AFTER id ALGORITHM=INSTANT](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-operations.html) | 旧行留存，显式禁止算法回退，单次 ALTER 增加一个行版本。重建后行版本归零。 |
| DDL | pair.instant-drop | [DROP COLUMN v ALGORITHM=INSTANT](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-operations.html) | 旧行留存，显式禁止算法回退，单次 ALTER 增加一个行版本。重建后行版本归零。 |
| DDL | pair.instant-mixed | [DROP COLUMN v, ADD COLUMN k INT DEFAULT 4 FIRST ALGORITHM=INSTANT](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-operations.html) | 旧行留存，显式禁止算法回退，单次 ALTER 增加一个行版本。重建后行版本归零。 |
| DDL | pair.instant-limit | [INSTANT 行版本上限 64 / 65](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-operations.html) | 交替加删列累计 64 次。第 65 次显式 INSTANT 失败后检查行，重建清零并重试。 |
| DDL | pair.if-procedure | [CREATE PROCEDURE IF NOT EXISTS](https://dev.mysql.com/doc/refman/8.0/en/create-procedure.html) | 首次创建后以不同定义重试，读取原定义或执行原逻辑，不能静默替换。 |
| DDL | pair.if-function | [CREATE FUNCTION IF NOT EXISTS](https://dev.mysql.com/doc/refman/8.0/en/create-procedure.html) | 首次创建后以不同定义重试，读取原定义或执行原逻辑，不能静默替换。 |
| DDL | pair.if-trigger | [CREATE TRIGGER IF NOT EXISTS](https://dev.mysql.com/doc/refman/8.0/en/create-trigger.html) | 首次创建后以不同定义重试，读取原定义或执行原逻辑，不能静默替换。 |
| DDL | pair.if-udf | [CREATE FUNCTION IF NOT EXISTS … SONAME](https://dev.mysql.com/doc/refman/8.0/en/create-function-loadable.html) | 指定不存在的库文件，核语法拒绝与进入加载阶段的错误，确认未登记函数。未验证加载成功。 |
| DDL | pair.keyring | [ALTER INSTANCE RELOAD KEYRING](https://dev.mysql.com/doc/refman/8.0/en/alter-instance.html) | 无 NDB、无已配置的 keyring 组件。沿用 reg-rare-engine 的全部 SQL。区分语法不识别和未配置组件，最后核目标版本。未验证重载成功。 |
| DDL | pair.autoextend-table | [CREATE TABLE AUTOEXTEND_SIZE](https://dev.mysql.com/doc/refman/8.0/en/innodb-tablespace-autoextend-size.html) | 8 MiB 步长按字节回查元数据。旧端建表空间已可解析，ALTER 受密钥环环境影响，不推断物理扩容时机。 |
| DDL | pair.autoextend-create | [CREATE TABLESPACE AUTOEXTEND_SIZE](https://dev.mysql.com/doc/refman/8.0/en/innodb-tablespace-autoextend-size.html) | 8 MiB 步长按字节回查元数据。旧端建表空间已可解析，ALTER 受密钥环环境影响，不推断物理扩容时机。 |
| DDL | pair.autoextend-alter | [ALTER TABLESPACE AUTOEXTEND_SIZE](https://dev.mysql.com/doc/refman/8.0/en/innodb-tablespace-autoextend-size.html) | 8 MiB 步长按字节回查元数据。旧端建表空间已可解析，ALTER 受密钥环环境影响，不推断物理扩容时机。 |
| DDL | pair.default-USER | [DEFAULT (USER())](https://dev.mysql.com/doc/refman/8.0/en/information-functions.html) | VARCHAR 表达式默认值省略写，比较存储值与同会话调用，不记录账户字面值。 |
| DDL | pair.default-CURRENT_USER | [DEFAULT (CURRENT_USER())](https://dev.mysql.com/doc/refman/8.0/en/information-functions.html) | VARCHAR 表达式默认值省略写，比较存储值与同会话调用，不记录账户字面值。 |
| DDL | pair.default-SESSION_USER | [DEFAULT (SESSION_USER())](https://dev.mysql.com/doc/refman/8.0/en/information-functions.html) | VARCHAR 表达式默认值省略写，比较存储值与同会话调用，不记录账户字面值。 |
| DDL | pair.default-SYSTEM_USER | [DEFAULT (SYSTEM_USER())](https://dev.mysql.com/doc/refman/8.0/en/information-functions.html) | VARCHAR 表达式默认值省略写，比较存储值与同会话调用，不记录账户字面值。 |
| DDL | pair.autoextend-change | [ALTER TABLE AUTOEXTEND_SIZE](https://dev.mysql.com/doc/refman/8.0/en/innodb-tablespace-autoextend-size.html) | 独立表空间调整步长后，按表名核字典值与表数据。 |
| DML | pair.insert-set | [INSERT SELECT 与 TABLE / EXCEPT](https://dev.mysql.com/doc/refman/8.0/en/set-operations.html) | 写入集合差后校验主键，回滚后检查未残留。 |
| DQL | pair.INTERSECT | [INTERSECT](https://dev.mysql.com/doc/refman/8.0/en/set-operations.html) | 两侧含重复值和 NULL，按序核每个值的重数。ALL 分别取最小重数或非负差。 |
| DQL | pair.INTERSECTDISTINCT | [INTERSECT DISTINCT](https://dev.mysql.com/doc/refman/8.0/en/set-operations.html) | 两侧含重复值和 NULL，按序核每个值的重数。ALL 分别取最小重数或非负差。 |
| DQL | pair.INTERSECTALL | [INTERSECT ALL](https://dev.mysql.com/doc/refman/8.0/en/set-operations.html) | 两侧含重复值和 NULL，按序核每个值的重数。ALL 分别取最小重数或非负差。 |
| DQL | pair.EXCEPT | [EXCEPT](https://dev.mysql.com/doc/refman/8.0/en/set-operations.html) | 两侧含重复值和 NULL，按序核每个值的重数。ALL 分别取最小重数或非负差。 |
| DQL | pair.EXCEPTDISTINCT | [EXCEPT DISTINCT](https://dev.mysql.com/doc/refman/8.0/en/set-operations.html) | 两侧含重复值和 NULL，按序核每个值的重数。ALL 分别取最小重数或非负差。 |
| DQL | pair.EXCEPTALL | [EXCEPT ALL](https://dev.mysql.com/doc/refman/8.0/en/set-operations.html) | 两侧含重复值和 NULL，按序核每个值的重数。ALL 分别取最小重数或非负差。 |
| DQL | pair.precedence | [INTERSECT 与 UNION 优先级](https://dev.mysql.com/doc/refman/8.0/en/set-operations.html) | 只加括号改变结合顺序，比较完整行集。 |
| DQL | pair.nest | [括号查询嵌套 ORDER BY / LIMIT](https://dev.mysql.com/doc/refman/8.0/en/parenthesized-query-expressions.html) | 内层降序取两行，外层再升序取一行。 |
| DQL | pair.correlated | [相关标量子查询转派生表](https://dev.mysql.com/doc/refman/8.0/en/correlated-subqueries.html) | 开关开启后核执行计划和外行 NULL 补齐。重复匹配仍须报 1242。 |
| DQL | pair.union-push | [UNION ALL 派生条件下推](https://dev.mysql.com/doc/refman/8.0/en/derived-condition-pushdown-optimization.html) | 检查分支自身是否出现过滤条件，开关前后保留两条重复行。 |
| 事务与锁 | pair.xa-COMMIT | [XA PREPARE 跨会话 COMMIT](https://dev.mysql.com/doc/refman/8.0/en/xa-states.html) | A 准备事务，B 先读不可见，再结束事务。核最终提交或回滚，旧端由 A 结束。 |
| 事务与锁 | pair.xa-ROLLBACK | [XA PREPARE 跨会话 ROLLBACK](https://dev.mysql.com/doc/refman/8.0/en/xa-states.html) | A 准备事务，B 先读不可见，再结束事务。核最终提交或回滚，旧端由 A 结束。 |
| 函数 | pair.ST_COLLECT | [ST_COLLECT](https://dev.mysql.com/doc/refman/8.0/en/spatial-aggregate-functions.html) | 使用 SRID 0 的确定坐标，核距离、插值位置或聚合后的成员数。 |
| 函数 | pair.ST_FRECHETDISTANCE | [ST_FRECHETDISTANCE](https://dev.mysql.com/doc/refman/8.0/en/spatial-relation-functions-object-shapes.html) | 使用 SRID 0 的确定坐标，核距离、插值位置或聚合后的成员数。 |
| 函数 | pair.ST_HAUSDORFFDISTANCE | [ST_HAUSDORFFDISTANCE](https://dev.mysql.com/doc/refman/8.0/en/spatial-relation-functions-object-shapes.html) | 使用 SRID 0 的确定坐标，核距离、插值位置或聚合后的成员数。 |
| 函数 | pair.ST_LINEINTERPOLATEPOINT | [ST_LINEINTERPOLATEPOINT](https://dev.mysql.com/doc/refman/8.0/en/spatial-operator-functions.html) | 使用 SRID 0 的确定坐标，核距离、插值位置或聚合后的成员数。 |
| 函数 | pair.ST_LINEINTERPOLATEPOINTS | [ST_LINEINTERPOLATEPOINTS](https://dev.mysql.com/doc/refman/8.0/en/spatial-operator-functions.html) | 使用 SRID 0 的确定坐标，核距离、插值位置或聚合后的成员数。 |
| 函数 | pair.ST_POINTATDISTANCE | [ST_POINTATDISTANCE](https://dev.mysql.com/doc/refman/8.0/en/spatial-operator-functions.html) | 使用 SRID 0 的确定坐标，核距离、插值位置或聚合后的成员数。 |
| 函数 | pair.source-wait | [SOURCE_POS_WAIT](https://dev.mysql.com/doc/refman/8.0/en/replication-functions-synchronization.html) | 未启动复制线程，NULL 参数立即返回，不验证同步或等待时长。 |
| 函数 | pair.CAST | [CAST 空间类型转换](https://dev.mysql.com/doc/refman/8.0/en/cast-functions.html) | 单点转换后检查几何类型和首个成员。 |
| 函数 | pair.CONVERT | [CONVERT 空间类型转换](https://dev.mysql.com/doc/refman/8.0/en/cast-functions.html) | 单点转换后检查几何类型和首个成员。 |
| 函数 | pair.ST_BUFFER | [ST_BUFFER 地理坐标系](https://dev.mysql.com/doc/refman/8.0/en/spatial-operator-functions.html) | 在 SRID 4326 下执行，检查输出仍使用同一坐标系。不推断任意几何组合。 |
| 函数 | pair.ST_DIFFERENCE | [ST_DIFFERENCE 地理坐标系](https://dev.mysql.com/doc/refman/8.0/en/spatial-operator-functions.html) | 在 SRID 4326 下执行，检查输出仍使用同一坐标系。不推断任意几何组合。 |
| 函数 | pair.ST_INTERSECTION | [ST_INTERSECTION 地理坐标系](https://dev.mysql.com/doc/refman/8.0/en/spatial-operator-functions.html) | 在 SRID 4326 下执行，检查输出仍使用同一坐标系。不推断任意几何组合。 |
| 函数 | pair.ST_SYMDIFFERENCE | [ST_SYMDIFFERENCE 地理坐标系](https://dev.mysql.com/doc/refman/8.0/en/spatial-operator-functions.html) | 在 SRID 4326 下执行，检查输出仍使用同一坐标系。不推断任意几何组合。 |
| 函数 | pair.ST_UNION | [ST_UNION 地理坐标系](https://dev.mysql.com/doc/refman/8.0/en/spatial-operator-functions.html) | 在 SRID 4326 下执行，检查输出仍使用同一坐标系。不推断任意几何组合。 |
| 函数 | pair.json-length | [JSON_LENGTH 通配符路径](https://dev.mysql.com/doc/refman/8.0/en/json-attribute-functions.html) | 对照普通下标与数组星号，核多匹配的长度。 |
| 函数 | pair.hkdf | [AES_ENCRYPT / AES_DECRYPT 参数 hkdf](https://dev.mysql.com/doc/refman/8.0/en/encryption-functions.html) | 用固定测试字串校验扩展签名及往返值，不存储密钥材料或密文。 |
| 函数 | pair.pbkdf2_hmac | [AES_ENCRYPT / AES_DECRYPT 参数 pbkdf2_hmac](https://dev.mysql.com/doc/refman/8.0/en/encryption-functions.html) | 用固定测试字串校验扩展签名及往返值，不存储密钥材料或密文。 |
| 函数 | pair.epoch | [64 位 UNIX 时间范围](https://dev.mysql.com/doc/refman/8.0/en/date-and-time-functions.html) | 64 位，+00:00。在 UTC 时区比较 2038 边界前后及扩大后的上界。 |
| 复制 | pair.source | [CHANGE REPLICATION SOURCE TO](https://dev.mysql.com/doc/refman/8.0/en/change-replication-source-to.html) | 只配置临时通道，读取配置并重置。无 START，不连接来源。 |
| 复制 | pair.gtid | [GTID_ONLY 与定位前置条件](https://dev.mysql.com/doc/refman/8.0/en/change-replication-source-to.html) | 默认 gtid_mode=OFF，检查仅 GTID 复制配置被拒，不能当作复制验证。 |
| 工具 | pair.explain | [explain_format 默认计划格式](https://dev.mysql.com/doc/refman/8.0/en/explain.html) | 改为 JSON 后核隐式格式和显式 TREE，ANALYZE 与 JSON 冲突时检查拒绝。 |
| 排序规则 | pair.utf8mb4_nb_0900_ai_ci | [utf8mb4_nb_0900_ai_ci](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-sets.html) | 同一排序规则对比大小写和尾空格，另查 NO PAD。 |
| 排序规则 | pair.utf8mb4_nb_0900_as_cs | [utf8mb4_nb_0900_as_cs](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-sets.html) | 同一排序规则对比大小写和尾空格，另查 NO PAD。 |
| 排序规则 | pair.utf8mb4_nn_0900_ai_ci | [utf8mb4_nn_0900_ai_ci](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-sets.html) | 同一排序规则对比大小写和尾空格，另查 NO PAD。 |
| 排序规则 | pair.utf8mb4_nn_0900_as_cs | [utf8mb4_nn_0900_as_cs](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-sets.html) | 同一排序规则对比大小写和尾空格，另查 NO PAD。 |
| 排序规则 | pair.utf8mb4_sr_latn_0900_ai_ci | [utf8mb4_sr_latn_0900_ai_ci](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-sets.html) | 同一排序规则对比大小写和尾空格，另查 NO PAD。 |
| 排序规则 | pair.utf8mb4_sr_latn_0900_as_cs | [utf8mb4_sr_latn_0900_as_cs](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-sets.html) | 同一排序规则对比大小写和尾空格，另查 NO PAD。 |
| 排序规则 | pair.utf8mb4_bs_0900_ai_ci | [utf8mb4_bs_0900_ai_ci](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-sets.html) | 同一排序规则对比大小写和尾空格，另查 NO PAD。 |
| 排序规则 | pair.utf8mb4_bs_0900_as_cs | [utf8mb4_bs_0900_as_cs](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-sets.html) | 同一排序规则对比大小写和尾空格，另查 NO PAD。 |
| 排序规则 | pair.utf8mb4_bg_0900_ai_ci | [utf8mb4_bg_0900_ai_ci](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-sets.html) | 同一排序规则对比大小写和尾空格，另查 NO PAD。 |
| 排序规则 | pair.utf8mb4_bg_0900_as_cs | [utf8mb4_bg_0900_as_cs](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-sets.html) | 同一排序规则对比大小写和尾空格，另查 NO PAD。 |
| 排序规则 | pair.utf8mb4_gl_0900_ai_ci | [utf8mb4_gl_0900_ai_ci](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-sets.html) | 同一排序规则对比大小写和尾空格，另查 NO PAD。 |
| 排序规则 | pair.utf8mb4_gl_0900_as_cs | [utf8mb4_gl_0900_as_cs](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-sets.html) | 同一排序规则对比大小写和尾空格，另查 NO PAD。 |
| 排序规则 | pair.utf8mb4_mn_cyrl_0900_ai_ci | [utf8mb4_mn_cyrl_0900_ai_ci](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-sets.html) | 同一排序规则对比大小写和尾空格，另查 NO PAD。 |
| 排序规则 | pair.utf8mb4_mn_cyrl_0900_as_cs | [utf8mb4_mn_cyrl_0900_as_cs](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-sets.html) | 同一排序规则对比大小写和尾空格，另查 NO PAD。 |
| 管理 | pair.histogram | [ANALYZE TABLE UPDATE HISTOGRAM USING DATA](https://dev.mysql.com/doc/refman/8.0/en/analyze-table.html) | 指定两桶 JSON，同时核对状态行和字典回读，防止把执行返回码当作直方图已生效。 |
| 管理 | pair.reset | [RESET PERSIST IF EXISTS 组件变量](https://dev.mysql.com/doc/refman/8.0/en/reset-persist.html) | 仅在一次性实例尝试清除不存在的带点变量，观察语法和诊断。 |
| 管理 | pair.component | [INSTALL COMPONENT SET](https://dev.mysql.com/doc/refman/8.0/en/install-component.html) | 指定不存在的组件，区分语法拒绝和加载拒绝，确认安装表没有残留。 |

## 8.0.45 变化 · 14 组

| 模块 | 用例 | 因子 | 对照和判据 |
|---|---|---|---|
| DML | pair.bulk | [LOAD DATA ALGORITHM=BULK](https://dev.mysql.com/doc/refman/8.0/en/load-data.html) | 仅测隔离实例禁止文件导入时的解析及拒绝阶段，验证未写行。不能推断支持批量导入。 |
| DQL | pair.keyword | [INTERSECT 保留字](https://dev.mysql.com/doc/refman/8.0/en/keywords.html) | 同名别名加引号与裸写对照，升级时检查已有标识符。 |
| DQL | pair.rollup | [MATCH 与 ROLLUP 列](https://dev.mysql.com/doc/refman/8.0/en/fulltext-restrictions.html) | ROLLUP 拒绝路径仅在目标端验证。移除 ROLLUP 后应能查询。记录启用 ROLLUP 后的拒绝路径。 |
| DQL | pair.window-127 | [窗口数量 127](https://dev.mysql.com/doc/refman/8.0/en/window-function-restrictions.html) | 仅在目标端验证窗口数量边界。单个查询块内独立窗口数量的边界。 |
| DQL | pair.window-128 | [窗口数量 128](https://dev.mysql.com/doc/refman/8.0/en/window-function-restrictions.html) | 仅在目标端验证窗口数量边界。单个查询块内独立窗口数量的边界。 |
| DQL | pair.json-table | [JSON_TABLE 列名大小写](https://dev.mysql.com/doc/refman/8.0/en/json-table-functions.html) | 两个投影列仅大小写不同。检查重复列拒绝与改名后的合法结果。 |
| 函数 | pair.str-date | [STR_TO_DATE 非法月日](https://dev.mysql.com/doc/refman/8.0/en/date-and-time-functions.html) | 同一模式检查 11 月 31 日，单独记录构建实测与系列手册的适用边界。 |
| 字符集 | pair.utf8 | [utf8 / utf8mb3 元数据名称](https://dev.mysql.com/doc/refman/8.0/en/charset-unicode-utf8mb3.html) | 用旧名和别名声明同一字符集。核规范输出和实际字节，按排序规则编号对齐两端。 |
| 类型 | pair.CHARASCII | [CHAR ASCII 属性](https://dev.mysql.com/doc/refman/8.0/en/string-type-syntax.html) | 检查简写属性的诊断变化和落盘字符集。 |
| 类型 | pair.CHARUNICODE | [CHAR UNICODE 属性](https://dev.mysql.com/doc/refman/8.0/en/string-type-syntax.html) | 检查简写属性的诊断变化和落盘字符集。 |
| 类型 | pair.VARCHARASCII | [VARCHAR ASCII 属性](https://dev.mysql.com/doc/refman/8.0/en/string-type-syntax.html) | 检查简写属性的诊断变化和落盘字符集。 |
| 类型 | pair.VARCHARUNICODE | [VARCHAR UNICODE 属性](https://dev.mysql.com/doc/refman/8.0/en/string-type-syntax.html) | 检查简写属性的诊断变化和落盘字符集。 |
| 运算符 | pair.binary | [BINARY 前缀告警](https://dev.mysql.com/doc/refman/8.0/en/cast-functions.html) | 比较前缀与显式 CAST，单独核对弃用诊断。 |
| 预处理 | pair.date-add | [DATE_ADD 参数返回类型](https://dev.mysql.com/doc/refman/8.0/en/date-and-time-functions.html) | 按天加一，比较结果与协议列类型 DATETIME / DATE。 |

## 两版共有 · 52 组

| 模块 | 用例 | 因子 | 对照和判据 |
|---|---|---|---|
| DDL | pair.instant-end | [INSTANT 末尾加列](https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl-operations.html) | 对照非末尾加列和删列，检查旧行的新增默认值。 |
| DML | pair.warning | [IGNORE 后的 Warning 1048](https://dev.mysql.com/doc/refman/8.0/en/show-warnings.html) | 空值写入 NOT NULL 与 IGNORE 组合，核告警级别、代码与实际存储字节。 |
| DQL | pair.error | [缺表的 Error 1146](https://dev.mysql.com/doc/refman/8.0/en/show-warnings.html) | 拒绝访问缺失表，区分错误与同会话的诊断记录。 |
| 类型 | pair.char-length | [CHAR_LENGTH(b)](https://dev.mysql.com/doc/refman/8.0/en/string-functions.html) | 同一观察列对照 NULL、空串和一个三字节字符，读取结果按主键排序。 |
| 类型 | pair.is-null | [b IS NULL](https://dev.mysql.com/doc/refman/8.0/en/string-functions.html) | 同一观察列对照 NULL、空串和一个三字节字符，读取结果按主键排序。 |
| 运算符 | pair.op.operator_bitwise-and.& | [&](https://dev.mysql.com/doc/refman/8.0/en/bit-functions.html#operator_bitwise-and) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_greater-than.> | [>](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_greater-than) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_right-shift.>> | [>>](https://dev.mysql.com/doc/refman/8.0/en/bit-functions.html#operator_right-shift) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_greater-than-or-equal.>= | [>=](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_greater-than-or-equal) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_less-than.< | [<](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_less-than) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_not-equal.<>, != | [<>, !=](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_not-equal) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_left-shift.<< | [<<](https://dev.mysql.com/doc/refman/8.0/en/bit-functions.html#operator_left-shift) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_less-than-or-equal.<= | [<=](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_less-than-or-equal) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_equal-to.<=> | [<=>](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_equal-to) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_mod.%, MOD | [%, MOD](https://dev.mysql.com/doc/refman/8.0/en/arithmetic-functions.html#operator_mod) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_times.* | [*](https://dev.mysql.com/doc/refman/8.0/en/arithmetic-functions.html#operator_times) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_plus.+ | [+](https://dev.mysql.com/doc/refman/8.0/en/arithmetic-functions.html#operator_plus) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_minus.- | [-](https://dev.mysql.com/doc/refman/8.0/en/arithmetic-functions.html#operator_minus) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_unary-minus.- | [-](https://dev.mysql.com/doc/refman/8.0/en/arithmetic-functions.html#operator_unary-minus) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_json-column-path.-> | [->](https://dev.mysql.com/doc/refman/8.0/en/json-search-functions.html#operator_json-column-path) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_json-inline-path.->> | [->>](https://dev.mysql.com/doc/refman/8.0/en/json-search-functions.html#operator_json-inline-path) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_divide./ | [/](https://dev.mysql.com/doc/refman/8.0/en/arithmetic-functions.html#operator_divide) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_assign-value.:= | [:=](https://dev.mysql.com/doc/refman/8.0/en/assignment-operators.html#operator_assign-value) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_assign-equal.= | [=](https://dev.mysql.com/doc/refman/8.0/en/assignment-operators.html#operator_assign-equal) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_equal.= | [=](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_equal) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_bitwise-xor.^ | [^](https://dev.mysql.com/doc/refman/8.0/en/bit-functions.html#operator_bitwise-xor) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_and.AND, && | [AND, &&](https://dev.mysql.com/doc/refman/8.0/en/logical-operators.html#operator_and) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_between.BETWEEN ... AND ... | [BETWEEN ... AND ...](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_between) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_binary.BINARY | [BINARY](https://dev.mysql.com/doc/refman/8.0/en/cast-functions.html#operator_binary) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_case.CASE | [CASE](https://dev.mysql.com/doc/refman/8.0/en/flow-control-functions.html#operator_case) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_div.DIV | [DIV](https://dev.mysql.com/doc/refman/8.0/en/arithmetic-functions.html#operator_div) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_exists.EXISTS() | [EXISTS()](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_exists) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_in.IN() | [IN()](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_in) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_is.IS | [IS](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_is) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_is-not.IS NOT | [IS NOT](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_is-not) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_is-not-null.IS NOT NULL | [IS NOT NULL](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_is-not-null) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_is-null.IS NULL | [IS NULL](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_is-null) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_like.LIKE | [LIKE](https://dev.mysql.com/doc/refman/8.0/en/string-comparison-functions.html#operator_like) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_member-of.MEMBER OF() | [MEMBER OF()](https://dev.mysql.com/doc/refman/8.0/en/json-search-functions.html#operator_member-of) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_not.NOT, ! | [NOT, !](https://dev.mysql.com/doc/refman/8.0/en/logical-operators.html#operator_not) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_not-between.NOT BETWEEN ... AND ... | [NOT BETWEEN ... AND ...](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_not-between) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_not-exists.NOT EXISTS() | [NOT EXISTS()](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_not-exists) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_not-in.NOT IN() | [NOT IN()](https://dev.mysql.com/doc/refman/8.0/en/comparison-operators.html#operator_not-in) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_not-like.NOT LIKE | [NOT LIKE](https://dev.mysql.com/doc/refman/8.0/en/string-comparison-functions.html#operator_not-like) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_not-regexp.NOT REGEXP | [NOT REGEXP](https://dev.mysql.com/doc/refman/8.0/en/regexp.html#operator_not-regexp) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_or.OR, \|\| | [OR, \|\|](https://dev.mysql.com/doc/refman/8.0/en/logical-operators.html#operator_or) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_regexp.REGEXP | [REGEXP](https://dev.mysql.com/doc/refman/8.0/en/regexp.html#operator_regexp) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_regexp.RLIKE | [RLIKE](https://dev.mysql.com/doc/refman/8.0/en/regexp.html#operator_regexp) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_sounds-like.SOUNDS LIKE | [SOUNDS LIKE](https://dev.mysql.com/doc/refman/8.0/en/string-functions.html#operator_sounds-like) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_xor.XOR | [XOR](https://dev.mysql.com/doc/refman/8.0/en/logical-operators.html#operator_xor) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_bitwise-or.\| | [\|](https://dev.mysql.com/doc/refman/8.0/en/bit-functions.html#operator_bitwise-or) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |
| 运算符 | pair.op.operator_bitwise-invert.~ | [~](https://dev.mysql.com/doc/refman/8.0/en/bit-functions.html#operator_bitwise-invert) | 默认 SQL 模式下核对所列输入与结果，保留 NULL 和重名运算符的独立语境。 |

## 8.0.45 新增的可加载函数名

只做注册检查和预编译。复核 SQL 见 [函数清单](functions.tsv)。

- 默认实例 · `ASYNCHRONOUS_CONNECTION_FAILOVER_ADD_MANAGED`
- 默认实例 · `ASYNCHRONOUS_CONNECTION_FAILOVER_DELETE_MANAGED`
- 默认实例 · `ASYNCHRONOUS_CONNECTION_FAILOVER_RESET`
- 加载组复制插件 · `GROUP_REPLICATION_DISABLE_MEMBER_ACTION`
- 加载组复制插件 · `GROUP_REPLICATION_ENABLE_MEMBER_ACTION`
- 加载组复制插件 · `GROUP_REPLICATION_RESET_MEMBER_ACTIONS`
- 默认实例 · `INNODB_REDO_LOG_CONSUMER_ADVANCE`
- 默认实例 · `INNODB_REDO_LOG_CONSUMER_REGISTER`
- 默认实例 · `INNODB_REDO_LOG_CONSUMER_UNREGISTER`
- 默认实例 · `INNODB_REDO_LOG_SHARP_CHECKPOINT`
- 默认实例 · `INNODB_SET_OPEN_FILES_LIMIT`
