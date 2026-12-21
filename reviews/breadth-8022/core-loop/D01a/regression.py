"""Flag previously observed contradictions in D01a candidates. No SQL execution."""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[4]


def scan(base):
    for file in sorted(base.rglob("*.md")):
        for match in re.finditer(r"^### ([A-Z]\d+)(.*?)(?=^#{1,3} |\Z)", file.read_text(), re.M | re.S):
            key, body = match.groups()
            where = f"{file.name} {key}"
            seed = body.split("**动作")[0]
            sql = "\n".join(re.findall(r"```sql\s+(.*?)```", body, re.S))
            if re.search(r"\bv\s+INT\b", seed, re.I) and re.search(r"10,\s*'x'", seed):
                yield where, "v INT 与字符种子值不符"
            if key == "X1" and "各建" in seed and re.search(r"CREATE TABLE t\(", sql, re.I):
                yield where, "检查 A 路径是否重复建表"
            if key == "I2" and "d01a_idx2" in sql and "d01a_idx2" not in seed:
                yield where, "观察库和初态不一致"
            if key == "I2" and "只证明 1061 与重名残留" in body:
                yield where, "1061 不能证明残留"
            if key == "G4" and "子表 `g_c2(" in seed and "CREATE TABLE g_c2" in sql:
                yield where, "失败对象出现在准备阶段"
            if key == "C4" and "KEY k_b (b(4)), FULLTEXT KEY" in sql:
                yield where, "负例包含无关前缀键"
            for stmt in sql.split(";"):
                if (re.search(r"FROM\s+information_schema\.CHECK_CONSTRAINTS\b", stmt, re.I)
                        and re.search(r"\bTABLE_NAME\b", stmt, re.I)
                        and not re.search(r"\bTABLE_CONSTRAINTS\b", stmt, re.I)):
                    yield where, "CHECK_CONSTRAINTS 无 TABLE_NAME"
            if key == "N4" and "历史观察为 `(3,3)`" in body:
                yield where, "B4 绑定行应为 (3,2)"
            if key == "N5" and "与同定义 InnoDB 表" in seed and "KEY(b)" not in seed:
                yield where, "InnoDB 自增缺首列索引"
    for r in map(json.loads, (base / "branches.jsonl").read_text().splitlines()):
        if r["branch_id"] == "15.1-AUTO-INCREMENT#B6" and "按分组编号" in r["scope"] and "KEY(b)" not in r["scope"]:
            yield r["branch_id"], "缺少 KEY(b) 条件，观察不能推出分组编号"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=str.lower)
    args = parser.parse_args()
    if not re.fullmatch(r"d01a(r[0-9]+)?", args.batch):
        parser.error("expected D01a or D01aR<number>")
    hits = list(scan(ROOT / "breadth-work" / args.batch))
    for key, message in hits:
        print(key, message)
    print(f"{len(hits)} review flags. A clean scan still needs manual review.")
    raise SystemExit(int(bool(hits)))
