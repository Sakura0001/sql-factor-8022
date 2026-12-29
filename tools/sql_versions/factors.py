"""Group executable variants and environment-dependent levels under stable IDs."""

from .cases import COMMON, NEW

# Each row describes one axis. The named variants refer to cases, not to a Cartesian product.
AXES = [
    ("column-visibility", "列可见性", "显式列清单、星号、默认值、唯一键和 LIKE 副本", "invisible visibility"),
    ("gipk", "生成不可见主键", "无主键、显式主键、保留名冲突和元数据开关", "gipk gipk-control"),
    (
        "instant",
        "INSTANT 列操作",
        "InnoDB 存量行、列位置、加删组合与行版本耗尽后重建",
        "instant-first instant-after instant-drop instant-mixed instant-limit",
    ),
    (
        "if-absent",
        "IF NOT EXISTS 的对象类型",
        "同名对象定义保留与加载失败的边界",
        "if-procedure if-function if-trigger if-udf",
    ),
    ("keyring", "重载密钥环组件", "无已配置组件时区分解析与运行期拒绝", "keyring"),
    (
        "autoextend",
        "表空间自动扩展步长",
        "独立表空间及通用表空间，建表与修改，按字节核对",
        "autoextend-table autoextend-change autoextend-create autoextend-alter",
    ),
    (
        "identity-default",
        "默认值表达式的身份函数",
        "VARCHAR 默认表达式与省略写入",
        "default-USER default-CURRENT_USER default-SESSION_USER default-SYSTEM_USER",
    ),
    (
        "set-operation",
        "集合运算与重复计数",
        "集合两侧含重复值和 NULL，显式或隐式去重与保留重数",
        "INTERSECT INTERSECTDISTINCT INTERSECTALL EXCEPT EXCEPTDISTINCT EXCEPTALL",
    ),
    ("set-precedence", "集合运算优先级", "交集与并集混用，比较加括号前后", "precedence"),
    ("insert-set", "集合查询写入", "INSERT SELECT 与 TABLE 数据源、事务回滚", "insert-set"),
    ("nested-limit", "多层排序和分页", "括号内外分别排序和限制结果行", "nest"),
    ("reserved", "保留字用作标识符", "裸写和反引号转义", "keyword"),
    ("scalar-derived", "相关标量子查询转换", "执行计划、无匹配和多行拒绝", "correlated"),
    ("pushdown", "派生表条件下推范围", "UNION ALL 各分支的过滤位置与重数", "union-push"),
    ("fulltext-rollup", "全文匹配的分组限制", "ROLLUP 列作为 MATCH 输入", "rollup"),
    ("windows", "单查询块窗口数量", "独立窗口的上限和越界", "window-127 window-128"),
    (
        "gis",
        "几何运算函数",
        "聚合、离散距离和沿线取点",
        "ST_COLLECT ST_FRECHETDISTANCE ST_HAUSDORFFDISTANCE ST_LINEINTERPOLATEPOINT ST_LINEINTERPOLATEPOINTS ST_POINTATDISTANCE",
    ),
    ("gis-cast", "空间类型转换入口", "单点转多点的类型和首成员", "CAST CONVERT"),
    (
        "geographic",
        "地理坐标系运算",
        "在地理坐标系 4326 检查输出 SRID",
        "ST_BUFFER ST_DIFFERENCE ST_INTERSECTION ST_SYMDIFFERENCE ST_UNION",
    ),
    ("source-wait", "复制位置等待函数", "NULL 参数与未启动线程", "source-wait"),
    ("json-path", "JSON 长度路径", "单值下标与多值通配符", "json-length"),
    ("json-column", "JSON_TABLE 投影列冲突", "同名不同大小写与显式改名", "json-table"),
    ("aes-args", "加解密函数扩展签名", "密钥派生参数和往返值", "hkdf pbkdf2_hmac"),
    ("epoch", "Unix 时间转换范围", "64 位 UTC 时间上界与越界", "epoch"),
    ("date-param", "动态参数的日期返回类型", "按天计算时同时检查日期和协议类型码", "date-add"),
    ("invalid-date", "非法月日解析", "STR_TO_DATE 的值与诊断", "str-date"),
    ("binary", "二进制转换写法", "前缀和显式 CAST 的弃用诊断", "binary"),
    ("source", "复制来源配置", "命名通道的配置、GTID 条件与清理", "source gtid"),
    ("xa", "准备后的 XA 事务归属", "双会话提交与回滚，对比可见性和跨会话结束权限", "xa-COMMIT xa-ROLLBACK"),
    ("explain", "执行计划默认格式", "会话默认值、显式格式和 ANALYZE 的组合", "explain"),
    ("histogram", "直方图数据来源", "使用指定的 JSON 桶并回查字典", "histogram"),
    ("bulk", "批量导入的拒绝阶段", "禁用服务端文件访问，检查无写入", "bulk"),
    ("persist", "带点持久化变量名", "变量不存在时清理持久化配置", "reset"),
    ("component", "安装组件时设置变量", "缺失组件时的错误和残留", "component"),
    ("collations", "utf8mb4 排序规则", "七组语言变体的大小写敏感性和尾空格", None),
    ("utf8", "三字节字符集名称", "按同一排序规则编号对齐旧名称和新名称", "utf8"),
    (
        "attributes",
        "字符列属性的弃用诊断",
        "CHAR 与 VARCHAR 的 ASCII、UNICODE 简写",
        "CHARASCII CHARUNICODE VARCHARASCII VARCHARUNICODE",
    ),
]


def factors(probes, current, ndb):
    used = set()
    for slug, name, scope, keys in AXES:
        ids = (
            ["pair." + k for k in keys.split()]
            if keys
            else [i for i in probes if i.startswith("pair.utf8mb4_")]
        )
        labels = {probes[c]["label"] for c in ids}
        modules = {probes[c]["module"] for c in ids}
        if len(labels) != 1 or len(modules) != 1 or used.intersection(ids):
            raise ValueError(slug)
        used.update(ids)
        levels = []
        for cid in ids:
            c = probes[cid]
            levels.append(
                {
                    "level_id": f"lvl.8045.{slug}.{cid[5:]}",
                    "value": c["name"],
                    "case_id": cid,
                    "condition": c["condition"],
                    "oracle": c["focus"],
                    "refs": c["refs"],
                }
            )
        yield {
            "factor_id": "fac.8045." + slug,
            "name": name,
            "module": modules.pop(),
            "label": labels.pop(),
            "applicable_when": scope,
            "levels": levels,
            "verification": "按用例逐步判据双轮复核",
        }
    if used != {i for i, c in probes.items() if c["label"] != COMMON}:
        raise ValueError("Missing factor assignment")
    for section, title in [("typed", "默认加载函数"), ("plugin", "组复制插件函数")]:
        levels = [
            {
                "level_id": "lvl.8045." + section + "." + r["name"],
                "value": r["name"],
                "refs": [r["id"]],
                "prepare": r["prepare"],
            }
            for r in current.values()
            if r["kind"] == "loadable" and r["label"] == NEW and r["environment"] == section
        ]
        yield {
            "factor_id": "fac.8045." + section,
            "name": title,
            "module": "可加载函数",
            "label": NEW,
            "applicable_when": "同构建的函数注册表与指定签名",
            "levels": levels,
            "verification": "只做注册检查与预编译",
        }
    yield {
        "factor_id": "fac.8045.ndb",
        "name": "NDB 复制式修改与大对象内联",
        "module": "DDL",
        "label": NEW,
        "applicable_when": "需 NDB 引擎",
        "verification": "仅文档，未执行",
        "levels": [
            {"level_id": "lvl.8045.ndb." + ref, "value": note, "refs": [ref]} for ref, note in ndb.items()
        ],
    }
