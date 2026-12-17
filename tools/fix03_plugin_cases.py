"""打印指定包插件生成的 case_id 列表（供回退演练与 ID 稳定性检查使用）。

    KB8022_DISABLE_DEEP=binary_deep python3 -m tools.fix03_plugin_cases T-type-binary ...
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

from lab.mysql8022 import casekit

ROOT = Path(__file__).resolve().parents[1]


def plugin_cases(package):
    path = ROOT / "scenarios" / "8022" / package / "plugin.py"
    spec = importlib.util.spec_from_file_location(f"plugin_{package.replace('-', '_')}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return [case["case_id"] for case in module.build(None, casekit)]


def main():
    packages = sys.argv[1:] or ["T-type-binary", "T-type-varbinary"]
    print(json.dumps({pkg: plugin_cases(pkg) for pkg in packages}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
