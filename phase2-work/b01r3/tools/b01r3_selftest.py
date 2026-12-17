"""B01R3 self-test: temporarily remove or corrupt the package checker and confirm the outer negative suite fails."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
B=Path(__file__).resolve().parents[1]
CHECKER='tools/check_links.py'
CASES=['missing_checker','checker_exit2','checker_exception','checker_invalid_json','checker_unrelated_diagnostics']
def write_checker(pkg,text):
    (Path(pkg)/CHECKER).write_text(text)
def main():
    out={}
    for case in CASES:
        with tempfile.TemporaryDirectory(prefix='p2-b01r3-selftest-') as td:
            pkg=Path(td)/'sprint8022'
            shutil.copytree(B,pkg,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
            checker=pkg/CHECKER
            moved=False
            if case=='missing_checker':
                checker.rename(checker.with_name('check_links.py.moved')); moved=True
            elif case=='checker_exit2':
                write_checker(pkg,"import sys\nsys.stderr.write('synthetic checker exit 2\\n')\nsys.exit(2)\n")
            elif case=='checker_exception':
                write_checker(pkg,"raise RuntimeError('synthetic checker exception')\n")
            elif case=='checker_invalid_json':
                write_checker(pkg,"print('not valid json')\n")
            elif case=='checker_unrelated_diagnostics':
                data={'counts':{'types':9,'comparisons':46,'refs':60,'reviews':17,'findings':26,'observed':21,'citable':5,'unique_refs':36},
                      'errors':[['P2-T-BLOB.content-length','13-BLOB#B7','unrelated diagnostic']],
                      'lookup':{'13-BLOB#7':0,'13-BLOB#B7':1}}
                write_checker(pkg,"import sys,json\nprint(json.dumps("+repr(data)+"))\nsys.exit(1)\n")
            p=subprocess.run([sys.executable,'-B','tools/p2_b01_negative.py'],cwd=pkg,capture_output=True,text=True,timeout=90)
            last=(p.stderr+p.stdout).strip().splitlines()
            out[case]={'command':'python3 -B tools/p2_b01_negative.py','cwd_kind':'temporary package copy','moved_checker':moved,
                       'exit':p.returncode,'stderr':p.stderr.strip()[-300:],'last_line':last[-1] if last else '',
                       'rejected':p.returncode!=0}
            assert p.returncode!=0,'outer negative suite did not reject '+case
    (B/'output/p2/b01r3-selftest.json').write_text(json.dumps({'cases':out,'all_rejected':all(v['rejected'] for v in out.values())},ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'cases':CASES,'all_rejected':True,'outer_exits':{k:v['exit'] for k,v in out.items()}},ensure_ascii=False))
if __name__=='__main__': main()
