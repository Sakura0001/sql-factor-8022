"""Export only the isolated suite. Verify the extracted package without starting a server."""
import argparse
import hashlib
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TOOLS = ROOT / 'breadth-8022/tools'
DOCS = ROOT / 'docs/sql-8022/simple-cases'
FILES = [ROOT / name for name in ['lab/__init__.py','lab/mysql8022/__init__.py','lab/mysql8022/instance.py','requirements.txt']]
FILES += [TOOLS / (name+'.py') for name in ('simple_cases','simple_results','run_simple','verify_runs',
          'combo_matrix','combo_compound','combo_maintenance','combo_edges','combo_storage','combo_objects',
          'combo_queries','combo_spatial','regression_cases','query_extras','ddl_extras','checklist_query','checklist_types','checklist_ddl','checklist_objects')]
FILES += [TOOLS/'fixtures'/name for name in ('group-window.json','simple-a.json','simple-b.json')]
FILES += [DOCS / name for name in ('index.jsonl','checklist.tsv','matrix.tsv')]
FILES += sorted(DOCS.glob('*.md'))
FILES += [Path(__file__).with_name(name) for name in ('values_probe.py','values.tsv','observed-a.json','observed-b.json',
                                                     'checks.tsv','topics.tsv','branch-plans.jsonl','conflicts.tsv')]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    intro = Path(__file__).with_name('README.md').read_text(encoding='utf8')
    intro = intro.split('## 完整仓库')[0]
    intro = intro.replace('](../../../','](')
    for f in FILES:
        if f.parent == Path(__file__).resolve().parent:
            intro = intro.replace(']('+f.name+')',']('+f.relative_to(ROOT).as_posix()+')')
    contents = {'README.md':intro.encode('utf8')}
    for source in FILES:
        name = source.relative_to(ROOT).as_posix()
        data = source.read_bytes()
        if source == DOCS/'README.md':
            data=data.replace(b'../README.md',b'../../../README.md').replace('语句目录'.encode(),'复跑说明'.encode())
            data=data.split('## 检索与复查'.encode())[0]
        contents[name] = data
    contents['SHA256SUMS'] = ''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n' for name,data in contents.items()).encode()
    with zipfile.ZipFile(args.output,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,data in contents.items():
            z.writestr(name,data)
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(args.output) as z:
        z.extractall(tmp)
        subprocess.run([sys.executable,'-B','breadth-8022/tools/verify_runs.py'],cwd=tmp,check=True,timeout=30)
        subprocess.run([sys.executable,'-B','reviews/breadth-8022/combination-8022/values_probe.py'],cwd=tmp,check=True,timeout=30)
    print('Verified package',args.output,hashlib.sha256(args.output.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
