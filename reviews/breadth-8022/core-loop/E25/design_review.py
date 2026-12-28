"""Static inspection only. No DB or candidate code."""
import json,sys,re
from pathlib import Path
base=Path(__file__).resolve().parents[4]
batch=sys.argv[1]
assert re.fullmatch('e25(r[0-9]+)?',batch)
folder=base/'breadth-work'/batch
assert folder.resolve()==folder
def read(path):
    assert path==path.resolve()
    return path.read_text()
items=list(map(json.loads,read(folder/'branches.jsonl').splitlines()))
assert len(items)==7
total=0
for b in items:
    k=b['branch_id']
    t=b['next_check']
    md=read(folder/'topics'/(k.split('#')[0]+'.md'))
    assert t in md
    blocks=re.findall(r'```sql\s*\n(.*?)```',t,re.S|re.I)
    if k=='15.7-SHOW-ENGINE#B4':
        assert b['citation']=='observed' and not blocks
        continue
    assert blocks
    z=[line.strip() for s in blocks for line in s.splitlines() if line.strip() and not line.strip().startswith('--')]
    assert len(z)%2==0 and all(i.upper()=='SHOW WARNINGS;' for i in z[1::2])
    statements=[' '.join(i.upper().split()) for i in z[::2]]
    assert all(re.fullmatch('(SHOW|SELECT) [^;]+;',i) and i!='SHOW WARNINGS;' for i in statements)
    assert 'SELECT VERSION();' in statements
    projection='SELECT ENGINE, SUPPORT, TRANSACTIONS, XA, SAVEPOINTS FROM INFORMATION_SCHEMA.ENGINES ORDER BY ENGINE;'
    assert statements.count(projection)>=2
    assert statements.index(projection)<min(i for i,v in enumerate(statements) if v.startswith('SHOW '))
    assert max(i for i,v in enumerate(statements) if v==projection)>max(i for i,v in enumerate(statements) if v.startswith('SHOW '))
    print(k,len(statements),'pairs')
    total+=1
assert total==6
for path in sorted((folder/'topics').glob('*.md')):
    text=read(path)
    print(path.name, {term:text.count(term) for term in ['STOWAGE','I_S.ENGINES 五列（无 Comment）','PROCESS','五键','5 键','9×6']})
print('Static SQL layout only. Verify preconditions and semantics manually.')
