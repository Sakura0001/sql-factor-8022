"""Isolated R2 lookup change trial. Read the archive, discard the temporary copy."""
from pathlib import Path
import zipfile, tempfile, subprocess, sys
with tempfile.TemporaryDirectory() as td:
    with zipfile.ZipFile('../mysql-8022-sprint8022-r2.zip') as z:
        z.extractall(td)
    r=Path(td)/'sprint8022'
    p=r/'lookup.py'
    s=p.read_text().replace('if sq in seen:', 'if (runpath,sq) in seen:').replace('seen.add(sq)','seen.add((runpath,sq))')
    p.write_text(s)
    subprocess.run([sys.executable,'-B','-c',"""
import lookup
n=0
for item in lookup.rows('branches'):
 e={(b['branch_id'],i['run'],q) for b in item['branches'] for i in b['evidence'] for q in i['seq']}
 out=lookup._evidence_lines([dict(id=item['id'])],step_limit=100000)
 got=[(s['branch_id'],s['run'],s['seq']) for s in out['steps']]
 assert set(got)==e and len(got)==len(e)==out['total_steps'],item['id']
 n+=len(e)
print('exact coverage',n)
for bid in ['13-BINARY#B1','13-DECIMAL#B1']:
 result=[]
 offset=0
 while offset is not None:
    a=lookup.query(branch=bid,citation='behavior',proof=True,step_limit=3,step_offset=offset)
    result.extend((v['run'],v['seq']) for v in a['evidence']['steps'])
    offset=a['evidence']['next']
 assert len(result)==len(set(result))==a['evidence']['total_steps']
 print(bid,len(result))
"""],check=True,cwd=r,timeout=60)
