"""Author catalog/8022/*.json (B09 shape). IDs follow contracts/terms.md.

Run:  python3 tools/catalog_author.py
The emitted JSON files are the deliverables; this generator is kept so the
catalog can be regenerated without changing any ID.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "catalog" / "8022"

MANUAL = "https://dev.mysql.com/doc/refman/8.0/en/"


def factor(fid, name, unit, value_type, applicable, levels, source=None, status="candidate",
           value_rule=None, levels_generated=False, note=""):
    return {
        "factor_id": fid,
        "name": name,
        "unit": unit,
        "value_type": value_type,
        "applicable_when": applicable,
        "value_rule": value_rule,
        "levels_generated": levels_generated,
        "source": source or [{"type": "manual", "url": MANUAL, "note": "8.0 手册跨补丁更新，仅作候选来源"}],
        "status": status,
        "note": note,
        "levels": levels,
    }


def level(factor_id, slug, value=None, value_rule=None, cls="enum", boundary=False, unit=None, note=""):
    ns, fslug = factor_id.split(".")[1], factor_id.split(".")[2]
    return {
        "level_id": f"lvl.{ns}.{fslug}.{slug}",
        "slug": slug,
        "value": value,
        "value_rule": value_rule,
        "class": cls,
        "boundary": boundary,
        "unit": unit,
        "note": note,
    }


def write(package, factors, constraints=None, notes=""):
    doc = {
        "schema": "catalog/8022/1",
        "package": package,
        "target": "8.0.22",
        "status": "candidate",
        "measured": {"state": "not_measured", "reason": "D 阶段只登记候选因子与取值"},
        "factors": factors,
        "constraints": constraints or [],
        "notes": notes,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{package}.json"
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def build_shared():
    f = []
    f.append(factor(
        "fac.shared.column-type", "列类型与声明", "none", "enum",
        "单列或生成列目标列的声明",
        [level("fac.shared.column-type", "binary-4", "BINARY(4)"),
         level("fac.shared.column-type", "varbinary-4", "VARBINARY(4)"),
         level("fac.shared.column-type", "binary-5", "BINARY(5)"),
         level("fac.shared.column-type", "varbinary-5", "VARBINARY(5)"),
         level("fac.shared.column-type", "varchar-5-utf8mb4", "VARCHAR(5) CHARACTER SET utf8mb4"),
         level("fac.shared.column-type", "varbinary-8", "VARBINARY(8)")],
        source=[{"type": "manual", "url": MANUAL + "binary-varbinary.html", "note": "候选来源"}]))
    f.append(factor(
        "fac.shared.column-nullability", "列可空性", "none", "enum", "列声明是否带 NOT NULL",
        [level("fac.shared.column-nullability", "nullable", "NULL"),
         level("fac.shared.column-nullability", "not-null", "NOT NULL")]))
    f.append(factor(
        "fac.shared.input-value", "写入值", "byte", "enum", "写入列或表达式位置的单个值",
        [level("fac.shared.input-value", "null", None, cls="special", boundary=True, note="SQL NULL"),
         level("fac.shared.input-value", "empty", "", cls="special", boundary=True, note="空串 / 零字节长度"),
         level("fac.shared.input-value", "zero-byte", "00", cls="special", boundary=True),
         level("fac.shared.input-value", "space", "20"),
         level("fac.shared.input-value", "letter-a", "41"),
         level("fac.shared.input-value", "a-zhong", "41E4B8AD", note="_utf8mb4'A中'：4 字节、2 字符"),
         level("fac.shared.input-value", "four-bytes", "41424344", cls="boundary", boundary=True),
         level("fac.shared.input-value", "trailing-zero", "4100"),
         level("fac.shared.input-value", "trailing-space", "4120"),
         level("fac.shared.input-value", "embedded-zero", "410042"),
         level("fac.shared.input-value", "digit-text", "30", note="文本 '0'"),
         level("fac.shared.input-value", "integer-zero", "30", note="整数 0 经隐式转换后为文本 '0'")],
        source=[{"type": "manual", "url": MANUAL + "string-literals.html", "note": "候选来源"}]))
    f.append(factor(
        "fac.shared.session-sql-mode", "会话 sql_mode", "none", "enum", "用例执行时的会话模式",
        [level("fac.shared.session-sql-mode", "instance-default", "实例初始 sql_mode"),
         level("fac.shared.session-sql-mode", "strict", "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION"),
         level("fac.shared.session-sql-mode", "loose", "NO_ENGINE_SUBSTITUTION")],
        source=[{"type": "manual", "url": MANUAL + "sql-mode.html", "note": "候选来源"}]))
    f.append(factor(
        "fac.shared.observer-function", "观察函数", "none", "enum", "只用于读取与核对的辅助调用",
        [level("fac.shared.observer-function", "hex", "HEX()"),
         level("fac.shared.observer-function", "octet-length", "OCTET_LENGTH()"),
         level("fac.shared.observer-function", "char-length", "CHAR_LENGTH()",
               note="观察工具：只出现在回读步骤（如 SELECT OCTET_LENGTH(b), CHAR_LENGTH(b) FROM t），"
                    "不作为被测主体；现有用例按主观察函数登记 hex / octet-length，"
                    "本等级合理地没有用例级绑定（2026-12-14 等级缺口复核）"),
         level("fac.shared.observer-function", "is-null", "IS NULL",
               note="观察工具：只出现在回读或谓词步骤（如 SELECT b IS NULL, OCTET_LENGTH(b) …），"
                    "不作为被测主体；现有用例未在用例级登记本等级，"
                    "属合理，无需用例级绑定（2026-12-14 等级缺口复核）"),
         level("fac.shared.observer-function", "convert-utf8mb4", "CONVERT(x USING utf8mb4)")]))
    return write("shared", f, notes="跨主题公共因子；主题通过 factor_id 引用，不复制定义。")


def build_packages():
    paths = []

    # ---------------- T-value-empty ----------------
    f = [
        factor("fac.T-value-empty.input-syntax", "写入语法", "none", "enum",
               "VARBINARY(8) 单列写入时使用的字面量语法",
               [level("fac.T-value-empty.input-syntax", "null-literal", "NULL", cls="special", boundary=True),
                level("fac.T-value-empty.input-syntax", "empty-string", "''", cls="special", boundary=True),
                level("fac.T-value-empty.input-syntax", "empty-hex", "X''", cls="special", boundary=True),
                level("fac.T-value-empty.input-syntax", "zero-byte-hex", "X'00'", cls="special", boundary=True),
                level("fac.T-value-empty.input-syntax", "digit-text", "'0'"),
                level("fac.T-value-empty.input-syntax", "integer-zero", "0")],
               source=[{"type": "manual", "url": MANUAL + "string-literals.html", "note": "候选来源"}]),
    ]
    paths.append(write("T-value-empty", f, constraints=[{
        "constraint_id": "con.T-value-empty.single-value",
        "text": "每个用例只保存一个值；不推断其他列类型的隐式转换",
        "status": "candidate"}]))

    # ---------------- T-binary-padding ----------------
    f = [
        factor("fac.T-binary-padding.sample", "短值样本", "byte", "enum",
               "写入 BINARY(4)/VARBINARY(4) 的样本",
               [level("fac.T-binary-padding.sample", "null", None, cls="special", boundary=True),
                level("fac.T-binary-padding.sample", "empty", "", cls="special", boundary=True),
                level("fac.T-binary-padding.sample", "space", "20"),
                level("fac.T-binary-padding.sample", "zero-byte", "00", cls="special", boundary=True),
                level("fac.T-binary-padding.sample", "letter-a", "41"),
                level("fac.T-binary-padding.sample", "trailing-zero", "4100"),
                level("fac.T-binary-padding.sample", "trailing-space", "4120"),
                level("fac.T-binary-padding.sample", "embedded-zero", "410042"),
                level("fac.T-binary-padding.sample", "four-bytes", "41424344", cls="boundary", boundary=True)],
               source=[{"type": "manual", "url": MANUAL + "binary-varbinary.html",
                        "note": "BINARY(M) 短值以 0x00 右补至 M 字节；VARBINARY 按原字节保存"}]),
    ]
    paths.append(write("T-binary-padding", f, constraints=[{
        "constraint_id": "con.T-binary-padding.no-overflow",
        "text": "排除长度超过列宽的样本与字符排序规则",
        "status": "candidate"}]))

    # ---------------- T-binary-width ----------------
    widths = [("omitted", None, True), ("w0", 0, True), ("w1", 1, False), ("w4", 4, False),
              ("w127", 127, False), ("w254", 254, True), ("w255", 255, True), ("w256", 256, True)]
    f = [
        factor("fac.T-binary-width.declared-width", "BINARY 声明宽度", "byte", "integer",
               "单列 InnoDB DYNAMIC 表的 BINARY(M) 声明",
               [level("fac.T-binary-width.declared-width", slug, value, cls="boundary" if b else "enum",
                      boundary=b, unit="byte")
                for slug, value, b in widths],
               value_rule="M 取 0/1/4/127/254/255/256 与省略长度",
               source=[{"type": "manual", "url": MANUAL + "binary-varbinary.html", "note": "候选来源"}]),
    ]
    paths.append(write("T-binary-width", f, constraints=[{
        "constraint_id": "con.T-binary-width.no-history-bound",
        "text": "历史 8.0.45 的上限结论只用于选点，不作为 8.0.22 预期",
        "status": "candidate"}]))

    # ---------------- T-binary-varwidth ----------------
    vwidths = [("omitted", None, True), ("w0", 0, True), ("w1", 1, False), ("w255", 255, False),
               ("w256", 256, False), ("w32766", 32766, False), ("w65531", 65531, True),
               ("w65532", 65532, True), ("w65533", 65533, True), ("w65534", 65534, True),
               ("w65535", 65535, True), ("w65536", 65536, True)]
    f = [
        factor("fac.T-binary-varwidth.declared-width", "VARBINARY 声明宽度", "byte", "integer",
               "单列 InnoDB DYNAMIC 表的 VARBINARY(M) 声明",
               [level("fac.T-binary-varwidth.declared-width", slug, value,
                      cls="boundary" if b else "enum", boundary=b, unit="byte")
                for slug, value, b in vwidths],
               value_rule="M 取缺省、0、1、255、256、32766 与 65531–65536",
               source=[{"type": "manual", "url": MANUAL + "column-count-limit.html", "note": "候选来源"}]),
    ]
    paths.append(write("T-binary-varwidth", f, constraints=[{
        "constraint_id": "con.T-binary-varwidth.single-column",
        "text": "只测单列无显式主键的 DYNAMIC 表；边界不在区间时记录未知，不推及多列表",
        "status": "candidate"}]))

    # ---------------- T-charset-alias ----------------
    f = [
        factor("fac.T-charset-alias.charset-name", "字符集名称拼写", "none", "enum",
               "列声明中用户书写的字符集名",
               [level("fac.T-charset-alias.charset-name", "utf8", "utf8"),
                level("fac.T-charset-alias.charset-name", "utf8mb3", "utf8mb3"),
                level("fac.T-charset-alias.charset-name", "utf8mb4", "utf8mb4"),
                level("fac.T-charset-alias.charset-name", "latin1", "latin1", note="非别名对照")],
               source=[{"type": "source", "url": "mysys/charset.cc:515-518 (8.0.22)",
                        "note": "get_charset_name_alias: utf8mb3 → utf8"}]),
        factor("fac.T-charset-alias.collation-name", "排序规则名称拼写", "none", "enum",
               "列声明中用户书写的排序规则名",
               [level("fac.T-charset-alias.collation-name", "none", None, note="不显式指定"),
                level("fac.T-charset-alias.collation-name", "utf8-general-ci", "utf8_general_ci"),
                level("fac.T-charset-alias.collation-name", "utf8mb3-general-ci", "utf8mb3_general_ci"),
                level("fac.T-charset-alias.collation-name", "utf8mb4-general-ci", "utf8mb4_general_ci"),
                level("fac.T-charset-alias.collation-name", "latin1-swedish-ci", "latin1_swedish_ci")],
               source=[{"type": "source", "url": "mysys/charset.cc:455-460 (8.0.22)",
                        "note": "get_collation_name_alias: utf8mb3_ → utf8_"}]),
    ]
    paths.append(write("T-charset-alias", f, constraints=[{
        "constraint_id": "con.T-charset-alias.no-later-norm",
        "text": "不预设 8.0.30 之后的输出规范；不合并 utf8mb4",
        "status": "candidate"}]))

    # ---------------- T-charset-inventory ----------------
    f = [
        factor("fac.T-charset-inventory.metadata-source", "元数据来源", "none", "enum",
               "读取字符集/排序规则清单的来源",
               [level("fac.T-charset-inventory.metadata-source", "information-schema", "information_schema",
                      note="unique-names / default-collation-exists / collation-charset-exists / no-unpaired "
                           "四个用例只读取 information_schema"),
                level("fac.T-charset-inventory.metadata-source", "show-statement",
                      "SHOW CHARACTER SET / SHOW COLLATION",
                      note="只在 show-matches-is 用例的 s01/s03 出现，与 information_schema 清单对照；"
                           "该用例四步均无独立判据（逐项相等的派生检查尚未实现），"
                           "补判据前本等级不会有 as_expected 用例")],
               source=[{"type": "manual", "url": MANUAL + "information-schema-character-sets-table.html",
                        "note": "候选来源"}]),
        factor("fac.T-charset-inventory.invariant", "清单不变式", "none", "enum",
               "对目标实例清单成立的结构性约束",
               [level("fac.T-charset-inventory.invariant", "unique-names", "名称唯一"),
                level("fac.T-charset-inventory.invariant", "default-collation-exists", "每个字符集的默认排序规则存在于 COLLATIONS"),
                level("fac.T-charset-inventory.invariant", "collation-charset-exists", "每个排序规则所属字符集存在于 CHARACTER_SETS"),
                level("fac.T-charset-inventory.invariant", "show-matches-is", "SHOW 输出与 information_schema 一致",
                      note="被测：SHOW 与 information_schema 名称清单逐项一致；派生检查尚未实现，"
                           "当前只记录两边的实际行数"),
                level("fac.T-charset-inventory.invariant", "no-unpaired", "不存在无排序规则的字符集")]),
    ]
    paths.append(write("T-charset-inventory", f, constraints=[{
        "constraint_id": "con.T-charset-inventory.no-history-fallback",
        "text": "不使用 8.0.45 的名称、数量或弃用信息兜底",
        "status": "candidate"}]))

    # ---------------- T-charset-pairs ----------------
    f = [
        factor("fac.T-charset-pairs.pair", "字符集与排序规则配对", "none", "enum",
               "目标实例 information_schema.COLLATIONS 中的每个配对",
               [], value_rule="由 tools/plan_expand 从目标实例清单生成，level slug 为 <cs>-<coll>（下划线转短横线）",
               levels_generated=True,
               source=[{"type": "manual", "url": MANUAL + "information-schema-collations-table.html",
                        "note": "候选来源"}]),
        factor("fac.T-charset-pairs.roundtrip-value", "往返值", "byte", "enum",
               "写入列并转回 utf8mb4 的值",
               [level("fac.T-charset-pairs.roundtrip-value", "letter-a", "41")]),
    ]
    paths.append(write("T-charset-pairs", f, constraints=[{
        "constraint_id": "con.T-charset-pairs.only-a-roundtrip",
        "text": "只证明 A 的往返；binary 的类型归一化单列说明",
        "status": "candidate"}]))

    # ---------------- F-str-substring ----------------
    f = [
        factor("fac.F-str-substring.start-position", "SUBSTRING 起点", "byte|char", "integer",
               "SUBSTRING 的 pos 参数；单位依列类型（字节或字符）",
               [level("fac.F-str-substring.start-position", "neg-n-minus-1", None, value_rule="-(N+1)", cls="boundary", boundary=True),
                level("fac.F-str-substring.start-position", "neg-n", None, value_rule="-N", cls="boundary", boundary=True),
                level("fac.F-str-substring.start-position", "neg-one", -1, cls="boundary", boundary=True),
                level("fac.F-str-substring.start-position", "zero", 0, cls="boundary", boundary=True),
                level("fac.F-str-substring.start-position", "one", 1),
                level("fac.F-str-substring.start-position", "n", None, value_rule="N", cls="boundary", boundary=True),
                level("fac.F-str-substring.start-position", "n-plus-one", None, value_rule="N+1", cls="boundary", boundary=True),
                level("fac.F-str-substring.start-position", "null", None, cls="special", boundary=True, note="SQL NULL")],
               source=[{"type": "manual", "url": MANUAL + "string-functions.html#function_substring",
                        "note": "负 pos 从末尾计；len<1 返回空串"}]),
        factor("fac.F-str-substring.length", "SUBSTRING 长度", "byte|char", "enum",
               "SUBSTRING 的 len 参数",
               [level("fac.F-str-substring.length", "omitted", None, note="2 参形态"),
                level("fac.F-str-substring.length", "zero", 0, cls="boundary", boundary=True),
                level("fac.F-str-substring.length", "one", 1),
                level("fac.F-str-substring.length", "neg-one", -1, cls="boundary", boundary=True)],
               source=[{"type": "manual", "url": MANUAL + "string-functions.html#function_substring",
                        "note": "If len is less than 1, the result is the empty string"}]),
        factor("fac.F-str-substring.syntax", "语法形态", "none", "enum",
               "逗号形态或 FROM…FOR 形态",
               [level("fac.F-str-substring.syntax", "comma", "SUBSTRING(x,p[,l])"),
                level("fac.F-str-substring.syntax", "from-for", "SUBSTRING(x FROM p [FOR l])")],
               source=[{"type": "source", "url": "sql/sql_yacc.yy:10300-10315 (8.0.22)", "note": "四条产生式"}]),
        factor("fac.F-str-substring.alias", "函数名", "none", "enum",
               "调用时使用的名字",
               [level("fac.F-str-substring.alias", "substring", "SUBSTRING"),
                level("fac.F-str-substring.alias", "substr", "SUBSTR"),
                level("fac.F-str-substring.alias", "mid", "MID")],
               source=[{"type": "source", "url": "sql/lex.h:810,820,821 (8.0.22)",
                        "note": "三个名字映射到同一 token；行为等价需实测"}]),
    ]
    paths.append(write("F-str-substring", f, constraints=[{
        "constraint_id": "con.F-str-substring.padding-out",
        "text": "写入补齐本身归类型主题；语法别名逐个核对",
        "status": "candidate"}]))

    # ---------------- O-gen-target ----------------
    f = [
        factor("fac.O-gen-target.result-type", "生成列结果类型", "none", "enum",
               "g 的声明类型，源列固定为 VARBINARY(4)",
               [level("fac.O-gen-target.result-type", "binary-4", "BINARY(4)"),
                level("fac.O-gen-target.result-type", "varbinary-4", "VARBINARY(4)")]),
        factor("fac.O-gen-target.storage", "存储方式", "none", "enum",
               "生成列的 VIRTUAL / STORED 或省略",
               [level("fac.O-gen-target.storage", "virtual", "VIRTUAL"),
                level("fac.O-gen-target.storage", "stored", "STORED"),
                level("fac.O-gen-target.storage", "omitted", None, note="省略存储词")]),
    ]
    paths.append(write("O-gen-target", f, constraints=[{
        "constraint_id": "con.O-gen-target.create-only",
        "text": "只做无索引的 CREATE 路径；不复用 8.0.45 判定为实测",
        "status": "candidate"}]))

    # ---------------- O-gen-index-pilot ----------------
    f = [
        factor("fac.O-gen-index-pilot.storage", "生成列存储方式", "none", "enum",
               "g BINARY(4) AS (b) 的存储方式",
               [level("fac.O-gen-index-pilot.storage", "virtual", "VIRTUAL"),
                level("fac.O-gen-index-pilot.storage", "stored", "STORED")]),
        factor("fac.O-gen-index-pilot.index-path", "建索引路径", "none", "enum",
               "建表时 KEY i(g) 或建表后 ALTER ADD INDEX",
               [level("fac.O-gen-index-pilot.index-path", "create", "CREATE TABLE … KEY i(g)"),
                level("fac.O-gen-index-pilot.index-path", "alter", "ALTER TABLE t ADD INDEX i(g)")]),
    ]
    paths.append(write("O-gen-index-pilot", f, constraints=[{
        "constraint_id": "con.O-gen-index-pilot.plain-index",
        "text": "只用普通完整单列二级索引；不含已有数据、唯一性和是否选用索引",
        "status": "candidate"}]))

    # ---------------- O-trigger-read-new-gen ----------------
    f = [
        factor("fac.O-trigger-read-new-gen.generated-type", "生成列类型", "none", "enum",
               "g 的声明类型",
               [level("fac.O-trigger-read-new-gen.generated-type", "binary-4", "BINARY(4)"),
                level("fac.O-trigger-read-new-gen.generated-type", "varbinary-4", "VARBINARY(4)")]),
        factor("fac.O-trigger-read-new-gen.storage", "生成列存储方式", "none", "enum", "VIRTUAL / STORED",
               [level("fac.O-trigger-read-new-gen.storage", "virtual", "VIRTUAL"),
                level("fac.O-trigger-read-new-gen.storage", "stored", "STORED")]),
        factor("fac.O-trigger-read-new-gen.new-reference", "触发器引用", "none", "enum",
               "BEFORE INSERT 触发器中读取的 NEW 列",
               [level("fac.O-trigger-read-new-gen.new-reference", "g", "NEW.g", note="被测：生成列"),
                level("fac.O-trigger-read-new-gen.new-reference", "b", "NEW.b", note="控制组：普通列")]),
    ]
    paths.append(write("O-trigger-read-new-gen", f, constraints=[{
        "constraint_id": "con.O-trigger-read-new-gen.new-evidence-only",
        "text": "只用 8.0.22 新证据；8.0.45 四条旧观察仅作问题来源",
        "status": "candidate"}]))

    # ---------------- S-prepare-context ----------------
    f = [
        factor("fac.S-prepare-context.context", "参数上下文", "none", "enum",
               "参数出现的表达式位置",
               [level("fac.S-prepare-context.context", "select-param", "SELECT ?"),
                level("fac.S-prepare-context.context", "select-param-plus-one", "SELECT ?+1"),
                level("fac.S-prepare-context.context", "cast-param-char", "SELECT CAST(? AS CHAR)")],
               source=[{"type": "release_notes",
                        "url": "https://docs.oracle.com/cd/E17952_01/mysql-8.0-relnotes-en/news-8-0-22.html",
                        "note": "8.0.22 Optimizer Notes：参数类型在准备时确定"}]),
        factor("fac.S-prepare-context.binding", "绑定值", "none", "enum",
               "EXECUTE … USING @p 的绑定值",
               [level("fac.S-prepare-context.binding", "integer-one", "1",
                      note="被测输入：EXECUTE … USING @p 的绑定值 1。同一句柄/每次重新准备的序列用例"
                           "按首次绑定值登记本等级（用例级只允许一个取值）；用例内其余绑定值由"
                           "步骤级绑定 param-var-text-a / param-var-null 追溯到具体步骤"),
                level("fac.S-prepare-context.binding", "text-a", "'a'",
                      note="被测输入：EXECUTE … USING @p 的绑定值 'a'。序列用例内由步骤级绑定 "
                           "param-var-text-a 追溯；用例级关联由独立用例 "
                           "scn.S-prepare-context.<context>-text-a 承载"),
                level("fac.S-prepare-context.binding", "null", "NULL", cls="special", boundary=True,
                      note="被测输入：EXECUTE … USING @p 的绑定值 NULL。序列用例内由步骤级绑定 "
                           "param-var-null 追溯；用例级关联由独立用例 "
                           "scn.S-prepare-context.<context>-null 承载")]),
        factor("fac.S-prepare-context.handle-mode", "句柄模式", "none", "enum",
               "同一句柄多次执行或每次重新准备",
               [level("fac.S-prepare-context.handle-mode", "same-handle", "同一 PREPARE 句柄"),
                level("fac.S-prepare-context.handle-mode", "reprepare", "每次执行前重新 PREPARE")]),
    ]
    paths.append(write("S-prepare-context", f, constraints=[{
        "constraint_id": "con.S-prepare-context.no-ddl",
        "text": "每种上下文单独准备，排除 DDL 失效",
        "status": "candidate"}]))

    return paths


def main():
    paths = [build_shared()] + build_packages()
    for p in paths:
        print("wrote", p.relative_to(ROOT))


if __name__ == "__main__":
    main()
