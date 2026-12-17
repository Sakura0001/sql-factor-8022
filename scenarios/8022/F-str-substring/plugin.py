"""SUBSTRING/SUBSTR/MID 的起点和长度。

预期由一个独立的 Python 模型给出（文档语义：负 pos 从末尾计、pos=0 或越界返回空串、
len<1 返回空串、NULL 传播），再与 8.0.22 实测比对；模型与实测不一致即记为 mismatch。

fix-03 任务 24（不改既有 240 例的 case_id、SQL 与判据）：
- 为每次调用表达式补三个「函数参数位置」绑定（第 1 参数 / 起点 / 长度）与可复用的
  原子因子（见 ATOM_SPECS）。原子因子按包命名（fac.F-str-substring.atom-<key>），
  等级 slug 与 tools/type_specs/binary_deep_base.py 的写法一致，便于以后推广到 CHAR/VARCHAR；
- 新增一组代表性组合（私有编号区段 ≥2100），覆盖既有 240 例没有的输入与参数：
  内嵌零输入、尾零输入、边界长度（len=N / len=N+1）、NULL 长度参数、NULL 源列。
  这些用例**尚未展开与执行**，预期只来自文档语义模型，展开后必须与实测比对。
"""
PACKAGE = "F-str-substring"
INPUT = "_utf8mb4'A中'"
# INPUT 的字符与字节（原子因子 source-* 的取值依据；改 INPUT 必须同步改这里）。
INPUT_CHARS = ["A", "中"]

# (列类型, 声明, 位置单位, 保存后的取值单元, OCTET_LENGTH, CHAR_LENGTH)
# 输入 _utf8mb4'A中' 的字节为 41 E4 B8 AD（4 字节、2 字符）；BINARY(5) 保存时右补 0x00 至 5 字节。
COLUMNS = [
    ("binary-5", "BINARY(5)", "byte", [0x41, 0xE4, 0xB8, 0xAD, 0x00], 5, 5),
    ("varbinary-5", "VARBINARY(5)", "byte", [0x41, 0xE4, 0xB8, 0xAD], 4, 4),
    ("varchar-5-utf8mb4", "VARCHAR(5) CHARACTER SET utf8mb4", "char", ["A", "中"], 4, 2),
]
STARTS = ["neg-n-minus-1", "neg-n", "neg-one", "zero", "one", "n", "n-plus-one", "null"]
LENGTHS = [("omitted", None), ("zero", 0), ("one", 1), ("neg-one", -1)]
SYNTAXES = ["comma", "from-for"]
ALIASES = {"substring": "SUBSTRING", "substr": "SUBSTR", "mid": "MID"}

BASIS = ("文档语义模型：pos>0 从 1 起计；pos<0 从末尾计；pos=0 或越界返回空串；"
         "len 省略取到结尾；len<1 返回空串；NULL 传播（候选依据：手册 string-functions）")

# --------------------------------------------------------------------------- 原子因子
# fix-03 任务 24：函数参数位置的原子因子。
# 约定：
# - 原子因子按包命名（fac.<pkg>.atom-<key>），只记录该参数位置真正成立的维度，
#   不为每个用例生成专用因子；等级 slug 跨列类型、跨函数别名复用；
# - 参数的「取值」与「推导出的结果」分开：结果（HEX）仍然写进步骤判据与 resolved，
#   原子因子只描述参数位置本身的属性；
# - 计量单位（byte / char）由列类型决定，必须落在参数绑定上，避免把字节结论套到字符列。
MANUAL = "https://dev.mysql.com/doc/refman/8.0/en/string-functions.html#function_substring"

ATOM_SPECS = {
    "arg-slot": {
        "name": "函数参数槽位",
        "unit": "none",
        "applicable_when": "SUBSTRING/SUBSTR/MID 一次调用中的第 1/2/3 个参数位置",
        "source": {"type": "manual", "url": MANUAL,
                   "note": "SUBSTRING(str, pos[, len]) / SUBSTRING(str FROM pos [FOR len]) 的参数顺序"},
        "levels": {
            "arg1-source": {"value": "第 1 参数：被截取的表达式", "boundary": False},
            "arg2-start": {"value": "第 2 参数：起点 pos", "boundary": False},
            "arg3-length": {"value": "第 3 参数：长度 len", "boundary": False},
        },
    },
    "arg-clause": {
        "name": "参数在表达式中的书写位置",
        "unit": "none",
        "applicable_when": "该参数出现在逗号参数表、FROM 之前、FROM 之后、FOR 之后，或未出现（省略）",
        "source": {"type": "manual", "url": MANUAL,
                   "note": "两种语法形态的参数书写位置不同，必须分开"},
        "levels": {
            "comma-list": {"value": "逗号参数表中的第 k 项", "boundary": False},
            "source-before-from": {"value": "FROM 之前的被截取表达式", "boundary": False},
            "from-clause": {"value": "FROM 之后的起点", "boundary": False},
            "for-clause": {"value": "FOR 之后的长度", "boundary": False},
            "not-present": {"value": "该参数未出现在表达式中（省略）", "boundary": True},
        },
    },
    "arg-value": {
        "name": "参数取值类别",
        "unit": "none",
        "applicable_when": "该参数位置上实际写出的取值类别（不含具体数值）",
        "source": {"type": "manual", "url": MANUAL,
                   "note": "正、负、零、NULL 与省略必须分开；具体数值由用例级 start-position / length 因子给出"},
        "levels": {
            "column-ref": {"value": "列引用（被截取的列）", "boundary": False},
            "positive": {"value": "正整数", "boundary": False},
            "negative": {"value": "负整数", "boundary": False},
            "zero": {"value": "0", "boundary": True},
            "null": {"value": "SQL NULL", "boundary": True},
            "omitted": {"value": "参数省略（未写出）", "boundary": True},
        },
    },
    "arg-unit": {
        "name": "参数计量单位",
        "unit": "none",
        "applicable_when": "该参数按什么单位计数；由被截取列的类型决定",
        "source": {"type": "manual", "url": MANUAL,
                   "note": "二进制串按字节、文本串按字符；同一数值在两种单位下含义不同"},
        "levels": {
            "byte": {"value": "按字节计数", "boundary": False},
            "char": {"value": "按字符计数", "boundary": False},
        },
    },
    "start-boundary": {
        "name": "起点相对值长 N 的位置",
        "unit": "none",
        "applicable_when": "第 2 参数（起点）；N 为被截取值在该列单位下的长度",
        "source": {"type": "manual", "url": MANUAL,
                   "note": "按起点实际指向的下标分类；越界与 pos=0 都返回空串但原因不同"},
        "levels": {
            "at-first": {"value": "指向第 1 个单位", "boundary": True},
            "interior": {"value": "指向值内部（非首非末）", "boundary": False},
            "at-last": {"value": "指向最后 1 个单位", "boundary": True},
            "beyond": {"value": "越界（指向值外）", "boundary": True},
            "zero": {"value": "pos=0（按定义返回空串）", "boundary": True},
            "null": {"value": "pos 为 NULL", "boundary": True},
            "not-applicable": {"value": "不适用（源列为 NULL，N 无定义）", "boundary": False},
        },
    },
    "length-boundary": {
        "name": "长度相对剩余长度的位置",
        "unit": "none",
        "applicable_when": "第 3 参数（长度）；剩余长度 = N − 起点下标",
        "source": {"type": "manual", "url": MANUAL,
                   "note": "len<1 返回空串；len 超过剩余长度时截到结尾"},
        "levels": {
            "omitted": {"value": "长度参数省略（取到结尾）", "boundary": True},
            "zero": {"value": "len=0", "boundary": True},
            "negative": {"value": "len<0", "boundary": True},
            "shorter": {"value": "0<len<剩余长度", "boundary": False},
            "exact-rest": {"value": "len 恰好等于剩余长度", "boundary": True},
            "beyond-rest": {"value": "len 大于剩余长度（截到结尾）", "boundary": True},
            "null": {"value": "len 为 NULL", "boundary": True},
            "not-applicable": {"value": "不适用（源列为 NULL 或起点不指向任何单位）", "boundary": False},
        },
    },
    "source-zero": {
        "name": "被截取值的零字节位置",
        "unit": "none",
        "applicable_when": "第 1 参数（被截取值）保存后的零字节分布",
        "source": {"type": "manual", "url": MANUAL,
                   "note": "尾零与内嵌零对结果的影响不同；定长补齐产生的尾零必须与输入自带的尾零分开"},
        "levels": {
            "none": {"value": "无零字节", "boundary": False},
            "embedded": {"value": "中间有零字节且其后仍有非零字节", "boundary": False},
            "trailing": {"value": "只有末尾是零字节", "boundary": False},
            "embedded-and-trailing": {"value": "既有内嵌零也有尾零", "boundary": False},
            "null-value": {"value": "列值为 NULL", "boundary": True},
        },
    },
    "source-zero-origin": {
        "name": "零字节来源",
        "unit": "none",
        "applicable_when": "第 1 参数（被截取值）中的零字节来自输入本身还是定长补齐",
        "source": {"type": "manual", "url": MANUAL,
                   "note": "BINARY(M) 保存时右补 0x00；VARBINARY 与 VARCHAR 不补齐"},
        "levels": {
            "not-applicable": {"value": "不适用（无零字节或列值为 NULL）", "boundary": False},
            "input": {"value": "来自输入值本身", "boundary": False},
            "padding": {"value": "来自定长补齐", "boundary": False},
            "input-and-padding": {"value": "输入自带零字节且又被补齐", "boundary": False},
        },
    },
    "source-multibyte": {
        "name": "被截取值是否含多字节字符",
        "unit": "none",
        "applicable_when": "第 1 参数（被截取值）是否包含 utf8mb4 多字节字符",
        "source": {"type": "manual", "url": MANUAL,
                   "note": "多字节字符使字节数与字符数不同，是单位区分的关键样本"},
        "levels": {
            "yes": {"value": "含多字节字符", "boundary": False},
            "no": {"value": "不含多字节字符", "boundary": False},
            "null-value": {"value": "列值为 NULL", "boundary": True},
        },
    },
}


def atom_factor_id(key):
    return f"fac.{PACKAGE}.atom-{key}"


def atom_level_id(key, slug):
    return f"lvl.{PACKAGE}.atom-{key}.{slug}"


def atom_factors(atoms):
    """{atom_key: slug} -> {factor_id: level_id}"""
    out = {}
    for key, slug in (atoms or {}).items():
        if key not in ATOM_SPECS:
            raise KeyError(f"未知原子因子：{key}")
        if slug not in ATOM_SPECS[key]["levels"]:
            raise KeyError(f"原子因子 {key} 没有等级 {slug}")
        out[atom_factor_id(key)] = atom_level_id(key, slug)
    return out


def atom_catalog_factors(used):
    """把实际用到的原子因子/等级生成 catalog 因子定义。used: {factor_id: {level_id}}

    集成阶段（任务 25）据此把新因子写入 catalog/8022/F-str-substring.json；
    本轮不写 catalog（生成物），只保证定义可复用、可核对。
    """
    out = []
    by_key = {}
    for fid, lids in used.items():
        key = fid.split(".atom-")[-1]
        by_key.setdefault(key, {})[fid] = lids
    for key in sorted(by_key):
        spec = ATOM_SPECS[key]
        levels = []
        for fid, lids in by_key[key].items():
            for lid in sorted(lids):
                slug = lid.split(".")[-1]
                meta = spec["levels"][slug]
                levels.append({
                    "level_id": lid, "slug": slug, "value": meta["value"], "value_rule": None,
                    "class": "boundary" if meta.get("boundary") else "enum",
                    "boundary": bool(meta.get("boundary")), "unit": spec["unit"], "note": "",
                })
        out.append({
            "factor_id": atom_factor_id(key),
            "name": spec["name"],
            "unit": spec["unit"],
            "value_type": "enum",
            "applicable_when": spec["applicable_when"],
            "value_rule": None,
            "levels_generated": False,
            "source": [spec["source"]],
            "status": "candidate",
            "note": "fix-03 任务 24 原子因子（函数参数位置）",
            "levels": levels,
        })
    return out


def collect_used_atoms(cases):
    """从用例的绑定里收集实际用到的 {factor_id: {level_id}}。"""
    used = {}
    for case in cases:
        for fid, lid in (case.get("factors") or {}).items():
            if ".atom-" in fid:
                used.setdefault(fid, set()).add(lid)
        for binding in case.get("bindings", []):
            for fid, lid in (binding.get("factors") or {}).items():
                used.setdefault(fid, set()).add(lid)
    return {fid: lids for fid, lids in used.items()}


# --------------------------------------------------------------------------- 分类函数
def value_class(value):
    if value is None:
        return "null"
    if value == 0:
        return "zero"
    return "positive" if value > 0 else "negative"


def start_index(pos, n):
    """起点实际指向的下标（0 起）；越界返回 None。"""
    if pos == 0:
        return None
    index = pos - 1 if pos > 0 else n + pos
    if index < 0 or index >= n:
        return None
    return index


def start_boundary(pos, n):
    if n is None:
        return "not-applicable"
    if pos is None:
        return "null"
    if pos == 0:
        return "zero"
    index = start_index(pos, n)
    if index is None:
        return "beyond"
    if index == 0:
        return "at-first"
    if index == n - 1:
        return "at-last"
    return "interior"


def length_boundary(pos, length, length_given, n):
    if n is None:
        return "not-applicable"
    if not length_given:
        return "omitted"
    if length is None:
        return "null"
    if length == 0:
        return "zero"
    if length < 0:
        return "negative"
    index = start_index(pos, n) if pos is not None else None
    if index is None:
        return "not-applicable"
    rest = n - index
    if length == rest:
        return "exact-rest"
    if length > rest:
        return "beyond-rest"
    return "shorter"


def to_bytes(units, unit):
    if units is None:
        return None
    if unit == "byte":
        return list(units)
    return list("".join(units).encode("utf-8"))


def source_atoms(input_bytes, stored_bytes, multibyte):
    """第 1 参数（被截取值）的零字节位置、零字节来源与多字节标记。"""
    if stored_bytes is None:
        return {"source-zero": "null-value", "source-zero-origin": "not-applicable",
                "source-multibyte": "null-value"}
    zeros = [i for i, b in enumerate(stored_bytes) if b == 0]
    if not zeros:
        zero = "none"
    else:
        last_nonzero = max((i for i, b in enumerate(stored_bytes) if b != 0), default=-1)
        embedded = any(i < last_nonzero for i in zeros)
        trailing = any(i > last_nonzero for i in zeros)
        zero = ("embedded-and-trailing" if embedded and trailing
                else "embedded" if embedded else "trailing")
    input_zero = any(b == 0 for b in input_bytes)
    pad_zero = (len(stored_bytes) > len(input_bytes)
                and any(b == 0 for b in stored_bytes[len(input_bytes):]))
    if not zeros:
        origin = "not-applicable"
    elif input_zero and pad_zero:
        origin = "input-and-padding"
    elif input_zero:
        origin = "input"
    else:
        origin = "padding"
    return {"source-zero": zero, "source-zero-origin": origin,
            "source-multibyte": "yes" if multibyte else "no"}


def param_bindings(kit, cid, expr_sql, role, step_id, decl, unit, pos, length, length_given,
                   n, src_atoms):
    """把一次调用表达式拆成三个参数位置绑定。

    role：subject-arg（主测调用）/ observer-arg（另一语法形态对照）。
    entity_ref 写成 ``<表达式>#argN=<实参文本>``，便于不依赖因子等级按参数位置直接检索。
    """
    is_from = " FROM " in expr_sql
    arg1_clause = "source-before-from" if is_from else "comma-list"
    arg2_clause = "from-clause" if is_from else "comma-list"
    arg3_clause = "not-present" if not length_given else ("for-clause" if is_from else "comma-list")
    pos_text = "NULL" if pos is None else str(pos)
    if not length_given:
        len_text = "(omitted)"
        len_value = "omitted"
    else:
        len_text = "NULL" if length is None else str(length)
        len_value = value_class(length)
    return [
        kit.binding(cid, None, "function_param", f"{expr_sql}#arg1=b", role, [step_id], decl=decl,
                    slug="arg1", note="函数第 1 个参数：被截取的列表达式",
                    factors=atom_factors({
                        "arg-slot": "arg1-source",
                        "arg-clause": arg1_clause,
                        "arg-value": "column-ref",
                        "arg-unit": unit,
                        **src_atoms,
                    })),
        kit.binding(cid, None, "function_param", f"{expr_sql}#arg2={pos_text}", role, [step_id],
                    slug="arg2", note="函数第 2 个参数：起点 pos",
                    factors=atom_factors({
                        "arg-slot": "arg2-start",
                        "arg-clause": arg2_clause,
                        "arg-value": value_class(pos),
                        "arg-unit": unit,
                        "start-boundary": start_boundary(pos, n),
                    })),
        kit.binding(cid, None, "function_param", f"{expr_sql}#arg3={len_text}", role, [step_id],
                    slug="arg3", note="函数第 3 个参数：长度 len（省略时该参数不存在）",
                    factors=atom_factors({
                        "arg-slot": "arg3-length",
                        "arg-clause": arg3_clause,
                        "arg-value": len_value,
                        "arg-unit": unit,
                        "length-boundary": length_boundary(pos, length, length_given, n),
                    })),
    ]


def resolve_start(slug, n):
    return {"neg-n-minus-1": -(n + 1), "neg-n": -n, "neg-one": -1, "zero": 0,
            "one": 1, "n": n, "n-plus-one": n + 1, "null": None}[slug]


def model(units, pos, length):
    if pos is None:
        return None
    n = len(units)
    if pos == 0:
        return []
    start = pos - 1 if pos > 0 else n + pos
    if start < 0 or start >= n:
        return []
    if length is None:
        return units[start:]
    if length < 1:
        return []
    return units[start:start + length]


def to_hex(units, unit):
    if units is None:
        return None
    if unit == "byte":
        return bytes(units).hex().upper()
    return "".join(ch.encode("utf-8").hex().upper() for ch in units)


def expr(name, syntax, pos, length):
    p = "NULL" if pos is None else str(pos)
    if syntax == "comma":
        return f"{name}(b, {p})" if length is None else f"{name}(b, {p}, {length})"
    return f"{name}(b FROM {p})" if length is None else f"{name}(b FROM {p} FOR {length})"


def cell_for(kit, hexv):
    return kit.nullcell() if hexv is None else kit.strcell(hexv)


def build(conn, kit):
    cases = []
    seq = 1

    def add(col_slug, decl, unit, units, octet_len, char_len, start_slug, len_slug, length, syntax,
            alias_slug):
        nonlocal seq
        n = len(units)
        pos = resolve_start(start_slug, n)
        name = ALIASES[alias_slug]
        subject_sql = expr(name, syntax, pos, length)
        other_syntax = "from-for" if syntax == "comma" else "comma"
        observer_sql = expr(name, other_syntax, pos, length)
        expected_hex = to_hex(model(units, pos, length), unit)
        unit_rows = [[kit.intcell(octet_len), kit.intcell(char_len)]]
        steps = [
            kit.step(f"CREATE TABLE t (b {decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
            kit.step(f"INSERT INTO t VALUES ({INPUT})", {}, "write"),
            kit.step(f"SELECT HEX({subject_sql}) FROM t",
                     {"rows": [[cell_for(kit, expected_hex)]]}, "read", basis=BASIS),
            kit.step(f"SELECT HEX({observer_sql}) FROM t",
                     {"rows": [[cell_for(kit, expected_hex)]]}, "read", basis=BASIS),
            kit.step("SELECT OCTET_LENGTH(b), CHAR_LENGTH(b) FROM t",
                     {"rows": unit_rows}, "observe", basis="N 按实际值分单位：字节数与字符数"),
        ]
        scenario = (f"grid-{col_slug}" if alias_slug == "substring"
                    else f"alias-{alias_slug}-{col_slug}")
        case = kit.case(PACKAGE, scenario, seq, {
            "fac.shared.column-type": f"lvl.shared.column-type.{col_slug}",
            "fac.shared.input-value": "lvl.shared.input-value.a-zhong",
            "fac.F-str-substring.start-position": f"lvl.F-str-substring.start-position.{start_slug}",
            "fac.F-str-substring.length": f"lvl.F-str-substring.length.{len_slug}",
            "fac.F-str-substring.syntax": f"lvl.F-str-substring.syntax.{syntax}",
            "fac.F-str-substring.alias": f"lvl.F-str-substring.alias.{alias_slug}",
            "fac.shared.observer-function": "lvl.shared.observer-function.hex",
            "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
        }, steps, expect="success",
            resolved={"pos": pos, "length": length, "unit": unit, "n": n,
                      "octet_length": octet_len, "char_length": char_len,
                      "subject_expr": subject_sql, "observer_expr": observer_sql,
                      "expected_hex": expected_hex},
            notes=f"{name} 起点 {pos} 长度 {length} 语法 {syntax}")
        cid = case["case_id"]
        case["bindings"] = [
            kit.binding(cid, None, "function_call", subject_sql, "subject", ["s03"], primary=True,
                        slug="subject-call", note="被测：主测调用"),
            kit.binding(cid, None, "function_call", observer_sql, "observer", ["s04"],
                        slug="other-syntax", note="辅助：另一语法形态对照"),
            kit.binding(cid, "b", "column", "t.b", "input", ["s02", "s03", "s04"], decl=decl,
                        note="输入来源：列值"),
            kit.binding(cid, "b", "column", "t.b", "context", ["all"], decl=decl,
                        note="固定前提：列类型决定位置单位"),
            kit.binding(cid, None, "function_call", "HEX / OCTET_LENGTH / CHAR_LENGTH", "observer",
                        ["s03", "s04", "s05"], slug="observers"),
            kit.binding(cid, None, "table", "t", "context", ["s01"], decl="InnoDB DYNAMIC 单列",
                        slug="table"),
            kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
        ]
        # fix-03 任务 24：参数位置绑定（只新增绑定，不改既有绑定与判据）。
        src = source_atoms(to_bytes(INPUT_CHARS, "char"), to_bytes(units, unit),
                           any(len(ch.encode("utf-8")) > 1 for ch in INPUT_CHARS))
        case["bindings"] += param_bindings(kit, cid, subject_sql, "subject-arg", "s03", decl, unit,
                                           pos, length, length is not None, n, src)
        case["bindings"] += param_bindings(kit, cid, observer_sql, "observer-arg", "s04", decl, unit,
                                           pos, length, length is not None, n, src)
        cases.append(case)
        seq += 1

    for col_slug, decl, unit, units, octet_len, char_len in COLUMNS:
        for start_slug in STARTS:
            for len_slug, length in LENGTHS:
                for syntax in SYNTAXES:
                    add(col_slug, decl, unit, units, octet_len, char_len, start_slug, len_slug,
                        length, syntax, "substring")

    for alias_slug in ("substr", "mid"):
        for col_slug, decl, unit, units, octet_len, char_len in COLUMNS:
            for start_slug in ("neg-one", "one"):
                for len_slug, length in (("omitted", None), ("one", 1)):
                    for syntax in SYNTAXES:
                        add(col_slug, decl, unit, units, octet_len, char_len, start_slug, len_slug,
                            length, syntax, alias_slug)

    cases.extend(extra_cases(kit))
    return {"cases": cases, "extra_factors": atom_catalog_factors(collect_used_atoms(cases))}


# --------------------------------------------------------------------------- 新增代表性组合
# 私有编号区段 ≥2100；本轮只写入插件，不展开、不执行。
EXTRA_SEQ_BASE = 2100
EXTRA_BASIS = (BASIS + "；本组为 fix-03 任务 24 新增的未执行用例，预期只来自文档语义模型，"
                         "展开后必须与 8.0.22 实测比对（模型与实测不一致即记为 mismatch）")

# 输入：字面量、shared 输入等级、输入字节、输入字符
EXTRA_INPUTS = {
    "embedded-zero": {"literal": "_utf8mb4 X'410042'", "level": "embedded-zero",
                      "bytes": [0x41, 0x00, 0x42], "chars": ["A", "\x00", "B"]},
    "trailing-zero": {"literal": "_utf8mb4 X'4100'", "level": "trailing-zero",
                      "bytes": [0x41, 0x00], "chars": ["A", "\x00"]},
    "a-zhong": {"literal": INPUT, "level": "a-zhong",
                "bytes": [0x41, 0xE4, 0xB8, 0xAD], "chars": list(INPUT_CHARS)},
    "null": {"literal": "NULL", "level": "null", "bytes": None, "chars": None},
}

# (场景后缀, 输入键, 起点, 长度, 长度是否写出)
# 长度写 None 且 length_given=True 表示「长度参数写成 NULL」；length_given=False 表示省略。
EXTRA_COMBOS = [
    ("embedded-zero", "embedded-zero", 2, 1, True),
    ("embedded-zero", "embedded-zero", 2, None, False),
    ("embedded-zero", "embedded-zero", -1, 1, True),
    ("embedded-zero", "embedded-zero", 1, None, False),
    ("embedded-zero", "embedded-zero", "n", "n", True),
    ("embedded-zero", "embedded-zero", 1, "n-plus-one", True),
    ("trailing-zero", "trailing-zero", -1, 1, True),
    ("trailing-zero", "trailing-zero", 2, 1, True),
    ("trailing-zero", "trailing-zero", 1, None, False),
    ("trailing-zero", "trailing-zero", 1, "n", True),
    ("trailing-zero", "trailing-zero", 1, "n-plus-one", True),
    ("null-length", "a-zhong", 1, None, True),
    ("null-length", "a-zhong", -1, None, True),
    ("null-length", "a-zhong", "n", None, True),
    ("null-source", "null", 1, None, False),
    ("null-source", "null", 1, 1, True),
    ("null-source", "null", -1, 1, True),
]

# 新增用例的列定义：与既有 240 例同列类型、同单位
EXTRA_COLUMNS = [
    ("binary-5", "BINARY(5)", "byte", 5),
    ("varbinary-5", "VARBINARY(5)", "byte", 5),
    ("varchar-5-utf8mb4", "VARCHAR(5) CHARACTER SET utf8mb4", "char", 5),
]


def start_level_slug(pos, n):
    """只在既有 catalog 等级能表达时返回等级 slug，否则返回 None（该维度只写绑定级原子因子）。"""
    if pos is None:
        return "null"
    if pos == 0:
        return "zero"
    if pos == 1:
        return "one"
    if pos == -1:
        return "neg-one"
    if pos == n:
        return "n"
    if pos == n + 1:
        return "n-plus-one"
    if pos == -n:
        return "neg-n"
    if pos == -(n + 1):
        return "neg-n-minus-1"
    return None


def length_level_slug(length, length_given):
    if not length_given:
        return "omitted"
    if length is None:
        return None
    if length in (0, 1, -1):
        return {0: "zero", 1: "one", -1: "neg-one"}[length]
    return None


def extra_model(units, pos, length, length_given):
    """文档语义模型；units 为 None 表示源列值为 NULL。"""
    if units is None or pos is None:
        return None
    n = len(units)
    index = start_index(pos, n)
    if index is None:
        return []
    if not length_given:
        return units[index:]
    if length is None:
        return None
    if length < 1:
        return []
    return units[index:index + length]


def extra_expr(name, syntax, pos, length, length_given):
    p = "NULL" if pos is None else str(pos)
    if syntax == "comma":
        if not length_given:
            return f"{name}(b, {p})"
        return f"{name}(b, {p}, {'NULL' if length is None else length})"
    if not length_given:
        return f"{name}(b FROM {p})"
    return f"{name}(b FROM {p} FOR {'NULL' if length is None else length})"


def extra_cases(kit):
    """fix-03 任务 24 的新增代表性组合（编号 ≥2100，未展开、未执行）。"""
    cases = []
    seq = EXTRA_SEQ_BASE
    for col_slug, decl, unit, width in EXTRA_COLUMNS:
        for scenario_suffix, input_key, raw_pos, raw_len, length_given in EXTRA_COMBOS:
            spec = EXTRA_INPUTS[input_key]
            input_bytes = spec["bytes"]
            if input_bytes is None:
                units = None
                stored_bytes = None
                octet_len = char_len = None
                n = None
                multibyte = False
            else:
                if unit == "byte":
                    units = list(input_bytes)
                    if len(units) < width and col_slug == "binary-5":
                        units = units + [0x00] * (width - len(units))
                    stored_bytes = list(units)
                    octet_len = len(units)
                    char_len = len(units)
                    n = len(units)
                else:
                    units = list(spec["chars"])
                    stored_bytes = to_bytes(units, "char")
                    octet_len = len(stored_bytes)
                    char_len = len(units)
                    n = len(units)
                multibyte = any(len(ch.encode("utf-8")) > 1 for ch in spec["chars"])

            pos = raw_pos
            if pos == "n":
                pos = n
            elif pos == "n-plus-one":
                pos = n + 1
            length = raw_len
            if length == "n":
                length = n
            elif length == "n-plus-one":
                length = n + 1

            expected = extra_model(units, pos, length, length_given)
            expected_hex = to_hex(expected, unit)
            subject_sql = extra_expr("SUBSTRING", "comma", pos, length, length_given)
            observer_sql = extra_expr("SUBSTRING", "from-for", pos, length, length_given)

            if units is None:
                unit_rows = [[kit.nullcell(), kit.nullcell()]]
            else:
                unit_rows = [[kit.intcell(octet_len), kit.intcell(char_len)]]

            steps = [
                kit.step(f"CREATE TABLE t (b {decl}) ENGINE=InnoDB ROW_FORMAT=DYNAMIC", {}, "define"),
                kit.step(f"INSERT INTO t VALUES ({spec['literal']})", {}, "write"),
                kit.step(f"SELECT HEX({subject_sql}) FROM t",
                         {"rows": [[cell_for(kit, expected_hex)]]}, "read", basis=EXTRA_BASIS),
                kit.step(f"SELECT HEX({observer_sql}) FROM t",
                         {"rows": [[cell_for(kit, expected_hex)]]}, "read", basis=EXTRA_BASIS),
                kit.step("SELECT OCTET_LENGTH(b), CHAR_LENGTH(b) FROM t",
                         {"rows": unit_rows}, "observe", basis="N 按实际值分单位：字节数与字符数"),
            ]

            factors = {
                "fac.shared.column-type": f"lvl.shared.column-type.{col_slug}",
                "fac.shared.input-value": f"lvl.shared.input-value.{spec['level']}",
                "fac.F-str-substring.syntax": "lvl.F-str-substring.syntax.comma",
                "fac.F-str-substring.alias": "lvl.F-str-substring.alias.substring",
                "fac.shared.observer-function": "lvl.shared.observer-function.hex",
                "fac.shared.session-sql-mode": "lvl.shared.session-sql-mode.instance-default",
            }
            start_slug = start_level_slug(pos, n)
            if start_slug:
                factors["fac.F-str-substring.start-position"] = \
                    f"lvl.F-str-substring.start-position.{start_slug}"
            len_slug = length_level_slug(length, length_given)
            if len_slug:
                factors["fac.F-str-substring.length"] = f"lvl.F-str-substring.length.{len_slug}"

            scenario = f"ext-{scenario_suffix}-{col_slug}"
            case = kit.case(PACKAGE, scenario, seq, factors, steps, expect="success",
                            resolved={"pos": pos, "length": length, "unit": unit, "n": n,
                                      "octet_length": octet_len, "char_length": char_len,
                                      "subject_expr": subject_sql, "observer_expr": observer_sql,
                                      "expected_hex": expected_hex,
                                      "input_literal": spec["literal"],
                                      "length_given": length_given,
                                      "planned_only": True},
                            notes=(f"fix-03 任务 24 新增（未展开、未执行）：输入 {spec['literal']}，"
                                   f"起点 {pos}，长度 {'省略' if not length_given else length}，"
                                   f"单位 {unit}"))
            cid = case["case_id"]
            case["bindings"] = [
                kit.binding(cid, None, "function_call", subject_sql, "subject", ["s03"], primary=True,
                            slug="subject-call", note="被测：主测调用"),
                kit.binding(cid, None, "function_call", observer_sql, "observer", ["s04"],
                            slug="other-syntax", note="辅助：另一语法形态对照"),
                kit.binding(cid, "b", "column", "t.b", "input", ["s02", "s03", "s04"], decl=decl,
                            note="输入来源：列值"),
                kit.binding(cid, "b", "column", "t.b", "context", ["all"], decl=decl,
                            note="固定前提：列类型决定位置单位"),
                kit.binding(cid, None, "function_call", "HEX / OCTET_LENGTH / CHAR_LENGTH", "observer",
                            ["s03", "s04", "s05"], slug="observers"),
                kit.binding(cid, None, "table", "t", "context", ["s01"], decl="InnoDB DYNAMIC 单列",
                            slug="table"),
                kit.binding(cid, None, "session", "sql_mode", "context", ["all"], slug="sql-mode"),
            ]
            src = source_atoms(input_bytes or [], stored_bytes, multibyte)
            case["bindings"] += param_bindings(kit, cid, subject_sql, "subject-arg", "s03", decl,
                                               unit, pos, length, length_given, n, src)
            case["bindings"] += param_bindings(kit, cid, observer_sql, "observer-arg", "s04", decl,
                                               unit, pos, length, length_given, n, src)
            cases.append(case)
            seq += 1
    return cases
