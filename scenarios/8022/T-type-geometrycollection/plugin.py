"""GEOMETRYCOLLECTION（由 tools/type_author.py 生成；知识在 catalog/8022/T-type-geometrycollection.json）。"""
import json
from pathlib import Path

from lab.mysql8022 import typecases

PACKAGE = "T-type-geometrycollection"
CATALOG = Path(__file__).resolve().parents[3] / "catalog" / "8022" / f"{PACKAGE}.json"


def build(conn, kit):
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    cases = typecases.build_type_cases(catalog, kit)
    from tools.type_specs import deep_registry
    return cases + deep_registry.deep_cases(PACKAGE, catalog, kit)
