#!/bin/zsh
# 审计返工后的全量重建：重新生成 catalog/定义 → 重新展开计划 → 每个包跑两次并比对。
# 用法：zsh tools/rebuild_all.sh [包名 ...]   （不带参数表示全部 51 个包）
set -e
cd "$(dirname "$0")/.."
LOG=${LOG:-/tmp/rebuild_8022.log}
: > "$LOG"
python3 -m tools.type_author >> "$LOG" 2>&1
if [ $# -gt 0 ]; then
  PKGS=("$@")
else
  PKGS=(${(f)"$(ls plans/8022/*.json | xargs -n1 basename | sed 's/\.json$//')"})
fi
for pkg in $PKGS; do
  echo "=== $pkg expand" >> "$LOG"
  python3 -m tools.plan_expand.expand --package "$pkg" >> "$LOG" 2>&1
  echo "=== $pkg run#1" >> "$LOG"
  python3 -m lab.mysql8022.run --package "$pkg" >> "$LOG" 2>&1
  echo "=== $pkg run#2" >> "$LOG"
  python3 -m lab.mysql8022.run --package "$pkg" >> "$LOG" 2>&1
  echo "=== $pkg compare" >> "$LOG"
  python3 -m tools.compare_runs --package "$pkg" >> "$LOG" 2>&1 || { echo "COMPARE_DIFF $pkg" >> "$LOG"; exit 1; }
done
echo "ALL_DONE" >> "$LOG"
