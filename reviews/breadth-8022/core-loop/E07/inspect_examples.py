"""Static review hints for LOGFILE GROUP. No SQL execution."""
from pathlib import Path
import sys,json,re
root=Path(__file__).resolve().parents[4]
p=(root/sys.argv[1]).resolve()
assert root in p.parents and p.name=='branches.jsonl'
rows=list(map(json.loads,p.read_text().splitlines()))
assert len(rows)==12
for row in rows:
    s=row.get('next_check') or ''
    if row['citation']=='candidate':
        print(row['branch_id'],'candidate', 'inspect initial state' if '无既有组' in s else '')
        continue
    names=re.findall(r'CREATE\s+LOGFILE\s+GROUP\s+(\w+)',s,re.I)
    print(row['branch_id'],names,'SHOW WARNINGS',s.upper().count('SHOW WARNINGS'),'FILES queries',s.upper().count('FROM INFORMATION_SCHEMA.FILES'),'inspect labels',re.findall('绑定|仅观察|新观察',s))
    if 'INITIAL_SIZE=1M UNDO_BUFFER_SIZE=600M' in s and 'e07_lg_cap2' not in names:print('review capacity example: missing complete CREATE or different ID')
for file,seq in [('B/create-logfile-group',[2,3,16,17]),('B2/admin-objects',[26,29,31])]:
    raw=json.loads((root/'sprint8022/work/evidence'/f'{file}.json').read_text())
    for v in raw['steps']:
        if v['seq'] in seq:print(file,v['seq'],v['sql'],v['errno'],v.get('rows'))
