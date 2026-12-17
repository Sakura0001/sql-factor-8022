"""SYNTHETIC broken CLI used only by checks.semantic_selftest.

It re-uses the real lookup.py but restores the defect this round fixed: paging
ignores ``--offset``.  It is never used by the knowledge base itself.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import lookup  # noqa: E402


def broken_page(items, limit, offset):
    """Old behaviour: the offset is dropped, every page starts at the top."""
    window = items[0:limit + 1]
    return window[:limit], len(window) > limit


lookup.page = broken_page

if __name__ == "__main__":
    raise SystemExit(lookup.main())
