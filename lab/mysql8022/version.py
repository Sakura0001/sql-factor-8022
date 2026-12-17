"""Pre-flight target check (B07).

The check runs after connecting and before any business SQL. It records the raw
server strings and classifies them against the target contract in
contracts/target.md (P product / V version triple and suffix / S source).

Negative fixtures are pure data: they prove the classifier rejects wrong
products, missing provenance, 8.0.45, 8.0.220 and unrecognised suffixes.
Fixtures are never evidence about MySQL behaviour.
"""
from __future__ import annotations

import re

TARGET = (8, 0, 22)
VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)(.*)$")
PACKAGING_SUFFIX_RE = re.compile(r"^(-[0-9A-Za-z][0-9A-Za-z._+]*)?$")
REJECT_SUFFIX_TOKENS = ("-debug", "-commercial", "-enterprise", "-cluster", "-ndb", "-embedded")
REJECT_PRODUCT_TOKENS = ("mariadb", "percona", "tidb", "oceanbase", "polardb", "greatsql",
                        "aurora", "rds", "mysql enterprise", "ndb cluster")
ACCEPT_PRODUCT_TOKENS = ("mysql community server",)


def parse_version(raw: str) -> dict:
    m = VERSION_RE.match((raw or "").strip())
    if not m:
        return {"parsed": False, "triple": None, "suffix": None, "raw": raw}
    triple = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return {"parsed": True, "triple": triple, "suffix": m.group(4), "raw": raw}


def classify(raw_version: str, version_comment: str, source_ok: bool,
             compile_os=None, compile_machine=None) -> dict:
    reasons = []
    parsed = parse_version(raw_version)
    if not parsed["parsed"]:
        reasons.append("V0 版本字符串无法解析为 <major>.<minor>.<patch>")
    else:
        if parsed["triple"] != TARGET:
            reasons.append(f"V2 三元组 {parsed['triple']} 不等于目标 {TARGET}")
        suffix = parsed["suffix"] or ""
        low = suffix.lower()
        if any(tok in low for tok in REJECT_SUFFIX_TOKENS):
            reasons.append(f"V3 后缀 {suffix!r} 属于构建变体/不同产品，拒绝作为基线")
        elif suffix and not PACKAGING_SUFFIX_RE.match(suffix):
            reasons.append(f"V3 后缀 {suffix!r} 不是可识别的打包后缀")
        elif re.search(r"\.\d", suffix):
            reasons.append(f"V3 后缀 {suffix!r} 含额外版本号")
    comment_low = (version_comment or "").lower()
    if not comment_low:
        reasons.append("P2 缺少 version_comment，无法确认产品")
    elif any(tok in comment_low for tok in REJECT_PRODUCT_TOKENS):
        reasons.append(f"P3 version_comment 指向非目标产品：{version_comment!r}")
    elif not any(tok in comment_low for tok in ACCEPT_PRODUCT_TOKENS):
        reasons.append(f"P2 version_comment 未标识 MySQL Community Server：{version_comment!r}")
    if not source_ok:
        reasons.append("S 来源判据未满足（无发行版校验值 / digest / commit 记录）")
    return {
        "target": ".".join(str(x) for x in TARGET),
        "raw_version": raw_version,
        "version_comment": version_comment,
        "compile_os": compile_os,
        "compile_machine": compile_machine,
        "source_ok": source_ok,
        "parsed": parsed,
        "verdict": "target" if not reasons else "rejected",
        "reasons": reasons,
    }


def check_connection(conn, source_ok: bool = True) -> dict:
    """Read-only check. Raises nothing; the caller decides whether to abort."""
    with conn.cursor() as cur:
        cur.execute("SELECT VERSION(), @@version_comment, @@version_compile_os, @@version_compile_machine")
        version, comment, cos, cmachine = cur.fetchone()
    return classify(version, comment, source_ok, cos, cmachine)


# ---------------------------------------------------------------- fixtures
FIXTURES = [
    {"name": "target-community", "version": "8.0.22", "comment": "MySQL Community Server - GPL",
     "source_ok": True, "expect": "target"},
    {"name": "target-with-packaging-suffix", "version": "8.0.22-1.el7",
     "comment": "MySQL Community Server - GPL", "source_ok": True, "expect": "target"},
    {"name": "wrong-patch-8.0.45", "version": "8.0.45", "comment": "MySQL Community Server - GPL",
     "source_ok": True, "expect": "rejected"},
    {"name": "patch-220", "version": "8.0.220", "comment": "MySQL Community Server - GPL",
     "source_ok": True, "expect": "rejected"},
    {"name": "extra-version-component", "version": "8.0.22.1", "comment": "MySQL Community Server - GPL",
     "source_ok": True, "expect": "rejected"},
    {"name": "debug-build", "version": "8.0.22-debug", "comment": "MySQL Community Server - GPL",
     "source_ok": True, "expect": "rejected"},
    {"name": "unrecognised-suffix", "version": "8.0.22-???", "comment": "MySQL Community Server - GPL",
     "source_ok": True, "expect": "rejected"},
    {"name": "missing-source", "version": "8.0.22", "comment": "MySQL Community Server - GPL",
     "source_ok": False, "expect": "rejected"},
    {"name": "other-product-mariadb", "version": "8.0.22", "comment": "MariaDB Server",
     "source_ok": True, "expect": "rejected"},
    {"name": "other-product-percona", "version": "8.0.22", "comment": "Percona Server (GPL)",
     "source_ok": True, "expect": "rejected"},
    {"name": "other-product-tidb", "version": "8.0.22", "comment": "TiDB Server (Apache 2.0)",
     "source_ok": True, "expect": "rejected"},
    {"name": "no-comment", "version": "8.0.22", "comment": "", "source_ok": True, "expect": "rejected"},
    {"name": "unparsable-version", "version": "eight.zero.twenty-two",
     "comment": "MySQL Community Server - GPL", "source_ok": True, "expect": "rejected"},
]


def run_fixtures() -> list:
    out = []
    for fx in FIXTURES:
        result = classify(fx["version"], fx["comment"], fx["source_ok"])
        out.append({
            "fixture": True,
            "name": fx["name"],
            "input": {"version": fx["version"], "comment": fx["comment"], "source_ok": fx["source_ok"]},
            "expected_verdict": fx["expect"],
            "actual_verdict": result["verdict"],
            "reasons": result["reasons"],
            "ok": result["verdict"] == fx["expect"],
        })
    return out
