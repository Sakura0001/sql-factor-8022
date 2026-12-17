"""fix-05 P0 · 05-02：SUBSTRING 独立语义模型（手写，不读生成器的 expected / 计划 resolved）。

本文件是正式源码（checks/），不再依赖 reviews/ 或 handoff/ 下的临时实施脚本。
内容与 fix-04 轮 reviews/fix-04/C/c07_oracle.py 逐字一致（仅本说明段不同），
规则与手册引文均未根据任何一次实测结果修改。

每条规则都标注依据：
  manual  = MySQL 8.0 Reference Manual 原文（14.8 String Functions and Operators；
            13.3.3 The BINARY and VARBINARY Types）
  derived = 由手册定义推导，手册没有逐字句子；本模型把这类规则单独标记，
            一旦与实测不符必须报告为「模型/手册缺口」，不得反向修改模型去迎合实测。
"""
from __future__ import annotations

MANUAL_QUOTES = {
    "substring_forms": "14.8: The forms without a len argument return a substring from string str "
                       "starting at position pos. The forms with a len argument return a substring "
                       "len characters long from string str, starting at position pos.",
    "pos_negative": "14.8: It is also possible to use a negative value for pos. In this case, the "
                    "beginning of the substring is pos characters from the end of the string, "
                    "rather than the beginning.",
    "pos_zero": "14.8: A value of 0 for pos returns an empty string.",
    "pos_first": "14.8: For all forms of SUBSTRING(), the position of the first character in the "
                 "string from which the substring is to be extracted is reckoned as 1.",
    "null_arg": "14.8: This function is multibyte safe. It returns NULL if any of its arguments are NULL.",
    "len_lt1": "14.8: If len is less than 1, the result is the empty string.",
    "binary_bytes": "13.3.3: The BINARY and VARBINARY types ... store binary strings rather than "
                    "nonbinary strings. That is, they store byte strings rather than character "
                    "strings. ... the length for BINARY and VARBINARY is measured in bytes rather "
                    "than characters.",
    "binary_pad": "13.3.3: When BINARY values are stored, they are right-padded with the pad value "
                  "to the specified length. The pad value is 0x00 (the zero byte). Values are "
                  "right-padded with 0x00 for inserts, and no trailing bytes are removed for "
                  "retrievals. ... For VARBINARY, there is no padding for inserts and no bytes are "
                  "stripped for retrievals.",
    "char_length": "14.8: CHAR_LENGTH(str) Returns the length of the string str, measured in code "
                   "points. A multibyte character counts as a single code point.",
    "octet_length": "14.8: OCTET_LENGTH() is a synonym for LENGTH().",
}

RULES = [
    ("unit_binary", "manual", "binary_bytes",
     "BINARY/VARBINARY 是字节串，位置与长度按字节计"),
    ("unit_text", "manual", "substring_forms",
     "非二进制字符串按字符（码点）计，SUBSTRING 多字节安全"),
    ("pad_binary", "manual", "binary_pad", "BINARY(n) 存储时右补 0x00 到 n 字节，取回不裁剪"),
    ("pad_varbinary", "manual", "binary_pad", "VARBINARY 不补齐、不裁剪"),
    ("pos_first", "manual", "pos_first", "正 pos 从 1 开始计"),
    ("pos_negative", "manual", "pos_negative", "负 pos 从串尾倒数"),
    ("pos_zero", "manual", "pos_zero", "pos=0 返回空串"),
    ("null_arg", "manual", "null_arg", "任一参数为 NULL 时结果为 NULL"),
    ("len_lt1", "manual", "len_lt1", "len<1 返回空串"),
    ("len_omitted", "manual", "substring_forms", "省略 len 时取到串尾"),
    ("pos_out_of_range", "derived", "substring_forms",
     "起点落在串外（正 pos 超出末尾、负 pos 超出开头）时没有可取单位，返回空串；手册无逐字句子"),
    ("len_gt_rest", "derived", "substring_forms",
     "len 大于剩余单位数时截到串尾；由「返回 len 个单位长的子串」与串尾边界推导"),
    ("char_length_binary", "derived", "char_length",
     "二进制串的码点即字节，CHAR_LENGTH 等于字节数；由 13.3.3（binary 字符集）+ CHAR_LENGTH 定义推导"),
]


def stored_value(coltype: str, literal: str):
    """返回 (字节串或 None, 单位)。coltype ∈ {BINARY, VARBINARY, VARCHAR}。"""
    raw = literal_value(literal)
    if raw is None:
        return None, ("byte" if coltype in ("BINARY", "VARBINARY") else "char")
    if coltype == "BINARY":
        return raw.ljust(5, b"\x00"), "byte"
    if coltype == "VARBINARY":
        return raw, "byte"
    return raw, "char"


def literal_value(literal: str):
    """把 INSERT 字面量解析成字节串；NULL 返回 None。"""
    lit = literal.strip()
    if lit.upper() == "NULL":
        return None
    if lit.startswith("_utf8mb4 X'") or lit.startswith("_utf8mb4 x'"):
        return bytes.fromhex(lit.split("X'")[1].rstrip("')"))
    if lit.startswith("_utf8mb4'"):
        return lit[len("_utf8mb4'"):-1].encode("utf-8")
    if lit.startswith("X'") or lit.startswith("x'"):
        return bytes.fromhex(lit[2:].rstrip("'"))
    if lit.startswith("'") and lit.endswith("'"):
        return lit[1:-1].encode("utf-8")
    raise ValueError(f"无法解析字面量：{literal!r}")


def units_of(value: bytes, unit: str):
    if unit == "byte":
        return [bytes([b]) for b in value]
    return [ch.encode("utf-8") for ch in value.decode("utf-8")]


OMITTED = object()  # 参数被省略（与 SQL NULL 严格区分）


def substring_hex(value, unit: str, pos, length=OMITTED):
    """返回 HEX(SUBSTRING(...)) 的期望值：str（大写十六进制）或 None（SQL NULL）。

    pos / length 为 None 表示 SQL NULL；length 为 OMITTED 表示参数未写出。
    """
    if value is None or pos is None or length is None:
        return None
    units = units_of(value, unit)
    n = len(units)
    if pos == 0:
        return ""
    start = pos - 1 if pos > 0 else n + pos
    if start < 0 or start >= n:
        return ""
    if length is OMITTED:
        end = n
    else:
        if length < 1:
            return ""
        end = min(n, start + length)
    return b"".join(units[start:end]).hex().upper()


def lengths(value, unit: str):
    """返回 (OCTET_LENGTH, CHAR_LENGTH) 的期望值。"""
    if value is None:
        return [None, None]
    return [len(value), len(units_of(value, unit))]
