"""Generate current coverage tables and mirror them under output/r5."""
import shutil,subprocess,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
def main():
    subprocess.run([sys.executable,'-B','tools/r4_coverage.py'],cwd=B,check=True)
    for n in ('coverage-by-entry.tsv','coverage-gaps.tsv','coverage-by-category.tsv'):
        shutil.copyfile(B/'output/r4'/n,B/'output/r5'/n)
if __name__=='__main__': main()
