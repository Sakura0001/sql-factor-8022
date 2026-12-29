"""Build a portable ZIP from a fixed file allowlist and test it in a fresh directory."""
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent
BASE=HERE/'ddl-unique'
OUTPUT=HERE.parents[3]/'build/ddl-unique-v1.1.zip'
INCLUDE={
    '':'.gitignore START.md PLAN.md CORRECTNESS.md HISTORY.md PREFLIGHT.md',
    'lanes':'FORMAT.md a.py b.py c.py d.py extra.py history.py',
    'session/example':'A02.json',
    'session':'MAIN.md A.md B.md C.md D.md CONTRACT.md RESULTS.md',
    'tools':'build.py expand.py selftest.py history_pack.py review.py correctness.py shortlist.py desk.py',
    'source':'ddl.json factors.tsv scenarios.tsv topics.tsv load.tsv',
    'source/history':'audit.tsv bug-scenarios.tsv cards.tsv cases.jsonl factors.tsv issues.tsv manual.md reports.tsv results.tsv snapshot.json',
    'pack':'A.md B.md C.md D.md cards.tsv cross.tsv factor-delta.tsv first.md first.tsv history.tsv inject.tsv jobs.tsv matrix.tsv origins.tsv pairs.tsv paths.tsv references.tsv scripts.tsv trace.tsv validation.tsv'
}

def check_links(folder):
    for md in folder.rglob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',md.read_text(encoding='utf8')):
            if link.startswith(('http:','https:')): continue
            path,_,anchor=link.partition('#')
            dest=md.parent/path if path else md
            assert dest.is_file(), (md,link)
            if anchor:
                assert re.search('^#+ '+re.escape(anchor)+'$',dest.read_text(encoding='utf8'),re.M|re.I),(md,link)

def run(directory,*args):
    subprocess.run([sys.executable,'-B',*args],cwd=directory,check=True)

def main():
    OUTPUT.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT.parent) as d:
        out=Path(d)/OUTPUT.name
        with zipfile.ZipFile(out,'w') as z:
            for folder,names in INCLUDE.items():
                for name in names.split():
                    p=BASE/folder/name
                    info=zipfile.ZipInfo(p.relative_to(HERE).as_posix(),(2026,12,29,0,0,0))
                    info.external_attr=0o100644<<16
                    z.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
        with zipfile.ZipFile(out) as z:
            assert z.testzip() is None
            z.extractall(d)
        folder=Path(d)/BASE.name
        check_links(folder)
        run(folder,'tools/desk.py','verify')
        run(folder,'tools/selftest.py')
        for mode,count in [('init-extra',384),('init',1084)]:
            batch='test'+str(count)
            run(folder,'tools/desk.py',mode,batch)
            run(folder,'tools/desk.py','summary',batch)
            sample=folder/'work'/batch
            assert (sample/'STOP').exists()
            actual=[]
            for group in 'ABCD':
                with (sample/group/'queue.tsv').open(encoding='utf8') as f:
                    actual.extend(x['任务'] for x in csv.DictReader(f,delimiter='\t'))
            assert len(set(actual))==len(actual)==count
            assert sum(k.startswith('H') for k in actual)==384
        print(OUTPUT.name, out.stat().st_size, hashlib.sha256(out.read_bytes()).hexdigest())
        out.replace(OUTPUT)

if __name__=='__main__':
    main()
