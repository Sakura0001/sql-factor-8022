"""Two independent MySQL endpoints. Never publish these runs as sealed claims."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "knowledge/sql-versions"
BASE, TARGET = VERSIONS = ("8.0.22", "8.0.45")
BUILDS = {
    BASE: "e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c",
    TARGET: "88ae9a5d7130f28ef58a25aff95e8260e1395b2566b431d48255d620b4ec081f",
}
BREADTH = ROOT / "breadth-8022/data/catalog.jsonl"
SIMPLE = ROOT / "docs/sql-8022/simple-cases/index.jsonl"
FUNCTIONS = ROOT / "exports/mysql-8.0.22-functions/evidence/checks.json"
DDL = ROOT / "breadth-work/w02ar2/data/branches.jsonl"


def lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]


def digest(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
