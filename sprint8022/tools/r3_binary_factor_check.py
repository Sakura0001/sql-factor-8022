"""Compatibility entry point: validate the current fact-level binary factor table."""
import runpy,sys
from pathlib import Path
if __name__=='__main__':
    runpy.run_path(str(Path(__file__).with_name('r4_binary_factor_check.py')),run_name='__main__')
