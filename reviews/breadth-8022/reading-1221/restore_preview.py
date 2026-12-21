"""Reconstruct the previous reading copy in a new temporary directory only."""
import hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[2]
work=Path(tempfile.mkdtemp(prefix='mysql8022-reading-'))
doc=work/'docs/sql-8022'
print(work,flush=True)
shutil.copytree(root/'docs/sql-8022',doc)
for path in ('breadth-8022','breadth-work','reviews'):
    (work/path).symlink_to(root/path, target_is_directory=True)
for name in ('build.py','statement_notes.py'):
    shutil.copyfile(here/(name+'.before'),doc/name)
subprocess.run([sys.executable,'-B',str(doc/'build.py')],cwd=work,check=True)
idx=doc/'index.jsonl'
examples=json.loads((here.parent/'W02F/reading-examples-1825.json').read_text())
rows=list(map(json.loads,idx.read_text().splitlines()))
for r in rows:
    if r['id'] in examples:
        p=doc/r['path']
        old=examples[r['id']]
        new=r['statement_context']['example']
        assert new in p.read_text()
        p.write_text(p.read_text().replace(new,old,1))
        r['statement_context']['example']=old
idx.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
for item in (here/'before.sha256').read_text().splitlines():
    h,p=item.split('  ')
    assert hashlib.sha256((work/p).read_bytes()).hexdigest()==h,p
print('before.sha256 OK')
