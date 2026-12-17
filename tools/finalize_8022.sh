#!/bin/zsh
# 收尾流程入口（结构化日志版，详见 tools/finalize_8022.py）。
set -e
cd "$(dirname "$0")/.."
exec python3 -m tools.finalize_8022
